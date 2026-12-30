"""Part 3: a small model files each article under a grid given beforehand. Design in PROTOCOL.md.
Usage: python evolution/archive/grid.py code /folder | code_long /folder | score /folder | score_long /folder | own /folder | own_all /folder | wikinews /folder | score_own /folder
"""
import json
import os
import re
import sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

import find as F
import run as E
from free_api import Free

SOURCE, DAYS, FILE, PART = "globalvoices", 7, F.HERE / "out/grid_codes.json", 40
LONG, WORDS, FEW = F.HERE / "out/grid_codes_long.json", 150, 12
SYS = "You are an archivist in a newsroom. You file press articles under a fixed list of topics."
ASK = "For each numbered article, give every topic of the list that applies: the countries it is about, and its main themes. Use only names of the list, copied exactly. Give an empty list if none applies."


def base(folder):
    ws = [w for w in F.windows(folder, SOURCE, DAYS) if any(r["kind"] for r in w["R"])]; return ws, sorted({c for z in ws[0]["cats"] for c in z})


def spaced(ws, n=24):
    return [ws[i] for i in np.linspace(0, len(ws) - 1, n).round().astype(int)]


def texts(folder, ids):
    """First words of the body of each article, read again from the corpus."""
    out = {}
    for f in sorted(Path(folder).glob("by-*.csv.gz")):
        d = pd.read_csv(f, usecols=["id", "source_id", "title", "text"]); d = d[(d.source_id == SOURCE) & d.id.isin(ids)]
        out.update({i: f"{t} | {' '.join(str(x).split()[:WORDS])}" for i, t, x in zip(d.id, d.title, d.text)})
    return out


def code(folder, long=False):
    FILE, PART = (LONG, FEW) if long else (globals()["FILE"], globals()["PART"])
    ws, names = base(folder); A = {}
    for w in spaced(ws) if long else ws:
        A.update({i: f"{t} | {l}" for i, t, l in zip(w["y"].id, w["y"].title, w["y"].lead)})
    A = texts(folder, set(A)) if long else A
    file_under(Free("gemma4-26b-moe", F.HERE / "cache/gemma4_26b_moe", 6000), A, names, FILE, PART, "grid" + ("long" if long else ""))


def file_under(api, A, names, FILE, PART, tag):
    ok = set(names); done = json.loads(FILE.read_text(encoding="utf-8")) if FILE.exists() else {}; print(len(A), "articles,", len(names), "topics", flush=True)
    for attempt in range(3):
        ids = sorted(i for i in A if i not in done); ids = [ids[k] for k in np.random.default_rng(attempt).permutation(len(ids))]
        def one(b):
            a = E.R.parse(api.chat(SYS, "TOPICS\n" + "; ".join(names) + "\n\n" + ASK + "\n\nARTICLES\n" + "\n".join(f"{k + 1}. {A[i]}" for k, i in enumerate(b))
                                   + '\n\nReturn JSON with all numbers: {"1": ["topic", ...], "2": [], ...}', f"{tag}{attempt}"))
            return {i: [t for t in a[str(k + 1)] if t in ok] for k, i in enumerate(b) if isinstance(a.get(str(k + 1)), list)} if len(a) == len(b) else {}
        with ThreadPoolExecutor(int(os.environ.get("WORKERS", 4))) as ex:
            for f in [ex.submit(one, ids[k:k + PART]) for k in range(0, len(ids), PART)]:
                try:
                    done.update(f.result())
                except Exception as e:
                    print("failed", type(e).__name__, str(e)[:120], flush=True)
                n = locals().get("n", 0) + 1
                if n % 100 == 0:
                    FILE.write_text(json.dumps(done, sort_keys=True), encoding="utf-8"); print(n, len(done), flush=True)
        FILE.write_text(json.dumps(done, sort_keys=True), encoding="utf-8"); print("attempt", attempt, "left", sum(i not in done for i in A), flush=True)


def by_word(y, names):
    short = {n: re.compile(r"\b" + re.escape(re.sub(r"\s*\(.*\)", "", n)) + r"\b", re.I) for n in names}
    return [{n for n, p in short.items() if p.search(t)} for t in y.title + " | " + y.lead]


