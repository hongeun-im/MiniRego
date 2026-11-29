package authz

import data.lib.roles as r
import input.user
import rego.v1

default allow := false

allow if user.admin

allow if r.is_admin(user)

deny contains msg if {
    not allow
    msg := "denied"
}

port[name] := p if {
    some name
    p := input.ports[name]
}

double(x) := x * 2

double(x) := 0 if x == null
