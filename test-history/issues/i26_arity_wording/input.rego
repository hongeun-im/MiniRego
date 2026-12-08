package a

f(x) := x

allow if {
    f(1, 2) == 1
    count(1, 2, 3) == 1
}
