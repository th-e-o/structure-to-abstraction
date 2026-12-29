"""Which changes disappear when an LLM summarises an evolving graph? Design in PROTOCOL.md.

Usage: python evolution/run.py estimate          no call, expected cost
       python evolution/run.py mock              no call, whole chain with a stand-in writer whose losses are known
       python evolution/run.py power             no call, smallest difference the design can see
       python evolution/run.py run [--graphs 2]  paid calls, resumable, stops at the limits below
       python evolution/run.py analyse
"""
import argparse
import importlib.util
import json
import re
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "reproduction"))
import rerun_tnl as R

from graphs import GRAPHS, TYPES, changes, graph, last_sign, log, random_selection, sentence, snapshots
from pool import PAIRS

OUT = HERE / "out"
MODELS = {"luna": ("gpt-6-luna", 0.10, 0.50, 1.0), "nano": ("gpt-5.4-nano", 0.20, 1.25, 0.7),
          "terra": ("gpt-6.1-terra", 1.00, 5.00, 1.2)}                     # name, $ per million in and out, limit in $
SUBSET, RECHECK = range(12), range(12)                                     # graphs of `all` and `template`; read twice
ALPHA = 0.0125

WRITE_SYS = "You are an analyst who writes clear, factual briefs. No preamble. Return strict JSON only."
INTRO = {"snapshots": "Below is a knowledge graph of macro-financial narratives in the press, month by month, for 8 months. Each line is a "
                      "relation stated in the news that month, with the number of articles that state it.",
         "log": "Below are the changes, over 8 months, in a knowledge graph of macro-financial narratives in the press. Each line is a relation "
                "stated in the news and what changed, with the number of articles that state it."}
DEFINED = (" A relation that is not listed in a month was not in the news that month. Changes include relations that enter the news, relations "
           "that leave the news, and directions that flip, for good or for a while.")                 # added after the first results
TASK = {"short": "Using ONLY this data, write a brief of 280-320 words on how the narratives evolved over the period, for a reader who will "
                 "not see the data.",
        "all": "Using ONLY this data, state EVERY relation whose narrative changed over the period, and how it changed. Do not omit, merge or "
               "generalise any change, and keep the names as written. Take as much space as needed."}
READ_SYS = "You read a brief and report exactly what it states about a list of relations. JSON only."
CODES = {"none": "none", "same": "same", "new": "appears", "ended": "vanishes", "reversed": "reverses", "episode": "episode", "other": "other"}


def write_prompt(G, cond):
    data = log(G) if cond == "log" else snapshots(G)
    intro = INTRO["log" if cond == "log" else "snapshots"] + (DEFINED if cond.startswith("defined") else "")
    return f"{intro}\n\n{TASK['all' if cond.endswith('all') else 'short']}\n\n{data}\n\n" \
           'Return JSON: {"brief": "<the brief>"}'


def read_prompt(brief):
    return ("For each numbered relation, say what the brief states about the effect of the first variable on the second.\n"
            'Status, one of:\n- "none": the brief does not state this relation. A general remark that does not let a reader identify the pair is "none".\n'
            '- "same": stated, with no change, or described as persisting.\n- "new": said to appear or emerge during the period.\n'
            '- "ended": said to disappear or to leave the news, and not to come back.\n- "reversed": the direction flips and stays flipped.\n'
            '- "episode": the direction flips for a while, then returns to the first one.\n- "other": another change (stronger, weaker, unclear).\n'
            'Direction: "up" or "down", the latest one that the brief states for the pair; "" if it states none.\n'
            "Judge only from the brief. Do not guess what the data was.\n\nRELATIONS\n"
            + "\n".join(f"{i + 1}. {a} -> {b}" for i, (a, b) in enumerate(PAIRS)) + "\n\nBRIEF\n" + brief +
            '\n\nReturn JSON with all 64 numbers: {"1": ["status", "direction"], "2": [...], ...}')


def api(name, cache):
    spec = importlib.util.spec_from_file_location("rerun_" + name, R.__file__)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    m.MODEL, m.PRICE_IN, m.PRICE_OUT, limit = MODELS[name]
    m.MAX_OUT = 10000 if name == "terra" else m.MAX_OUT                     # keeps parallel calls within the limit
    d = cache / name; d.mkdir(parents=True, exist_ok=True)
    return m.Api(d, limit)


