# 테스트셋 (`test-history/`)

이 문서는 test case와 회귀 검사를 다룹니다. 컴파일러가 내는 오류 code와 문구는 [`docs/errors.md`](../docs/errors.md)에 있습니다.

모든 case는 재현 가능하도록 입력과 출력을 파일로 고정했고, 각 case마다 resolve case와 fail case가 함께 있습니다.

- **resolve case** (`expected.txt`): 수정 커밋(`fixed_in`)과 그 이후 모든 커밋에서 이 출력이 나와야 합니다.
- **fail case** (`before.txt`): 수정 직전 커밋(`fixed_in^`)에서 실제로 나오는 출력입니다. 문제가 재현되는 모습입니다.

case 목록과 `fixed_in`은 `test-history/cases.py`에 있습니다. 파일 위치는 두 가지입니다.

- `test-history/issues/<case>/`: GitHub issue를 재현하는 회귀 case (`i<번호>_...`). 아래 "과거 issue" 절.
- `test-history/cases/<case>/`: 기능·설계·오류 처리 case. 아래 "test case" 절.

## 실행

repo 루트에서 실행합니다 (`.venv`는 README의 실행 절을 따라 만듭니다).

```sh
.venv/bin/python test-history/run.py              # 작업 트리에서 resolve case
.venv/bin/python test-history/run.py --history    # 각 case를 fixed_in(통과)과 fixed_in^(실패)에서
.venv/bin/python test-history/run.py --at <sha>   # 커밋 하나에서 case별 pass/FAIL
.venv/bin/python test-history/run.py -k i16       # 이름에 i16이 들어간 case만
```

`--history`와 `--at`은 `git archive`로 과거 커밋을 임시 폴더에 풀어 실행하므로 작업 트리는 바뀌지 않습니다. 모두 기대대로면 종료 코드 0입니다. 출력을 바꾸는 수정을 했다면 `--record`로 다시 기록할 수 있지만, 기록된 파일의 diff를 반드시 직접 확인해야 합니다.

통과 불가 시점은 `fixed_in` 이전의 모든 커밋입니다. `--history`는 그중 바로 직전 커밋(`fixed_in^`)에서 `before.txt`와 같은 출력이 나오는지 확인합니다.

## 과거 issue (`test-history/issues/`)

issue 하나에 case 하나가 원칙이고, issue 번호 순서입니다.

