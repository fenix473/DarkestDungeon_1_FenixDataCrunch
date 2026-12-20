"""Minimal parser for the wiki's Module:Curios/Data (Lua).

Only the curio-definition section is parsed. Its grammar is small:
  local GroupName = { id = "corridor", Curio(...), Curio(...), ... }
  Curio(name, {types}, description|nil, {Interaction(item, {Result(chance, type, effect|nil, desc|nil), ...}), ...}, notes?)
Returns a list of dicts: {group, location, name, types, description, notes, interactions:[{item, results:[...]}]}
"""
import re

TOK = re.compile(r'''\s+|--\[\[.*?\]\]|--[^\n]*|(?P<str>"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\[\[.*?\]\])|(?P<num>\d+(?:\.\d+)?|\.\d+)|(?P<name>[A-Za-z_]\w*)|(?P<op>\.\.|[{}(),=])''', re.S)


def _tokens(s):
    out, i = [], 0
    while i < len(s):
        m = TOK.match(s, i)
        if not m:
            raise SyntaxError("cannot tokenize near: " + s[i:i + 60])
        i = m.end()
        for k in ("str", "num", "name", "op"):
            if m.group(k) is not None:
                out.append((k, m.group(k)))
    return out


def _unquote(s):
    if s.startswith("[["):
        return s[2:-2]
    body = s[1:-1]
    return re.sub(r"\\(.)", lambda m: {"n": "\n", "t": "\t"}.get(m.group(1), m.group(1)), body)


class _P:
    def __init__(self, toks):
        self.t, self.i = toks, 0

    def peek(self, k=0):
        return self.t[self.i + k] if self.i + k < len(self.t) else (None, None)

    def take(self, val=None):
        tok = self.t[self.i]
        if val is not None and tok[1] != val:
            raise SyntaxError(f"expected {val!r}, got {tok!r} at token {self.i}")
        self.i += 1
        return tok

    def value(self):
        k, v = self.peek()
        if k == "str":
            self.take()
            s = _unquote(v)
            while self.peek()[1] == "..":  # string concatenation
                self.take()
                s += self.value()
            return s
        if k == "num":
            self.take()
            return float(v)
        if v == "{":
            return self.table()
        if k == "name":
            self.take()
            if v == "nil":
                return None
            if v in ("true", "false"):
                return v == "true"
            if self.peek()[1] == "(":
                self.take("(")
                args = []
                while self.peek()[1] != ")":
                    args.append(self.value())
                    if self.peek()[1] == ",":
                        self.take(",")
                self.take(")")
                return {"__call__": v, "args": args}
            return {"__ref__": v}
        raise SyntaxError(f"unexpected token {self.peek()!r}")

    def table(self):
        self.take("{")
        items, keys = [], {}
        while self.peek()[1] != "}":
            if self.peek()[0] == "name" and self.peek(1)[1] == "=":
                k = self.take()[1]
                self.take("=")
                keys[k] = self.value()
            else:
                items.append(self.value())
            if self.peek()[1] == ",":
                self.take(",")
        self.take("}")
        return {"items": items, "keys": keys}


def parse(src):
    start = src.index("-- START CURIO DEFINITIONS")
    end = src.index("local All = {")
    p = _P(_tokens(src[start:end]))
    curios = []
    while p.peek()[0] is not None:
        p.take("local")
        group = p.take()[1]
        p.take("=")
        tbl = p.table()
        location = tbl["keys"].get("id")
        for c in tbl["items"]:
            if not isinstance(c, dict) or c.get("__call__") != "Curio":
                continue
            a = c["args"] + [None] * 5
            name, types, desc, inter, notes = a[:5]
            interactions = []
            for it in (inter or {"items": []})["items"]:
                item, res = it["args"][0], it["args"][1]
                results = []
                for r in res["items"]:
                    ra = r["args"] + [None] * 4
                    results.append(dict(chance=ra[0], result_type=ra[1], effect=ra[2], description=ra[3]))
                interactions.append(dict(item=item, results=results))
            curios.append(dict(group=group, location=location, name=name,
                               types=[t for t in (types or {"items": []})["items"]],
                               description=desc, notes=notes, interactions=interactions))
    return curios
