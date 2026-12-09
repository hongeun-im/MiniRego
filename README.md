# MiniRego

MiniRego compiles a subset of Rego (the OPA policy language) to classical three-address code (TAC). Its Python front end uses the LALR parser from [Lark](https://github.com/lark-parser/lark).

## Running

Use Python 3.10 or later. Running the tests with `--history` or `--at` needs 3.10.12, 3.11.4, 3.12 or later, because the test runner unpacks old commits with `tarfile.extractall(filter="data")`. Run the setup commands from the project root, where `run.sh` and `cli.py` are located. The source file must be UTF-8; a leading byte order mark (BOM) is accepted and ignored. Both `myfile.src` and `policy.rego` are valid filenames.

### Linux, macOS, or WSL

`run.sh` sets itself up: the first time it runs, it creates `.venv` beside the script and installs `requirements.txt` into it (this needs `python3` and network access once). To do the same by hand:

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
```

Run one command for the phase you want. Replace `myfile.src` with your policy path.

```sh
./run.sh --phase lex   myfile.src    # tokens (--emit tokens)
./run.sh --phase parse myfile.src    # abstract syntax tree (--emit ast)
./run.sh --phase sema  myfile.src    # type-checking results (--emit types)
./run.sh --phase ir    myfile.src    # three-address code (--emit ir)
```

The wrapper takes exactly `--phase PHASE SOURCE`. It finds `cli.py` beside the script and runs it with `.venv/bin/python` beside the script, so the virtual environment does not need to be active. If `.venv` is missing or cannot import Lark, the wrapper first creates it with `python3 -m venv` and installs `requirements.txt`, printing its progress to standard error only, so standard output still holds just the phase output. If `python3` is missing, the virtual environment cannot be created, or the install fails (for example without network access), it prints one line saying so and exits with `1`. Relative source paths start in your current directory. Quote paths that contain spaces.

Each phase runs its prerequisites. `sema` builds the symbol table, resolves names, and checks types. `ir` prints the TAC listing after semantic analysis succeeds.

### Running `cli.py` directly

In **Windows Command Prompt**, run these setup commands from the project root.

```bat
py -3 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
```

With the virtual environment active on any platform, choose the output you want.

| Output | Command |
| --- | --- |
| Token stream | `python cli.py --emit tokens myfile.src` |
| Abstract syntax tree | `python cli.py --emit ast myfile.src` |
| Symbol table | `python cli.py --emit symbols myfile.src` |
| Resolved names | `python cli.py --emit names myfile.src` |
| Type-checking results | `python cli.py --emit types myfile.src` |
| Three-address code | `python cli.py --emit ir myfile.src` |

`python cli.py myfile.src` prints the AST by default. `--tokens` is shorthand for `--emit tokens`.

To use `run.sh` on Windows, follow the WSL instructions above or run `sh ./run.sh --phase lex myfile.src` in Git Bash with `python3` and the project dependencies installed.

### Tests and diagnostics

There are two test folders:

- `test_cases/`: test programs for each phase (easy, difficult, and one the phase rejects), run by hand with `./run.sh --phase ...`. `test_cases/README.md` lists each input with its command, expected output and exit code.
- `test-history/`: the regression history, one case per GitHub issue or change with the output before and after its fix, checked automatically by `test-history/run.py`. `test-history/README.md` lists the cases and how to run them by commit.

Run the regression tests with the virtual environment active:

```sh
python test-history/run.py
python test-history/run.py --history
```

Phase output goes to standard output. Source diagnostics go to standard error in the format `<file>:<line>:<col>: error[<code>]: <message>`. It reports every lexical error in the file (`LEX001`, `LEX002`, `LEX004`) and then stops without parsing; otherwise it stops at the first syntax error. It reports semantic errors from the phases it ran in line and column order. Invalid UTF-8 produces `LEX003`, and an invalid escape in a string (anything other than `\" \\ \/ \b \f \n \r \t \uXXXX`, such as `"\q"`) produces `LEX004`. A file that cannot be read (missing, a directory, no permission) produces `<file>: error[IO001]: cannot read file: <reason>`, with no line and column. Diagnostic codes are listed in `docs/errors.md`.

```text
policy.rego:2:6: error[SYN001]: unexpected RBRACE '}' (expected one of: FALSE, IDENT, ...)
```

`run.sh` passes through the CLI exit status.

| Exit code | Meaning |
| --- | --- |
| `0` | The selected phase succeeded. |
| `1` | An internal compiler error occurred. The CLI prints a one-line error message. |
| `2` | Invalid invocation, invalid source for the selected phase, or an unreadable input file. The wrapper also uses `2` for missing or extra arguments and unknown phases. |

`lark[interegular]` is required only when checking the grammar with `strict=True`. Running the compiler requires only `lark==1.3.1`.

## Structure

Each phase has its own directory. `run.sh` translates the phase name into a CLI option. `cli.py` reads the source file, connects the phases, and prints the selected output.

```text
run.sh  cli.py  errors.py  rego_ast.py  grammar.lark
lexical/   lexer.py
syntax/    parser.py  ast_builder.py
semantic/  symtab.py  resolver.py  typecheck.py  rego_builtins.py
ir/        __init__.py  generator.py  tac.py
docs/          errors.md (error codes)  AI_USAGE.md
test_cases/    lexer/  parser/  semantic/  ir/   test programs for each phase
test-history/  run.py  cases.py  cases/  issues/  regression history
```

| File | Phase | Input → Output |
| --- | --- | --- |
| `lexical/lexer.py` | lexing | source → token stream (`tokens`, `dump_tokens`) |
| `syntax/parser.py` | parsing | source → Lark parse tree (`parse_tree`) |
| `syntax/ast_builder.py` | AST | parse tree → `rego_ast.Module` (`build_ast`, `dump_ast`) |
| `semantic/symtab.py` | symbol table (S1) | `Module` → `SymbolTable` (`build_symtab`, `dump_symtab`) with the kind, arity, number of definitions, and default for each rule |
| `semantic/resolver.py` | name resolution (S3, S5) | `resolve` attaches `.entry` to resolved variables and calls in rules. `dump_names` displays the bindings. |
| `semantic/typecheck.py` | type checking (S7) | `check_types` annotates rules and checked expressions with `.type`. `dump_types` displays rule, body-expression, and local-variable types. |
| `semantic/rego_builtins.py` | semantic support | Arity and type tables used by the resolver and type checker |
| `ir/generator.py` | IR generation | Analyzed `Module` and symbol table → TAC `Program` (`generate_ir`) |
| `ir/tac.py` | TAC | `Code` emits instructions and labels. `Program` stores the listing and rule entry labels. `dump_ir` formats the listing as text. |
| `rego_ast.py` | shared | AST node definitions follow the OPA AST. Syntax analysis builds the tree, semantic analysis annotates it, and IR generation reads it. |
| `errors.py` | shared | Diagnostic codes and messages (`MESSAGES`), `RegoError`, and its subclasses `RegoLexError` and `RegoParseError` |
| `grammar.lark` | shared | Grammar. Terminals are used by the lexer, and productions by the parser |
| `cli.py` | driver | `main(argv)` runs phases through the requested `--emit` output and reports diagnostics |
| `run.sh` | launcher | `--phase PHASE SOURCE` → `.venv/bin/python cli.py --emit MODE -- SOURCE`; creates `.venv` with `requirements.txt` the first time |

The parser uses Lark's contextual lexer. As a result, keywords such as `contains` and `in` become `IDENT` in positions where a keyword cannot appear. `./run.sh --phase lex myfile.src` prints the tokens that the parser receives, one per line in the format `line:col  KIND  'text'`. Newline tokens, which separate body lines, are left out of the listing, and a last `EOF` row marks the end of the input.

## Supported Rego Subset

| Category | Supported | Example |
| --- | --- | --- |
| module | `package`, `import ... [as ...]` | `package authz`, `import data.lib as l` |
| rule | complete, `default`, function, partial set (`contains`), partial object (`p[k]`), `else` | `default allow := false`, `f(x) := x * 2 if { true }` |
| body | `if { ... }`, `if expr` without braces, separated by newlines or `;` | `allow if input.ok` |
| body expressions | `some x [in xs]`, `some k, v in xs`, `not`, `:=`, `=` | `some role in input.user.roles`, `some name, score in input.scores` |
| operators | `\|`, `&`, `==`, `!=`, `<`, `<=`, `>`, `>=`, `+`, `-`, `*`, `/`, `%`, unary `-` | `x := (1 + 2) * 3` |
| term | ref (`a.b[c]`), function call (including dotted names), number, string, `true`/`false`/`null`, array, object | `time.now_ns()`, `[1, -2]`, `{"role": "admin", "level": 3}` |

Not supported:

- Set literals such as `{1, 2}` (#9, decision (a)). Together with bodies without braces (`allow if expr`), `allow if {x}` could be read both as a body and as a set, which is an LALR(1) conflict. Partial set rules (`p contains x if ...`) are supported.
- Calls in output-argument form such as `count(xs, n)`, which bind the result to the last argument. A call whose argument count differs from the arity is an `arity mismatch` (SEM011, SEM012).
- Array and object literals that span several lines. A line break is not allowed inside `[...]` or `{...}`.
- An `else` without a body, such as `f(x) := 1 if { x > 0 } else := 2` (#50). Every `else` needs `if` or a `{ ... }` body; without one it is a syntax error (`SYN001`).
- Rego keywords as rule names (#49). As in OPA, `else := 2` on a line of its own, `if := 1` or `contains := 3` is `SYN003` (`else keyword cannot be used for rule name`).
- Comprehensions, `every`, `with`, and raw strings (`` `...` ``).
- Object literals in IR generation. They pass lexing, parsing and semantic analysis, but `--phase ir` reports `IR001: unsupported term Object`.
- Expressions nested more than 200 levels deep. They are rejected with `nesting too deep` (SYN002) before Python's recursion limit is reached.
- Integer literals longer than 4300 digits, Python's default limit for converting text to an integer (#62). They are rejected with `integer literal too long` (SYN004).
- Package names with about 1,000 or more parts (`package a.a.a…`) in a module that reads `data`. `--phase ir` stops with an internal error (exit 1) (#64); the other phases accept them.

## Differences from OPA

MiniRego accepts some programs that OPA v1 rejects. These are known and kept as they are:

| Input | OPA v1 | MiniRego |
| --- | --- | --- |
| A rule body without `if`, such as `allow { true }` (Rego v0 syntax, #52) | `rego_parse_error: if keyword is required before rule body` | accepted, the same as `allow if { true }` |
| A number with a leading zero, such as `x := 007` (#53) | `rego_parse_error: expected number without leading zero` | accepted as the number `7` |
| Wrong element types inside an array, object or set, such as `sum(["a"])`, or `xs := [1, 2]` then `lower(xs[0])` (#51) | `rego_type_error` (OPA tracks element types) | accepted: type checking sees only the top-level type (`array`, `object`, `set`), so elements are `any` |
| Arguments of a user-defined function of the wrong type, such as `f(x) := x + 1` then `f("a")` (#51) | `rego_type_error` | accepted: only the number of arguments is checked (SEM012), not their types |
| A ref in a function argument, such as `f(input.x) := 1` | `rego_unsafe_var_error: var input is unsafe` | accepted: the argument is matched against `input.x` (#61) |

The error messages follow OPA's wording where they overlap, but they have not been checked one by one against `opa check`.

## Semantic Analysis

| Phase | Description | Errors |
| --- | --- | --- |
| Symbol table | One entry per rule name (`add_entry` and `lookup`). Definitions with the same name are merged, and imports are also added as entries, except feature imports such as `import rego.v1` and `import future.keywords.in`, which only switch on syntax and bind no name | `multiple default rules`, `conflicting rules` (different kinds or different function arities), `rules must not shadow input`, `import must not shadow import`, `rule x conflicts with import` (#22, decision B) |
| Name resolution | Resolves names to locals (arguments, `some`, `:=`, implicit bindings), rules, imports, the `input`/`data` roots, built-ins, or external functions. A call without a dot finds a function of the same package before a built-in, and `data.<this package>.f(...)` resolves to the same function | `var x assigned above`, `var x declared above`, `arg x redeclared`, `var x referenced above`, `variables must not shadow input`, `args must not shadow input`, `var x is undeclared`, `undefined ref`, `undefined function`, `arity mismatch` |
| Type checking | Computes types from bottom to top over `any, null, boolean, number, string, array, object, set` (synthesized attribute). `input` and `data` have type `any` | Type mismatches in operator or built-in arguments, such as `count: invalid argument(s)`, and `match error` when the two sides of `=` or `==` have different types |

Name resolution collects declarations before resolving uses within each rule body. Besides `some` and `:=`, a variable is bound implicitly by `x = ...` and by being a key of a ref: a body line `input.xs[i]` or `input.xs[i] == 1` binds `i`. Under `not` nothing is bound, so `not input.xs[m]` with an otherwise unknown `m` is `var m is undeclared`. Expressions inside a function's argument patterns, such as `f(g()) := 1` or `h(upper(1)) := 2`, are resolved and type-checked like body expressions (#61). The only order it checks inside a body is `var x referenced above` (a name used on an earlier line and declared later with `:=` or `some`). Rules that refer to each other in a cycle pass type checking with type `any` for those references; the IR generator then rejects the cycle as `IR001: recursive rules` (#63). After type checking succeeds, the CLI passes the annotated module and symbol table to `generate_ir`. Exact diagnostic compatibility with `opa check` remains unverified.

## IR Generation

`./run.sh --phase ir myfile.src` prints classical three-address code for the module. The listing uses copies, unary and binary assignments, labels, and conditional and unconditional `goto` instructions.

For `some name, score in input.scores`, the generator emits a loop over key/value pairs. A failed body condition can jump to the next pair. An `else` branch is tried when the preceding branch produces no result, and a default applies when all ordinary definitions produce no result. If the generator raises `GenerationError`, the CLI reports it as `IR001` at the source location supplied by the generator and exits with status `2`.
