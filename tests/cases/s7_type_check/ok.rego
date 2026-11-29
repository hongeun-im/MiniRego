package authz

default limit := 10

limit := 20 if input.premium

allow if {
    n := count(input.items)
    n + 1 <= limit
    name := concat("-", ["a", "b"])
    upper(name) != ""
    total := sum([1, 2, 3]) * 2
    total > 0
    count(blocked) == 0
}

blocked contains u if {
    some u in input.users
    u.banned
}

msg := sprintf("%d items", [count(input.items)])
