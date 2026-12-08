package authz

f(x) := x

allow if {
    f(1, 2) == 1
}
