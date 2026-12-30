"""Curves by graph size. Usage: python names_control/figure.py FILE.pdf"""
import sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, pandas as pd
from common import *
d = pd.read_csv(OUT / "scores.csv"); W = {"qwen35": "qwen4-35b-moe", "mistral": "mistral-5-nano"}
STY = {"true": ("#1f4e9e", "-", "o", "real names"), "shuffled": ("#c2571a", "--", "s", "shuffled names"), "invented": ("#3f8f5b", ":", "^", "invented names")}
plt.rcParams.update({"font.family": "serif", "font.size": 8, "axes.spines.top": False, "axes.spines.right": False})
fig, ax = plt.subplots(2, 4, figsize=(7, 3.4), sharey=True)
for i, w in enumerate(W):
    for j, s in enumerate(S):
        a = ax[i, j]
        for arm, (c, l, m, n) in STY.items():
            z = d[(d.writer == w) & (d.s == s) & (d.arm == arm)].groupby("N").through.agg(["mean", "min", "max"]); a.plot(z.index, z["mean"], l, color=c, marker=m, ms=3, lw=1.3, label=n); a.fill_between(z.index, z["min"], z["max"], color=c, alpha=.12, lw=0)
        a.set_xscale("log", base=2); a.set_xticks([s * g for g in G], [str(s * g) for g in G]); a.minorticks_off(); a.set_ylim(0, .205)
        if i == 0: a.set_title(f"{s} theme" + "s" * (s > 1), fontsize=8)
        if i == 1: a.set_xlabel("source nodes")
    ax[i, 0].set_ylabel(W[w] + "\n$G_0$ relations recovered", fontsize=7)
fig.legend(*ax[0, 0].get_legend_handles_labels(), ncol=3, frameon=False, loc="upper center", bbox_to_anchor=(.5, 1.03)); fig.tight_layout(rect=(0, 0, 1, .96)); fig.savefig(sys.argv[1], bbox_inches="tight", dpi=200)