def write_grid(api, heads, site, f, tag):
    for k in range(5):
        a = E.R.parse(api.chat(SYS, site + "\n\nSOME OF ITS HEADLINES\n" + "\n".join(heads)
                               + "\n\nWrite the fixed list of topics under which all its articles, past and future, will be filed: the countries and regions of the world it may cover, and broad themes. Between 150 and 300 short names, no duplicates."
                               + '\n\nReturn JSON: {"topics": ["...", ...]}', f"{tag}{k}"))
        g = sorted({t.strip() for t in a.get("topics", []) if isinstance(t, str) and t.strip()})
        if len(g) >= 100:
            f.write_text(json.dumps(g, ensure_ascii=False, indent=0), encoding="utf-8"); break


def own(folder, every=False):
    """Part 7: the model writes the grid from old headlines, then files the later windows under it."""
    ws, names = base(folder); full = ws; ws = spaced(ws)[1:]; old = ws[0]["d"].iloc[ws[0]["old"]].title; api = Free("gemma4-26b-moe", F.HERE / "cache/gemma4_26b_moe", 12000)
    heads = old.sample(400, random_state=0).tolist(); f = F.HERE / "out/own_grid.json"
    if not f.exists():
        write_grid(api, heads, "Global Voices is an international news site that reports what bloggers and citizens of many countries write.", f, "own")
    g = json.loads(f.read_text(encoding="utf-8")); print(len(g), "topics,", len(set(g) & set(names)), "with the name of an editors' topic:", "; ".join(g), flush=True)
    ws = [w for w in full if w["st"] >= ws[0]["st"]] if every else ws
    A = {i: f"{t} | {l}" for w in ws for i, t, l in zip(w["y"].id, w["y"].title, w["y"].lead)}; file_under(api, A, g, F.HERE / "out/grid_codes_own.json", PART, "own")


def wikinews(folder):
    """Part 9: the model's own grid on the other source, filed then scored."""
    from run import test as T
    ws = [w for w in F.windows(folder, "wikinews_en", DAYS) if any(r["kind"] for r in w["R"])][1:]; api = Free("gemma4-26b-moe", F.HERE / "cache/gemma4_26b_moe", 12000)
    f, codes = F.HERE / "out/own_grid_wikinews.json", F.HERE / "out/grid_codes_own_wikinews.json"
    if not f.exists():
        write_grid(api, ws[0]["d"].iloc[ws[0]["old"]].title.sample(400, random_state=0).tolist(), "Wikinews is a news site written by volunteers, which covers the news of the world.", f, "own_wikinews")
    g = json.loads(f.read_text(encoding="utf-8")); print(len(g), "topics:", "; ".join(g), flush=True)
    api = Free("qwen4-35b-moe", F.HERE / "cache/qwen4_35b_moe", 20000)                                     # gemma stopped answering
    file_under(api, {i: f"{t} | {l}" for w in ws for i, t, l in zip(w["y"].id, w["y"].title, w["y"].lead)}, g, codes, PART, "own_wikinews"); O = json.loads(codes.read_text(encoding="utf-8")); rows = []
    for w in ws:
        N, G = list(w["y"].names), [set(O.get(i, [])) for i in w["y"].id]
        for m, c in (("names", N), ("own grid", G), ("own grid+names", [a | set(b) for a, b in zip(G, N)])):
            for k in (10, 20):
                r, q, _, _ = F.scores(w, c, k); rows.append(dict(start=w["st"], method=m, n=k, recall=r, precision=q))
    d = pd.DataFrame(rows); d.round(4).to_csv(F.HERE / "out/grid_wikinews_windows.csv", index=False); print(d.groupby(["n", "method"])[["recall", "precision"]].mean().round(3)); rng = np.random.default_rng(0); t = []
    for k in (20, 10):
        for v in ("recall", "precision"):
            x = d[d.n == k].pivot(index="start", columns="method", values=v); t += [dict(topics=k, value=v, contrast=f"{a} - names", **T(x[a] - x["names"], rng)) for a in ("own grid", "own grid+names")]
    t = pd.DataFrame(t); t.round(4).to_csv(F.HERE / "out/grid_wikinews_tests.csv", index=False); print(t.round(3).to_string())


