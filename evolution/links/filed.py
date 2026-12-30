"""The detection again, on topics filed by a model instead of found by words. Usage: filed.py FOLDER (titres.csv, classement.json, grille.json)"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import links as L

if __name__ == "__main__":
    F = Path(sys.argv[1]); names = list(json.loads((F / "grille.json").read_text(encoding="utf-8"))); f = json.loads((F / "classement.json").read_text(encoding="utf-8")); d = pd.read_csv(F / "titres.csv"); d = d[d.id.isin(f)]
    L.NAMES, L.K, L.IU = names, len(names), np.triu_indices(len(names), 1); M = np.array([[n in set(f[i]) for n in names] for i in d.id]); wk = ((pd.to_datetime(d.week) - pd.to_datetime(d.week).min()).dt.days // 7).to_numpy(); k = wk < wk.max() // 4 * 4 + (4 if wk.max() % 4 == 3 else 0)
    C = L.counts(M[k], wk[k], (~d.source.str.contains("Reuters")).astype(int).to_numpy()[k], pd.factorize(d.source)[0][k]); D = L.detect(C, low_n=10, low_e=.5); D.round(4).to_csv(L.OUT / "filed.csv", index=False)
    P = D.groupby(["t", "method"])[["hit", "raw", "pairs"]].mean().unstack(); g = ["chance + graph 0.25", "chance + neighbours 0.5"]; print(len(d), "titles", (M.sum(1) > 1).mean().round(3), "with two topics; eligible pairs", P["pairs"]["chance"].mean().round(0)); print(P["hit"][["any pair", "count", "chance", "graph", *g]].mean().round(3)); rng = np.random.default_rng(2)
    R = pd.DataFrame([dict(contrast=f"{a} - {b}", **L.flip(P["hit"][a] - P["hit"][b], rng)) for a, b in ((g[0], "chance"), (g[1], "chance"), ("chance", "count"))]); R.round(4).to_csv(L.OUT / "filed_tests.csv", index=False); print(R.round(4).to_string())
