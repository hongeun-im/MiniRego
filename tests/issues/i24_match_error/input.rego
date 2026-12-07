package a

allow if {
    1 = "a"
    x := 1
    x = "b"
}

ok if {
    y := 1
    y = 2
    input.z = "s"
}
