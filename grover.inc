val search = Circuit(3) {
    for (q in 0..2) h(q)
    repeat(2) {
        x(1); mcz(0, 1, 2); x(1)
        for (q in 0..2) h(q)
        for (q in 0..2) x(q)
        mcz(0, 1, 2)
        for (q in 0..2) x(q)
        for (q in 0..2) h(q)
    }
}
println(StateVectorSimulator().run(search).probability("101"))
