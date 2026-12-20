from pathlib import Path
from textwrap import dedent

FORMULAS = {
    "Complex": r"z=x+iy,\qquad \bar z=x-iy,\qquad |z|^2=z\bar z=x^2+y^2,\qquad z=re^{i\theta}.",
    "ComplexVector": r"\langle u,v\rangle=\sum_j\bar u_jv_j,\qquad \|v\|_2=\sqrt{\langle v,v\rangle},\qquad \widehat v=\frac{v}{\|v\|_2}\quad(v\ne0).",
    "ComplexMatrix": r"(AB)_{ij}=\sum_k A_{ik}B_{kj},\qquad (A^\dagger)_{ij}=\overline{A_{ji}},\qquad A\otimes B=(A_{ij}B)_{ij}.",
    "MatrixGate": r"U\in\mathbb{C}^{2^k\times 2^k},\qquad U^\dagger U=I_{2^k},\qquad \alpha'_r=\sum_{j=0}^{2^k-1}U_{rj}\alpha_j.",
    "StateVector": r"\dim\mathcal H=2^n,\qquad M(n)=2\cdot 8\cdot 2^n\ \mathrm{bytes},\qquad 1\le n\le30.",
    "ProbabilityHistogram": r"h_j=\left\lfloor H\,P(j)+\frac12\right\rfloor,\qquad 0\le h_j\le H.",
    "StateVectorSimulator": r"\lvert\psi_{\mathrm{out}}\rangle=U_m\cdots U_2U_1\lvert0\rangle^{\otimes n}.",
}


def rows(name):
    return [line.split("|") for line in Path(f"documentation/{name}.txt").read_text().splitlines()]


def reference(lang, inventory, code):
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
    add(tr(r"Use finite angles in radians. Kotlin takes the angle first, the CLI takes the target first. Below, @f$a,b,t\in\{0,1\}@f$ are bits, @f$I_d@f$ is the identity of order d and @f$\oplus@f$ denotes XOR.",
           r"Задавайте конечные углы в радианах. В Kotlin первым идёт угол, в CLI — целевой кубит. Здесь @f$a,b,t\in\{0,1\}@f$ — биты, @f$I_d@f$ — единичная матрица порядка d, @f$\oplus@f$ — сложение по модулю два."))
    add(r"@f[ c=\cos\frac{\theta}{2},\qquad s=\sin\frac{\theta}{2},\qquad x=(x_1,\ldots,x_k),\quad k\geq 0. @f]")
    add(tr("For MCX and MCZ, x lists the k control bits. With no controls the empty product is one and the identity block is omitted. See @ref srcGateCommands and @ref commands.",
           "В MCX и MCZ вектор x содержит k управляющих битов. Без управляющих битов пустое произведение равно единице, а единичный блок отсутствует. См. @ref srcGateCommands и @ref commands."))
    gates = {}
    for cls, cli, matrix, action in rows("gates"):
        name, *args = cli.split()
        if name == "phase":
            name = "p"
        if "." in cli:
            args.reverse()
        call = f"{name}({', '.join(args)})"
        gates[cls] = gates[name] = f'@ref gate_{name} "{tr("Matrix and action", "Матрица и действие")}"'
        add(f"@section gate_{name} {cls}")
        add(rf"@f[ {matrix},\qquad {action}. @f]")
        add(f"@b Kotlin: `{call}` &emsp; @b CLI: `{cli}`")
        add(tr("Source: ", "Код: ") + ref(name) + " · " + ref(cls))

    add(tr("@page commands CLI commands", "@page commands Команды CLI"))
    add(tr("Use spaces, no parentheses. `help`, `exit` and `circuit` work immediately. Editing, @ref gates, `list`, `draw` and `run` require a circuit (Create a circuit first.). During confirmation answer yes or no. Edits are silent and invalidate the result. Queries require a successful run since the last edit (Run the current circuit first.).",
           "Используйте пробелы без скобок. Сразу доступны `help`, `exit` и `circuit`. Для правок, гейтов (@ref gates), `list`, `draw` и `run` нужна цепь (Create a circuit first.). При подтверждении ответьте yes или no. Правки без вывода сбрасывают результат. Запросы требуют успешного запуска после последней правки (Run the current circuit first.)."))
    add(tr(r"STATE is a decimal index @f$0\le j<2^n@f$ or exactly n bits in quotes or prefixed by 0b. Q is a comma list of distinct indices, least significant first; omission selects all when optional. Typical errors: `Invalid basis index`, `Qubit indices must be distinct`, `Angle must be finite.`, `Specify a gate after INDEX.` For index bounds see @ref edit. Invalid syntax prints picocli usage.",
           r"STATE — десятичный индекс @f$0\le j<2^n@f$ или ровно n бит в кавычках либо с префиксом 0b. Q — различные индексы через запятую от младшего к старшему; по умолчанию берутся все. Типичные ошибки: `Invalid basis index`, `Qubit indices must be distinct`, `Angle must be finite.`, `Specify a gate after INDEX.` Границы индексов — @ref edit. При ошибке синтаксиса picocli выводит подсказку."))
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
    add(tr("The printed reference lists signatures and line numbers. Open the matching HTML entry for the implementation. Read `val` as read-only binding, `var` as mutable and `get()` as computed on access. A primary constructor follows the type name. Parameter defaults follow `=`. Examples using internal or private members apply in their declaring scope.",
           "В печатном справочнике приведены сигнатуры и номера строк. Реализации доступны в соответствующем разделе HTML. `val` запрещает переприсваивание, `var` допускает его, `get()` вычисляет значение при чтении. Первичный конструктор следует за именем типа. Значения по умолчанию стоят после `=`. Примеры для внутренних и приватных членов относятся к области их видимости."))
    add(tr("Shared contracts: `require` throws IllegalArgumentException; `check`, `checkNotNull` and `error` throw IllegalStateException. List and array bounds raise IndexOutOfBoundsException. `multiplyExact` raises ArithmeticException on overflow. Unless indicated by writes or callbacks, queries preserve the receiver. All tolerances are finite, absolute and nonnegative.",
           "Общие условия: `require` вызывает IllegalArgumentException; `check`, `checkNotNull` и `error` — IllegalStateException. Выход за границы списка или массива вызывает IndexOutOfBoundsException. Переполнение `multiplyExact` вызывает ArithmeticException. Запросы сохраняют объект, кроме явных записей и вызовов переданных функций. Допуски конечны, абсолютны и неотрицательны."))
    for module in ("src", "cli"):
        add(f"`{module}/`")
        add("\n".join(f"- @subpage src{p.stem}" for p in inventory if p.parts[0] == module))
    from contracts import describe
    for path, entries in inventory.items():
        stem = path.stem
        info, example, guide = files[stem]
        add(f"@page src{stem} {stem}.kt\n\n`{path}`\n\n`{entries[0][1]}` · @ref sources · @ref {guide}")
        add(info)
        if stem in FORMULAS:
            add(rf"@f[ {FORMULAS[stem]} @f]")
        add(code(example))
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
    return "\n\n".join(result) + "\n"
