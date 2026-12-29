"""Build the GitHub Pages site: one HTML file per page at the root, from reproduction/site/*.html.

Each source file holds the body of one page. {{NAME}} is replaced by a drawing made here.
Usage: python reproduction/build_site.py
"""
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

from recompute_from_explorer import assign, coverage, edge_set, load

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
# file, menu label, title, one-sentence introduction; None starts a group
PAGES = [
    ("index", "Overview", "How much of a graph survives an LLM summary?", None),
    ("guide", "Explained simply", "The whole project, explained simply",
     "No background needed. This page explains with drawings what the paper asks, how it measures the answer, and what we found."),
    (None, "Results", None, None),
    ("new-model", "Summarize or list?", "The prompt drives most of the loss",
     "The same experiment on a current model, with the paper's prompt and with one that asks for every relation."),
    ("order", "Order in the prompt", "What comes first survives better",
     "Does a theme keep more of its relations because it is listed first in the prompt?"),
    ("reproduction", "Reproducing the paper", "What we could reproduce",
     "The paper's own numbers, checked from its published tables and graphs."),
    ("studies", "Exploratory studies", "Simpler explanations we tested",
     "Checks that need no new model call: random draws, thresholds, chance levels and repeated prompts."),
    (None, "Reference", None, None),
    ("method", "Limits and method", "Limits and method", "What these results do not cover, and how to run everything again."),
]
SOURCE = ('An independent check of <a href="https://neurips.cc/virtual/2026/164818"><em>From Structure Explicitation to '
          'Abstraction in LLM Processing of Knowledge Graphs</em></a> by Max Marian and Subati Abulikemu '
          '(<a href="https://github.com/dr-macro/structure-to-abstraction">original code</a>). This site is not by the authors.')

# ------------------------------------------------ the small invented example
W, H = 400, 300
POS = {"Drought": (80, 28), "Harvest": (80, 108), "Fuel prices": (250, 28), "Transport costs": (290, 108),
       "Food prices": (171, 190), "Family budgets": (171, 270)}
SRC = [("Drought", "Harvest"), ("Harvest", "Food prices"), ("Fuel prices", "Transport costs"),
       ("Transport costs", "Food prices"), ("Fuel prices", "Food prices"), ("Food prices", "Family budgets")]
LOST = {("Fuel prices", "Transport costs"), ("Transport costs", "Food prices")}
NEW = ("Fuel prices", "Family budgets")


def half(n):
    return len(n) * 3.8 + 11, 16


def tip(a, b):
    """Point where the line a -> b meets the box of b, a little outside it."""
    (x0, y0), (x1, y1), (w, h) = POS[a], POS[b], half(b)
    dx, dy = x0 - x1, y0 - y1
    t = min((w + 4) / abs(dx) if dx else 9, (h + 4) / abs(dy) if dy else 9)
    return x1 + dx * t, y1 + dy * t


def small_graph(edges, label, hide=()):
    """edges: {(a, b): 'kept' | 'lost' | 'new'}"""
    s = ""
    for (a, b), k in edges.items():
        if (a, b) == NEW:
            d = "M 303 28 C 410 40, 410 255, 239 270"
        else:
            x, y = tip(a, b)
            d = f"M {POS[a][0]} {POS[a][1]} L {x:.1f} {y:.1f}"
        s += f'<path class="e {k}" d="{d}" marker-end="url(#a-{k})"/>'
    for n, (x, y) in POS.items():
        w, h = half(n)
        c = " gone" if n in hide else ""
        s += (f'<g class="n{c}"><rect x="{x-w:.1f}" y="{y-h}" width="{2*w:.1f}" height="{2*h}" rx="8"/>'
              f'<text x="{x}" y="{y+5}" text-anchor="middle">{n}</text></g>')
    return f'<svg class="mini" viewBox="0 0 {W} {H}" role="img" aria-label="{label}">{s}</svg>'


MARKERS = '<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>' + "".join(
    f'<marker id="a-{k}" class="m {k}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" '
    f'orient="auto-start-reverse"><path d="M0 0L10 5L0 10z"/></marker>' for k in ("kept", "lost", "new")) + "</defs></svg>"


