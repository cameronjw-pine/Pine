"""Twin · display language v663: what ICT_Range_Engine_v6.6.3.pine draws, object by object.

Scene facts in, display list out. No drawing here. Every colour, transparency, style, width,
text, label style and anchor is taken from the baseline's drawing code; the inventory with line
numbers is scratch/C_edit_plan.md §1 and the tags (A1 … B14) below point into it.

Input defaults are assumed except the two the scene needs: Bias source = Manual Bullish and
Show live order blocks = on. Colours are the baseline's fixed inputs whatever the chart theme.
"""
from tv import (BAR_OFFSET, LABEL_PX, TABLE_PX, BgCol, Cell, Fill, Label, Line, Shape, Table, parse_time, rgb,
                shape_y)

INK = rgb("#8a8f98")          # 330
ACCENT = rgb("#3ba99c")       # 328
ACCENT_BEAR = rgb("#c05a5a")  # 329
FIB = rgb("#ffb74d")          # 331
OPEN = rgb("#5b7fa6")         # 1025
BLOCK_BUY, BLOCK_SELL = rgb("#3ba99c"), rgb("#c05a5a")   # 1263–1264
BLOCK_LIVE, BLOCK_LIVE_TRANSP = rgb("#8a8f98"), 40       # 1265
TABLE_BG = (18, 20, 24)       # 3298
TINY = LABEL_PX["tiny"]

ARROW = {1: "▲", -1: "▼", 0: "—"}


def _tag(x, y, text, color, transp, style="none", name="", kind="tag"):
    return Label(x, y, text, style, TINY, color, transp, name=name, kind=kind)


