# Errors

Every error MiniRego can report. Each one is printed on its own line:

```
<file>:<line>:<col>: error[<code>]: <message>
```

and the program exits with code 2. The lexical and syntax phases stop at the
first error; the semantic phases report every error they find, sorted by
position. Exit code 1 means the compiler itself failed (a bug), and is never
caused by the input program.

The messages are defined in [`errors.py`](../errors.py) (`MESSAGES`). Each
code has a program that triggers it in
[`tests/cases/error_codes/`](../tests/cases/error_codes/) (`<code>.rego`),
and the test case `error_codes` checks that this table, `MESSAGES` and those
programs stay in sync.

```sh
./.venv/bin/python cli.py tests/cases/error_codes/SEM007.rego --emit types
```

## Lexical analysis (`LEX`)

| Code | Message | Cause | Example |
| --- | --- | --- | --- |
| LEX001 | `illegal character '@'` | a character that starts no token | `allow if input.user == @admin` |
| LEX002 | `non-terminated string` | a `"` string that does not end on its line | `msg := "hello` |
| LEX003 | `file is not UTF-8 text` | the file is not valid UTF-8; the position is the first bad byte | a Latin-1 `é` (byte `0xE9`) |

## Syntax analysis (`SYN`)

| Code | Message | Cause | Example |
| --- | --- | --- | --- |
| SYN001 | `unexpected RBRACE '}' (expected one of: ...)` | a token, or the end of the file (`EOF`), where the grammar does not allow it; lists up to 10 tokens that would fit. An empty file is `unexpected EOF (expected one of: NL, PACKAGE)`. Rego syntax outside the MiniRego subset is also reported here. | `x := }` |

## Semantic analysis (`SEM`)

`<path>` is the rule's full name, `data.<package>.<name>`.

### Symbol table

| Code | Message | Cause | Example |
| --- | --- | --- | --- |
| SEM001 | `multiple default rules <path> found` | every `default` after the first for the same rule (one error each) | `default allow := false` and `default allow := true` |
| SEM002 | `conflicting rules <path> found (<kind> and <kind>)` | one name defined as two kinds of rule (complete, partial_set, partial_object, function) | `users contains "alice"` and `users := ["bob"]` |
| SEM003 | `conflicting rules <path> found (arity <n> and <m>)` | one function defined with two numbers of arguments | `f(x) := x` and `f(x, y) := x + y` |

### Name resolution

| Code | Message | Cause | Example |
| --- | --- | --- | --- |
| SEM004 | `var x assigned above` | `:=` on a variable already declared in the same body | `x := 1` then `x := 2` |
| SEM005 | `var x declared above` | `some` on a variable already declared in the same body | `some x` then `some x` |
| SEM006 | `variables must not shadow input (use a different variable name)` | declaring a local named `input` or `data` | `input := 1` |
| SEM007 | `var x is undeclared` | a variable that no rule, import, argument, `some`, `:=` or `=` declares | `user == "admin"` |
| SEM008 | `undefined ref: a.b` | a reference whose first name is not declared | `users.admin == true` |
| SEM009 | `function <path> used without arguments` | a function rule used as a value | `f == 1` |
| SEM010 | `undefined function f` | a call to a name that is neither a built-in nor a function rule | `is_admin(input.user)` |
| SEM011 | `count: arity mismatch (have 3 arguments, want 1)` | a built-in called with the wrong number of arguments | `count(1, 2, 3)` |
| SEM012 | `function <path> has arity 1, got 2 arguments` | a function rule called with the wrong number of arguments | `f(1, 2)` for `f(x) := x` |

### Type checking

| Code | Message | Cause | Example |
| --- | --- | --- | --- |
| SEM013 | `upper: invalid argument(s): have (number), want (string)` | a built-in or operator applied to arguments of the wrong type; `want` lists every accepted signature | `upper(10)`, `"a" + 1` |

## Intermediate representation (`IR`)

Only with `--emit ir`, after the semantic phases found no error.

| Code | Message | Cause | Example |
| --- | --- | --- | --- |
| IR001 | `recursive rules: allow -> admin -> allow` | the program cannot be turned into three-address code; the message says why (rules that depend on each other in a cycle, a number too large to represent) | `allow if admin` and `admin if allow`, `x := 1e999` |

## Not program errors

These are printed without a code and also exit with 2, since the program was
not given:

- `<file>: cannot read file: <reason>`: the file does not exist or cannot be read.
- command line errors (unknown option, missing file name), printed by `argparse`.
