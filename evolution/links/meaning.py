"""Does a title that holds two topics state a relation between them? Two free models read, blind. Usage: meaning.py TITLES.pkl CACHE_FOLDER MODEL"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parents[1]))
import links as L
from free_api import Free

SYS = "You read news headlines. For each one, two topics are given. Answer Y if the headline itself states or clearly implies a relation between the two topics (one affects, causes, targets, trades with, negotiates with, or depends on the other). Answer N if it only names both, side by side or as separate news. Reply with a JSON object only: {\"1\": \"Y\", \"2\": \"N\", ...}"


def sample(path):
    d, M, wk, half, src = L.load(path); O, E, m, N = (x.sum(1) for x in L.counts(M, wk, half, src)); r = np.random.default_rng(5); out = []
    for t in range(2, len(O)):
        v = L.view(O, E, m, N, t); ok = np.flatnonzero(v["ok"]); a = L.bh(v["pz"][ok]); rise = ok[a & (v["chance"][ok] > 0)]; calm = ok[~a & (v["pz"][ok] > .2) & (O[t][L.IU][ok] > 0)]; n = 0
        for kind, ps in (("rise", rise), ("calm", r.permutation(calm))):
            for i in ps:
                if kind == "calm" and n <= 0:
                    break
                x, y = L.IU[0][i], L.IU[1][i]; f = np.flatnonzero((wk // 4 == t) & M[:, x] & M[:, y]); f = r.permutation(f)[:5 if kind == "rise" else 1]; n += len(f) if kind == "rise" else -len(f)
                out += [dict(kind=kind, t=t, pair=int(i), a=L.NAMES[x], b=L.NAMES[y], title=d.title[j]) for j in f]
    return [out[i] for i in r.permutation(len(out))]


if __name__ == "__main__":
    S = sample(sys.argv[1]); llm = Free(sys.argv[3], Path(sys.argv[2])); ans = []
    print(len(S), "titles", flush=True)
    for k in range(0, len(S), 20):
        b = S[k:k + 20]; r = llm.chat(SYS, "\n".join(f"{i + 1}. [{x['a']} / {x['b']}] {x['title']}" for i, x in enumerate(b)), "meaning")
        try:
            j = json.loads(re.search(r"\{.*\}", r["text"], re.S)[0])
        except (TypeError, ValueError):
            j = {}
        ans += [str(j.get(str(i + 1), "")).upper()[:1] for i in range(len(b))]; print(k, len(j), flush=True)
    D = pd.DataFrame([{k: x[k] for k in ("kind", "t", "a", "b")} for x in S]); D["answer"] = ans; D.to_csv(L.OUT / f"meaning_{sys.argv[3]}.csv", index=False); print(D.groupby("kind").answer.value_counts(normalize=True).round(3))
