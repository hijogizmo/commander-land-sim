#!/usr/bin/env python3
"""
Runs every experiment for the pilot video and writes:
  data/*.csv     numbers for each chart (drop into Keynote, Numbers, DaVinci...)
  charts/*.png   1920x1080 dark charts ready for the edit

    pip install matplotlib
    python3 run_experiments.py            # 40,000 games per deck config
    python3 run_experiments.py --games 5000   # quick draft run
"""
import argparse
import csv
import os
from multiprocessing import Pool

from landsim import simulate

# Dark chart style (YouTube-friendly), validated palette from the dataviz kit.
BG, TEXT, TEXT2, GRID = "#191919", "#efefef", "#9c9c9c", "#383838"
SERIES = ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b"]
SEQ = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
CHARTS = os.path.join(HERE, "charts")


def run(args):
    kw, games = args
    return simulate(games=games, **kw)


def batch(configs, games):
    with Pool() as p:
        return p.map(run, [(c, games) for c in configs])


def write_csv(name, header, rows):
    with open(os.path.join(DATA, name), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def setup_plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG,
        "text.color": TEXT, "axes.labelcolor": TEXT2, "xtick.color": TEXT2,
        "ytick.color": TEXT2, "axes.edgecolor": GRID, "font.size": 22,
        "axes.titlesize": 34, "axes.titleweight": "bold", "axes.titlepad": 24,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 1,
        "axes.axisbelow": True, "legend.frameon": False,
    })
    return plt


def new_fig(plt):
    fig, ax = plt.subplots(figsize=(16, 9), dpi=120)
    fig.subplots_adjust(left=0.09, right=0.86, top=0.86, bottom=0.16)
    return fig, ax


def pct_axis(ax, lo=0, hi=100):
    ax.set_ylim(lo, hi)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")


