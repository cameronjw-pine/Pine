"""Twin · a TradingView-like chart and the pixel model of Pine's drawing objects (brief C).

Three layers, kept apart:

  * colour and text measurement helpers;
  * primitives (Fill, Line, Label, Shape, BgCol, Table) in CSS pixels at 1×, with the geometry
    TradingView is believed to give them (scratch/C_edit_plan.md §2), and their bounding boxes;
  * a painter that rasterises a display list of primitives over candles, through a view
    (offset and scale), so a close-up is the same geometry magnified, not a blown-up bitmap.

The display languages (lang_v663.py, lang_v71.py) build display lists and never draw.
The checks (render.py) read the same display lists the painter paints.
"""
from __future__ import annotations

import datetime as dt
import math
from dataclasses import dataclass, field

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt                                  # noqa: E402
from matplotlib import font_manager                              # noqa: E402
from matplotlib.backends.backend_agg import RendererAgg          # noqa: E402
from matplotlib.lines import Line2D                              # noqa: E402
from matplotlib.patches import Polygon, Rectangle                # noqa: E402

DPI = 100
FONT = "DejaVu Sans"
matplotlib.rcParams.update({
    "font.family": FONT,
    "text.hinting": "force_autohint",
    "text.hinting_factor": 8,
    "text.antialiased": True,
    "lines.scale_dashes": False,
    "path.simplify": False,
    "axes.unicode_minus": False,
})

# ─── Colour ─────────────────────────────────────────────────────────────────────────────────


def rgb(hexstr):
    h = hexstr.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def to_hex(c):
    return "#%02x%02x%02x" % tuple(int(round(v)) for v in c)


def mix(a, b, t):
    """a moved toward b by t (0…1), in sRGB as a browser canvas blends."""
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def over(color, transp, backdrop):
    """What a Pine colour at `transp` (0 opaque … 100 invisible) looks like over `backdrop`."""
    return mix(backdrop, color, 1.0 - transp / 100.0)


def luminance(c):
    def lin(v):
        v /= 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(c[0]) + 0.7152 * lin(c[1]) + 0.0722 * lin(c[2])


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def mpl(c, alpha=1.0):
    return (c[0] / 255.0, c[1] / 255.0, c[2] / 255.0, alpha)


# ─── Text measurement (the same FreeType path the painter uses) ─────────────────────────────

_PROP = font_manager.FontProperties(family=FONT)
_MEASURE = RendererAgg(16, 16, DPI)
_WIDTH_CACHE = {}


def text_width(text, size_px):
    """Advance width of `text` set at `size_px` CSS pixels."""
    key = (text, round(size_px, 3))
    w = _WIDTH_CACHE.get(key)
    if w is None:
        prop = _PROP.copy()
        prop.set_size(size_px * 72.0 / DPI)
        w = _MEASURE.get_text_width_height_descent(text, prop, ismath=False)[0]
        _WIDTH_CACHE[key] = w
    return w


BASELINE_EM = 0.30   # baseline below the middle of the em box, as a canvas "middle" baseline sits
LINE_EM = 1.2        # a text line
TAG_EM = 1.1         # the box counted as "the tag" in overlap checks

# ─── TradingView sizes (edit plan §2) ───────────────────────────────────────────────────────

LABEL_PX = {"tiny": 7.0, "small": 9.5, "normal": 12.0, "large": 18.0, "huge": 24.0}
TABLE_PX = {"tiny": 8.0, "small": 10.0, "normal": 14.0, "large": 20.0, "huge": 36.0}
LABEL_PAD_EM = (1.55, 0.9)      # what a label body adds around its text, both sides together
LABEL_POINTER_EM = 0.5
CELL_PAD_EM = (0.58, 0.48)      # what a table cell adds around its text
TABLE_MARGIN = 10.0
BAR_OFFSET = 8.0                # abovebar / belowbar: anchor this far beyond the bar
DASH = {"solid": None, "dashed": (6.0, 4.0), "dotted": (1.0, 3.0)}

# ─── Themes: TradingView's defaults as remembered, not measured ─────────────────────────────


@dataclass(frozen=True)
class Theme:
    name: str
    bg: tuple
    fg: tuple            # the contrast colour of the background (Pine: chart.fg_color)
    scale_text: tuple
    up: tuple
    down: tuple
    grid_alpha: float = 0.06
    scale_line_alpha: float = 0.14


