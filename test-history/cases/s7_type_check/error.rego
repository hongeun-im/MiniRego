package authz

allow if {
    count(5)
    "a" + 1
    s := "x"
    s * 2
    upper(10)
    -"y" == 1
    blocked + 1
}

blocked contains u if {
    some u in input.users
}

n := 3

bad if count(n) == 1
