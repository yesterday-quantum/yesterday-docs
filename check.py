"""Validate both published trees against the PSI inventory and executable samples."""
import os
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
from xml.etree import ElementTree

from build import BUILD, DOC, inventory, scan
from reference import rows


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids = set()
        self.links = []
        self.blocks = []
        self.sections = {}
        self.section = None
        self.formulas = []
        self.in_pre = False
        self.feed(path.read_text())

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        if tag == "img" and attr.get("class", "").startswith("formula"):
            self.formulas.append(attr["alt"])
        if tag == "source" and "srcset" in attr:
            self.links.append(attr["srcset"])
        self.ids.update(attr[k] for k in ("id", "name") if k in attr)
        if tag == "a" and attr.get("class") == "anchor":
            self.section = attr["id"]
            self.sections[self.section] = []
        for key in ("src", "href"):
            if key in attr:
                self.links.append(attr[key])
        if tag == "pre":
            self.in_pre = True
            self.blocks.append("")

    def handle_endtag(self, tag):
        if tag == "pre":
            self.in_pre = False
            if self.section:
                self.sections[self.section].append(self.blocks[-1].rstrip("\n"))

    def handle_data(self, data):
        if self.in_pre:
            self.blocks[-1] += data


def output(*args):
    return subprocess.check_output(args, text=True)


def check_docs():
    scan()
    pages = {p.resolve(): Page(p) for lang in ("en", "ru") for p in (DOC / lang / "html").rglob("*.html")}
    for path, page in pages.items():
        for link in page.links:
            url = urlsplit(link)
            if url.scheme or url.netloc:
                continue
            target = (path.parent / unquote(url.path)).resolve() if url.path else path
            assert target.is_file(), (path, link)
            if url.fragment and target in pages:
                assert unquote(url.fragment) in pages[target].ids, (path, link)
        if path.parent.name == "html":
            other = "ru" if path.parent.parent.name == "en" else "en"
            assert f"../../{other}/html/{path.name}" in page.links, path
            peer = pages[(DOC / other / "html" / path.name).resolve()]
            assert peer.blocks == page.blocks, path
            assert peer.formulas == page.formulas, path
    for lang in ("en", "ru"):
        root = (DOC / lang / "html").resolve()
        ids = set().union(*(page.ids for path, page in pages.items() if path.parent == root))
        expected = {key for entries in inventory.values() for key, *_ in entries}
        assert expected <= ids, expected - ids
        assert not (root / "development.html").exists()
        assert not (root / "theory.html").exists()
        guide = pages[root / "guides.html"]
        assert list(guide.sections) == [
            "create", "apply_gates", "edit", "drawing", "simulate", "amplitudes",
            "order", "sampling", "axes", "interactive", "scripts", "export",
        ]
        assert ".inc" not in (root / "guides.html").read_text()
        gates = pages[root / "gates.html"]
        for cls, cli, matrix, action in rows("gates"):
            assert any(matrix in f and action in f for f in gates.formulas), cls
        assert any("fun sampleBatch(" in block and "while (low < high)" in block
                   for block in pages[root / "src_simulation_result.html"].blocks)
        for svg in root.glob("form_*.svg"):
            image = ElementTree.parse(svg)
            assert image.find(".//{*}path") is not None and image.find(".//{*}use") is not None, svg
        assert len(list(root.glob("form_*.svg"))) >= 2 * len(rows("gates"))
        pdf = DOC / lang / "yesterday.pdf"
        assert "(A4)" in output("pdfinfo", pdf)
        text = output("pdftotext", "-layout", pdf, "-")
        for token in ("pair.kts", "pair.yq", "pair.qasm", "q0:", "####", "SimulationResult", "0.707107",
                      "fun sampleBatch(", "HadamardGate", "MultiControlledZGate",
                      "Быстрый старт" if lang == "ru" else "Quick start"):
            assert token in text, token
        for token in ("Материалы для разработчиков", "Developer materials", "while (low < high)",
                      "Объяснения и примеры", "Explanations and examples", "stdgates.inc"):
            assert token not in text
        assert any("q0:" in page and "####" in page for page in text.split("\f"))
        print(lang, len(expected), "declarations,", len(gates.formulas), "gate page formulas,", text.count("\f"), "pages")
    return pages


def check_guide(guide, work, jar):
    script = work / "pair.kts"
    kotlin = guide["create"][1:] + [blocks[0] for section, blocks in guide.items()
                                   if section not in ("create", "interactive", "scripts")]
    script.write_text("\n\n".join(kotlin) + "\n")
    assert script.read_text().strip() == (DOC / "pair.kts").read_text().strip()
    target = work / "target"
    target.mkdir(exist_ok=True)
    result = subprocess.check_output(["kotlin", "-classpath", jar, script.name], cwd=work, text=True)
    expected = ["qubits=3, gates=0", "[0, 1]"]
    expected += [guide[section][1] for section in
                 ("edit", "drawing", "simulate", "amplitudes", "order", "sampling", "axes")]
    assert result.splitlines() == "\n".join(expected + ["true"]).splitlines(), result
    assert (target / "pair.qasm").stat().st_size > 0

    cli = "./cli/yesterday-cli"
    session = subprocess.check_output([cli], input=guide["interactive"][0] + "\n", text=True)
    assert "Run the current circuit first." in session
    for bits in ("000", "011", "100", "111"):
        assert f"|{bits}>" in session
    source, _, counts = guide["scripts"]
    assert source == (DOC / "pair.yq").read_text().strip()
    path = work / "pair.yq"
    path.write_text(source)
    assert output(cli, path).strip().endswith(counts)
    for command, error in (("rx 3 1.0", "Qubit index 3"), ("rx 0 NaN", "Angle must be finite.")):
        invalid = work / "invalid.yq"
        lines = source.splitlines()
        lines[1] = command
        invalid.write_text("\n".join(lines))
        failed = subprocess.run([cli, invalid], capture_output=True, text=True)
        assert failed.returncode and "invalid.yq:2:" in failed.stderr and error in failed.stderr, failed


def examples(pages):
    cli = "./cli/yesterday-cli"
    for lang in ("en", "ru"):
        root = (DOC / lang / "html").resolve()
        start = pages[root / "start.html"].blocks
        work = BUILD / lang
        work.mkdir(parents=True, exist_ok=True)
        pom = work / "consumer.xml"
        pom.write_text("<project><modelVersion>4.0.0</modelVersion><groupId>example</groupId>"
                       "<artifactId>consumer</artifactId><version>1</version><dependencies>"
                       + start[1] + "</dependencies></project>")
        cp = work / "classpath.txt"
        output("./mvnw", "-q", "-f", pom, "dependency:build-classpath",
               f"-Dmdep.outputFile={cp.resolve()}")
        jar = next(p for p in cp.read_text().split(os.pathsep) if Path(p).name == "yesterday-0.1.0-SNAPSHOT.jar")
        script = work / "check.kts"
        script.write_text(start[2])
        yq = work / "check.yq"
        yq.write_text(start[5])
        kotlin = output("kotlin", "-classpath", jar, script)
        console = output(cli, yq)
        chart = start[6].rstrip()
        assert chart in kotlin and chart in console.replace("Simulation completed. Enter show to view results.\n", "")
        assert "{00=521, 11=503}" in kotlin and "00  521\n11  503" in console
        check_guide(pages[root / "guides.html"].sections, work, jar)
        print(lang, "examples OK")


if __name__ == "__main__":
    pages = check_docs()
    if "--examples" in sys.argv:
        examples(pages)
