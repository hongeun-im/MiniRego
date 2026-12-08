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
        return p

    def copy_words(self, first, limit):
        """Append the words in [first, limit) to the heap."""
        p = self.let(first)
        loop, done = self.fresh("copy"), self.fresh("copied")
        self.mark(loop)
        self.branch(p, "==", limit, done)
        self.assign("*hp", self.read(p))
        self.emit("hp = hp + 1")
        self.emit(f"{p} = {p} + 1")
        self.jump(loop)
        self.mark(done)

    def collection(self, tag, items=()):
        p = self.box(tag)
        for item in items:
            self.copy_words(item, self.after(item))
        self.box(END)
        self.write(p, 2, self.let(f"hp - {p}"))
        return p

    def compare(self, a, b):
        """Emit a jump to the TAC comparison routine defined below."""
        back = self.fresh("compared")
        self.assign("ca", a)
        self.assign("cb", b)
        self.assign("cr", self.continuation(back))
        self.jump("compare_values")
        self.mark(back)
        return self.let("order")

    def position(self, collection, key, pairs):
        """Find the first entry >= key, or the end marker."""
        p = self.addr(collection, 3)
        loop, done = self.fresh("search"), self.fresh("position")
        cmp = self.fresh()

        self.mark(loop)
        self.assign(cmp, 1)
        self.branch(self.read(p), "==", END, done)
        self.assign(cmp, self.compare(p, key))
        self.branch(cmp, ">=", 0, done)

        nxt = self.after(p)
        self.assign(p, self.after(nxt) if pairs else nxt)
        self.jump(loop)
        self.mark(done)
        return p, cmp

    def insert(self, dest, key, value=None, replace=False):
        """Insert a set member or an object entry and update dest."""
        p, cmp = self.position(dest, key, value is not None)
        suffix = self.let(p) if replace else p
        new = self.fresh("insert")

        self.branch(cmp, "!=", 0, new)
        if replace:
            self.assign(suffix, self.after(self.after(p)))
        else:
            done = self.fresh("inserted")
            if value is not None:
                self.branch(self.compare(self.after(p), value), "!=", 0, "conflict")
            self.jump(done)

        self.mark(new)
        start = self.let("hp")
        self.copy_words(dest, p)
        self.copy_words(key, self.after(key))
        if value is not None:
            self.copy_words(value, self.after(value))
        self.copy_words(suffix, self.after(dest))
        self.write(start, 2, self.let(f"hp - {start}"))
        self.assign(dest, start)
        if not replace:
            self.mark(done)

    def set_op(self, op, left, right, fail):
        for arg in (left, right):
            self.branch(self.read(arg), "!=", SET, fail)

        result = self.collection(SET)
        for source in ([left, right] if op == "|" else [left]):
            p = self.addr(source, 3)
            loop, done = self.fresh("set"), self.fresh("endset")

            self.mark(loop)
            self.branch(self.read(p), "==", END, done)
            if op != "|":
                advance = self.fresh("next")
                _, cmp = self.position(right, p, False)
                self.branch(cmp, "!=" if op == "&" else "==", 0, advance)

            self.insert(result, p)
            if op != "|":
                self.mark(advance)
            self.assign(p, self.after(p))
            self.jump(loop)
            self.mark(done)
        return result


# The token sequence can be compared lexicographically. END sorts before
# any child. The span field is metadata and is skipped during comparison.
COMPARE = """compare_values:
    if ca == cb goto cmp_equal
    cspan = ca + 2
    cspan = *cspan
    cend = ca + cspan
cmp_next:
    if ca == cend goto cmp_equal
    cx = *ca
    cy = *cb
    if cx < cy goto cmp_less
    if cx > cy goto cmp_more
    ca = ca + 1
    cb = cb + 1
    cx = *ca
    cy = *cb
    if cx < cy goto cmp_less
    if cx > cy goto cmp_more
    ca = ca + 2
    cb = cb + 2
    goto cmp_next
cmp_less:
    order = -1
    goto cmp_done
cmp_more:
    order = 1
    goto cmp_done
cmp_equal:
    order = 0
cmp_done:
    target = cr
    goto dispatch""".splitlines()