THEMES = {
    "dark": Theme("dark", rgb("#131722"), rgb("#ffffff"), rgb("#b2b5be"), rgb("#089981"), rgb("#f23645")),
    "light": Theme("light", rgb("#ffffff"), rgb("#000000"), rgb("#131722"), rgb("#089981"), rgb("#f23645")),
}

# ─── Camera ─────────────────────────────────────────────────────────────────────────────────

M5 = dt.timedelta(minutes=5)


def parse_time(s):
    return dt.datetime.strptime(s, "%Y-%m-%dT%H:%M")


@dataclass
class Camera:
    """Maps bar slots and prices to CSS pixels in a W × H chart with a right price scale."""
    t0: dt.datetime
    n_bars: int
    margin_bars: float
    price_top: float
    price_bottom: float
    width: float = 1600.0
    height: float = 900.0
    scale_w: float = 64.0
    scale_h: float = 28.0

    @property
    def plot_w(self):
        return self.width - self.scale_w

    @property
    def plot_h(self):
        return self.height - self.scale_h

    @property
    def spacing(self):
        return self.plot_w / (self.n_bars + self.margin_bars)

    @property
    def last(self):
        return self.n_bars - 1

    def slot(self, t):
        """Bar slot of a time; future times continue at the bar spacing."""
        if isinstance(t, str):
            t = parse_time(t)
        return (t - self.t0) / M5

    def x(self, slot):
        return (slot + 0.5) * self.spacing

    def xt(self, t):
        return self.x(self.slot(t))

    def y(self, price):
        return (self.price_top - price) / (self.price_top - self.price_bottom) * self.plot_h

    def px_per_pip(self, pip=0.0001):
        return self.plot_h / ((self.price_top - self.price_bottom) / pip)


# ─── Primitives (CSS px at 1×) ──────────────────────────────────────────────────────────────


@dataclass
class Fill:
    x1: float
    y1: float
    x2: float
    y2: float
    color: tuple
    transp: float
    border: tuple = None
    border_transp: float = 100
    border_style: str = "solid"
    z: int = 10
    name: str = ""


@dataclass
class Line:
    x1: float
    y1: float
    x2: float
    y2: float
    color: tuple
    transp: float
    style: str = "solid"
    width: float = 1.0
    z: int = 20
    name: str = ""
    tagged: bool = False        # v71: carries a rail tag
    volume: str = ""            # v71: full / half / whisper


@dataclass
class Label:
    x: float
    y: float
    text: str
    style: str                  # none | left | lower_left | upper_left | down | up
    size: float                 # font px
    color: tuple
    transp: float
    bg: tuple = None
    bg_transp: float = 100
    z: int = 30
    name: str = ""
    kind: str = ""              # for the checks: tag | caption | glyph | mark | rail
    tooltip: str = ""
    members: list = field(default_factory=list)

    # Geometry: the body the text is centred in, and the text itself.
    def body(self):
        w = text_width(self.text, self.size) + LABEL_PAD_EM[0] * self.size
        h = LINE_EM * self.size + LABEL_PAD_EM[1] * self.size
        p = LABEL_POINTER_EM * self.size
        st = self.style
        if st == "none":
            return (self.x - w / 2, self.y - h / 2, w, h)
        if st == "left":
            return (self.x + p, self.y - h / 2, w, h)
        if st == "lower_left":
            return (self.x, self.y - h, w, h)
        if st == "upper_left":
            return (self.x, self.y, w, h)
        if st == "down":
            return (self.x - w / 2, self.y - p - h, w, h)
        if st == "up":
            return (self.x - w / 2, self.y + p, w, h)
        raise ValueError(st)

    def text_box(self):
        """(x0, y0, x1, y1) of the text: its advance width by TAG_EM of its size."""
        bx, by, bw, bh = self.body()
        tw = text_width(self.text, self.size)
        cx, cy = bx + bw / 2, by + bh / 2
        return (cx - tw / 2, cy - TAG_EM * self.size / 2, cx + tw / 2, cy + TAG_EM * self.size / 2)

    def text_origin(self):
        x0, y0, x1, y1 = self.text_box()
        return x0, (y0 + y1) / 2