| case | issue | 확인 방법 | fixed_in (통과 시작) | fixed_in^ (실패 재현) |
| --- | --- | --- | --- | --- |
| `i03_unused_imports` | #3 | `check.py`: 루트와 phase 디렉터리 `.py`의 미사용 import | `d4182d1` | `8c330c6` |
| `i04_head_key_names` | #4 | `check.py`: `_HeadKey` 필드가 `_Head`·`Rule`과 같은지 | `4b0a901` | `99d740b` |
| `i05_phase_modules` | #5 | `check.py`: lexer / parser / ast_builder를 따로 import·호출 | `5eb93e2` | `dd8ae54` |
| `i06_cli_main` | #6 | `check.py`: `cli.main(argv)`의 반환값 | `8c330c6` | `1acfc46` |
| `i07_head_value_expr` | #7 | `x := 1 + 2`, `[1+1, ...]` | `e5b5a5c` | `4365cc5` |
| `i08_negative_head_value` | #8 | `x := -1`, `[-1, -2]` | `e5b5a5c` | `4365cc5` |
| `i09_object_set_literals` | #9 | object literal은 parse·type check, set literal은 syntax error `SYN001` (결정 (a)) | `910c365` | `86dd33a` |
| `i10_dotted_calls` | #10 | `time.now_ns()`, `data.lib.f(1)`, `array.concat(...)` | `99d740b` | `9f04332` |
| `i11_expected_keywords` | #11 | `x := }`의 "expected one of" (`910c365`부터 `expected.910c365.txt`) | `61b7a88` | `10c7ad4` |
| `i12_cwd_independent` | #12 | repo 밖 디렉터리에서 실행 | `1acfc46` | `5eb93e2` |
| `i13_tokens_match_parser` | #13 | `contains == 1`의 `--tokens` | `10c7ad4` | `4b0a901` |
| `i14_usage_name` | #14 | `check.py`: 인자 없이 실행한 usage의 프로그램 이름 | `8c330c6` | `1acfc46` |
| `i15_readme_requirements` | #15 | `check.py`: README, requirements.txt, .gitignore | `c1d8d56` | `5c2611a` |
| `i16_else_prefix` | #16 | `elsewhere == 1`의 `Expr` 접두사 | `9f04332` | `d4182d1` |
| `i20_builtin_shadow` | #20 | `--emit names`: built-in과 같은 이름의 사용자 함수 `count` 호출이 `rule function` | `7238e6c` | `d01de09` |
| `i21_root_shadow` | #21 | `--emit names`: `input` rule, `data` 인자가 오류 | `61874e7` | `7238e6c` |
| `i22_duplicate_import` | #22 | `--emit symbols`: 같은 이름의 import 두 개가 오류 | `7945555` | `61874e7` |
| `i22_import_rule_clash` | #22 | `--emit names`: import와 같은 이름의 rule이 오류 (결정 B) | `67034f8` | `11ef402` |
| `i23_referenced_above` | #23 | `--emit names`: `var x referenced above`, 재선언 문구가 첫 선언 기준 | `e852ccf` | `7945555` |
| `i24_match_error` | #24 | `--emit types`: `=` 양쪽 type이 다르면 `match error` | `2c95d32` | `9203771` |
| `i25_argparse_quotes` | #25 | `check.py`: `run.py`가 3.13·3.14 argparse 문구를 같게 정규화 | `9203771` | `1f47b1a` |
| `i26_arity_wording` | #26 | `--emit names`: 사용자 함수 arity 오류가 OPA 문구 `function data.a.f has arity 1, got 2 arguments` | `272eb58` | `d142b3a` |
| `i27_own_abs_call` | #27 | `--emit names`: `data.a.f(1, 2)`(자기 package 함수)의 arity 검사 | `cf0fc38` | `e808eb3` |
| `i28_rule_conflicts` | #28 | `--emit symbols`: 충돌하는 정의와 두 번째 이후의 `default`가 각각 한 줄 (OPA와 달리 이름당 한 번이 아님) | `272eb58` | `d142b3a` |
| `i29_wildcard_arg` | #29 | `--emit names`: 인자의 `_`가 `local(arg)` | `5486c1e` | `2c95d32` |
| `i31_comment_check` | #31 | `check.py`: `dump_tokens`에 `COMMENT` 검사가 없고, 주석이 있어도 token 출력이 같음 | `e808eb3` | `5486c1e` |
| `i39_grammar_name` | #39 | `check.py`: 문법 파일이 `grammar.lark`이고 `grammar2.lark`가 없으며, module·README·`docs/`에 `grammar2`라는 이름이 남아 있지 않음 | `b4c0de2` | `afd1b43` |
| `i40_test_docs` | #40 | `check.py`: `test-history/cases.py`의 모든 case가 `test-history/README.md`의 알맞은 절(과거 issue / test case)에 있고, `docs/errors.md`는 error code만 다룸 | `e9c3243` | `8bd2e34` |
| `i44_rule_chain_ir` | #44 | `check.py`: rule 12000개 연쇄가 `--emit ir`에서 RecursionError 없이 TAC, 순환은 그대로 IR001 | `a7109bf` | `b2fe9ba` |
| `i47_bare_ref_line` | #47 | `--emit types/ir`: body 한 줄이 ref뿐인 `input.xs[i]`가 `i`를 bind (exit 0), `not input.xs[m]`은 그대로 SEM007 | `f5760e7` | `60c95b4` |
| `i49_else_rule_name` | #49 | `--emit ast`: 다음 줄의 `else := 2`와 keyword 이름의 rule이 `SYN003` | `12e4da1` | `55e32c0` |
| `i51_eq_type_mismatch` | #51 | `--emit types`: `==` 양쪽 type이 다르면 `SEM020`, `!=`·`<`·`any`는 통과 | `08ffd58` | `8c84193` |
| `i54_all_lexical_errors` | #54 | `--emit tokens/types`: lexical 오류 4개(`@`, 닫히지 않은 문자열, `$`, `\q`)를 모두 보고하고 parse하지 않음, syntax 오류는 그대로 첫 하나만 | `5ab071c` | `8d1abf2` |
| `i62_long_integer` | #62 | `check.py`: 4301자리 정수가 `--emit ast/types/ir`에서 SYN004와 exit 2, 4300자리는 exit 0 | `2a59c65` | `c8af5f3` |
| `i63_long_rule_cycle` | #63 | `check.py`: rule 250개 순환이 RecursionError 없이 sema 통과·ir에서 IR001, 2개 순환도 같음, 250개 연쇄는 둘 다 통과 | `c3e8914` | `c72570a` |
| `i66_some_in_unification` | #66 | `--emit types/ir`: `some x in 1 = "a"`가 `2:16`에서 SEM020 하나, 본문의 `1 = "a"`도 SEM020 하나, `some x in [1, 2]`는 통과 | `cc8f213` | `b1a4e63` |

