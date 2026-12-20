val dj = Circuit(4) {
    x(3)
    for (q in 0..3) h(q)
    cx(0, 3); cx(2, 3)
    for (q in 0..2) h(q)
}
val inputs = StateVectorSimulator().run(dj)
println(inputs.marginalProbabilities(listOf(0, 1, 2))[5])
