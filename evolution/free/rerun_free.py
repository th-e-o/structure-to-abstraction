"""Part 4 of ../topics/PROTOCOL.md: the two earlier studies with free models. Same prompts and tests.
Usage: python evolution/free/rerun_free.py graphs|articles /folder --writer MODEL --readers MODEL MODEL [--n 2] [--mock]
       python evolution/free/rerun_free.py graphs|articles --analyse
"""
import argparse
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent / "articles")]
import run as E
import run_articles as A
from free_api import Free

WINS = json.loads((A.OUT / "windows.json").read_text(encoding="utf-8"))


def brief_of(x):
    b = E.R.parse(x).get("brief") or x["text"]
    return b if isinstance(b, str) else json.dumps(b, ensure_ascii=False)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("study", choices=["graphs", "articles"]); ap.add_argument("folder", nargs="?"); ap.add_argument("--writer"); ap.add_argument("--readers", nargs="*")
    ap.add_argument("--n", type=int, default=999); ap.add_argument("--mock", action="store_true"); ap.add_argument("--analyse", action="store_true"); a = ap.parse_args()
    out = HERE / "out"; G = a.study == "graphs"
    if not a.analyse:
        if a.mock:
            import tempfile
            out = Path(tempfile.mkdtemp()); mk = lambda m: E.Mock() if G else A.Mock(WINS)
        else:
            mk = lambda m: Free(m, HERE / "cache" / re.sub(r"\W+", "_", m))
        W, RD = mk(a.writer), {r: mk(r) for r in a.readers}
        if G:
            jobs = [(g, c, None) for g in range(min(a.n, E.GRAPHS)) for c in ("snapshots", "log")]
        else:
            from build import texts
            T = texts(a.folder); jobs = [(w["id"], c, o) for w in WINS[:a.n] for c in ("articles", "log") for o in ("fwd", "rev")]

        def one(j):
            i, c, o = j; res = []
            tag = f"luna_{c}_g{i}" if G else f"luna_w{i}_{c}_{o}"
            p = E.write_prompt(E.graph(i), c) if G else A.write_prompt(WINS[i], c, o, T)
            x = W.chat(E.WRITE_SYS, p, tag); b = brief_of(x)
            for rn, r in RD.items():
                y = r.chat(E.READ_SYS, E.read_prompt(b) if G else A.read_prompt(WINS[i], b), f"read_{rn}_{tag}"); ans = E.R.parse(y); n = 64 if G else len(WINS[i]["topics"])
                res.append(dict(writer=a.writer, reader=rn, cond=c, ok=x["finish"] == "stop" and len(ans) == n, words=len(b.split()), brief=b, answers=ans, **(dict(g=i) if G else dict(window=i, order=o))))
            return res
        res = []
        with ThreadPoolExecutor(int(os.environ.get("WORKERS", 4))) as ex:
            for j, f in [(j, ex.submit(one, j)) for j in jobs]:
                try:
                    res += f.result()
                except Exception as e:
                    print("failed", j, type(e).__name__, str(e)[:150])
        f = out / f"{a.study}_readings.json"; old = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
        f.write_text(json.dumps([o for o in old if o["writer"] != a.writer] + res, ensure_ascii=False), encoding="utf-8")
    res = json.loads((out / f"{a.study}_readings.json").read_text(encoding="utf-8")); print(len(res), "readings,", sum(not x["ok"] for x in res), "incomplete, words", round(np.mean([x["words"] for x in res])))
    res = [x for x in res if x["ok"]]; d = E.table(res) if G else A.table(res, WINS); rng = np.random.default_rng(0); rows = []
    v = "kept" if G else "reported"; r = d[d.type != "stable"].groupby(["writer", "reader", "cond", "type"])[v].mean() if G else d[d.kind.isin(list(A.FLIP))].groupby(["writer", "reader", "cond", "kind"])[v].mean()
    print(r.unstack().round(3)); r.unstack().round(4).to_csv(out / f"{a.study}_rates.csv")
    for (w, rd), x in d.groupby(["writer", "reader"]):
        if G:
            con, tot = {}, {}
            for c in ("snapshots", "log"):
                k, tot[c] = E.contrasts(d, w, c, rd); con.update({f"{c}, {n}": z for n, z in k.items()})
            con["all changes, log - snapshots"] = tot["log"] - tot["snapshots"]
        else:
            con = {k: z for k, z in A.contrasts(d, w, rd).items() if not k.startswith("B3")}
        rows += [dict(writer=w, reader=rd, contrast=k, **E.test(z.dropna(), rng)) for k, z in con.items()]
    t = pd.DataFrame(rows); t.round(4).to_csv(out / f"{a.study}_tests.csv", index=False); print(t.round(3).to_string())


main()