여러 issue를 한 정책으로 묶은 case는 `test-history/cases/`에 있습니다.

| case | issue | 확인 방법 | fixed_in (통과 시작) | fixed_in^ (실패 재현) |
| --- | --- | --- | --- | --- |
| `all_open_issues` | #3~#6, #10~#16 | 위 case들의 입력·검사를 한 case로 (`910c365`부터 `expected.910c365.txt`) | `c1d8d56` | `5c2611a` |
| `bug_grammar_labels` | #7, #8, #10, #16 | `bug`·`grammar` 라벨 이슈를 정책 하나로 | `99d740b` | `9f04332` |

- `#9`는 (a) object만 지원으로 결정했습니다. set literal은 resolve case에서도 syntax error(`SYN001`)가 기대 출력입니다.
- `all_open_issues`의 직전 커밋 `5c2611a`에서는 `.gitignore` 검사만 실패합니다. 다른 이슈들이 실패하는 모습은 `--at dd8ae54`로 볼 수 있습니다.

## test case (`test-history/cases/`)

### 설계 결정 (phase 구조)

| case | 구분 | 확인 방법 | fixed_in (통과 시작) | fixed_in^ (실패 재현) |
| --- | --- | --- | --- | --- |
| `phase_io_in_cli` | (설계 결정) | `check.py`: phase 연결은 `cli.py`만, `parser.py`는 `parse_tree`만, 뒤 phase를 import하는 phase 없음 | `448257b` | `2a845c7` |
| `semantic_phases_in_cli` | (설계 결정) | `check.py`: 의미 분석 phase도 뒤 phase를 import하지 않고, `cli.py`만 연결 | `d161464` | `6c59149` |
| `phase_directories` | (설계 결정) | `check.py`: phase별 디렉터리(`lexical/`, `syntax/`, `semantic/`), 루트에는 공통 파일만 | `a04dc87` | `a0f5e63` |
| `dead_code` | (dead code) | `check.py`: 모든 `.lark` 파일을 어떤 module이 읽고, module 수준의 상수·함수·class가 어딘가에서 쓰임 (grammar 규칙 이름의 builder method 포함) | `6f6079b` | `964d6c7` |

### 의미 분석

| case | 구분 | 확인 방법 | fixed_in (통과 시작) | fixed_in^ (실패 재현) |
| --- | --- | --- | --- | --- |
| `s1_symbol_table` | (의미 분석) | `--emit symbols`: 정상 정책과 S1 오류 3종 | `70b86a4` | `027ad0f` |
| `s3_name_resolution` | (의미 분석) | `--emit names`: 정상 정책과 S3·S5 오류 7종 | `6c59149` | `70b86a4` |
| `s7_type_check` | (의미 분석) | `--emit types`: 정상 정책과 S7 type 오류 7개 | `d161464` | `6c59149` |

### 오류 처리 (code 목록은 `docs/errors.md`)