@dataclass
class Shape:
    """A plotshape triangle, centred at (x, y). `shape_y` gives y for a bar or pane location."""
    x: float
    y: float
    kind: str                   # triangleup | triangledown
    color: tuple
    transp: float
    half_w: float = 4.5
    height: float = 7.0
    z: int = 30
    name: str = ""

    def polygon(self):
        s = 1 if self.kind == "triangleup" else -1
        return [(self.x, self.y - s * self.height / 2), (self.x - self.half_w, self.y + s * self.height / 2),
                (self.x + self.half_w, self.y + s * self.height / 2)]

    def box(self):
        return (self.x - self.half_w, self.y - self.height / 2, self.x + self.half_w, self.y + self.height / 2)


SHAPE_PX = {"tiny": (4.5, 7.0), "small": (8.5, 13.0)}    # half width, height of a plotshape triangle


def shape_y(location, cam, size="tiny", bar_low=None, bar_high=None):
    """Centre of a plotshape: BAR_OFFSET beyond the bar, or just inside the pane's edge."""
    half_h = SHAPE_PX[size][1] / 2
    off = max(BAR_OFFSET, half_h + 3.0)
    if location == "belowbar":
        return cam.y(bar_low) + off
    if location == "abovebar":
        return cam.y(bar_high) - off
    if location == "bottom":
        return cam.plot_h - off
    if location == "top":
        return off
    raise ValueError(location)


@dataclass
class BgCol:
    x1: float
    x2: float
    color: tuple
    transp: float
    z: int = 1
    name: str = ""


@dataclass
class Cell:
    col: int
    row: int
    text: str
    size: float
    color: tuple
    transp: float = 0
    halign: str = "left"
    bg: tuple = None
    bg_transp: float = 100
    tooltip: str = ""
    lead: int = 0               # spaces written before the text (" " + text in Pine): air against the frame
    trail: int = 0              # spaces written after it


SPACE_EM = 0.318                # advance of a space in DejaVu Sans


@dataclass
class Table:
    position: str               # top_right | top_left | bottom_right | bottom_left
    cols: int
    rows: int
    cells: list
    bg: tuple
    bg_transp: float
    frame: tuple
    frame_transp: float
    frame_width: float = 1.0
    z: int = 90
    name: str = "panel"

    def layout(self):
        widths, heights = [0.0] * self.cols, [0.0] * self.rows
        for c in self.cells:
            w = text_width(c.text, c.size) + CELL_PAD_EM[0] * c.size + (c.lead + c.trail) * SPACE_EM * c.size
            h = LINE_EM * c.size + CELL_PAD_EM[1] * c.size
            widths[c.col] = max(widths[c.col], w)
            heights[c.row] = max(heights[c.row], h)
        return widths, heights

    def size(self):
        w, h = self.layout()
        return sum(w), sum(h)

    def origin(self, cam):
        w, h = self.size()
        x = cam.plot_w - TABLE_MARGIN - w if self.position.endswith("right") else TABLE_MARGIN
        y = TABLE_MARGIN if self.position.startswith("top") else cam.plot_h - TABLE_MARGIN - h
        return x, y

    def rect(self, cam):
        x, y = self.origin(cam)
        w, h = self.size()
        return (x, y, x + w, y + h)

    def cell_rects(self, cam):
        """Each cell with its rectangle and its text box."""
        x0, y0 = self.origin(cam)
        widths, heights = self.layout()
        out = []
        for c in self.cells:
            cx, cy = x0 + sum(widths[:c.col]), y0 + sum(heights[:c.row])
            cw, ch = widths[c.col], heights[c.row]
            tw = text_width(c.text, c.size)
            pad, sp = CELL_PAD_EM[0] * c.size / 2, SPACE_EM * c.size
            tx = (cx + pad + c.lead * sp if c.halign == "left" else cx + cw - pad - c.trail * sp - tw if c.halign == "right"
                  else cx + (cw - tw) / 2)
            out.append((c, (cx, cy, cx + cw, cy + ch), (tx, cy + ch / 2 - TAG_EM * c.size / 2, tx + tw, cy + ch / 2 + TAG_EM * c.size / 2)))
        return out


def boxes_overlap(a, b, slack=0.0):
    return a[0] < b[2] - slack and b[0] < a[2] - slack and a[1] < b[3] - slack and b[1] < a[3] - slack


# ─── View and painter ───────────────────────────────────────────────────────────────────────


