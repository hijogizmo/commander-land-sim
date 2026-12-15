#!/usr/bin/env python3
"""
Draws the missing color episode charts from data/*.csv, in the same dark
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
HERE = os.path.dirname(os.path.abspath(__file__))
DECK = ("Green-blue deck: 36 lands (6 make both), 8 ramp, 10 draw, avg 3.2, "
        "4-mana commander.")
NOTE = "Simulated, 40,000 games each way. " + DECK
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
        fig.text(0.02, 0.02, note, color=TEXT2, fontsize=15 if len(note) < 150 else 13)
        fig.savefig(os.path.join(out, name))
        plt.close(fig)
        print("wrote", name)

    def bar_chart(name, title, bars, ylabel, ymax, note=NOTE):
        fig, ax = new_fig(left=0.08, right=0.97)
        for i, (lab, v, c) in enumerate(bars):
            h = v * 100
            ax.bar(i, h, color=c, width=0.6)
            ax.text(i, h + ymax * 0.02, f"{h:.0f}%", ha="center", color=TEXT, fontsize=30,
                    weight="bold")
        ax.set_xticks(range(len(bars)), [b[0] for b in bars])
        ax.set_xlim(-0.6, len(bars) - 0.4)
        ax.set_ylim(0, ymax)
        ax.grid(axis="x", visible=False)
        ax.set_ylabel(ylabel)
        ax.set_title(title, loc="left")
        save(fig, name, note)

    def hbars(name, title, items, xlim, show=None, note=NOTE):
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
        ax.set_xlabel("Keep minus mulligan: mana on spells, turns 1-8")
        tr = ax.get_xaxis_transform()
        ax.text(xlim[1], -0.1, "Keep  →", ha="right", va="top", color=SERIES[0],
                fontsize=20, weight="bold", transform=tr)
        ax.text(xlim[0], -0.1, "←  Mulligan", ha="left", va="top", color=SERIES[1],
                fontsize=20, weight="bold", transform=tr)
        ax.set_title(title, loc="left")
        save(fig, name, note)

    th = read("1_the_hand.csv")
    lc = read("2_land_count.csv")
    ca = read("3_castable.csv")
    fx = read("4_fixers.csv")
    du = read("5_duals.csv")
    sp = read("6_splash.csv")
    free, used = row(th, tag="3 Forest"), row(th, tag="3 Forest, free used")
    normal = row(th, tag="2 Forest 1 Island")

    # 1. How long until blue shows up -------------------------------------------
    fig, ax = new_fig(left=0.1, right=0.97)
    ts = [1, 2, 3, 4, 5, 6, 8]
    keep = [float(free[f"keep_colors_by_t{t}"]) * 100 for t in ts]
    ax.bar(range(len(ts)), keep, color=HIGHLIGHT, width=0.6)
    for i, v in enumerate(keep):
        ax.text(i, v + 2, f"{v:.0f}%", ha="center", color=TEXT, fontsize=28, weight="bold")
    ax.set_xticks(range(len(ts)), [f"Turn {t}" for t in ts])
    ax.set_ylim(0, 112)
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("Games, %")
    ax.set_title("Three Forests: blue mana on the table by...", loc="left")
    save(fig, "1_find_blue.png",
         "Simulated, 40,000 games. 3 Forests + 4 random cards (no rocks or land search). " + DECK)

    # 2. Commander on time ---------------------------------------------------------
    bars = [("Keep 3 Forests", float(free["keep_cmdr_by_t4"]), HIGHLIGHT),
            ("Free mulligan", float(free["mull_cmdr_by_t4"]), SERIES[0]),
            ("2 Forests + Island", float(normal["keep_cmdr_by_t4"]), SERIES[2])]
    bar_chart("2_commander_t4.png", "Commander (needs green and blue) out by turn 4", bars,
              "Games, %", 115)

    # 3. Turn by turn: keep minus mulligan -------------------------------------------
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
        ax.set_ylim(-3, 4)
        ax.set_xticks(TURNS)
        ax.set_xlabel("Turn")
        ax.set_ylabel("Keeping: mana spent on spells,\nahead (+) or behind (−)")
        ax.set_title("Keep three Forests, or mulligan?", loc="left")
        save(fig, f"3_turn_by_turn_{state}.png")

    # 4. Lands in hand 2-5, all Forests, free and used ------------------------------
    for state in ("a", "b"):
        fig, ax = new_fig(left=0.1, right=0.97)
        w = 0.38
        ns = (2, 3, 4, 5)
        for j, (u, lab, c) in enumerate(((False, "Free mulligan left", SERIES[1]),
                                          (True, "Free one used", SERIES[2]))):
            if state == "a" and u:
                continue
            for i, n in enumerate(ns):
                v = d8(row(lc, tag=f"{n} Forest" + (", free used" if u else "")))
                x = i + (j - 0.5) * w
                cc = HIGHLIGHT if n == 3 and not u else c
                ax.bar(x, v, width=w * 0.92, color=cc)
                ax.text(x, v + (0.12 if v >= 0 else -0.12), fmt(v), ha="center",
                        va="bottom" if v >= 0 else "top", color=TEXT, fontsize=20, weight="bold")
            ax.bar(0, 0, color=c, label=lab)
        ax.axhline(0, color=TEXT2, lw=2)
        ax.set_xticks(range(len(ns)), [f"{n} Forests" for n in ns])
        ax.set_ylim(-4, 2.5)
        ax.grid(axis="x", visible=False)
        ax.set_ylabel("Keep minus mulligan:\nmana on spells, turns 1-8")
        ax.legend(loc="upper right", fontsize=20)
        ax.set_title("No blue source: how many lands?", loc="left")
        save(fig, f"4_land_count_{state}.png",
             "Simulated, 40,000 games each way. Other cards random, no rocks or land search. " + DECK)

    # 5. How many of the four cards you can cast ----------------------------------------
    for state, rows_ in (("a", (False,)), ("b", (False, True))):
        fig, ax = new_fig(left=0.1, right=0.97)
        w = 0.38
        for j, (u, lab, c) in enumerate(((False, "Free mulligan left", SERIES[1]),
                                          (True, "Free one used", SERIES[2]))):
            if u not in rows_:
                continue
            for k in range(5):
                v = d8(row(ca, tag=f"{k} castable" + (", free used" if u else "")))
                x = k + (j - 0.5) * w
                ax.bar(x, v, width=w * 0.92, color=c)
                ax.text(x, v + (0.12 if v >= 0 else -0.12), fmt(v), ha="center",
                        va="bottom" if v >= 0 else "top", color=TEXT, fontsize=20, weight="bold")
            ax.bar(0, 0, color=c, label=lab)
        ax.axhline(0, color=TEXT2, lw=2)
        ax.set_xticks(range(5), [f"{k} of 4" for k in range(5)])
        ax.set_xlabel("Cards in hand you can cast with Forests")
        ax.set_ylim(-4, 3)
        ax.grid(axis="x", visible=False)
        ax.set_ylabel("Keep minus mulligan:\nmana on spells, turns 1-8")
        ax.legend(loc="upper left", fontsize=20)
        ax.set_title("Three Forests: how much can you cast?", loc="left")
        save(fig, f"5_castable_{state}.png",
             "Simulated, 40,000 games each way. 3 Forests + 4 cards (no rocks or land search). " + DECK)

    # 6. A card that finds blue ---------------------------------------------------------
    items = [("4 random cards", d8(free), True),
             ("... one is Sol Ring", d8(row(fx, tag="Sol Ring")), False),
             ("... one is Cultivate", d8(row(fx, tag="Cultivate")), False),
             ("... one is Rampant Growth", d8(row(fx, tag="Rampant Growth")), False),
             ("... one is a Signet", d8(row(fx, tag="rock")), False)]
    hbars("6_fixers_a.png", "Three Forests plus...", items, (-3, 3), show={"4 random cards"})
    hbars("6_fixers_b.png", "Three Forests plus...", items, (-3, 3))

    # 7. Your deck ------------------------------------------------------------------------
    deck_items = [
        ("Missing your splash", d8(row(sp, tag="missing splash")), False),
        ("0 lands that make both", d8(row(du, tag="0 duals")), False),
        ("Our test deck (6)", d8(free), True),
        ("10 lands that make both", d8(row(du, tag="10 duals")), False),
        ("15 lands that make both", d8(row(du, tag="15 duals")), False),
        ("Missing your main color", d8(row(sp, tag="missing main")), False)]
    note = ("Simulated, 40,000 games each way. Free mulligan left. Hand: 3 lands of one color + "
            "4 random cards. Splash deck: two thirds green, one third blue.")
    hbars("7_your_deck_a.png", "Missing a color, free mulligan left: your deck", deck_items,
          (-3, 3), show={"Our test deck (6)"}, note=note)
    hbars("7_your_deck_b.png", "Missing a color, free mulligan left: your deck", deck_items,
          (-3, 3), note=note)


if __name__ == "__main__":
    main()
