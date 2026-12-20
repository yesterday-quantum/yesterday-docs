"""Run from the repository root after mvnw install."""
import os
import re
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from xml.etree import ElementTree

DOC = Path("documentation")
BUILD = DOC / "build"
sources = sorted(p for root in ("src/main", "cli/src/main") for p in Path(root).rglob("*.kt"))
inventory = defaultdict(list)
signatures = {}


def scan():
    subprocess.run(["sh", DOC / "inventory.sh", *sources], check=True)
    for row in (BUILD / "inventory.tsv").read_text().splitlines():
        path, package, name, kind, start, end, signature = row.split("\t")
        path = Path(path)
        source = path.read_text()
        fragment = source[int(start):int(end)]
        fragment = re.sub(r"/\*.*?\*/|//[^\n]*", "", fragment, flags=re.S).strip()
        line = source.count("\n", 0, int(start)) + 1
        key = path.stem + "_" + name.replace(".", "_") + "_" + str(line)
        inventory[path].append((key, package, name, kind, line, fragment))
        signatures[key] = signature
    assert set(inventory) == set(sources)


def code(value):
    return "\n@verbatim\n" + value.strip("\n") + "\n@endverbatim\n"


def bilingual(text, lang):
    lines = []
    for line in text.splitlines():
        if " || " in line:
            a, b = line.split(" || ")
            line = a if lang == "en" else b
        lines.append(line)
    return "\n".join(lines)


def prepare_formulas(html_dir):
    # PDF import via Inkscape can lose TeX delimiters. Trace the original DVI glyphs instead.
    repository = (html_dir / "formula.repository").read_text()
    formulas = re.split(r"(?m)^\\_form#(\d+)=\d+x\d+:", repository)
    ids = formulas[1::2]
    if not ids or len(ids) != len(list(html_dir.glob("form_*[0-9].svg"))):
        raise ValueError("Unexpected Doxygen formula index")
    work = html_dir.parent / "math"
    work.mkdir(exist_ok=True)
    (work / "equations.tex").write_text(
        "\\documentclass{article}\n\\usepackage{amsmath,amssymb}\n"
        "\\pagestyle{empty}\n\\begin{document}\n"
        + "\n\\newpage\n".join(formulas[2::2]) + "\n\\end{document}\n")
    subprocess.run(["latex", "-halt-on-error", "-interaction=batchmode", "equations.tex"],
                   cwd=work, check=True)
    subprocess.run(["dvisvgm", "--no-fonts", "--exact-bbox", "--page=1-", "--verbosity=0",
                    "--output=equation-%1p.svg", "equations.dvi"], cwd=work, check=True)
    if (work / f"equation-{len(ids)+1}.svg").exists():
        raise ValueError("Each formula must fit on one DVI page")
    for page, index in enumerate(ids, 1):
        svg = (work / f"equation-{page}.svg").read_text()
        ElementTree.fromstring(svg)
        for suffix, color in (("", "#122c48"), ("_dark", "#f2f6fa")):
            (html_dir / f"form_{index}{suffix}.svg").write_text(
                svg.replace("<svg ", f'<svg fill="{color}" ', 1))
    for page in html_dir.glob("*.html"):
        data = page.read_text()
        if 'class="formulaDsp"' in data:
            page.write_text(re.sub(
                r'(<img class="formulaDsp"[^>]+)width="(\d+)" height="(\d+)"',
                lambda m: f'{m[1]}width="{round(int(m[2])*1.3)}" height="{round(int(m[3])*1.3)}"', data))


def generate(lang, out):
    from reference import reference
    pages = out / "pages"
    pages.mkdir(parents=True)
    text = bilingual((DOC / "manual.txt").read_text(), lang)
    steps = (DOC / "pair.kts").read_text().strip().split("\n\n")
    if len(steps) != text.splitlines().count("!step"):
        raise ValueError("Each Kotlin block in pair.kts needs one !step in manual.txt")
    blocks = iter(steps)
    text = re.sub(r"^!step$", lambda _: code(next(blocks)), text, flags=re.M)
    text = re.sub(r"^!include (.+)$", lambda m: code((DOC / m[1]).read_text()), text, flags=re.M)
    text += "\n\n" + reference(lang, inventory, code)
    (pages / "manual.dox").write_text("/**\n" + text.replace("\n@page ", "\n*/\n/**\n@page ") + "\n*/\n")
    env = dict(os.environ, OUT=str(out), LANGUAGE_NAME={"ru": "Russian", "en": "English"}[lang])
    subprocess.run(["doxygen", DOC / "Doxyfile"], env=env, check=True)
    prepare_formulas(out / "html")
    other, label = ("ru", "Русский") if lang == "en" else ("en", "English")
    for html in (out / "html").glob("*.html"):
        link = f'<a class="language" hreflang="{other}" href="../../{other}/html/{html.name}">{label}</a>'
        data = html.read_text().replace('<div id="projectname">', '<div id="projectname">' + link)
        if link not in data:
            data = data.replace('<body>', '<body>' + link)
        html.write_text(data.replace('<a href="doxygen_crawl.html"></a>', ''))


def build(lang):
    out = BUILD / lang
    if out.exists():
        shutil.rmtree(out)
    generate(lang, out)
    if "--html" not in sys.argv:
        from print_manual import compile_pdf
        compile_pdf(lang, out / "latex", signatures)
    dest = DOC / lang
    dest.mkdir(exist_ok=True)
    if (dest / "html").exists():
        shutil.rmtree(dest / "html")
    shutil.copytree(out / "html", dest / "html",
                    ignore=shutil.ignore_patterns("dir_*.html", "doxygen_crawl.html", "formula.repository"))
    if "--html" not in sys.argv:
        shutil.copyfile(out / "latex/manual.pdf", dest / "yesterday.pdf")


if __name__ == "__main__":
    scan()
    for language in ("en", "ru"):
        build(language)
