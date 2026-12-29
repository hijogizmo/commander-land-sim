#!/usr/bin/env python3
"""
Draws bonus video 6's charts from data/*.csv, in the same dark style as the
main videos. Some charts are saved in build states (name_a.png, name_b.png)
so the edit can reveal them one step at a time.

    pip install matplotlib
    python3 make_charts.py              # writes charts/
    python3 make_charts.py --out DIR
"""
import argparse
import csv
import os

BG, TEXT, TEXT2, GRID = "#191919", "#efefef", "#9c9c9c", "#383838"
SERIES = ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b"]
HIGHLIGHT = "#f5b83f"
GREY = "#6b6b6b"
HERE = os.path.dirname(os.path.abspath(__file__))
NOTE = "Simulated, 40,000 games each. 36 lands, 8 ramp, 10 draw, 4-mana commander."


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
    with open(os.path.join(HERE, "data", name)) as fh:
        return {r["tag"]: r for r in csv.DictReader(fh)}


def f(r, k):
    return float(r[k])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "charts"))
    out = ap.parse_args().out
    os.makedirs(out, exist_ok=True)
    plt = setup_plt()
    CUT = SERIES[1]
    from matplotlib.ticker import FuncFormatter
    pct = FuncFormatter(lambda v, _: f"{v:.0f}%")

    def new_fig(left=0.09, right=0.80):
        fig, ax = plt.subplots(figsize=(16, 9), dpi=120)
        fig.subplots_adjust(left=left, right=right, top=0.86, bottom=0.16)
        return fig, ax

    def save(fig, name, note=NOTE):
        fig.text(0.02, 0.02, note, color=TEXT2, fontsize=15)
        fig.savefig(os.path.join(out, name))
        plt.close(fig)
        print("wrote", name)

    basics = {int(k): r for k, r in read("1_basics.csv").items()}
    swap = read("2_swap.csv")
    b36 = basics[36]
    TAP, BNC, TWO = SERIES[0], SERIES[2], HIGHLIGHT

    def label(ax, x, y, text, c, dy=0):
        ax.annotate(text, (x, y), xytext=(16, dy), textcoords="offset points", va="center",
                    color=c, fontsize=21, weight="bold", annotation_clip=False)

    def bars(ax, items, fmt, pad, width=0.6, size=30):
        for i, (_, v, c) in enumerate(items):
            ax.bar(i, v, color=c, width=width)
            ax.text(i, v + pad, fmt.format(v), ha="center", color=TEXT, fontsize=size, weight="bold")
        ax.set_xticks(range(len(items)), [i[0] for i in items])
        ax.grid(axis="x", visible=False)

    def worth(key, r, k):
        """How many basics one bounce land is worth: find the plain basics
        deck with the same number (between two land counts if needed)."""
        v, ns = f(r, key), sorted(basics)
        for a, b in zip(ns, ns[1:]):
            x, y = f(basics[a], key), f(basics[b], key)
            if (x - v) * (y - v) <= 0 and x != y:
                return 1 + (a + (v - x) / (y - x) - 36) / k
        raise ValueError("outside the basics decks")

    # 1. Land drops: between one land and two
    key, ks = "missed_t1_t6", [0, 2, 4, 6, 8]
    one = [f(b36, key)] * len(ks)
    two = [f(basics[36 + k], key) for k in ks]
    bnc = [f(b36, key)] + [f(swap[f"{k} bounce"], key) for k in ks[1:]]
    for stage in ("a", "b"):
        fig, ax = new_fig()
        ax.plot(ks, one, color=GREY, lw=3, ls="--")
        label(ax, 8, one[-1], "If each one\nwere 1 land", TEXT2)
        ax.plot(ks, two, color=TWO, lw=3, ls="--")
        label(ax, 8, two[-1], "If each one\nwere 2 lands", TWO, dy=-18)
        if stage == "b":
            ax.plot(ks, bnc, color=BNC, lw=5, marker="o", ms=11)
            label(ax, 8, bnc[-1], "Bounce lands", BNC, dy=14)
        ax.set_ylim(0.2, 0.7)
        ax.set_xticks(ks)
        ax.set_xlabel("Bounce lands in the deck (36 lands in total)")
        ax.set_ylabel("Missed land drops, turns 1-6")
        ax.set_title("One land, or two?", loc="left")
        save(fig, f"1_land_drops_{stage}.png")

    # 2. The answer in lands, by how long the game goes
    items = [(f"First {t} turns", worth(f"missed_t1_t{t}", swap["4 bounce"], 4), BNC)
             for t in (4, 6, 8, 10)]
    fig, ax = new_fig(right=0.86)
    bars(ax, items, "{:.1f}", 0.04)
    ax.set_xlim(-0.6, 3.6)
    ax.set_ylim(0, 2.3)
    ax.set_yticks([0, 1, 2])
    for y, lab, c in ((1, "One land", TEXT2), (2, "Two lands", TWO)):
        ax.axhline(y, color=c, lw=2, ls="--")
        label(ax, 3.6, y, lab, c)
    ax.set_ylabel("Worth in lands")
    ax.set_title("What one bounce land is worth", loc="left")
    save(fig, "2_worth.png", "Simulated, 40,000 games each. 4 bounce lands in 36 lands, matched to the "
         "all-basics deck that misses as many land drops.")

    # 3. Commander on turn 4
    ks = [0, 2, 4, 6, 8, 10]
    for stage in ("a", "b"):
        fig, ax = new_fig()
        ax.axhline(f(b36, "cmdr_by_t4") * 100, color=GREY, lw=3, ls="--")
        label(ax, 10, f(b36, "cmdr_by_t4") * 100, "36 basics\n94%", TEXT2)
        for name, lab, c, dy in (("tapped", "Tapped lands", TAP, 0), ("bounce", "Bounce lands", BNC, 0)):
            if name == "bounce" and stage == "a":
                continue
            v = [f(r, "cmdr_by_t4") * 100 for r in [b36] + [swap[f"{k} {name}"] for k in ks[1:]]]
            ax.plot(ks, v, color=c, lw=4, marker="o", ms=9)
            label(ax, 10, v[-1], f"{lab}\n{v[-1]:.0f}%", c, dy)
        ax.set_ylim(80, 100)
        ax.set_yticks(range(80, 101, 5))
        ax.yaxis.set_major_formatter(pct)
        ax.set_xticks(ks)
        ax.set_xlabel("How many of your 36 lands")
        ax.set_ylabel("Commander out by turn 4")
        ax.set_title("Your 4-mana commander on turn 4", loc="left")
        save(fig, f"3_commander_{stage}.png")

    # 4. By commander cost
    cm = read("7_commander.csv")
    pairs = [(c, cm[f"{c}-mana, 0 bounce"], cm[f"{c}-mana, 4 bounce"]) if c != 4
             else (4, b36, swap["4 bounce"]) for c in (3, 4, 5, 6, 7)]
    fig, ax = new_fig(right=0.97)
    for i, (c, p, q) in enumerate(pairs):
        for dx, r, col in ((-0.2, p, GREY), (0.2, q, BNC)):
            v = f(r, "cmdr_on_time") * 100
            ax.bar(i + dx, v, color=col, width=0.37,
                   label=None if i else ("36 basics" if col == GREY else "32 basics + 4 bounce lands"))
            ax.text(i + dx, v + 0.8, f"{v:.0f}%", ha="center", color=TEXT, fontsize=24, weight="bold")
    ax.set_xticks(range(5), [f"{p[0]} mana,\nturn {p[0]}" for p in pairs])
    ax.set_ylim(50, 112)
    ax.set_yticks(range(50, 101, 10))
    ax.yaxis.set_major_formatter(pct)
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper right", ncol=2, fontsize=21)
    ax.set_ylabel("Commander out on its own turn")
    ax.set_title("Big commanders like them", loc="left")
    save(fig, "4_commander_cost.png", NOTE.replace(", 4-mana commander", ""))

    # 5. The opening hand
    h = read("6_hands.csv")
    cols = [("2 basics", h["2 basic + 0 bounce"], TAP), ("1 basic +\n1 bounce", h["1 basic + 1 bounce"], BNC),
            ("3 basics", h["3 basic + 0 bounce"], GREY), ("Free\nmulligan", h["mulligan"], CUT)]

    def panels(cols, specs, title, name, note, shown=None, size=18, top=0.80):
        fig, axes = plt.subplots(1, len(specs), figsize=(16, 9), dpi=120)
        fig.subplots_adjust(left=0.06, right=0.98, top=top, bottom=0.2, wspace=0.28)
        n = shown or len(cols)
        for ax, (ttl, key, scale, fmt, lo, hi) in zip(axes, specs):
            bars(ax, [(c[0], f(c[1], key) * scale, c[2]) for c in cols[:n]], fmt, (hi - lo) * 0.012,
                 size=26)
            ax.set_xticks(range(len(cols)), [c[0] for c in cols], fontsize=size)
            ax.set_xlim(-0.6, len(cols) - 0.4)
            ax.set_ylim(lo, hi)
            ax.set_title(ttl, loc="left", fontsize=22)
        fig.suptitle(title, x=0.06, ha="left", fontsize=34, weight="bold", y=0.95)
        save(fig, name, note)
    specs = [("Missed land drops, turns 1-6", "missed_t1_t6", 1, "{:.2f}", 0, 1.2),
             ("Commander out by turn 4", "cmdr_by_t4", 100, "{:.0f}%", 0, 110)]
    note = NOTE.replace("36 lands", "36 lands, 4 of them bounce lands")
    for stage, n in (("a", 3), ("b", 4)):
        panels(cols, specs, "Is it a two-land hand?", f"5_hand_{stage}.png", note, n)

    # 6. When to play it
    pol = read("4_policy.csv")
    fig, ax = new_fig(right=0.97)
    bars(ax, [("As soon as\nyou can", f(pol["8 asap"], "cmdr_by_t4") * 100, CUT),
              ("Only when you have\nno other land", f(pol["8 last"], "cmdr_by_t4") * 100, TAP),
              ("On a turn it costs\nyou no mana", f(swap["8 bounce"], "cmdr_by_t4") * 100, BNC)],
         "{:.0f}%", 0.8)
    ax.set_ylim(50, 105)
    ax.set_yticks(range(50, 101, 10))
    ax.yaxis.set_major_formatter(pct)
    ax.set_ylabel("Commander out by turn 4")
    ax.set_title("When should you play it?", loc="left")
    save(fig, "6_when.png", NOTE.replace("36 lands", "36 lands, 8 of them bounce lands"))

    # 7. Cut lands for them
    cut = read("3_cut.csv")
    cols = [("36 basics", b36, GREY), ("29 basics\n+ 4 bounce", cut["33 with 4"], BNC),
            ("33 basics", basics[33], TAP)]
    specs = [("Missed drops, turns 1-6", "missed_t1_t6", 1, "{:.2f}", 0, 1),
             ("Mana on spells, turns 1-10", "spent_t1_t10", 1, "{:.1f}", 33, 37),
             ("Commander by turn 4", "cmdr_by_t4", 100, "{:.0f}%", 50, 105)]
    for stage, n in (("a", 2), ("b", 3)):
        panels(cols, specs, "Four bounce lands in, seven basics out", f"7_cut_{stage}.png",
               NOTE.replace("36 lands, ", ""), n, size=17)

    # 8. Someone destroys your best land
    k = read("5_land_killed.csv")
    fig, ax = new_fig(left=0.11, right=0.97)
    loss = [f(r, "spent_t1_t8") - f(k[t], "spent_t1_t8")
            for r, t in ((b36, "0 bounce, turn 5"), (swap["4 bounce"], "4 bounce, turn 5"))]
    bars(ax, [("36 basics", loss[0], GREY), ("32 basics + 4 bounce lands", loss[1], BNC)], "-{:.1f}", 0.05,
         width=0.5)
    ax.set_xlim(-0.7, 1.7)
    ax.set_ylim(0, 3.2)
    ax.set_ylabel("Mana on spells lost, turns 1-8")
    ax.set_title("Someone destroys your best land on turn 5", loc="left")
    save(fig, "8_land_destroyed.png")


if __name__ == "__main__":
    main()
