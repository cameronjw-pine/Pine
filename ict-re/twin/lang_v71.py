"""Twin · display language v71: PLAN §4 (direction D-1), drawn from the same scene as v663.

Scene facts in, display list out. No drawing here.

Same facts and the same colour meanings as the baseline (bias colour for the ladder and for
buy-side things, the bear colour for sell-side things, amber for internal levels, blue for the
open, ink for what has no side). What changes is the voice: three volumes, five opacity steps,
the line grammar, one rail of tags, a compact panel. The loudness order is the mind's
(scratch/M_C_round1_review.md): objective > Judas marker > unit edges and midnight open >
reached rungs > unreached rungs > internal levels > module hairlines. Choices §4 leaves open
are marked CHOICE and logged in scratch/C_iterations.md.
"""
from dataclasses import dataclass

from tv import (LABEL_PX, LINE_EM, TABLE_PX, Cell, Fill, Label, Line, Table, contrast, mix, over, rgb, text_width)

# ─── Tokens ─────────────────────────────────────────────────────────────────────────────────
EMPHASIS, BODY, SOFT, FAINT, WASH = 0, 35, 60, 80, 92
STEPS = (EMPHASIS, BODY, SOFT, FAINT, WASH)

BULL, BEAR, INTERNAL, OPEN = rgb("#3ba99c"), rgb("#c05a5a"), rgb("#ffb74d"), rgb("#5b7fa6")
INK_MIX = 0.55            # CHOICE: ink = the background moved this far toward its contrast colour

RAIL_TV_SIZE = "normal"   # one size up from round 1's size.small, the size of the price scale's own text
RAIL_SIZE = LABEL_PX[RAIL_TV_SIZE]
MARK_SIZE = LABEL_PX["tiny"]          # §2.6
EVENT_SIZE = LABEL_PX["normal"]
PANEL_SIZE = TABLE_PX["small"]
TAG_HEIGHT = LINE_EM * RAIL_SIZE      # "one tag height": a text line
RAIL_TAG_SLOT, RAIL_EDGE_SLOT = 3, 2  # bars after the last bar (§4)
STUB_BARS = 6                         # CHOICE: a block's short line reaches this far left of the rail edge
RAIL_PAD = 4.0                        # px kept clear before the price scale
# Glyph slots beyond a bar's wick: slot 0 is the structure mark (a tiny label_up / label_down, glyph
# centre 1.55 em out); slot 1 is the event glyph, one text line further out (a label whose text begins
# with an empty line: 0.5 + 0.45 + 1.2 + 0.6 em).
EVENT_SLOT_EM = 2.75

VOLUME = {"objective": "full", "edge": "full", "open": "full", "rung_reached": "half", "rung": "half", "london": "half",
          "internal": "half", "reference": "half", "module": "whisper", "stub": "whisper"}
VOLUME_RANK = {"full": 0, "half": 1, "whisper": 2}
ARROW = {1: "▲", -1: "▼", 0: "—"}

# Voice and line style → opacity step.
LINE_STEP = {("objective", "solid"): EMPHASIS, ("edge", "solid"): EMPHASIS, ("open", "solid"): EMPHASIS,
             ("rung_reached", "solid"): BODY, ("rung", "dashed"): BODY, ("london", "solid"): BODY,
             ("internal", "dotted"): BODY, ("reference", "dotted"): SOFT,
             ("module", "solid"): FAINT, ("module", "dashed"): FAINT, ("module", "dotted"): SOFT, ("stub", "solid"): SOFT}
# Voice → the tag's text rule: the opacity steps it may use, in order of preference, and the
# contrast it must reach. Two contrast levels: core rows read at 4.5 : 1 or better (the objective,
# the open and reached rungs at emphasis, the rest at body), module rows at 3 : 1 on the soft step.
# Soft cannot reach 3 : 1 on a white chart (2.85 at best), so there module rows fall back to body.
TEXT_RULE = {"objective": ((EMPHASIS,), 4.5), "open": ((EMPHASIS,), 4.5), "rung_reached": ((EMPHASIS,), 4.5),
             "rung": ((BODY,), 4.5), "london": ((BODY,), 4.5), "internal": ((BODY,), 4.5),
             "module": ((SOFT, BODY), 3.0), "stub": ((SOFT, BODY), 3.0)}
MARK_STEP = {"ST": BODY, "IT": BODY, "LT": EMPHASIS}     # CHOICE: §2.6 says 50 / 20 / 0, not among the five steps
# A line, too, must read on the chart it is drawn on. Its colour is the palette's where that reaches
# the floor of its opacity step (it always does on the dark chart) and is moved toward the contrast
# colour where it does not (amber and teal on white). Internal levels are dotted, so they need more.
LINE_FLOOR = {EMPHASIS: 3.0, BODY: 2.5, SOFT: 1.6, FAINT: 1.3}
INTERNAL_LINE_FLOOR = 3.0


