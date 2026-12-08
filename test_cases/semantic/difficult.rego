package dispatch

eligible if {
    tags := tagset
    total := size(tags)
    total >= 2
}

size(xs) := count(xs)

tagset contains tag if {
    some tag in input.tags
}
