#!/usr/bin/env python3
"""
Draws the ramp episode charts from data/*.csv, in the same dark style as the
earlier videos. Some charts are saved in several build states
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
NOTE = ("Simulated, 40,000 games per deck. 99 cards: 36 lands, 3 draw spells, "
        "typical ramp mix. Free first mulligan, draw on turn 1.")


def r1(v):
    """Round half up to one decimal, so 16.15 shows as 16.2."""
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


def val(rows, key, **match):
    for r in rows:
        if all(r[k] == str(v) for k, v in match.items()):
            return float(r[key])
    raise KeyError(match)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "charts"))
    out = ap.parse_args().out
    os.makedirs(out, exist_ok=True)
    plt = setup_plt()

    def new_fig(left=0.09, right=0.86):
        fig, ax = plt.subplots(figsize=(16, 9), dpi=120)
        fig.subplots_adjust(left=left, right=right, top=0.86, bottom=0.16)
        return fig, ax

    def save(fig, name, note=NOTE):
        fig.text(0.02, 0.02, note, color=TEXT2, fontsize=15)
        fig.savefig(os.path.join(out, name))
        plt.close(fig)
        print("wrote", name)

    def bar_panels(name, title, labels, colors, panels, states, note=NOTE):
        """Side-by-side bar panels. panels: (title, values, fmt, ymax).
        states: list of (state, panels shown, bars shown in the last panel)."""
        for state, npan, nbar in states:
            fig, axes = plt.subplots(1, len(panels), figsize=(16, 9), dpi=120)
            fig.subplots_adjust(left=0.07, right=0.97, top=0.74, bottom=0.14, wspace=0.35)
            for i, (ax, (ptitle, vals, fmt, ymax)) in enumerate(zip(axes, panels)):
                ax.set_ylim(0, ymax)
                ax.set_xlim(-0.6, len(labels) - 0.4)
                ax.set_xticks(range(len(labels)), labels)
                ax.grid(axis="x", visible=False)
                ax.set_title(ptitle, fontsize=26, loc="center", pad=18)
                if fmt.endswith("%"):
                    ax.set_yticks(range(0, 101, 20))
                    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
                if i >= npan:
                    ax.set_visible(False)
                    continue
                for x, (v, c) in enumerate(zip(vals, colors)):
                    if i == npan - 1 and x >= nbar:
                        continue
                    ax.bar(x, v, color=c, width=0.65)
                    ax.text(x, v + ymax * 0.02, fmt.format(v), ha="center",
                            color=TEXT, fontsize=30, weight="bold")
            fig.suptitle(title, x=0.07, y=0.93, ha="left", fontsize=34, weight="bold", color=TEXT)
            save(fig, f"{name}_{state}.png", note)

    sweep = read("1_ramp_sweep.csv")
    ramp = [int(r["ramp"]) for r in sweep]

    # 0. What the opening hand holds --------------------------------------
    hand = read("6_opening_hand.csv")
    tags = ["no ramp in hand", "rock in hand", "sol ring in hand"]
    t3 = [100 * val(hand, "cmdr_by_t3", tag=t) for t in tags]
    sp = [r1(val(hand, "spent_t1_t6", tag=t)) for t in tags]
    bar_panels("0_opening_hand", "Ramp in your opening hand (4-mana commander)",
               ["No ramp", "2-mana rock", "Sol Ring"], [GREY, SERIES[0], HIGHLIGHT],
               [("Commander out\nby turn 3", [round(v) for v in t3], "{:.0f}%", 115),
                ("Mana spent on spells,\nturns 1-6", sp, "{:.1f}", 30)],
               [("a", 1, 2), ("b", 1, 3), ("c", 2, 3)],
               NOTE.replace("typical ramp mix", "10 ramp") + " Games sorted by the hand you kept.")

    # 1. Ramp makes you faster -------------------------------------------
    turn = [float(r["cmdr_turn"]) for r in sweep]
    for state in "ab":
        fig, ax = new_fig(left=0.09, right=0.95)
        ax.plot(ramp, turn, color=SERIES[0], lw=4, marker="o", ms=8)
        ax.set_xlim(-0.5, 24.5)
        ax.set_ylim(2.8, 4.8)
        ax.set_xticks(range(0, 25, 2))
        ax.set_xlabel("Ramp cards in the deck")
        ax.set_ylabel("Average turn the commander comes down")
        ax.set_title("More ramp, earlier commander (4-mana commander)", loc="left")
        pts = [(0, "T{:.1f}"), (10, "T{:.1f}"), (24, "T{:.1f}")] if state == "b" else [(0, "T{:.1f}")]
        for n, fmt in pts:
            ax.plot([n], [turn[n]], "o", ms=16, color=HIGHLIGHT)
            ax.annotate(fmt.format(r1(turn[n])), (n, turn[n]), xytext=(0, 26), textcoords="offset points",
                        ha="center", color=HIGHLIGHT, fontsize=28, weight="bold")
        save(fig, f"1_faster_{state}.png")

    # 2. ...but not bigger: lead over the no-ramp deck, turn by turn ------
    base = sweep[0]
    turns = list(range(1, 11))
    # a: 10 ramp up to turn 6, b: 10 ramp to turn 10, c: add 20 ramp.
    states = {"a": [(10, SERIES[0], 6)], "b": [(10, SERIES[0], 10)],
              "c": [(10, SERIES[0], 10), (20, SERIES[1], 10)]}
    for state, lines in states.items():
        fig, ax = new_fig(left=0.1, right=0.84)
        ax.axhline(0, color=TEXT2, lw=2)
        ax.text(1.0, 0.25, "No-ramp deck", color=TEXT2, fontsize=20)
        for n, c, last in lines:
            ts = turns[:last]
            d = [float(sweep[n][f"spent_t{t}"]) - float(base[f"spent_t{t}"]) for t in ts]
            ax.plot(ts, d, color=c, lw=4, marker="o", ms=9)
            ax.annotate(f"{n} ramp", (ts[-1], d[-1]), xytext=(14, 0), textcoords="offset points",
                        va="center", color=c, fontsize=24, weight="bold", annotation_clip=False)
        ax.set_xlim(0.7, 10.3)
        ax.set_ylim(-4.6, 2.2)
        ax.set_xticks(turns)
        ax.set_xlabel("Turn")
        ax.set_ylabel("Mana spent, ahead or behind")
        ax.set_title("Ahead in the middle turns, behind late", loc="left")
        save(fig, f"2_ahead_behind_{state}.png",
             NOTE.replace("Free first", "Ramp mana not counted. Free first"))

    # 3. Total mana spent by turn 8 ----------------------------------------
    sp8 = [float(r["spent_t1_t8"]) for r in sweep]
    best = max(sp8)
    fig, ax = new_fig(left=0.09, right=0.95)
    cols = [HIGHLIGHT if v >= best - 0.2 else (SERIES[0] if v >= best - 1.0 else GREY) for v in sp8]
    ax.bar(ramp, sp8, color=cols, width=0.7)
    ax.set_ylim(24, 28.8)
    ax.set_xlim(-0.6, 24.6)
    ax.set_xticks(range(0, 25, 2))
    ax.grid(axis="x", visible=False)
    ok = [n for n, v in zip(ramp, sp8) if v >= best - 0.2]
    ax.text((ok[0] + ok[-1]) / 2, best + 0.2, "Best", ha="center", color=HIGHLIGHT, fontsize=26, weight="bold")
    ax.set_xlabel("Ramp cards in the deck")
    ax.set_ylabel("Mana spent on spells, turns 1-8")
    ax.set_title("How much you get done by turn 8 (4-mana commander)", loc="left")
    save(fig, "3_turn8_sweep.png", NOTE.replace("Free first", "Ramp mana not counted. Free first"))

    # 4. By commander cost ---------------------------------------------------
    by = read("2_by_commander_cost.csv")
    costs = [3, 4, 5, 6, 7]
    cc = {3: SERIES[2], 4: SERIES[0], 5: SERIES[3], 6: SERIES[1], 7: SERIES[4]}
    for state, show in zip("ab", ((4,), costs)):
        fig, ax = new_fig(left=0.09, right=0.84)
        for c in show:
            xs = sorted({int(r["ramp"]) for r in by})
            ys = [val(by, "cmdr_turn", commander=c, ramp=n) for n in xs]
            ax.plot(xs, ys, color=cc[c], lw=4, marker="o", ms=8)
            ax.annotate(f"{c}-mana", (xs[-1], ys[-1]), xytext=(14, 0), textcoords="offset points",
                        va="center", color=cc[c], fontsize=24, weight="bold", annotation_clip=False)
        ax.set_xlim(-0.5, 24.5)
        ax.set_ylim(2, 9.5)
        ax.set_xticks(range(0, 25, 4))
        ax.set_xlabel("Ramp cards in the deck")
        ax.set_ylabel("Average turn the commander comes down")
        ax.set_title("Bigger commanders get more from each ramp card", loc="left")
        save(fig, f"4_by_commander_{state}.png")

    # 5. The rule: best ramp count by commander cost -------------------------
    costs = [2, 3, 4, 5, 6, 7]
    for state in "ab":
        fig, ax = new_fig(left=0.17, right=0.95)
        for y, c in enumerate(costs):
            rows = [r for r in by if r["commander"] == str(c)]
            m = max(float(r["spent_t1_t8"]) for r in rows)
            ok = sorted(int(r["ramp"]) for r in rows if float(r["spent_t1_t8"]) >= m - 0.2)
            ax.barh(y, ok[-1] - ok[0] + 1.2, left=ok[0] - 0.6, height=0.55, color=SERIES[0], alpha=0.85)
            if state == "b":
                ax.plot([2 * c], [y], "D", ms=20, color=HIGHLIGHT, zorder=5)
        ax.set_yticks(range(len(costs)), [f"{c}-mana" for c in costs])
        ax.set_xlim(-0.5, 24.5)
        ax.set_xticks(range(0, 25, 2))
        ax.grid(axis="y", visible=False)
        ax.set_xlabel("Ramp cards in the deck")
        ax.set_ylabel("Commander's mana value")
        ax.set_title("Best ramp count by commander cost", loc="left")
        if state == "b":
            ax.plot([], [], "D", ms=16, color=HIGHLIGHT, label="Twice the commander's mana value")
            ax.legend(loc="lower right", fontsize=22, labelcolor=TEXT)
        save(fig, f"5_rule_{state}.png",
             "Best: within 0.2 mana of the top, mana spent on spells turns 1-8. 40,000 games per deck, ramp in steps of 2, 36 lands.")

    # 6. Which kind of ramp ---------------------------------------------------
    kinds = read("3_ramp_kinds.csv")
    order = [("no ramp", "No ramp"), ("4 more lands", "4 more lands"),
             ("10 cultivate", "10 Cultivates"), ("10 rampant growth", "10 Rampant Growths"),
             ("10 rocks", "10 two-mana rocks"), ("10 dorks", "10 mana dorks")]
    for state, n in zip("abc", (2, 4, 6)):
        fig, axes = plt.subplots(1, 2, figsize=(16, 9), dpi=120)
        fig.subplots_adjust(left=0.24, right=0.97, top=0.76, bottom=0.14, wspace=0.12)
        names = [o[1] for o in order][::-1]
        for i, (ax, key, ptitle, fmt, xmax) in enumerate(zip(
                axes, ("cmdr_turn", "spent_t1_t6"),
                ("Turn your 4-mana\ncommander comes down", "Mana spent on spells,\nturns 1-6"),
                ("T{:.1f}", "{:.1f}"), (5.2, 22))):
            for y, (tag, _) in enumerate(order[::-1]):
                if len(order) - 1 - y >= n:
                    continue
                v = val(kinds, key, tag=tag)
                c = GREY if tag in ("no ramp", "4 more lands") else SERIES[0]
                if tag in ("10 rocks", "10 dorks"):
                    c = HIGHLIGHT
                ax.barh(y, v, color=c, height=0.6)
                ax.text(v + xmax * 0.015, y, fmt.format(r1(v)), va="center", color=TEXT, fontsize=24, weight="bold")
            ax.set_yticks(range(len(order)), names if i == 0 else [""] * len(order))
            ax.set_xlim(0, xmax)
            ax.grid(axis="y", visible=False)
            ax.set_title(ptitle, fontsize=26, pad=18)
        fig.suptitle("Ten slots of each kind of ramp", x=0.03, y=0.94, ha="left",
                     fontsize=34, weight="bold", color=TEXT)
        save(fig, f"6_kinds_{state}.png", NOTE.replace("typical ramp mix", "ramp as labeled")
             + " Goldfish: no removal.")

    # 7. Cut a land for a rock? -------------------------------------------------
    cut = read("5_cut_lands_for.csv")
    lands = list(range(37, 29, -1))
    panels = [("Commander comes\ndown on turn", "cmdr_turn", (3.3, 3.9), "{:.2f}"),
              ("Mana spent on spells,\nturns 1-8", "spent_t1_t8", (26.5, 28.5), "{:.1f}"),
              ("Mulligans\nper game", "mulls", (0.3, 0.7), "{:.2f}")]
    lines = [("rock", "Cut a land for a rock", SERIES[0]), ("spell", "Cut a land for a spell", GREY)]
    for state, npan in zip("abc", (1, 2, 3)):
        fig, axes = plt.subplots(1, 3, figsize=(16, 9), dpi=120)
        fig.subplots_adjust(left=0.07, right=0.97, top=0.66, bottom=0.2, wspace=0.38)
        for i, (ax, (ptitle, key, ylim, fmt)) in enumerate(zip(axes, panels)):
            ax.set_title(ptitle, fontsize=24, pad=16)
            ax.set_xlim(37.4, 29.6)
            ax.set_ylim(*ylim)
            ax.set_xticks([37, 35, 33, 31])
            ax.set_xlabel("Lands in the deck", fontsize=20)
            if i >= npan:
                ax.set_visible(False)
                continue
            for tag, _, c in lines:
                ys = [val(cut, key, tag=tag, lands=l) for l in lands]
                ax.plot(lands, ys, color=c, lw=4, marker="o", ms=8)
        for tag, lab, c in lines:
            axes[0].plot([], [], color=c, lw=4, label=lab)
        fig.legend(loc="upper left", bbox_to_anchor=(0.06, 0.9), ncol=2, fontsize=22, labelcolor=TEXT)
        fig.suptitle("Can ramp replace lands?", x=0.07, y=0.95, ha="left", fontsize=34, weight="bold", color=TEXT)
        save(fig, f"7_cut_lands_{state}.png",
             NOTE.replace("36 lands", "starting from 37 lands and 8 ramp"))


if __name__ == "__main__":
    main()
