package a

obj := {"role": "admin", "level": 3}
o := {}
nested := {"a": [1, {"b": 2}], 3: null}

allow if { input.x == {"a": 1} }
allow if {x}
f({"k": v}) := v
g if {
    {"user": u} = input
    u.name == "x"
    n := count({"a": 1})
}
x := 1
