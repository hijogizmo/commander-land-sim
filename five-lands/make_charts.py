#!/usr/bin/env python3
"""
Draws the five lands episode charts from data/*.csv, in the same dark style
as the earlier videos. Some charts are saved in several build states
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
NOTE = ("Simulated, 40,000 games each way. Deck: 36 lands, 8 ramp, 10 draw, "
        "average mana value 3.2, 4-mana commander. Draw on turn 1.")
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


def d8(r):
    """Keep minus mulligan: mana spent on spells, turns 1-8."""
    return float(r["keep_spent_t1_t8"]) - float(r["mull_spent_t1_t8"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "charts"))
    out = ap.parse_args().out
    os.makedirs(out, exist_ok=True)
    plt = setup_plt()

    def new_fig(left=0.1, right=0.84, bottom=0.16):
        fig, ax = plt.subplots(figsize=(16, 9), dpi=120)
        fig.subplots_adjust(left=left, right=right, top=0.86, bottom=bottom)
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

    def hbars(name, title, items, xlim, show=None, note=NOTE, xlabel=None):
        """items: (label, value, highlight). show: labels drawn in this state
        (None = all)."""
        fig, ax = new_fig(left=0.3, right=0.95, bottom=0.2)
        for i, (lab, v, me) in enumerate(items):
            if show is not None and lab not in show:
                continue
            c = HIGHLIGHT if me else (SERIES[0] if v > 0 else SERIES[1])
            ax.barh(i, v, color=c, height=0.62)
            off = 0.12 if v >= 0 else -0.12
            ax.text(v + off, i, fmt(v), va="center", ha="left" if v >= 0 else "right",
                    color=TEXT, fontsize=22, weight="bold")
        ax.axvline(0, color=TEXT2, lw=2)
        ax.set_yticks(range(len(items)),
                      [lab if (show is None or lab in show) else "" for lab, _, _ in items])
        ax.set_xlim(*xlim)
        ax.set_ylim(-0.6, len(items) - 0.4)
        ax.invert_yaxis()
        ax.grid(axis="y", visible=False)
        ax.set_xlabel(xlabel or "Keep minus mulligan: mana on spells, turns 1-8")
        tr = ax.get_xaxis_transform()
        ax.text(xlim[1], -0.1, "Keep  \u2192", ha="right", va="top", color=SERIES[0],
                fontsize=20, weight="bold", transform=tr)
        ax.text(xlim[0], -0.1, "\u2190  Mulligan", ha="left", va="top", color=SERIES[1],
                fontsize=20, weight="bold", transform=tr)
        ax.set_title(title, loc="left")
        save(fig, name, note)

    th = read("1_the_hand.csv")
    lc = read("2_land_count.csv")
    wc = read("3_what_cards.csv")
    cm = read("5_commander.csv")
    dk = read("6_deck.csv")
    free, used = row(th, tag="5 lands"), row(th, tag="5 lands, free used")

    # 1. Why people keep it: commander on time ---------------------------------
    t1 = "Five-land hand: commander out by turn 4"
    bars = [("Keep", float(free["keep_cmdr_by_t4"]), HIGHLIGHT),
            ("Free mulligan", float(free["mull_cmdr_by_t4"]), SERIES[0])]
    bar_chart("1_on_time.png", t1, bars, "Games, %", 115)

    # 2. The catch: empty hand -------------------------------------------------
    t2 = "No spells left in hand at the end of turn 8"
    bars = [("Keep", float(free["keep_empty_t8"]), HIGHLIGHT),
            ("Free mulligan", float(free["mull_empty_t8"]), SERIES[0])]
    bar_chart("2_empty_hand.png", t2, bars, "Games, %", 80)

    # 3. Turn by turn: keep minus mulligan -------------------------------------
    for state in ("a", "b"):
        fig, ax = new_fig()
        ax.axhline(0, color=TEXT2, lw=2)
        ax.text(1, 0.12, "Same as mulliganing", color=TEXT2, fontsize=20, va="bottom")
        lines = [(free, "Free mulligan", HIGHLIGHT)]
        if state == "b":
            lines.append((used, "Free one used\n(down to 6)", SERIES[2]))
        for r, lab, c in lines:
            d = [float(r[f"gap_t{t}"]) for t in TURNS]
            ax.plot(TURNS, d, color=c, lw=4, marker="o", ms=9)
            ax.annotate(f"{lab}\n{fmt(d[-1])}", (TURNS[-1], d[-1]), xytext=(14, 0),
                        textcoords="offset points", va="center", color=c, fontsize=22,
                        weight="bold", annotation_clip=False)
        ax.set_xlim(0.7, 12.3)
        ax.set_ylim(-4, 2)
        ax.set_xticks(TURNS)
        ax.set_xlabel("Turn")
        ax.set_ylabel("Keeping: mana spent on spells,\nahead (+) or behind (−)")
        ax.set_title("Keep the five-lander, or mulligan?", loc="left")
        save(fig, f"3_turn_by_turn_{state}.png")

    # 4. Lands in hand 2-6, free and used --------------------------------------
    for state in ("a", "b"):
        fig, ax = new_fig(left=0.1, right=0.97)
        xs = range(5)
        w = 0.38
        for j, (u, lab, c) in enumerate(((False, "Free mulligan left", SERIES[1]),
                                          (True, "Free one used", SERIES[2]))):
            if state == "a" and u:
                continue
            for i, n in enumerate((2, 3, 4, 5, 6)):
                r = row(lc, tag=f"{n} lands" + (", free used" if u else ""))
                v = d8(r)
                x = i + (j - 0.5) * w
                cc = HIGHLIGHT if n == 5 and not u else c
                ax.bar(x, v, width=w * 0.92, color=cc)
                ax.text(x, v + (0.12 if v >= 0 else -0.12), fmt(v), ha="center",
                        va="bottom" if v >= 0 else "top", color=TEXT, fontsize=20, weight="bold")
            ax.bar(0, 0, color=c, label=lab)
        ax.axhline(0, color=TEXT2, lw=2)
        ax.set_xticks(list(xs), [f"{n} lands" for n in (2, 3, 4, 5, 6)])
        ax.set_ylim(-4, 4.5)
        ax.grid(axis="x", visible=False)
        ax.set_ylabel("Keep minus mulligan:\nmana on spells, turns 1-8")
        ax.legend(loc="upper right", fontsize=20)
        ax.set_title("Lands in your opening seven", loc="left")
        save(fig, f"4_land_count_{state}.png",
             "Simulated, 40,000 games each way. The other cards are random cards from the deck. "
             "Deck: 36 lands, 8 ramp, 10 draw, average 3.2, 4-mana commander.")

    # 5. What the two other cards are -------------------------------------------
    names = [("2 3", "2-drop + 3-drop"), ("rock draw2", "Mana rock + draw two"),
             ("draw2 draw2", "Two draw-twos"), ("draw3 5", "Draw three + 5-drop"),
             ("4 5", "4-drop + 5-drop"), ("engine 4", "Draw engine + 4-drop"),
             ("5 6", "5-drop + 6-drop"), ("6 7", "6-drop + 7-drop")]
    items = [(lab, d8(row(wc, tag=tag)), tag == "2 3") for tag, lab in names]
    items.sort(key=lambda it: it[1])
    hbars("5_what_cards_a.png", "Five lands plus...", items, (-3, 3),
          show={"2-drop + 3-drop"})
    hbars("5_what_cards_b.png", "Five lands plus...", items, (-3, 3))

    # 6. Your deck -----------------------------------------------------------------
    deck_items = [
        ("Low curve (2.6)", d8(row(dk, tag="avg 2.6")), False),
        ("40 lands", d8(row(dk, tag="40 deck lands")), False),
        ("38 lands", d8(row(dk, tag="38 deck lands")), False),
        ("2-mana commander", d8(row(cm, tag="commander 2")), False),
        ("Our test deck", d8(free), True),
        ("7-mana commander", d8(row(cm, tag="commander 7")), False),
        ("33 lands", d8(row(dk, tag="33 deck lands")), False),
        ("High curve (3.8)", d8(row(dk, tag="avg 3.8")), False),
        ("Very high curve (4.2)", d8(row(dk, tag="avg 4.2")), False)]
    deck_items.sort(key=lambda it: it[1])
    hbars("6_your_deck_a.png", "Five lands, free mulligan left: your deck", deck_items, (-3, 3),
          show={"Our test deck"},
          note="Simulated, 40,000 games each way. Unless noted: 36 lands, 8 ramp, 10 draw, "
               "average 3.2, 4-mana commander. Hand: 5 lands + 2 random cards.")
    hbars("6_your_deck_b.png", "Five lands, free mulligan left: your deck", deck_items, (-3, 3),
          note="Simulated, 40,000 games each way. Unless noted: 36 lands, 8 ramp, 10 draw, "
               "average 3.2, 4-mana commander. Hand: 5 lands + 2 random cards.")


if __name__ == "__main__":
    main()