def tokens(theme):
    return {"bg": theme.bg, "fg": theme.fg, "ink": mix(theme.bg, theme.fg, INK_MIX),
            "bull": BULL, "bear": BEAR, "internal": INTERNAL, "open": OPEN}


def readable(color, step, tk, floor=3.0):
    """The colour to hand a text drawn at `step` so it reads at `floor`:1 or better on the chart
    background: the colour itself when it already does, else moved toward the contrast colour
    just far enough. Returns (colour, reached)."""
    c = color
    for i in range(0, 101):
        c = mix(color, tk["fg"], i / 100.0)
        if contrast(over(c, step, tk["bg"]), tk["bg"]) >= floor:
            return c, True
    return c, False


def text_token(color, voice, tk):
    """(colour, step) for a tag of this voice."""
    steps, floor = TEXT_RULE[voice]
    for step in steps:
        c, ok = readable(color, step, tk, floor)
        if ok:
            return c, step
    return c, steps[-1]


@dataclass
class Level:
    key: str
    price: float
    x_from: float
    voice: str                  # objective | edge | open | rung_reached | rung | london | internal | reference | module | stub
    color: str                  # token name
    style: str                  # solid | dashed | dotted
    width: float = 1.0
    code: str = None            # the rail code; None = no tag

    @property
    def volume(self):
        return VOLUME[self.voice]


def levels_of(scene, cam):
    """Every horizontal fact of the scene as a Level, in the grammar of §4."""
    d, mod = scene["day"], scene["modules"]
    u = d["unit"]
    X = cam.xt
    acc = "bear" if d["bias"] < 0 else "bull"
    x_src, x_bind = X(u["start"]), X(u["bound_at"])
    out = []

    # Full: unit box edges. Solid, a fixed fact. No tag: neither the baseline nor §4 names one.
    for p in (u["high"], u["low"]):
        out.append(Level("unit edge", p, x_src, "edge", "ink", "solid"))
    # The ladder. Objective: full, solid, width 2. Others: half.
    # CHOICE: a rung is dashed until price has touched it and solid after; §4 names dashed only
    # for rungs beyond the objective and is silent on the ones before it.
    for r in d["rungs"]:
        code = r["code"] + (" ●" if r["objective"] else "") + (" ✓" if r["touched"] else "")
        if r["objective"]:
            out.append(Level("objective", r["price"], x_bind, "objective", acc, "solid", 2.0, code))
        else:
            out.append(Level("rung " + r["code"], r["price"], x_bind, "rung_reached" if r["touched"] else "rung", acc,
                             "solid" if r["touched"] else "dashed", 1.0, code))
    # Half, dotted references: EQ and the 0.618 pair.
    out.append(Level("EQ", d["eq"], x_src, "internal", "ink", "dotted", code="EQ"))
    out.append(Level("0.618 up", d["fib_up"], x_src, "internal", "internal", "dotted", code="0.618 ▲"))
    out.append(Level("0.618 dn", d["fib_dn"], x_src, "internal", "internal", "dotted", code="0.618 ▼"))
    # Full: the midnight open. Solid.
    mo = d["midnight_open"]
    out.append(Level("midnight open", mo["price"], X(mo["time"]), "open", "open", "solid", code="00:00"))
    # Half: London. The protective extreme is a fixed fact (solid, tagged); the opposite a reference.
    ld = d["london"]
    prot, opp = (ld["low"], ld["high"]) if d["bias"] > 0 else (ld["high"], ld["low"])
    out.append(Level("London protective", prot, X(ld["from"]), "london", acc, "solid", code="LDN low" if d["bias"] > 0 else "LDN high"))
    out.append(Level("London opposite", opp, X(ld["from"]), "reference", "ink", "dotted"))

    # Whisper: the profile. Objective dashed, mapped level and block solid, deciding price dotted.
    p = mod["profile"]
    side = "bull" if p["side"] > 0 else "bear"
    x_id = X(p["origin"]["id"])
    tally = " ×%d" % p["returns"] if p["returns"] > 1 else ""
    merged = p["block_merged_with_level"]
    out.append(Level("profile objective", p["objective"], x_id, "module", side, "dashed", code="clear"))
    out.append(Level("mapped level", p["dest"]["price"], x_id, "module", "ink", "solid",
                     code=p["dest"]["text"] + (" · OB" + tally if merged else "")))
    out.append(Level("profile block", p["block"]["level"], X(p["block"]["at"]), "module", side, "solid",
                     code=None if merged else "OB" + tally))
    out.append(Level("profile deciding price", p["extreme"]["price"], X(p["extreme"]["at"]), "module", side, "dotted"))

    # Whisper: block candidates, clustered as the baseline clusters them (f_obLines), one short
    # hairline per cluster ending at the rail edge, the far edge dotted.
    blk = mod["blocks"]
    close = d["last_close"]
    x_stub = cam.x(cam.last + RAIL_EDGE_SLOT - STUB_BARS)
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
            level, far, kinds = lead["line_at"], lead["line_at"], []
            for c in members:
                if c["kind"] not in kinds:
                    kinds.append(c["kind"])
                if abs(c["far_at"] - level) > abs(far - level):
                    far = c["far_at"]
            color = "ink" if kinds == ["OB"] else "bull" if want > 0 else "bear"
            count = " ×%d" % lead["hits"] if len(members) == 1 and lead["state"] != 1 and lead["hits"] > 1 else ""
            code = blk["prefix"] + " · ".join(kinds) + " " + ARROW[want] + count
            out.append(Level("block " + code, level, x_stub, "stub", color, "solid", code=code))
            if far != level:
                out.append(Level("block far edge", far, x_stub, "module", color, "dotted"))
    return out


