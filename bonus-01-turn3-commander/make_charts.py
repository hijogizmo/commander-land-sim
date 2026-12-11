#!/usr/bin/env python3
"""
Draws bonus video 1's charts from data/*.csv, in the same dark style as the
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
NOTE = ("Simulated, 40,000 games each. 36 lands, 10 draw, 5-mana commander needing 2 colored mana. "
        "Free first mulligan, draw on turn 1.")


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

    def bars(name, title, items, ylabel, ymax=100, note=NOTE, line80=False):
        fig, ax = new_fig(left=0.08, right=0.97)
        for i, (lab, v, c) in enumerate(items):
            if v is None:
                continue
            ax.bar(i, v, color=c, width=0.6)
            ax.text(i, v + ymax * 0.02, f"{v:.0f}%", ha="center", color=TEXT, fontsize=32, weight="bold")
        ax.set_xticks(range(len(items)), [b[0] for b in items])
        ax.set_xlim(-0.6, len(items) - 0.4)
        ax.set_ylim(0, ymax)
        ax.yaxis.set_major_formatter(pct)
        ax.grid(axis="x", visible=False)
        ax.set_ylabel(ylabel)
        ax.set_title(title, loc="left")
        if line80:
            ax.axhline(80, color=HIGHLIGHT, lw=2, ls="--")
        save(fig, name, note)

    # 1. Typical deck: when does a 5-drop commander come down?
    t = read("1_typical.csv")["cmdr5"]
    items = [(f"By turn {n}", f(t, f"cmdr_by_t{n}") * 100, SERIES[0]) for n in (3, 4, 5, 6)]
    items[0] = (items[0][0], items[0][1], HIGHLIGHT)
    note1 = NOTE.replace("36 lands", "36 lands, 8 ramp (typical mix)")
    bars("1_typical_a.png", "Typical deck: 5-mana commander out by...", items[:1] + [(l, None, c) for l, _, c in items[1:]],
         "Games", note=note1)
    bars("1_typical_b.png", "Typical deck: 5-mana commander out by...", items, "Games", note=note1)

    # 2. More ramp, typical mix
    rows = read("2_more_ramp.csv")
    ns = sorted(int(r["ramp"]) for r in rows.values())
    by = {int(r["ramp"]): r for r in rows.values()}
    for stage in ("a", "b"):
        fig, ax = new_fig()
        ax.axhline(80, color=HIGHLIGHT, lw=2, ls="--")
        ax.text(ns[0], 81.5, "80%", color=HIGHLIGHT, fontsize=22, weight="bold")
        lines = [("cmdr_by_t3", "Turn 3", SERIES[1])]
        if stage == "b":
            lines.append(("cmdr_by_t4", "Turn 4", SERIES[0]))
        for k, lab, c in lines:
            ys = [f(by[n], k) * 100 for n in ns]
            ax.plot(ns, ys, color=c, lw=4, marker="o", ms=9)
            ax.annotate(f"{lab}\n{ys[-1]:.0f}%", (ns[-1], ys[-1]), xytext=(16, 0), textcoords="offset points",
                        va="center", color=c, fontsize=24, weight="bold", annotation_clip=False)
        ax.set_ylim(0, 100)
        ax.yaxis.set_major_formatter(pct)
        ax.set_xticks(ns)
        ax.set_xlabel("Ramp cards (the usual mix: mostly 2-mana rocks)")
        ax.set_ylabel("Commander out by")
        ax.set_title("More ramp barely moves turn 3", loc="left")
        save(fig, f"2_more_ramp_{stage}.png")

    # 3. Same 14 ramp, swap 2-mana rocks for 1-mana dorks
    rows = read("3_dorks.csv")
    ds = sorted(int(r["n_dork"]) for r in rows.values())
    by = {int(r["n_dork"]): r for r in rows.values()}
    fig, ax = new_fig()
    ys = [f(by[d], "cmdr_by_t3") * 100 for d in ds]
    ax.plot(ds, ys, color=SERIES[2], lw=4, marker="o", ms=9)
    for d in (ds[0], ds[-1]):
        y = f(by[d], "cmdr_by_t3") * 100
        ax.plot([d], [y], "o", ms=18, color=HIGHLIGHT, zorder=5)
        ax.annotate(f"{y:.0f}%", (d, y), xytext=(0, 26), textcoords="offset points", ha="center",
                    color=HIGHLIGHT, fontsize=30, weight="bold")
    ax.set_ylim(0, 60)
    ax.yaxis.set_major_formatter(pct)
    ax.set_xticks(ds)
    ax.set_xlabel("1-mana dorks (the rest of the 14 ramp are 2-mana rocks, plus Sol Ring)")
    ax.set_ylabel("Commander out by turn 3")
    ax.set_title("Same 14 ramp cards. Swap rocks for dorks.", loc="left")
    save(fig, "3_dorks.png")

    # 4. Hunting with the free mulligan
    rows = read("4_hunt.csv")
    builds = [("typical8", "Typical\n8 ramp"), ("dorks10", "10 dorks\n14 ramp"), ("dorks20", "20 dorks\n24 ramp")]
    for stage in ("a", "b"):
        fig, ax = new_fig(left=0.08, right=0.97)
        w = 0.36
        for i, (tag, lab) in enumerate(builds):
            pairs = [(f(rows[f"{tag}_normal"], "cmdr_by_t3") * 100, GREY, -w / 2, "Normal")]
            if stage == "b":
                pairs.append((f(rows[f"{tag}_hunt"], "cmdr_by_t3") * 100, SERIES[2], w / 2, "Hunting"))
            for v, c, dx, _ in pairs:
                ax.bar(i + dx, v, width=w, color=c)
                ax.text(i + dx, v + 2, f"{v:.0f}%", ha="center", color=TEXT, fontsize=28, weight="bold",
                        zorder=6, bbox=dict(facecolor=BG, edgecolor="none", pad=2))
        ax.axhline(80, color=HIGHLIGHT, lw=2, ls="--")
        ax.set_xticks(range(len(builds)), [b[1] for b in builds])
        ax.set_ylim(0, 100)
        ax.yaxis.set_major_formatter(pct)
        ax.grid(axis="x", visible=False)
        ax.set_ylabel("Commander out by turn 3")
        ax.set_title("Mulligan any seven with no turn 3 start", loc="left")
        from matplotlib.patches import Patch
        hs = [Patch(color=GREY, label="Normal keep rule")]
        if stage == "b":
            hs.append(Patch(color=SERIES[2], label="Use the free mulligan to hunt"))
        ax.legend(handles=hs, loc="upper left", fontsize=22)
        save(fig, f"4_hunt_{stage}.png")

    # 5. The cost: turn 3 rate vs mana on real spells by turn 10
    hunt = read("4_hunt.csv")
    pts = [(hunt["typical8_normal"], "Typical deck", GREY),
           (hunt["typical16_normal"], "16 ramp", SERIES[0]),
           (hunt["dorks10_hunt"], "10 dorks, hunting", SERIES[2]),
           (hunt["dorks20_hunt"], "20 dorks, hunting", SERIES[1])]
    fig, ax = new_fig(left=0.1, right=0.95)
    for r, lab, c in pts:
        x, y = f(r, "cmdr_by_t3") * 100, f(r, "spent_t1_t10")
        ax.plot([x], [y], "o", ms=26, color=c)
        ax.annotate(f"{lab}\n{y:.1f} mana", (x, y), xytext=(0, -78 if y < 35 else 32),
                    textcoords="offset points", ha="center", color=c, fontsize=22, weight="bold")
    ax.set_xlim(0, 100)
    ax.set_ylim(20, 42)
    ax.xaxis.set_major_formatter(pct)
    ax.set_xlabel("Commander out by turn 3")
    ax.set_ylabel("Mana on spells, turns 1-10")
    ax.set_title("Faster commander, smaller game", loc="left")
    save(fig, "5_cost.png")

    # 6. Hitting your land drops: 5th land on turn 5 by land count
    rows = read("6_land_drops.csv")
    ls = sorted(int(r["tag"][5:]) for r in rows.values())
    by = {int(r["tag"][5:]): r for r in rows.values()}
    note6 = "Simulated, 40,000 games each. 8 ramp (typical mix), 10 draw. Free first mulligan, draw on turn 1."
    for stage in ("a", "b"):
        fig, ax = new_fig()
        ax.axhline(80, color=HIGHLIGHT, lw=2, ls="--")
        ax.text(ls[0], 81.5, "80%", color=HIGHLIGHT, fontsize=22, weight="bold")
        lines = [("lands_ok_t5", "Lands only", SERIES[0])]
        if stage == "b":
            lines.append(("mana_ok_t5", "Counting ramp", SERIES[2]))
        for k, lab, c in lines:
            ys = [f(by[n], k) * 100 for n in ls]
            ax.plot(ls, ys, color=c, lw=4, marker="o", ms=9)
            ax.annotate(lab, (ls[-1], ys[-1]), xytext=(16, 0), textcoords="offset points",
                        va="center", color=c, fontsize=24, weight="bold", annotation_clip=False)
        ax.set_ylim(50, 100)
        ax.yaxis.set_major_formatter(pct)
        ax.set_xticks(ls)
        ax.set_xlabel("Lands in the deck")
        ax.set_ylabel("Games")
        ax.set_title("Hitting your fifth mana on turn 5", loc="left")
        save(fig, f"6_land_drops_{stage}.png", note6)


if __name__ == "__main__":
    main()
