package authz

allow if {
    x := 1
    x := 2
    y == 1
    foo.bar == 1
    nosuch(1)
    count(1, 2, 3)
    f(1, 2)
    input := 3
}

f(x) := x