@dataclass
class View:
    """A window on the 1× chart: crop (CSS px) drawn at `scale` with its top-left at (ox, oy)
    device pixels of the output image."""
    crop: tuple                 # (x0, y0, x1, y1) in CSS px
    scale: float = 1.0
    ox: float = 0.0
    oy: float = 0.0

    @property
    def w(self):
        return (self.crop[2] - self.crop[0]) * self.scale

    @property
    def h(self):
        return (self.crop[3] - self.crop[1]) * self.scale

    def dx(self, x):
        return self.ox + (x - self.crop[0]) * self.scale

    def dy(self, y):
        return self.oy + (y - self.crop[1]) * self.scale


def new_figure(width, height, bg):
    fig = plt.figure(figsize=(width / DPI, height / DPI), dpi=DPI)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, width)
    ax.set_ylim(height, 0)
    ax.axis("off")
    fig.patch.set_facecolor(mpl(bg))
    return fig, ax


def save(fig, path):
    fig.savefig(path, dpi=DPI, facecolor=fig.get_facecolor())
    plt.close(fig)


def _snap(v, width):
    """Centre a stroke of `width` device pixels on the pixel grid, as a canvas renderer does."""
    w = max(1, int(round(width)))
    return math.floor(v) + 0.5 if w % 2 else float(round(v))


