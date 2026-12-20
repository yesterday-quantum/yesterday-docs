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
        for key in ("src", "href"):
            if key in attr:
                self.links.append(attr[key])
        if tag == "pre":
            self.in_pre = True
            self.blocks.append("")

    def handle_endtag(self, tag):
        if tag == "pre":
            self.in_pre = False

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
        for token in ("0.9453125", "q0:", "####", "SimulationResult", "0.707107",
                      "fun sampleBatch(", "HadamardGate", "MultiControlledZGate",
                      "Быстрый старт" if lang == "ru" else "Quick start"):
            assert token in text, token
        for token in ("Материалы для разработчиков", "Developer materials", "while (low < high)"):
            assert token not in text
        assert any("q0:" in page and "####" in page for page in text.split("\f"))
        print(lang, len(expected), "declarations,", len(gates.formulas), "gate page formulas,", text.count("\f"), "pages")
    return pages


def examples(pages):
    cli = "./cli/yesterday-cli"
    for lang in ("en", "ru"):
        root = (DOC / lang / "html").resolve()
        start = pages[root / "start.html"].blocks
        theory = pages[root / "theory.html"].blocks
        guides = pages[root / "guides.html"].blocks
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
        script.write_text("\n".join([start[2], theory[0], theory[2]]))
        yq = work / "check.yq"
        yq.write_text(start[5])
        kotlin = output("kotlin", "-classpath", jar, script)
        console = output(cli, yq)
        chart = start[6].rstrip()
        assert chart in kotlin and chart in console.replace("Simulation completed. Enter show to view results.\n", "")
        assert "{00=521, 11=503}" in kotlin and "00  521\n11  503" in console
        dj, grover = map(float, kotlin.splitlines()[-2:])
        assert abs(dj - 1) < 1e-10 and abs(grover - 0.9453125) < 1e-10
        script.write_text(guides[0])
        assert output("kotlin", "-classpath", jar, script).strip() == guides[1].strip()
        for name, marker, bits in (("dy/deutsch-jozsa", "balanced", "0101"),
                                   ("grover/grover", "0.945312", "101")):
            assert marker in output("kotlin", "-classpath", jar, f"examples/{name}.kts")
            assert f"|{bits}>" in output(cli, f"examples/{name}.yq")
        print(lang, "examples OK")


if __name__ == "__main__":
    pages = check_docs()
    if "--examples" in sys.argv:
        examples(pages)
