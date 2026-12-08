#!/usr/bin/env python3
"""
Draws the two-land hand charts from data/*.csv, in the same dark style as
the land-count video. Some charts are saved in several build states
(name_a.png, name_b.png, ...) so the edit can reveal them one step at a time.

    pip install matplotlib
    python3 make_charts.py              # writes charts/
    python3 make_charts.py --out DIR
"""
import argparse
import csv
import os
from math import comb

BG, TEXT, TEXT2, GRID = "#191919", "#efefef", "#9c9c9c", "#383838"
SERIES = ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b"]
HIGHLIGHT = "#f5b83f"
KEEP, MULL = SERIES[0], SERIES[1]
HERE = os.path.dirname(os.path.abspath(__file__))
NOTE = ("Simulated, 40,000 games per test. 99-card library: 36 lands, 6 rocks, "
        "3 draw spells. Free first mulligan, draw on turn 1.")


def r1(v):
    """Round half up to one decimal, so 16.15 shows as 16.2 (as the voiceover says)."""
    import math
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


def pick(rows, choice, **match):
    for r in rows:
        if r["choice"] == choice and all(r[k] == str(v) for k, v in match.items()):
            return r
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

    # 0. How often an opening seven has k lands (exact, hypergeometric) -----
    dist = [100 * comb(36, k) * comb(63, 7 - k) / comb(99, 7) for k in range(8)]
    fig, ax = new_fig()
    cols = [HIGHLIGHT if k == 2 else KEEP for k in range(8)]
    ax.bar(range(8), dist, color=cols, width=0.7)
    for k, v in enumerate(dist):
        ax.text(k, v + 0.8, "<1%" if v < 1 else f"{v:.0f}%", ha="center", color=TEXT, fontsize=22)
    ax.text(2, dist[2] + 4.5, "1 in 3 hands", ha="center", color=HIGHLIGHT, fontsize=26, weight="bold")
    ax.set_ylim(0, 40)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.set_xticks(range(8))
    ax.grid(axis="x", visible=False)
    ax.set_xlabel("Lands in your opening seven")
    ax.set_title("How many lands your opening seven has", loc="left")
    save(fig, "0_hand_lands.png", "Exact odds for a 99-card library with 36 lands.")

    # 1. Typical two-lander: keep vs free mulligan, three measures ----------
    rows = read("1_by_land_count.csv")
    k2, m2 = pick(rows, "keep", hand_lands=2), pick(rows, "mulligan", hand_lands=2)
    panels = [("Mana spent on spells,\nturns 1-6", "mana_spent_t1_t6", 1, "{:.1f}", 20),
              ("Spells seen\nby turn 6", "spells_seen_t6", 1, "{:.1f}", 12),
              ("Still on 2 lands or fewer\nat end of turn 4", "p_stuck_on_2_t4", 100, "{:.1f}%", 16)]
    # states: 0 = empty panel 1, a = panel 1 keep, b = panel 1 both, c = + panel 2, d = + panel 3
    for state, (npan, both1) in zip("0abcd", [(1, None), (1, False), (1, True), (2, True), (3, True)]):
        fig, axes = plt.subplots(1, 3, figsize=(16, 9), dpi=120)
        fig.subplots_adjust(left=0.06, right=0.97, top=0.74, bottom=0.14, wspace=0.35)
        for i, (ax, (title, key, mult, fmt, ymax)) in enumerate(zip(axes, panels)):
            ax.set_ylim(0, ymax)
            ax.set_xlim(-0.6, 1.6)
            ax.set_xticks([0, 1], ["Keep", "Mulligan"])
            ax.grid(axis="x", visible=False)
            ax.set_title(title, fontsize=26, loc="center", pad=18)
            if i == 2:
                ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
            if i >= npan:
                ax.set_visible(False)
                continue
            vals = [float(k2[key]) * mult, float(m2[key]) * mult]
            show = [both1 is not None, bool(both1) or i > 0]
            for x, (v, c, s) in enumerate(zip(vals, (KEEP, MULL), show)):
                if s:
                    ax.bar(x, v, color=c, width=0.65)
                    ax.text(x, v + ymax * 0.02, fmt.format(r1(v)), ha="center", color=TEXT, fontsize=30, weight="bold")
        fig.suptitle("A typical two-lander, first seven: keep or take the free mulligan?",
                     x=0.06, y=0.93, ha="left", fontsize=34, weight="bold", color=TEXT)
        save(fig, f"1_keep_vs_mull_{state}.png")

    # 2. Two-landers by what else is in the hand ---------------------------
    rows = read("3_two_land_contents.csv")
    cases = [("Big spells only (no rock, no draw)", dict(rocks=0, draw=0, cheap=0)),
             ("Two cheap spells, no rock, no draw", dict(rocks=0, draw=0, cheap=2)),
             ("Plus a mana rock", dict(rocks=1, draw=0, cheap=0)),
             ("Plus a cheap draw spell", dict(rocks=0, draw=1, cheap=0)),
             ("Plus a rock and a draw spell", dict(rocks=1, draw=1, cheap=0))]
    mull = float(pick(rows, "mulligan", rocks=0, draw=0, cheap=0)["mana_spent_t1_t6"])
    fig, ax = new_fig(left=0.33, right=0.95)
    names = [c[0] for c in cases][::-1]
    vals = [float(pick(rows, "keep", **c[1])["mana_spent_t1_t6"]) for c in cases][::-1]
    cols = [SERIES[2] if v > mull else "#6b6b6b" for v in vals]
    ax.barh(names, vals, color=cols, height=0.6)
    for y, v in enumerate(vals):
        ax.text(max(v, mull) + 0.35, y, f"{r1(v):.1f}  {'KEEP' if v > mull else 'MULLIGAN'}", va="center",
                color=SERIES[2] if v > mull else TEXT2, fontsize=22, weight="bold")
    ax.axvline(mull, color=MULL, lw=4, ls=(0, (6, 4)))
    ax.text(mull, len(cases) - 0.35, f"Mulligan: {mull:.1f}", color=MULL, fontsize=22, ha="center", weight="bold")
    ax.set_xlim(0, 22)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Mana spent on spells, turns 1-6, if you keep")
    ax.set_title("Two lands plus...", loc="left")
    save(fig, "2_two_land_contents.png")

    # 3. Keep by lands in hand, against both mulligans ---------------------
    first = read("1_by_land_count.csv")
    second = read("2_by_land_count_second_hand.csv")
    keep = [float(pick(second, "keep", hand_lands=k)["mana_spent_t1_t6"]) for k in range(8)]
    m1 = sum(float(pick(first, "mulligan", hand_lands=k)["mana_spent_t1_t6"]) for k in range(8)) / 8
    m6 = sum(float(pick(second, "mulligan", hand_lands=k)["mana_spent_t1_t6"]) for k in range(8)) / 8
    for state in "abcd":
        fig, ax = new_fig(left=0.08, right=0.76)
        edge = [None] * 8
        if state in "cd":
            edge[2] = HIGHLIGHT
        if state == "d":
            edge[1] = "#ee5c54"
        for k, v in enumerate(keep):
            ax.bar(k, v, color=KEEP, width=0.7, edgecolor=edge[k] or KEEP, linewidth=5 if edge[k] else 0)
            ax.text(k, v + 0.35, f"{r1(v):.1f}", ha="center", color=TEXT, fontsize=22)
        a1 = 0.35 if state != "a" else 1
        ax.axhline(m1, color=MULL, lw=4, ls=(0, (6, 4)), alpha=a1)
        ax.annotate(f"Free mulligan  {r1(m1):.1f}", (7.45, m1), xytext=(12, 16), textcoords="offset points",
                    va="center", color=MULL, fontsize=22, alpha=a1, annotation_clip=False)
        if state != "a":
            ax.axhline(m6, color=SERIES[3], lw=4)
            ax.annotate(f"Mulligan to six  {r1(m6):.1f}", (7.45, m6), xytext=(12, -18), textcoords="offset points",
                        va="center", color=SERIES[3], fontsize=22, annotation_clip=False)
        ax.set_xlim(-0.6, 7.45)
        ax.set_ylim(0, 20)
        ax.set_xticks(range(8))
        ax.grid(axis="x", visible=False)
        ax.set_xlabel("Lands in the seven you're looking at")
        ax.set_ylabel("Mana spent on spells, turns 1-6")
        ax.set_title("Keep this hand, or mulligan?", loc="left")
        save(fig, f"3_by_land_count_{state}.png")

    # 4. Typical two-lander by lands in the deck --------------------------
    rows = read("4_two_land_by_deck_lands.csv")
    lands = sorted({int(r["deck_lands"]) for r in rows})
    kv = [float(pick(rows, "keep", deck_lands=l)["mana_spent_t1_t6"]) for l in lands]
    mv = [float(pick(rows, "mulligan", deck_lands=l)["mana_spent_t1_t6"]) for l in lands]
    for state in "ab":
        fig, ax = new_fig()
        if state == "b":
            ax.axvspan(lands[0] - 0.3, 37.5, color=MULL, alpha=0.10, lw=0)
            ax.axvspan(37.5, lands[-1] + 0.3, color=KEEP, alpha=0.13, lw=0)
            ax.text(34.6, 16.95, "Mulligan edges it", ha="center", color=MULL, fontsize=24, weight="bold")
            ax.text(39.5, 16.95, "Keep wins", ha="center", color=KEEP, fontsize=24, weight="bold")
        for ys, c, lab in ((kv, KEEP, "Keep"), (mv, MULL, "Mulligan")):
            ax.plot(lands, ys, color=c, lw=3, marker="o", ms=9)
            ax.annotate(lab, (lands[-1], ys[-1]), xytext=(14, 0), textcoords="offset points",
                        va="center", color=TEXT, fontsize=22)
        ax.set_xlim(lands[0] - 0.3, lands[-1] + 0.3)
        ax.set_ylim(15.2, 17.1)
        ax.set_xticks(lands)
        ax.set_xlabel("Lands in the deck (plus 6 rocks, 3 draw spells)")
        ax.set_ylabel("Mana spent on spells, turns 1-6")
        ax.set_title("A typical two-lander: keep vs free mulligan, by deck", loc="left")
        save(fig, f"4_deck_lands_{state}.png")

    # 5. Four keep rules over whole games, 36 lands -----------------------
    rows = [r for r in read("5_keep_rules.csv") if r["deck_lands"] == "36"]
    order = [("pilot1", "Last video: 2 lands only with a rock"),
             ("keep2", "Keep every two-lander"),
             ("keep2help", "2 lands + rock, draw or 2 cheap spells"),
             ("keep2rockdraw", "2 lands + rock or draw spell")]
    vals = {r["rule"]: float(r["mana_spent_t1_t6"]) for r in rows}
    for n in range(0, 5):
        fig, ax = new_fig(left=0.37, right=0.95)
        names = [o[1] for o in order][::-1]
        for y, (rule, _) in enumerate(order[::-1]):
            i = 3 - y
            if i < n:
                v = vals[rule]
                c = HIGHLIGHT if rule == "keep2rockdraw" else KEEP
                ax.barh(y, v, color=c, height=0.6)
                ax.text(v + 0.2, y, f"{v:.2f}", va="center", color=TEXT, fontsize=24, weight="bold")
        ax.set_yticks(range(4), names)
        ax.set_xlim(0, 20)
        ax.grid(axis="y", visible=False)
        ax.set_xlabel("Mana spent on spells, turns 1-6 (whole games)")
        ax.set_title("Four keep rules, 80,000 games each", loc="left")
        save(fig, f"5_keep_rules_{'0abcd'[n]}.png",
             NOTE.replace("40,000 games per test", "80,000 games per rule"))


if __name__ == "__main__":
    main()
