# Mind's review of C round 1 (C_01_v663_dark, C_02_v71_dark) — 2026-12-01

To be sent to agent C when it is resumed. C is paused until B and T have reported (budget).

Direction is right: the rail works, lines end on one edge, the panel is compact, the fibs are
quieter, the Judas column is gone. What is wrong:

1. **Rail legibility.** Tags are too small and too dim to read at 1600×900, and would vanish on
   a phone. One size up (TradingView `size.small`), and two contrast levels: core rows
   (rungs, 00:00) at emphasis/body, module rows (blocks, profile) at soft.
2. **Loudness order is wrong.** It must read: published objective > Judas marker > unit edges
   and midnight open > reached rungs > unreached rungs > internal levels (EQ, 0.618 pair) >
   module hairlines. In round 1 the unit edges are the brightest lines on the chart and the
   internal levels weigh as much as the rungs.
3. **Judas marker** belongs below its bar, not on the time axis. Give glyphs slots so a
   structure mark and an event marker on one bar never collide: structure mark nearest the
   wick, event glyph one slot further out.
4. **Panel.** Bottom left is accepted for the twin (it is the only corner clear of the rail
   and of TradingView's legend). Make the bias chip smaller, align the value column, keep six
   rows.
5. **Add a phone render.** The same scene at 390×844 portrait, `C_07_v71_phone.png`. Cameron
   reads charts on a phone; the rail and the panel must survive it.
6. Still owed from the brief: light theme judged by eye, the three close-ups, checks JSON,
   at least three logged rounds.

Note for the later Pine port: the rail needs future space to the right of the last bar; the
indicator cannot force the chart's right margin.