def score_own(folder):
    from run import test as T
    ws, names = base(folder); S, O = (json.loads(f.read_text(encoding="utf-8")) for f in (FILE, F.HERE / "out/grid_codes_own.json")); rows = []; rng = np.random.default_rng(0); t = []
    first = spaced(ws)[1]["st"]
    for w in ws:
        if w["st"] < first or np.mean([i in O for i in w["y"].id]) < .98:
            continue
        for m, c in (("names", list(w["y"].names)), ("editors' grid", [set(S.get(i, [])) for i in w["y"].id]), ("own grid", [set(O.get(i, [])) for i in w["y"].id])):
            for k in (10, 20):
                r, g, _, _ = F.scores(w, c, k); rows.append(dict(start=w["st"], method=m, n=k, recall=r, precision=g))
    d = pd.DataFrame(rows); d.round(4).to_csv(F.HERE / "out/grid_own_windows.csv", index=False); print(d.groupby(["n", "method"])[["recall", "precision"]].mean().round(3))
    for k in (20, 10):
        for v in ("recall", "precision"):
            x = d[d.n == k].pivot(index="start", columns="method", values=v); t += [dict(topics=k, value=v, contrast=f"own grid - {b}", **T(x["own grid"] - x[b], rng)) for b in ("names", "editors' grid")]
    t = pd.DataFrame(t); t.round(4).to_csv(F.HERE / "out/grid_own_tests.csv", index=False); print(t.round(3).to_string())


def score_long(folder):
    from run import test as T
    ws, names = base(folder); S, L = (json.loads(f.read_text(encoding="utf-8")) for f in (FILE, LONG)); rows = []; n = {k: np.zeros(3) for k in ("short", "long")}
    for w in spaced(ws):
        ids = list(w["y"].id)
        if np.mean([i in L for i in ids]) < .98:
            continue
        true = [z & set(names) for z in w["y"].id.map(dict(zip(w["d"].id, w["cats"])))]
        for m, C in (("short", S), ("long", L)):
            G = [set(C.get(i, [])) for i in ids]; n[m] += [sum(len(a & b) for a, b in zip(G, true)), sum(map(len, true)), sum(map(len, G))]
            for k in (10, 20):
                r, g, _, _ = F.scores(w, G, k); rows.append(dict(start=w["st"], method=m, n=k, recall=r, precision=g))
    d = pd.DataFrame(rows); d.round(4).to_csv(F.HERE / "out/grid_long_windows.csv", index=False); rng = np.random.default_rng(0)
    for m, (h, t, g) in n.items():
        print(f"{m}: {h / t:.2f} of the editors' topics found, {h / g:.2f} of the topics given are theirs")
    print(d.groupby(["n", "method"])[["recall", "precision"]].mean().round(3)); t = []
    for k in (20, 10):
        for v in ("recall", "precision"):
            x = d[d.n == k].pivot(index="start", columns="method", values=v); t.append(dict(topics=k, value=v, **T(x["long"] - x["short"], rng)))
    t = pd.DataFrame(t); t.round(4).to_csv(F.HERE / "out/grid_long_tests.csv", index=False); print(t.round(3).to_string())


def score(folder):
    from run import test as T
    ws, names = base(folder); codes = json.loads(FILE.read_text(encoding="utf-8")); rows = []; hit = tot = said = 0
    for w in ws:
        y = w["y"]; G = [set(codes.get(i, [])) for i in y.id]; X = by_word(y, names); N = list(y.names); true = [z & set(names) for z in y.id.map(dict(zip(w["d"].id, w["cats"])))]
        hit += sum(len(a & b) for a, b in zip(G, true)); tot += sum(map(len, true)); said += sum(map(len, G))
        for m, c in (("names", N), ("grid", G), ("grid by word", X), ("grid+names", [a | b for a, b in zip(G, N)])):
            for n in (10, 20):
                r, g, top, _ = F.scores(w, c, n); rows.append(dict(start=w["st"], method=m, n=n, recall=r, precision=g, ceiling=top))
    d = pd.DataFrame(rows); d.round(4).to_csv(F.HERE / "out/grid_windows.csv", index=False); print(f"filing against the editors: {hit / tot:.2f} of their topics found, {hit / said:.2f} of the topics given are theirs")
    print(d.groupby(["n", "method"])[["recall", "precision", "ceiling"]].mean().round(3)); rng = np.random.default_rng(0); t = []
    for n in (20, 10):
        k = d[d.n == n].pivot(index="start", columns="method", values="recall"); t += [dict(topics=n, contrast=f"{a} - {b}", **T(k[a] - k[b], rng)) for a, b in (("grid", "names"), ("grid", "grid by word"), ("grid+names", "names"))]
    t = pd.DataFrame(t); t.round(4).to_csv(F.HERE / "out/grid_tests.csv", index=False); print(t.round(3).to_string())


if __name__ == "__main__":
    {"code": code, "code_long": lambda f: code(f, True), "score": score, "own": own, "wikinews": wikinews, "own_all": lambda f: own(f, True), "score_own": score_own, "score_long": score_long}[sys.argv[1]](sys.argv[2])
