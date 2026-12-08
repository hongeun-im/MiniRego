package a

f(x) := x

allow if data.a.f(1, 2) == 1

ok if data.a.f(1) == 1

other if data.b.g(1, 2) == 1
