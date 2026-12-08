package a

f(x) := "s"

allow if 1 == "a"

deny if {
    x := 1
    x == "b"
}

more if {
    count([1]) == "a"
    f(1) == 1
    [1] == {"a": 1}
}

ok if {
    1 != "a"
    1 < "a"
    input.x == 1
    y := 2
    y == 2
}