class Painter:
    def __init__(self, ax, view, theme, clip=None):
        self.ax, self.v, self.theme = ax, view, theme
        x0, y0 = view.ox, view.oy
        self.clip_rect = Rectangle((x0, y0), view.w, view.h, transform=ax.transData)
        if clip is not None:                                    # clip in CSS px, e.g. the plot area
            cx0, cy0 = max(view.dx(clip[0]), x0), max(view.dy(clip[1]), y0)
            cx1, cy1 = min(view.dx(clip[2]), x0 + view.w), min(view.dy(clip[3]), y0 + view.h)
            self.clip_rect = Rectangle((cx0, cy0), max(cx1 - cx0, 0), max(cy1 - cy0, 0), transform=ax.transData)

    def _add(self, artist):
        artist.set_clip_path(self.clip_rect)
        return artist

    # strokes and fills ------------------------------------------------------------------
    def rect(self, x1, y1, x2, y2, color, alpha, z, snap=True):
        if alpha <= 0:
            return
        v = self.v
        a, b, c, d = v.dx(min(x1, x2)), v.dy(min(y1, y2)), v.dx(max(x1, x2)), v.dy(max(y1, y2))
        if snap:
            a, b, c, d = round(a), round(b), round(c), round(d)
        self._add(self.ax.add_patch(Rectangle((a, b), c - a, d - b, facecolor=mpl(color, alpha),
                                              edgecolor="none", linewidth=0, antialiased=False, zorder=z)))

    def line(self, x1, y1, x2, y2, color, alpha, z, style="solid", width=1.0):
        if alpha <= 0:
            return
        v = self.v
        lw = max(1.0, round(width * v.scale))
        a, b, c, d = v.dx(x1), v.dy(y1), v.dx(x2), v.dy(y2)
        straight = abs(b - d) < 1e-6 or abs(a - c) < 1e-6
        if abs(b - d) < 1e-6:
            b = d = _snap(b, lw)
            a, c = round(a), round(c)
        elif abs(a - c) < 1e-6:
            a = c = _snap(a, lw)
            b, d = round(b), round(d)
        ln = Line2D([a, c], [b, d], color=mpl(color, alpha), linewidth=lw * 72.0 / DPI,
                    solid_capstyle="butt", dash_capstyle="butt", antialiased=not straight, zorder=z)
        dash = DASH[style]
        if dash:
            ln.set_linestyle((0, (dash[0] * v.scale * 72.0 / DPI, dash[1] * v.scale * 72.0 / DPI)))
        self._add(self.ax.add_line(ln))

    def poly(self, pts, color, alpha, z):
        v = self.v
        self._add(self.ax.add_patch(Polygon([(v.dx(x), v.dy(y)) for x, y in pts], closed=True,
                                            facecolor=mpl(color, alpha), edgecolor="none", zorder=z)))

    def text(self, x, y_mid, s, size, color, alpha, z, ha="left", weight="normal", clip=True):
        v = self.v
        t = self.ax.text(v.dx(x), v.dy(y_mid) + BASELINE_EM * size * v.scale, s,
                         fontsize=size * v.scale * 72.0 / DPI, color=mpl(color, alpha), ha=ha, va="baseline",
                         family=FONT, weight=weight, zorder=z)
        if clip:
            t.set_clip_path(self.clip_rect)
            t.set_clip_on(True)             # ax.text switches clipping off unless told otherwise
        return t

    # primitives -------------------------------------------------------------------------
    def draw(self, item):
        a = 1.0 - item.transp / 100.0 if hasattr(item, "transp") else 1.0
        if isinstance(item, BgCol):
            self.rect(item.x1, -10, item.x2, 10000, item.color, a, item.z)
        elif isinstance(item, Fill):
            self.rect(item.x1, item.y1, item.x2, item.y2, item.color, a, item.z)
            if item.border is not None and item.border_transp < 100:
                ba = 1.0 - item.border_transp / 100.0
                for seg in ((item.x1, item.y1, item.x2, item.y1), (item.x1, item.y2, item.x2, item.y2),
                            (item.x1, item.y1, item.x1, item.y2), (item.x2, item.y1, item.x2, item.y2)):
                    self.line(*seg, item.border, ba, item.z + 1, item.border_style, 1.0)
        elif isinstance(item, Line):
            self.line(item.x1, item.y1, item.x2, item.y2, item.color, a, item.z, item.style, item.width)
        elif isinstance(item, Shape):
            self.poly(item.polygon(), item.color, a, item.z)
        elif isinstance(item, Label):
            if item.bg is not None and item.bg_transp < 100:
                bx, by, bw, bh = item.body()
                self.rect(bx, by, bx + bw, by + bh, item.bg, 1.0 - item.bg_transp / 100.0, item.z, snap=False)
            x0, ym = item.text_origin()
            self.text(x0, ym, item.text, item.size, item.color, a, item.z + 1)
        else:
            raise TypeError(type(item))

    def tooltip(self, x, y, lines, size=11.0, right=False):
        """A label's tooltip as if hovered (illustration for the close-ups): a box with its top-left
        (or, with right=True, its top-right) at (x, y)."""
        w = max(text_width(ln, size) for ln in lines) + 16
        h = len(lines) * size * 1.45 + 10
        if right:
            x -= w
        box = mix(self.theme.bg, self.theme.fg, 0.18)
        self.rect(x, y, x + w, y + h, box, 1.0, 200, snap=False)
        for i, ln in enumerate(lines):
            self.text(x + 8, y + 5 + size * 1.45 * (i + 0.5), ln, size, self.theme.fg, 0.92, 201)
        return (x, y, x + w, y + h)

    def draw_table(self, table, cam):
        x0, y0, x1, y1 = table.rect(cam)
        self.rect(x0, y0, x1, y1, table.bg, 1.0 - table.bg_transp / 100.0, table.z)
        for c, (cx0, cy0, cx1, cy1), tb in table.cell_rects(cam):
            if c.bg is not None and c.bg_transp < 100:
                self.rect(cx0, cy0, cx1, cy1, c.bg, 1.0 - c.bg_transp / 100.0, table.z + 1)
            self.text(tb[0], (tb[1] + tb[3]) / 2, c.text, c.size, c.color, 1.0 - c.transp / 100.0, table.z + 3)
        if table.frame is not None and table.frame_transp < 100:
            fa = 1.0 - table.frame_transp / 100.0
            for seg in ((x0, y0, x1, y0), (x0, y1, x1, y1), (x0, y0, x0, y1), (x1, y0, x1, y1)):
                self.line(*seg, table.frame, fa, table.z + 2, "solid", table.frame_width)


# ─── The chart ──────────────────────────────────────────────────────────────────────────────


def _price_step(cam):
    pips = (cam.price_top - cam.price_bottom) / 0.0001
    for step in (5, 10, 20, 25, 50, 100):
        if pips / step <= 9:
            return step * 0.0001
    return 0.02


