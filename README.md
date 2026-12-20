# yesterday manuals

Open [English](en/html/index.html) or [Русский](ru/html/index.html) locally.
The [English PDF](en/yesterday.pdf) and [Russian PDF](ru/yesterday.pdf) use A4 pages.
For static hosting, copy `en/` and `ru/` side by side. No service or CDN is needed.

## Rebuild from a clean checkout

Run from the repository root in a POSIX shell. Install JDK 21 or newer,
Kotlin command-line tools, Python 3.9+, Doxygen, a TeX distribution with LaTeX,
dvips, dvisvgm, XeLaTeX, TikZ, Libertinus Serif and Math, `fvextra`, `titlesec`,
`fancyhdr` and `needspace`, Ghostscript, Inkscape, DejaVu Sans/Sans Mono and
Poppler (`pdfinfo`, `pdftotext`). The first Maven build downloads dependencies.

```sh
./mvnw clean install
./mvnw -f cli/pom.xml clean verify
python3 documentation/build.py
python3 documentation/check.py --examples
```

Tested with JDK 23.0.2 for Maven 3.9.9, Kotlin Maven plugin 2.1.21,
Kotlin CLI 2.5.0 (JRE 27.0.1.1), Python 3.9.6, Doxygen 1.18.0,
TeX Live 2026 (XeTeX 0.999998, dvisvgm 3.6), Ghostscript 10.07.0, Inkscape 1.4.4
and Poppler 26.12.0 on macOS. The Kotlin CLI may suggest `kotlinr`.
Set `MAVEN_REPO_LOCAL` if Maven uses a local repository outside `~/.m2/repository`.

## How the build works

* `inventory.sh` compiles `Inventory.kt` against the Kotlin compiler downloaded
  by Maven. Kotlin PSI parses `src/main` and `cli/src/main` and records the
  package, owner, kind, span and signature of each declaration in `build/inventory.tsv`.
  This includes top-level functions, extensions, overloads, nested types,
  explicit constructors, initializers, accessors and non-public members.
  Parameters and local variables appear in the enclosing definition. No
  synthetic JVM methods are added.
* `manual.txt` uses one shared line or an English and Russian pair separated
  by ` || `. `!include` embeds a runnable sample or expected output.
  Each `!step` takes the next blank-line-separated block from `pair.kts`.
  The resulting tutorial runs as one script, including the export step.
  `reference.py` combines the inventory with `files.txt`, `contracts.txt`,
  `commands.txt` and `gates.txt`. Each gate has two LaTeX fields for its
  matrix and basis action. Use `\lvert` in place of a literal field separator.
  The build renders Doxygen's formula index with LaTeX and dvisvgm to preserve
  matrix delimiters and ket notation in both light and dark SVGs. Edit these sources,
  then regenerate both languages together. Keep examples and names aligned.
* `build.py` creates explicit Doxygen pages under `build/{en,ru}/pages/`
  and runs `Doxyfile` twice. The HTML and LaTeX output directories are
  `build/{en,ru}/html/` and `build/{en,ru}/latex/`. `print_manual.py` runs
  XeLaTeX three times on `manual.tex` in each LaTeX directory. This Unicode driver
  loads a print edition of Doxygen's page tree in `latex/print/`. The print
  edition uses Kotlin signatures and combines accessors and primary constructors
  with their enclosing declarations. Full listings remain in HTML.
* Only the two `html/` trees and `yesterday.pdf` files in `documentation/en/`
  and `documentation/ru/` are publication outputs. The build replaces those
  generated paths. `documentation/build/` is ignored.
* `check.py` checks local links and anchors, language peers, shared code
  blocks, Kotlin coverage, SVG paths and A4 PDF text. `--examples` also
  assembles and executes the Kotlin and CLI examples extracted from both
  HTML versions, checks the printed results and exercises two script errors.
  Test exports go into `build/{en,ru}/target/`.
  Inspect the Bell plots, formula pages and language links after layout changes.
