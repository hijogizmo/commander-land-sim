#!/usr/bin/env python3
"""
Draws the template episode's charts from data/*.csv, in the same dark style as
the earlier videos. Some charts are saved in several build states (name_a.png,
name_b.png) so the edit can reveal them one step at a time.

    pip install matplotlib
    python3 make_charts.py              # writes charts/
    python3 make_charts.py --out DIR
"""
import argparse
import csv
import os

BG, TEXT, TEXT2, GRID = "#191919", "#efefef", "#9c9c9c", "#383838"
BLUE, ORANGE, GREEN = "#338ced", "#e76624", "#00a888"
HIGHLIGHT, DIM = "#f5b83f", "#4a4a4a"
HERE = os.path.dirname(os.path.abspath(__file__))
SLOTS = range(1, 9)
SLOT_NAMES = ["1", "2", "3", "4", "5", "6", "7", "8+"]
NOTE = "Simulated, 40,000 games per deck. 3 colors, 4-mana commander."
PARTS = (("lands", HIGHLIGHT), ("ramp", GREEN), ("draw", BLUE), ("slots", "#6b6b6b"))
PART_NAMES = {"lands": "lands", "ramp": "ramp", "draw": "draw", "slots": "spells"}


def setup_plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    names = {f.name for f in font_manager.fontManager.ttflist}
    family = next((f for f in ("Inter", "Helvetica Neue", "Helvetica", "DejaVu Sans")
                   if f in names), "sans-serif")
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


def one(rows, **match):
    out = [r for r in rows if all(r[k] == str(v) for k, v in match.items())]
    if not out:
        raise KeyError(match)
    return out[0]


