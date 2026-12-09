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
    {"name": "i09_object_set_literals", "issues": [9], "fixed_in": None,
     "runs": [("cli", ["{case}/object.rego"]), ("cli", ["{case}/set.rego"])]},
    {"name": "i10_dotted_calls", "issues": [10], "fixed_in": "99d740b",
     "runs": [("cli", ["{case}/input.rego"])]},
    {"name": "i11_expected_keywords", "issues": [11], "fixed_in": "61b7a88",
     "changes": ["a0996dd"],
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
     "changes": ["a0996dd", "272eb58"],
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
     "runs": [("check", "check.py")]},

    # Error handling (2026-12-02): a syntax error reported by --tokens is the
    # one the parser reports (expected keywords, EOF position)
    {"name": "tokens_syntax_error", "issues": [], "fixed_in": "2b76d74",
     "changes": ["a0996dd"],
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
     "changes": ["2d12524", "5bce2b9", "a5b9110", "47cbdf1", "12e4da1", "b589b90"],   # 47cbdf1: LEX004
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
     "changes": ["0b2bd75"],
     "runs": [("cli", ["{repo}/policy.rego", "--emit", "ir"]),
              ("cli", ["{case}/../error_codes/IR001.rego", "--emit", "ir"]),
              ("cli", ["{case}/huge_number.rego", "--emit", "ir"])]},
    {"name": "ir_lowering", "issues": [], "fixed_in": "0b2bd75",
     "runs": [("check", "check.py"),
              ("cli", ["{case}/head_errors.rego", "--emit", "types"]),
              ("cli", ["{case}/head_errors.rego", "--emit", "ir"])]},

    # Every issue open on 2026-11-29 except #9, in one case
    {"name": "all_open_issues", "issues": [3, 4, 5, 6, 10, 11, 12, 13, 14, 15, 16],
     "fixed_in": "c1d8d56",
     "changes": ["a0996dd", "048014f"],
     "runs": [("cli", ["{case}/input.rego"]),
              ("cli", ["{case}/input.rego", "--tokens"]),
              ("cli", ["{case}/error.rego"]),
              ("cli_outside", ["{repo}/policy.rego"]),
              ("check", "../i14_usage_name/check.py"),
              ("check", "../i03_unused_imports/check.py"),
              ("check", "../i04_head_key_names/check.py"),
              ("check", "../i05_phase_modules/check.py"),
              ("check", "../i06_cli_main/check.py"),
              ("check", "../i15_readme_requirements/check.py")]},
    # Every issue labelled bug or grammar that one valid policy can show
    {"name": "bug_grammar_labels", "issues": [7, 8, 10, 16], "fixed_in": "99d740b",
     "runs": [("cli", ["{case}/input.rego"])]},
]

# Historical baselines for the CLI modes, output formats, and diagnostics below.
CASES += [
    {"name": f"compiler_{name}", "issues": [], "fixed_in": fixed_in,
     "changes": ["0b2bd75"] if name in ("ir_easy", "ir_difficult") else [],
     "runs": [("cli", ["{case}/input.rego", "--emit", emit])]}
    for name, emit, fixed_in in (
        ("lexer_easy", "tokens", "048014f"),
        ("lexer_difficult", "tokens", "048014f"),
        ("lexer_error", "tokens", "a0996dd"),
        ("parser_easy", "ast", "70b86a4"),
        ("parser_difficult", "ast", "70b86a4"),
        ("parser_error", "ast", "a0996dd"),
        ("semantic_easy", "types", "d161464"),
        ("semantic_difficult", "types", "d161464"),
        ("semantic_error", "types", "a0996dd"),
        ("ir_easy", "ir", "5bce2b9"),
        ("ir_difficult", "ir", "5bce2b9"),
        ("ir_error", "ir", "5bce2b9"),
    )
]
