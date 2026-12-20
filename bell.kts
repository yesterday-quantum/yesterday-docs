import to.north.yesterday.circuit.Circuit
import to.north.yesterday.circuit.extensions.*
import to.north.yesterday.simulator.StateVectorSimulator

val bell = Circuit(2) { h(0); cx(0, 1) }
val r = StateVectorSimulator().run(bell)
println(bell.draw())
println(r.format(6, false))
println(r.histogram(height = 2))
println(r.sample(1024, 42L).toSortedMap())
