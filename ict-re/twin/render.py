#!/usr/bin/env python3
"""Twin · entry point (brief C).

    python3 ict-re/twin/render.py

Reads twin/scene.json and the candle tape it names (ict-re/.cache/C/tape_5m.csv, written by
build_scene.py; resampled market data, never committed), draws the one scene in two display
languages, writes the shots to ict-re/shots/ and the checks to ict-re/checks/C.json. Every
check is computed from the same display lists the images are painted from.
"""
import csv
import hashlib
import json
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import lang_v663                                                  # noqa: E402
import lang_v71                                                   # noqa: E402
import tv                                                         # noqa: E402
from tv import Camera, Fill, Label, Line, Painter, Shape, View    # noqa: E402

SHOTS = os.path.join(ROOT, "shots")
CHECKS = os.path.join(ROOT, "checks", "C.json")
ITERATIONS = os.path.join(ROOT, "scratch", "C_iterations.md")
NAMES = ["C_01_v663_dark.png", "C_02_v71_dark.png", "C_03_v71_light.png", "C_04_rail_closeup.png",
         "C_05_panel_closeup.png", "C_06_marks_closeup.png"]
PHONE = "C_07_v71_phone.png"


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load():
    scene_path = os.path.join(HERE, "scene.json")
    with open(scene_path, "rb") as fh:
        scene = json.loads(fh.read().decode("utf-8"))
    tape_path = os.path.normpath(os.path.join(HERE, scene["meta"]["tape"]["file"]))
    if not os.path.isfile(tape_path):
        raise SystemExit("no tape at %s\nit is resampled market data and is not committed; rebuild it with\n  %s"
                         % (tape_path, scene["meta"]["tape"]["rebuild"]))
    if sha256_of(tape_path) != scene["meta"]["tape"]["sha256"]:
        raise SystemExit("the tape does not match the scene (sha256); run build_scene.py again")
    tape = []
    with open(tape_path, newline="") as fh:
        for row in csv.DictReader(fh):
            tape.append((tv.parse_time(row["time_ny"]), float(row["open"]), float(row["high"]), float(row["low"]), float(row["close"])))
    return scene, tape, sha256_of(scene_path)


def camera(scene, tape, which):
    c = scene["camera"][which]
    t0 = tv.parse_time(c["from"])
    sub = [b for b in tape if b[0] >= t0]
    return Camera(sub[0][0], len(sub), c["right_margin_bars"], c["price_top"], c["price_bottom"],
                  float(c["width"]), float(c["height"]), float(c["scale_w"])), sub


def legend(scene, tape, title, short=False):
    t, o, h, l, c = tape[-1]
    head = "%s · %s" % (scene["meta"]["symbol"], scene["meta"]["timeframe"])
    if not short:
        head += "    O %.5f  H %.5f  L %.5f  C %.5f" % (o, h, l, c)
    return [(head, 12, 1.0), (title, 11, 0.8)]


def full_shot(path, cam, tape, theme, items, tables, lg):
    fig, ax = tv.new_figure(cam.width, cam.height, theme.bg)
    tv.draw_chart(ax, View((0, 0, cam.width, cam.height)), theme, cam, tape, items, tables, lg)
    tv.save(fig, path)


def composite(path, panes, pad=20, cap_h=26, bg=(24, 26, 32)):
    """Several magnified views side by side or stacked, each with a caption above it.
    panes: dicts with col, crop, scale, theme, cam, tape, items, tables, caption, after (callback)."""
    cols = {}
    for p in panes:
        cols.setdefault(p["col"], []).append(p)
    x, width, height = pad, 0, 0
    for col in sorted(cols):
        y = pad
        col_w = max((p["crop"][2] - p["crop"][0]) * p["scale"] for p in cols[col])
        for p in cols[col]:
            p["ox"], p["oy"] = x, y + cap_h
            y += cap_h + (p["crop"][3] - p["crop"][1]) * p["scale"] + pad
        height = max(height, y)
        x += col_w + pad
    width = x
    fig, ax = tv.new_figure(width, height, bg)
    for p in panes:
        view = View(p["crop"], p["scale"], p["ox"], p["oy"])
        tv.draw_chart(ax, view, p["theme"], p["cam"], p["tape"], p["items"], p["tables"], p.get("legend"))
        ax.text(p["ox"], p["oy"] - 9, p["caption"], fontsize=12 * 72.0 / tv.DPI, color=tv.mpl((200, 203, 210)), family=tv.FONT, zorder=300)
        if p.get("after"):
            p["after"](Painter(ax, view, p["theme"]))
    tv.save(fig, path)


def png_size(path):
    with open(path, "rb") as fh:
        head = fh.read(24)
    return struct.unpack(">II", head[16:24])


