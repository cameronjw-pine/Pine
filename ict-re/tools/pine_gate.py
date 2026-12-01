#!/usr/bin/env python3
"""pine_gate.py - offline gate for one Pine Script v6 file (ICT Range Engine, PLAN brief T).

Usage:  python3 pine_gate.py <file.pine> [--json] [--parser auto|on|off] [--vocab FILE ...]
Exit:   0 no findings, 1 findings, 2 cannot run.

Stage S, always: structural checks on tokens, wrapped lines, blocks, scopes, tuples, calls
and budgets (standard library only). Stage P, when pynescript is importable: a real parse in
a `python3 -I` child, verdict cached by sha256. Notes (J-8 vocabulary, shadowing) never fail.
There is no Pine compiler here: a pass means "no structural error found", not "compiles".
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time

TOOL_DIR = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.join(os.path.dirname(TOOL_DIR), ".cache", "T")
PARSER_SITE = os.path.join(CACHE_DIR, "site")
PARSER_CACHE = os.path.join(CACHE_DIR, "parser_verdicts.json")

PLOT_BUDGET, REQUEST_BUDGET = 64, 40
# plot-family call -> index of its positional `title` argument
PLOT_FAMILY = {"plot": 1, "plotshape": 1, "plotchar": 1, "plotarrow": 1, "plotcandle": 4, "plotbar": 4,
               "bgcolor": 4, "barcolor": 4, "fill": 3, "hline": 1, "alertcondition": 1}

HARD_KEYWORDS = set("if else for while switch to by in and or not true false var varip break continue".split())
QUALIFIERS = {"series", "simple", "const", "input"}
ASSIGN_OPS = {":=", "+=", "-=", "*=", "/=", "%="}

BUILTIN_NAMESPACES = set("""ta math str array matrix map request syminfo timeframe barstate session chart
 ticker color line label box table linefill polyline input strategy display format size shape location xloc
 yloc position text barmerge alert dayofweek plot hline extend scale currency adjustment earnings dividends
 splits font order runtime log backadjustment settlement_as_close""".split())
BUILTIN_VARS = set("""open high low close volume time time_close time_tradingday timenow bar_index
 last_bar_index last_bar_time hl2 hlc3 hlcc4 ohlc4 na year month weekofyear dayofmonth dayofweek hour
 minute second ask bid""".split())
BUILTIN_FUNCS = set("""indicator strategy library plot plotshape plotchar plotarrow plotcandle plotbar bgcolor
 barcolor fill hline alert alertcondition na nz fixnan input max_bars_back timestamp time time_close year
 month weekofyear dayofmonth dayofweek hour minute second int float bool string color line label box table
 linefill polyline""".split())
BUILTIN_TYPES = set("int float bool string color line label box table linefill polyline array matrix map chart".split())
BUILTIN_ROOTS = BUILTIN_NAMESPACES | BUILTIN_VARS | BUILTIN_FUNCS | BUILTIN_TYPES
# built-in functions that return a tuple; every other built-in call counts as one value
BUILTIN_TUPLES = {"ta.macd": 3, "ta.bb": 3, "ta.kc": 3, "ta.dmi": 3, "ta.supertrend": 2}
REQUEST_EXPRESSION = {"request.security": 2, "request.security_lower_tf": 2}
OBJECT_NAMESPACES = set("array matrix map line label box table linefill polyline".split())
# names of built-in methods: a user method of the same name cannot be told apart without types
BUILTIN_METHODS = set("""size push pop shift unshift get set clear copy first last insert remove includes
 indexof join slice sort reverse concat fill sum avg min max abs keys values put contains cell delete""".split())

TOKEN_RE = re.compile(r"""
   (?P<ws>[ \t]+)
  |(?P<comment>//.*)
  |(?P<str>"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')
  |(?P<badstr>["'].*)
  |(?P<color>\#[0-9A-Fa-f]{6}(?:[0-9A-Fa-f]{2})?(?![0-9A-Za-z_]))
  |(?P<num>(?:\d+\.\d*|\.\d+|\d+)(?:[eE][+-]?\d+)?)
  |(?P<id>[A-Za-z_][A-Za-z0-9_]*)
  |(?P<op>=>|:=|==|!=|<=|>=|\+=|-=|\*=|/=|%=|[-+*/%<>=?:,.()\[\]])
  |(?P<bad>.)
""", re.X)
PAIR = {")": "(", "]": "["}
LINE_OPEN_ENDS = set(", ( [ = := + - * / % ? : == != < <= > >= => and or not += -= *= /= %=".split())
UNFINISHED_ENDS = LINE_OPEN_ENDS - {"=>", ">"}      # a statement cannot end here: the next line continues it


class Tok:
    __slots__ = ("kind", "text", "line", "col", "first", "member")

    def __init__(self, kind, text, line, col):
        self.kind, self.text, self.line, self.col = kind, text, line, col
        self.first = False      # first code token of its physical line
        self.member = False     # follows a dot: a member name, never a keyword

    def kw(self, word):
        return self.kind == "id" and not self.member and self.text == word

    def op(self, text):
        return self.kind == "op" and self.text == text


class ParseError(Exception):
    def __init__(self, msg, tok=None):
        super().__init__(msg)
        self.msg, self.tok = msg, tok


class Stmt:
    """One logical line (a statement with its wrapped lines) and the block indented under it."""

    def __init__(self, line, indent, toks):
        self.line, self.indent, self.level, self.toks = line, indent, indent // 4, toks
        self.last_line = line
        self.children = []
        self.kind = "?"         # func type enum field if elif else for while switch arm decl assign expr ...
        self.struct = None      # decl/assign whose right side is a structure: 'if' | 'switch' | 'for' | 'while'
        self.broken = False     # bracket or syntax finding on this statement
        self.text = ""
        self.name = None
        self.names = []
        self.params = []
        self.is_method = False
        self.mode = None
        self.type = None
        self.expr = None
        self.cond = None
        self.target = None
        self.op = None
        self.inline = None
        self.loop_vars = []
        self.loop_exprs = []


class Scope:
    def __init__(self, kind, parent=None):
        self.kind, self.parent, self.names = kind, parent, {}

    def lookup(self, name):
        s = self
        while s is not None:
            if name in s.names:
                return s.names[name], s
            s = s.parent
        return None, None


# --------------------------------------------------------------------------- expressions
class Parser:
    """Recursive descent over the tokens of one statement. Nodes are tuples tagged in [0]."""

    def __init__(self, toks, pos=0):
        self.t, self.i = toks, pos

    def peek(self, k=0):
        j = self.i + k
        return self.t[j] if j < len(self.t) else None

    def done(self):
        return self.i >= len(self.t)

    def at_op(self, text):
        tok = self.peek()
        return tok is not None and tok.op(text)

    def eat_op(self, text):
        if self.at_op(text):
            self.i += 1
            return True
        return False

    def eat_kw(self, word):
        tok = self.peek()
        if tok is not None and tok.kw(word):
            self.i += 1
            return True
        return False

    def expect_op(self, text):
        if not self.eat_op(text):
            tok = self.peek()
            raise ParseError("'%s' expected, found %s" % (text, repr(tok.text) if tok else "the end of the statement"),
                             tok or self.t[-1])

    def finish(self, what):
        if not self.done():
            raise ParseError("unexpected %r after the %s" % (self.peek().text, what), self.peek())

    def ident(self, what):
        tok = self.peek()
        if tok is None or tok.kind != "id" or (tok.text in HARD_KEYWORDS and not tok.member):
            raise ParseError("%s expected, found %s" % (what, repr(tok.text) if tok else "the end of the statement"),
                             tok or self.t[-1])
        self.i += 1
        return tok

    def typespec(self):
        name = self.ident("type name").text
        while self.at_op(".") and self.peek(1) is not None and self.peek(1).kind == "id":
            self.i += 1
            name += "." + self.ident("type name").text
        if self.eat_op("<"):
            inner = [self.typespec()]
            while self.eat_op(","):
                inner.append(self.typespec())
            self.expect_op(">")
            name += "<" + ",".join(inner) + ">"
        if self.at_op("[") and self.peek(1) is not None and self.peek(1).op("]"):
            self.i += 2
            name += "[]"
        return name

    def try_typeargs(self):
        save = self.i
        try:
            self.expect_op("<")
            specs = [self.typespec()]
            while self.eat_op(","):
                specs.append(self.typespec())
            self.expect_op(">")
            if not self.at_op("("):
                raise ParseError("not template arguments")
            return specs
        except ParseError:
            self.i = save
            return None

    def expr(self):
        cond = self.binary(0)
        if self.eat_op("?"):
            a = self.expr()
            self.expect_op(":")
            return ("tern", cond, a, self.expr())
        return cond

    LEVELS = (("or",), ("and",), ("==", "!="), ("<", "<=", ">", ">="), ("+", "-"), ("*", "/", "%"))

    def binary(self, lv):
        if lv == len(self.LEVELS):
            return self.unary()
        left = self.binary(lv + 1)
        while True:
            tok = self.peek()
            if tok is None:
                return left
            hit = tok.kw(tok.text) if lv < 2 else tok.kind == "op"
            if not (hit and tok.text in self.LEVELS[lv]):
                return left
            self.i += 1
            left = ("bin", tok.text, left, self.binary(lv + 1))

    def unary(self):
        tok = self.peek()
        if tok is not None and (tok.kw("not") or tok.op("-") or tok.op("+")):
            self.i += 1
            return ("unary", tok.text, self.unary())
        return self.postfix()

    def postfix(self):
        e = self.primary()
        while True:
            tok = self.peek()
            if tok is None or tok.kind != "op":
                return e
            if tok.text == ".":
                self.i += 1
                m = self.peek()
                if m is None or m.kind != "id":
                    raise ParseError("member name expected after '.'", m or tok)
                self.i += 1
                e = ("attr", e, m.text, m.line)
            elif tok.text == "(":
                self.i += 1
                args, kwargs = self.call_args()
                e = ("call", e, [], args, kwargs, tok.line)
            elif tok.text == "[":
                self.i += 1
                idx = self.expr()
                self.expect_op("]")
                e = ("index", e, idx)
            elif tok.text == "<" and e[0] in ("name", "attr"):
                targs = self.try_typeargs()
                if targs is None:
                    return e
                self.i += 1
                args, kwargs = self.call_args()
                e = ("call", e, targs, args, kwargs, tok.line)
            else:
                return e

    def call_args(self):
        args, kwargs = [], []
        if self.eat_op(")"):
            return args, kwargs
        while True:
            tok, nxt = self.peek(), self.peek(1)
            if tok is not None and tok.kind == "id" and not tok.member and nxt is not None and nxt.op("="):
                self.i += 2
                kwargs.append((tok.text, self.expr(), tok.line))
            else:
                if kwargs:
                    raise ParseError("positional argument after a named argument", tok)
                args.append(self.expr())
            if self.eat_op(","):
                continue
            self.expect_op(")")
            return args, kwargs

    def primary(self):
        tok = self.peek()
        if tok is None:
            raise ParseError("expression expected, found the end of the statement", self.t[-1] if self.t else None)
        if tok.kind in ("num", "str", "color"):
            self.i += 1
            return (tok.kind, tok.text)
        if tok.kind == "id":
            if not tok.member and tok.text in HARD_KEYWORDS:
                if tok.text in ("true", "false"):
                    self.i += 1
                    return ("const", tok.text)
                raise ParseError("unexpected keyword %r in an expression" % tok.text, tok)
            self.i += 1
            return ("name", tok.text, tok.line, tok.col)
        if tok.op("("):
            self.i += 1
            e = self.expr()
            self.expect_op(")")
            return ("paren", e)
        if tok.op("["):
            self.i += 1
            items = [self.expr()]
            while self.eat_op(","):
                items.append(self.expr())
            self.expect_op("]")
            return ("tuple", items, tok.line)
        raise ParseError("unexpected %r" % tok.text, tok)


def dotted(e):
    """['a', 'b', 'c'] for the pure name chain a.b.c, else None."""
    out = []
    while e[0] == "attr":
        out.append(e[2])
        e = e[1]
    if e[0] != "name":
        return None
    out.append(e[1])
    return out[::-1]


def unquote(s):
    return re.sub(r"\\(.)", lambda m: {"n": "\n", "t": "\t"}.get(m.group(1), m.group(1)), s[1:-1])


def depth0(toks, wanted):
    """Index of the first bracket-depth-0 operator token whose text is in `wanted`, else -1."""
    d = 0
    for i, t in enumerate(toks):
        if t.kind != "op":
            continue
        if t.text in "([":
            d += 1
        elif t.text in ")]":
            d -= 1
        elif d == 0 and t.text in wanted:
            return i
    return -1


# --------------------------------------------------------------------------- the gate
class Gate:
    def __init__(self, text, name="<text>"):
        self.name = name
        self.findings, self.notes = [], []
        self.plots, self.inputs, self.requests, self.alerts = [], [], [], []
        self.tuple_sites, self.assignments, self.builtin_refs = [], [], []
        self.user_calls, self.new_calls, self.receiver_calls = 0, 0, []
        self.gscope = Scope("global")
        self.funcs, self.types, self.enums, self.imports = {}, {}, {}, set()
        self.declared_at, self.local_at, self.func_at, self.method_refs = {}, {}, {}, []
        self.calls_by_func = {}
        self.eol = "CRLF" if "\r\n" in text else "LF"
        self.final_newline = text.endswith("\n")
        self.mixed_eol = "\r\n" in text and bool(re.search(r"(?<!\r)\n", text))
        self.lines = [s[:-1] if s.endswith("\r") else s for s in text.split("\n")]
        if self.final_newline:
            self.lines.pop()
        self.root = Stmt(0, -4, [])
        try:
            self.root = self.build_tree(self.join(self.lex()))
            self.classify_block(self.root.children, None)
            self.index_globals()
            self.walk_block(self.root.children, self.gscope, None)
            self.check_budgets()
        except Exception as exc:  # fail closed: a crash of the gate is a finding, never a pass
            import traceback
            where = traceback.extract_tb(exc.__traceback__)[-1]
            self.find("internal", 0, "the gate itself failed (%s: %s at pine_gate.py:%s); treat as not passed"
                      % (type(exc).__name__, exc, where.lineno))
        self.findings.sort(key=lambda f: (f["line"], f["check"]))

    def find(self, check, line, msg):
        f = {"check": check, "line": line, "message": msg}
        if f not in self.findings:
            self.findings.append(f)

    def note(self, kind, line, msg):
        self.notes.append({"kind": kind, "line": line, "message": msg})

    # ---- stage 1: physical lines to tokens
    def lex(self):
        out = []
        for n, s in enumerate(self.lines, 1):
            lead = s[:len(s) - len(s.lstrip(" \t"))]
            toks = []
            for m in TOKEN_RE.finditer(s):
                k = m.lastgroup
                if k in ("ws", "comment"):
                    continue
                if k == "badstr":
                    self.find("quote", n, "string opened at column %d does not close on its line" % (m.start() + 1))
                    continue
                if k == "bad":
                    self.find("lex", n, "unexpected character %r at column %d" % (m.group(), m.start() + 1))
                    continue
                toks.append(Tok(k, m.group(), n, m.start() + 1))
            for a, b in zip(toks, toks[1:]):
                b.member = a.op(".")
            if toks:
                toks[0].first = True
                if "\t" in lead:
                    self.find("indent", n, "tab in the indentation: the file indents with spaces only")
            out.append((n, len(lead.replace("\t", "    ")), toks))
        return out

    # ---- stage 2: wrapped lines to statements, with bracket balance
    def join(self, phys):
        stmts, cur, gap = [], None, False
        for n, ind, toks in phys:
            if not toks:
                gap = True
                continue
            end = cur.toks[-1] if cur is not None else None
            unfinished = end is not None and end.text in UNFINISHED_ENDS and (end.kind == "op" or end.kw(end.text))
            if cur is not None and (ind % 4 != 0 or unfinished):
                if ind % 4 == 0:
                    self.find("indent", n, "wrapped line indented in fours (%d spaces): line %d ends in '%s', so "
                              "this line continues it, and a wrapped line is never indented in fours"
                              % (ind, end.line, end.text))
                elif ind <= cur.indent:
                    self.find("indent", n, "wrapped line (%d spaces) is not deeper than its statement at line %d "
                              "(%d spaces)" % (ind, cur.line, cur.indent))
                if gap:
                    self.find("indent", n, "wrapped line follows a blank or comment-only line")
                cur.toks += toks
                cur.last_line = n
            else:
                if ind % 4 != 0:
                    self.find("indent", n, "indentation of %d spaces is neither a block (fours) nor a wrapped line "
                              "of a statement" % ind)
                if cur is not None:
                    self.balance(cur, n)
                cur = Stmt(n, ind, toks)
                stmts.append(cur)
            gap = False
        if cur is not None:
            self.balance(cur, None)
        for st in stmts:
            st.text = "\n".join(self.lines[st.line - 1:st.last_line])
        return stmts

    def balance(self, st, next_line):
        stack = []
        for t in st.toks:
            if t.kind != "op":
                continue
            if t.text in "([":
                stack.append(t)
            elif t.text in ")]":
                if not stack:
                    st.broken = True
                    self.find("bracket", t.line, "'%s' at column %d closes nothing" % (t.text, t.col))
                    return
                o = stack.pop()
                if o.text != PAIR[t.text]:
                    st.broken = True
                    self.find("bracket", t.line, "'%s' at column %d closes '%s' opened at line %d column %d"
                              % (t.text, t.col, o.text, o.line, o.col))
                    return
        if stack:
            o = stack[-1]
            st.broken = True
            tail = ("line %d starts a new statement in fours: a bracket is missing, or that line is a wrapped "
                    "line indented in fours" % next_line) if next_line else "the file ends"
            self.find("bracket", o.line, "'%s' at column %d is never closed; %s" % (o.text, o.col, tail))

    # ---- stage 3: blocks from indentation
    def build_tree(self, stmts):
        root = Stmt(0, -4, [])
        root.kind = "root"
        stack = [root]              # stack[k] holds the statements of level k
        last = None
        for st in stmts:
            lv = st.level
            if last is not None and lv > last.level:
                if lv > last.level + 1:
                    self.find("indent", st.line, "indented %d levels deeper than line %d: a block is one level "
                              "(four spaces)" % (lv - last.level, last.line))
                st.level = last.level + 1
                stack = stack[:last.level + 1] + [last]
            else:
                stack = stack[:lv + 1]
            stack[-1].children.append(st)
            last = st
        return root

    # ---- stage 4: what each statement is
    def classify_block(self, stmts, parent):
        before = None                       # effective kind of the previous sibling, for else pairing
        for st in stmts:
            try:
                if st.broken:
                    raise ParseError("skipped: unbalanced brackets")
                self.classify(st, parent)
            except ParseError as e:
                self.syntax_error(st, e)
                self.lenient_declare(st)
            kind = st.struct or st.kind
            if st.kind in ("elif", "else") and before not in ("if", "elif"):
                self.find("syntax", st.line, "'%s' without an 'if' before it at the same indentation"
                          % ("else if" if st.kind == "elif" else "else"))
            before = kind
            opener = kind in ("func", "type", "enum", "if", "elif", "else", "for", "while", "switch", "arm")
            if st.broken:
                pass                        # already reported; its block is not judged
            elif st.children and (not opener or st.inline is not None):
                self.find("indent", st.children[0].line, "indented under line %d, which opens no block" % st.line)
            elif not st.children and opener and st.inline is None:
                self.find("body", st.line, {
                    "func": "'=>' has no body: no value on the line and no indented block under it",
                    "arm": "'=>' has neither a value nor a block", "type": "type has no fields",
                    "enum": "enum has no fields", "switch": "switch has no arms",
                }.get(kind, "'%s' has no indented block under it" % kind.replace("elif", "else if")))
            self.classify_block(st.children, kind if kind in ("type", "enum", "switch") and not st.broken else None)

    def syntax_error(self, st, e):
        st.kind, st.broken = "bad", True
        if e.msg.startswith("skipped"):
            return
        tok = e.tok
        check, msg = "syntax", e.msg
        if "is read as a wrapped line" in msg:
            check = "indent"
        elif tok is not None and tok.first and tok.line != st.line:
            i = st.toks.index(tok)
            before = st.toks[i - 1]
            if not (before.text in LINE_OPEN_ENDS and (before.kind == "op" or before.kw(before.text))) \
                    and not (tok.kind == "op" and tok.text not in "([") and not (tok.kw("and") or tok.kw("or")):
                check = "indent"
                msg = ("line %d is indented as a wrapped line, but line %d is already a complete statement (%s)"
                       % (tok.line, before.line, e.msg))
        self.find(check, tok.line if tok is not None else st.line, msg)

    def lenient_declare(self, st):
        """A statement that failed to parse still declares its names, so one error does not cascade."""
        toks = st.toks
        i = depth0(toks, {"=", "=>"} | ASSIGN_OPS)
        if i <= 0:
            return
        if toks[i].text == "=":
            head = [t for t in toks[:i] if t.kind == "id"]
            if toks[0].op("["):
                st.names, st.kind = [t.text for t in head], "badtuple"
            elif head and toks[i - 1].kind == "id":
                st.names, st.kind = [head[-1].text], "baddecl"
        elif toks[i].text == "=>" and st.level == 0:
            p = 1 if toks[0].kw("method") else 0
            if p < len(toks) and toks[p].kind == "id":
                st.name, st.kind = toks[p].text, "badfunc"
                st.is_method = p == 1

    def classify(self, st, parent):
        toks = st.toks
        t0 = toks[0]
        if parent == "type":
            return self.parse_field(st)
        if parent == "enum":
            p = Parser(toks)
            st.kind, st.name = "enumfield", p.ident("enum field name").text
            if p.eat_op("="):
                st.expr = p.expr()
            return p.finish("enum field")
        if parent == "switch":
            return self.parse_arm(st)
        head = toks[1:] if t0.kw("export") else toks
        h0 = head[0] if head else t0
        if h0.kw("type") and len(head) == 2 and head[1].kind == "id" and st.level == 0:
            st.kind, st.name = "type", head[1].text
            return
        if h0.kw("enum") and len(head) == 2 and head[1].kind == "id" and st.level == 0:
            st.kind, st.name = "enum", head[1].text
            return
        if t0.kw("import"):
            st.kind = "import"
            st.name = toks[-1].text if len(toks) > 2 and toks[-2].kw("as") else None
            return
        if t0.kw("if"):
            st.kind, st.cond = "if", self.whole(toks[1:], "condition", t0)
            return
        if t0.kw("else"):
            if len(toks) > 1 and toks[1].kw("if"):
                st.kind, st.cond = "elif", self.whole(toks[2:], "condition", toks[1])
            elif len(toks) == 1:
                st.kind = "else"
            else:
                raise ParseError("unexpected %r after 'else'" % toks[1].text, toks[1])
            return
        if t0.kw("for"):
            st.kind = "for"
            return self.parse_for(st, toks[1:], t0)
        if t0.kw("while"):
            st.kind, st.cond = "while", self.whole(toks[1:], "condition", t0)
            return
        if t0.kw("switch"):
            st.kind = "switch"
            st.cond = self.whole(toks[1:], "switch subject", t0) if len(toks) > 1 else None
            return
        if t0.kw("break") or t0.kw("continue"):
            st.kind = t0.text
            if len(toks) > 1:
                raise ParseError("unexpected %r after '%s'" % (toks[1].text, t0.text), toks[1])
            return
        if st.level == 0 and self.parse_func(st, head):
            return
        self.parse_simple(st, toks)

    def whole(self, toks, what, anchor):
        if not toks:
            raise ParseError("%s expected, found the end of the statement" % what, anchor)
        p = Parser(toks)
        e = p.expr()
        p.finish(what)
        return e

    def parse_simple(self, st, toks):
        """Declaration, assignment or expression statement."""
        i = depth0(toks, {"=", "=>"} | ASSIGN_OPS)
        if i < 0:
            st.kind, st.expr = "expr", self.whole(toks, "expression", toks[0])
            return
        op = toks[i]
        if op.text == "=>":
            raise ParseError("'=>' here is neither a function header at column 0 nor a switch arm", op)
        if i == 0:
            raise ParseError("nothing on the left of '%s'" % op.text, op)
        if op.text == "=":
            st.kind = "decl"
            self.parse_decl_left(st, toks[:i])
        else:
            st.kind, st.op = "assign", op.text
            p = Parser(toks[:i])
            st.target = p.postfix()
            p.finish("assignment target")
            if dotted(st.target) is None:
                raise ParseError("the left side of '%s' is not a variable or a field" % op.text, toks[0])
        rhs = toks[i + 1:]
        if rhs and rhs[0].kind == "id" and not rhs[0].member and rhs[0].text in ("switch", "if", "for", "while"):
            st.struct = rhs[0].text
            if st.struct == "for":
                self.parse_for(st, rhs[1:], rhs[0])
            elif st.struct == "switch" and len(rhs) == 1:
                st.cond = None
            else:
                st.cond = self.whole(rhs[1:], "condition", rhs[0])
        else:
            st.expr = self.whole(rhs, "right side of '%s'" % op.text, op)

    def parse_decl_left(self, st, left):
        if left[0].op("["):
            if not left[-1].op("]"):
                raise ParseError("unexpected %r after the tuple of names" % left[-1].text, left[-1])
            p = Parser(left, 1)
            st.kind = "tuple"
            st.names = [p.ident("name").text]
            while p.eat_op(","):
                st.names.append(p.ident("name").text)
            p.expect_op("]")
            return p.finish("tuple of names")
        p = Parser(left)
        if p.eat_kw("var"):
            st.mode = "var"
        elif p.eat_kw("varip"):
            st.mode = "varip"
        rest = left[p.i:]
        if len(rest) > 1:
            if rest[0].kind == "id" and rest[0].text in QUALIFIERS and len(rest) > 2:
                p.i += 1
            st.type = p.typespec()
        st.names = [p.ident("variable name").text]
        p.finish("declared name")

    def parse_for(self, st, toks, anchor):
        p = Parser(toks)
        if p.eat_op("["):
            st.loop_vars = [p.ident("loop variable").text]
            while p.eat_op(","):
                st.loop_vars.append(p.ident("loop variable").text)
            p.expect_op("]")
        else:
            st.loop_vars = [p.ident("loop variable").text]
        if p.eat_kw("in"):
            st.loop_exprs = [p.expr()]
        else:
            p.expect_op("=")
            st.loop_exprs = [p.expr()]
            if not p.eat_kw("to"):
                raise ParseError("'to' expected in the for header", p.peek() or anchor)
            st.loop_exprs.append(p.expr())
            if p.eat_kw("by"):
                st.loop_exprs.append(p.expr())
        p.finish("for header")

    def parse_field(self, st):
        p = Parser(st.toks)
        st.kind, st.type = "field", p.typespec()
        st.name = p.ident("field name").text
        if p.eat_op("="):
            st.expr = p.expr()
        p.finish("field")

    def parse_arm(self, st):
        i = depth0(st.toks, {"=>"})
        if i < 0:
            raise ParseError("a switch arm needs '=>'", st.toks[0])
        st.kind = "arm"
        st.cond = self.whole(st.toks[:i], "arm condition", st.toks[0]) if i > 0 else None
        self.parse_inline(st, st.toks[i], st.toks[i + 1:])

    def parse_inline(self, st, arrow, rest):
        if not rest:
            return
        if rest[0].line != arrow.line:
            raise ParseError("line %d is read as a wrapped line of the '=>' at line %d: a body under '=>' is a "
                             "block indented by four" % (rest[0].line, arrow.line), rest[0])
        st.inline = Stmt(st.line, st.indent, rest)
        st.inline.text = st.text
        self.parse_simple(st.inline, rest)

    def parse_func(self, st, head):
        """`[method] name(params) => [inline]` at column 0. False when the statement is not one."""
        p = 1 if head[0].kw("method") else 0
        if len(head) < p + 3 or head[p].kind != "id" or not head[p + 1].op("("):
            return False
        d = 0
        for j in range(p + 1, len(head)):
            if head[j].kind == "op" and head[j].text in "([":
                d += 1
            elif head[j].kind == "op" and head[j].text in ")]":
                d -= 1
                if d == 0:
                    break
        if j + 1 >= len(head) or not head[j + 1].op("=>"):
            if p:
                raise ParseError("'=>' expected after the method header", head[min(j + 1, len(head) - 1)])
            return False
        st.kind, st.name, st.is_method = "func", head[p].text, bool(p)
        ps = Parser(head[p + 2:j])
        while not ps.done():
            if ps.peek().kind == "id" and ps.peek().text in QUALIFIERS and ps.peek(1) is not None \
                    and ps.peek(1).kind == "id":
                ps.i += 1
            first = ps.peek()
            nxt = ps.peek(1)
            ptype = None
            if not (nxt is None or nxt.op(",") or nxt.op("=")):
                ptype = ps.typespec()
                first = ps.peek()
            if first is None or first.kind != "id":
                raise ParseError("parameter name expected", first or head[j])
            ps.i += 1
            default = None
            if ps.eat_op("="):
                default = ps.expr()
            st.params.append((first.text, ptype, default))
            if not ps.done():
                ps.expect_op(",")
        if st.is_method and not st.params:
            raise ParseError("a method needs at least one parameter", head[j])
        self.parse_inline(st, head[j + 1], head[j + 2:])
        return True

    def index_globals(self):
        for st in self.root.children:
            names = st.names if st.kind in ("decl", "tuple", "baddecl", "badtuple") else \
                [st.name] if st.kind in ("func", "badfunc", "type", "enum") and st.name else []
            for n in names:
                self.declared_at.setdefault(n, st.line)
                if st.kind in ("func", "badfunc"):
                    self.func_at.setdefault(n, st.line)

    # ---- stage 5: one walk in file order, with scopes
    def walk_block(self, stmts, sc, fn):
        for st in stmts:
            self.walk(st, sc, fn)

    def walk(self, st, sc, fn):
        k = st.kind
        if k == "func":
            self.walk_func(st)
        elif k == "badfunc":
            self.funcs.setdefault(st.name, []).append({"line": st.line, "params": None, "method": st.is_method,
                                                       "arity": None, "sig": None})
        elif k == "type":
            self.walk_type(st)
        elif k == "enum":
            self.enums[st.name] = st.line
        elif k == "import":
            if st.name:
                self.imports.add(st.name)
        elif k in ("if", "elif", "while"):
            self.ev(st.cond, sc, fn, st)
            self.walk_block(st.children, Scope("block", sc), fn)
        elif k == "else":
            self.walk_block(st.children, Scope("block", sc), fn)
        elif k == "for":
            self.walk_for(st, sc, fn)
        elif k == "switch":
            self.walk_switch(st, sc, fn)
        elif k in ("decl", "tuple"):
            self.walk_decl(st, sc, fn)
        elif k in ("baddecl", "badtuple"):
            for n in st.names:
                sc.names.setdefault(n, {"kind": "var", "line": st.line, "type": None, "mode": None})
        elif k == "assign":
            self.walk_value(st, sc, fn)
            self.walk_target(st, sc, fn)
        elif k == "expr":
            self.ev(st.expr, sc, fn, st)

    def walk_value(self, st, sc, fn):
        if st.struct == "for":
            self.walk_for(st, sc, fn)
        elif st.struct == "switch":
            self.walk_switch(st, sc, fn)
        elif st.struct in ("if", "while"):
            self.ev(st.cond, sc, fn, st)
            self.walk_block(st.children, Scope("block", sc), fn)
        else:
            self.ev(st.expr, sc, fn, st)

    def walk_for(self, st, sc, fn):
        for e in st.loop_exprs:
            self.ev(e, sc, fn, st)
        body = Scope("block", sc)
        for v in st.loop_vars:
            self.declare(body, v, st.line, "loop")
        self.walk_block(st.children, body, fn)

    def walk_switch(self, st, sc, fn):
        if st.cond is not None:
            self.ev(st.cond, sc, fn, st)
        for arm in st.children:
            if arm.kind != "arm":
                continue
            if arm.cond is not None:
                self.ev(arm.cond, sc, fn, arm)
            body = Scope("block", sc)
            if arm.inline is not None:
                self.walk(arm.inline, body, fn)
            self.walk_block(arm.children, body, fn)

    def walk_type(self, st):
        if st.name in self.types or st.name in self.enums:
            self.find("duplicate", st.line, "type '%s' is already declared at line %d"
                      % (st.name, self.types.get(st.name, {}).get("line", 0) or self.enums.get(st.name)))
        info = {"line": st.line, "fields": []}
        self.types.setdefault(st.name, info)
        seen = {}
        for f in st.children:
            if f.kind != "field":
                continue
            self.use_type(f.type, f.line)
            if f.expr is not None:
                self.ev(f.expr, self.gscope, None, f)
            if f.name in seen:
                self.find("duplicate", f.line, "field '%s' of type '%s' is already declared at line %d"
                          % (f.name, st.name, seen[f.name]))
            seen[f.name] = f.line
            info["fields"].append(f.name)

    def walk_func(self, st):
        fsc = Scope("function", self.gscope)
        for pname, ptype, default in st.params:
            if ptype:
                self.use_type(ptype, st.line)
            if default is not None:
                self.ev(default, self.gscope, None, st)
            if pname in fsc.names:
                self.find("duplicate", st.line, "parameter '%s' appears twice in %s()" % (pname, st.name))
            fsc.names[pname] = {"kind": "param", "line": st.line, "type": ptype, "mode": None}
        self.calls_by_func.setdefault(st.name, [])
        if st.inline is not None:
            self.walk(st.inline, fsc, st.name)
        self.walk_block(st.children, fsc, st.name)
        sig = tuple(re.sub(r"\s+", "", p[1] or "?") for p in st.params)
        for o in self.funcs.get(st.name, []):
            if o["sig"] == sig and o["method"] == st.is_method:
                self.find("duplicate", st.line, "%s '%s' with the same parameter types is already declared at "
                          "line %d" % ("method" if st.is_method else "function", st.name, o["line"]))
        if st.name in self.gscope.names:
            self.find("duplicate", st.line, "'%s' is already declared as a variable at line %d"
                      % (st.name, self.gscope.names[st.name]["line"]))
        body = st.children if st.children else ([st.inline] if st.inline is not None else [])
        self.funcs.setdefault(st.name, []).append({
            "line": st.line, "params": [(p[0], p[2] is not None) for p in st.params], "method": st.is_method,
            "arity": self.block_arity(body), "sig": sig})

    def walk_decl(self, st, sc, fn):
        if st.type:
            self.use_type(st.type, st.line)
        self.walk_value(st, sc, fn)
        arity = self.expr_arity(st.expr) if st.struct is None else None
        if st.kind == "tuple":
            site = {"line": st.line, "names": len(st.names), "arity": arity, "ok": arity == len(st.names)}
            self.tuple_sites.append(site)
            if arity is None:
                self.note("tuple-unverified", st.line, "cannot establish how many values the right side yields "
                          "for the %d names on the left" % len(st.names))
            elif arity != len(st.names):
                self.find("tuple", st.line, "%d names on the left, but the right side yields %s"
                          % (len(st.names), "%d values" % arity if arity > 1 else "a single value, not a tuple"))
        elif arity is not None and arity > 1:
            self.find("tuple", st.line, "'%s' is one name, but the right side yields a tuple of %d values"
                      % (st.names[0], arity))
        for n in st.names:
            self.declare(sc, n, st.line, "var", st.type, st.mode, st.expr if st.kind == "decl" else None)

    def declare(self, sc, name, line, kind, typ=None, mode=None, expr=None):
        if name in sc.names:
            prev = sc.names[name]
            self.find("duplicate", line, "'%s' is already declared in this scope at line %d (%s)"
                      % (name, prev["line"], "a parameter" if prev["kind"] == "param" else "use ':=' to reassign"))
            return
        if sc.kind == "global" and name in self.funcs:
            self.find("duplicate", line, "'%s' is already declared as a function at line %d"
                      % (name, self.funcs[name][0]["line"]))
        outer, osc = sc.parent.lookup(name) if sc.parent is not None else (None, None)
        if outer is not None and kind == "var":
            self.note("shadow", line, "local '%s' hides the %s declared at line %d"
                      % (name, "global" if osc.kind == "global" else outer["kind"], outer["line"]))
        sc.names[name] = {"kind": kind, "line": line, "type": typ, "mode": mode, "expr": expr}
        if sc.kind != "global":
            self.local_at.setdefault(name, line)

    def walk_target(self, st, sc, fn):
        path = dotted(st.target)
        root = path[0]
        d, where = sc.lookup(root)
        if d is None:
            if root in BUILTIN_ROOTS:
                self.find("undeclared", st.line, "'%s' is a built-in: '%s' cannot assign to it" % (root, st.op))
            else:
                self.find("undeclared", st.line, "'%s' assigns to '%s', which %s" % (st.op, root, self.why(root, st.line)))
            return
        is_global = where.kind == "global"
        if fn is not None and is_global and len(path) == 1:
            self.find("scope", st.line, "function %s() assigns the global '%s' (declared at line %d): Pine "
                      "refuses a global assignment inside a function" % (fn, root, d["line"]))
        if d["kind"] == "param" and len(path) == 1:
            self.find("scope", st.line, "'%s' assigns to the parameter '%s' of %s(): parameters cannot be "
                      "reassigned" % (st.op, root, fn))
        self.assignments.append({"line": st.line, "name": root, "field": ".".join(path[1:]) or None, "op": st.op,
                                 "scope": "global" if is_global else "local", "function": fn,
                                 "declared_at": d["line"]})

    def why(self, name, line):
        if name in self.declared_at and self.declared_at[name] >= line:
            return "is declared only at line %d, not before this use" % self.declared_at[name]
        if name in self.local_at:
            return "is not in scope here (a local of that name is declared at line %d, in a block)" \
                % self.local_at[name]
        if name in self.declared_at:
            return "is not visible here (declared at line %d)" % self.declared_at[name]
        return "is not declared anywhere in the file and is not a built-in"

    def use_type(self, spec, line):
        for name in re.findall(r"[A-Za-z_][A-Za-z0-9_.]*", spec):
            root = name.split(".")[0]
            if root in self.types or root in self.enums or root in BUILTIN_TYPES or root in self.imports:
                continue
            self.find("undeclared", line, "type '%s' %s" % (name, self.why(root, line)))

    def root_kind(self, name, sc, line, report=True):
        d, _ = sc.lookup(name)
        if d is not None:
            return "var"
        if name in self.types or name in self.enums:
            return "type"
        if name in self.funcs:
            return "func"
        if name in BUILTIN_ROOTS or name in self.imports:
            return "builtin"
        if report:
            self.find("undeclared", line, "'%s' %s" % (name, self.why(name, line)))
        return None

    # ---- expressions: names, calls, inventory
    def ev(self, e, sc, fn, st):
        k = e[0]
        if k == "name":
            self.root_kind(e[1], sc, e[2])
            if e[1] in BUILTIN_ROOTS and sc.lookup(e[1])[0] is None:
                self.builtin_refs.append((e[2], e[1], None))
        elif k == "attr":
            path = dotted(e)
            if path is None:
                self.ev(e[1], sc, fn, st)
            elif self.root_kind(path[0], sc, e[3]) == "builtin":
                self.builtin_refs.append((e[3], ".".join(path), None))
        elif k == "call":
            self.ev_call(e, sc, fn, st)
        elif k == "index":
            self.ev(e[1], sc, fn, st)
            self.ev(e[2], sc, fn, st)
        elif k == "unary":
            self.ev(e[2], sc, fn, st)
        elif k == "bin":
            self.ev(e[2], sc, fn, st)
            self.ev(e[3], sc, fn, st)
        elif k == "tern":
            for x in e[1:]:
                self.ev(x, sc, fn, st)
        elif k == "tuple":
            for x in e[1]:
                self.ev(x, sc, fn, st)
        elif k == "paren":
            self.ev(e[1], sc, fn, st)

    def ev_call(self, e, sc, fn, st):
        _, f, targs, args, kwargs, line = e
        for spec in targs:
            self.use_type(spec, line)
        path = dotted(f)
        if path is not None and len(path) == 1:
            name = path[0]
            if name in self.funcs:
                self.check_user_call(name, e, False, line)
                self.calls_by_func.setdefault(fn, []).append(name)
            elif name in BUILTIN_FUNCS:
                self.builtin_call(name, e, fn, st)
            elif name in self.declared_at and self.declared_at[name] >= line:
                self.find("undeclared", line, "%s() is called here but declared only at line %d"
                          % (name, self.declared_at[name]))
            else:
                self.find("undeclared", line, "%s() is not a declared function, method or built-in" % name)
        elif path is not None:
            kind = self.root_kind(path[0], sc, line)
            member = path[-1]
            if kind == "var":
                self.method_call(member, e, fn, line)
                self.touch(path[0], member, sc, fn, line)
            elif kind == "type":
                if len(path) == 2 and member == "new" and path[0] in self.types:
                    self.check_new(path[0], e, line)
                elif member in self.funcs:
                    self.check_user_call(member, e, False, line)
            elif kind == "builtin":
                self.builtin_call(".".join(path), e, fn, st)
                if path[0] in OBJECT_NAMESPACES and args and args[0][0] == "name" \
                        and not member.startswith("new") and member != "from":
                    self.touch(args[0][1], member, sc, fn, line)      # line.delete(x), array.push(a, v)
        else:
            self.ev(f[1] if f[0] == "attr" else f, sc, fn, st)
            if f[0] == "attr":
                self.method_call(f[2], e, fn, line)
        for a in args:
            self.ev(a, sc, fn, st)
        for _, v, _ in kwargs:
            self.ev(v, sc, fn, st)

    def touch(self, root, member, sc, fn, line):
        """Record `root.member(...)` on a variable: compare.py lists the ones that may change an object."""
        d, where = sc.lookup(root)
        if d is not None:
            self.receiver_calls.append({"line": line, "name": root, "member": member, "function": fn,
                                        "scope": "global" if where.kind == "global" else "local"})

    def method_call(self, member, e, fn, line):
        """`value.member(...)`: a user method (checked), one declared further down (finding) or a built-in."""
        if member in self.funcs:
            self.check_user_call(member, e, True, line)
            self.calls_by_func.setdefault(fn, []).append(member)
        elif member in self.func_at:
            self.find("undeclared", line, ".%s() is called here but declared only at line %d"
                      % (member, self.func_at[member]))
        else:
            self.method_refs.append((line, member))

    def check_user_call(self, name, e, bound, line):
        args, kwargs = e[3], e[4]
        npos = len(args) + (1 if bound else 0)
        names = [k for k, _, _ in kwargs]
        shapes = []
        for o in self.funcs[name]:
            if o["params"] is None:
                return
            if bound and not o["method"]:
                continue
            ps = o["params"]
            shapes.append("%d%s" % (len(ps) - (1 if bound else 0), " (line %d)" % o["line"]))
            rest = [p for p, _ in ps[npos:]]
            if npos <= len(ps) and len(set(names)) == len(names) and all(k in rest for k in names) \
                    and all(has_default or p in names for p, has_default in ps[npos:]):
                self.user_calls += 1
                return
        if not shapes:
            if name in BUILTIN_METHODS:
                return
            self.find("call", line, "%s() is a function, not a method: it cannot be called on a value" % name)
            return
        if bound and name in BUILTIN_METHODS:
            return
        self.find("call", line, "%s%s() is called with %d argument%s%s, but takes %s" % (
            "." if bound else "", name, len(args) + len(kwargs), "" if len(args) + len(kwargs) == 1 else "s",
            " (%s by name)" % ", ".join(names) if names else "", " or ".join(shapes)))

    def check_new(self, tname, e, line):
        fields, args, kwargs = self.types[tname]["fields"], e[3], e[4]
        names = [k for k, _, _ in kwargs]
        self.new_calls += 1
        if len(args) > len(fields):
            self.find("call", line, "%s.new() is given %d positional values, but the type has %d fields"
                      % (tname, len(args), len(fields)))
        for k in names:
            if k not in fields:
                self.find("call", line, "%s.new() names '%s', which is not a field of the type" % (tname, k))
            elif k in fields[:len(args)] or names.count(k) > 1:
                self.find("call", line, "%s.new() sets the field '%s' twice" % (tname, k))

    def builtin_call(self, path, e, fn, st):
        args, kwargs, line = e[3], e[4], e[5]
        self.builtin_refs.append((line, path, (len(args), tuple(k for k, _, _ in kwargs))))
        if path in PLOT_FAMILY:
            self.plots.append({"kind": path, "title": self.title(e, PLOT_FAMILY[path]), "line": line,
                               "text": st.text})
        elif path == "input" or path.startswith("input."):
            var = st.names[0] if st.kind == "decl" and len(st.names) == 1 else None
            self.inputs.append({"var": var, "kind": path[6:] or "input", "title": self.title(e, 1), "line": line,
                                "text": st.text})
        elif path.startswith("request."):
            self.requests.append({"function": path, "line": line, "inside": fn})
        elif path == "alert":
            self.alerts.append({"line": line, "text": st.text})

    @staticmethod
    def title(e, pos):
        for k, v, _ in e[4]:
            if k == "title":
                return unquote(v[1]) if v[0] == "str" else None
        if len(e[3]) > pos and e[3][pos][0] == "str":
            return unquote(e[3][pos][1])
        return None

    # ---- tuples
    def expr_arity(self, e):
        """Number of values an expression yields: n for a tuple, 1 for a value, None when unknown."""
        if e is None:
            return None
        if e[0] == "tuple":
            return len(e[1])
        if e[0] == "paren":
            return self.expr_arity(e[1])
        if e[0] == "tern":
            a, b = self.expr_arity(e[2]), self.expr_arity(e[3])
            return a if a == b else None
        if e[0] != "call":
            return 1
        f, args, kwargs = e[1], e[3], e[4]
        path = dotted(f)
        name = path[-1] if path is not None else (f[2] if f[0] == "attr" else None)
        full = ".".join(path) if path is not None else None
        bare = path is not None and len(path) == 1
        if full in REQUEST_EXPRESSION and path[0] not in self.gscope.names:
            for k, v, _ in kwargs:
                if k == "expression":
                    return self.expr_arity(v)
            pos = REQUEST_EXPRESSION[full]
            return self.expr_arity(args[pos]) if len(args) > pos else None
        if name in self.funcs and (bare or path is None or path[0] not in BUILTIN_NAMESPACES):
            npos = len(args) + len(kwargs) + (0 if bare else 1)
            fits = [o for o in self.funcs[name] if o["params"] is not None and len(o["params"]) == npos]
            got = {o["arity"] for o in (fits or self.funcs[name])}
            return got.pop() if len(got) == 1 else None
        if full in BUILTIN_TUPLES:
            return BUILTIN_TUPLES[full]
        if full == "ta.vwap":
            return 3 if len(args) + len(kwargs) >= 3 else 1
        return 1

    def block_arity(self, stmts):
        if not stmts or stmts[-1].broken:
            return None
        last = stmts[-1]
        if last.kind in ("if", "elif", "else"):
            chain, i = [last], len(stmts) - 2
            while chain[0].kind in ("elif", "else") and i >= 0:
                chain.insert(0, stmts[i])
                i -= 1
            return self.unify([self.block_arity(c.children) for c in chain], last.line)
        if last.kind == "switch":
            arms = [a for a in last.children if a.kind == "arm"]
            return self.unify([self.block_arity(a.children or ([a.inline] if a.inline is not None else []))
                               for a in arms], last.line)
        if last.kind == "expr":
            return self.expr_arity(last.expr)
        return 1

    def unify(self, arities, line):
        known = {a for a in arities if a is not None}
        if len(known) > 1:
            self.find("tuple", line, "the branches of the block ending here yield different numbers of values (%s)"
                      % ", ".join(str(a) for a in sorted(known)))
            return None
        return known.pop() if known and None not in arities else None

    def check_budgets(self):
        if len(self.plots) > PLOT_BUDGET:
            self.find("budget", self.plots[PLOT_BUDGET]["line"], "%d plot-family calls, the budget is %d"
                      % (len(self.plots), PLOT_BUDGET))
        if len(self.requests) > REQUEST_BUDGET:
            self.find("budget", self.requests[REQUEST_BUDGET]["line"], "%d request.* calls, the budget is %d"
                      % (len(self.requests), REQUEST_BUDGET))

    # ---- J-8 vocabulary notes
    def vocabulary(self):
        paths, shapes = set(), {}
        for _, path, shape in self.builtin_refs:
            paths.add(path)
            if shape is not None:
                s = shapes.setdefault(path, [0, set()])
                s[0] = max(s[0], shape[0])
                s[1].update(shape[1])
        return paths, shapes

    def add_vocabulary_notes(self, vocab_gates):
        paths, shapes, methods = set(), {}, set()
        for g in vocab_gates:
            p, s = g.vocabulary()
            paths |= p
            methods |= {m for _, m in g.method_refs}
            for k, (n, names) in s.items():
                t = shapes.setdefault(k, [0, set()])
                t[0] = max(t[0], n)
                t[1] |= names
        seen = set()
        for line, member in self.method_refs:
            if member not in methods and member not in seen:
                seen.add(member)
                self.note("j8", line, ".%s() is neither a method declared in this file nor a method the baseline "
                          "or the reference calls on a value" % member)
        for line, path, shape in self.builtin_refs:
            if path not in paths:
                if path not in seen:
                    self.note("j8", line, "built-in '%s' does not occur in the baseline or the reference" % path)
                seen.add(path)
            elif shape is not None and path in shapes:
                extra = [k for k in shape[1] if k not in shapes[path][1]]
                key = (path, tuple(extra), shape[0] > shapes[path][0])
                if (extra or shape[0] > shapes[path][0]) and key not in seen:
                    seen.add(key)
                    self.note("j8", line, "%s() is called in a shape the baseline and the reference never use%s%s"
                              % (path, ": argument name " + ", ".join(extra) if extra else "",
                                 ": %d positional arguments" % shape[0] if shape[0] > shapes[path][0] else ""))

    # ---- report
    def report(self):
        by_kind, by_req = {}, {}
        for p in self.plots:
            by_kind[p["kind"]] = by_kind.get(p["kind"], 0) + 1
        for r in self.requests:
            by_req[r["function"]] = by_req.get(r["function"], 0) + 1
        gl = self.root.children
        fn = [o for v in self.funcs.values() for o in v]
        expanded = sum(self.expansion(r["inside"], set()) for r in self.requests)
        return {
            "file": self.name, "lines": len(self.lines), "eol": self.eol + (" (mixed)" if self.mixed_eol else ""),
            "final_newline": self.final_newline, "pass": not self.findings,
            "findings": self.findings, "notes": self.notes,
            "budgets": {"plot_family": {"used": len(self.plots), "limit": PLOT_BUDGET, "by_kind": by_kind},
                        "requests": {"used": len(self.requests), "limit": REQUEST_BUDGET, "by_function": by_req,
                                     "expanded_through_call_sites": expanded}},
            "plots": [{k: p[k] for k in ("kind", "title", "line")} for p in self.plots],
            "inputs": [{k: p[k] for k in ("var", "kind", "title", "line")} for p in self.inputs],
            "requests": self.requests,
            "tuple_sites": self.tuple_sites,
            "tuple_sites_checked": sum(1 for s in self.tuple_sites if s["arity"] is not None),
            "stats": {"types": len(self.types), "methods": sum(1 for o in fn if o["method"]),
                      "functions": sum(1 for o in fn if not o["method"]),
                      "global_declarations": len(self.gscope.names),
                      "global_var_keyword": sum(1 for s in gl if s.kind == "decl" and s.mode == "var"),
                      "statements": sum(1 for _ in self.all_statements()),
                      "user_calls_checked": self.user_calls, "new_calls_checked": self.new_calls},
        }

    def expansion(self, fn, seen):
        """How many times a request written inside `fn` is instantiated: once per call site, transitively."""
        if fn is None:
            return 1
        if fn in seen:
            return 0
        callers = [c for c, callees in self.calls_by_func.items() for x in callees if x == fn]
        return sum(self.expansion(c, seen | {fn}) for c in callers)

    def all_statements(self, stmts=None):
        for st in (self.root.children if stmts is None else stmts):
            yield st
            yield from self.all_statements(st.children)


# --------------------------------------------------------------------------- stage P: the real parser
def _parser_worker(site, files):
    """Runs in `python3 -I`. One JSON line per file. The library is the only third-party code run."""
    if site and os.path.isdir(site):
        sys.path.insert(0, site)
    try:
        from importlib.metadata import version
        from antlr4 import CommonTokenStream, InputStream
        from antlr4.atn.PredictionMode import PredictionMode
        from pynescript.ast.grammar.antlr4.error_listener import PinescriptErrorListener
        from pynescript.ast.grammar.antlr4.lexer import PinescriptLexer
        from pynescript.ast.grammar.antlr4.parser import PinescriptParser
        ver = "pynescript " + version("pynescript")
    except Exception as exc:
        print(json.dumps({"status": "unavailable", "detail": "%s: %s" % (type(exc).__name__, exc)}), flush=True)
        return
    for path in files:
        t0 = time.time()
        src = open(path, "rb").read().decode("utf-8")
        out = {"file": path, "parser": ver}
        for mode in (PredictionMode.SLL, PredictionMode.LL):   # SLL first; an SLL error is confirmed in LL
            try:
                lexer = PinescriptLexer(InputStream(src))
                parser = PinescriptParser(CommonTokenStream(lexer))
                for r in (lexer, parser):
                    r.removeErrorListeners()
                    r.addErrorListener(PinescriptErrorListener.INSTANCE)
                parser._interp.predictionMode = mode
                parser.start_script()
                out.update(status="ok", detail=None, line=None)
                break
            except RecursionError:
                out.update(status="error", detail="parser recursion limit", line=None)
            except Exception as exc:
                det = getattr(exc, "details", None)
                out.update(status="error", line=getattr(det, "lineno", None),
                           detail=" / ".join(str(exc).strip().splitlines()[:1])[:300])
        out["seconds"] = round(time.time() - t0, 1)
        print(json.dumps(out), flush=True)


def run_parser(paths, mode="auto", timeout=1800):
    """Stage P for a list of files. Returns {path: verdict}. Verdicts are cached by sha256."""
    result, todo = {}, []
    if mode == "off":
        return {p: {"status": "skipped", "detail": "--parser off"} for p in paths}
    cache = {}
    try:
        cache = json.load(open(PARSER_CACHE))
    except Exception:
        pass
    digests = {p: hashlib.sha256(open(p, "rb").read()).hexdigest() for p in paths}
    for p in paths:
        if digests[p] in cache:
            result[p] = dict(cache[digests[p]], cached=True)
        else:
            todo.append(p)
    if todo:
        sys.stderr.write("stage P: parsing %d file(s) with pynescript; a cold run takes about four minutes, "
                         "the verdict is cached afterwards (--parser off skips it)\n" % len(todo))
        try:
            proc = subprocess.run([sys.executable, "-I", os.path.abspath(__file__), "--parser-worker", PARSER_SITE]
                                  + todo, capture_output=True, text=True, timeout=timeout)
            lines = [json.loads(x) for x in proc.stdout.splitlines() if x.startswith("{")]
        except subprocess.TimeoutExpired:
            lines = [{"status": "timeout", "detail": "no verdict within %d s" % timeout}]
        if lines and lines[0]["status"] in ("unavailable", "timeout"):
            for p in todo:
                result[p] = lines[0]
        else:
            for v in lines:
                p = v.pop("file")
                result[p] = v
                cache[digests[p]] = v
            for p in todo:
                result.setdefault(p, {"status": "unavailable", "detail": "the parser child gave no verdict"})
            try:
                os.makedirs(CACHE_DIR, exist_ok=True)
                json.dump(cache, open(PARSER_CACHE, "w"), indent=1)
            except OSError:
                pass
    return result


# --------------------------------------------------------------------------- entry points
def analyze(text, name="<text>", vocab=None):
    """Stage S on a text. `vocab`: list of Gate objects whose built-ins form the J-8 vocabulary."""
    g = Gate(text, name)
    if vocab:
        g.add_vocabulary_notes(vocab)
    return g


def read_text(path):
    return open(path, "rb").read().decode("utf-8")


def default_vocab_files():
    base = os.path.dirname(TOOL_DIR)
    out = []
    for d in ("baseline", "reference"):
        folder = os.path.join(base, d)
        if os.path.isdir(folder):
            out += sorted(os.path.join(folder, f) for f in os.listdir(folder) if f.endswith(".pine"))
    return out


def gate_file(path, parser="auto", vocab_files=None):
    """Both stages on a file. Returns (Gate, report dict)."""
    files = default_vocab_files() if vocab_files is None else vocab_files
    vocab = [Gate(read_text(f), f) for f in files]
    raw = open(path, "rb").read()
    g = analyze(raw.decode("utf-8"), path, vocab)
    verdict = run_parser([path], parser)[path]
    if verdict["status"] == "error":
        g.find("parser", verdict.get("line") or 0, "%s rejects the file: %s" % (verdict["parser"], verdict["detail"]))
        g.findings.sort(key=lambda f: (f["line"], f["check"]))
    rep = g.report()
    rep["sha256"] = hashlib.sha256(raw).hexdigest()
    rep["vocabulary"] = [os.path.relpath(f, os.path.dirname(TOOL_DIR)) for f in files]
    rep["parser"] = verdict
    rep["parser_path"] = {
        "ok": "stage P ran: %s accepts the file; stage S ran" % verdict.get("parser"),
        "error": "stage P ran: %s rejects the file; stage S ran" % verdict.get("parser"),
    }.get(verdict["status"], "stage S only (stage P %s: %s)" % (verdict["status"], verdict.get("detail")))
    return g, rep


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--parser-worker"]:
        _parser_worker(argv[1], argv[2:])
        return 0
    ap = argparse.ArgumentParser(description="Offline structural gate for a Pine Script v6 file.")
    ap.add_argument("file")
    ap.add_argument("--json", action="store_true", help="print the full report as JSON")
    ap.add_argument("--parser", choices=("auto", "on", "off"), default="auto",
                    help="stage P: auto = when pynescript is importable (default), on = required, off = skip")
    ap.add_argument("--vocab", nargs="*", default=None, help="files that define the J-8 vocabulary "
                    "(default: ../baseline/*.pine and ../reference/*.pine)")
    a = ap.parse_args(argv)
    try:
        g, rep = gate_file(a.file, a.parser, a.vocab)
    except (OSError, UnicodeDecodeError) as exc:
        sys.stderr.write("pine_gate: cannot read %s: %s\n" % (a.file, exc))
        return 2
    if a.parser == "on" and rep["parser"]["status"] not in ("ok", "error"):
        sys.stderr.write("pine_gate: --parser on, but stage P is %s (%s)\n"
                         % (rep["parser"]["status"], rep["parser"].get("detail")))
        return 2
    if a.json:
        print(json.dumps(rep, indent=1, ensure_ascii=False))
    else:
        b = rep["budgets"]
        print("%s  sha256 %s" % (a.file, rep["sha256"][:16]))
        print("  %d lines, %s, %s" % (rep["lines"], rep["eol"], rep["parser_path"]))
        print("  plot-family %d/%d %s · request.* %d/%d · inputs %d · tuple sites checked %d"
              % (b["plot_family"]["used"], PLOT_BUDGET, b["plot_family"]["by_kind"], b["requests"]["used"],
                 REQUEST_BUDGET, len(rep["inputs"]), rep["tuple_sites_checked"]))
        s = rep["stats"]
        print("  %d types, %d methods, %d functions, %d global declarations (%d with var), %d user calls and "
              "%d .new checked" % (s["types"], s["methods"], s["functions"], s["global_declarations"],
                                   s["global_var_keyword"], s["user_calls_checked"], s["new_calls_checked"]))
        for f in rep["findings"]:
            print("  %s:%d: [%s] %s" % (os.path.basename(a.file), f["line"], f["check"], f["message"]))
        j8 = [n for n in rep["notes"] if n["kind"] == "j8"]
        for n in j8:
            print("  note %s:%d: [j8] %s" % (os.path.basename(a.file), n["line"], n["message"]))
        print("  %s: %d finding(s), %d J-8 note(s), %d shadowing note(s)"
              % ("PASS" if rep["pass"] else "FAIL", len(rep["findings"]), len(j8), len(rep["notes"]) - len(j8)))
    return 0 if rep["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