# ------------------------------------------------ drawings of the real graphs
def cloud(pos, back, front, label, w=400, h=400, r=2.2):
    P = np.array(pos) * [w - 20, h - 20] + 10
    seg = lambda E: "".join(f"M{P[a][0]:.0f} {P[a][1]:.0f}L{P[b][0]:.0f} {P[b][1]:.0f}" for a, b in E)
    dots = "".join(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}"/>' for x, y in P)
    return (f'<svg class="cloud" viewBox="0 0 {w} {h}" role="img" aria-label="{label}">'
            f'<path class="back" d="{seg(back)}"/><path class="front" d="{seg(front)}"/>{dots}</svg>')


def column(xs, ys, title, top, label):
    """One small line chart for the 'why a peak' trio."""
    w, h, l, r, t, b = 300, 220, 14, 14, 26, 44
    X = lambda i: l + 14 + i * (w - l - r - 28) / (len(xs) - 1)
    Y = lambda v: h - b - v / top * (h - t - b)
    s = f'<line x1="{l}" x2="{w-r}" y1="{h-b}" y2="{h-b}" stroke="var(--line)"/>'
    s += f'<polyline fill="none" stroke="var(--published)" stroke-width="2" points="{" ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(ys))}"/>'
    k = int(np.argmax(ys))
    for i, v in enumerate(ys):
        s += f'<circle cx="{X(i):.1f}" cy="{Y(v):.1f}" r="4.5" fill="var(--published)" stroke="var(--bg)" stroke-width="2"/>'
        s += f'<text x="{X(i):.1f}" y="{h-b+18}" text-anchor="middle">{xs[i]}</text>'
        if i in (0, k, len(ys) - 1):
            s += f'<text class="t" x="{X(i):.1f}" y="{Y(v)-10:.1f}" text-anchor="middle">{100*v:.0f}%</text>'
    s += f'<text x="{w/2}" y="{h-6}" text-anchor="middle">Nodes in the source graph</text>'
    return f'<figure class="chart"><h3>{title}</h3><svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">{s}</svg></figure>'


def bars(rows, top):
    return '<div class="bars">' + "".join(
        f'<div><span>{n}</span><i style="width:calc((100% - 13rem)*{v/top:.3f})"></i><b>{v}%</b></div>' for n, v in rows) + "</div>"


def drawings(scores):
    P = load()
    D = {"MARKERS": MARKERS}
    allk = {e: "kept" for e in SRC}
    after = {e: "kept" for e in SRC if e not in LOST} | {NEW: "new"}
    cmp_ = {e: "lost" if e in LOST else "kept" for e in SRC} | {NEW: "new"}
    D["EX_SOURCE"] = small_graph(allk, "Source graph: six boxes joined by six arrows")
    D["EX_AFTER"] = small_graph(after, "Graph redrawn from the summary: four of the six arrows, plus one new arrow",
                                hide={"Transport costs"})
    D["EX_COMPARE"] = small_graph(cmp_, "Comparison: four arrows kept, two lost through transport costs, one added from "
                                        "fuel prices to family budgets")
    # 128-node source graph, relations kept under each prompt
    g1 = P["data/s4g32.json"]["g1"]
    E = edge_set(g1["edges"])
    kept = json.loads((HERE / "out_rerun/kept_edges.json").read_text())
    for name, c in (("REAL_SUMMARY", "paper"), ("REAL_LIST", "exhaustive_1000")):
        K = {tuple(e) for e in kept[c]}
        D[name] = cloud(g1["pos"], E - K, K, f"{len(K)} of {len(E)} relations kept")
        D[name + "_N"] = f"{len(K)} of {len(E)}"
    # the big map, with what one 32-node graph recovers of it after the round trip
    g0, c = P["data/g0.json"], P["data/s4g8.json"]
    e0 = np.array(sorted(edge_set(g0["edges"])))
    rep = c["reps"][0]
    b = assign(rep["m_g0_g2s"]["ab"], 45)
    adj = edge_set(rep["g2s"]["edges"])
    hit = [tuple(e) for e in e0 if b[e[0]] >= 0 and b[e[1]] >= 0 and b[e[0]] != b[e[1]]
           and (min(b[e[0]], b[e[1]]), max(b[e[0]], b[e[1]])) in adj]
    assert abs(len(hit) / len(e0) - coverage(e0, b, adj, len(rep["g2s"]["labels"]))) < 1e-9
    D["BIG_MAP"] = cloud(g0["pos"], {tuple(e) for e in e0} - set(hit), hit,
                         f"Reference map: {len(hit)} of {len(e0)} relations recovered", w=820, h=460, r=1.6)
    D["BIG_MAP_N"] = f"{len(hit)} of its {len(e0):,}"
    # why there is a best size: published run, four themes
    cov = pd.read_csv(HERE / "out/g1_coverage.csv").query("Nscope == 4").sort_values("nodes")
    pub = scores[(scores.cond == "published") & (scores.s == 4)].groupby("N")[["rec", "cov"]].mean()
    xs = [int(n) for n in pub.index]
    D["WHY_PEAK"] = ('<div class="trio">'
                     + column(xs, list(cov["cov"]), "1. Bigger graphs cover more of the map", .3, "Coverage rises from 10% to 23%")
                     + column(xs, list(pub.rec), "2. But less of them survives", 1.15, "Share surviving falls from 92% to 6%")
                     + column(xs, list(pub["cov"]), "3. So the best result is in between", .16,
                              "Share of the map recovered peaks at 32 nodes") + "</div>")
    D["ORDER_BARS"] = bars([("Listed first", 47), ("Second", 39), ("Third", 34), ("Last", 25)], 55)
    return D


