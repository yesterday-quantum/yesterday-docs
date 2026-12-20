import re
import subprocess
from pathlib import Path


def compile_pdf(lang, directory):
    # Use Doxygen's page tree with a Unicode cover and compact heading levels.
    template = Path("documentation/manual.tex").read_text()
    template = template.replace("CONTENTS", "Содержание" if lang == "ru" else "Contents")
    template = template.replace("SUBTITLE", "Библиотека Kotlin и CLI" if lang == "ru" else "Kotlin library and CLI")
    (directory / "manual.tex").write_text(template)
    for page in directory.glob("*.tex"):
        if page.stem in ("manual", "refman"):
            continue
        data = page.read_text()
        data = re.sub(r"\\begin{DoxyVerb}([^\n])", r"\\begin{DoxyVerb}\n\1", data)
        data = data.replace(r"\end{DoxyVerb}", "\\end{DoxyVerb}\n")
        if page.stem in ("start", "theory", "guides"):
            data = re.sub(r"\\begin{DoxyVerb}.*?\\end{DoxyVerb}",
                          lambda m: "\\Needspace{%d\\baselineskip}\n%s" %
                          (m[0].count("\n") + 2, m[0]), data, flags=re.S)
        page.write_text(data)
    for _ in range(3):
        with (directory / "xelatex.txt").open("w") as output:
            subprocess.run(["xelatex", "-halt-on-error", "-interaction=nonstopmode", "manual.tex"],
                           cwd=directory, stdout=output, check=True)
