from pathlib import Path


contracts = {}
for row in Path("documentation/contracts.txt").read_text().splitlines():
    keys, call, en, ru = row.split("|")
    for key in keys.split():
        contracts[key] = (call, en, ru)


def describe(stem, name, kind, fragment, ru):
    item = name.split(".")[-1]
    if kind == "KtPropertyAccessor":
        name, item = name.rsplit(".", 1)[0], name.split(".")[-2]
    spec = contracts.get(name, contracts.get(item))
    if not spec:
        raise ValueError(name)
    call, en, russian = spec
    if kind == "KtNamedFunction":
        if name == "ComplexStorage.set" and "re:" in fragment:
            call = "set(0, 1.0, 0.0)"
        if item in ("plus", "minus", "times", "div", "multiplyInPlace"):
            for param, arg in [("Double", "2.0"), ("ComplexMatrix", "matrix"),
                               ("ComplexVector", "vector"), ("Complex", "Complex.ONE")]:
                if ": " + param + ")" in fragment:
                    call = call.replace("operand", arg)
        if item in ("get", "probability", "amplitude") and ": String)" in fragment:
            call = item + '("00")'
        if item == "sample":
            call = ("sample(8, 42L, listOf(0))" if "qubits:" in fragment else
                    "sample(8, 42L)" if "seed:" in fragment else
                    "sample(8)" if "shots:" in fragment else "sample()")
        if "maxWidth:" in fragment and stem in ("Circuit", "SimulationResult"):
            call = item + "(maxWidth = 80)"
        elif name == "Circuit.draw" and "style:" in fragment:
            call = "draw(CircuitDrawingStyle.ASCII)"
    return (russian if ru else en) + (f" `{call}`" if call else "")
