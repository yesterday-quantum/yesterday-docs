import to.north.yesterday.circuit.Circuit
import to.north.yesterday.circuit.extensions.*
import to.north.yesterday.gate.PauliXGate
import to.north.yesterday.simulator.StateVectorSimulator

val c = Circuit(3) { h(0) }
val draft = c.copy()
draft.insert(0, PauliXGate, 2)
draft.removeAt(0)
draft.replace(0, PauliXGate, 0)
val r = StateVectorSimulator().run(draft)
for (q in listOf(listOf(0, 2), listOf(2, 0))) {
    println(r.marginalProbabilities(q).contentToString())
    println(r.sample(8, 42L, q))
}
println(r.stateVector().measure(0))
println(r.probability("001"))
