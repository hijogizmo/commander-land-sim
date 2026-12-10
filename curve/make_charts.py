#!/usr/bin/env python3
"""
Draws the mana curve episode charts from data/*.csv, in the same dark style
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
NOTE = ("Simulated, 40,000 games per deck. 36 lands, 8 ramp, 10 draw, 4-mana commander. "
        "Free first mulligan, draw on turn 1.")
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

    def lead_chart(name, title, lines, ylim, base_label, note=NOTE, marks=(), label_below=False):
        """lines: (values relative to base, label, color, last turn shown)."""
        fig, ax = new_fig()
        ax.axhline(0, color=TEXT2, lw=2)
        span = ylim[1] - ylim[0]
        ax.text(0.8, -span * 0.06 if label_below else span * 0.025, base_label, color=TEXT2,
                fontsize=20, va="top" if label_below else "bottom")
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

    def avg_row(rows, a):
        return next(r for r in rows if abs(float(r["target"]) - a) < 1e-6)

    # 0. Cold open: a 3.8 deck. Cut big spells for cheap ones? ----------------
    ch = read("3_choices.csv")
    keep = per_turn(row(ch, tag="keep it"))
    low = [a - b for a, b in zip(per_turn(row(ch, tag="lower the curve")), keep)]
    t0 = "Average 3.8: swap 8 big spells for cheap ones?"
    lead_chart("0_choice_a.png", t0, [(low, "", SERIES[0], 5)], (-7, 2), "Keep the big spells", label_below=True,
               marks=[(4, low[3], f"{low[3]:+.1f}")])
    lead_chart("0_choice_b.png", t0, [(low, "Swap them\n(average 3.2)", SERIES[0], 12)], (-7, 2),
               "Keep the big spells", label_below=True, marks=[(4, low[3], f"{low[3]:+.1f}"), (12, low[11], f"{low[11]:+.1f}")])

    # 1. What a high curve costs ---------------------------------------------
    sw = read("1_avg_sweep.csv")
    avgs = [float(r["target"]) for r in sw]

    # Setup: what the curves look like ------------------------------------------
    def spells(a):
        c = dict(x.split(":") for x in avg_row(sw, a)["curve"].split())
        return [int(c.get(str(mv), 0)) for mv in range(1, 9)]
    shown = [(3.0, SERIES[0]), (3.8, HIGHLIGHT)]
    for state, k in zip("ab", (1, 2)):
        fig, ax = new_fig(left=0.08, right=0.97)
        w = 0.38
        for i, (a, c) in enumerate(shown[:k]):
            xs = [mv + (i - (k - 1) / 2) * w for mv in range(1, 9)]
            ax.bar(xs, spells(a), width=w * 0.92, color=c, label=f"Average {a:.1f}")
            for x, v in zip(xs, spells(a)):
                ax.text(x, v + 0.2, str(v), ha="center", color=TEXT, fontsize=20, weight="bold")
        ax.set_xticks(range(1, 9), [str(m) for m in range(1, 8)] + ["8+"])
        ax.set_ylim(0, 13)
        ax.grid(axis="x", visible=False)
        ax.set_xlabel("Mana value")
        ax.set_ylabel("Spells in the deck")
        ax.legend(loc="upper right", fontsize=24)
        ax.set_title("Same deck, two curves (plus 8 ramp and 10 draw)", loc="left")
        save(fig, f"0_curves_{state}.png")
    for state in "ab":
        fig, ax = new_fig(left=0.08, right=0.97)
        for i, (a, r) in enumerate(zip(avgs, sw)):
            v = float(r["no_spell_t1_t4"]) * 100
            hi = state == "b" and a in (3.0, 3.8, 4.2)
            c = HIGHLIGHT if hi else (SERIES[1] if a >= 4.0 else SERIES[0])
            ax.bar(i, v, color=c, width=0.7)
            ax.text(i, v + 0.6, f"{v:.0f}%", ha="center", color=TEXT, fontsize=24, weight="bold")
        ax.set_xticks(range(len(avgs)), [f"{a:.1f}" for a in avgs])
        ax.set_ylim(0, 34)
        ax.grid(axis="x", visible=False)
        ax.set_xlabel("Average mana value (not counting lands)")
        ax.set_ylabel("Games, %")
        ax.set_title("Games where you cast no real spell on turns 1-4", loc="left")
        save(fig, f"1_slow_starts_{state}.png",
             "Simulated, 40,000 games per deck. 36 lands, 8 ramp, 10 draw, 4-mana commander. "
             "Ramp, draw and commander not counted as real spells.")

    base = per_turn(avg_row(sw, 3.0))
    rel = {a: [x - y for x, y in zip(per_turn(avg_row(sw, a)), base)] for a in (3.4, 3.8, 4.4)}
    t1 = "Average 3.8 vs 3.0, same 36 lands"
    lead_chart("1_cost_a.png", t1, [(rel[3.8], "", HIGHLIGHT, 6)], (-2.5, 9.5), "Average 3.0",
               marks=[(4, rel[3.8][3], f"{rel[3.8][3]:+.1f}")])
    lead_chart("1_cost_b.png", t1, [(rel[3.8], "Average 3.8", HIGHLIGHT, 12)], (-2.5, 9.5), "Average 3.0",
               marks=[(4, rel[3.8][3], f"{rel[3.8][3]:+.1f}"), (12, rel[3.8][11], f"{rel[3.8][11]:+.1f}")])

    # 2. Every high curve catches up on turn 7 -------------------------------
    t2 = "Higher curves all catch up on turn 7"
    sets = [[(rel[3.4], "3.4", SERIES[0], 12)],
            [(rel[3.4], "3.4", SERIES[0], 12), (rel[3.8], "3.8", HIGHLIGHT, 12)],
            [(rel[3.4], "3.4", SERIES[0], 12), (rel[3.8], "3.8", HIGHLIGHT, 12),
             (rel[4.4], "4.4", SERIES[1], 12)]]
    for state, lines in zip("abc", sets):
        fig_name = f"2_turn7_{state}.png"
        lead_chart(fig_name, t2, lines, (-2.5, 13.5), "Average 3.0")
    # redraw c with the turn 7 band on top
    fig, ax = new_fig()
    ax.axvspan(6.5, 7.5, color=TEXT2, alpha=0.15, lw=0)
    ax.axhline(0, color=TEXT2, lw=2)
    ax.text(0.8, 0.4, "Average 3.0", color=TEXT2, fontsize=20)
    for d, lab, c, last in sets[2]:
        ax.plot(TURNS, d, color=c, lw=4, marker="o", ms=9)
        ax.annotate(lab, (12, d[11]), xytext=(14, 0), textcoords="offset points", va="center",
                    color=c, fontsize=24, weight="bold", annotation_clip=False)
    ax.text(7, 12.2, "Turn 7", ha="center", color=TEXT, fontsize=24, weight="bold")
    ax.set_xlim(0.7, 12.3)
    ax.set_ylim(-2.5, 13.5)
    ax.set_xticks(TURNS)
    ax.set_xlabel("Turn")
    ax.set_ylabel("Mana spent on spells, ahead or behind")
    ax.set_title(t2, loc="left")
    save(fig, "2_turn7_d.png")

    # 3. How high is too high? -------------------------------------------------
    lines = [("spent_t1_t6", "Games to turn 6", SERIES[1]),
             ("spent_t1_t8", "Turn 8", HIGHLIGHT),
             ("spent_t1_t10", "Turn 10", SERIES[2])]
    b0 = avg_row(sw, 3.0)
    for state, keys in zip("abc", ([1], [1, 2], [0, 1, 2])):
        fig, ax = new_fig(right=0.8)
        ax.axhline(0, color=TEXT2, lw=2)
        for i in keys:
            key, lab, c = lines[i]
            ys = [float(r[key]) - float(b0[key]) for r in sw]
            ax.plot(avgs, ys, color=c, lw=4, marker="o", ms=8)
            ax.annotate(lab, (avgs[-1], ys[-1]), xytext=(14, 0), textcoords="offset points",
                        va="center", color=c, fontsize=24, weight="bold", annotation_clip=False)
        ax.axvspan(3.48, 3.82, color=TEXT2, alpha=0.15, lw=0)
        ax.text(3.65, 7.3, "3.5 to 3.8", ha="center", color=TEXT, fontsize=22, weight="bold")
        ax.set_xlim(2.35, 4.45)
        ax.set_ylim(-6, 8)
        ax.set_xticks(avgs, [f"{a:.1f}" for a in avgs])
        ax.set_xlabel("Average mana value (not counting lands)")
        ax.set_ylabel("Mana spent on spells, vs average 3.0")
        ax.set_title("How high is too high? Depends how long your games go", loc="left")
        save(fig, f"3_too_high_{state}.png")

    # 4. Does a high curve need more lands? ----------------------------------
    l2 = [a - b for a, b in zip(per_turn(row(ch, tag="add 2 lands")), keep)]
    l4 = [a - b for a, b in zip(per_turn(row(ch, tag="add 4 lands")), keep)]
    t4 = "Average 3.8: add lands?"
    lead_chart("4_lands_a.png", t4, [(l2, "38 lands", SERIES[2], 12)], (-2, 2), "36 lands")
    lead_chart("4_lands_b.png", t4, [(l2, "38 lands", SERIES[2], 12), (l4, "40 lands", SERIES[1], 12)],
               (-2, 2), "36 lands")


if __name__ == "__main__":
    main()
