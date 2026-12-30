"""Part 2: does a list of topics chosen by program make the brief better? Design in PROTOCOL.md.
Usage: python evolution/topics/brief.py mock /folder
       python evolution/topics/brief.py run /folder --writer MODEL --readers MODEL MODEL [--windows 2]
       python evolution/topics/brief.py analyse
"""
import argparse
import json
import os
import re
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

import choose as C
from find_topics import GUARD, W
import run as E
from free_api import Free

CONDS = ("articles", "random", "auto", "editors", "names20", "coded20", "named")          # names20 and coded20: part 5; named: part 6
PAIRS = [("auto", o) for o in ("articles", "random", "editors")] + [("coded20", "articles"), ("coded20", "names20"), ("names20", "articles"), ("named", "articles"), ("named", "coded20"), ("named", "auto")]
INTRO = ("Below is a press review over 8 periods of {d} days, in order. Each line is the headline and the first words of one article. "
         "Changes over time include topics that enter the news and topics that leave it.")
TASK = "Using ONLY this press review, write a brief of 280-320 words on how the news evolved over the 8 periods, for a reader who will not see the articles."
SAID = {"none": "none", "same": "same", "new": "enters", "ended": "leaves", "both": "both", "other": "other"}


def line(name, kind, s, span=None):
    on = [i + 1 for i, v in enumerate(s[GUARD:]) if v]; n = int(sum(s[GUARD:]))
    if kind == "enters":
        return f"{name}: enters the news in period {on[0] if span is None else max(1, span[0] - GUARD + 1)} ({n} articles)"
    if kind == "leaves":
        return f"{name}: leaves the news after period {on[-1] if span is None else span[1] - GUARD} ({n} articles)"
    if kind == "episode":
        return f"{name}: mostly in periods {max(1, span[0] - GUARD + 1)} to {span[1] - GUARD} ({n} articles)"
    return f"{name}: no clear change ({n} articles)"


def cases(folder, n, days=14):
    out = []; tags = json.loads((C.OUT / "tags.json").read_text(encoding="utf-8")) if (C.OUT / "tags.json").exists() else {}
    for part in ("dev", "test"):
        for st, y, q, vol, R, after in C.windows(folder, days, part):
            ch = [r for r in R if r["kind"]]
            if not ch:
                continue
            rng = np.random.default_rng([days, st]); c = C.candidates(y, q, vol); w = np.asarray(q) >= GUARD
            fmt = lambda xs, m: [line(x["name"], C.direction(x, m), x["s"], None if x["rule"] and m == "mixed" else x["span"]) for x in xs]
            cnt = lambda r: np.bincount(np.asarray(q)[sorted(r["set"])], minlength=GUARD + W)
            still = [r for r in R if not r["kind"] and len(r["set"]) >= 5]; still = [still[i] for i in rng.permutation(len(still))[:8]]
            ed = [ch[i] for i in rng.permutation(len(ch))[:C.N]]
            topics = [dict(name=r["name"], kind=r["kind"] or "no change") for r in ch + still]
            c2 = C.candidates(y.assign(names=[set(n) | set(tags.get(i, [])) for i, n in zip(y.id, y.names)]), q, vol); C.N = 20
            long = dict(names20=fmt(C.pick(c, "mixed"), "mixed"), coded20=fmt(C.pick(c2, "mixed"), "mixed")); C.N = 10
            out.append(dict(start=st, part=part, days=days, topics=[topics[i] for i in rng.permutation(len(topics))],
                            articles=[[int(q[i] - GUARD), f"{y.title[i]} | {y.lead[i]}"] for i in rng.permutation(len(y)) if w[i]],
                            lists=dict(random=fmt(C.pick(c, "random", rng), "burst"), auto=fmt(C.pick(c, "mixed"), "mixed"), editors=[line(r["name"], r["kind"], cnt(r)) for r in ed], **long)))
    return out[:n]


NAME = ("List the 30 topics of this press review whose presence changes most over the 8 periods: those that enter the news, leave it, or come and go. Countries, people, organisations, events "
        "or subjects. Give each one as a short name, written as it is in the articles, so that a program can find it by searching for that name.")