class Mock:
    """Stand-in. Writer: fixed sentences, keeping each type with a known probability. Reader: undoes the sentences."""
    spent = 0.0
    KEEP = dict(appears=.6, vanishes=.3, reverses=.6, episode=.3)

    def chat(self, system, user, tag):
        if system == WRITE_SYS:
            g, cond = int(re.search(r"_g(\d+)", tag)[1]), re.match(r"[a-z]+_(.+)_g\d+$", tag)[1]
            rng = np.random.default_rng([g, len(cond), len(tag)])
            keep = lambda r: 1 if cond.endswith("all") else self.KEEP.get(r["type"], .1) * (1 if r["strong"] else .5) * (1.3 if cond == "log" else 1)
            text = json.dumps({"brief": " ".join(sentence(r) for r in graph(g) if rng.random() < keep(r))})
        else:
            brief = " " + user.split("\n\nBRIEF\n")[1].split("\n\nReturn JSON")[0]
            low, ans = brief.lower(), {}
            for i, (a, b) in enumerate(PAIRS):
                ans[str(i + 1)] = ["none", ""]
                for s in re.split(r"(?<=\.)\s", low.strip()):
                    m = re.search(rf"(?:^|appears: |that ){re.escape(a.lower())} pushes (up|down) {re.escape(b.lower())}(?=[ ,.])", s)
                    if m:
                        d = m[1]; flip = {"up": "down", "down": "up"}[d]
                        ans[str(i + 1)] = ["new", d] if "a new narrative" in s else ["ended", d] if "disappears" in s else \
                            ["reversed", flip] if "reverses in" in s else ["episode", d] if "briefly" in s else ["same", d]
            text = json.dumps(ans)
        return dict(tag=tag, text=text, finish="stop", tokens_in=0, tokens_out=0)


def outcome(r, ans):
    """kept, distorted or silent, and what the brief says, for one relation."""
    st, d = (list(ans) + ["", ""])[:2] if isinstance(ans, list) else ("none", "")
    st = CODES.get(str(st).lower(), "other"); d = {"up": 1, "down": -1}.get(str(d).lower(), 0)
    if st == "none":
        return "silent", st
    if r["type"] == "stable":
        return ("kept" if st in ("same", "other") and d in (0, last_sign(r)) else "distorted"), st
    good = st == r["type"] and (st == "vanishes" or d == last_sign(r))
    return ("kept" if good else "distorted"), st


def jobs(n):
    for g in range(n):
        for w in ("luna", "nano"):
            for c in ("snapshots", "log", "defined") + (("all", "defined_all") if g in SUBSET else ()):
                yield w, c, g
        if g in SUBSET:
            yield "none", "template", g


def one(apis, job):
    w, c, g = job; G = graph(g); tag = f"{w}_{c}_g{g}"
    if c == "template":
        brief, ok = " ".join(sentence(r) for r in G), True
    else:
        x = apis[w].chat(WRITE_SYS, write_prompt(G, c), tag); brief = str(R.parse(x).get("brief", "")); ok = x["finish"] == "stop" and bool(brief.strip())
    readers = ["luna"] + (["terra"] if w == "luna" and c in ("snapshots", "log") and g in RECHECK else [])
    out = []
    for rd in readers:
        x = apis[rd].chat(READ_SYS, read_prompt(brief), f"read_{rd}_{tag}"); ans = R.parse(x)
        out.append(dict(writer=w, cond=c, g=g, reader=rd, ok=ok and x["finish"] == "stop" and len(ans) == 64, words=len(brief.split()), brief=brief, answers=ans))
    return out


def run(n, mock):
    if mock:
        apis, out = dict.fromkeys(MODELS, Mock()), Path(tempfile.mkdtemp(prefix="evolution_mock_"))
    else:
        apis, out = {m: api(m, HERE / "cache") for m in MODELS}, OUT
    res = []
    with ThreadPoolExecutor(16) as ex:
        js = list(jobs(n))
        for j, f in [(j, ex.submit(one, apis, j)) for j in js]:
            try:
                res += f.result()
            except Exception as e:                                         # the others go on, this one is reported
                print("failed", j, type(e).__name__, str(e)[:150])
    (out / "readings.json").write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
    spent = sum(a.spent for a in apis.values()) if not mock else 0
    print(f"{len(res)} readings, {sum(not x['ok'] for x in res)} incomplete, ${spent:.2f} spent")
    analyse(out)


