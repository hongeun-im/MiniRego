package a
allow if { time.now_ns() > 0 }
p if { data.lib.f(1) == 2 }
r := array.concat([1], [2])
