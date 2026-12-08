package grades

default best_grade := "fail"

best_grade := "distinction" if {
    some score in input.scores
    score >= 90
} else := "pass" if {
    some score in input.scores
    score >= 60
}

passing_students contains name if {
    some name, score in input.scores
    score >= 60
}