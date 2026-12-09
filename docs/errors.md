# Errors

Every error MiniRego can report. Each one is printed on its own line:

```
<file>:<line>:<col>: error[<code>]: <message>
```

and the program exits with code 2. Lexical errors are all reported (the whole
file is scanned first, and nothing is parsed if there is one); the syntax phase
stops at its first error; the semantic phases report every error they find,
sorted by position. Exit code 1 means the compiler itself failed (a bug), and is never
caused by the input program.

The messages are defined in [`errors.py`](../errors.py) (`MESSAGES`). Each
code has a program that triggers it in
[`test-history/cases/error_codes/`](../test-history/cases/error_codes/) (`<code>.rego`),
and the test case `error_codes` checks that this table, `MESSAGES` and those
programs stay in sync.

```sh
./.venv/bin/python cli.py test-history/cases/error_codes/SEM007.rego --emit types
```

This file covers error codes only. Test cases and the regression cases of past
issues are described in [`test-history/README.md`](../test-history/README.md).

## Lexical analysis (`LEX`)

| Code | Message | Cause | Example |
| --- | --- | --- | --- |
| LEX001 | `illegal character '@'` | a character that starts no token | `allow if input.user == @admin` |
| LEX002 | `non-terminated string` | a `"` string that does not end on its line | `msg := "hello` |
| LEX003 | `file is not UTF-8 text` | the file is not valid UTF-8; the position is the first bad byte | a Latin-1 `é` (byte `0xE9`) |
| LEX004 | `illegal escape sequence \q in string` | a `\` in a string not followed by one of `" \ / b f n r t` or `u` and four hex digits; the position is the `\` | `msg := "a\qb"` |

## Syntax analysis (`SYN`)

| Code | Message | Cause | Example |
| --- | --- | --- | --- |
| SYN001 | `unexpected RBRACE '}' (expected one of: ...)` | a token, or the end of the file (`EOF`), where the grammar does not allow it; lists up to 10 tokens that would fit. An empty file is `unexpected EOF (expected one of: NL, PACKAGE)`. Rego syntax outside the MiniRego subset is also reported here. | `x := }` |
| SYN002 | `nesting too deep (more than 200 levels)` | the parse tree is nested deeper than 200 levels; rejected before the later phases, which walk the tree recursively | `x := [[[[ … 1 … ]]]]` with 200 `[` |
| SYN003 | `else keyword cannot be used for rule name` | a rule named after a Rego keyword (`as contains else every false if in not null some true with`). A line starting with `else` is not joined to the rule above it, so `else := 2` on its own line is reported here | `else := 2` on its own line |
| SYN004 | `integer literal too long (4301 digits, at most 4300)` | an integer with more digits than Python converts by default (`sys.get_int_max_str_digits()`, 4300); the position is the number | `x := 111…1` with 4301 digits |

## Semantic analysis (`SEM`)

`<path>` is the rule's full name, `data.<package>.<name>`.

### Symbol table

| Code | Message | Cause | Example |
| --- | --- | --- | --- |
| SEM001 | `multiple default rules <path> found` | every `default` after the first for the same rule (one error each) | `default allow := false` and `default allow := true` |
| SEM002 | `conflicting rules <path> found (<kind> and <kind>)` | one name defined as two kinds of rule (complete, partial_set, partial_object, function) | `users contains "alice"` and `users := ["bob"]` |
| SEM003 | `conflicting rules <path> found (arity <n> and <m>)` | one function defined with two numbers of arguments | `f(x) := x` and `f(x, y) := x + y` |
| SEM014 | `rules must not shadow input (use a different rule name)` | a rule named `input` or `data` | `input := 1` (as a rule) |
| SEM016 | `import must not shadow import input.user` | two imports bound to the same name | `import input.user` and `import data.accounts.user` |
| SEM017 | `rule user conflicts with import input.user` | a rule with the same name as an import | `import input.user` and `user := 1` |

### Name resolution

| Code | Message | Cause | Example |
| --- | --- | --- | --- |
| SEM004 | `var x assigned above` | a second declaration of a variable first declared with `:=` in the same body | `x := 1` then `x := 2` |
| SEM005 | `var x declared above` | a second declaration of a variable first declared with `some` in the same body | `some x` then `some x` |
| SEM006 | `variables must not shadow input (use a different variable name)` | declaring a local named `input` or `data` | `input := 1` |
| SEM007 | `var x is undeclared` | a variable that no rule, import, argument, `some`, `:=` or `=` declares, and that is not a key of a ref outside `not` (a body line `input.xs[i]` binds `i`, `not input.xs[m]` does not) | `user == "admin"`, `not input.xs[m]` |
| SEM008 | `undefined ref: a.b` | a reference whose first name is not declared | `users.admin == true` |
| SEM009 | `function <path> used without arguments` | a function rule used as a value | `f == 1` |
| SEM010 | `undefined function f` | a call to a name that is neither a built-in nor a function rule | `is_admin(input.user)` |
| SEM011 | `count: arity mismatch (have 3 arguments, want 1)` | a built-in called with the wrong number of arguments | `count(1, 2, 3)` |
| SEM012 | `function <path> has arity 1, got 2 arguments` | a function rule called with the wrong number of arguments | `f(1, 2)` for `f(x) := x` |
| SEM015 | `args must not shadow data (use a different variable name)` | a function argument named `input` or `data` | `f(data) := 1` |
| SEM018 | `var x referenced above` | `:=` on a variable that an earlier line of the same body already used | `x == 1` then `x := 2` |
| SEM019 | `arg y redeclared` | `:=` or `some` on a function argument | `f(y) := z if { y := 1 ... }` |

### Type checking

| Code | Message | Cause | Example |
| --- | --- | --- | --- |
| SEM013 | `upper: invalid argument(s): have (number), want (string)` | a built-in or operator applied to arguments of the wrong type; `want` lists every accepted signature | `upper(10)`, `"a" + 1` |
| SEM020 | `match error: left number, right string` | `=` or `==` between two values whose types can never be equal (`!=` and `<` etc. accept any types, as in OPA) | `1 = "a"`, `1 == "a"` |

## Intermediate representation (`IR`)

Only with `--emit ir`, after the semantic phases found no error.

| Code | Message | Cause | Example |
| --- | --- | --- | --- |
| IR001 | `recursive rules: allow -> admin -> allow` | the program cannot be turned into three-address code; the message says why (rules that depend on each other in a cycle, a number too large to represent, a construct the IR does not support yet such as an object literal) | `allow if admin` and `admin if allow`, `x := 1e999`, `x := {"a": 1}` |

## Reading the input (`IO`)

Printed without a line and column, since no text has been read:
`<file>: error[IO001]: cannot read file: <reason>`. The exit code is 2.

| Code | Message | Cause | Example |
| --- | --- | --- | --- |
| IO001 | `cannot read file: No such file or directory` | the file does not exist, is a directory, or cannot be read (the reason is the operating system's) | `./run.sh --phase lex missing.rego` |

## Not program errors

Command line errors (unknown option, missing file name) are printed by
`argparse` without a code and also exit with 2.