def name_topics(api, w, tag):
    """Part 6: the model names topics after reading the review, a program looks them up and counts. Clear entries and exits first, 20 lines at most."""
    p = f"{INTRO.format(d=w['days'])}\n\n{NAME}\n\n{write_prompt(w, 'articles').split(chr(10) * 2, 2)[2].rsplit(chr(10) * 2, 1)[0]}" + '\n\nReturn JSON: {"topics": ["name", ...]}'
    out = []; big, api.max_out = getattr(api, "max_out", 0), 3000                          # 30 names; a runaway answer is cut
    try:
        x = api.chat(E.WRITE_SYS, p, "name_" + tag)
    finally:
        api.max_out = big
    got = E.R.parse(x).get("topics") or re.findall(r'"([^"\n]{2,60})"\s*,', x["text"])[:30]                # names given before the cut
    for n in dict.fromkeys(str(x).strip() for x in got if x != "topics"):
        c = np.zeros(W, int); pat = re.compile(rf"\b{re.escape(n)}\b", re.I)
        for i, a in w["articles"]:
            c[i] += bool(pat.search(a))
        k = None if c.sum() < 5 else "enters" if c[:3].sum() <= 1 and c[-3:].sum() >= 3 else "leaves" if c[-3:].sum() <= 1 and c[:3].sum() >= 3 else "none"
        if k:
            on = np.flatnonzero(c) + 1; first = on[1] if c[:3].sum() == 1 else on[0]; last = on[-2] if c[-3:].sum() == 1 else on[-1]
            out.append((k == "none", -c.sum(), f"{n}: enters the news in period {first} ({c.sum()} articles)" if k == "enters" else
                        f"{n}: leaves the news after period {last} ({c.sum()} articles)" if k == "leaves" else f"{n}: no clear change ({c.sum()} articles)"))
    return [x[2] for x in sorted(out)][:20]


def write_prompt(w, cond):
    body = "\n\n".join(f"PERIOD {i + 1}\n" + "\n".join("- " + a for p, a in w["articles"] if p == i) for i in range(W))
    extra = "\n\nPRESENCE OF SOME TOPICS, COUNTED BY A PROGRAM IN THE SAME ARTICLES\n" + "\n".join(w["lists"][cond]) if cond != "articles" else ""
    return f"{INTRO.format(d=w['days'])}\n\n{TASK}\n\n{body}{extra}\n\n" 'Return JSON: {"brief": "<the brief>"}'


def read_prompt(w, brief):
    return ("For each numbered topic, say what the brief states about its presence in the news over the period covered.\n"
            'Status, one of:\n- "none": the brief does not mention this topic.\n- "same": mentioned, without saying that it starts or stops.\n'
            '- "new": said to start, appear, break out or enter the news during the period.\n'
            '- "ended": said to end, conclude, fade out or leave the news during the period.\n- "both": said to start and to stop.\n'
            '- "other": another change (stronger, weaker, unclear).\nJudge only from the brief. Do not use what you know of the events.\n\nTOPICS\n'
            + "\n".join(f"{i + 1}. {t['name']}" for i, t in enumerate(w["topics"])) + "\n\nBRIEF\n" + brief
            + f'\n\nReturn JSON with all {len(w["topics"])} numbers: {{"1": "status", "2": "status", ...}}')


class Mock:
    KEEP = dict(articles=.2, random=.2, auto=.5, editors=.8, names20=.5, coded20=.7, named=.7)

    def __init__(self, ws):
        self.w = {w["start"]: w for w in ws}

    def chat(self, system, user, tag):
        if tag.startswith("name_"):
            return dict(text='{"topics": ["Iraq", "Australia", "China"]}', finish="stop")
        st, cond = re.search(r"w(\d+)_(\w+)$", tag).groups(); w = self.w[int(st)]
        if system == E.WRITE_SYS:
            rng = np.random.default_rng([int(st), len(cond)])
            text = json.dumps({"brief": " ".join(f"[{t['name']}] {t['kind']}." for t in w["topics"] if t["kind"] != "no change" and rng.random() < self.KEEP[cond])})
        else:
            b = user.split("\n\nBRIEF\n")[1]
            text = json.dumps({str(i + 1): {"enters": "new", "leaves": "ended"}[t["kind"]] if f"[{t['name']}]" in b else "none" for i, t in enumerate(w["topics"])})
        return dict(text=text, finish="stop")


