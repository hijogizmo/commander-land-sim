#!/usr/bin/env python3
"""
Draws the card draw episode charts from data/*.csv, in the same dark style
as the earlier videos. Some charts are saved in several build states
(name_a.png, name_b.png, ...) so the edit can reveal them one step at a time.

    pip install matplotlib
    python3 make_charts.py              # writes charts/
    python3 make_charts.py --out DIR
"""
import argparse
import csv
import math
import os

BG, TEXT, TEXT2, GRID = "#191919", "#efefef", "#9c9c9c", "#383838"
SERIES = ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b"]
HIGHLIGHT = "#f5b83f"
GREY = "#6b6b6b"
HERE = os.path.dirname(os.path.abspath(__file__))
NOTE = ("Simulated, 40,000 games per deck. 36 lands, 8 ramp, 4-mana commander. "
        "Free first mulligan, draw on turn 1. Ramp and draw cards' mana not counted.")
TURNS = list(range(1, 13))


def r1(v):
    return math.floor(v * 10 + 0.5) / 10


def setup_plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    names = {f.name for f in font_manager.fontManager.ttflist}
    family = next((f for f in ("Inter", "Helvetica Neue", "Helvetica", "DejaVu Sans") if f in names), "sans-serif")
    plt.rcParams.update({
        "font.family": family,
        "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG,
        "text.color": TEXT, "axes.labelcolor": TEXT2, "xtick.color": TEXT2,
        "ytick.color": TEXT2, "axes.edgecolor": GRID, "font.size": 22,
        "axes.titlesize": 34, "axes.titleweight": "bold", "axes.titlepad": 24,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 1,
        "axes.axisbelow": True, "legend.frameon": False,
    })
    return plt


def read(name):
    with open(os.path.join(HERE, "data", name)) as f:
        return list(csv.DictReader(f))


def row(rows, **match):
    for r in rows:
        if all(r[k] == str(v) for k, v in match.items()):
            return r
    raise KeyError(match)