def rail_rows(levels, cam, budget):
    """§4: tags sorted by price; tags closer than one tag height are merged into one row; the
    row takes the colour of its highest-volume member; members read full, half, whisper.
    CHOICES: merge every run of rows whose tags would collide, then look again, until no two
    rows are closer than a tag height. A row sits on its lead: its highest-volume member, the
    middle one when several tie. The lead is written first. Members that do not fit the rail's width
    stay in the tooltip and the row ends in an ellipsis."""
    def lead(row):
        top = min(VOLUME_RANK[lv.volume] for lv in row)
        best = [lv for lv in row if VOLUME_RANK[lv.volume] == top]
        mean = sum(cam.y(lv.price) for lv in best) / len(best)
        return min(best, key=lambda lv: (round(abs(cam.y(lv.price) - mean), 3), -lv.price))

    def y(row):
        return cam.y(lead(row).price)

    rows = [[lv] for lv in levels if lv.code]
    while True:
        rows.sort(key=y)
        runs, run = [], [rows[0]]
        for row in rows[1:]:
            if y(row) - y(run[-1]) < TAG_HEIGHT:
                run.append(row)
            else:
                runs.append(run)
                run = [row]
        runs.append(run)
        if all(len(r) == 1 for r in runs):
            break
        rows = [[lv for row in r for lv in row] for r in runs]
    out = []
    for row in rows:
        first = lead(row)
        ordered = [first] + sorted((lv for lv in row if lv is not first), key=lambda lv: (VOLUME_RANK[lv.volume], -lv.price))
        text, shown = first.code, 1
        for k, lv in enumerate(ordered[1:], start=1):
            more = k < len(ordered) - 1
            cand = text + " · " + lv.code
            if text_width(cand + (" …" if more else ""), RAIL_SIZE) <= budget:
                text, shown = cand, shown + 1
            else:
                break
        if shown < len(ordered):
            text += " …"
        out.append({"lead": first, "members": ordered, "shown": shown, "y": y(row), "text": text,
                    "tooltip": "\n".join("%s  %.5f" % (lv.code, lv.price) for lv in ordered)})
    return out


