"""ADDED after the results, exploratory: recovery against coverage x survival, and the figure. Usage: python second_corpus/added.py FIGURE.pdf"""
import sys
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, pandas as pd, numpy as np
O = Path(__file__).resolve().parent / "out"; d = pd.read_csv(O / "scores.csv"); d = d[d.corpus != "list"]
m = d.groupby(["corpus", "writer", "s", "g"])[["recovery", "ceiling", "survival"]].mean().reset_index(); m["product"] = m.ceiling * m.survival
print("cells", len(m), "corr recovery / product %.3f" % m.recovery.corr(m["product"]), "median ratio %.2f" % (m.recovery / m["product"]).median(), "quartiles", (m.recovery / m["product"]).quantile([.05, .25, .75, .95]).round(2).tolist())
a = m.groupby(["corpus", "writer", "g"])[["recovery", "ceiling", "survival"]].mean().unstack("g"); r = pd.DataFrame({"coverage x": a["ceiling"][64] / a["ceiling"][16], "survival x": a["survival"][64] / a["survival"][16], "recovery x": a["recovery"][64] / a["recovery"][16]}); r["product x"] = r["coverage x"] * r["survival x"]; r.round(4).to_csv(O / "ratios.csv"); print(r.round(2).to_string()); print("rank corr %.2f" % r["product x"].rank().corr(r["recovery x"].rank()))
W = [("deepseek", "deepseek-4-1-flash", "#1f4e9e", "o"), ("qwen35", "qwen4-35b-moe", "#3f8f5b", "s"), ("gpt-6.1-terra", "gpt-6.1-terra", "#7b5aa6", "D"), ("mistral", "mistral-5-nano", "#c2571a", "^"), ("gpt-5-mini", "gpt-5-mini (published)", "#333333", "v"), ("gemma", "gemma4-26b-moe", "#b8325a", "P")]
plt.rcParams.update({"font.family": "serif", "font.size": 8, "axes.spines.top": False, "axes.spines.right": False}); fig, ax = plt.subplots(1, 4, figsize=(7, 2.3)); T = {"paper": "our corpus", "icews": "political events"}
for j, (v, c) in enumerate([(v, c) for v in ("survival", "recovery") for c in ("paper", "icews")]):
    x = ax[j]; z = d[d.corpus == c]
    if v == "recovery": q = z.groupby("g").ceiling.mean(); x.plot(q.index, q, "--", color="#999999", lw=1, label="source graph itself")
    for w, n, col, mk in W:
        q = z[z.writer == w].groupby("g")[v].mean()
        if len(q): x.plot(q.index, q, "-", color=col, marker=mk, ms=3, lw=1.1, label=n)
    x.set_xscale("log", base=2); x.set_xticks([4, 8, 16, 32, 64], ["4", "8", "16", "32", "64"]); x.minorticks_off(); x.set_ylim(0, 1.03 if v == "survival" else .2); x.set_xlabel("nodes per theme"); x.set_title(("$G_1$ relations that survive" if v == "survival" else "$G_0$ relations recovered") + "\n" + T[c], fontsize=7.5)
h = {}; [h.setdefault(l, k) for x in (ax[2], ax[0]) for k, l in zip(*x.get_legend_handles_labels())]; fig.legend(h.values(), h.keys(), ncol=4, frameon=False, loc="lower center", bbox_to_anchor=(.5, -.2), fontsize=7); fig.tight_layout(pad=.4); fig.savefig(sys.argv[1], bbox_inches="tight", dpi=200)
