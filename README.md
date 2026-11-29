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

`--emit X`는 X까지의 phase를 실행하고 X의 출력을 보여 줍니다. 의미 분석 오류는 실행한 phase들의 오류를 위치 순으로 모두 출력하고 종료 코드 1을 반환합니다.

테스트 (case 목록, fail/resolve 기준, 커밋별 실행 방법은 `tests/README.md`):

```sh
.venv/bin/python tests/run.py
.venv/bin/python tests/run.py --history
```

문법 오류는 OPA와 같은 형식으로 출력하고 종료 코드 1을 반환합니다.

```
rego_parse_error (line 2, col 6): unexpected RBRACE '}' (expected one of: FALSE, IDENT, ...)
```

`lark[interegular]`는 문법을 `strict=True`로 검사할 때만 필요합니다. 실행에는 `lark==1.3.1`만 있으면 됩니다.

## 구성

phase마다 module 하나씩 두고, 각 module은 자기 단계만 제공합니다. phase를 이어 붙이는 일은 `cli.py`만 합니다.

| 파일 | phase | 입력 → 출력 |
| --- | --- | --- |
| `lexer.py` | lexing | source → token stream (`tokens`, `dump_tokens`) |
| `parser.py` | parsing | source → Lark parse tree (`parse_tree`) |
| `ast_builder.py` | AST | parse tree → `rego_ast.Module` (`build_ast`, `dump_ast`) |
| `symtab.py` | symbol table (S1) | `Module` → `SymbolTable` (`build_symtab`, `dump_symtab`): rule별 kind, arity, 정의 수, default |
| `resolver.py` | name resolution (S3, S5) | `Module` + `SymbolTable` → 모든 `Var`·`Call`에 `.entry` (`resolve`, `dump_names`) |
| `typecheck.py` | type checking (S7) | resolve된 `Module` → 식마다 `.type` (`check_types`, `dump_types`) |
| `rego_builtins.py` | | built-in 함수와 연산자의 arity·type 표 (phase가 아닌 공유 데이터) |
| `rego_ast.py` | | AST node 정의 (이름은 OPA AST를 따름) |
| `errors.py` | | `RegoParseError`, 의미 분석용 `RegoCompileError` |
| `cli.py` | | 명령줄 (`main(argv)`). phase를 연결하고 파일 입력·출력을 처리하는 유일한 곳 |
| `grammar2.lark` | | 문법 (terminal과 production) |

parser는 Lark의 contextual lexer를 씁니다. 그래서 `contains`, `in` 같은 keyword도 keyword가 올 수 없는 자리에서는 `IDENT`가 됩니다. `--tokens`는 parser가 실제로 받는 token을 그대로 출력합니다.

## 지원하는 Rego subset

| 구분 | 지원 | 예 |
| --- | --- | --- |
| module | `package`, `import ... [as ...]` | `package authz`, `import data.lib as l` |
| rule | complete, `default`, function, partial set(`contains`), partial object(`p[k]`), `else` | `default allow := false`, `f(x) := x * 2 if { true }` |
| body | `if { ... }`, 중괄호 없는 `if expr`, 줄바꿈 또는 `;`로 구분 | `allow if input.ok` |
| body 식 | `some x [in xs]`, `not`, `:=`, `=` | `some role in input.user.roles` |
| 연산자 | `\|`, `&`, `==`, `!=`, `<`, `<=`, `>`, `>=`, `+`, `-`, `*`, `/`, `%`, 단항 `-` | `x := (1 + 2) * 3` |
| term | ref(`a.b[c]`), 함수 호출(점 이름 포함), number, string, `true`/`false`/`null`, array | `time.now_ns()`, `[1, -2]` |

지원하지 않는 것: object·set literal(#9에서 결정 중), comprehension, `every`, `with`, raw string(`` `...` ``).

## 의미 분석

| phase | 하는 일 | 오류 |
| --- | --- | --- |
| S1 symbol table | rule 이름마다 entry 하나 (`add_entry`·`lookup`). 같은 이름의 정의를 합치고, import도 entry로 넣음 | `multiple default rules`, `conflicting rules` (kind가 다르거나 function arity가 다름) |
| S3, S5 name resolution | body의 모든 이름을 local(arg·`some`·`:=`·암묵적 binding), rule, import, `input`/`data`, built-in 중 하나로 분류 | `var x assigned above`, `var x declared above`, `variables must not shadow input`, `var x is undeclared`, `undefined ref`, `undefined function`, `arity mismatch` |
| S7 type checking | `any, null, boolean, number, string, array, object, set` 위에서 아래→위로 type을 계산 (synthesized attribute). `input`·`data`는 `any` | `count: invalid argument(s)` 처럼 연산자·built-in의 인자 type 불일치 |

name resolution은 body 안의 순서를 보지 않습니다. 변수가 쓰이기 *전에* bind되는지는 safety phase(다음 단계)가 맡습니다. 오류 문구는 OPA 형식을 따랐지만 아직 `opa check`로 대조하지 않았습니다.
