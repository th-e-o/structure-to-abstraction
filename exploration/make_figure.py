"""Draws exploration/out/null_bump.png from out/null_bump.csv."""
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
OUT = Path(__file__).resolve().parent / "out"
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e6e5e0"
plt.rcParams.update({"font.family": "sans-serif", "text.color": INK, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED, "font.size": 10})
d = pd.read_csv(OUT / "null_bump.csv")
fig, ax = plt.subplots(1, 4, figsize=(12, 3.7), sharey=True, facecolor="#fcfcfb")
for a, (s, x) in zip(ax, d.groupby("themes")):
    a.set_facecolor("#fcfcfb"); a.set_xscale("log", base=2)
    a.plot(x.N, 100 * x.observed, color="#2a78d6", lw=2, marker="o", ms=8, mec="#fcfcfb", mew=2, label="Observé (graphe relu dans la note)")
    a.plot(x.N, 100 * x.kept_random, color="#eb6834", lw=2, marker="s", ms=7, mec="#fcfcfb", mew=2, label="Témoin : même nombre de relations, tirées au hasard")
    a.set_xticks(x.N, [str(n) for n in x.N]); a.minorticks_off(); a.set_ylim(0, 16)
    a.grid(axis="y", color=GRID, lw=.8); a.set_axisbelow(True)
    for k in ("top", "right", "left"): a.spines[k].set_visible(False)
    a.spines["bottom"].set_color("#c3c2b7"); a.tick_params(length=0)
    a.set_title(f"{s} thème{'s' if s > 1 else ''}", loc="left", fontsize=11); a.set_xlabel("Nœuds du graphe source")
ax[0].set_ylabel("Relations du corpus retrouvées (%)")
h, l = ax[0].get_legend_handles_labels()
fig.legend(h, l, loc="upper left", ncol=2, frameon=False, bbox_to_anchor=(.045, .93))
fig.suptitle("Un tirage au hasard donne un maximum aux mêmes tailles", x=.05, ha="left", fontsize=13, fontweight="bold")
fig.tight_layout(rect=(0, 0, 1, .9)); fig.savefig(OUT / "null_bump.png", dpi=200)
