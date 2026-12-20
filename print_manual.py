import re
import subprocess
from pathlib import Path


def compact_reference(data, signatures, seen):
    """Keep Doxygen's link targets and prose, replacing source listings with PSI signatures."""
    header, index = data.split(r"\begin{DoxyItemize}", 1)
    entries = index.split(r"\end{DoxyItemize}", 1)[1]
    prefix = re.search(r"\\hypertarget\{([^}]+)\}", header)[1] + "_"
    sections = re.split(r"(?=\\hypertarget\{)", entries.strip())
    result = [header.rstrip()]
    for section in filter(str.strip, sections):
        anchor, body = section.split(r"\doxysubsubsubsection", 1)
        key = anchor.split(prefix, 1)[1].split("}", 1)[0]
        seen.add(key)
        title = body.splitlines()[0].split(r"\texorpdfstring{", 1)[1].split("}", 1)[0]
        label, line = title.rsplit(" : ", 1)
        # The section header and the per-entry backlink are already present on the file page.
        description = "\n".join(body.splitlines()[2:]).split(r"\begin{DoxyVerb}", 1)[0].strip()
        signature = signatures[key]
        if signature in ("get()", "set") or signature.startswith(("(", "private constructor(", "protected constructor(", "internal constructor(")):
            # Place primary constructors and property accessors beside their enclosing declaration.
            result[-1] = result[-1].replace(r"\begin{Signature}", anchor + "\n" + r"\begin{Signature}", 1)
            continue
        if signature == "init":
            result.append(anchor)
            continue
        if label.replace(r"\+", "").lower() == prefix[4:-1].replace("_", ""):
            description = ""
        result.append(
            rf"\begin{{ApiEntry}}{anchor}\EntryTitle{{{label}}}{{{line}}}" + "\n"
            "\\begin{Signature}\n" + signature + "\n\\end{Signature}\n"
            + description + "\n\\end{ApiEntry}\n")
    return "\n".join(result)


def compile_pdf(lang, directory, signatures):
    template = Path("documentation/manual.tex").read_text()
    template = template.replace("CONTENTS", "Содержание" if lang == "ru" else "Contents")
    template = template.replace("SUBTITLE", "Библиотека Kotlin и CLI" if lang == "ru" else "Kotlin library and CLI")
    template = template.replace("COVERTITLE", "Квантовые вычисления" if lang == "ru" else "Quantum computing")
    template = template.replace("EDITION", lang.upper())
    template = template.replace("MANUAL", "Руководство пользователя" if lang == "ru" else "User manual")
    template = template.replace("LINEPREFIX", "строка" if lang == "ru" else "line")
    (directory / "manual.tex").write_text(template)
    printed = directory / "print"
    printed.mkdir(exist_ok=True)
    seen = set()
    for page in directory.glob("*.tex"):
        if page.stem in ("manual", "refman"):
            continue
        data = page.read_text()
        if page.stem.startswith("src_"):
            data = compact_reference(data, signatures, seen)
        if page.stem in ("gates", "commands"):
            data = re.sub(r"(\\hypertarget\{(?:gates_gate|commands_cmd)_.*?)(?=\\hypertarget|\Z)",
                          lambda m: "\n\\begin{CatalogueEntry}\n" + m[1].strip() + "\n\\end{CatalogueEntry}\n",
                          data, flags=re.S)
        data = re.sub(r"\\begin{DoxyVerb}([^\n])", r"\\begin{DoxyVerb}\n\1", data)
        data = data.replace(r"\end{DoxyVerb}", "\\end{DoxyVerb}\n")
        if page.stem in ("start", "guides"):
            data = re.sub(r"\\begin{DoxyVerb}.*?\\end{DoxyVerb}",
                          lambda m: "\n\\begin{Example}\n" + m[0] + "\n\\end{Example}\n", data, flags=re.S)
        if page.stem == "index":
            data = data[data.index(r"\input{start}"):]
        if page.stem in ("start", "guides"):
            data = re.sub(r"\\hypertarget\{(start_terminal|guides_edit|guides_simulate|guides_order|guides_axes|guides_scripts)\}",
                          lambda match: "\n\\clearpage\n" + match[0], data)
        if page.stem == "sources":
            data = data.replace(r"\begin{DoxyItemize}", r"\begin{multicols}{2}\begin{DoxyItemize}")
            data = data.replace(r"\end{DoxyItemize}", r"\end{DoxyItemize}\end{multicols}")
        (printed / page.name).write_text(data.replace(r"\input{", r"\input{print/"))
    assert seen == set(signatures), set(signatures) ^ seen
    for _ in range(3):
        with (directory / "xelatex.txt").open("w") as output:
            subprocess.run(["xelatex", "-halt-on-error", "-interaction=nonstopmode", "manual.tex"],
                           cwd=directory, stdout=output, check=True)