def draw_chart(ax, view, theme, cam, tape, items, tables=(), legend=None, last_price=True):
    """Paint one view: chrome, the display list under the candles, candles, tables, scales.

    Order, back to front, as on TradingView with the indicator behind the series (the default):
    background, grid, bgcolor, fills, lines, labels and shapes, candles, last-price line, tables,
    then the scales and the legend."""
    full = Painter(ax, view, theme)
    plot = Painter(ax, view, theme, clip=(0, 0, cam.plot_w, cam.plot_h))
    fg, bg = theme.fg, theme.bg
    full.rect(view.crop[0], view.crop[1], view.crop[2], view.crop[3], bg, 1.0, 0)

    # grid: every three hours, and round prices
    step = _price_step(cam)
    p = math.ceil(cam.price_bottom / step - 1e-9) * step
    ticks = []
    while p < cam.price_top:
        ticks.append(p)
        plot.line(0, cam.y(p), cam.plot_w, cam.y(p), fg, theme.grid_alpha, 2)
        p += step
    t_marks = []
    for i, (t, *_rest) in enumerate(tape):
        if t.minute == 0 and t.hour % 3 == 0:
            t_marks.append((i, t))
            plot.line(cam.x(i), 0, cam.x(i), cam.plot_h, fg, theme.grid_alpha, 2)
    t = tape[-1][0]
    i = len(tape) - 1
    while True:                                                  # future slots in the right margin
        i, t = i + 1, t + M5
        if cam.x(i) > cam.plot_w:
            break
        if t.minute == 0 and t.hour % 3 == 0:
            t_marks.append((i, t))
            plot.line(cam.x(i), 0, cam.x(i), cam.plot_h, fg, theme.grid_alpha, 2)

    for item in sorted(items, key=lambda it: it.z):
        plot.draw(item)

    # candles
    body = max(1, int(round(cam.spacing * 0.62)))
    if body % 2 == 0:
        body -= 1
    for i, (t, o, h, l, c) in enumerate(tape):
        col = theme.up if c >= o else theme.down
        x = cam.x(i)
        xd = math.floor(view.dx(x)) + 0.5                       # device centre, shared by wick and body
        xs = view.crop[0] + (xd - view.ox) / view.scale         # back to CSS px
        plot.line(xs, cam.y(h), xs, cam.y(l), col, 1.0, 50, "solid", 1.0)
        top, bot = cam.y(max(o, c)), cam.y(min(o, c))
        if bot - top < 1.0 / view.scale:
            bot = top + 1.0 / view.scale
        half = body / 2.0
        plot.rect(xs - half, top, xs + half, bot, col, 1.0, 51, snap=True)

    lc = tape[-1][4]
    last_col = theme.up if tape[-1][4] >= tape[-1][1] else theme.down
    if last_price:
        plot.line(0, cam.y(lc), cam.plot_w, cam.y(lc), last_col, 0.9, 52, "dotted", 1.0)

    for tb in tables:
        plot.draw_table(tb, cam)

    # scales
    full.rect(cam.plot_w, 0, cam.width, cam.height, bg, 1.0, 95)
    full.rect(0, cam.plot_h, cam.width, cam.height, bg, 1.0, 95)
    full.line(cam.plot_w, 0, cam.plot_w, cam.plot_h, fg, theme.scale_line_alpha, 96)
    full.line(0, cam.plot_h, cam.width, cam.plot_h, fg, theme.scale_line_alpha, 96)
    for p in ticks:
        if 8 < cam.y(p) < cam.plot_h - 8:
            full.text(cam.plot_w + (cam.scale_w - text_width("%.5f" % p, 12)) / 2, cam.y(p), "%.5f" % p, 12, theme.scale_text, 1.0, 97)
    for i, t in t_marks:
        s = str(t.day) if (t.hour == 0 and t.minute == 0) else t.strftime("%H:%M")
        if 14 < cam.x(i) < cam.plot_w - 14:
            full.text(cam.x(i), cam.plot_h + 14, s, 12, theme.scale_text, 1.0, 97, ha="center",
                      weight="bold" if t.hour == 0 else "normal")
    if last_price:
        y = cam.y(lc)
        full.rect(cam.plot_w, y - 10, cam.width, y + 10, last_col, 1.0, 98)
        full.text(cam.plot_w + (cam.scale_w - text_width("%.5f" % lc, 12)) / 2, y, "%.5f" % lc, 12, (255, 255, 255), 1.0, 99)
    if legend:
        y = 16
        for line, size, alpha in legend:
            full.text(10, y, line, size, theme.scale_text, alpha, 97)
            y += size * 1.6