def build(scene, cam, tape):
    """Returns (items, tables)."""
    d, mod = scene["day"], scene["modules"]
    u = d["unit"]
    items = []
    X, Y = cam.xt, cam.y
    acc = ACCENT_BEAR if d["bias"] < 0 else ACCENT
    x_src, x_bind, x_end = X(u["start"]), X(u["bound_at"]), X(u["t_end"])
    x_tc = cam.x(cam.last + 1)                       # time_close of the last bar
    bars = {t: (o, h, l, c) for t, o, h, l, c in tape}

    # ── Day engine ──────────────────────────────────────────────────────────────────────
    for s in d["previous_seeds"] + [d["seed"]]:      # A1
        items.append(Fill(X(s["start"]), Y(s["high"]), X(s["end"]), Y(s["low"]), INK, 92, name="seed box"))
    items.append(Fill(x_src, Y(u["high"]), x_end, Y(u["low"]), INK, 94, name="unit box"))      # A3
    for p in (u["high"], u["low"]):                  # A4
        items.append(Line(x_src, Y(p), x_end, Y(p), INK, 55, "solid", 1, name="unit edge"))
    for r in d["rungs"]:                             # A6, A7
        v = r["v663"]
        items.append(Line(x_bind, Y(r["price"]), x_end, Y(r["price"]), acc, v["line_transp"], v["style"], v["width"],
                          name="rung " + r["code"]))
        items.append(_tag(x_end, Y(r["price"]), r["code"], acc, v["tag_transp"], name="rung " + r["code"]))
    for p, text, style in ((d["fib_up"], "0.618 ▲", "lower_left"), (d["fib_dn"], "0.618 ▼", "upper_left")):   # A8
        items.append(Line(x_src, Y(p), x_end, Y(p), FIB, 30, "dashed", 1, name=text))
        items.append(_tag(x_end, Y(p), text, FIB, 20, style, name=text))
    items.append(Line(x_src, Y(d["eq"]), x_end, Y(d["eq"]), INK, 45, "dotted", 1, name="EQ"))    # A9
    items.append(_tag(x_end, Y(d["eq"]), "EQ", INK, 35, name="EQ"))
    mo = d["midnight_open"]                          # A10
    items.append(Line(X(mo["time"]), Y(mo["price"]), X(mo["end"]), Y(mo["price"]), OPEN, 30, "solid", 1, name="midnight open"))
    ld = d["london"]                                 # A12, A13
    prot, opp = (ld["low"], ld["high"]) if d["bias"] > 0 else (ld["high"], ld["low"])
    word = "LDN low" if d["bias"] > 0 else "LDN high"
    items.append(Line(X(ld["from"]), Y(prot), X(ld["to"]), Y(prot), acc, 20, "solid", 1, name=word))
    items.append(Line(X(ld["from"]), Y(opp), X(ld["to"]), Y(opp), INK, 72, "dotted", 1, name="London opposite"))
    items.append(_tag(X(ld["to"]), Y(prot), word + " · stop ref — never trail inside", acc, 20, name=word))
    j = d["judas"]                                   # A15, A17
    xj = X(j["bar"])
    items.append(BgCol(xj - cam.spacing / 2, xj + cam.spacing / 2, acc, 85, name="Judas column"))
    items.append(Shape(xj, shape_y("belowbar", cam, "tiny", bar_low=j["low"]), "triangleup", acc, 0, name="Judas"))

    # ── V6/V7 profile at stage 3 (f_mmGuide, 2863–2884) ─────────────────────────────────
    p = mod["profile"]
    shade = ACCENT if p["side"] > 0 else ACCENT_BEAR
    x_txt = cam.x(cam.last + 3)                      # time_close + 2 bars
    o = p["origin"]
    items.append(Fill(X(o["start"]), Y(o["high"]), X(o["id"]), Y(o["low"]), shade, 92, border=shade, border_transp=60,
                      name="profile origin"))                                                   # B3
    items.append(Line(X(o["id"]), Y(p["objective"]), x_tc, Y(p["objective"]), shade, 0, "dashed", 1, name="clear"))   # B4
    items.append(_tag(x_txt, Y(p["objective"]), "clear", shade, 0, "left", name="clear"))
    tally = " ×%d" % p["returns"] if p["returns"] > 1 else ""
    merged = p["block_merged_with_level"]
    items.append(Line(X(o["id"]), Y(p["dest"]["price"]), x_tc, Y(p["dest"]["price"]), INK, 20, "solid", 1, name="mapped level"))   # B5
    items.append(_tag(x_txt, Y(p["dest"]["price"]), p["dest"]["text"] + (" · OB" + tally if merged else ""), INK, 0, "left",
                      name="mapped level"))
    items.append(Line(X(p["extreme"]["at"]), Y(p["extreme"]["price"]), x_tc, Y(p["extreme"]["price"]), shade, 30, "dotted", 1,
                      name="profile extreme"))                                                  # B7
    b = p["block"]                                                                              # B8
    items.append(Line(X(b["at"]), Y(b["level"]), x_tc, Y(b["level"]), shade, 0, "solid", 1, name="profile block"))
    if not merged:
        items.append(_tag(x_txt, Y(b["level"]), "OB" + tally, shade, 0, "left", name="profile block"))

    # ── V5 register, Lines mode with live blocks on (f_obLines, f_obCluster, 3155–3200) ──
    blk = mod["blocks"]
    close = d["last_close"]
    x1, x2 = cam.x(cam.last + 2), cam.x(cam.last + 5)   # time_close + 1 bar → + 4 bars
    for want in (1, -1):
        row = sorted((c for c in blk["candidates"] if c["expected"] == want), key=lambda c: c["line_at"])
        clusters, members, prior = [], [], None
        for c in row:
            if members and c["line_at"] - prior > blk["join"]:
                clusters.append(members)
                members = []
            members.append(c)
            prior = c["line_at"]
        if members:
            clusters.append(members)
        for members in clusters:
            members = sorted(members, key=lambda c: abs(c["line_at"] - close))
            lead = members[0]
            level, far = lead["line_at"], lead["line_at"]
            kinds = []
            for c in members:
                if c["kind"] not in kinds:
                    kinds.append(c["kind"])
                if abs(c["far_at"] - level) > abs(far - level):
                    far = c["far_at"]
            live_only = kinds == ["OB"]
            col = BLOCK_LIVE if live_only else BLOCK_BUY if want > 0 else BLOCK_SELL
            if far != level:
                items.append(Line(x1, Y(far), x2, Y(far), col, 60, "dotted", 1, name="block far edge"))
            items.append(Line(x1, Y(level), x2, Y(level), col, 40 if live_only else 20, "solid", 1, name="block stub"))
            count = " ×%d" % lead["hits"] if len(members) == 1 and lead["state"] != 1 and lead["hits"] > 1 else ""
            text = blk["prefix"] + " · ".join(kinds) + " " + ARROW[want] + count
            items.append(_tag(x2, Y(level), text, col, BLOCK_LIVE_TRANSP if live_only else 0, "left", name="block " + text))
    for g in blk["return_glyphs"]:                    # B10
        o_, h_, l_, c_ = bars[parse_time(g["bar"])]
        if g["glyph"] == "▼":
            items.append(_tag(X(g["bar"]), Y(h_) - BAR_OFFSET, g["glyph"], BLOCK_SELL, 0, name="block return", kind="glyph"))
        else:
            items.append(_tag(X(g["bar"]), Y(l_) + BAR_OFFSET, g["glyph"], BLOCK_BUY, 0, name="block return", kind="glyph"))

    # ── Dashboard (3297–3389): 2 columns × 16 rows, top right ───────────────────────────
    pn, m = scene["panel"], scene["panel"]["modules"]
    small, tiny = TABLE_PX["small"], TABLE_PX["tiny"]
    bias_col = ACCENT if d["bias"] > 0 else ACCENT_BEAR if d["bias"] < 0 else INK
    cells = [Cell(0, 0, pn["title"] + " v6.6.3", small, ACCENT, 0, "left"),
             Cell(1, 0, pn["clock"], small, INK, 10, "right")]
    rows = [("BIAS", pn["bias_text"], bias_col, 0), ("DAY", pn["day_text"], INK, 10), ("PHASE", pn["phase"], INK, 10),
            ("TEMPLATE", pn["template"], INK, 10), ("UNIT", pn["unit_text"], INK, 10),
            ("POSITION", pn["position_text"], INK, 10), ("DRAW", pn["draw_text"], bias_col, 0),
            ("NOTES", pn["notes_text"], INK, 35), ("", pn["footer"], INK, 50),
            ("V2 · COT", m["cot"], INK, 0), ("V5 · BLOCK", m["block"], INK, 0), ("V8 · OPEN", m["open"], INK, 0),
            ("V9 · H1", m["swing"], INK, 0), ("V6/7 · PROFILE", m["profile"], INK, 0),
            ("V6/7 · PREMISE", m["premise"], INK, 0)]
    for r, (k, v, col, tr) in enumerate(rows, start=1):
        cells.append(Cell(0, r, k, tiny, INK, 20, "left"))
        cells.append(Cell(1, r, v, tiny, col, tr, "right"))
    table = Table("top_right", 2, 16, cells, TABLE_BG, 12, INK, 60, 1.0)
    return items, [table]
