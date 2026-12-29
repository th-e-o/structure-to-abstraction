"""Table 1 split by whether both ends of the relation match a source node. Free; chosen after looking at the published labels.
Usage: python graph_tests/table1_mix.py"""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
p = pd.read_csv(HERE.parent / "experiments/out_spine/judge_labels.csv"); p["y"] = p.llm_label.eq("abstractive")
p["brief"] = p.arm + p.s.astype(str) + "_" + p.g.astype(str) + "_" + p.rep.astype(str)
R = ["small", "medium", "large"]; w = p.grounded.mean()


def shares(x):
    g = x.groupby(["regime", "grounded"]).y.mean().unstack()
    return pd.DataFrame(dict(all=x.groupby("regime").y.mean(), matched_share=x.groupby("regime").grounded.mean(), both_matched=g[1], not_matched=g[0], same_mix=w * g[1] + (1 - w) * g[0])).loc[R]


t = shares(p); rng = np.random.default_rng(0); by = [x for _, x in p.groupby("brief")]; B = []
for _ in range(2000):
    s = shares(pd.concat([by[i] for i in rng.integers(len(by), size=len(by))])); B.append((s.loc["large"] - s.loc["small"]).values)
lo, hi = np.nanpercentile(B, [2.5, 97.5], axis=0); t.loc["large - small"] = t.loc["large"] - t.loc["small"]; t.loc["lo"], t.loc["hi"] = lo, hi
t.round(4).to_csv(HERE / "out/table1_mix.csv"); print(t.round(3).to_string())
