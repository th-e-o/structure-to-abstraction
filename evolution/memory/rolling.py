"""A memory updated period after period against reading everything at once. Design in PROTOCOL.md.
Usage: python evolution/memory/rolling.py run /folder --writer MODEL --readers MODEL MODEL [--windows 2] [--mock]
       python evolution/memory/rolling.py analyse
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

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent / "articles")]
import run as E
import run_articles as A
from free_api import Free

WINS = json.loads((A.OUT / "windows.json").read_text(encoding="utf-8")); W = 8
JSON = '\n\nReturn JSON: {"%s": "<the %s>"}'
HEAD = "You follow the news over 8 periods of {d} days, in order. "
ONE = HEAD + "Below are the articles of period {p}: headline and first words of each. Using ONLY them, write a note of 80-100 words on this period. The 8 notes will later serve to tell how the news evolved."
UPD = (HEAD + "You keep ONE running note, at most 250 words, that will later serve to tell how the news evolved over the 8 periods; the articles will no longer be available then. "
       "Below are your note after period {q} and the articles of period {p}: headline and first words of each. Using ONLY them, rewrite the note so that it covers periods 1 to {p}.")
LED = (HEAD + "You keep ONE running table, at most 250 words, that will later serve to tell how the news evolved over the 8 periods; the articles will no longer be available then. "
       "One line per topic: topic | first period seen | last period seen | what happened, in a few words. Keep a topic that is no longer in the news, with its last period. "
       "Below are your table after period {q} and the articles of period {p}: headline and first words of each. Using ONLY them, rewrite the table so that it covers periods 1 to {p}. "
       "If space is short, keep the topics that several articles cover.")
FINAL = (HEAD + "Below {what}. Changes over time include topics that enter the news and topics that leave it.\n\nUsing ONLY this, write a brief of 280-320 words on how the news evolved over the "
         "8 periods, for a reader who will not see the articles.")


def field(x, k):
    b = E.R.parse(x).get(k) or x["text"]
    return b if isinstance(b, str) else json.dumps(b, ensure_ascii=False)


def texts_by_period(w, order, T):
    per = [[] for _ in range(W)]
    for p, a in w["articles"]:
        per[W - 1 - p if order == "rev" else p].append("- " + T[a])
    return ["\n".join(x) or "(no article)" for x in per]


def counted(led, P):
    """Topics the model put in its own table, counted by a program in the articles. No name comes from us."""
    names = [re.sub(r"[*`]", "", l.split("|")[0]).strip(" -\"") for l in led.replace("\\n", "\n").splitlines() if l.count("|") >= 2]; out = []
    names = [x for x in names if 2 < len(x) < 80 and not re.match(r"topic\b|table\b", x, flags=re.I)]
    count = lambda n: [sum(bool(re.search(rf"\b{re.escape(n)}\b", l, flags=re.I)) for l in x.splitlines()) for x in P]
    look = [n if sum(count(n)) >= 3 else None for n in names]                      # the label itself, or else the proper names inside it ("Haiyan" in "Philippines Haiyan disaster")
    look = [m for n, l in zip(names, look) for m in ([l] if l else re.findall(r"\b[A-Z][\w'-]{3,}(?: [A-Z][\w'-]+)*", n) + re.findall(r"\b[A-Z][\w'-]{3,}", n))]
    for n in dict.fromkeys(look):
        c = count(n); on = [i + 1 for i, v in enumerate(c) if v]
        if sum(c) >= 3:
            k = 1 if sum(c[:3]) == 1 else 0                                     # one early article alone is not the entry
            say = f"enters the news in period {on[k]}" if sum(c[:3]) <= 1 and sum(c[-3:]) >= 3 else f"in the news until period {on[-2] if sum(c[-3:]) == 1 else on[-1]}, then leaves the news" if sum(c[-3:]) <= 1 and sum(c[:3]) >= 3 \
                else f"in the news in {len(on)} periods of 8"
            out.append(f"{n}: {say} ({sum(c)} articles; per period: {' '.join(map(str, c))})")
    return "\n".join(out) or "(none)"


def one(api, readers, w, order, T):
    d = w["days"]; P = texts_by_period(w, order, T); tag = f"w{w['id']}_{order}"; say = lambda p, k, t: field(api.chat(E.WRITE_SYS, p + JSON % (k, k), t), k)
    notes = [say(f"{ONE.format(d=d, p=i + 1)}\n\n{x}", "note", f"note{i}_{tag}") for i, x in enumerate(P)]; run = "(empty)"
    for i, x in enumerate(P):
        run = say(f"{UPD.format(d=d, p=i + 1, q=i)}\n\nYOUR NOTE\n{run}\n\nARTICLES OF PERIOD {i + 1}\n{x}", "note", f"run{i}_{tag}")
    led = "(empty)"
    for i, x in enumerate(P):
        led = say(f"{LED.format(d=d, p=i + 1, q=i)}\n\nYOUR TABLE\n{led}\n\nARTICLES OF PERIOD {i + 1}\n{x}", "note", f"led{i}_{tag}")
    N = "\n\n".join(f"PERIOD {i + 1}\n{x}" for i, x in enumerate(notes)); out = []
    G = f"\n\nPRESENCE OF SOME TOPICS, COUNTED BY A PROGRAM IN THE ARTICLES\n{A.log(w, order)}"
    for c, what, body in (("notes", "are the notes written on each period", N), ("running", "is the running note kept over the 8 periods", run),
                          ("ledger", "is the running table kept over the 8 periods: topic, first period seen, last period seen, what happened", led),
                          ("ledger_counted", "is the running table kept over the 8 periods, and the presence of its topics",
                           led + f"\n\nPRESENCE OF THESE TOPICS, COUNTED BY A PROGRAM IN THE ARTICLES\n{counted(led, P)}"),
                          ("running_log", "is the running note kept over the 8 periods, and the presence of some topics", run + G)):
        b = say(f"{FINAL.format(d=d, what=what)}\n\n{body}", "brief", f"{c}_{tag}")
        for rn, r in readers.items():
            a = E.R.parse(r.chat(E.READ_SYS, A.read_prompt(w, b), f"read_{c}_{tag}"))
            out.append(dict(reader=rn, window=w["id"], cond=c, order=order, ok=len(a) == len(w["topics"]), words=len(b.split()), memory=len(body.split()), brief=b, answers=a, note=body if c in ("running", "ledger", "ledger_counted") else ""))
    return out


class Mock:
    def chat(self, system, user, tag):
        if system == E.WRITE_SYS:
            return dict(text=json.dumps({"brief" if '"brief"' in user else "note": user[-900:]}), finish="stop")
        n = len(re.findall(r"^\d+\. ", user, flags=re.M)); r = np.random.default_rng(len(user))
        return dict(text=json.dumps({str(i + 1): str(r.choice(["none", "new", "ended"])) for i in range(n)}), finish="stop")


def run(a):
    from build import texts
    T = texts(a.folder); out = Path(tempfile.mkdtemp()) if a.mock else HERE / "out"; mk = lambda m: Mock() if a.mock else Free(m, HERE / "cache" / re.sub(r"\W+", "_", m))
    api, readers, res = mk(a.writer), {r: mk(r) for r in a.readers}, []
    with ThreadPoolExecutor(int(os.environ.get("WORKERS", 4))) as ex:
        for k, f in [((w["id"], o), ex.submit(one, api, readers, w, o, T)) for w in WINS[:a.windows] for o in ("fwd", "rev")]:
            try:
                res += [dict(x, writer=a.writer) for x in f.result()]
            except Exception as e:
                print("failed", k, type(e).__name__, str(e)[:150])
    f = out / "readings.json"; old = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
    f.write_text(json.dumps([o for o in old if o["writer"] != a.writer] + res, ensure_ascii=False), encoding="utf-8"); analyse(out)


def analyse(out):
    res = json.loads((out / "readings.json").read_text(encoding="utf-8")); print(len(res), "readings,", sum(not x["ok"] for x in res), "incomplete")
    z = pd.DataFrame([dict(c=x["cond"], w=x["words"], m=x["memory"]) for x in res]); print(z.groupby("c").mean().round(0)); f = HERE.parent / "free/out/articles_readings.json"
    if f.exists():
        ws = {(x["writer"], x["window"]) for x in res}; res += [x for x in json.loads(f.read_text(encoding="utf-8")) if (x["writer"], x["window"]) in ws]
    d = A.table([x for x in res if x["ok"]], WINS); ev = d[d.kind.isin(list(A.FLIP))]; rng = np.random.default_rng(0); rows = []
    r = ev.groupby(["writer", "reader", "cond", "kind"]).reported.mean().unstack(); r["both"] = ev.groupby(["writer", "reader", "cond"]).reported.mean()
    s = d[d.kind == "stays"]; r["false change"] = s.assign(f=s.said.isin(["enters", "ends", "both"])).groupby(["writer", "reader", "cond"]).f.mean(); r.round(4).to_csv(out / "rates.csv"); print(r.round(3))
    for (w, rd), x in ev.groupby(["writer", "reader"]):
        for part, y in (("all", x), ("enters", x[x.kind == "enters"]), ("leaves", x[x.kind == "ends"])):
            k = y.groupby(["event", "cond", "kind"]).reported.mean().groupby(["event", "cond"]).mean().unstack()
            rows += [dict(writer=w, reader=rd, part=part, contrast=f"{a} - {b}", **E.test((k[a] - k[b]).dropna(), rng))
                     for a, b in (("running", "articles"), ("running_log", "running"), ("notes", "articles"), ("notes", "running"), ("ledger", "running"), ("ledger", "articles"), ("ledger_counted", "ledger"), ("ledger_counted", "running"), ("ledger_counted", "articles")) if a in k and b in k]
    t = pd.DataFrame(rows); t.round(4).to_csv(out / "tests.csv", index=False); print(t.round(3).to_string())


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["run", "analyse"]); ap.add_argument("folder", nargs="?"); ap.add_argument("--writer"); ap.add_argument("--readers", nargs="*")
    ap.add_argument("--windows", type=int, default=99); ap.add_argument("--mock", action="store_true"); a = ap.parse_args()
    run(a) if a.cmd == "run" else analyse(HERE / "out")
