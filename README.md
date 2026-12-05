# MiniRego

Rego(OPA 정책 언어) subset을 위한 compiler front-end입니다. Python과 [Lark](https://github.com/lark-parser/lark)(LALR)로 작성했습니다.

## 실행

Python 3.10 이상이 필요합니다.

```sh
python -m venv .venv
.venv/bin/pip install -r requirements.txt

.venv/bin/python cli.py policy.rego            # AST 출력
.venv/bin/python cli.py policy.rego --tokens   # token 출력
.venv/bin/python cli.py policy.rego --emit symbols   # symbol table
.venv/bin/python cli.py policy.rego --emit names     # name resolution 결과
.venv/bin/python cli.py policy.rego --emit types     # type checking 결과
```

`--emit X`는 X까지의 phase를 실행하고 X의 출력을 보여 줍니다. `--tokens`는 token 하나당 한 줄(`line:col  KIND  'text'`)로 출력합니다.

테스트 (case 목록, fail/resolve 기준, 커밋별 실행 방법은 `tests/README.md`):

```sh
.venv/bin/python tests/run.py
.venv/bin/python tests/run.py --history
```

오류는 한 줄에 하나씩 `<file>:<line>:<col>: error[<code>]: <message>` 형식으로 출력합니다. lexical·syntax 오류는 첫 오류에서 멈추고, 의미 분석 오류는 실행한 phase들의 오류를 위치 순으로 모두 출력합니다. code 목록은 `docs/errors.md`에 있습니다.

```
policy.rego:2:6: error[SYN001]: unexpected RBRACE '}' (expected one of: FALSE, IDENT, ...)
```

종료 코드: 정상 0, 잘못된 프로그램(빈 파일, 이상한 문자, UTF-8이 아닌 파일, 없는 파일 포함) 2, 컴파일러 내부 오류 1 (traceback 없이 한 줄).

`lark[interegular]`는 문법을 `strict=True`로 검사할 때만 필요합니다. 실행에는 `lark==1.3.1`만 있으면 됩니다.

## 구성

phase마다 디렉터리를 하나씩 두고, 각 module은 자기 단계만 제공합니다. 여러 phase가 같이 쓰는 파일만 루트에 둡니다. phase를 이어 붙이는 일은 `cli.py`만 합니다.

```
cli.py  errors.py  rego_ast.py  grammar2.lark     공통 (루트)
lexical/   lexer.py                             lexical analysis
syntax/    parser.py  ast_builder.py            syntax analysis
semantic/  symtab.py  resolver.py  typecheck.py  rego_builtins.py
                                                semantic analysis
```

| 파일 | phase | 입력 → 출력 |
| --- | --- | --- |
| `lexical/lexer.py` | lexing | source → token stream (`tokens`, `dump_tokens`) |
| `syntax/parser.py` | parsing | source → Lark parse tree (`parse_tree`) |
| `syntax/ast_builder.py` | AST | parse tree → `rego_ast.Module` (`build_ast`, `dump_ast`) |
| `semantic/symtab.py` | symbol table (S1) | `Module` → `SymbolTable` (`build_symtab`, `dump_symtab`): rule별 kind, arity, 정의 수, default |
| `semantic/resolver.py` | name resolution (S3, S5) | `Module` + `SymbolTable` → 모든 `Var`·`Call`에 `.entry` (`resolve`, `dump_names`) |
| `semantic/typecheck.py` | type checking (S7) | resolve된 `Module` → 식마다 `.type` (`check_types`, `dump_types`) |
| `semantic/rego_builtins.py` | | built-in 함수와 연산자의 arity·type 표 (phase가 아닌 데이터, 의미 분석 phase만 씀) |
| `rego_ast.py` | 공통 | AST node 정의 (이름은 OPA AST를 따름). syntax가 만들고 semantic이 읽음 |
| `errors.py` | 공통 | 모든 오류의 code와 문구(`MESSAGES`), `RegoError`와 `RegoLexError`·`RegoParseError` |
| `grammar2.lark` | 공통 | 문법. terminal은 lexer가, production은 parser가 씀 |
| `cli.py` | 공통 | 명령줄 (`main(argv)`). phase를 연결하고 파일 입력·출력을 처리하는 유일한 곳 |

`lexical/tokens.lark`와 `syntax/grammar.lark`는 첫 커밋의 분리된 문법 초안으로, 지금 코드에서는 쓰지 않습니다.

parser는 Lark의 contextual lexer를 씁니다. 그래서 `contains`, `in` 같은 keyword도 keyword가 올 수 없는 자리에서는 `IDENT`가 됩니다. `--tokens`는 parser가 실제로 받는 token을 그대로 출력합니다.

## 지원하는 Rego subset

| 구분 | 지원 | 예 |
| --- | --- | --- |
| module | `package`, `import ... [as ...]` | `package authz`, `import data.lib as l` |
| rule | complete, `default`, function, partial set(`contains`), partial object(`p[k]`), `else` | `default allow := false`, `f(x) := x * 2 if { true }` |
| body | `if { ... }`, 중괄호 없는 `if expr`, 줄바꿈 또는 `;`로 구분 | `allow if input.ok` |
| body 식 | `some x [in xs]`, `not`, `:=`, `=` | `some role in input.user.roles` |
| 연산자 | `\|`, `&`, `==`, `!=`, `<`, `<=`, `>`, `>=`, `+`, `-`, `*`, `/`, `%`, 단항 `-` | `x := (1 + 2) * 3` |
| term | ref(`a.b[c]`), 함수 호출(점 이름 포함), number, string, `true`/`false`/`null`, array, object | `time.now_ns()`, `[1, -2]`, `{"role": "admin", "level": 3}` |

지원하지 않는 것:

- set literal `{1, 2}` (#9 결정 (a)). 중괄호 없는 body(`allow if expr`)와 함께 쓰면 `allow if {x}`가 body와 set 두 가지로 읽혀 LALR(1) conflict가 생기기 때문입니다. partial set rule(`p contains x if ...`)은 지원합니다.
- output argument 형태의 호출 `count(xs, n)` (결과를 마지막 인자에 bind). 인자 수가 arity와 다르면 `arity mismatch`입니다.
- 여러 줄에 걸친 array·object literal. `[`·`{` 안에서는 줄을 바꿀 수 없습니다.
- comprehension, `every`, `with`, raw string(`` `...` ``).
- 200단계보다 깊게 중첩된 식. Python 재귀 한도에 걸리기 전에 `nesting too deep`으로 거부합니다.

## Semantic Analysis

| phase | 하는 일 | 오류 |
| --- | --- | --- |
| S1 symbol table | rule 이름마다 entry 하나 (`add_entry`·`lookup`). 같은 이름의 정의를 합치고, import도 entry로 넣음 | `multiple default rules`, `conflicting rules` (kind가 다르거나 function arity가 다름), `rules must not shadow input`, `import must not shadow import`, `rule x conflicts with import` (#22 결정 B) |
| S3, S5 name resolution | body의 모든 이름을 local(arg·`some`·`:=`·암묵적 binding), rule, import, `input`/`data`, built-in 중 하나로 분류. 점 없는 호출은 같은 package의 함수를 built-in보다 먼저 찾고, `data.<이 package>.f(...)`도 같은 함수로 해석 | `var x assigned above`, `var x declared above`, `arg x redeclared`, `var x referenced above`, `variables must not shadow input`, `args must not shadow input`, `var x is undeclared`, `undefined ref`, `undefined function`, `arity mismatch` |
| S7 type checking | `any, null, boolean, number, string, array, object, set` 위에서 아래→위로 type을 계산 (synthesized attribute). `input`·`data`는 `any` | `count: invalid argument(s)` 처럼 연산자·built-in의 인자 type 불일치, `=` 양쪽 type이 다른 `match error` |

name resolution은 `var x referenced above`(앞 줄에서 쓴 이름을 뒤에서 `:=`·`some`으로 선언)만 body 안의 순서를 봅니다. 변수가 쓰이기 *전에* bind되는지는 safety phase(다음 단계)가 맡습니다. 오류 문구는 OPA 형식을 따랐지만 아직 `opa check`로 대조하지 않았습니다.
