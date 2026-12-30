"""ADDED: the paper's TNL graphs with one to three themes hold other themes at g = 16 than at the other sizes. Change of recovery from 32 to 64 nodes per theme, where the themes are the same. Usage: python second_corpus/same_themes.py"""
import itertools
from pathlib import Path
import numpy as np, pandas as pd
O = Path(__file__).resolve().parent / "out"; q = pd.read_csv(O / "strict.csv").merge(pd.read_csv(O / "scores.csv")[["corpus", "writer", "s", "g", "rep", "survival"]]); T = []
def flip(v): z = np.array(list(itertools.product([-1, 1], repeat=len(v)))); return (abs(z @ v) >= abs(v.sum()) - 1e-12).mean()
for (c, w), y in q.groupby(["corpus", "writer"]):
    r = dict(corpus=c, writer=w)
    for v in ("loose", "strict", "survival"): z = y.pivot(index=["s", "rep"], columns="g", values=v); k = (z[64] - z[32]).dropna(); r |= {v: k.mean() / z[32].mean(), "p_" + v: flip(k.values)}
    T.append(r)
t = pd.DataFrame(T); t.round(5).to_csv(O / "tests_same_themes.csv", index=False); print(t.round(4).to_string())