def one(writer, readers, name, w, cond):
    tag = f"{name}_w{w['start']}_{cond}"
    if cond == "named":
        w["lists"]["named"] = name_topics(writer, w, f"{name}_w{w['start']}_named")
    x = writer.chat(E.WRITE_SYS, write_prompt(w, cond), tag); b = E.R.parse(x).get("brief") or x["text"]
    b = b if isinstance(b, str) else json.dumps(b, ensure_ascii=False); out = []
    for rn, r in readers.items():
        a = E.R.parse(r.chat(E.READ_SYS, read_prompt(w, b), f"read_{rn}_{tag}"))
        out.append(dict(writer=name, reader=rn, start=w["start"], cond=cond, ok=x["finish"] == "stop" and len(a) == len(w["topics"]), words=len(b.split()), brief=b, answers=a))
    return out


def run(ws, writer, name, readers, out, conds=CONDS):
    res = []
    with ThreadPoolExecutor(int(os.environ.get("WORKERS", 4))) as ex:
        for k, f in [((w["start"], c), ex.submit(one, writer, readers, name, w, c)) for w in ws for c in conds]:
            try:
                res += f.result()
            except Exception as e:
                print("failed", k, type(e).__name__, str(e)[:150])
    f = out / "brief_readings.json"; old = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
    f.write_text(json.dumps([o for o in old if o["writer"] != name] + res, ensure_ascii=False), encoding="utf-8")
    (out / "brief_topics.json").write_text(json.dumps([dict(start=w["start"], topics=w["topics"], lists=w["lists"]) for w in ws], ensure_ascii=False), encoding="utf-8")
    print(len(res), "readings,", sum(not x["ok"] for x in res), "incomplete"); analyse(out)


def analyse(out):
    T = {w["start"]: w["topics"] for w in json.loads((out / "brief_topics.json").read_text(encoding="utf-8"))}; rows = []
    for x in json.loads((out / "brief_readings.json").read_text(encoding="utf-8")):
        if x["ok"]:
            for i, t in enumerate(T[x["start"]]):
                s = SAID.get(str(x["answers"].get(str(i + 1), "none")).lower(), "other"); ch = t["kind"] != "no change"
                rows.append(dict(writer=x["writer"], reader=x["reader"], start=x["start"], cond=x["cond"], change=ch, kind=t["kind"], mentioned=s != "none",
                                 stated=s in (t["kind"], "both") if ch else np.nan, invented=np.nan if ch else s in ("enters", "leaves", "both")))
    d = pd.DataFrame(rows); d[["stated", "invented", "mentioned"]] = d[["stated", "invented", "mentioned"]].astype(float); rng = np.random.default_rng(0)
    a = d.groupby(["writer", "reader", "cond"])[["stated", "invented"]].mean(); a["mentioned"] = d[d.change].groupby(["writer", "reader", "cond"]).mentioned.mean()
    a.round(4).to_csv(out / "brief_rates.csv"); print(a.round(3)); rows = []
    print(d[d.change].groupby(["writer", "reader", "cond", "kind"]).stated.mean().unstack().round(3))
    for (w, r), x in d[d.change].groupby(["writer", "reader"]):
        k = x.groupby(["start", "cond"]).stated.mean().unstack()
        rows += [dict(writer=w, reader=r, contrast=f"{a} - {o}", **E.test((k[a] - k[o]).dropna(), rng)) for a, o in PAIRS if a in k and o in k]
    t = pd.DataFrame(rows); t.round(4).to_csv(out / "brief_tests.csv", index=False); print(t.round(3).to_string())


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["mock", "run", "analyse"]); ap.add_argument("folder", nargs="?"); ap.add_argument("--writer"); ap.add_argument("--readers", nargs="*")
    ap.add_argument("--windows", type=int, default=99)
    ap.add_argument("--days", type=int, default=14); ap.add_argument("--conds", nargs="*", default=CONDS)
    ap.add_argument("--out", type=Path, default=C.OUT); a = ap.parse_args(); a.out.mkdir(exist_ok=True)
    if a.cmd == "analyse":
        sys.exit(analyse(a.out))
    ws = cases(a.folder, a.windows, a.days)
    print(len(ws), "windows,", sum(t["kind"] != "no change" for w in ws for t in w["topics"]), "changes; longest prompt", max(len(write_prompt(w, "auto")) for w in ws) // 4, "tokens")
    if a.cmd == "mock":
        m = Mock(ws); run(ws, m, "mock", {"r1": m, "r2": m}, Path(tempfile.mkdtemp()))
    else:
        cache = C.HERE / "cache"; mk = lambda m: Free(m, cache / re.sub(r"\W+", "_", m)); run(ws, mk(a.writer), a.writer, {r: mk(r) for r in a.readers}, a.out, a.conds)
