"""Build index.html (the GitHub Page) from reproduction/page_template.html and the result tables.

Usage: python reproduction/build_page.py
"""
import json
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
d = pd.read_csv(HERE / "out_rerun/scores.csv")
g = (d.groupby(["cond", "s", "N"])
     .agg(cov=("cov", "mean"), lo=("cov", "min"), hi=("cov", "max"), rec=("rec", "mean"),
          rlo=("rec", "min"), rhi=("rec", "max"), k=("k", "mean"), edges=("g1_edges", "mean"),
          words=("words", "mean")).reset_index().round(4))
data = {c: x.drop(columns="cond").to_dict("records") for c, x in g.groupby("cond")}
studies = HERE / "exploratory.html"          # optional section, one <article> per study
t = (HERE / "page_template.html").read_text(encoding="utf-8")
t = t.replace("/*DATA*/null", json.dumps(data))
t = t.replace("<!--STUDIES-->", studies.read_text(encoding="utf-8") if studies.exists() else "")
(HERE.parent / "index.html").write_text(t, encoding="utf-8")
print("wrote index.html", len(t) // 1000, "kB")
