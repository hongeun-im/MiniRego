package authz

allow if {
    count(1, 2, 3) == 1
}
