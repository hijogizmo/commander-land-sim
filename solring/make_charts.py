#!/usr/bin/env python3
"""
Draws the Sol Ring episode charts from data/*.csv, in the same dark style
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
NOTE = ("Simulated, 40,000 games each way. Deck: 36 lands, 8 ramp, 10 draw, average mana value 3.2, "
        "4-mana commander needing 2 colored mana. Draw on turn 1.")
TURNS = list(range(1, 13))


def r1(v):
    return math.floor(v * 10 + 0.5) / 10


def fmt(v):
    v = r1(v)
    return f"{v:+.1f}" if v else "0.0"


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


def gap(r):
    return [float(r[f"gap_t{t}"]) for t in TURNS]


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

    def bar_chart(name, title, bars, ylabel, ymax, pct=True, note=NOTE):
        fig, ax = new_fig(left=0.08, right=0.97)
        n = len(bars)
        for i, (lab, v, c) in enumerate(bars):
            if v is None:
                continue
            h = v * 100 if pct else v
            ax.bar(i, h, color=c, width=0.6)
            ax.text(i, h + ymax * 0.02, f"{h:.0f}%" if pct else f"{h:.1f}", ha="center",
                    color=TEXT, fontsize=30, weight="bold")
        ax.set_xticks(range(n), [b[0] for b in bars])
        ax.set_xlim(-0.6, n - 0.4)
        ax.set_ylim(0, ymax)
        ax.grid(axis="x", visible=False)
        ax.set_ylabel(ylabel)
        ax.set_title(title, loc="left")
        save(fig, name, note)

    def lead_chart(name, title, lines, ylim, base_label, marks=(), note=NOTE):
        """lines: (gap per turn, label, color[, label nudge up in points])."""
        fig, ax = new_fig()
        ax.axhline(0, color=TEXT2, lw=2)
        span = ylim[1] - ylim[0]
        ax.text(12.2, -span * 0.02, base_label, color=TEXT2, fontsize=20, va="top", ha="right")
        for d, lab, c, *dy in lines:
            ax.plot(TURNS, d, color=c, lw=4, marker="o", ms=9)
            ax.annotate(lab, (TURNS[-1], d[-1]), xytext=(14, dy[0] if dy else 0), textcoords="offset points",
                        va="center", color=c, fontsize=24, weight="bold", annotation_clip=False)
        for t, v, txt in marks:
            ax.plot([t], [v], "o", ms=18, color=HIGHLIGHT, zorder=5)
            ax.annotate(txt, (t, v), xytext=(0, -50 if v < 0 else 26), textcoords="offset points",
                        ha="center", color=HIGHLIGHT, fontsize=26, weight="bold")
        ax.set_xlim(0.7, 12.3)
        ax.set_ylim(*ylim)
        ax.set_xticks(TURNS)
        ax.set_xlabel("Turn")
        ax.set_ylabel("Mana spent on spells, ahead or behind")
        ax.set_title(title, loc="left")
        save(fig, name, note)

    h = read("1_the_hand.csv")
    sol = row(h, tag="1 land + Sol Ring", free_used=0)
    sol_used = row(h, tag="1 land + Sol Ring", free_used=1)
    rock = row(h, tag="1 land + 2-mana rock", free_used=0)
    none = row(h, tag="1 land, no rock", free_used=0)
    two = row(h, tag="2 lands + Sol Ring")

    # 0. Commander out by turn 3 ----------------------------------------------
    bars = [("Keep 1 land\n+ Sol Ring", float(sol["keep_cmdr_by_t3"]), HIGHLIGHT),
            ("Take the\nfree mulligan", float(sol["mull_cmdr_by_t3"]), SERIES[0])]
    bar_chart("0_cmdr_t3_a.png", "Games with your 4-mana commander out by turn 3",
              [bars[0], (bars[1][0], None, None)], "Games, %", 110)
    bar_chart("0_cmdr_t3_b.png", "Games with your 4-mana commander out by turn 3",
              bars, "Games, %", 110)

    # 1. Keep vs the free mulligan, turn by turn ------------------------------
    g = gap(sol)
    t1 = "One land and a Sol Ring: keep, or take the free mulligan?"
    lead_chart("1_keep_a.png", t1, [(g, "Keep", HIGHLIGHT)], (-5, 8), "Take the mulligan",
               marks=[(4, g[3], fmt(g[3]))])
    lead_chart("1_keep_b.png", t1, [(g, "Keep", HIGHLIGHT)], (-5, 8), "Take the mulligan",
               marks=[(4, g[3], fmt(g[3])), (8, g[7], fmt(g[7]))])

    # 2. The second land: how often it shows up -------------------------------
    bars = [("Second land\nby turn 2", float(sol["keep_land2_t2"]), SERIES[0]),
            ("Second land\nby turn 3", float(sol["keep_land2_t3"]), SERIES[0]),
            ("Still on one land\non turn 4", float(sol["keep_one_land_t4"]), SERIES[1])]
    bar_chart("2_land_a.png", "Keep one land and a Sol Ring: does the second land show up?",
              bars[:2] + [(bars[2][0], None, None)], "Games, %", 110)
    bar_chart("2_land_b.png", "Keep one land and a Sol Ring: does the second land show up?",
              bars, "Games, %", 110)

    # 3. Sol Ring vs any other rock -------------------------------------------
    t3 = "It has to be Sol Ring"
    lines = [(g, "Sol Ring", HIGHLIGHT), (gap(rock), "2-mana rock", SERIES[1], 16),
             (gap(none), "No rock", GREY, -18)]
    lead_chart("3_rock_a.png", t3, lines[:1], (-5, 8), "Take the mulligan")
    lead_chart("3_rock_b.png", t3, lines, (-5, 8), "Take the mulligan",
               marks=[(8, gap(rock)[7], fmt(gap(rock)[7]))])

    # 4. One land vs two lands with Sol Ring ----------------------------------
    bars = [("2 lands\n+ Sol Ring", float(two["keep_spent_t1_t8"]), SERIES[2]),
            ("1 land\n+ Sol Ring", float(sol["keep_spent_t1_t8"]), HIGHLIGHT),
            ("Take the\nfree mulligan", float(sol["mull_spent_t1_t8"]), SERIES[0])]
    bar_chart("4_one_vs_two.png", "Mana spent on spells by turn 8", bars, "Mana", 40, pct=False)

    # 5. What changes the answer ---------------------------------------------
    w = read("2_with_it.csv")
    cm = read("3_commander.csv")
    dl = read("4_deck_lands.csv")
    co = read("5_colors.csv")
    wc = read("6_worst_case.csv")
    items = [
        ("1 land, no rock", none),
        ("1 land + a 2-mana rock", rock),
        ("Worst case we could build", row(wc, tag="worst case")),
        ("Rest of hand all cheap", row(w, tag="all cheap")),
        ("Only 32 lands in the deck", row(dl, tag="32 lands")),
        ("3-color commander (3 colored)", row(co, tag="3 colored")),
        ("2-mana commander", row(cm, tag="commander 2")),
        ("1 land + Sol Ring", sol),
        ("7-mana commander", row(cm, tag="commander 7")),
        ("Rest of hand all big", row(w, tag="all big")),
        ("Free mulligan already used", sol_used),
    ]
    items.sort(key=lambda it: float(it[1]["gap_t8"]))
    for state, shown in (("a", [it for it in items if it[1] is sol]), ("b", items)):
        fig, ax = new_fig(left=0.33, right=0.95)
        for lab, r in shown:
            i = items.index((lab, r))
            v = float(r["gap_t8"])
            c = HIGHLIGHT if r is sol else (SERIES[2] if v > 0.25 else SERIES[1] if v < -0.25 else GREY)
            ax.barh(i, v, color=c, height=0.62)
            ax.text(v + (0.15 if v >= 0 else -0.15), i, fmt(v), va="center",
                    ha="left" if v >= 0 else "right", color=TEXT, fontsize=22, weight="bold")
        ax.axvline(0, color=TEXT2, lw=2)
        ax.set_yticks(range(len(items)), [s[0] if s in shown else "" for s in items])
        ax.set_ylim(-0.6, len(items) - 0.4 + 0.6)
        ax.set_xlim(-6, 9)
        ax.grid(axis="y", visible=False)
        ax.text(-5.8, len(items) - 0.2, "Ship it", color=SERIES[1], fontsize=26, weight="bold")
        ax.text(8.8, len(items) - 0.2, "Keep it", color=SERIES[2], fontsize=26, weight="bold", ha="right")
        ax.set_xlabel("Mana spent on spells by turn 8, keep minus mulligan")
        ax.set_title("What changes the answer", loc="left")
        save(fig, f"5_flip_{state}.png",
             "Simulated, 40,000 games each way. Unless noted: 1 land + Sol Ring + 5 random cards, free mulligan, "
             "36 lands, 4-mana commander needing 2 colored.")


if __name__ == "__main__":
    main()