def f(r, key):
    return float(r[key])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "charts"))
    out = ap.parse_args().out
    os.makedirs(out, exist_ok=True)
    plt = setup_plt()

    def save(fig, name, note=NOTE):
        fig.text(0.02, 0.02, note, color=TEXT2, fontsize=15 if len(note) < 150 else 13)
        fig.savefig(os.path.join(out, name))
        plt.close(fig)
        print("wrote", name)

    def new_fig(left=0.09, right=0.96, bottom=0.16):
        fig, ax = plt.subplots(figsize=(16, 9), dpi=120)
        fig.subplots_adjust(left=left, right=right, top=0.86, bottom=bottom)
        return fig, ax

    def strip(ax, r, y=0, h=1, size=30, changed=None):
        """The 99 cards as one bar: lands, ramp, draw, spells."""
        x = 0
        for k, c in PARTS:
            n = int(r[k])
            ax.barh(y, n - 0.35, left=x, height=h, color=c, align="center",
                    edgecolor=TEXT if k == changed else c, linewidth=5 if k == changed else 0)
            ink = TEXT if k == "slots" else BG
            wide = n >= 14
            ax.text(x + n / 2 - 0.17, y + (0 if wide else h * 0.17), f"{n} {PART_NAMES[k]}" if wide else str(n),
                    ha="center", va="center", color=ink, fontsize=size, weight="bold")
            if not wide:
                ax.text(x + n / 2 - 0.17, y - h * 0.24, PART_NAMES[k], ha="center", va="center",
                        color=ink, fontsize=size * 0.6, weight="bold")
            x += n

    def bare(ax):
        ax.set_xticks([])
        ax.set_yticks([])
        ax.grid(False)
        for s in ax.spines.values():
            s.set_visible(False)

    steps = read("2_steps.csv")
    nice = [("draft", "First\ndraft"), ("step: lands", "Lands"), ("step: ramp", "Ramp"),
            ("step: draw", "Draw"), ("step: curve", "Curve"), ("step: mana base", "Mana\nbase")]
    build = [(one(steps, tag=t), lab) for t, lab in nice]
    changed = [None, "lands", "ramp", "draw", "slots", "lands"]

    # 1. The build, one step at a time -----------------------------------------------------
    heads = ["The first draft", "Step 1: 37 lands", "Step 2: ramp, twice your commander's cost",
             "Step 3: ten card draw", "Step 4: skip your commander's slot", "Step 5: better lands"]
    for i in range(6):
        fig = plt.figure(figsize=(16, 9), dpi=120)
        fig.text(0.05, 0.905, heads[i], fontsize=34, weight="bold")
        top = fig.add_axes([0.05, 0.66, 0.91, 0.18])
        strip(top, build[i][0], changed=changed[i])
        top.set_xlim(0, 99)
        top.set_ylim(-0.6, 0.6)
        bare(top)
        for j, (key, title, lo, hi, fmt) in enumerate((
                ("on_time", "Commander out by turn 4", 0, 1.08, lambda v: f"{v:.0%}"),
                ("spent_10", "Mana on spells, turns 1-10", 30, 37.6, lambda v: f"{v:.1f}"))):
            ax = fig.add_axes([0.05 + j * 0.48, 0.19, 0.43, 0.34])
            for x, (r, lab) in enumerate(build[:i + 1]):
                v = f(r, key)
                ax.bar(x, v - lo, bottom=lo, width=0.66, color=HIGHLIGHT if x == i else DIM)
                ax.text(x, v + (hi - lo) * 0.02, fmt(v), ha="center", fontsize=24, weight="bold",
                        color=TEXT if x == i else TEXT2)
            ax.set_xlim(-0.5, 5.5)
            ax.set_ylim(lo, hi)
            ax.set_yticks([])
            ax.grid(False)
            ax.spines["left"].set_visible(False)
            ax.set_xticks(range(6), [lab if x <= i else "" for x, (_, lab) in enumerate(build)], fontsize=19)
            ax.set_title(title, loc="left", fontsize=24, pad=14)
        save(fig, f"1_build_{'abcdef'[i]}.png", NOTE + " Mana axis starts at 30.")

    # 2. Only one fix ------------------------------------------------------------------------
    draft = build[0][0]
    fixes = [("mana base", "Better lands"), ("lands", "4 more lands"), ("ramp", "3 more ramp"),
             ("draw", "5 more draw"), ("curve", "New curve")]
    fig, axes = plt.subplots(1, 2, figsize=(16, 9), dpi=120, sharey=True)
    fig.subplots_adjust(left=0.19, right=0.95, top=0.76, bottom=0.13, wspace=0.12)
    fig.text(0.04, 0.905, "Your first draft, with only one fix", fontsize=34, weight="bold")
    for ax, key, title, fmt, scale in (
            (axes[0], "on_time", "Commander out by turn 4, points", "{:+.0f}", 100),
            (axes[1], "spent_10", "Mana on spells, turns 1-10", "{:+.1f}", 1)):
        vals = [(f(one(steps, tag=f"only: {k}"), key) - f(draft, key)) * scale for k, _ in fixes]
        span = max(max(vals), 0.1)
        for y, v in enumerate(vals):
            ax.barh(y, v, color=HIGHLIGHT if y == 0 else (BLUE if v >= 0 else ORANGE), height=0.6)
            s = fmt.format(v)
            s = "0" if float(s) == 0 else s
            ax.text(max(v, 0) + span * 0.03, y, s, va="center", fontsize=28, weight="bold")
        ax.axvline(0, color=TEXT2, lw=2)
        ax.set_xlim(min(min(vals), 0) * 1.15 - span * 0.04, span * 1.25)
        ax.set_xticks([])
        ax.grid(False)
        ax.spines["left"].set_visible(False)
        ax.spines["bottom"].set_visible(False)
        ax.set_yticks(range(5), [lab for _, lab in fixes], fontsize=26, color=TEXT)
        ax.tick_params(length=0)
        ax.set_title(title, loc="left", fontsize=24, pad=14)
    axes[0].invert_yaxis()
    save(fig, "2_one_fix.png", NOTE + " Change from the first draft: 33 lands (10 tapped), 5 ramp, 5 draw.")

    # 3. 200 mixes ---------------------------------------------------------------------------
    grid = [r for r in read("1_grid.csv") if r["deck"] == "mid"]
    mixes = read("6_best_mixes.csv")
    tmpl = one(mixes, tag="mid: template")
    best = max((r for r in mixes if r["tag"] == "mid: best on the grid"), key=lambda r: f(r, "spent_8"))
    for state in "ab":
        fig, ax = new_fig(left=0.1)
        ax.scatter([f(r, "on_time") * 100 for r in grid], [f(r, "spent_8") for r in grid], s=130,
                   color=BLUE, alpha=0.6, linewidths=0)
        if state == "b":
            for r, c, lab, dx, dy, ha in (
                    (tmpl, HIGHLIGHT, "The template\n37 lands, 8 ramp, 10 draw", -95, 0.62, "right"),
                    (best, TEXT, f"Most mana of all 200\n{best['lands']} lands, {best['ramp']} ramp, "
                     f"{best['draw']} draw", 20, 0.62, "center")):
                x, y = f(r, "on_time") * 100, f(r, "spent_8")
                ax.scatter([x], [y], s=520, color=c, zorder=5, edgecolors=BG, linewidths=3)
                ax.annotate(lab, (x, y), xytext=(dx, 85), textcoords="offset points", color=c,
                            fontsize=23, weight="bold", ha=ha, va="bottom", zorder=6,
                            arrowprops=dict(arrowstyle="-", color=c, lw=2.5, shrinkB=12))
        ax.set_ylim(23.6, 28.4)
        ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
        ax.set_xlabel("Commander out by turn 4")
        ax.set_ylabel("Mana on spells, turns 1-8")
        ax.set_title("200 mixes of lands, ramp and draw", loc="left")
        save(fig, f"3_mixes_{state}.png", "Simulated, 8,000 games per dot, 40,000 for the two big dots. "
             "3 colors, 4-mana commander, 33-41 lands, 2-16 ramp, 4-16 draw.")

    # 4. The three decks ----------------------------------------------------------------------
    decks = read("3_three_decks.csv")
    three = [("fast", "3-mana commander, fast deck", 3), ("mid", "4-mana commander, midrange", 4),
             ("big", "7-mana commander, big deck", 7)]
    for state, order in (("a", ["mid"]), ("b", ["mid", "fast"]), ("c", ["mid", "fast", "big"])):
        fig = plt.figure(figsize=(16, 9), dpi=120)
        fig.text(0.05, 0.905, "One template, three decks", fontsize=34, weight="bold")
        for i, (name, lab, cmdr) in enumerate(three):
            if name not in order:
                continue
            r = one(decks, tag=f"{name} deck, {cmdr}-mana commander")
            y0 = 0.655 - i * 0.265
            fig.text(0.05, y0 + 0.15, lab, fontsize=26, weight="bold",
                     color=HIGHLIGHT if name == order[-1] else TEXT)
            ax = fig.add_axes([0.05, y0, 0.91, 0.13])
            strip(ax, r, size=28)
            ax.set_xlim(0, 99)
            ax.set_ylim(-0.55, 0.55)
            bare(ax)
        save(fig, f"4_three_decks_{state}.png", "Out of 99 cards. Spells: everything else, including removal "
             "and board wipes.")

    # 5. The wrong deck -----------------------------------------------------------------------
    fig, ax = new_fig()
    for x, (name, _, _) in enumerate(three):
        r = one(decks, tag=f"{name} deck, 7-mana commander")
        v = f(r, "cmdr_by_7") * 100
        ax.bar(x, v, width=0.6, color=HIGHLIGHT if name == "big" else BLUE)
        ax.text(x, v + 1.5, f"{v:.0f}%", ha="center", fontsize=40, weight="bold")
    ax.set_xticks(range(3), [f"{t} deck\n{r['lands']} lands, {r['ramp']} ramp" for t, r in
                             (("Fast", one(decks, tag="fast deck, 7-mana commander")),
                              ("Midrange", one(decks, tag="mid deck, 7-mana commander")),
                              ("Big", one(decks, tag="big deck, 7-mana commander")))], fontsize=24, color=TEXT)
    ax.set_ylim(0, 100)
    ax.set_yticks([])
    ax.grid(False)
    ax.spines["left"].set_visible(False)
    ax.set_title("7-mana commander, out by turn 7", loc="left")
    save(fig, "5_wrong_deck_a.png", "Simulated, 40,000 games per deck. 3 colors.")

    fig, ax = new_fig(right=0.95, left=0.1)
    a, b = (one(decks, tag=f"{n} deck, 3-mana commander") for n in ("fast", "mid"))
    ts = range(1, 13)
    gap = [f(a, f"spent_{t}") - f(b, f"spent_{t}") for t in ts]
    ax.bar(ts, gap, color=[GREEN if g >= 0 else ORANGE for g in gap], width=0.7)
    for t, g in zip(ts, gap):
        if t > 1:
            ax.text(t, g + (0.12 if g >= 0 else -0.12), f"{g:+.1f}", ha="center",
                    va="bottom" if g >= 0 else "top", fontsize=22, weight="bold")
    ax.axhline(0, color=TEXT2, lw=2)
    ax.set_ylim(min(gap) - 1.2, max(gap) + 1.2)
    ax.set_xticks(ts)
    ax.grid(axis="x", visible=False)
    ax.set_xlabel("By the end of turn")
    ax.set_ylabel("Fast deck's lead in mana on spells")
    ax.set_title("3-mana commander: fast deck against midrange deck", loc="left")
    save(fig, "5_wrong_deck_b.png", "Simulated, 40,000 games per deck. 3 colors. Same commander in both decks.")

    # 6. Colors --------------------------------------------------------------------------------
    cols = read("5_colors.csv")
    for state in "ab":
        fig, ax = new_fig(bottom=0.3, left=0.05)
        for n in range(1, 6):
            lo = f(one(cols, tag=f"{n} colors: basics"), "on_time") * 100
            t = one(cols, tag=f"{n} colors: template")
            hi = f(t, "on_time") * 100
            shift = 0.2 if state == "b" and n > 1 else 0
            ax.bar(n - shift, lo, width=0.38, color=BLUE)
            ax.text(n - shift, lo + 1.5, f"{lo:.0f}%", ha="center", fontsize=25, weight="bold")
            if state == "b" and n > 1:
                ax.bar(n + shift, hi, width=0.38, color=HIGHLIGHT)
                ax.text(n + shift, hi + 1.5, f"{hi:.0f}%", ha="center", fontsize=25, weight="bold",
                        color=HIGHLIGHT)
                b = int(t["lands"]) - int(t["tower"]) - int(t["duals"]) - int(t["tapped_duals"])
                parts = [f"{t['tower']} any-color", f"{t['duals']} untapped duals",
                         f"{t['tapped_duals']} tapped duals", f"{b} basics"]
                ax.text(n, -11, "\n".join(p for p in parts if not p.startswith("0 ")), ha="center",
                        va="top", fontsize=17, color=HIGHLIGHT, linespacing=1.35)
        ax.set_xticks(range(1, 6), ["1 color"] + [f"{n} colors" for n in range(2, 6)], fontsize=24, color=TEXT)
        ax.set_xlim(0.5, 5.5)
        ax.set_ylim(0, 108)
        ax.set_yticks([])
        ax.grid(False)
        ax.spines["left"].set_visible(False)
        ax.set_title("4-mana commander out by turn 4, 37 lands", loc="left")
        ax.text(5.45, 102, "Basics + Command Tower", color=BLUE, fontsize=22, weight="bold", ha="right")
        if state == "b":
            ax.text(5.45, 94, "The template's lands", color=HIGHLIGHT, fontsize=22, weight="bold", ha="right")
        save(fig, f"6_colors_{state}.png", "Simulated, 40,000 games per deck. The commander needs one mana of "
             "each of its colors (four of them in five colors).")

    # 7. The template on one page ----------------------------------------------------------------
    fig = plt.figure(figsize=(16, 9), dpi=120)
    fig.text(0.04, 0.905, "The template", fontsize=38, weight="bold")
    xs = (0.31, 0.545, 0.78)
    for x, (name, _, cmdr) in zip(xs, three):
        r = one(decks, tag=f"{name} deck, {cmdr}-mana commander")
        fig.text(x + 0.09, 0.80, {"fast": "Fast", "mid": "Midrange", "big": "Big"}[name], ha="center",
                 fontsize=32, weight="bold", color=HIGHLIGHT)
        fig.text(x + 0.09, 0.755, f"{cmdr}-mana commander", ha="center", fontsize=20, color=TEXT2)
        for i, (k, c) in enumerate(PARTS):
            fig.text(x + 0.09, 0.655 - i * 0.088, r[k], ha="center", va="center", fontsize=42, weight="bold",
                     color=TEXT2 if k == "slots" else c)
        ax = fig.add_axes([x, 0.13, 0.18, 0.19])
        n = [int(r[f"mv{i}"]) for i in SLOTS]
        ax.bar(SLOTS, n, color=["#6b6b6b"] * 8, width=0.76)
        for mv, v in zip(SLOTS, n):
            if v:
                ax.text(mv, v + 0.4, str(v), ha="center", fontsize=17, weight="bold")
        ax.set_ylim(0, 18)
        ax.set_yticks([])
        ax.grid(False)
        ax.spines["left"].set_visible(False)
        ax.set_xticks(SLOTS, SLOT_NAMES, fontsize=16)
        ax.tick_params(length=0)
    for i, lab in enumerate(("Lands", "Ramp", "Card draw", "Your spells")):
        fig.text(0.04, 0.655 - i * 0.088, lab, va="center", fontsize=30, weight="bold")
    fig.text(0.04, 0.245, "Spells by\nmana value", va="center", fontsize=30, weight="bold")
    save(fig, "7_template.png", "Out of 99 cards. Your spells include removal, board wipes and everything else.")


if __name__ == "__main__":
    main()
