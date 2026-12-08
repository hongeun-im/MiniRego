package pricing

quote(base) := [base + 2 * (base - 1), -base] if {
    input.tier == "gold"
} else := [0] if input.trial