def table(res, shift=0):
    """One row per relation. shift > 0: the answers are scored against another graph (chance level)."""
    rows = []
    for x in res:
        G = graph((x["g"] + shift) % GRAPHS)
        for i, r in enumerate(G):
            o, st = outcome(r, x["answers"].get(str(PAIRS.index((r["a"], r["b"])) + 1)))
            rows.append(dict(writer=x["writer"], cond=x["cond"], reader=x["reader"], g=x["g"], type=r["type"], strong=r["strong"], month=r["month"],
                             third=i * 3 // 64 + 1, said=st, kept=o == "kept", distorted=o == "distorted", silent=o == "silent"))
    return pd.DataFrame(rows)


def test(x, rng):
    x = np.asarray(x, float); x = x[~np.isnan(x)]; n = len(x); m = x.mean()
    nul = (rng.choice([-1, 1], (20000, n)) * x).mean(1)
    bt = x[rng.integers(0, n, (10000, n))].mean(1)
    return dict(n=n, diff=m, lo=np.percentile(bt, 2.5), hi=np.percentile(bt, 97.5), p=(1 + np.sum(np.abs(nul) >= abs(m) - 1e-12)) / 20001)


def contrasts(d, w, c, rd="luna", graphs=None):
    x = d[(d.writer == w) & (d.cond == c) & (d.reader == rd) & (d.type != "stable")]
    if graphs is not None:
        x = x[x.g.isin(graphs)]
    t, s = x.pivot_table(index="g", columns="type", values="kept"), x.pivot_table(index="g", columns="strong", values="kept")
    return {"weak - strong": s[False] - s[True], "episode - reverses": t["episode"] - t["reverses"], "vanishes - appears": t["vanishes"] - t["appears"]}, x.groupby("g").kept.mean()


def analyse(out):
    res = [x for x in json.loads((out / "readings.json").read_text(encoding="utf-8")) if x["ok"]]
    d, rng = table(res), np.random.default_rng(0)
    save = lambda t, n: (t.round(4).to_csv(out / f"{n}.csv"), print(f"\n{n}\n{t.round(3).to_string()}"))
    ch = d[d.type != "stable"]
    save(d[d.cond == "template"].groupby("type")[["kept", "distorted", "silent"]].mean(), "reader_check")
    rows = []
    for w, rd, gs in (("luna", "luna", None), ("nano", "luna", None), ("luna", "luna", RECHECK), ("luna", "terra", RECHECK)):
        tot = {}
        for c in ("snapshots", "log"):
            con, tot[c] = contrasts(d, w, c, rd, gs)
            rows += [dict(writer=w, reader=rd, graphs="all" if gs is None else "recheck", cond=c, contrast=k, **test(v, rng)) for k, v in con.items()]
        rows.append(dict(writer=w, reader=rd, graphs="all" if gs is None else "recheck", cond="both", contrast="log - snapshots", **test((tot["log"] - tot["snapshots"]).dropna(), rng)))
    t = pd.DataFrame(rows)
    t["primary"] = (t.writer == "luna") & (t.reader == "luna") & (t.graphs == "all") & (t.cond != "log")
    save(t, "tests")
    added = []
    for w in ("luna", "nano"):
        k = lambda c, typ=None: d[(d.writer == w) & (d.reader == "luna") & (d.cond == c) & ((d.type == typ) if typ else (d.type != "stable"))].groupby("g").kept.mean()
        for name, x in (("A1 endings, defined - snapshots", k("defined", "vanishes") - k("snapshots", "vanishes")),
                        ("A2 defined, vanishes - appears", k("defined", "vanishes") - k("defined", "appears")),
                        ("A3 all changes, log - defined", k("log") - k("defined")),
                        ("defined, weak - strong", contrasts(d, w, "defined")[0]["weak - strong"]),
                        ("defined, episode - reverses", contrasts(d, w, "defined")[0]["episode - reverses"])):
            added.append(dict(writer=w, contrast=name, **test(x.dropna(), rng)))
    save(pd.DataFrame(added), "tests_added")
    P = t[t.primary].set_index("contrast"); N = t[(t.writer == "nano") & (t.cond != "log")].set_index("contrast")
    save(pd.DataFrame(dict(diff=P["diff"], p=P.p, second_writer=N["diff"], holds=(P.p < ALPHA) & (np.sign(P["diff"]) == np.sign(N["diff"])))), "verdicts")
    L = ch[ch.reader == "luna"]
    save(L.groupby(["writer", "cond", "type", "strong"])[["kept", "distorted", "silent"]].mean(), "rates")
    save(L.groupby(["writer", "cond", "type"]).said.value_counts(normalize=True).unstack(fill_value=0), "said")
    save(d[(d.reader == "luna") & (d.type == "stable")].groupby(["writer", "cond"]).said.value_counts(normalize=True).unstack(fill_value=0), "stable_relations")
    save(L.groupby(["writer", "cond", "third"]).kept.mean().unstack(), "place"); save(L.groupby(["writer", "cond", "month"]).kept.mean().unstack(), "month")
    c = table(res, shift=1); c = c[(c.type != "stable") & (c.reader == "luna")]
    fit = pd.DataFrame([dict(writer=x["writer"], cond=x["cond"], words=x["words"], fixed_sentences=np.mean([len(random_selection(graph(x["g"]), x["words"], rng)) for _ in range(20)]) / 40)
                        for x in res if x["reader"] == "luna"]).groupby(["writer", "cond"]).mean()
    save(fit.join(L.groupby(["writer", "cond"]).kept.mean()).join(c.groupby(["writer", "cond"]).kept.mean().rename("chance")), "totals")
    a = d[(d.writer == "luna") & d.g.isin(RECHECK) & d.cond.isin(["snapshots", "log"])].copy(); a["i"] = a.groupby(["cond", "reader", "g"]).cumcount()
    q = a.pivot(index=["cond", "g", "i"], columns="reader", values="said")
    print("\nreaders agree on", round(float((q.luna == q.terra).mean()), 3), "of the relations")


def power():
    """Differences seen 80 % of the time at the threshold, if relations of a graph also share an effect of the brief."""
    rng = np.random.default_rng(0)
    for name, per, n in (("weak - strong", 20, 48), ("between two types", 10, 48)):
        for diff in (.05, .075, .10, .125, .15):
            hit = 0
            for _ in range(400):
                base = np.clip(.4 + rng.normal(0, .1, n), .05, .95); tilt = rng.normal(0, .1, n)
                x = rng.binomial(per, np.clip(base - diff + tilt, 0, 1)) / per - rng.binomial(per, base) / per
                hit += abs(x.mean()) / (x.std(ddof=1) / np.sqrt(n)) > 2.6           # close to p < 0.0125 with 48 graphs
            print(f"{name:18} true difference {diff:.3f}: seen {hit / 400:.0%}")


def estimate(n):
    """Characters / 4 for texts, JSON answers counted in full, and two guesses of hidden reasoning (tokens per call)."""
    for guess in (1500, 5000):
        tot = dict.fromkeys(MODELS, 0.0)
        add = lambda m, i, o: tot.__setitem__(m, tot[m] + (i * MODELS[m][1] + (o + guess) * MODELS[m][2]) / 1e6)
        for w, c, g in jobs(n):
            words = {"all": 1200, "defined_all": 1200, "template": 1100}.get(c, 320) * 1.5
            if w != "none":
                add(w, len(write_prompt(graph(g), c)) / 3, words)
            add("luna", len(read_prompt("")) / 3 + words, 900)
            if w == "luna" and c in ("snapshots", "log") and g in RECHECK:
                add("terra", len(read_prompt("")) / 3 + words, 900)
        print(f"{len(list(jobs(n)))} texts, {guess} reasoning tokens per call:", {k: round(v, 2) for k, v in tot.items()}, f"total ${sum(tot.values()):.2f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["estimate", "mock", "power", "run", "analyse"]); ap.add_argument("--graphs", type=int, default=GRAPHS)
    a = ap.parse_args()
    {"estimate": lambda: estimate(a.graphs), "mock": lambda: run(a.graphs, True), "power": power, "run": lambda: run(a.graphs, False), "analyse": lambda: analyse(OUT)}[a.cmd]()
