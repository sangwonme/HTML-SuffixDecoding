"""Plan language for the dummy APIs: one call per line, e.g. `r2 = cgv.list_showtimes(theater_id=r1[0].id)`.

Plans come from a language model, so they are parsed and interpreted here, never passed to eval/exec.
Reads run immediately. A write stops the run until the user confirms it (Run.pending -> Run.confirm()).
"""
from __future__ import annotations

import ast
import copy
import importlib
import inspect
import re
import typing
from pathlib import Path

from .api import _core

API_DIR = Path(__file__).parent / "api"
MAX_CALLS = 12
BINOPS = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b}


class PlanError(ValueError):
    """The plan is wrong; the message tells the model what to fix."""


class Refused(PlanError):
    """The app said no to a well-formed write, e.g. no table at that time. Tell the user; do not retry with other values."""


def app_names() -> list[str]:
    return sorted(p.stem for p in API_DIR.glob("*.py") if not p.stem.startswith("_"))


def app(name: str):
    if name not in app_names():
        raise PlanError(f"unknown app: {name}")
    return importlib.import_module(f"genui.api.{name}")


def functions(mod) -> dict:
    return {n: f for n, f in vars(mod).items()
            if inspect.isfunction(f) and not n.startswith("_") and f.__module__ == mod.__name__}


def is_typeddict(t) -> bool:
    return isinstance(t, type) and issubclass(t, dict) and hasattr(t, "__total__")


def type_ok(v, t) -> bool:
    origin, args = typing.get_origin(t), typing.get_args(t)
    if t is typing.Any:
        return True
    if origin is typing.Union:
        return any(type_ok(v, a) for a in args)
    if origin is typing.Literal:
        return v in args
    if origin is list:
        return isinstance(v, list) and all(type_ok(x, args[0]) for x in v)
    if is_typeddict(t):
        hints = typing.get_type_hints(t)
        return isinstance(v, dict) and set(v) == set(hints) and all(type_ok(v[k], h) for k, h in hints.items())
    if t is float:
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    if t is int:
        return isinstance(v, int) and not isinstance(v, bool)
    return isinstance(v, t)


# ---------------------------------------------------------------- descriptions for the prompt
def type_text(t) -> str:
    origin, args = typing.get_origin(t), typing.get_args(t)
    if origin is typing.Union:
        return "|".join(type_text(a) for a in args if a is not type(None))
    if origin is typing.Literal:
        return "|".join(f'"{a}"' if isinstance(a, str) else str(a) for a in args)
    if origin is list:
        return f"list[{type_text(args[0])}]"
    return getattr(t, "__name__", str(t))


def describe(name: str) -> str:
    """Compact API reference of one app: functions, then the fields of the types they return."""
    mod, lines, types = app(name), [], {}

    def collect(t):
        for a in typing.get_args(t):
            collect(a)
        if is_typeddict(t) and t is not _core.Receipt and t.__name__ not in types:
            types[t.__name__] = typing.get_type_hints(t)
            for h in types[t.__name__].values():
                collect(h)

    for fn, f in functions(mod).items():
        hints, args = typing.get_type_hints(f), []
        for p in inspect.signature(f).parameters.values():
            default = "" if p.default is p.empty else "=" + ("None" if p.default is None else repr(p.default))
            args.append(f"{p.name}: {type_text(hints[p.name])}{default}")
        collect(hints["return"])
        lines.append(f"{name}.{fn}({', '.join(args)}) -> {type_text(hints['return'])}"
                     f"{' [WRITE]' if getattr(f, 'is_write', False) else ''}  # {f.__doc__.strip()}")
    return "\n".join(lines + [f"{k}: {', '.join(v)}" for k, v in types.items()])


def call_forms(encode, apps=None) -> list[list[int]]:
    """Every function as a call, once with its required arguments and once with all, as token ids with -1 for the
    unknown values. They go into the plan cache, so that even an app nobody has used yet gets good drafts.
    encode(text) -> (ids, [(start, end), ...])"""
    out = []
    for a in apps or app_names():
        for fn, f in functions(app(a)).items():
            hints, params = typing.get_type_hints(f), list(inspect.signature(f).parameters.values())
            required = [p for p in params if p.default is p.empty]
            for use in [required] + ([params] if len(params) > len(required) else []):
                text, values = f"r1 = {a}.{fn}(", []
                for i, p in enumerate(use):
                    t = type_text(hints[p.name])
                    mark = '"x"' if t == "str" or t.startswith('"') else "1"
                    text += (", " if i else "") + f"{p.name}="
                    values.append(len(text) + (mark != "1"))
                    text += mark
                ids, spans = encode(text + ")\n")
                out.append([-1 if any(s <= v < e for v in values) else t for t, (s, e) in zip(ids, spans)])
    return out


