"""Built-in functions and operators of MiniRego (shared data, not a phase).

Used by resolver.py (is the name a built-in, how many arguments) and by
typecheck.py (argument and result types). Names and the operator names
(`plus`, `minus`, ...) follow OPA.

A type is one of TYPES. A parameter is a tuple of the types it accepts;
"any" in a tuple accepts everything.
"""

TYPES = ("any", "null", "boolean", "number", "string", "array", "object", "set")

ANY = ("any",)
NUM = ("number",)
STR = ("string",)
COLLECTION = ("array", "object", "set")


class Builtin:
    category = "builtin"

    def __init__(self, name, params, result):
        self.name, self.params, self.result = name, params, result

    @property
    def arity(self):
        return len(self.params)


def _table(*entries):
    return {b.name: b for b in entries}


BUILTINS = _table(
    Builtin("count", [COLLECTION + STR], "number"),
    Builtin("sum", [("array", "set")], "number"),
    Builtin("max", [("array", "set")], "any"),
    Builtin("min", [("array", "set")], "any"),
    Builtin("abs", [NUM], "number"),
    Builtin("to_number", [("null", "boolean", "number", "string")], "number"),
    Builtin("concat", [STR, ("array", "set")], "string"),
    Builtin("contains", [STR, STR], "boolean"),
    Builtin("startswith", [STR, STR], "boolean"),
    Builtin("endswith", [STR, STR], "boolean"),
    Builtin("lower", [STR], "string"),
    Builtin("upper", [STR], "string"),
    Builtin("sprintf", [STR, ("array",)], "string"),
    Builtin("array.concat", [("array",), ("array",)], "array"),
    Builtin("time.now_ns", [], "number"),
)

# Infix operators, by AST op. An operator may have several signatures
# (`-` is number subtraction or set difference); the first that fits wins.
OPERATORS = {
    "+": ("plus", [([NUM, NUM], "number")]),
    "-": ("minus", [([NUM, NUM], "number"), ([("set",), ("set",)], "set")]),
    "*": ("mul", [([NUM, NUM], "number")]),
    "/": ("div", [([NUM, NUM], "number")]),
    "%": ("rem", [([NUM, NUM], "number")]),
    "|": ("or", [([("set",), ("set",)], "set")]),
    "&": ("and", [([("set",), ("set",)], "set")]),
    "==": ("equal", [([ANY, ANY], "boolean")]),
    "!=": ("neq", [([ANY, ANY], "boolean")]),
    "<": ("lt", [([ANY, ANY], "boolean")]),
    "<=": ("lte", [([ANY, ANY], "boolean")]),
    ">": ("gt", [([ANY, ANY], "boolean")]),
    ">=": ("gte", [([ANY, ANY], "boolean")]),
}


def accepts(param, t):
    """Can a value of type `t` be passed where `param` is expected?"""
    return t == "any" or "any" in param or t in param


def show(param):
    """`("array", "set")` -> `array|set` (for error messages)."""
    return "|".join(param)
