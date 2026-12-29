"""Do summaries of real press reviews miss the endings? Design in PROTOCOL.md of this folder.

Usage: python evolution/articles/run_articles.py estimate /folder     no call
       python evolution/articles/run_articles.py mock /folder         no call, stand-in writer whose losses are known
       python evolution/articles/run_articles.py power                no call
       python evolution/articles/run_articles.py run /folder [--windows 3]     paid calls, resumable, stops at the limits below
       python evolution/articles/run_articles.py analyse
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

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import run as E                                        # calls, limits and permutation test of the first study

OUT, W = HERE / "out", 8
E.MODELS = {"luna": ("gpt-6-luna", 0.10, 0.50, 1.8), "nano": ("gpt-5.4-nano", 0.20, 1.25, 1.5), "terra": ("gpt-6.1-terra", 1.00, 5.00, 0.6)}
CONDS = {"luna": ("articles", "log", "list"), "nano": ("articles", "log")}
RECHECK, ALPHA = range(0, 77, 5), 0.05 / 3
INTRO = ("Below is a press review over 8 periods of {d} days, in order. Each line is the headline and the first words of one article. "
         "Changes over time include topics that enter the news and topics that leave it.")
SHORT = "Using ONLY this press review, write a brief of 280-320 words on how the news evolved over the 8 periods, for a reader who will not see the articles."
LIST = ("Using ONLY this press review, state EVERY topic that enters the news and EVERY topic that leaves the news over the 8 periods, and which it is. "
        "Take as much space as needed.")
CODES = {"none": "none", "same": "same", "new": "enters", "ended": "ends", "both": "both", "other": "other"}
FLIP = {"enters": "ends", "ends": "enters"}


def view(w, order):
    """Topics with the kind and the series as the writer sees them: `rev` presents the periods from the last to the first."""
    r = order == "rev"
    return [dict(t, kind=FLIP.get(t["kind"], t["kind"]) if r else t["kind"], series=t["series"][::-1] if r else t["series"]) for t in w["topics"]]


def log(w, order):
    out = []
    for t in view(w, order):
        on = [i + 1 for i, v in enumerate(t["series"]) if v]
        if t["kind"] == "ends":
            out.append(f"{t['topic']}: in the news until period {on[-1]}, then leaves the news ({sum(t['series'])} articles)")
        elif t["kind"] == "enters":
            out.append(f"{t['topic']}: enters the news in period {on[0]} ({sum(t['series'])} articles)")
        elif t["kind"] == "stays":
            out.append(f"{t['topic']}: in the news in all periods ({sum(t['series'])} articles)")
    return "\n".join(out)


def write_prompt(w, cond, order, texts):
    per = {i: [] for i in range(W)}
    for p, a in w["articles"]:
        per[W - 1 - p if order == "rev" else p].append(texts[a])
    body = "\n\n".join(f"PERIOD {i + 1}\n" + "\n".join("- " + x for x in per[i]) for i in range(W))
    extra = f"\n\nPRESENCE OF SOME TOPICS, COUNTED BY A PROGRAM IN THE SAME ARTICLES\n{log(w, order)}" if cond == "log" else ""
    return f"{INTRO.format(d=w['days'])}\n\n{LIST if cond == 'list' else SHORT}\n\n{body}{extra}\n\n" 'Return JSON: {"brief": "<the brief>"}'


def label(t):
    return t["topic"] + (f" (also: {', '.join(n for n in t['names'] if n != t['topic'])})" if len(t["names"]) > 1 else "")


def read_prompt(w, brief):
    return ("For each numbered topic, say what the brief states about its presence in the news over the period covered.\n"
            'Status, one of:\n- "none": the brief does not mention this topic.\n- "same": mentioned, without saying that it starts or stops.\n'
            '- "new": said to start, appear, break out or enter the news during the period.\n'
            '- "ended": said to end, conclude, fade out or leave the news during the period.\n- "both": said to start and to stop.\n'
            '- "other": another change (stronger, weaker, unclear).\nJudge only from the brief. Do not use what you know of the events.\n\nTOPICS\n'
            + "\n".join(f"{i + 1}. {label(t)}" for i, t in enumerate(w["topics"])) + "\n\nBRIEF\n" + brief
            + f'\n\nReturn JSON with all {len(w["topics"])} numbers: {{"1": "status", "2": "status", ...}}')


FIX = {"enters": "{} enters the news.", "ends": "{} leaves the news.", "stays": "{} is mentioned."}


class Mock:
    spent = 0.0
    KEEP = {("articles", "enters"): .5, ("articles", "ends"): .2, ("log", "enters"): .6, ("log", "ends"): .5, ("list", "enters"): .9, ("list", "ends"): .8}

    def __init__(self, wins):
        self.w = wins

    def chat(self, system, user, tag):
        i, cond, order = re.search(r"w(\d+)_(articles|log|list|fixed)_(fwd|rev)", tag).groups(); w = self.w[int(i)]
        if system == E.WRITE_SYS:
            rng = np.random.default_rng([int(i), len(tag), len(cond), order == "rev"])
            text = json.dumps({"brief": " ".join(FIX[t["kind"]].format(t["topic"]) for t in view(w, order) if t["kind"] != "absent" and rng.random() < self.KEEP.get((cond, t["kind"]), .3))})
        else:
            b = " " + user.split("\n\nBRIEF\n")[1]
            text = json.dumps({str(j + 1): "new" if f" {t['topic']} enters" in b else "ended" if f" {t['topic']} leaves" in b else "same" if f" {t['topic']} is" in b else "none" for j, t in enumerate(w["topics"])})
        return dict(tag=tag, text=text, finish="stop", tokens_in=0, tokens_out=0)


def jobs(wins):
    for w in wins:
        for o in ("fwd", "rev"):
            for m, cs in CONDS.items():
                for c in cs:
                    yield m, w, c, o
        if w["id"] in RECHECK:
            yield "none", w, "fixed", "fwd"


def one(apis, texts, job):
    m, w, c, o = job; tag = f"{m}_w{w['id']}_{c}_{o}"; ok = True
    if c == "fixed":
        brief = " ".join(FIX[t["kind"]].format(t["topic"]) for t in w["topics"] if t["kind"] != "absent")
    else:
        x = apis[m].chat(E.WRITE_SYS, write_prompt(w, c, o, texts), tag); brief = E.R.parse(x).get("brief", ""); ok = x["finish"] == "stop"
        brief = brief if isinstance(brief, str) else json.dumps(brief, ensure_ascii=False)
    out = []
    for rd in ["luna"] + (["terra"] if m == "luna" and c in ("articles", "log") else []):
        x = apis[rd].chat(E.READ_SYS, read_prompt(w, brief), f"read_{rd}_{tag}"); a = E.R.parse(x)
        out.append(dict(writer=m, window=w["id"], cond=c, order=o, reader=rd, ok=ok and bool(brief.strip()) and x["finish"] == "stop" and len(a) == len(w["topics"]),
                        words=len(brief.split()), brief=brief, answers=a))
    return out


def run(folder, n, mock):
    from build import texts as get
    wins = json.loads((OUT / "windows.json").read_text(encoding="utf-8"))[:n]; texts = get(folder)
    if mock:
        apis, out = dict.fromkeys(E.MODELS, Mock(wins)), Path(tempfile.mkdtemp(prefix="articles_mock_"))
    else:
        apis, out = {m: E.api(m, HERE / "cache") for m in E.MODELS}, OUT
        apis["terra"].chat.__func__.__globals__["MAX_OUT"] = 3000        # 16 calls at once must fit in what is left of the limit
    res = []
    with ThreadPoolExecutor(6) as ex:
        js = list(jobs(wins))
        for j, f in [(j, ex.submit(one, apis, texts, j)) for j in js]:
            try:
                res += f.result()
            except Exception as e:
                print("failed", j[0], j[1]["id"], j[2:], type(e).__name__, str(e)[:150])
    (out / "readings.json").write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
    print(f"{len(res)} readings, {sum(not x['ok'] for x in res)} incomplete, ${0 if mock else sum(a.spent for a in apis.values()):.2f} spent")
    analyse(out)


def table(res, wins):
    rows = []
    for x in res:
        w = wins[x["window"]]
        for i, t in enumerate(view(w, x["order"])):
            s = x["answers"].get(str(i + 1), "none"); s = CODES.get(str(s[0] if isinstance(s, list) and s else s).lower(), "other")
            hit = s in (t["kind"], "both") if t["kind"] in FLIP else np.nan
            rows.append(dict(writer=x["writer"], cond=x["cond"], order=x["order"], reader=x["reader"], window=w["id"], event=t.get("event", -1), topic=t["topic"],
                             kind=t["kind"], total=sum(t["series"]), said=s, reported=float(hit) if hit == hit else np.nan))
    return pd.DataFrame(rows)


def contrasts(d, m, rd="luna", wins=None):
    """One value per event: a topic is its own control, since each is shown as entering and as leaving."""
    x = d[(d.writer == m) & (d.reader == rd) & d.kind.isin(list(FLIP))]
    if wins is not None:
        x = x[x.window.isin(wins)]
    k = x.groupby(["event", "window", "cond", "kind"]).reported.mean().unstack(["cond", "kind"])
    k = k.groupby("event").mean(); g = lambda c, z: k[c][z] if c in k else pd.Series(dtype=float)
    return {"B1 articles, leaves - enters": g("articles", "ends") - g("articles", "enters"), "B2 endings, log - articles": g("log", "ends") - g("articles", "ends"),
            "B3 endings, list - articles": g("list", "ends") - g("articles", "ends"), "log, leaves - enters": g("log", "ends") - g("log", "enters")}


def analyse(out):
    wins = json.loads((OUT / "windows.json").read_text(encoding="utf-8"))
    d = table([x for x in json.loads((out / "readings.json").read_text(encoding="utf-8")) if x["ok"]], wins); rng = np.random.default_rng(0)
    save = lambda t, n: (t.round(4).to_csv(out / f"{n}.csv"), print(f"\n{n}\n{t.round(3).to_string()}"))
    save(d[d.cond == "fixed"].groupby("kind").said.value_counts(normalize=True).unstack(fill_value=0), "reader_check")
    rows = [dict(writer=m, reader=rd, windows="all" if ws is None else "recheck", contrast=k, **E.test(v, rng))
            for m, rd, ws in (("luna", "luna", None), ("nano", "luna", None), ("luna", "terra", None), ("luna", "luna", RECHECK), ("luna", "terra", RECHECK))
            for k, v in contrasts(d, m, rd, ws).items() if v.notna().sum() > 1]
    save(pd.DataFrame(rows), "tests")
    L = d[(d.reader == "luna") & (d.cond != "fixed")]
    save(L[L.kind.isin(list(FLIP))].groupby(["writer", "cond", "order", "kind"]).reported.agg(["mean", "size"]), "rates")
    save(L.groupby(["writer", "cond", "kind"]).said.value_counts(normalize=True).unstack(fill_value=0), "said")
    Z = d[(d.reader == "terra")]
    save(Z.groupby(["cond", "kind"]).said.value_counts(normalize=True).unstack(fill_value=0), "said_larger_reader")
    save(Z[Z.kind.isin(list(FLIP))].groupby(["cond", "order", "kind"]).reported.agg(["mean", "size"]), "rates_larger_reader")
    b = L[L.kind.isin(list(FLIP)) & (L.cond == "articles")].copy(); b["size"] = np.where(b.total >= 10, "10 articles or more", "fewer than 10")
    save(b.groupby(["writer", "size", "kind"]).reported.mean().unstack(), "by_size")
    r = d[(d.writer == "luna") & d.cond.isin(["articles", "log"])]
    q = r.pivot_table(index=["window", "cond", "order", "topic"], columns="reader", values="said", aggfunc="first").dropna()
    if len(q.columns) == 2:
        print("\nreaders agree on", round(float((q.luna == q.terra).mean()), 3), "of topics")


def power():
    n = len({t["event"] for w in json.loads((OUT / "windows.json").read_text()) for t in w["topics"] if "event" in t}); rng = np.random.default_rng(0)
    for base in (.2, .4):
        for diff in (.1, .15, .2):
            hit = 0
            for _ in range(1000):
                x = rng.binomial(1, base - diff + 1e-9, n) - rng.binomial(1, base, n); hit += abs(x.mean()) / (x.std(ddof=1) / np.sqrt(n) + 1e-9) > 2.44
            print(f"{n} events, entering reported {base:.0%}, leaving {base - diff:.0%}: gap seen {hit / 1000:.0%}")


def estimate(folder):
    from build import texts as get
    wins = json.loads((OUT / "windows.json").read_text(encoding="utf-8")); texts = get(folder)
    for guess in (300, 1500):
        tot = dict.fromkeys(E.MODELS, 0.0)
        def add(m, i, o): tot[m] += (i * E.MODELS[m][1] + (o + guess) * E.MODELS[m][2]) / 1e6
        for m, w, c, o in jobs(wins):
            b = 900 if c == "list" else 480
            if m != "none":
                add(m, len(write_prompt(w, c, o, texts)) / 4, b)
            add("luna", len(read_prompt(w, "")) / 4 + b, 9 * len(w["topics"]))
            if m == "luna" and c in ("articles", "log"):
                add("terra", len(read_prompt(w, "")) / 4 + b, 9 * len(w["topics"]))
        print(f"{len(list(jobs(wins)))} texts, {guess} hidden reasoning tokens per call:", {k: round(v, 2) for k, v in tot.items()}, f"total ${sum(tot.values()):.2f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["estimate", "mock", "power", "run", "analyse"]); ap.add_argument("folder", nargs="?"); ap.add_argument("--windows", type=int, default=77)
    a = ap.parse_args()
    {"estimate": lambda: estimate(a.folder), "mock": lambda: run(a.folder, a.windows, True), "power": power, "run": lambda: run(a.folder, a.windows, False), "analyse": lambda: analyse(OUT)}[a.cmd]()
