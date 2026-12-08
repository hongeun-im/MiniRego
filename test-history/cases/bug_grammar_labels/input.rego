package check

# #7: head value and array items accept expressions
sum := 1 + 2
pair := [1 + 1, 2 * 3]

# #8: negative number as head value and array item
neg := -1
negs := [-1, -2]

# #10: calls on dotted names
allow if { time.now_ns() > 0 }
joined := array.concat([1], [2])

# #16: body line starting with "else" keeps its "Expr" prefix
allow if { elsewhere == 1 }

# #9 (undecided): uncomment to see the current parse error
# obj := {"role": "admin"}