# ─── Checks, from the display lists ─────────────────────────────────────────────────────────
def labels(items, kind=None):
    return [it for it in items if isinstance(it, Label) and (kind is None or it.kind == kind)]


def overlaps(boxes):
    return [(i, j) for i in range(len(boxes)) for j in range(i + 1, len(boxes)) if tv.boxes_overlap(boxes[i][1], boxes[j][1])]


def text_contrasts(build, cam, theme):
    """(what, contrast) for every text v71 draws: rail tags, marks, the event glyph, panel cells."""
    out = []
    for it in labels(build["items"]):
        out.append((it.name, tv.contrast(tv.over(it.color, it.transp, theme.bg), theme.bg)))
    for tb in build["tables"]:
        back = tv.over(tb.bg, tb.bg_transp, theme.bg)
        for c, _rect, _tb in tb.cell_rects(cam):
            if c.text:
                under = tv.over(c.bg, c.bg_transp, back) if c.bg is not None else back
                out.append(("panel " + c.text, tv.contrast(tv.over(c.color, c.transp, under), under)))
    return out


def opacity_steps(build):
    steps = set()
    for it in build["items"]:
        steps.add(it.transp)
        if isinstance(it, Fill) and it.border is not None:
            steps.add(it.border_transp)
        if isinstance(it, Label) and it.bg is not None:
            steps.add(it.bg_transp)
    for tb in build["tables"]:
        steps.update((tb.bg_transp, tb.frame_transp))
        for c in tb.cells:
            steps.add(c.transp)
            if c.bg is not None:
                steps.add(c.bg_transp)
    return sorted(s for s in steps if s < 100)


def rail_report(build, cam):
    rail = [(it.text, it.text_box()) for it in labels(build["items"], "rail")]
    clash = overlaps(rail)
    spill = [t for t, b in rail if b[2] > cam.plot_w]
    tagged = [it for it in build["items"] if isinstance(it, Line) and it.tagged]
    at_edge = all(abs(it.x2 - build["x_edge"]) < 1e-6 for it in tagged)
    untagged_past = [it.name for it in build["items"] if isinstance(it, Line) and it.x2 > build["x_edge"] + 1e-6]
    panel = build["tables"][0].rect(cam)
    return {"rows": [t for t, _ in rail], "overlaps": len(clash), "spill_into_scale": spill, "tagged_lines": len(tagged),
            "panel_over_rail_rows": [t for t, b in rail if tv.boxes_overlap(b, panel)],
            "panel_inside_pane": panel[0] >= 0 and panel[2] <= cam.plot_w and panel[1] >= 0 and panel[3] <= cam.plot_h,
            "tagged_lines_end_at_edge": at_edge, "lines_past_edge": untagged_past,
            "hidden_in_tooltip": sum(len(r["members"]) - r["shown"] for r in build["rows"])}


def level_prices(items, cam):
    """Prices of the horizontal lines of a display list, to compare the two languages."""
    span = cam.price_top - cam.price_bottom
    return sorted({round(cam.price_top - it.y1 / cam.plot_h * span, 5) for it in items if isinstance(it, Line) and it.y1 == it.y2})