# ---------------------------------------------------------------- parse
def parse(text: str) -> list[dict]:
    """Check the whole plan before anything runs: syntax, known apps, functions and argument names."""
    lines = [s for s in (x.strip() for x in text.splitlines()) if s and not s.startswith(("```", "#"))]
    if not lines:
        raise PlanError("the plan is empty")
    if len(lines) > MAX_CALLS:
        raise PlanError(f"use at most {MAX_CALLS} calls")
    calls, names = [], [a for a in re.findall(r"\w+", text) if a in app_names()]
    for i, line in enumerate(lines, 1):
        try:
            body = ast.parse(line).body
        except SyntaxError as e:
            raise PlanError(f"cannot read line {i}: {line}") from e
        st = body[0]
        call = getattr(st, "value", None)
        named = isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name)
        if (len(body) != 1 or not (named or isinstance(st, ast.Expr)) or not isinstance(call, ast.Call) or call.args
                or any(k.arg is None for k in call.keywords)
                or not (isinstance(call.func, ast.Attribute) and isinstance(call.func.value, ast.Name))):
            raise PlanError(f"line {i} is not one call like r{i} = {(names or ['shop'])[0]}.function_name(argument=value): {line}")
        name, fn = call.func.value.id, call.func.attr
        fns = functions(app(name))
        if fn not in fns:
            raise PlanError(f"{name} has no function {fn}; it has {', '.join(fns)}")
        params, given = inspect.signature(fns[fn]).parameters, {k.arg for k in call.keywords}
        missing = [p.name for p in params.values() if p.default is p.empty and p.name not in given]
        if given - set(params) or missing:
            raise PlanError(f"{name}.{fn}: " + "; ".join(
                ([f"unknown arguments {sorted(given - set(params))}"] if given - set(params) else [])
                + ([f"missing arguments {missing}"] if missing else [])) + f"; it takes {', '.join(params)}")
        calls.append({"var": st.targets[0].id if named else f"r{i}", "app": name, "fn": fn, "f": fns[fn], "line": line,
                      "args": {k.arg: k.value for k in call.keywords}})
    return calls


# ---------------------------------------------------------------- run
class Run:
    """One plan being executed in the current session store."""

    def __init__(self, text: str):
        self.calls, self.pos, self.env = parse(text), 0, {}
        self.results: list[dict] = []   # {"call", "var", "result"}
        self.pending = None             # write waiting for the user's confirmation
        self.empty = None               # variable that had no items, so the rest could not run
        self.refused = None             # {"call", "error"} if an app refused a write

    def _ev(self, n):
        if isinstance(n, ast.Constant):
            return n.value
        if isinstance(n, ast.Name):
            if n.id not in self.env:
                raise PlanError(f"{n.id} is not defined")
            return self.env[n.id]
        if isinstance(n, (ast.List, ast.Tuple)):
            return [self._ev(x) for x in n.elts]
        if isinstance(n, ast.Attribute):
            return self._field(self._ev(n.value), n.attr, n)
        if isinstance(n, ast.Subscript):
            box, key = self._ev(n.value), self._ev(n.slice)
            if isinstance(box, dict):
                return self._field(box, key, n)
            if not isinstance(box, (list, str)) or not isinstance(key, int):
                raise PlanError(f"cannot index {ast.unparse(n)}")
            return box[key]
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            return -self._ev(n.operand)
        if isinstance(n, ast.BinOp) and type(n.op) in BINOPS:
            a, b = self._ev(n.left), self._ev(n.right)
            numbers = all(isinstance(x, (int, float)) for x in (a, b))
            if numbers or (isinstance(n.op, ast.Add) and type(a) is type(b) and isinstance(a, (str, list))):
                return BINOPS[type(n.op)](a, b)
        raise PlanError(f"not allowed in a plan: {ast.unparse(n)[:80]}")

    @staticmethod
    def _field(box, key, n):
        if isinstance(box, list):
            raise PlanError(f"{ast.unparse(n.value)} is a list; use {ast.unparse(n.value)}[0].{key}")
        if not isinstance(box, dict) or key not in box:
            raise PlanError(f"{ast.unparse(n.value)} has no field {key}" + (f"; fields: {', '.join(box)}" if isinstance(box, dict) else ""))
        return box[key]

    def _call(self, c: dict, kw: dict):
        try:
            return c["f"](**kw)
        except PlanError:
            raise
        except Exception as e:  # dummy APIs raise ValueError for bad input; anything else is also the plan's problem here
            refused = getattr(c["f"], "is_write", False) and isinstance(e, ValueError) and "unknown" not in str(e)
            raise (Refused if refused else PlanError)(f"{c['app']}.{c['fn']}: {e}") from e

    def run(self):
        """Run until the end or the next write; return the pending write or None."""
        while self.pos < len(self.calls):
            c = self.calls[self.pos]
            try:
                kw = {k: _core.canonical(self._ev(v)) for k, v in c["args"].items()}
            except IndexError:
                self.empty, self.pos = c["line"], len(self.calls)
                return None
            hints = typing.get_type_hints(c["f"])
            for k, v in kw.items():
                if not type_ok(v, hints[k]):
                    raise PlanError(f"{c['app']}.{c['fn']}: {k}={v!r} must be {type_text(hints[k])}")
            if getattr(c["f"], "is_write", False):
                try:
                    preview = self._preview(c, kw)
                except Refused as e:
                    self.refused, self.pos = {"call": c["line"], "error": str(e)}, len(self.calls)
                    return None
                self.pending = {"app": c["app"], "function": c["fn"], "arguments": kw, "preview": preview}
                return self.pending
            self._done(c, self._call(c, kw))
        return None

    def _preview(self, c: dict, kw: dict) -> dict:
        """Receipt the write would give, computed on a copy of the session, so nothing has happened yet."""
        real = _core.use(copy.deepcopy(_core.current()))
        try:
            return self._call(c, kw)
        finally:
            _core.use(real)

    def _done(self, c: dict, result) -> None:
        self.env[c["var"]] = result
        self.results.append({"var": c["var"], "call": c["line"], "result": copy.deepcopy(result)})
        self.pos += 1

    def confirm(self):
        """The user agreed: do the pending write and go on."""
        c, kw = self.calls[self.pos], self.pending["arguments"]
        self.pending = None
        self._done(c, self._call(c, kw))
        return self.run()
