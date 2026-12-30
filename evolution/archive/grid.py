"""Part 3: a small model files each article under a grid given beforehand. Design in PROTOCOL.md.
Usage: python evolution/archive/grid.py code /folder | score /folder
"""
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

import find as F
import run as E
from free_api import Free

SOURCE, DAYS, FILE, PART = "globalvoices", 7, F.HERE / "out/grid_codes.json", 40
SYS = "You are an archivist in a newsroom. You file press articles under a fixed list of topics."
ASK = "For each numbered article, give every topic of the list that applies: the countries it is about, and its main themes. Use only names of the list, copied exactly. Give an empty list if none applies."


def base(folder):
    ws = [w for w in F.windows(folder, SOURCE, DAYS) if any(r["kind"] for r in w["R"])]; return ws, sorted({c for z in ws[0]["cats"] for c in z})


def code(folder):
    ws, names = base(folder); A = {}; ok = set(names); done = json.loads(FILE.read_text(encoding="utf-8")) if FILE.exists() else {}
    for w in ws:
        A.update({i: f"{t} | {l}" for i, t, l in zip(w["y"].id, w["y"].title, w["y"].lead)})
    api = Free("gemma4-26b-moe", F.HERE / "cache/gemma4_26b_moe", 6000); print(len(A), "articles,", len(names), "topics", flush=True)
    for attempt in range(3):
        ids = sorted(i for i in A if i not in done); ids = [ids[k] for k in np.random.default_rng(attempt).permutation(len(ids))]
        def one(b):
            a = E.R.parse(api.chat(SYS, "TOPICS\n" + "; ".join(names) + "\n\n" + ASK + "\n\nARTICLES\n" + "\n".join(f"{k + 1}. {A[i]}" for k, i in enumerate(b))
                                   + '\n\nReturn JSON with all numbers: {"1": ["topic", ...], "2": [], ...}', f"grid{attempt}"))
            return {i: [t for t in a[str(k + 1)] if t in ok] for k, i in enumerate(b) if isinstance(a.get(str(k + 1)), list)} if len(a) == len(b) else {}
        with ThreadPoolExecutor(int(os.environ.get("WORKERS", 4))) as ex:
            for f in [ex.submit(one, ids[k:k + PART]) for k in range(0, len(ids), PART)]:
                try:
                    done.update(f.result())
                except Exception as e:
                    print("failed", type(e).__name__, str(e)[:120], flush=True)
        FILE.write_text(json.dumps(done, sort_keys=True), encoding="utf-8"); print("attempt", attempt, "left", sum(i not in done for i in A), flush=True)


def by_word(y, names):
    short = {n: re.compile(r"\b" + re.escape(re.sub(r"\s*\(.*\)", "", n)) + r"\b", re.I) for n in names}
    return [{n for n, p in short.items() if p.search(t)} for t in y.title + " | " + y.lead]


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
    {"code": code, "score": score}[sys.argv[1]](sys.argv[2])
