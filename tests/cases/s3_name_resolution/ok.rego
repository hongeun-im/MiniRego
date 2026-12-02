package authz

import data.lib as l

default allow := false

allow if {
    some role in input.user.roles
    data.admins[role]
}

allow if {
    x := input.items[i]
    [a, _] = x.pair
    count(input.items) > i
    a == "ok"
    l.check(x)
    double(i) == 4
}

names contains n if {
    n := lower(input.users[_].name)
    startswith(n, "a")
}

double(x) := x * 2
