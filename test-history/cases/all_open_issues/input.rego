# One policy for the issues open on 2026-11-29 that input can show (#10, #13, #16).
package open.issues

import data.lib as l

default allow := false

# #10: calls on dotted names
allow if { time.now_ns() > 0 }

allow if { l.f(1) == 2 }

total := array.concat([1], [2])

# #13: `contains` is IDENT here, in the tokens as well as in the AST
allow if { contains == 1 }

# #16: a body line starting with "else" keeps its Expr prefix
allow if { elsewhere == 1 }

# #4: head keys (partial set / partial object) and a real else clause
names contains n if { some n in input.names }

roles[k] := 1 if { k := "admin" }

level := 1 if { false } else := 2 if { true } else { 3 }
