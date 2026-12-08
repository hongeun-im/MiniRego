"""Classical TAC. Addresses count words. *p is an indirect copy operand.

A value is a sequence of three-word tokens (tag, scalar payload, span).
The span is the total size of a value in words. Arrays contain consecutive
values, objects contain sorted key/value pairs, and sets contain sorted
members. A token with tag END closes each collection. Address 0 is undefined.

Scalar payloads are raw strings, numbers, or 0/1 for booleans. Null, END and
collection headers have payload 0. Raw % takes the truncating remainder.

Start at 'start' with hp (next free word), input, data, entry (a rule path),
and boxed arg0, arg1, ... for functions. At 'done', result is a boxed value
or 0. An error of 1 means conflicting answers and 2 means an invalid target.

Linked routines at builtin.NAME and external.NAME take boxed arguments. They
put their answer in result, copy their saved return site ra to target, and
goto dispatch. They preserve the generated temporaries and may advance hp.
"""

from dataclasses import dataclass
from itertools import count
from typing import Dict, List


END, NULL, BOOL, NUM, STR, ARRAY, OBJECT, SET = range(-1, 7)


@dataclass
class Program:
    """TAC instructions and the mapping from public rule paths to entry labels."""

    code: List[str]
    entries: Dict[str, str]


def dump_ir(program):
    return "\n".join(program.code)


class Code:
    def __init__(self):
        self.code = []
        self.ids = count()
        self.jump_targets = {}      # insertion order lets the generator undo a trial
        self.returns = {"done": 0}

    def fresh(self, prefix="t"):
        return f"{prefix}_{next(self.ids)}"

    def emit(self, text):
        self.code.append("    " + text)

    def assign(self, target, value):
        self.emit(f"{target} = {value}")

    def mark(self, label):
        self.code.append(label + ":")

    def let(self, expression, prefix="t"):
        name = self.fresh(prefix)
        self.assign(name, expression)
        return name

    def jump(self, label):
        self.jump_targets[label] = None
        self.emit(f"goto {label}")

    def branch(self, a, op, b, label):
        self.jump_targets[label] = None
        self.emit(f"if {a} {op} {b} goto {label}")

    def continuation(self, label):
        return self.returns.setdefault(label, len(self.returns))

    def resume(self, target):
        self.assign("target", target)
        self.jump("dispatch")

    def addr(self, p, offset):
        return self.let(f"{p} + {offset}") if offset else p

    def read(self, p, offset=0):
        return self.let("*" + self.addr(p, offset))

    def write(self, p, offset, value):
        self.assign("*" + self.addr(p, offset), value)

    def after(self, p):
        return self.let(f"{p} + {self.read(p, 2)}")

    def box(self, tag, payload=0):
        p = self.let("hp")
        self.emit("hp = hp + 3")
        self.write(p, 0, tag)
        self.write(p, 1, payload)
        self.write(p, 2, 3)