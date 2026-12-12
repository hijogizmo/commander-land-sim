#!/usr/bin/env python3
"""
Draws the tapped lands episode charts from data/*.csv, in the same dark
style as the earlier videos. Some charts are saved in several build states
(name_a.png, name_b.png) so the edit can reveal them one step at a time.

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
NOTE = ("Simulated, 40,000 games per deck, same shuffles. Deck: 36 lands, 8 ramp, 10 draw, "
        "average mana value 3.2, 4-mana commander. Draw on turn 1.")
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

    def bar_chart(name, title, bars, ylabel, ymax, pct=True, note=NOTE, xlabel=None):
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
        if xlabel:
            ax.set_xlabel(xlabel)
        ax.set_title(title, loc="left")
        save(fig, name, note)

    sw = read("1_sweep.csv")
    hp = read("2_how_you_play.csv")
    cl = read("3_cut_lands.csv")
    wc = read("4_what_changes.csv")

    def sweep(t):
        return row(sw, tapped=t)

    # 0. How often your commander is late -------------------------------------
    t0 = "Games where your 4-mana commander isn't out by turn 4"
    late = [(f"{t} tapped", 1 - float(sweep(t)["cmdr_by_t4"]),
             HIGHLIGHT if t == 10 else SERIES[0]) for t in (0, 5, 10, 15, 20)]
    bar_chart("0_late_a.png", t0, [late[0], (late[1][0], None, None), late[2],
                                   (late[3][0], None, None), (late[4][0], None, None)],
              "Games, %", 30, xlabel="Lands that enter tapped (of 36)")
    bar_chart("0_late_b.png", t0, late, "Games, %", 30, xlabel="Lands that enter tapped (of 36)")

    # 1. Two tapped lands = one land cut --------------------------------------
    t1 = "Commander out by turn 4"
    bars = [("36 lands,\nnone tapped", float(sweep(0)["cmdr_by_t4"]), SERIES[0]),
            ("36 lands,\n10 tapped", float(sweep(10)["cmdr_by_t4"]), HIGHLIGHT),
            ("31 lands,\nnone tapped", float(row(cl, lands=31)["cmdr_by_t4"]), SERIES[1])]
    bar_chart("1_half_land_a.png", t1, bars[:2] + [(bars[2][0], None, None)], "Games, %", 110)
    bar_chart("1_half_land_b.png", t1, bars, "Games, %", 110)

    # 2. Where the cost lands, turn by turn -----------------------------------
    base = sweep(0)
    fig, ax = new_fig()
    ax.axhline(0, color=TEXT2, lw=2)
    ax.text(12.2, 0.04, "No tapped lands", color=TEXT2, fontsize=20, va="bottom", ha="right")
    peak = None
    for t, c in ((5, SERIES[0]), (10, HIGHLIGHT), (15, SERIES[1])):
        r = sweep(t)
        d = [float(r[f"spent_t{x}"]) - float(base[f"spent_t{x}"]) for x in TURNS]
        ax.plot(TURNS, d, color=c, lw=4, marker="o", ms=9)
        ax.annotate(f"{t} tapped", (TURNS[-1], d[-1]), xytext=(14, 0), textcoords="offset points",
                    va="center", color=c, fontsize=24, weight="bold", annotation_clip=False)
        if t == 10:
            i = min(range(12), key=lambda k: d[k])
            peak = (TURNS[i], d[i])
    ax.plot([peak[0]], [peak[1]], "o", ms=18, color=HIGHLIGHT, zorder=5)
    ax.annotate(f"{r1(peak[1]):.1f}", peak, xytext=(0, -50), textcoords="offset points",
                ha="center", color=HIGHLIGHT, fontsize=26, weight="bold")
    ax.set_xlim(0.7, 12.3)
    ax.set_ylim(-2, 0.5)
    ax.set_xticks(TURNS)
    ax.set_xlabel("Turn")
    ax.set_ylabel("Mana spent on spells, behind")
    ax.set_title("Where tapped lands cost you", loc="left")
    save(fig, "2_per_turn.png")

    # 3. How you play them -----------------------------------------------------
    t3 = "10 tapped lands: mana spent on spells, turns 1-4"
    bars = [("No tapped\nlands", float(row(hp, policy="smart", tapped=0)["spent_t1_t4"]), SERIES[0]),
            ("Played\nright", float(row(hp, policy="smart", tapped=10)["spent_t1_t4"]), HIGHLIGHT),
            ("Untapped\nalways first",
             float(row(hp, policy="untapped_first", tapped=10)["spent_t1_t4"]), SERIES[1]),
            ("Tapped\nalways first",
             float(row(hp, policy="tapped_first", tapped=10)["spent_t1_t4"]), SERIES[1])]
    bar_chart("3_play_a.png", t3, bars[:2] + [(b[0], None, None) for b in bars[2:]], "Mana", 10, pct=False)
    bar_chart("3_play_b.png", t3, bars, "Mana", 10, pct=False)

    # 4. What changes the cost --------------------------------------------------
    names = [("0 ramp", "No ramp"), ("4 ramp", "4 ramp"), ("average 2.6", "Low curve (2.6)"),
             ("33 lands", "33 lands"), ("commander 4", "Our test deck"),
             ("38 lands", "38 lands"), ("commander 2", "2-mana commander"),
             ("commander 7", "7-mana commander"), ("average 3.8", "High curve (3.8)"),
             ("12 ramp", "12 ramp"), ("16 ramp", "16 ramp")]
    items = []
    for tag, lab in names:
        a, b = row(wc, tag=tag, tapped=0), row(wc, tag=tag, tapped=10)
        items.append((lab, (float(b["cmdr_on_time"]) - float(a["cmdr_on_time"])) * 100, tag == "commander 4"))
    items.sort(key=lambda it: it[1])
    for state in ("a", "b"):
        fig, ax = new_fig(left=0.3, right=0.95)
        for i, (lab, v, me) in enumerate(items):
            if state == "a" and not me:
                continue
            c = HIGHLIGHT if me else (SERIES[1] if v < -6.5 else SERIES[0])
            ax.barh(i, v, color=c, height=0.62)
            ax.text(v - 0.3, i, f"{v:.0f}", va="center", ha="right", color=TEXT, fontsize=22,
                    weight="bold")
        ax.axvline(0, color=TEXT2, lw=2)
        ax.set_yticks(range(len(items)),
                      [lab if (state == "b" or me) else "" for lab, _, me in items])
        ax.set_xlim(-18, 1)
        ax.set_ylim(-0.6, len(items) - 0.4)
        ax.grid(axis="y", visible=False)
        ax.set_xlabel("Games with your commander out on curve: change in percentage points")
        ax.set_title("What changes the cost of 10 tapped lands", loc="left")
        save(fig, f"4_what_changes_{state}.png",
             "Simulated, 40,000 games per deck. Unless noted: 36 lands, 8 ramp, 10 draw, average 3.2, "
             "4-mana commander. On curve = by the turn equal to its mana value.")


if __name__ == "__main__":
    main()