| case | 구분 | 확인 방법 | fixed_in (통과 시작) | fixed_in^ (실패 재현) |
| --- | --- | --- | --- | --- |
| `tokens_syntax_error` | (오류 처리) | `x := }`와 닫히지 않은 `{`의 `--tokens`·기본 출력이 같은지 (expected 목록의 FALSE·NULL·TRUE, EOF 위치) | `2b76d74` | `86dd33a` |
| `exit_codes` | (오류 처리) | 정상 정책, 빈 파일, 이상한 문자, non-UTF-8, 없는 파일을 `--emit tokens/ast/types`로: exit code 0/2와 한 줄 오류 | `a0996dd` | `2b76d74` |
| `error_codes` | #19 | `check.py`: `docs/errors.md`·`errors.MESSAGES`·code별 프로그램(`<code>.rego`)이 같은 code 목록이고, 각 프로그램이 자기 code를 냄 | `b738c75` | `a0996dd` |
| `utf8_bom` | (데모 전 검토) | `--emit tokens/types`: UTF-8 BOM으로 시작하는 파일이 `LEX001` 없이 통과 | `43d997f` | `afd1b43` |
| `string_escapes` | (데모 전 검토) | `"\q"`, `"\u12"`가 `LEX004`, JSON escape(`\" \\ \/ \b \f \n \r \t \uXXXX`)는 통과 | `47cbdf1` | `43d997f` |
| `ir_errors` | (오류 처리) | `--emit ir`: 정상 정책, 순환 rule, 너무 큰 수가 IR001 (#33 merge 직후의 `ImportError` 해결) | `5bce2b9` | `26b1d15` (#33 merge, `2d12524`부터 `ImportError`) |

### IR

| case | 구분 | 확인 방법 | fixed_in (통과 시작) | fixed_in^ (실패 재현) |
| --- | --- | --- | --- | --- |
| `ir01_if_and_loop` | (IR) | `--emit ir`: if/else 사슬과 loop가 있는 정책의 three-address code (`2d12524`~`26b1d15`은 `ImportError`, `5bce2b9`부터 다시 같은 출력) | `bb0fd3d` | `00071ac` |
| `ir_lowering` | (IR, #61) | `check.py`: 함수 인자 pattern 안의 호출·ref·object key가 sema에서 검사됨(SEM010, SEM013, SEM007), 올바른 pattern은 types·ir 모두 exit 0, 인자의 `_`는 `local(arg)`, 정의가 둘일 때만 IR에 conflict 검사 | `b3b7085` | `7545992` |

### 실행·crash

| case | 구분 | 확인 방법 | fixed_in (통과 시작) | fixed_in^ (실패 재현) |
| --- | --- | --- | --- | --- |
| `run_sh` | (실행, #55) | `check.py`: `run.sh`의 shebang·실행 권한, 네 phase의 exit code, `.venv`가 없으면 스스로 만들고 설치(`6c8955d`부터, stdout은 `cli.py`와 같음), `python3`가 없거나 설치가 실패하면 traceback 없이 한 줄과 exit 1 (`python3`·venv·pip은 stub) | `83a6257` | `e87b0e7` |
| `crash_deep_nesting` | (crash) | `check.py`: 2000단계 중첩 입력이 traceback 대신 syntax error (`a5b9110`부터 `SYN002`) | `9778ddd` | `cf0fc38` |
| `crash_rule_chain` | (crash) | `check.py`: rule 1000개 연쇄(`p1 := p2`, ...)가 traceback 없이 type check | `6e51d69` | `9778ddd` |

- 의미 분석 case의 fail case는 해당 `--emit` 값이 아직 없어서 나는 argparse 오류입니다. `semantic_phases_in_cli`의 fail case는 `typecheck.py`가 없는 상태입니다.
- `s3_name_resolution`의 `error.rego` 9번째 줄은 #26에 따라 `count(1, 2)`에서 `count(1, 2, 3)`으로 바꿨습니다. OPA는 인자가 하나 더 많은 호출을 output argument 형태로 받기 때문입니다. 입력만 바뀌었으므로 `fixed_in`은 그대로입니다.
- `error_codes`는 `docs/errors.md`, `errors.MESSAGES`, code별 trigger 프로그램(`test-history/cases/error_codes/<code>.rego`)이 같은 code 목록인지만 확인합니다. code의 뜻과 예시는 `docs/errors.md`를 보세요.

## 의도한 출력 변경

뒤 커밋이 case의 출력을 일부러 바꾸면 `cases.py`의 `changes`에 그 커밋을 적고, 그 커밋부터는 `expected.<sha>.txt`를 resolve case로 씁니다. 작업 트리는 가장 최근 파일과 비교하고, `--history`는 각 변경 커밋에서 새 출력, 그 커밋의 parent(merge면 두 parent 각각)에서 이전 출력이 나오는지도 확인합니다.

| 커밋 | 바뀐 것 | case |
| --- | --- | --- |
| `910c365` | #9: term 자리의 "expected one of"에 `LBRACE` 추가 | `i11_expected_keywords`, `all_open_issues` |
| `a0996dd` | 오류 형식 `file:line:col: error[CODE]: msg`, exit code 2 | `i06_cli_main`, `i11_expected_keywords`, `s1_symbol_table`, `s3_name_resolution`, `s7_type_check`, `tokens_syntax_error`, `all_open_issues` |
| `048014f` | `--tokens`가 token 하나당 한 줄 (kind·text·line·column) | `i05_phase_modules`, `i13_tokens_match_parser`, `exit_codes`, `all_open_issues` |
| `272eb58` | #26: 사용자 함수 arity 문구 | `s3_name_resolution` |
| `2d12524` | #33에서 `main`을 merge한 뒤 `26b1d15`까지 `cli.py`가 없어진 `RegoCompileError`를 import해서 모든 실행이 `ImportError` (그 출력도 기록) | `i11_expected_keywords`, `s3_name_resolution`, `tokens_syntax_error`, `error_codes`, `ir01_if_and_loop`, `all_open_issues` |
| `5bce2b9` | `ImportError` 해결, IR 오류가 `IR001` | `error_codes`, `ir01_if_and_loop` |
| `a5b9110` | `main`을 `bugfix`에 merge: bugfix 쪽 case는 새 오류 형식(code), 나머지는 object literal 문법 | `i09_object_set_literals`, `i11_expected_keywords`, `i21_root_shadow`, `i22_duplicate_import`, `i22_import_rule_clash`, `i23_referenced_above`, `i24_match_error`, `i27_own_abs_call`, `i31_comment_check`, `crash_deep_nesting`, `s3_name_resolution`, `tokens_syntax_error`, `error_codes`, `all_open_issues` |
| `b4c0de2` | #39: `grammar2.lark` → `grammar.lark` | `phase_directories`, `dead_code` |
| `47cbdf1` | LEX004 추가 | `error_codes` |
| `12e4da1` | #49: SYN003 추가 | `error_codes` |
| `6c8955d` | #55: `run.sh`가 `.venv`를 스스로 만듦 | `run_sh` |
| `2a59c65` | #62: SYN004 추가 | `error_codes` |
| `0e42af7` | `hongeun-im`의 IR 정리 첫 commit: `semantic/resolver.py`가 잘려 `cli.py`가 `ImportError` | `ir_errors`, `ir01_if_and_loop`, `i47_bare_ref_line` |
| `29db8b6` | 짧아진 IR (#68로 `main`에 들어옴). `i47_bare_ref_line`은 아직 SEM007 | `ir_errors`, `ir01_if_and_loop`, `i47_bare_ref_line` |
| `9dcbabe` | #60: semantic 분석을 `main` 것으로 되돌림, `i47_bare_ref_line`이 다시 통과 | `i47_bare_ref_line` |
| `b589b90` | 파일을 읽을 수 없을 때 IO001 | `exit_codes`, `error_codes` |
| `5ab071c` | #54: lexical 오류를 모두 보고 (`garbage.rego`가 오류 9줄) | `exit_codes` |

표는 `test-history/cases.py`의 각 case `changes`에서 뽑았습니다.

## 확인 환경

Python 3.14.4, lark 1.3.1. argparse의 choice 따옴표 차이(3.13)는 `run.py`가 비교 전에 없앱니다(#25). traceback은 마지막 줄만 비교해서 Python·lark 버전에 따른 줄 번호 차이를 무시합니다. check.py는 module을 루트(옛 트리)와 phase 디렉터리(`a04dc87` 이후) 양쪽에서 찾습니다. 그래서 파일을 옮긴 뒤에도 옮기기 전 커밋의 fail/resolve case가 그대로 재현됩니다.
