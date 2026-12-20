from pathlib import Path
from textwrap import dedent


def rows(name):
    return [line.split("|") for line in Path(f"documentation/{name}.txt").read_text().splitlines()]


def reference(lang, inventory, tests, code):
    ru = lang == "ru"
    def tr(en, russian):
        return russian if ru else en

    files = {f: (tr(en, r), example, link) for f, en, r, example, link in rows("files")}
    assert set(files) == {p.stem for p in inventory}
    ids = {}
    for entries in inventory.values():
        for key, package, name, kind, line, source in entries:
            ids.setdefault(name, key)

    def ref(name):
        return f'@ref {ids[name]} "{name}"'

    result = []
    add = result.append
    add(tr("@page gates Gate catalogue", "@page gates Каталог гейтов"))
    add(tr("Use each Kotlin example inside `Circuit(3) { ... }` or enter the CLI line after `circuit 3`. Each appends one operation silently. Indices are distinct and zero-based. Local matrix order runs from most to least significant operand. Controls precede the target and must all be 1. Swap exchanges the last two bits; cswap has one control. MCX and MCZ accept one or more operands; with just a target they reduce to X and Z.",
           "Каждый пример Kotlin помещайте в `Circuit(3) { ... }`, строку CLI вводите после `circuit 3`. Операция добавляется без вывода. Индексы различны и начинаются с нуля. В локальной матрице первый операнд старший. Управляющие кубиты идут перед целью и должны все равняться 1. Swap меняет местами два последних бита; у cswap один управляющий кубит. MCX и MCZ принимают от одного операнда и при одной цели сводятся к X и Z."))
    add(tr("Angles a are finite Double radians, c = cos(a/2), s = sin(a/2). I2 denotes the identity. Exchanges leave all other amplitudes unchanged. See @ref srcGateCommands for parsing and @ref commands for errors.",
           "Угол a — конечное число Double в радианах, c = cos(a/2), s = sin(a/2). I2 — единичная матрица. При обмене остальные амплитуды сохраняются. Разбор — @ref srcGateCommands, ошибки — @ref commands."))
    gates = {}
    for cls, cli, rule in rows("gates"):
        name, *args = cli.split()
        if name == "phase":
            name = "p"
        if "." in cli:
            args.reverse()
        call = f"{name}({', '.join(args)})"
        gates[cls] = gates[name] = f"`{call}` · `{cli}` · `{rule}`"
        add(f"@section gate_{name} {cls}\n\n{ref(name)} · {ref(cls)}\n\n{gates[name]}")

    add(tr("@page commands CLI commands", "@page commands Команды CLI"))
    add(tr("Use spaces, no parentheses. `help`, `exit` and `circuit` work immediately. Editing, @ref gates, `list`, `draw` and `run` require a circuit (Create a circuit first.). During confirmation answer yes or no. Edits are silent and invalidate the result. Queries require a successful run since the last edit (Run the current circuit first.).",
           "Используйте пробелы без скобок. Сразу доступны `help`, `exit` и `circuit`. Для правок, гейтов (@ref gates), `list`, `draw` и `run` нужна цепь (Create a circuit first.). При подтверждении ответьте yes или no. Правки без вывода сбрасывают результат. Запросы требуют успешного запуска после последней правки (Run the current circuit first.)."))
    add(tr("STATE is a decimal index in [0,2^n) or exactly n bits in quotes or prefixed by 0b. Q is a comma list of distinct indices, least significant first; omission selects all when optional. Typical errors: `Invalid basis index`, `Qubit indices must be distinct`, `Angle must be finite.`, `Specify a gate after INDEX.` For index bounds see @ref edit. Invalid syntax prints picocli usage.",
           "STATE — десятичный индекс от 0 до 2^n исключительно или ровно n бит в кавычках либо с префиксом 0b. Q — различные индексы через запятую от младшего к старшему; по умолчанию берутся все. Типичные ошибки: `Invalid basis index`, `Qubit indices must be distinct`, `Angle must be finite.`, `Specify a gate after INDEX.` Границы индексов — @ref edit. При ошибке синтаксиса picocli выводит подсказку."))
    commands = {}
    for usage, api, en, r in rows("commands"):
        cmd = usage.split()[0]
        handler = {"help": "Console.root", "insert": "GateCommands.indexed",
                   "replace": "GateCommands.indexed"}.get(cmd, "Commands." + cmd)
        commands[cmd] = f"`{usage}` — {tr(en, r)}"
        links = [ref(handler)]
        if api != handler:
            links.append(ref(api))
        if cmd == "histogram":
            links.append("@ref axes")
        add(f"@section cmd_{cmd} {cmd}\n\n{commands[cmd]}\n\n" + " · ".join(links))

    add(tr("@page sources Kotlin source reference", "@page sources Справочник по исходному коду Kotlin"))
    add(tr("Each entry gives its line and Kotlin definition. Read `val` as read-only binding, `var` as mutable and `get()` as computed on access. A primary constructor follows the type name. Parameter defaults follow `=`. Examples using internal or private members apply in their declaring scope. @ref development covers build inputs and tests.",
           "Для каждого объявления даны номер строки и определение Kotlin. `val` запрещает переприсваивание, `var` допускает его, `get()` вычисляет значение при чтении. Первичный конструктор следует за именем типа. Значения по умолчанию стоят после `=`. Примеры для внутренних и приватных членов относятся к области их видимости. Сборка и тесты — @ref development."))
    add(tr("Shared contracts: `require` throws IllegalArgumentException; `check`, `checkNotNull` and `error` throw IllegalStateException. List and array bounds raise IndexOutOfBoundsException. `multiplyExact` raises ArithmeticException on overflow. Unless indicated by writes or callbacks, queries preserve the receiver. All tolerances are finite, absolute and nonnegative.",
           "Общие условия: `require` вызывает IllegalArgumentException; `check`, `checkNotNull` и `error` — IllegalStateException. Выход за границы списка или массива вызывает IndexOutOfBoundsException. Переполнение `multiplyExact` вызывает ArithmeticException. Запросы сохраняют объект, кроме явных записей и вызовов переданных функций. Допуски конечны, абсолютны и неотрицательны."))
    for module in ("src", "cli"):
        add("**" + module + "**\n")
        add("\n".join(f"- @subpage src{p.stem}" for p in inventory if p.parts[0] == module))
    from contracts import describe
    for path, entries in inventory.items():
        stem = path.stem
        info, example, guide = files[stem]
        add(f"@page src{stem} {stem}.kt\n\n`{path}`\n\n`{entries[0][1]}` · @ref sources · @ref {guide}")
        add(info + code(example))
        add("\n".join(f'- @ref {key} "{name} : {line}"' for key, _, name, _, line, _ in entries))
        for key, _, name, kind, line, fragment in entries:
            add(f"@section {key} {name} : {line}")
            add(f"@ref src{stem} · @ref {guide}")
            item = name.split(".")[-1]
            if name in gates:
                add(gates[name])
                if "List<Int>" in fragment:
                    add(f"`{name}(listOf(0, 1, 2))`")
            elif stem == "Commands" and item in commands:
                add(commands[item])
            elif kind in ("KtPrimaryConstructor", "KtSecondaryConstructor", "KtClassInitializer"):
                owner = name.split(".")[-2]
                add(gates.get(owner, f"`{example}`"))
            elif name == stem:
                add(info)
            else:
                add(describe(stem, name, kind, fragment, ru))
            lines = fragment.splitlines()
            body = lines[0] + "\n" + dedent("\n".join(lines[1:]))
            if kind == "KtPrimaryConstructor":
                body = name.split(".")[-2] + " " + body
            add(code(body))
    add(development(tr, inventory, tests))
    return "\n\n".join(result) + "\n"


