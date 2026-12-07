package a

allow if {
    some x
    x := 1
}

f(y) := z if {
    y := 1
    z := 2
}
