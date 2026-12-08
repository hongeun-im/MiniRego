package tags

visible contains tag if {
    some tag in input.contains
    tag != "skip#\"draft\""  # ignore this comment
    input.in >= 1.25e+2
}