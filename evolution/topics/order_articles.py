"""Does the first subject of a real press review survive better? Repeats the prompt-order test on real articles. Design in PROTOCOL.md, part 3.
Usage: python evolution/topics/order_articles.py mock /folder
       python evolution/topics/order_articles.py run /folder --writer MODEL --readers MODEL MODEL [--reviews 2]
       python evolution/topics/order_articles.py analyse
"""
import argparse
import json
import re
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

import choose as C
import run as E
from build import has, texts
from find_topics import load
from free_api import Free

ORDERS = [[0, 1, 3, 2], [1, 2, 0, 3], [2, 3, 1, 0], [3, 0, 2, 1]]          # each subject takes each place once
REVIEWS, PER = 24, 6
TASK = ("Below are the headlines and first words of 24 press articles. Using ONLY them, write a brief of 130-160 words that sums up the news, for a reader who will "
        "not see the articles.")


def reviews(folder, n):
    wins = json.loads((C.HERE.parent / "articles/out/windows.json").read_text(encoding="utf-8")); d = load(folder).set_index("id"); T = texts(folder)
    rng = np.random.default_rng(2027); out, used = [], set()
    for i in rng.permutation(len(wins)):
        w = wins[i]; ids = [a for _, a in w["articles"] if a not in used]
        if len(ids) < 24:
            continue
        low = d.loc[ids, "low"]; sets = {t["topic"]: set(np.array(ids)[has(low, t["names"])]) for t in w["topics"] if t["kind"] != "absent"}
        names = sorted(sets, key=lambda t: rng.random()); blocks = []
        for t in names:
            own = sorted(sets[t] - set().union(*[sets[o] for o in names if o != t]))         # articles that name no other followed topic
            if len(own) >= PER and len(blocks) < 4:
                blocks.append((t, [own[j] for j in rng.permutation(len(own))[:PER]]))
        if len(blocks) == 4:
            used |= {a for _, b in blocks for a in b}
            out.append(dict(id=int(w["id"]), blocks=[t for t, _ in blocks], ids=[b for _, b in blocks], texts=[[T[a] for a in b] for _, b in blocks], read=[int(x) for x in rng.permutation(24)]))
        if len(out) == n:
            break
    return out


def read_prompt(r, brief):
    A = [x for b in r["texts"] for x in b]
    return ("For each numbered article, say whether the brief reports its specific news: \"yes\" if a statement of the brief clearly comes from this article, \"no\" otherwise. "
            "Naming the same country or person is not enough.\n\nARTICLES\n" + "\n".join(f"{i + 1}. {A[j]}" for i, j in enumerate(r["read"])) + "\n\nBRIEF\n" + brief
            + '\n\nReturn JSON with all 24 numbers: {"1": "yes", "2": "no", ...}')


class Mock:
    def chat(self, system, user, tag):
        rng = np.random.default_rng(abs(hash(tag)) % 2**32); L = re.findall(r"^- (.+)$", user, flags=re.M)
        if system == E.WRITE_SYS:
            text = json.dumps({"brief": " ## ".join(x for i, x in enumerate(L) if rng.random() < (.7 if i < 6 else .4))})
        else:
            b = user.split("\n\nBRIEF\n")[1]; A = re.findall(r"^\d+\. (.+)$", user.split("\n\nBRIEF\n")[0], flags=re.M)
            text = json.dumps({str(i + 1): "yes" if json.dumps(a)[1:-1] in json.dumps(b) else "no" for i, a in enumerate(A)})
        return dict(text=text, finish="stop")


def one(writer, readers, name, r, o):
    L = [x for b in ORDERS[o] for x in r["texts"][b]]; tag = f"{name}_order_r{r['id']}_o{o}"
    x = writer.chat(E.WRITE_SYS, TASK + "\n\n" + "\n".join("- " + t for t in L) + '\n\nReturn JSON: {"brief": "<the brief>"}', tag); b = E.R.parse(x).get("brief") or x["text"]; b = str(b); out = []
    for rn, rd in readers.items():
        a = E.R.parse(rd.chat(E.READ_SYS, read_prompt(r, b), f"read_{rn}_{tag}"))
        for i, j in enumerate(r["read"]):
            out.append(dict(writer=name, reader=rn, review=r["id"], order=o, block=j // PER, place=ORDERS[o].index(j // PER) + 1, ok=len(a) == 24 and x["finish"] == "stop",
                            kept=str(a.get(str(i + 1), "no")).lower().startswith("yes"), words=len(b.split())))
    return out


def run(R, writer, name, readers, out):
    res = []
    with ThreadPoolExecutor(4) as ex:
        for k, f in [((r["id"], o), ex.submit(one, writer, readers, name, r, o)) for r in R for o in range(4)]:
            try:
                res += f.result()
            except Exception as e:
                print("failed", k, type(e).__name__, str(e)[:150])
    f = out / "order_readings.csv"; d = pd.DataFrame(res)
    if f.exists():
        old = pd.read_csv(f); d = pd.concat([old[old.writer != name], d])
    d.to_csv(f, index=False); analyse(out)


def analyse(out):
    d = pd.read_csv(out / "order_readings.csv"); print("incomplete rows", int((~d.ok).sum())); d = d[d.ok]; rng = np.random.default_rng(0); rows = []
    d["kept"] = d.kept.astype(float); print(d.groupby(["writer", "reader", "place"]).kept.mean().unstack().round(3), "\nwords", d.groupby("writer").words.mean().round())
    for (w, r), x in d.groupby(["writer", "reader"]):
        full = x.groupby("review").order.nunique(); x = x[x.review.isin(full[full == 4].index)]                   # every subject in every place
        k = x.groupby(["review", "place"]).kept.mean().unstack()
        rows += [dict(writer=w, reader=r, contrast=n, **E.test(k[p] - k[[q for q in (1, 2, 3, 4) if q != p]].mean(axis=1), rng)) for n, p in (("first - others", 1), ("last - others", 4))]
    t = pd.DataFrame(rows); t.round(4).to_csv(out / "order_tests.csv", index=False); print(t.round(3).to_string())


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["mock", "run", "analyse"]); ap.add_argument("folder", nargs="?"); ap.add_argument("--writer"); ap.add_argument("--readers", nargs="*")
    ap.add_argument("--reviews", type=int, default=REVIEWS); a = ap.parse_args()
    if a.cmd == "analyse":
        sys.exit(analyse(C.OUT))
    R = reviews(a.folder, a.reviews); print(len(R), "reviews", [r["blocks"] for r in R[:3]])
    if a.cmd == "mock":
        run(R, Mock(), "mock", {"r1": Mock()}, Path(tempfile.mkdtemp()))
    else:
        cache = C.HERE / "cache"; mk = lambda m: Free(m, cache / re.sub(r"\W+", "_", m)); run(R, mk(a.writer), a.writer, {r: mk(r) for r in a.readers}, C.OUT)