def development(tr, inventory, tests):
    text = [tr("@page development Developer materials", "@page development Материалы для разработчиков")]
    text.append(tr("Build with @ref start. `./mvnw verify` runs the library suite including @ref comparison. Reinstall before testing the separate CLI. The dependency chain is CLI → circuit and simulator → gate and state → math. Circuit extensions create gates; QASM reads operations without running them. See @ref sources.",
                   "Сборка — @ref start. `./mvnw verify` запускает тесты библиотеки, включая @ref comparison. Перед тестами отдельного CLI переустановите библиотеку. Цепочка зависимостей: CLI → circuit и simulator → gate и state → math. Расширения цепи создают гейты; QASM читает операции без запуска. См. @ref sources."))
    for filename, en, ru in rows("build-inputs"):
        text.append(f"`{filename}` — {tr(en, ru)}")
    summaries = {name: (link, tr(en, ru)) for name, link, en, ru in rows("tests")}
    assert set(summaries) == {p.stem for p in tests}
    for module in ("src", "cli", "research"):
        text.append(f"@section tests_{module} {module}")
        for path in tests:
            if path.parts[0] != module:
                continue
            target, summary = summaries[path.stem]
            test = path.stem if path.stem.endswith("Test") else "ReferenceComparisonTest"
            command = "./mvnw " + ("-f cli/pom.xml " if module == "cli" else "") + f"-Dtest={test} test"
            text.append(f"`{path}`\n\n@ref {target} · {summary}\n\n`{command}`")
    return "\n\n".join(text)