def per_turn(r):
    return [float(r[f"spent_t{t}"]) for t in TURNS]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "charts"))
    out = ap.parse_args().out
    os.makedirs(out, exist_ok=True)
    plt = setup_plt()

    def new_fig(left=0.1, right=0.84):
        fig, ax = plt.subplots(figsize=(16, 9), dpi=120)
        fig.subplots_adjust(left=left, right=right, top=0.86, bottom=0.16)
        return fig, ax

    def save(fig, name, note=NOTE):
        fig.text(0.02, 0.02, note, color=TEXT2, fontsize=15)
        fig.savefig(os.path.join(out, name))
        plt.close(fig)
        print("wrote", name)

    def lead_chart(name, title, lines, ylim, base_label, note=NOTE, marks=()):
        """lines: (values relative to base, label, color, last turn shown)."""
        fig, ax = new_fig()
        ax.axhline(0, color=TEXT2, lw=2)
        ax.text(1.0, ylim[1] * 0.06 + 0.1, base_label, color=TEXT2, fontsize=20)
        for d, lab, c, last in lines:
            ts = TURNS[:last]
            ys = d[:last]
            ax.plot(ts, ys, color=c, lw=4, marker="o", ms=9)
            ax.annotate(lab, (ts[-1], ys[-1]), xytext=(14, 0), textcoords="offset points",
                        va="center", color=c, fontsize=24, weight="bold", annotation_clip=False)
        for t, v, txt in marks:
            ax.plot([t], [v], "o", ms=18, color=HIGHLIGHT, zorder=5)
            ax.annotate(txt, (t, v), xytext=(0, -46 if v < 0 else 26), textcoords="offset points",
                        ha="center", color=HIGHLIGHT, fontsize=26, weight="bold")
        ax.set_xlim(0.7, 12.3)
        ax.set_ylim(*ylim)
        ax.set_xticks(TURNS)
        ax.set_xlabel("Turn")
        ax.set_ylabel("Mana spent on spells, ahead or behind")
        ax.set_title(title, loc="left")
        save(fig, name, note)

    # 0. Cold open: engine in hand, cast it now or later --------------------
    tm = read("4_engine_timing.csv")
    now = per_turn(row(tm, tag="engine in hand, cast now"))
    later = per_turn(row(tm, tag="engine in hand, cast later"))
    d = [a - b for a, b in zip(now, later)]
    note0 = ("Simulated, 40,000 games. 36 lands, 8 ramp, 10 draw, 4-mana commander. "
             "Only games where the kept hand had a draw engine.")
    lead_chart("0_engine_now_a", "Draw engine in hand: cast it now?", [(d, "", HIGHLIGHT, 4)],
               (-3, 8), "Hold it, cast spells first", note0, marks=[(4, d[3], f"{d[3]:+.1f}")])
    lead_chart("0_engine_now_b", "Draw engine in hand: cast it now?", [(d, "Cast it now", HIGHLIGHT, 12)],
               (-3, 8), "Hold it, cast spells first", note0,
               marks=[(4, d[3], f"{d[3]:+.1f}"), (12, d[11], f"{d[11]:+.1f}")])

    # 1. Ramp is fast, draw is big ----------------------------------------
    sw = read("1_draw_sweep.csv")
    base = per_turn(sw[0])
    d10 = [a - b for a, b in zip(per_turn(row(sw, draw=10)), base)]
    d20 = [a - b for a, b in zip(per_turn(row(sw, draw=20)), base)]
    grid = read("3_ramp_vs_draw.csv")
    r0 = per_turn(row(grid, ramp=0, draw=0))
    r8 = [a - b for a, b in zip(per_turn(row(grid, ramp=8, draw=0)), r0)]
    t1 = "Draw costs you early, pays you late"
    lead_chart("1_draw_lead_a", t1, [(d10, "10 draw", SERIES[2], 7)], (-2.5, 6.5), "No draw")
    lead_chart("1_draw_lead_b", t1, [(d10, "10 draw", SERIES[2], 12)], (-2.5, 6.5), "No draw")
    lead_chart("1_draw_lead_c", t1, [(d10, "10 draw", SERIES[2], 12), (d20, "20 draw", SERIES[1], 12)],
               (-2.5, 6.5), "No draw")
    lead_chart("1_draw_lead_d", "Ramp and draw pay off at different times",
               [(r8, "8 ramp", SERIES[0], 12), (d10, "10 draw", SERIES[2], 12)], (-2.5, 6.5),
               "Same deck without it",
               "Ramp line: 8 ramp vs none, no draw. Draw line: 10 draw vs none, with 8 ramp. "
               "40,000 games per deck, 36 lands, 4-mana commander.")

    # 2. Which kind -----------------------------------------------------------
    kinds = read("2_draw_kinds.csv")
    nod = row(kinds, tag="no draw")
    order = [("10 cantrips", "10 cantrips"), ("10 draw threes", "10 draw-threes"),
             ("10 draw twos", "10 draw-twos"), ("10 value creatures", "10 value creatures"),
             ("10 engines", "10 engines"), ("3 engines", "Just 3 engines")]
    colors = {"10 cantrips": SERIES[1], "10 engines": HIGHLIGHT, "3 engines": HIGHLIGHT,
              "10 value creatures": SERIES[2]}
    for state, n in zip("abcd", (2, 4, 5, 6)):
        fig, axes = plt.subplots(1, 2, figsize=(16, 9), dpi=120)
        fig.subplots_adjust(left=0.25, right=0.97, top=0.76, bottom=0.14, wspace=0.12)
        names = [o[1] for o in order][::-1]
        for i, (ax, key, ptitle, lim) in enumerate(zip(
                axes, ("spent_t1_t6", "spent_t1_t12"),
                ("By turn 6", "By turn 12"), ((-3, 2), (-4, 10)))):
            ax.axvline(0, color=TEXT2, lw=2)
            for y, (tag, _) in enumerate(order[::-1]):
                if len(order) - 1 - y >= n:
                    continue
                v = float(row(kinds, tag=tag)[key]) - float(nod[key])
                ax.barh(y, v, color=colors.get(tag, SERIES[0]), height=0.6)
                pad = (lim[1] - lim[0]) * 0.015
                ax.text(v + (pad if v >= 0 else -pad), y, f"{r1(v):+.1f}", va="center",
                        ha="left" if v >= 0 else "right", color=TEXT, fontsize=24, weight="bold")
            ax.set_yticks(range(len(order)), names if i == 0 else [""] * len(order))
            ax.set_xlim(*lim)
            ax.grid(axis="y", visible=False)
            ax.set_title(ptitle, fontsize=26, pad=18)
        fig.suptitle("Ten slots of each kind of draw, vs no draw", x=0.03, y=0.94, ha="left",
                     fontsize=34, weight="bold", color=TEXT)
        fig.text(0.03, 0.85, "Mana spent on spells, ahead or behind", color=TEXT2, fontsize=22)
        save(fig, f"2_kinds_{state}.png", "Simulated, 40,000 games per deck. 36 lands, 8 ramp, 4-mana commander. Goldfish: no removal. Draw cards' own mana not counted.")

    # 3. How much draw, by how long your games go ------------------------------
    n = [int(r["draw"]) for r in sw]
    lines = [("spent_t1_t8", "Games to turn 8", SERIES[0]),
             ("spent_t1_t10", "Turn 10", SERIES[2]),
             ("spent_t1_t12", "Turn 12", HIGHLIGHT)]
    for state, k in zip("abc", (1, 2, 3)):
        fig, ax = new_fig(right=0.8)
        ax.axhline(0, color=TEXT2, lw=2)
        for key, lab, c in lines[:k]:
            ys = [float(r[key]) - float(sw[0][key]) for r in sw]
            ax.plot(n, ys, color=c, lw=4, marker="o", ms=7)
            ax.annotate(lab, (n[-1], ys[-1]), xytext=(14, 0), textcoords="offset points",
                        va="center", color=c, fontsize=24, weight="bold", annotation_clip=False)
        ax.axvspan(9.5, 10.5, color=TEXT2, alpha=0.15, lw=0)
        if state == "c":
            ax.text(10, 6.1, "About 10", ha="center", color=TEXT, fontsize=22, weight="bold")
        ax.set_xlim(-0.5, 24.5)
        ax.set_ylim(-1.5, 6.5)
        ax.set_xticks(range(0, 25, 2))
        ax.set_xlabel("Draw cards in the deck (typical mix)")
        ax.set_ylabel("Mana spent on spells, vs no draw")
        ax.set_title("How much draw? Depends how long your games go", loc="left")
        save(fig, f"3_how_much_{state}.png")

    # 4. Can draw fix a deck with too much ramp? --------------------------------
    rr = [0, 4, 8, 12, 16, 20]
    gain = [float(row(grid, ramp=r, draw=10)["spent_t1_t10"]) - float(row(grid, ramp=r, draw=0)["spent_t1_t10"])
            for r in rr]
    for state, k in zip("ab", (1, len(rr))):
        fig, ax = new_fig(left=0.1, right=0.95)
        for i, (r, g) in enumerate(zip(rr, gain)):
            if state == "a" and r not in (20,):
                continue
            c = SERIES[1] if r >= 16 else SERIES[2]
            ax.bar(i, g, color=c, width=0.65)
            ax.text(i, g + 0.08, f"{r1(g):+.1f}", ha="center", color=TEXT, fontsize=30, weight="bold")
        ax.set_xticks(range(len(rr)), [f"{r} ramp" for r in rr])
        ax.set_ylim(0, 3.3)
        ax.set_xlim(-0.6, len(rr) - 0.4)
        ax.grid(axis="x", visible=False)
        ax.set_ylabel("Mana spent on spells by turn 10")
        ax.set_title("What 10 draw cards add, by how much ramp you run", loc="left")
        save(fig, f"4_ramp_fix_{state}.png", "Simulated, 40,000 games per deck. 36 lands, ramp as labeled, 4-mana commander. Ramp and draw cards' mana not counted.")


if __name__ == "__main__":
    main()
