import to.north.yesterday.circuit.Circuit
import to.north.yesterday.circuit.CircuitDrawingStyle
import to.north.yesterday.circuit.extensions.*
import to.north.yesterday.gate.PauliXGate
import to.north.yesterday.qasm.OpenQasm3
import to.north.yesterday.simulator.StateVectorSimulator
import to.north.yesterday.state.StateVector
import java.io.File
import java.util.Locale
import kotlin.math.PI

val pair = Circuit(3)
println("qubits=${pair.qubitCount}, gates=${pair.size}")

pair.rx(PI / 3, 0)
pair.cx(control = 0, target = 1)
println(pair[1].qubits)

val draft = pair.copy()
val view = draft.operations
draft.insert(1, PauliXGate, 2)
println("original=${pair.size}, copy=${view.size}")
draft.replace(1, PauliXGate, 1)
println(draft.removeAt(1).qubits)
draft.clear()
println("original=${pair.size}, copy=${view.size}")

println(pair.draw(maxWidth = 72))
val unicode = pair.draw(CircuitDrawingStyle.UNICODE)

val simulator = StateVectorSimulator()
val result = simulator.run(pair)
println("states=${result.size}, bytes=${StateVector.estimatedBytes(3)}")
fun decimal(x: Double) = String.format(Locale.US, "%.3f", x)
val variant = pair.copy()
variant.x(2)
val changed = simulator.run(variant)
println(decimal(result.probability("100")))
println(decimal(changed.probability("100")))

val a = result.amplitude("011")
println("re=${decimal(a.real)}, im=${decimal(a.imaginary)}")
println(decimal(result.probability(3)))
println(result.format(decimals = 3, includeZeroStates = false))

for (q in listOf(listOf(2), listOf(0, 2), listOf(2, 0))) {
    val p = result.marginalProbabilities(q)
    println("$q: " + p.joinToString { decimal(it) })
}

val counts = result.sample(1000, 42L, listOf(0, 2))
println(counts.toSortedMap())
val copy = result.stateVector()
val bit = copy.measure(0)
println(copy.measure(1) == bit)
println(decimal(result.probability("011")))

println(result.histogram(height = 4, qubits = listOf(0, 2),
    includeZeroStates = false, maxWidth = 72))

val text: String = OpenQasm3.export(pair)
val file = File("target/pair.qasm")
file.writeText(text)
println(file.readText() == text)