def main():
    scene, tape, scene_sha = load()
    os.makedirs(SHOTS, exist_ok=True)
    dark, light = tv.THEMES["dark"], tv.THEMES["light"]
    cam, sub = camera(scene, tape, "desktop")
    P = lambda name: os.path.join(SHOTS, name)

    # One scene, two languages.
    i63, t63 = lang_v663.build(scene, cam, sub)
    b71d = lang_v71.build(scene, cam, sub, dark)
    b71l = lang_v71.build(scene, cam, sub, light)
    b71_all = lang_v71.build(scene, cam, sub, dark, show=("ST", "IT", "LT"))
    full_shot(P(NAMES[0]), cam, sub, dark, i63, t63, legend(scene, sub, "ICT v6.6.3"))
    full_shot(P(NAMES[1]), cam, sub, dark, b71d["items"], b71d["tables"], legend(scene, sub, "ICT v7.1"))
    full_shot(P(NAMES[2]), cam, sub, light, b71l["items"], b71l["tables"], legend(scene, sub, "ICT v7.1"))

    # C_04: the rail, dark and light, twice life size.
    x0 = cam.x(cam.last) - 150
    crop = (x0, 0, cam.width, cam.height)
    composite(P(NAMES[3]), [
        dict(col=0, crop=crop, scale=2, theme=dark, cam=cam, tape=sub, items=b71d["items"], tables=b71d["tables"], caption="v71 · rail · dark · 2×"),
        dict(col=1, crop=crop, scale=2, theme=light, cam=cam, tape=sub, items=b71l["items"], tables=b71l["tables"], caption="v71 · rail · light · 2×"),
    ])

    # C_05: the panel, three times life size, beside the dashboard it replaces.
    def around(table, m=14):
        a, b, c, d = table.rect(cam)
        return (a - m, b - m, c + m, d + m)
    composite(P(NAMES[4]), [
        dict(col=0, crop=around(t63[0]), scale=3, theme=dark, cam=cam, tape=sub, items=i63, tables=t63, caption="v663 · dashboard, top right · 3×"),
        dict(col=1, crop=around(b71d["tables"][0]), scale=3, theme=dark, cam=cam, tape=sub, items=b71d["items"], tables=b71d["tables"], caption="v71 · panel, bottom left · dark · 3×"),
        dict(col=1, crop=around(b71l["tables"][0]), scale=3, theme=light, cam=cam, tape=sub, items=b71l["items"], tables=b71l["tables"], caption="v71 · panel · light · 3×"),
    ])

    # C_06: structure marks and the event slot around the Judas bar, three times life size.
    j = scene["day"]["judas"]
    mx0, mx1 = cam.xt("2025-02-25T00:30"), cam.xt("2025-02-25T05:30")
    my0, my1 = cam.y(scene["day"]["london"]["high"]) - 30, cam.y(j["low"]) + 62
    lt = next(m for m in scene["modules"]["structure"]["marks"] if m["tier"] == "LT" and m["bar"] == j["bar"] and m["side"] == "low")

    def hover(painter):
        painter.tooltip(cam.xt(j["bar"]) - 9, cam.y(j["low"]) + 6, lt["tooltip"].split("\n"), 8.0, right=True)
    composite(P(NAMES[5]), [
        dict(col=0, crop=(mx0, my0, mx1, my1), scale=3, theme=dark, cam=cam, tape=sub, items=b71d["items"], tables=[], caption="v71 · marks as shipped: IT △▽, LT ▲▼ · Judas ▲ one slot out · 3×"),
        dict(col=1, crop=(mx0, my0, mx1, my1), scale=3, theme=dark, cam=cam, tape=sub, items=b71_all["items"], tables=[], caption="v71 · with ST · on, and the long-term low's tooltip (§2.6)", after=hover),
    ])

    # C_07: the same scene on a phone, 390 × 844.
    pcam, psub = camera(scene, tape, "phone")
    b71p = lang_v71.build(scene, pcam, psub, dark)
    full_shot(P(PHONE), pcam, psub, dark, b71p["items"], b71p["tables"], legend(scene, psub, "ICT v7.1", short=True))

    # ── Checks ──────────────────────────────────────────────────────────────────────────
    rail_d, rail_l, rail_p = rail_report(b71d, cam), rail_report(b71l, cam), rail_report(b71p, pcam)
    con_d = text_contrasts(b71d, cam, dark) + text_contrasts(b71_all, cam, dark)
    con_l = text_contrasts(b71l, cam, light) + text_contrasts(lang_v71.build(scene, cam, sub, light, show=("ST", "IT", "LT")), cam, light)
    steps = sorted(set(opacity_steps(b71d)) | set(opacity_steps(b71l)) | set(opacity_steps(b71p)) | set(opacity_steps(b71_all)))
    panel_w = b71d["tables"][0].size()[0]
    l63 = [(it.text, it.text_box()) for it in labels(i63)]
    dash = t63[0].rect(cam)
    with open(ITERATIONS, encoding="utf-8") as fh:
        rounds = len(re.findall(r"^## Round \d+", fh.read(), flags=re.M))
    shared = set(level_prices(i63, cam)) & set(level_prices(b71d["items"], cam))
    sizes = {n: list(png_size(P(n))) for n in NAMES + [PHONE] if os.path.isfile(P(n))}

    c = {
        "brief": "C",
        "both_languages_from_one_scene": len(shared) >= 15 and len(set(level_prices(i63, cam)) ^ set(level_prices(b71d["items"], cam))) == 0,
        "iterations_logged": rounds,
        "v71_opacity_steps": len(steps),
        "v71_rail_overlaps": rail_d["overlaps"] + rail_l["overlaps"] + rail_p["overlaps"],
        "v71_tagged_lines_end_at_rail_edge": rail_d["tagged_lines_end_at_edge"] and rail_l["tagged_lines_end_at_edge"] and rail_p["tagged_lines_end_at_edge"],
        "v71_min_text_contrast_dark": round(min(v for _, v in con_d), 2),
        "v71_min_text_contrast_light": round(min(v for _, v in con_l), 2),
        "v71_panel_width_pct": round(100.0 * panel_w / cam.plot_w, 1),
        "v663_label_overlaps": len(overlaps(l63)),
        "shots_present": all(n in sizes for n in NAMES) and all(sizes.get(n) == [1600, 900] for n in NAMES[:3]),
        "phone_shot_present": sizes.get(PHONE) == [390, 844],
        "v71_phone_rail_and_panel_survive": (rail_p["overlaps"] == 0 and not rail_p["spill_into_scale"] and not rail_p["panel_over_rail_rows"]
                                             and rail_p["panel_inside_pane"]),
        "v71_rail_text_px": {"px": lang_v71.RAIL_SIZE, "stands_for": "TradingView label size.%s" % lang_v71.RAIL_TV_SIZE,
                             "note": "round 1 was label size.small, taken as 9.5 px; the review asked for one size up"},
    }
    rules = {"both_languages_from_one_scene": c["both_languages_from_one_scene"], "iterations_logged": rounds >= 3,
             "v71_opacity_steps": len(steps) <= 5, "v71_rail_overlaps": c["v71_rail_overlaps"] == 0,
             "v71_tagged_lines_end_at_rail_edge": c["v71_tagged_lines_end_at_rail_edge"],
             "v71_min_text_contrast_dark": c["v71_min_text_contrast_dark"] >= 3.0,
             "v71_min_text_contrast_light": c["v71_min_text_contrast_light"] >= 3.0,
             "v71_panel_width_pct": c["v71_panel_width_pct"] <= 22, "shots_present": c["shots_present"],
             "phone_shot_present": c["phone_shot_present"], "v71_phone_rail_and_panel_survive": c["v71_phone_rail_and_panel_survive"],
             "v71_rail_text_px": c["v71_rail_text_px"]["px"] > tv.LABEL_PX["small"]}
    c["pass"] = rules
    c["summary"] = {"true": sum(1 for v in rules.values() if v), "total": len(rules),
                    "false": [k for k, v in rules.items() if not v],
                    "for_information_only": ["v663_label_overlaps"]}
    c["detail"] = {
        "scene_sha256": scene_sha,
        "level_prices_shared_by_both_languages": len(shared),
        "v71_opacity_steps_used": steps,
        "v663_transparencies_used": sorted({it.transp for it in i63} | {cl.transp for cl in t63[0].cells} | {t63[0].bg_transp, t63[0].frame_transp}),
        "v71_rail_desktop_dark": rail_d, "v71_rail_desktop_light": rail_l, "v71_rail_phone": rail_p,
        "v71_lowest_contrast_dark": sorted(((round(v, 2), n) for n, v in con_d))[:4],
        "v71_lowest_contrast_light": sorted(((round(v, 2), n) for n, v in con_l))[:4],
        "v71_panel_px": [round(x, 1) for x in b71d["tables"][0].size()], "pane_width_px": cam.plot_w,
        "v71_panel_width_pct_of_phone_pane": round(100.0 * b71p["tables"][0].size()[0] / pcam.plot_w, 1),
        "v663_panel_px": [round(x, 1) for x in t63[0].size()],
        "v663_labels": len(l63),
        "v663_labels_right_of_the_view": [t for t, b in l63 if b[0] > cam.plot_w],
        "v663_labels_under_its_dashboard": [t for t, b in l63 if tv.boxes_overlap(b, dash)],
        "v663_text_anchor_columns_px_after_last_bar": sorted({round(it.x - cam.x(cam.last), 1) for it in labels(i63) if it.kind == "tag"}),
        "shot_sizes_px": sizes,
    }
    c["data"] = {"kind": scene["meta"]["tape"]["kind"], "url": scene["meta"]["source"]["url"],
                 "sha256": scene["meta"]["source"]["sha256"], "bytes": scene["meta"]["source"]["bytes"],
                 "cached_under": "ict-re/.cache/C/histdata_eurusd/", "committed": False,
                 "tape": "ict-re/.cache/C/tape_5m.csv", "tape_sha256": scene["meta"]["tape"]["sha256"],
                 "derived_and_committed": ["ict-re/twin/scene.json (levels and module placements computed from the tape; no candles)"]}
    with open(CHECKS, "w", encoding="utf-8") as fh:
        json.dump(c, fh, indent=1, ensure_ascii=False)
        fh.write("\n")
    print("checks %d/%d  false: %s" % (c["summary"]["true"], c["summary"]["total"], c["summary"]["false"]))
    for k in ("iterations_logged", "v71_opacity_steps", "v71_rail_overlaps", "v71_min_text_contrast_dark", "v71_min_text_contrast_light",
              "v71_panel_width_pct", "v663_label_overlaps"):
        print("  %s = %s" % (k, c[k]))
    print("  rail desktop:", rail_d["rows"])
    print("  rail phone:  ", rail_p["rows"], "spill", rail_p["spill_into_scale"])
    print("  lowest contrast dark", c["detail"]["v71_lowest_contrast_dark"][:2], "light", c["detail"]["v71_lowest_contrast_light"][:2])


if __name__ == "__main__":
    main()
