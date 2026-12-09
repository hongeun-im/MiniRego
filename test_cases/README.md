# Test cases by phase

Each folder holds the test programs for one compiler phase: an easy one, a
difficult one, and one that the phase must reject with an error code. Run
them from the project root with `run.sh` (it creates `.venv` on first use).

| Folder | Phase | Command |
| --- | --- | --- |
| `lexer/` | lexical analysis | `./run.sh --phase lex <file>` |
| `parser/` | syntax analysis | `./run.sh --phase parse <file>` |
| `semantic/` | semantic analysis | `./run.sh --phase sema <file>` |
| `ir/` | three-address code | `./run.sh --phase ir <file>` |

The output goes to standard output; an error goes to standard error as
`<file>:<line>:<col>: error[<code>]: <message>`. Exit code 0 means the
program is accepted, 2 that it has an error. Every code is explained in
[`docs/errors.md`](../docs/errors.md).

To run them all:

```sh
for f in test_cases/lexer/*.rego;    do ./run.sh --phase lex   "$f"; echo "exit=$?"; done
for f in test_cases/parser/*.rego;   do ./run.sh --phase parse "$f"; echo "exit=$?"; done
for f in test_cases/semantic/*.rego; do ./run.sh --phase sema  "$f"; echo "exit=$?"; done
for f in test_cases/ir/*.rego test_cases/ir/ir_errors/*.rego; do ./run.sh --phase ir "$f"; echo "exit=$?"; done
```

## `lexer/`

| File | What it shows | Exit | Output |
| --- | --- | --- | --- |
| `easy.rego` | keywords, identifiers, `:=`, `==`, strings, a number, brackets | 0 | 24 lines, one token per line: `line:col  KIND  'text'`, ending with `8:2  EOF  ''` |
| `difficult.rego` | `contains` and `in` as keywords (`3:9 CONTAINS`, `4:14 IN`) and as plain names (`4:23 IDENT 'contains'`, `6:11 IDENT 'in'`); a string with escaped quotes and a `#` inside (`5:12 STRING '"skip#\\"draft\\""'`); a comment that is skipped; the number `1.25e+2` | 0 | 23 lines |
| `LEX002.rego` | a string that is not closed before the end of the line | 2 | `test_cases/lexer/LEX002.rego:3:9: error[LEX002]: non-terminated string` |

The token kinds come from the parser's contextual lexer, so a keyword is
`IDENT` where only a name can appear. Newlines are not listed, and `EOF` is
placed after the last token, so a comment at the end of the file is not
counted (`opa` has no token listing to compare with; #65).

## `parser/`

| File | What it shows | Exit | Output |
| --- | --- | --- | --- |
| `easy.rego` | a default rule and a rule with a two-line body | 0 | see below |
| `difficult.rego` | a function rule with arithmetic, parentheses and unary minus, and an `else` | 0 | see below |
| `SYN001.rego` | a parenthesis closed with `]` | 2 | `test_cases/parser/SYN001.rego:3:20: error[SYN001]: unexpected RBRACK ']' (expected one of: PIPE, RPAREN)` |

`easy.rego`:

```text
Module(package=data.authz)
├─ Rule(default, complete: allow := false)
└─ Rule(complete: allow)
   ├─ Expr input.method == "GET"
   └─ Expr input.path[0] == "public"
```

`difficult.rego`, where the parentheses in the output show the operator
precedence (`*` before `+`):

```text
Module(package=data.pricing)
└─ Rule(function: quote(base) := [base + (2 * (base - 1)), -base])
   ├─ Expr input.tier == "gold"
   └─ else := [0] { input.trial }
```

In `SYN001.rego` the parser is inside `( ... ` and only `)` (or the set
operator `|`) can come next, which the error lists.

## `semantic/`

| File | What it shows | Exit | Output |
| --- | --- | --- | --- |
| `easy.rego` | each rule and expression gets a type | 0 | see below |
| `difficult.rego` | a partial set rule, a function rule and a rule using both; local variables get the type of what they are bound to | 0 | see below |
| `SEM013.rego` | `upper` takes a string, but `length` is a number (`count` returns a number) | 2 | `test_cases/semantic/SEM013.rego:6:10: error[SEM013]: upper: invalid argument(s): have (number), want (string)` |

`easy.rego`:

```text
Rule allow: boolean
Rule allow: boolean
  Expr input.method == "GET" : boolean
  Expr input.path[0] == "public" : boolean
```

`difficult.rego`:

```text
Rule eligible: boolean
  Expr tags := tagset : boolean
  Expr total := size(tags) : boolean
  Expr total >= 2 : boolean
  local tags : set
  local total : number
Rule size: number
  local xs : any
Rule tagset: set
  Expr some tag in input.tags : any
  local tag : any
```

`sema` runs the symbol table, name resolution and type checking; any of them
can report an error (`SEM001` to `SEM020`).

## `ir/`

| File | What it shows | Exit | Output |
| --- | --- | --- | --- |
| `easy.rego` | one rule with a constant value | 0 | 26 lines of TAC |
| `difficult.rego` | a default rule and a rule whose body reads `input` | 0 | 204 lines of TAC |
| `IR001.rego` | `some slot` declares `slot`, but nothing gives it a value before `slot >= 1` uses it | 2 | `test_cases/ir/IR001.rego:5:5: error[IR001]: variable slot has no ground binding` |
| `ir_errors/huge_number.rego` | `1e999` cannot be represented as a number | 2 | `test_cases/ir/ir_errors/huge_number.rego:3:6: error[IR001]: non-finite numeric literal` |

Lines to look at in `easy.rego` (`priority := 7`):

```text
    *t_5 = 7                                                # the value 7 is stored on the heap
    if entry == "data.signals.priority" goto rule_priority  # the rule is entered by its full name
    answer_1 = k_3                                          # the rule's answer is that value
    result = answer_1
```

In `difficult.rego`, the two body lines become a loop over `input`
(`scan_7: ...`) with one test and `goto` per condition, such as
`if t_24 != "method" goto scan_7` and `if t_27 != "GET" goto scan_7`.

`ir_errors/` also holds `before.txt` and `expected.txt`, copied from the
same case in `test-history/cases/ir_errors/` (where the current recorded
output is `expected.29db8b6.txt`); they are not inputs.

## How this differs from `test-history/`

`test-history/` is the regression history: one case per GitHub issue or
change, each with the commit that fixed it and the output before and after,
checked by `test-history/run.py` (see
[`test-history/README.md`](../test-history/README.md)). The cases here are
inputs to run by hand, one phase at a time, to see what each phase produces.
