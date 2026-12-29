"""Part 5: a small model codes the topics of each article, a program counts them. Design in PROTOCOL.md.
Usage: python evolution/topics/tags.py code /folder dev | test --model MODEL
       python evolution/topics/tags.py score /folder dev | test
"""
import argparse
import json
import re
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

import choose as C
import run as E
from free_api import Free

SYS = "You are an archivist in a newsroom. You file press articles under topics so that a colleague can later find every article on the same subject."
ASK = ("For each numbered article below, give 3 to 6 topics under which you would file it: the country or region, the people and organisations that matter, the event if it has a usual name, "
       "and one or two general subjects (such as Health, Aviation, Football). Use short, usual names in English, always the same name for the same thing, the country and not the adjective "
       "(France, not French), and the full name of a person.")
FILE = C.OUT / "tags.json"
PART = 20


def needed(folder, part):
    out = {}
    for days in (14, 7):
        for _, y, *_ in C.windows(folder, days, part):
            out.update({i: f"{t} | {' '.join(str(l).split()[:25])}" for i, t, l in zip(y.id, y.title, y.lead)})
    return out


def code(folder, part, model):
    done = json.loads(FILE.read_text(encoding="utf-8")) if FILE.exists() else {}; A = needed(folder, part); api = Free(model, C.HERE / "cache" / re.sub(r"\W+", "_", model))
    for attempt in range(3):
        ids = sorted(i for i in A if i not in done); ids = [ids[k] for k in np.random.default_rng(attempt).permutation(len(ids))]
        def one(b):
            x = api.chat(SYS, ASK + "\n\n" + "\n".join(f"{k + 1}. {A[i]}" for k, i in enumerate(b)) + '\n\nReturn JSON with all numbers: {"1": ["topic", ...], "2": [...], ...}', f"tags{attempt}")
            a = E.R.parse(x)
            return {i: [str(t).strip() for t in a[str(k + 1)]][:8] for k, i in enumerate(b) if isinstance(a.get(str(k + 1)), list)} if len(a) == len(b) else {}
        with ThreadPoolExecutor(4) as ex:
            for f in [ex.submit(one, ids[k:k + PART]) for k in range(0, len(ids), PART)]:
                try:
                    done.update(f.result())
                except Exception as e:
                    print("failed", type(e).__name__, str(e)[:120])
        FILE.write_text(json.dumps(done, ensure_ascii=False, sort_keys=True), encoding="utf-8")
    print(part, len(A), "articles,", sum(i not in done for i in A), "not coded")


def coded(y, tags, both=False):
    y = y.copy(); y["names"] = [set(tags.get(i, [])) | (set(n) if both else set()) for i, n in zip(y.id, y.names)]
    return y


def score(folder, part):
    tags = json.loads(FILE.read_text(encoding="utf-8")); rows, show = [], []; rng = np.random.default_rng(0)
    for days in (14, 7):
        for st, y, q, vol, R, _ in C.windows(folder, days, part):
            for v, yy in (("names", y), ("coded", coded(y, tags)), ("both", coded(y, tags, True))):
                c = C.candidates(yy, q, vol)
                for m, C.N in (("mixed", 10), ("mixed", 20), ("ceiling", 0)):
                    r, g, n, k = C.score(C.pick(c, m), R, m); rows.append(dict(days=days, start=st, source=v, method=f"{m}{C.N or ''}", recall=r, precision=g, changes=n, chosen=k))
                if v == "both":
                    C.N = 20; show.append((days, st, [f"{x['name']} ({C.direction(x, 'mixed')})" for x in C.pick(c, "mixed")], [r["name"] + " " + r["kind"] for r in R if r["kind"]]))
    d = pd.DataFrame(rows); d.round(4).to_csv(C.OUT / f"{part}_coded_windows.csv", index=False); print(d.groupby(["days", "method", "source"])[["recall", "precision", "changes", "chosen"]].mean().round(3)); T = []
    for days, m in ((14, "mixed20"), (7, "mixed20"), (14, "mixed10"), (7, "mixed10")):
        t = d[(d.days == days) & (d.method == m)].pivot(index="start", columns="source", values="recall").dropna()
        T += [dict(days=days, method=m, contrast=f"{o} - names", **E.test(t[o] - t.names, rng)) for o in ("coded", "both")]
    T = pd.DataFrame(T); T.round(4).to_csv(C.OUT / f"{part}_coded_tests.csv", index=False); print(T.round(3).to_string())
    for x in show[:4]:
        print(x)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd"); ap.add_argument("folder"); ap.add_argument("part"); ap.add_argument("--model", default="gemma4-26b-moe"); a = ap.parse_args()
    code(a.folder, a.part, a.model) if a.cmd == "code" else score(a.folder, a.part)