def save(fig, name, note):
    fig.text(0.02, 0.02, note, color=TEXT2, fontsize=15)
    fig.savefig(os.path.join(CHARTS, name))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--games", type=int, default=40000)
    games = ap.parse_args().games
    os.makedirs(DATA, exist_ok=True)
    os.makedirs(CHARTS, exist_ok=True)
    plt = setup_plt()
    note = (f"Simulated, {games:,} games per deck. 99-card library, free first mulligan, "
            f"draw on turn 1, no ramp unless shown.")

    # 1. Land sweep, no ramp ------------------------------------------------
    land_range = list(range(30, 45))
    res = batch([dict(lands=l) for l in land_range], games)
    rows = [[r["lands"]] + [round(100 * r["p_all_land_drops"][t], 1) for t in (2, 3, 4, 5)]
            + [round(r["avg_spells_seen"][6], 2), round(100 * r["p_mulligan"], 1)]
            for r in res]
    write_csv("1_land_sweep.csv",
              ["lands", "all_drops_T3_%", "all_drops_T4_%", "all_drops_T5_%",
               "all_drops_T6_%", "spells_seen_by_T7", "mulligan_%"], rows)

    fig, ax = new_fig(plt)
    for i, (t, col) in enumerate(zip((3, 4, 5, 6), SERIES)):
        ys = [row[i + 1] for row in rows]
        ax.plot(land_range, ys, color=col, lw=3, marker="o", ms=9)
        ax.annotate(f"Turn {t}", (land_range[-1], ys[-1]), xytext=(14, 0),
                    textcoords="offset points", va="center", color=TEXT, fontsize=22)
    pct_axis(ax)
    ax.set_xlabel("Lands in the deck")
    ax.set_title("Chance you hit every land drop, by turn", loc="left")
    save(fig, "1_land_sweep.png", note)

    # 1b. The cost: spells seen by turn 7
    fig, ax = new_fig(plt)
    ys = [row[5] for row in rows]
    ax.bar(land_range, ys, color=SERIES[0], width=0.7)
    for x, y in zip(land_range, ys):
        if x in (30, 34, 37, 40, 44):
            ax.annotate(f"{y:.1f}", (x, y), xytext=(0, 8), textcoords="offset points",
                        ha="center", color=TEXT, fontsize=20)
    ax.set_ylim(0, max(ys) * 1.15)
    ax.set_xlabel("Lands in the deck")
    ax.set_ylabel("Nonland cards seen by turn 7")
    ax.set_title("What each extra land costs you: spells by turn 7", loc="left")
    save(fig, "1b_spells_seen.png", note)

    # 2. Heatmap: lands x rocks -> mana on curve ----------------------------
    hl = list(range(30, 43, 2))
    hr = list(range(0, 11, 2))
    configs = [dict(lands=l, rocks=r) for r in hr for l in hl]
    res = batch(configs, games)
    for t, label in ((3, "T4"), (5, "T6")):
        grid = [[round(100 * res[j * len(hl) + i]["p_on_curve"][t], 1)
                 for i in range(len(hl))] for j in range(len(hr))]
        write_csv(f"2_heatmap_mana_{label}.csv", ["rocks \\ lands"] + hl,
                  [[r] + g for r, g in zip(hr, grid)])
        from matplotlib.colors import LinearSegmentedColormap
        cmap = LinearSegmentedColormap.from_list("seq", SEQ)
        fig, ax = new_fig(plt)
        ax.grid(False)
        im = ax.imshow(grid, cmap=cmap, origin="lower", aspect="auto",
                       vmin=min(map(min, grid)), vmax=100)
        for j in range(len(hr)):
            for i in range(len(hl)):
                v = grid[j][i]
                ax.text(i, j, f"{v:.0f}%", ha="center", va="center", fontsize=20,
                        color="#efefef" if im.norm(v) > 0.55 else "#191919")
        ax.set_xticks(range(len(hl)), hl)
        ax.set_yticks(range(len(hr)), hr)
        ax.set_xlabel("Lands")
        ax.set_ylabel("2-mana rocks")
        n = t + 1
        ax.set_title(f"Chance of {n}+ mana on turn {n}", loc="left")
        for s in ax.spines.values():
            s.set_visible(False)
        save(fig, f"2_heatmap_mana_{label}.png", note.replace("no ramp unless shown", "rocks tap for 1 right away"))

    # 3. Is a Signet worth a land? 40 mana sources, swapped ---------------
    swaps = [(40, 0), (38, 2), (36, 4), (34, 6), (32, 8)]
    res = batch([dict(lands=l, rocks=r) for l, r in swaps], games)
    turns = list(range(1, 11))
    write_csv("3_land_vs_rock.csv", ["lands", "rocks"] + [f"T{t}_mana_on_curve_%" for t in turns],
              [[r["lands"], r["rocks"]] + [round(100 * p, 1) for p in r["p_on_curve"]] for r in res])
    fig, ax = new_fig(plt)
    for r, col in zip(res, SERIES):
        ys = [100 * p for p in r["p_on_curve"]][1:8]
        ax.plot(turns[1:8], ys, color=col, lw=3, marker="o", ms=9,
                label=f"{r['lands']} lands + {r['rocks']} rocks")
    pct_axis(ax)
    ax.set_xlabel("Turn")
    ax.set_title("Swap lands for 2-mana rocks: the five lines overlap", loc="left")
    ax.legend(loc="lower left", fontsize=20)
    ax.set_ylabel("Mana at least equal to turn number")
    save(fig, "3_land_vs_rock.png", note.replace("no ramp unless shown", "rocks tap for 1 right away"))

    # 4. Rules toggles at 37 lands ------------------------------------------
    toggles = [("Free mulligan, draw T1", True, False),
               ("No free mulligan, draw T1", False, False),
               ("Free mulligan, skip T1 draw", True, True),
               ("No free mulligan, skip T1 draw", False, True)]
    res = batch([dict(lands=37, free_mull=f, skip_first_draw=s) for _, f, s in toggles], games)
    vals = [round(100 * r["p_all_land_drops"][3], 1) for r in res]
    write_csv("4_rules_toggles_37_lands.csv", ["setup", "all_drops_T4_%", "spells_seen_T7"],
              [[n, v, round(r["avg_spells_seen"][6], 2)] for (n, _, _), v, r in zip(toggles, vals, res)])
    fig, ax = new_fig(plt)
    fig.subplots_adjust(left=0.30)
    names = [n for n, _, _ in toggles][::-1]
    ax.barh(names, vals[::-1], color=SERIES[0], height=0.6)
    for y, v in enumerate(vals[::-1]):
        ax.text(v + 1, y, f"{v:.1f}%", va="center", color=TEXT, fontsize=22)
    ax.set_xlim(0, 100)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.grid(axis="y", visible=False)
    ax.set_title("37 lands: chance of 4 land drops by turn 4", loc="left")
    save(fig, "4_rules_toggles.png", note.replace("free first mulligan, draw on turn 1, no ramp unless shown", "no ramp"))

    # 5. Cheap draw instead of lands ----------------------------------------
    draws = [(38, 0), (37, 1), (36, 2), (35, 3), (34, 4), (33, 5), (32, 6)]
    res = batch([dict(lands=l, draw=d) for l, d in draws], games)
    write_csv("5_land_vs_draw.csv", ["lands", "draw_spells", "all_drops_T4_%", "all_drops_T5_%", "spells_seen_T7"],
              [[r["lands"], r["draw"], round(100 * r["p_all_land_drops"][3], 1),
                round(100 * r["p_all_land_drops"][4], 1), round(r["avg_spells_seen"][6], 2)] for r in res])
    fig, ax = new_fig(plt)
    labels = [f"{l}+{d}" for l, d in draws]
    for t, col in zip((3, 4), SERIES):
        ys = [100 * r["p_all_land_drops"][t] for r in res]
        ax.plot(labels, ys, color=col, lw=3, marker="o", ms=9)
        ax.annotate(f"Turn {t+1}", (len(labels) - 1, ys[-1]), xytext=(14, 0),
                    textcoords="offset points", va="center", color=TEXT, fontsize=22)
    pct_axis(ax)
    ax.set_xlabel("Lands + 2-mana 'draw two' spells")
    ax.set_title("Cutting lands for cheap card draw: land drops", loc="left")
    save(fig, "5_land_vs_draw.png", note)
    print("Done. CSVs in data/, charts in charts/")


if __name__ == "__main__":
    main()