def build(scene, cam, tape, theme, show=("IT", "LT"), panel_position="bottom_left"):
    """Returns a dict: items, tables, rows (the rail), edge and budget (for the checks)."""
    tk = tokens(theme)
    d, mod = scene["day"], scene["modules"]
    X, Y = cam.xt, cam.y
    items = []
    x_edge, x_tag = cam.x(cam.last + RAIL_EDGE_SLOT), cam.x(cam.last + RAIL_TAG_SLOT)
    text_x0 = x_tag + (0.5 + 1.55 / 2) * RAIL_SIZE          # where a label_left's text begins
    budget = cam.plot_w - RAIL_PAD - text_x0
    acc = "bear" if d["bias"] < 0 else "bull"

    # Half: the seed-box wash, to the rail edge; an earlier day's wash to its own end.
    for s in d["previous_seeds"] + [d["seed"]]:
        items.append(Fill(X(s["start"]), Y(s["high"]), min(X(s["end"]), x_edge), Y(s["low"]), tk["ink"], WASH, name="seed wash"))

    levels = levels_of(scene, cam)
    for lv in levels:
        step = LINE_STEP[(lv.voice, lv.style)]
        color, _ = readable(tk[lv.color], step, tk, INTERNAL_LINE_FLOOR if lv.voice == "internal" else LINE_FLOOR[step])
        items.append(Line(lv.x_from, Y(lv.price), x_edge, Y(lv.price), color, step, lv.style,
                          lv.width, z=24 - 2 * VOLUME_RANK[lv.volume], name=lv.key, tagged=bool(lv.code), volume=lv.volume))

    rows = rail_rows(levels, cam, budget)
    for row in rows:
        lead = row["lead"]
        color, step = text_token(tk[lead.color], lead.voice, tk)
        items.append(Label(x_tag, row["y"], row["text"], "left", RAIL_SIZE, color, step, name="rail " + row["text"], kind="rail",
                           tooltip=row["tooltip"], members=[lv.key for lv in row["members"]]))

    # Full: the Judas marker, under its bar in the event slot, one line beyond the structure mark.
    j = d["judas"]
    up = d["bias"] > 0
    color, _ = readable(tk[acc], EMPHASIS, tk)
    items.append(Label(X(j["bar"]), Y(j["low"]) + (1 if up else -1) * EVENT_SLOT_EM * EVENT_SIZE, ARROW[1 if up else -1], "none",
                       EVENT_SIZE, color, EMPHASIS, z=33, name="Judas", kind="event"))

    # Structure marks, §2.6: one glyph label per event at the swing's own bar and price (slot 0).
    glyph = {("ST", "high"): "·", ("ST", "low"): "·", ("IT", "high"): "△", ("IT", "low"): "▽",
             ("LT", "high"): "▲", ("LT", "low"): "▼"}
    for m in mod["structure"]["marks"]:
        if m["tier"] in show:
            st = MARK_STEP[m["tier"]]
            items.append(Label(X(m["bar"]), Y(m["price"]), glyph[(m["tier"], m["side"])], "down" if m["side"] == "high" else "up",
                               MARK_SIZE, readable(tk["ink"], st, tk)[0], st, z=32, name="mark " + m["tier"], kind="mark",
                               tooltip=m["tooltip"]))

    return {"items": items, "tables": [panel(scene, tk, panel_position)], "rows": rows, "x_edge": x_edge, "x_tag": x_tag,
            "budget": budget, "tokens": tk}


def short_phase(text):
    """The phase without its sentence: cut at the first dash or bracket. The rest is the tooltip."""
    for cut in (" — ", " ("):
        if cut in text:
            text = text.split(cut)[0]
    return text


def panel(scene, tk, position):
    """§4: six rows. Title and clock; BIAS chip; PHASE; UNIT and flags; POSITION and DRAW on one
    line; one line of module glyphs. Four columns, no merged cells: keys, values, second key,
    second value. The chip is the key cell of its row, so it is as narrow as the key column."""
    pn, m, d = scene["panel"], scene["panel"]["modules"], scene["day"]
    size, ink = PANEL_SIZE, tk["ink"]
    quiet, _ = readable(ink, BODY, tk, 3.0)
    loud, _ = readable(ink, EMPHASIS, tk, 4.5)

    # One space before the text of the first column and one after the text of the last keep it off the frame.
    def key(c, r, s, align="left"):
        return Cell(c, r, s, size, quiet, BODY, align, lead=int(c == 0), trail=int(c == 3))

    def val(c, r, s, tip=""):
        return Cell(c, r, s, size, loud, EMPHASIS, "left", tooltip=tip, trail=int(c == 3))

    chip = tk["bull"] if d["bias"] > 0 else tk["bear"] if d["bias"] < 0 else ink
    chip_text = max((tk["bg"], tk["fg"]), key=lambda c: contrast(c, chip))
    glyphs = ["%s %s" % (k, g) for k, g in m["glyphs"]]
    unit = " ".join([pn["unit_source"], pn["unit_pips"], "pips"] + pn["unit_flags"])
    cells = [
        key(0, 0, "ICT v7.1"), key(3, 0, pn["clock"], "right"),
        Cell(0, 1, pn["bias"], size, chip_text, EMPHASIS, "center", bg=chip, bg_transp=EMPHASIS, tooltip=pn["bias_text"]),
        key(1, 1, pn["bias_source"]),
        key(0, 2, "PHASE"), val(1, 2, short_phase(pn["phase"]), pn["phase"]),
        key(0, 3, "UNIT"), val(1, 3, unit, pn["unit_text"]),
        key(0, 4, "POSITION"), val(1, 4, "%s dev (max %s)" % (pn["position"], pn["position_max"]), pn["position_text"]),
        key(2, 4, "DRAW"), val(3, 4, "%s \u2192 %s" % (pn["draw_rung"], pn["draw_price"]), pn["draw_text"]),
        key(0, 5, glyphs[0]), key(1, 5, "   ".join(glyphs[1:3])), key(2, 5, glyphs[3]), key(3, 5, glyphs[4]),
    ]
    return Table(position, 4, 6, cells, tk["bg"], EMPHASIS, ink, FAINT, 1.0)
