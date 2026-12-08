package authz

allow if {
    is_admin(input.user)
}
