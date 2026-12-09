# AI Usage

MiniRego is a two-person project: Jinhyun Yoon (GitHub `ysa5347`) and Hongeun Im (GitHub `hongeun-im`). Each member writes their own part.

## 1. AI tools and phases

**Jinhyun**

| Tool | Used for | Phase |
| --- | --- | --- |
| Claude Code (Claude Opus 5.5), run on my own machine | Writing and changing code, tests and docs. Every commit it helped with carries a `Co-Authored-By: Claude` line, so `git log` shows exactly which ones. | Lexer and parser fixes (issues #3 to #16), Semantic Analysis (symbol table, name resolution, type checking), error handling for all phases (error codes, `docs/errors.md`, exit codes), bug fixes on the `bugfix` branch, the test set in `test-history/` |
| Claude (claude.ai, including Claude Fable) | Reading the OPA documentation and Go source to decide what our subset should do, reviewing our code and drafting the GitHub issues we filed (#5 to #16, #20 to #29), and making study material (code maps, a step-by-step debugger view, a Semantic Analysis walkthrough) so I could understand the code before the demo | Design and review for every phase |

The first lexer and parser (commit `4365cc5`) were brought in by Hongeun; Hongeun's part below says where they came from.

**Hongeun**
I used OpenAI Codex to review and test all four compiler phases. For the lexer, I used it to check newline tokens and EOF positions. For the parser, I used it to investigate oversized integer literals. For semantic analysis, I used it to review type mismatches and rule cycles. For IR generation, I used it to trace how Rego rules become three-address code and to check whether suspected dead code was reachable.
I used GPT-6.2 Astra Max to generate the IR generation code, and Claude Sonnet 5.5 Medium to generate the lexical and syntax analysis based on my implementation of the s-compiler assignment.

## 2. One example where the AI was helpful

**Jinhyun**

The demo checklist asks for one error line per problem, a short code for every error, and no code in `docs/errors.md` that no program can trigger. Claude Code turned our scattered error messages into one table: `errors.py` holds every message by code (today `IO001`, `LEX001` to `LEX004`, `SYN001` to `SYN003`, `SEM001` to `SEM020`, `IR001`), `cli.py` prints `file:line:col: error[CODE]: message` and exits 0, 2 or 1 (commit `a0996dd`), and `docs/errors.md` lists each code with an example (`b738c75`). It also wrote the test `test-history/cases/error_codes/check.py`, which checks that `docs/errors.md` and `errors.py` list the same codes and runs one program per code (`test-history/cases/error_codes/<CODE>.rego`) to show the compiler really reports it. When the IR step added `IR001` (`5bce2b9`), a program for it was added to this test (`3c08737`).

**Hongeun**

A policy with a 1,050-component package name passed semantic analysis, but IR generation failed. Codex traced the failure to _Generator.overlay(), which made one Python call per package component. It suggested saving each parent while walking down the path, then rebuilding the objects in reverse order. We verified that the fix compiled the long input and produced byte-for-byte identical IR for the short package a.b example.

## 3. One example where the AI was wrong

**Jinhyun**

**What was wrong.** Claude Code wrote our name resolution. In `resolver.py` it looked up a call in the built-in table first, and only then in our own module. So if a policy defines its own `count(x)`, a call `count([1])` was treated as the built-in `count` (`--emit names` printed `count() -> builtin`). OPA resolves the module's own rule first.

**How we found it.** In a review of the Semantic Analysis code (commit `2989e29`) we compared each lookup with OPA's compiler source (`v1/ast/compile.go`, `getGlobals`) and with small test policies. We filed it as issue #20 with the input, the expected output and the current output. The same review found nine more problems in the AI-written Semantic Analysis (#21 to #29), for example a test case where `count(1, 2)` was recorded as an arity error although OPA does not treat it as one (#26), and test outputs recorded on Python 3.14 that did not reproduce on 3.13 because `argparse` quotes its choices differently (#25).

**What we did.** The fix looks up the module's own function before the built-in (commit `7238e6c`, made on the `bugfix` branch and now in `main`), and a test case shows the wrong output before the fix and the right output after it.

**Hongeun**
When I applied Codex’s IR cleanup, its replacement typecheck.py removed an existing check, so the compiler accepted 1 = "a" even though a number and a string cannot unify. After issue #60 flagged the regression, I asked Codex to compare its changes with main. We kept the IR cleanup, restored the semantic check, and verified that the same input produced SEM020 and exited with code 2.

## 4. How we tested the compiler

**Jinhyun**

- **Test set:** `test-history/run.py` and 54 cases in `test-history/cases/` and `test-history/issues/` (one regression case per GitHub issue), listed in `test-history/cases.py` and `test-history/README.md`. Run it from the repository root with `python test-history/run.py`. At commit `d2f5b25` (`jinhyun`) all 54 cases pass. The test programs for each phase are in `test_cases/` (see `test_cases/README.md`).
- **Fail and resolve case for every change.** Each case names the commit that fixed it. `python test-history/run.py --history` checks out that commit and the one just before it, and checks that the output is right at the fix (`expected.txt`) and still wrong just before (`before.txt`). So every test shows both the problem and the fix.
- **Bad programs.** `exit_codes` runs an empty file, a file of strange characters, a non-UTF-8 file and a missing file, and checks exit code 2 and a one-line error with no Python traceback. `error_codes` runs one program per error code (see part 2).
- **What was written by hand and what was generated.** The rule that every test must be reproducible and have a fail and a resolve case was ours. Claude Code wrote the test runner and most test inputs, mostly from the inputs in our issues. The expected outputs were generated by running the compiler (`--record`), and we read every recorded output and its diff before keeping it.
  No test case was typed by hand during development. They were not one-click AI output either: the detailed spec of each case, the expected input and output format, and how the tests would be used (fail and resolve commits, `--history`, the per-phase programs in `test_cases/`) were decided through continued discussion with Claude (Fable) before the cases were written.

**Hongeun**

I asked for one easy case, one difficult case, and one error case for each phase. Codex generated the 12 examples, the large test inputs, and regression checks. My manual work included inspecting the examples and changing the examples to more easier or more difficult ones. I wanted to use one same easy example throughout the phases, so I put it in easy versions and assigned it as difficult only for the IR generation phase.

## 5. Two files we can explain line by line

**Jinhyun**

1. `semantic/symtab.py`: builds the symbol table, one entry per rule name (kind, arity, number of definitions, default) and one per import, and reports the combinations Rego forbids (`SEM001` to `SEM003`, `SEM014`, `SEM016`, `SEM017`).
2. `syntax/ast_builder.py`: turns the Lark parse tree into the AST of `rego_ast.py`; each method is named after a grammar rule or an `-> alias` in `grammar.lark`.


**Hongeun**

1. `lexical/lexer.py`
2. `semantic/symtab.py`