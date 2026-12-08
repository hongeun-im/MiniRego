"""Test cases: one per issue, plus combined cases.

Each case has
  fixed_in  the commit that resolves it. The case must pass there and at
            every later commit (resolve case, expected.txt), and must give
            the recorded failing output at fixed_in^ (fail case, before.txt).
            None = not resolved yet: only the fail case is checked, at the
            working tree.
  changes   (optional) later commits that changed the output on purpose;
            expected.<sha>.txt is the output from that commit on
  runs      what to execute, in order. Their outputs are joined:
              ("cli", [args...])          the front-end CLI, cwd = repo root
              ("cli_outside", [args...])  the same, cwd = an empty temp dir
              ("check", "check.py")       a Python check script in the case
                                          folder, run as `check.py <repo>`
            In args, "{case}" is the case folder and "{repo}" the repo root.

The CLI is cli.py, or parser.py in trees older than the #5 split.
"""

CASES = [
    {"name": "i03_unused_imports", "issues": [3], "fixed_in": "d4182d1",
     "runs": [("check", "check.py")]},
    {"name": "i04_head_key_names", "issues": [4], "fixed_in": "4b0a901",
     "runs": [("check", "check.py")]},
    {"name": "i05_phase_modules", "issues": [5], "fixed_in": "5eb93e2",
     "changes": ["048014f"],
     "runs": [("check", "check.py")]},
    {"name": "i06_cli_main", "issues": [6], "fixed_in": "8c330c6",
     "changes": ["a0996dd"],
     "runs": [("check", "check.py")]},
    {"name": "i07_head_value_expr", "issues": [7], "fixed_in": "e5b5a5c",
     "runs": [("cli", ["{case}/input.rego"])]},
    {"name": "i08_negative_head_value", "issues": [8], "fixed_in": "e5b5a5c",
     "runs": [("cli", ["{case}/input.rego"])]},
    {"name": "i09_object_set_literals", "issues": [9], "fixed_in": "910c365",
     "changes": ["a5b9110"],
     "runs": [("cli", ["{case}/object.rego"]),
              ("cli", ["{case}/object.rego", "--emit", "types"]),
              ("cli", ["{case}/set.rego"])]},
    {"name": "i10_dotted_calls", "issues": [10], "fixed_in": "99d740b",
     "runs": [("cli", ["{case}/input.rego"])]},
    {"name": "i11_expected_keywords", "issues": [11], "fixed_in": "61b7a88",
     "changes": ["910c365", "a0996dd", "2d12524", "a5b9110"],   # 910c365: #9 `{`
     "runs": [("cli", ["{case}/input.rego"])]},
    {"name": "i12_cwd_independent", "issues": [12], "fixed_in": "1acfc46",
     "runs": [("cli_outside", ["{repo}/policy.rego"])]},
    {"name": "i13_tokens_match_parser", "issues": [13], "fixed_in": "10c7ad4",
     "changes": ["048014f"],
     "runs": [("cli", ["{case}/input.rego", "--tokens"])]},
    {"name": "i14_usage_name", "issues": [14], "fixed_in": "8c330c6",
     "runs": [("check", "check.py")]},
    {"name": "i15_readme_requirements", "issues": [15], "fixed_in": "c1d8d56",
     "runs": [("check", "check.py")]},
    {"name": "i16_else_prefix", "issues": [16], "fixed_in": "9f04332",
     "runs": [("cli", ["{case}/input.rego"])]},
    {"name": "i25_argparse_quotes", "issues": [25], "fixed_in": "9203771",
     "runs": [("check", "check.py")]},

    # Bug fixes on the bugfix branch (2026-12-02)
    {"name": "i20_builtin_shadow", "issues": [20], "fixed_in": "7238e6c",
     "runs": [("cli", ["{case}/input.rego", "--emit", "names"])]},
    {"name": "i21_root_shadow", "issues": [21], "fixed_in": "61874e7",
     "changes": ["a5b9110"],
     "runs": [("cli", ["{case}/input.rego", "--emit", "names"])]},
    {"name": "i22_duplicate_import", "issues": [22], "fixed_in": "7945555",
     "changes": ["a5b9110"],
     "runs": [("cli", ["{case}/input.rego", "--emit", "symbols"])]},
    {"name": "i22_import_rule_clash", "issues": [22], "fixed_in": "67034f8",
     "changes": ["a5b9110"],
     "runs": [("cli", ["{case}/input.rego", "--emit", "names"])]},
    {"name": "i23_referenced_above", "issues": [23], "fixed_in": "e852ccf",
     "changes": ["a5b9110"],
     "runs": [("cli", ["{case}/referenced.rego", "--emit", "names"]),
              ("cli", ["{case}/redeclare.rego", "--emit", "names"])]},
    {"name": "i24_match_error", "issues": [24], "fixed_in": "2c95d32",
     "changes": ["a5b9110"],
     "runs": [("cli", ["{case}/input.rego", "--emit", "types"])]},
    {"name": "i27_own_abs_call", "issues": [27], "fixed_in": "cf0fc38",
     "changes": ["a5b9110"],
     "runs": [("cli", ["{case}/input.rego", "--emit", "names"])]},
    {"name": "i29_wildcard_arg", "issues": [29], "fixed_in": "5486c1e",
     "runs": [("cli", ["{case}/input.rego", "--emit", "names"])]},
    {"name": "i31_comment_check", "issues": [31], "fixed_in": "e808eb3",
     "changes": ["a5b9110"],
     "runs": [("check", "check.py")]},
    # Crashes (Python traceback instead of an error message)
    {"name": "crash_deep_nesting", "issues": [], "fixed_in": "9778ddd",
     "changes": ["a5b9110"],
     "runs": [("check", "check.py")]},
    {"name": "crash_rule_chain", "issues": [], "fixed_in": "6e51d69",
     "runs": [("check", "check.py")]},

    # Combined cases
    # Design decision (2026-11-29): phases are chained in cli.py only
    {"name": "phase_io_in_cli", "issues": [], "fixed_in": "448257b",
     "runs": [("check", "check.py")]},

    # Semantic analysis (2026-11-29): one case per phase, a valid policy
    # (ok.rego) and one with every error the phase reports (error.rego)
    {"name": "s1_symbol_table", "issues": [], "fixed_in": "70b86a4",
     "changes": ["a0996dd"],
     "runs": [("cli", ["{case}/ok.rego", "--emit", "symbols"]),
              ("cli", ["{case}/error.rego", "--emit", "symbols"])]},
    {"name": "s3_name_resolution", "issues": [], "fixed_in": "6c59149",
     "changes": ["a0996dd", "272eb58", "2d12524", "a5b9110"],
     "runs": [("cli", ["{case}/ok.rego", "--emit", "names"]),
              ("cli", ["{case}/error.rego", "--emit", "names"])]},
    {"name": "s7_type_check", "issues": [], "fixed_in": "d161464",
     "changes": ["a0996dd"],
     "runs": [("cli", ["{case}/ok.rego", "--emit", "types"]),
              ("cli", ["{case}/error.rego", "--emit", "types"])]},
    {"name": "semantic_phases_in_cli", "issues": [], "fixed_in": "d161464",
     "runs": [("check", "check.py")]},

    # Design decision (2026-11-29): one directory per phase, shared files
    # at the root
    {"name": "phase_directories", "issues": [], "fixed_in": "a04dc87",
     "changes": ["b4c0de2"],
     "runs": [("check", "check.py")]},

    # Error handling (2026-12-02): a syntax error reported by --tokens is the
    # one the parser reports (expected keywords, EOF position)
    {"name": "tokens_syntax_error", "issues": [], "fixed_in": "2b76d74",
     "changes": ["a0996dd", "2d12524", "a5b9110"],
     "runs": [("cli", ["{case}/keyword.rego", "--tokens"]),
              ("cli", ["{case}/keyword.rego"]),
              ("cli", ["{case}/eof.rego", "--tokens"]),
              ("cli", ["{case}/eof.rego"])]},

    # Error handling (2026-12-02, demo checklist): exit code 0 for a good
    # program, 2 for a bad or unreadable one (empty, strange characters, not
    # UTF-8, missing), never a traceback; one line per error with a code
    {"name": "exit_codes", "issues": [], "fixed_in": "a0996dd",
     "changes": ["048014f", "5ab071c", "b589b90"],
     "runs": [("cli", ["{repo}/policy.rego", "--emit", "tokens"]),
              ("cli", ["{repo}/policy.rego", "--emit", "ast"]),
              ("cli", ["{repo}/policy.rego", "--emit", "types"]),
              ("cli", ["{case}/empty.rego", "--emit", "tokens"]),
              ("cli", ["{case}/empty.rego", "--emit", "ast"]),
              ("cli", ["{case}/empty.rego", "--emit", "types"]),
              ("cli", ["{case}/garbage.rego", "--emit", "tokens"]),
              ("cli", ["{case}/garbage.rego", "--emit", "ast"]),
              ("cli", ["{case}/garbage.rego", "--emit", "types"]),
              ("cli", ["{case}/binary.rego", "--emit", "tokens"]),
              ("cli", ["{case}/binary.rego", "--emit", "ast"]),
              ("cli", ["{case}/binary.rego", "--emit", "types"]),
              ("cli", ["{case}/no_such_file.rego", "--emit", "tokens"]),
              ("cli", ["{case}/no_such_file.rego", "--emit", "ast"]),
              ("cli", ["{case}/no_such_file.rego", "--emit", "types"])]},
    # Every code in docs/errors.md is in errors.MESSAGES and has a program
    # in the case folder that triggers it
    {"name": "error_codes", "issues": [19], "fixed_in": "b738c75",
     # 2d12524: merging main into jinhyun for #33 broke cli.py (ImportError);
     # 5bce2b9: IR001 on main, a5b9110: IR001 and the bug fixes' codes here
     "changes": ["2d12524", "5bce2b9", "a5b9110", "47cbdf1", "12e4da1", "b589b90", "2a59c65"],   # 47cbdf1: LEX004
     "runs": [("check", "check.py")]},

    # Error wording decided 2026-12-02: every extra default is its own error
    # (#28, not once per name as in OPA); OPA's arity text for user functions
    {"name": "i28_rule_conflicts", "issues": [28], "fixed_in": "272eb58",
     "runs": [("cli", ["{case}/input.rego", "--emit", "symbols"])]},
    {"name": "i26_arity_wording", "issues": [26], "fixed_in": "272eb58",
     "runs": [("cli", ["{case}/input.rego", "--emit", "names"])]},

    # After #33 (2026-12-05): cli.py runs again (the merge imported the
    # removed RegoCompileError) and IR errors have a code, IR001
    {"name": "ir_errors", "issues": [], "fixed_in": "5bce2b9",
     "changes": ["0e42af7", "29db8b6"],
     "runs": [("cli", ["{repo}/policy.rego", "--emit", "ir"]),
              ("cli", ["{case}/../error_codes/IR001.rego", "--emit", "ir"]),
              ("cli", ["{case}/huge_number.rego", "--emit", "ir"])]},

    # Dead code (2026-12-05, demo checklist): every grammar file is read and
    # every module-level name is used
    {"name": "dead_code", "issues": [], "fixed_in": "6f6079b",
     "changes": ["b4c0de2"],
     "runs": [("check", "check.py")]},

    # IR (#32, 2026-12-03): the three-address code of a policy with an
    # if/else chain and loops; 2d12524 broke cli.py (ImportError), 5bce2b9
    # fixed it
    {"name": "ir01_if_and_loop", "issues": [], "fixed_in": "bb0fd3d",
     "changes": ["2d12524", "5bce2b9", "0e42af7", "29db8b6"],
     "runs": [("cli", ["{case}/ok.rego", "--emit", "ir"])]},

    # run.sh (2026-12-08, demo checklist): shebang, executable, the four
    # phases, and one line with exit 1 when lark cannot be imported
    {"name": "run_sh", "issues": [55], "fixed_in": "83a6257",
     "changes": ["6c8955d"],
     "runs": [("check", "check.py")]},

    {"name": "i44_rule_chain_ir", "issues": [44], "fixed_in": "a7109bf",
     "runs": [("check", "check.py")]},

    {"name": "i39_grammar_name", "issues": [39], "fixed_in": "b4c0de2",
     "runs": [("check", "check.py")]},

    # Review before the demo (2026-12-08): a file starting with a UTF-8 BOM,
    # and string escapes outside the JSON set (OPA rejects "\q")
    {"name": "utf8_bom", "issues": [], "fixed_in": "43d997f",
     "runs": [("cli", ["{case}/input.rego", "--emit", "tokens"]),
              ("cli", ["{case}/input.rego", "--emit", "types"])]},
    {"name": "string_escapes", "issues": [], "fixed_in": "47cbdf1",
     "runs": [("cli", ["{case}/bad.rego", "--emit", "tokens"]),
              ("cli", ["{case}/bad.rego", "--emit", "types"]),
              ("cli", ["{case}/bad_unicode.rego", "--emit", "ast"]),
              ("cli", ["{case}/ok.rego", "--emit", "ast"])]},

    # #47 (2026-12-08): a body line that is a bare ref binds its key vars;
    # under `not` it stays SEM007 (user's decision)
    {"name": "i47_bare_ref_line", "issues": [47], "fixed_in": "f5760e7",
     "changes": ["0e42af7", "29db8b6", "9dcbabe"],
     "runs": [("cli", ["{case}/input.rego", "--emit", "types"]),
              ("cli", ["{case}/input.rego", "--emit", "ir"]),
              ("cli", ["{case}/negated.rego", "--emit", "types"])]},

    {"name": "i40_test_docs", "issues": [40], "fixed_in": "e9c3243",
     "runs": [("check", "check.py")]},

    # #49 (2026-12-08): a rule named after a keyword is SYN003 (else on its
    # own line used to become a rule named else); check.py tries every
    # keyword as a rule name
    {"name": "i49_else_rule_name", "issues": [49], "fixed_in": "12e4da1",
     "runs": [("cli", ["{case}/input.rego", "--emit", "ast"]),
              ("check", "check.py")]},

    # #51 (2026-12-08): == with sides of different types is SEM020, like =;
    # != and < accept any types (as in OPA)
    {"name": "i51_eq_type_mismatch", "issues": [51], "fixed_in": "08ffd58",
     "runs": [("cli", ["{case}/input.rego", "--emit", "types"])]},

    # #54 (2026-12-08, option A): every lexical error is reported and nothing
    # is parsed; syntax still stops at its first error
    {"name": "i54_all_lexical_errors", "issues": [54], "fixed_in": "5ab071c",
     "runs": [("cli", ["{case}/input.rego", "--emit", "tokens"]),
              ("cli", ["{case}/input.rego", "--emit", "types"]),
              ("cli", ["{case}/syntax.rego", "--emit", "ast"])]},

    # #61 (2026-12-09): expressions inside function argument patterns are
    # checked in sema; the IR emits the conflict check only for two
    # definitions of one rule
    {"name": "ir_lowering", "issues": [61], "fixed_in": "b3b7085",
     "runs": [("check", "check.py")]},

    {"name": "i66_some_in_unification", "issues": [66], "fixed_in": "cc8f213",
     "runs": [("cli", ["{case}/input.rego", "--emit", "types"]),
              ("cli", ["{case}/input.rego", "--emit", "ir"])]},

    {"name": "i62_long_integer", "issues": [62], "fixed_in": "2a59c65",
     "runs": [("check", "check.py")]},

    {"name": "i63_long_rule_cycle", "issues": [63], "fixed_in": "c3e8914",
     "runs": [("check", "check.py")]},

    # Every issue open on 2026-11-29 except #9, in one case
    {"name": "all_open_issues", "issues": [3, 4, 5, 6, 10, 11, 12, 13, 14, 15, 16],
     "fixed_in": "c1d8d56",
     "changes": ["910c365", "a0996dd", "048014f", "2d12524", "a5b9110"],   # 910c365: #9 `{`
     "runs": [("cli", ["{case}/input.rego"]),
              ("cli", ["{case}/input.rego", "--tokens"]),
              ("cli", ["{case}/error.rego"]),
              ("cli_outside", ["{repo}/policy.rego"]),
              ("check", "../../issues/i14_usage_name/check.py"),
              ("check", "../../issues/i03_unused_imports/check.py"),
              ("check", "../../issues/i04_head_key_names/check.py"),
              ("check", "../../issues/i05_phase_modules/check.py"),
              ("check", "../../issues/i06_cli_main/check.py"),
              ("check", "../../issues/i15_readme_requirements/check.py")]},
    # Every issue labelled bug or grammar that one valid policy can show
    {"name": "bug_grammar_labels", "issues": [7, 8, 10, 16], "fixed_in": "99d740b",
     "runs": [("cli", ["{case}/input.rego"])]},
]
