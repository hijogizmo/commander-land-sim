#!/usr/bin/env python3
"""
Draws the slow hand episode charts from data/*.csv, in the same dark style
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
        "4-mana commander. Draw on turn 1.")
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

    def lead_chart(name, title, lines, ylim, base_label, marks=(), note=NOTE):
        """lines: (gap per turn, label, color, last turn shown)."""
        fig, ax = new_fig()
        ax.axhline(0, color=TEXT2, lw=2)
        span = ylim[1] - ylim[0]
        ax.text(0.8, span * 0.02, base_label, color=TEXT2, fontsize=20, va="bottom")
        for d, lab, c, last in lines:
            ts, ys = TURNS[:last], d[:last]
            ax.plot(ts, ys, color=c, lw=4, marker="o", ms=9)
            ax.annotate(lab, (ts[-1], ys[-1]), xytext=(14, 0), textcoords="offset points",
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
    slow = row(h, tag="slow, free mulligan")
    used = row(h, tag="slow, free mulligan used")
    norm = row(h, tag="normal 3-lander")

    # 0. How often the hand does nothing on turns 2 and 3 -------------------
    bars = [("Keep the slow hand", float(slow["keep_idle_t2_t3"]), HIGHLIGHT),
            ("Take the mulligan", float(slow["mull_idle_t2_t3"]), SERIES[0]),
            ("Keep a normal\n3-land hand", float(norm["keep_idle_t2_t3"]), GREY)]
    for state, k in zip("ab", (1, 3)):
        fig, ax = new_fig(left=0.08, right=0.97)
        for i, (lab, v, c) in enumerate(bars[:k]):
            ax.bar(i, v * 100, color=c, width=0.6)
            ax.text(i, v * 100 + 0.6, f"{v * 100:.0f}%", ha="center", color=TEXT, fontsize=30, weight="bold")
        ax.set_xticks(range(3), [b[0] for b in bars])
        ax.set_xlim(-0.6, 2.6)
        ax.set_ylim(0, 25)
        ax.grid(axis="x", visible=False)
        ax.set_ylabel("Games, %")
        ax.set_title("Games where you cast nothing at all on turns 2 and 3", loc="left")
        save(fig, f"0_nothing_{state}.png")

    # 1. Keep vs the free mulligan, turn by turn ------------------------------
    g = gap(slow)
    t1 = "Keep the slow hand, or take the free mulligan?"
    lead_chart("1_free_a.png", t1, [(g, "", HIGHLIGHT, 6)], (-3.6, 7), "Take the mulligan",
               marks=[(6, g[5], fmt(g[5]))])
    lead_chart("1_free_b.png", t1, [(g, "Keep", HIGHLIGHT, 12)], (-3.6, 7), "Take the mulligan",
               marks=[(6, g[5], fmt(g[5])), (8, g[7], fmt(g[7])), (10, g[9], fmt(g[9]))])

    # 2. When the mulligan costs a card --------------------------------------
    u = gap(used)
    t2 = "Free mulligan already used: shipping it means six cards"
    lead_chart("2_used_a.png", t2, [(g, "Free\nmulligan", GREY, 12)], (-3.6, 7), "Take the mulligan")
    lead_chart("2_used_b.png", t2, [(g, "Free\nmulligan", GREY, 12), (u, "Mulligan\nto six", SERIES[2], 12)],
               (-3.6, 7), "Take the mulligan", marks=[(8, u[7], fmt(u[7]))])

    # 3. What changes the answer: mana ahead or behind by turn 8 -------------
    cm = read("3_commander.csv")
    lc = read("5_land_count.csv")
    da = read("4_deck_avg.csv")
    items = [
        ("2 lands, four 4+ cards", row(lc, tag="2 lands", free_used=0)),
        ("Deck averages 3.8", row(da, tag="avg 3.8", free_used=0)),
        ("The slow hand", slow),
        ("Deck averages 3.0", row(da, tag="avg 3.0", free_used=0)),
        ("Commander costs 3", row(cm, tag="commander 3", free_used=0)),
        ("4 lands, three 4+ cards", row(lc, tag="4 lands", free_used=0)),
        ("Free mulligan used", used),
    ]
    # a: the slow hand alone, b: every case.
    for state, shown in (("a", [items[2]]), ("b", items)):
        fig, ax = new_fig(left=0.3, right=0.95)
        for i, (lab, r) in enumerate(shown):
            v = float(r["gap_t8"])
            c = HIGHLIGHT if lab == "The slow hand" else (SERIES[2] if v > 0.25 else SERIES[1] if v < -0.25 else GREY)
            ax.barh(i, v, color=c, height=0.62)
            ax.text(v + (0.12 if v >= 0 else -0.12), i, fmt(v), va="center",
                    ha="left" if v >= 0 else "right", color=TEXT, fontsize=24, weight="bold")
        ax.axvline(0, color=TEXT2, lw=2)
        ax.set_yticks(range(len(shown)), [s[0] for s in shown])
        ax.set_ylim(-0.6, len(items) - 0.4)
        ax.set_xlim(-5.5, 3)
        ax.grid(axis="y", visible=False)
        ax.text(-5.3, len(items) - 0.75, "Ship it", color=SERIES[1], fontsize=26, weight="bold")
        ax.text(2.8, len(items) - 0.75, "Keep it", color=SERIES[2], fontsize=26, weight="bold", ha="right")
        ax.set_xlabel("Mana spent on spells by turn 8, keep minus mulligan")
        ax.set_title("What changes the answer", loc="left")
        save(fig, f"3_flip_{state}.png",
             "Simulated, 40,000 games each way. Unless noted: 3 lands + four cards costing 4 or more, "
             "free mulligan, 36-land deck averaging 3.2, 4-mana commander.")

    # 4. Deck's average mana value -------------------------------------------
    for state, which in zip("ab", ((0,), (0, 1))):
        fig, ax = new_fig(right=0.8)
        ax.axhline(0, color=TEXT2, lw=2)
        for fu, lab, c in ((0, "Free\nmulligan", HIGHLIGHT), (1, "Free one\nused", SERIES[2])):
            if fu not in which:
                continue
            rs = [r for r in da if r["free_used"] == str(fu)]
            xs = [float(r["deck_avg"]) for r in rs]
            ys = [float(r["gap_t8"]) for r in rs]
            ax.plot(xs, ys, color=c, lw=4, marker="o", ms=8)
            ax.annotate(lab, (xs[-1], ys[-1]), xytext=(14, 0), textcoords="offset points",
                        va="center", color=c, fontsize=24, weight="bold", annotation_clip=False)
        ax.text(2.55, 0.15, "Keep it", color=SERIES[2], fontsize=22, weight="bold", va="bottom")
        ax.text(2.55, -0.15, "Ship it", color=SERIES[1], fontsize=22, weight="bold", va="top")
        ax.set_xlim(2.5, 4.5)
        ax.set_ylim(-3.5, 4.5)
        ax.set_xticks([a / 10 for a in range(26, 46, 2)])
        ax.set_xlabel("Deck's average mana value (not counting lands)")
        ax.set_ylabel("Keep minus mulligan, mana by turn 8")
        ax.set_title("The higher your curve, the easier the ship", loc="left")
        save(fig, f"4_curve_{state}.png")


if __name__ == "__main__":
    main()
