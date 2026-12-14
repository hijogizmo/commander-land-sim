#!/usr/bin/env python3
"""
Draws bonus video 4's charts from data/*.csv, in the same dark style as the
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
NOTE = ("Simulated, 40,000 games each. 36 lands, 8 ramp, 10 draw, 4-mana commander. "
        "Fetches cracked right away for a basic. Free first mulligan, draw on turn 1.")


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
        return {r["tag"]: r for r in csv.DictReader(f)}


def f(r, k):
    return float(r[k])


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
    from matplotlib.ticker import FuncFormatter
    pct = FuncFormatter(lambda v, _: f"{v:.0f}%")

    def new_fig(left=0.09, right=0.84):
        fig, ax = plt.subplots(figsize=(16, 9), dpi=120)
        fig.subplots_adjust(left=left, right=right, top=0.86, bottom=0.16)
        return fig, ax

    def save(fig, name, note=NOTE):
        fig.text(0.02, 0.02, note, color=TEXT2, fontsize=15)
        fig.savefig(os.path.join(out, name))
        plt.close(fig)
        print("wrote", name)

    def label(ax, x, v, txt, color=TEXT, dy=0.02, ymax=1.0, size=32):
        ax.text(x, v + ymax * dy, txt, ha="center", color=color, fontsize=size, weight="bold")

    # 1. Your next draw after thinning (exact odds, turn 6, 36 lands)
    odds = read("6_next_draw_odds.csv")
    ks = [0, 1, 3, 10]
    labs = ["Nothing\nthinned", "1 land\nthinned", "3 lands\nthinned", "10 lands\nthinned"]
    vals = [f(odds[f"turn 6, {k} thinned"], "land_odds") * 100 for k in ks]
    note1 = ("Exact odds. 36 lands in 99 cards, your turn 6 draw, averaged over everything you "
             "could have drawn before it.")
    for stage, upto in (("a", 2), ("b", 4)):
        fig, ax = new_fig(left=0.08, right=0.97)
        for i in range(upto):
            c = GREY if i == 0 else (HIGHLIGHT if i == 1 else SERIES[0])
            ax.bar(i, vals[i], color=c, width=0.6)
            label(ax, i, vals[i], f"{vals[i]:.1f}%", ymax=50)
        ax.set_xticks(range(4), labs)
        ax.set_xlim(-0.6, 3.6)
        ax.set_ylim(0, 50)
        ax.yaxis.set_major_formatter(pct)
        ax.grid(axis="x", visible=False)
        ax.set_ylabel("Chance the draw is a land")
        ax.set_title("Your turn 6 draw: is it a land?", loc="left")
        save(fig, f"1_next_draw_{stage}.png", note1)

    # 2. Fetch sweep: extra spells drawn, turns 1-6 and 1-12
    rows = read("1_fetch_sweep.csv")
    ns = sorted(int(r["fetches"]) for r in rows.values())
    by = {int(r["fetches"]): r for r in rows.values()}
    for stage in ("a", "b"):
        fig, ax = new_fig()
        lines = [("spell_draws_t1_t6", "By turn 6", SERIES[0])]
        if stage == "b":
            lines.append(("spell_draws_t1_t12", "By turn 12", SERIES[2]))
        for k, lab, c in lines:
            ys = [f(by[n], k) - f(by[0], k) for n in ns]
            ax.plot(ns, ys, color=c, lw=4, marker="o", ms=9)
            ax.annotate(f"{lab}\n{ys[-1]:+.2f}", (ns[-1], ys[-1]), xytext=(16, 0),
                        textcoords="offset points", va="center", color=c, fontsize=24,
                        weight="bold", annotation_clip=False)
        if stage == "b":
            y10 = f(by[10], "spell_draws_t1_t12") - f(by[0], "spell_draws_t1_t12")
            ax.plot([10], [y10], "o", ms=18, color=HIGHLIGHT, zorder=5)
            ax.annotate(f"10 fetches: {y10:+.2f}", (10, y10), xytext=(0, 30), textcoords="offset points",
                        ha="center", color=HIGHLIGHT, fontsize=26, weight="bold")
        ax.axhline(1, color=GREY, lw=2, ls="--")
        ax.text(0, 1.03, "One whole extra spell", color=TEXT2, fontsize=20)
        ax.set_ylim(-0.05, 1.15)
        ax.set_xticks(ns)
        ax.set_xlabel("Fetchlands among your 36 lands")
        ax.set_ylabel("Extra spells drawn")
        ax.set_title("What fetches add, over a whole game", loc="left")
        save(fig, f"2_fetch_sweep_{stage}.png")

    # 3. The myth: if the fetch took the land you were about to draw
    rows = read("5_next_or_random.csv")
    k = "spell_draws_t1_t12"
    myth = f(rows["10 fetches, next"], k) - f(rows["0 fetches, next"], k)
    real = f(rows["10 fetches, random"], k) - f(rows["0 fetches, random"], k)
    for stage, items in (("a", [("If it took the land\nyou'd draw next", myth, SERIES[1])]),
                         ("b", [("If it took the land\nyou'd draw next", myth, SERIES[1]),
                                ("What really happens\n(you shuffle)", real, SERIES[2])])):
        fig, ax = new_fig(left=0.08, right=0.97)
        for i, (lab, v, c) in enumerate(items):
            ax.bar(i, v, color=c, width=0.55)
            label(ax, i, v, f"{v:+.2f}", ymax=2)
        ax.set_xticks(range(2), ["If it took the land\nyou'd draw next", "What really happens\n(you shuffle)"])
        ax.set_xlim(-0.6, 1.6)
        ax.set_ylim(0, 2)
        ax.grid(axis="x", visible=False)
        ax.set_ylabel("Extra spells drawn by turn 12")
        ax.set_title("10 fetches: the feeling vs the maths", loc="left")
        save(fig, f"3_myth_{stage}.png")

    # 4. Land math: 10 fetches vs cutting one land
    sweep = read("1_fetch_sweep.csv")
    cut = read("2_cut_lands.csv")
    b36, f10, l35 = sweep["0 fetches"], sweep["10 fetches"], cut["35 lands"]
    panels = [("Late: extra spells drawn by turn 12", "spell_draws_t1_t12", 1, "{:+.2f}"),
              ("Early: extra missed land drops, turns 1-8", "missed_t1_t8", 1, "{:+.2f}")]
    for stage in ("a", "b"):
        fig, axes = plt.subplots(1, 2, figsize=(16, 9), dpi=120)
        fig.subplots_adjust(left=0.06, right=0.98, top=0.80, bottom=0.18, wspace=0.25)
        for j, (ax, (ttl, key, sc, fmt)) in enumerate(zip(axes, panels)):
            if stage == "a" and j == 1:
                ax.axis("off")
                continue
            vs = [(f(f10, key) - f(b36, key)) * sc, (f(l35, key) - f(b36, key)) * sc]
            for i, (v, c) in enumerate(zip(vs, (SERIES[2], SERIES[1]))):
                ax.bar(i, v, color=c, width=0.6)
                ax.text(i, v + 0.008, fmt.format(v), ha="center", color=TEXT, fontsize=30, weight="bold")
            ax.set_xticks(range(2), ["10 fetches\n(still 36 lands)", "Cut 1 land\n(35 basics)"])
            ax.set_ylim(0, 0.35)
            ax.grid(axis="x", visible=False)
            ax.set_title(ttl, loc="left", fontsize=24)
        fig.suptitle("Compared with 36 basics", x=0.06, ha="left", fontsize=34, weight="bold", y=0.95)
        save(fig, f"4_land_math_{stage}.png")

    # 5. Cultivate: the mana vs the thinning
    rows = read("3_cultivate.csv")
    ns = [0, 2, 4, 6, 8]
    for stage in ("a", "b"):
        fig, ax = new_fig(left=0.08, right=0.97)
        w = 0.36
        for i, n in enumerate(ns):
            no = f(rows[f"{n} cultivate, no thinning"], "cmdr_by_t4") * 100
            th = f(rows[f"{n} cultivate, thins"], "cmdr_by_t4") * 100
            pairs = [(no, GREY, -w / 2)]
            if stage == "b":
                pairs.append((th, SERIES[2], w / 2))
            for v, c, dx in pairs:
                ax.bar(i + dx, v, width=w, color=c)
                ax.text(i + dx, v + 1, f"{v:.0f}%", ha="center", color=TEXT, fontsize=24, weight="bold")
        ax.set_xticks(range(len(ns)), [f"{n}" for n in ns])
        ax.set_xlabel("Cultivates and Kodama's Reaches (plus Sol Ring)")
        ax.set_ylim(50, 112)
        ax.set_yticks(range(50, 101, 10))
        ax.yaxis.set_major_formatter(pct)
        ax.grid(axis="x", visible=False)
        ax.set_ylabel("Commander out by turn 4")
        ax.set_title("Cultivate: the mana, then the thinning", loc="left")
        from matplotlib.patches import Patch
        hs = [Patch(color=GREY, label="Lands from outside the deck (no thinning)")]
        if stage == "b":
            hs.append(Patch(color=SERIES[2], label="Real Cultivate (lands from your library)"))
        ax.legend(handles=hs, loc="upper left", fontsize=20, ncol=2)
        note5 = ("Simulated, 40,000 games each. 36 lands, Sol Ring plus 0-8 Cultivates, 10 draw, "
                 "4-mana commander. Free first mulligan, draw on turn 1.")
        save(fig, f"5_cultivate_{stage}.png", note5)

    # 6. Summary: extra spells drawn by turn 12
    k = "spell_draws_t1_t12"
    cult = read("3_cultivate.csv")
    mx = read("4_max_thin.csv")
    items = [("1 fetch", f(sweep["1 fetches"], k) - f(b36, k), SERIES[0]),
             ("10 fetches", f(f10, k) - f(b36, k), SERIES[0]),
             ("8 Cultivates", f(cult["8 cultivate, thins"], k) - f(cult["8 cultivate, no thinning"], k), SERIES[2]),
             ("Everything: 12 fetches\n+ 12 land ramp", f(mx["max thinning"], k) - f(mx["same deck, no thinning"], k),
              HIGHLIGHT)]
    fig, ax = new_fig(left=0.08, right=0.97)
    for i, (lab, v, c) in enumerate(items):
        ax.bar(i, v, color=c, width=0.6)
        label(ax, i, v, f"{v:+.2f}", ymax=1.2)
    ax.axhline(1, color=GREY, lw=2, ls="--")
    ax.text(-0.5, 1.03, "One whole extra spell", color=TEXT2, fontsize=20)
    ax.set_xticks(range(len(items)), [i[0] for i in items])
    ax.set_xlim(-0.6, len(items) - 0.4)
    ax.set_ylim(0, 1.2)
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("Extra spells drawn by turn 12")
    ax.set_title("All the thinning you can get", loc="left")
    note6 = ("Simulated, 40,000 games each. Thinning vs the same deck without it, same shuffles. "
             "36 lands, 10 draw, 4-mana commander.")
    save(fig, "6_summary.png", note6)


if __name__ == "__main__":
    main()
