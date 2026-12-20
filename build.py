"""Run from the repository root after mvnw install."""
import os
import re
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

DOC = Path("documentation")
BUILD = DOC / "build"
sources = sorted(p for root in ("src/main", "cli/src/main") for p in Path(root).rglob("*.kt"))
tests = sorted(p for root in ("src/test", "cli/src/test", "research/src/test") for p in Path(root).rglob("*.kt"))
inventory = defaultdict(list)


def scan():
    subprocess.run(["sh", DOC / "inventory.sh", *sources], check=True)
    for row in (BUILD / "inventory.tsv").read_text().splitlines():
        path, package, name, kind, start, end = row.split("\t")
        path = Path(path)
        source = path.read_text()
        fragment = source[int(start):int(end)]
        fragment = re.sub(r"/\*.*?\*/|//[^\n]*", "", fragment, flags=re.S).strip()
        line = source.count("\n", 0, int(start)) + 1
        key = path.stem + "_" + name.replace(".", "_") + "_" + str(line)
        inventory[path].append((key, package, name, kind, line, fragment))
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


def generate(lang, out):
    from reference import reference
    pages = out / "pages"
    pages.mkdir(parents=True)
    text = bilingual((DOC / "manual.txt").read_text(), lang)
    text = re.sub(r"^!include (.+)$", lambda m: code((DOC / m[1]).read_text()), text, flags=re.M)
    text = text.replace("@ref kotlin:", "@ref kotlin.")
    text += "\n\n" + reference(lang, inventory, tests, code)
    (pages / "manual.dox").write_text("/**\n" + text.replace("\n@page ", "\n*/\n/**\n@page ") + "\n*/\n")
    env = dict(os.environ, OUT=str(out), LANGUAGE_NAME={"ru": "Russian", "en": "English"}[lang])
    subprocess.run(["doxygen", DOC / "Doxyfile"], env=env, check=True)
    other, label = ("ru", "Русский") if lang == "en" else ("en", "English")
    for html in (out / "html").glob("*.html"):
        link = f'<a class="language" hreflang="{other}" href="../../{other}/html/{html.name}">{label}</a>'
        data = html.read_text().replace('<div id="projectname">', '<div id="projectname">' + link)
        if link not in data:
            data = data.replace('<body>', '<body>' + link)
        html.write_text(data.replace('<a href="doxygen_crawl.html"></a>', ''))
    return text


def build(lang):
    out = BUILD / lang
    if out.exists():
        shutil.rmtree(out)
    text = generate(lang, out)
    if "--html" not in sys.argv:
        from print_manual import compile_pdf
        compile_pdf(lang, out / "latex")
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