# ------------------------------------------------ pages
def menu(cur):
    out, op = "", False
    for f, label, *_ in PAGES:
        if f is None:
            out += ("</ul>" if op else "") + f"<p>{label}</p><ul>"
            op = True
        else:
            if not op:
                out += "<ul>"; op = True
            here = ' aria-current="page"' if f == cur else ""
            out += f'<li><a href="{f}.html"{here}>{label}</a></li>'
    return out + '<li><a href="dashboard/graph_linkage_explorer.html">Graph explorer</a></li></ul>'


def main():
    d = pd.read_csv(HERE / "out_rerun/scores.csv")
    g = (d.groupby(["cond", "s", "N"])
         .agg(cov=("cov", "mean"), lo=("cov", "min"), hi=("cov", "max"), rec=("rec", "mean"))
         .reset_index().round(4))
    data = {c: x.drop(columns="cond").to_dict("records") for c, x in g.groupby("cond")}
    (ROOT / "assets/data.js").write_text("const D=" + json.dumps(data) + ";\n")
    D = drawings(d)
    real = [p for p in PAGES if p[0]]
    for i, (f, label, title, intro) in enumerate(real):
        body = (HERE / "site" / f"{f}.html").read_text(encoding="utf-8")
        body = re.sub(r"\{\{(\w+)\}\}", lambda m: D[m[1]], body)
        nxt = (f'<a class="next" href="{real[i+1][0]}.html">Next: {real[i+1][1]}</a>' if i + 1 < len(real) else
               '<a class="next" href="index.html">Back to the overview</a>')
        js = '<script src="assets/data.js"></script><script src="assets/site.js"></script>' if 'id="c1"' in body else ""
        head = title if f == "index" else f"{title} | Graphs and LLM summaries"
        lead = f'<p class="lead">{intro}</p>' if intro else ""
        (ROOT / f"{f}.html").write_text(f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{head}</title>
<meta name="description" content="{intro or 'Independent reproduction of a paper on what LLM summaries keep of a knowledge graph, with new tests on a current model.'}">
<link rel="stylesheet" href="assets/site.css"></head><body>
<a class="skip" href="#main">Skip to content</a>
<div class="shell">
<nav class="side" aria-label="Pages"><a class="brand" href="index.html">Graphs and LLM summaries</a>{menu(f)}</nav>
<details class="top"><summary>Menu: {label}</summary><nav aria-label="Pages">{menu(f)}</nav></details>
<main id="main"><h1>{title}</h1>
{lead}
{body}
<p class="pager">{nxt}</p>
<footer>{SOURCE}</footer></main></div>{js}</body></html>
""", encoding="utf-8")
        print(f"{f}.html", (ROOT / f"{f}.html").stat().st_size // 1000, "kB")


if __name__ == "__main__":
    main()
