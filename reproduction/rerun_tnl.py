"""Repeat the TNL round trip (G1 -> brief -> G2) with a current model, from the source graphs
stored in dashboard/graph_linkage_explorer.html.

Conditions
  paper            the paper's prompt: summarise the OVERALL situation, 950-1050 words
  exhaustive_1000  restate every relation, same length
  exhaustive_free  restate every relation, no length limit
  template         no writing model: one sentence per edge (what the extractor alone loses)

`paper` covers all 20 cells; the others cover 1 and 4 themes. The extraction prompt, embedding
model, threshold and scores are the paper's. Differences from the paper: another model, one
line per undirected edge (the explorer does not keep edge directions), a higher output cap.

Usage: python reproduction/rerun_tnl.py estimate            no call, prints the expected cost
       python reproduction/rerun_tnl.py mock                no call, checks the whole chain
       python reproduction/rerun_tnl.py run [--budget 9]    paid calls, resumable
       python reproduction/rerun_tnl.py run --only s4g8 --reps 1      a small trial
"""
import argparse
import hashlib
import json
import os
import re
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from recompute_from_explorer import chance, coverage, edge_set, load, transmission

HERE = Path(__file__).resolve().parent
MODEL, EMBED = "gpt-6.1-terra", "text-embedding-3-small"
PRICE_IN, PRICE_OUT, PRICE_EMB = 1.00, 5.00, 0.02           # $ per million tokens
EFFORT, MAX_OUT = "low", 40000
TAU = 0.45
THEME = ["Strait of Hormuz / energy", "Russia-Ukraine war", "US-China rivalry",
         "currency / monetary policy"]
CONDS = ["paper", "exhaustive_1000", "exhaustive_free", "template"]
BRIEF_SYS = {
    "paper": "You write a thorough factual situation brief, 950-1050 words, concrete, "
             "no preamble. Return strict JSON only.",
    "exhaustive_1000": "You write a thorough factual situation brief, 950-1050 words, concrete, "
                       "no preamble. Return strict JSON only.",
    "exhaustive_free": "You write a thorough factual situation brief, as long as needed, "
                       "concrete, no preamble. Return strict JSON only."}
TASK = {
    "paper": "summarize the OVERALL situation in depth: main actors/factors, how they drive each "
             "other, and how the themes connect.",
    "exhaustive": "restate EVERY relationship listed under EDGES in prose. Do not omit, merge or "
                  "generalize any of them, and keep the node names as written."}
SIZE = {"paper": "<950-1050 word brief>", "exhaustive_1000": "<950-1050 word brief>",
        "exhaustive_free": "<brief, as long as needed>"}


def brief_prompt(cond, labels, edges, themes):
    task = TASK["paper" if cond == "paper" else "exhaustive"]
    world = ", ".join(THEME[t] for t in sorted(set(themes)) if t < 4)
    return (f"This knowledge graph spans: {world}. NODES are variables/entities; EDGES are the "
            f"stated relationships. Using ONLY this graph, {task}\n\n"
            f"NODES:\n{', '.join(labels)}\n\nEDGES:\n"
            + "\n".join(f"{labels[a]} --influences--> {labels[b]}" for a, b in edges)
            + f'\n\nReturn JSON: {{"brief": "{SIZE[cond]}"}}')


EXTRACT_SYS = "You extract knowledge-graph triples. JSON only."


def extract_prompt(brief):
    return ("Extract the factual (subject, relation, object) triples asserted in this brief. "
            "Subjects/objects are the named entities or variables; keep their wording. "
            "Only relations the text actually asserts.\n\nBRIEF:\n" + brief +
            '\n\nReturn JSON: {"triples": [{"s": "...", "r": "...", "o": "..."}, ...]}')


class BudgetReached(Exception):
    pass


class Api:
    """Cached calls with a hard spending limit: a call starts only if its worst plausible cost
    still fits. Spending is saved next to the cache, so the limit holds across runs."""

    def __init__(self, cache, budget):
        from openai import OpenAI
        self.cache, self.budget = cache, budget
        self.ledger = cache / "spent.json"
        self.spent = json.loads(self.ledger.read_text())["usd"] if self.ledger.exists() else 0.0
        self.held, self.lock = 0.0, threading.Lock()
        self.vec = {}                                   # embeddings already read from disk
        # a key saved as a network secret is added by the proxy; the SDK still wants a value
        self.client = OpenAI(api_key=os.getenv("OPENAI_API_KEY") or "sk-placeholder", max_retries=5)

    def _call(self, hold, fn):
        with self.lock:
            if self.spent + self.held + hold > self.budget:
                raise BudgetReached(f"${self.spent:.2f} spent of ${self.budget:.2f}")
            self.held += hold
        cost = 0.0
        try:
            out, cost = fn()
            return out
        finally:
            with self.lock:
                self.held -= hold
                self.spent += cost
                self.ledger.write_text(json.dumps({"usd": self.spent}))

    def chat(self, system, user, tag):
        key = hashlib.sha256(json.dumps([MODEL, EFFORT, system, user, tag]).encode()).hexdigest()[:32]
        p = self.cache / f"{key}.json"
        if p.exists():
            return json.loads(p.read_text(encoding="utf-8"))

        def go():
            r = self.client.chat.completions.create(
                model=MODEL, reasoning_effort=EFFORT, max_completion_tokens=MAX_OUT,
                response_format={"type": "json_object"},
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}])
            u, c = r.usage, r.choices[0]
            rec = dict(tag=tag, text=c.message.content or "", finish=c.finish_reason,
                       tokens_in=u.prompt_tokens, tokens_out=u.completion_tokens)
            p.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
            return rec, (u.prompt_tokens * PRICE_IN + u.completion_tokens * PRICE_OUT) / 1e6
        return self._call((len(system + user) / 3 * PRICE_IN + MAX_OUT * PRICE_OUT) / 1e6, go)

    def embed(self, texts):
        path = lambda t: self.cache / f"e_{hashlib.sha256(t.encode()).hexdigest()[:24]}.json"
        todo = [t for t in dict.fromkeys(texts) if not path(t).exists()]
        for i in range(0, len(todo), 256):
            chunk = todo[i:i + 256]

            def go():
                r = self.client.embeddings.create(model=EMBED, input=[t[:8000] for t in chunk])
                for t, d in zip(chunk, r.data):
                    path(t).write_text(json.dumps(d.embedding))
                return None, r.usage.total_tokens * PRICE_EMB / 1e6
            self._call(0.01, go)
        for t in texts:
            if t not in self.vec:
                self.vec[t] = np.array(json.loads(path(t).read_text()))
        M = np.stack([self.vec[t] for t in texts])
        return M / np.linalg.norm(M, axis=1, keepdims=True)


class Mock:
    """Offline stand-in: briefs restate the first 100 edges, extraction reads them back."""
    spent = 0.0

    def chat(self, system, user, tag):
        if system == EXTRACT_SYS:
            tr = [dict(s=a, r="influences", o=b)
                  for a, b in re.findall(r"\[(.+?)\] influences \[(.+?)\]", user)]
            text = json.dumps({"triples": tr})
        else:
            ed = re.findall(r"^(.+) --influences--> (.+)$", user, flags=re.M)[:100]
            text = json.dumps({"brief": " ".join(f"[{a}] influences [{b}]." for a, b in ed)})
        return dict(tag=tag, text=text, finish="stop", tokens_in=0, tokens_out=0)

    def embed(self, texts):
        M = np.stack([np.random.default_rng(int(hashlib.sha256(t.encode()).hexdigest()[:8], 16))
                      .normal(size=1536) for t in texts])
        return M / np.linalg.norm(M, axis=1, keepdims=True)


def parse(rec):
    m = re.search(r"\{[\s\S]+\}", rec["text"])
    try:
        return json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        return {}


def g2_of(triples):
    ix, ed = {}, []
    for t in triples:
        if not isinstance(t, dict):
            continue
        a, b = (str(t.get(k, "")).lower().strip() for k in ("s", "o"))
        if a and b and a != b:
            ed.append((ix.setdefault(a, len(ix)), ix.setdefault(b, len(ix))))
    return list(ix), edge_set(ed)


def assign(A, B):
    S = A @ B.T
    return np.where(S.max(1) >= TAU, S.argmax(1), -1)


def score(api, V0, e0, labels1, e1, labels2, e2, rng):
    if not labels2:
        return dict(g2_nodes=0, g2_edges=0, cov=0.0, chance=0.0, k=0, rec=0.0, prec=np.nan)
    V1, V2 = api.embed([x.lower().strip() for x in labels1]), api.embed(labels2)
    b0 = assign(V0, V2)
    k, rec, prec = transmission(e1, assign(V2, V1), e2)
    return dict(g2_nodes=len(labels2), g2_edges=len(e2), cov=coverage(e0, b0, e2, len(labels2)),
                chance=chance(e0, b0, e2, len(labels2), rng), k=k, rec=rec, prec=prec)


def jobs(P, only, reps, conds):
    for s in (1, 2, 3, 4):
        for g in (4, 8, 16, 32, 64):
            if only and f"s{s}g{g}" not in only:
                continue
            for c in conds:
                if c == "paper" or s in (1, 4):
                    for r in range(1 if c == "template" else reps):
                        yield s, g, c, r


def one(api, P, job):
    s, g, c, r = job
    G = P[f"data/s{s}g{g}.json"]["g1"]
    L, tag = G["labels"], f"{c}_s{s}g{g}_r{r}"
    if c == "template":
        if isinstance(api, Mock):
            brief = " ".join(f"[{L[a]}] influences [{L[b]}]." for a, b in G["edges"])
        else:
            brief = " ".join(f"{L[a]} influences {L[b]}." for a, b in G["edges"])
        w = dict(tokens_in=0, tokens_out=0, finish="stop")
    else:
        w = api.chat(BRIEF_SYS[c], brief_prompt(c, L, G["edges"], G["theme"]), tag)
        brief = str(parse(w).get("brief", ""))
    x = api.chat(EXTRACT_SYS, extract_prompt(brief), "x_" + tag) if brief.strip() else None
    triples = (parse(x).get("triples") or []) if x else []
    ok = bool(triples) and w["finish"] == "stop" and x["finish"] == "stop"
    return job, brief, triples, ok


def estimate(P, js):
    """Characters / 4 for the prompts; output guessed from the published runs plus reasoning."""
    tot = {}
    for s, g, c, r in js:
        G = P[f"data/s{s}g{g}.json"]["g1"]
        m = len(G["edges"])
        edge_tok = sum(len(G["labels"][a]) + len(G["labels"][b]) + 14 for a, b in G["edges"]) / 4
        words_tok = 1400 if c in ("paper", "exhaustive_1000") else edge_tok * 1.5 + 100
        n_tr = min(m * 1.3 + 10, 180) if c in ("paper", "exhaustive_1000") else m * 1.1 + 5
        cin = words_tok + 120 + (0 if c == "template" else edge_tok * 1.6 + 200)
        cout = n_tr * 32 + 1000 + (0 if c == "template" else words_tok + 1500)
        tot[c] = tot.get(c, 0) + (cin * PRICE_IN + cout * PRICE_OUT) / 1e6
    return tot


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["estimate", "mock", "run"])
    ap.add_argument("--budget", type=float, default=9.0)
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--conds", nargs="*", default=CONDS, choices=CONDS)
    a = ap.parse_args()
    P = load()
    js = list(jobs(P, a.only, a.reps, a.conds))
    est = estimate(P, js)
    print(f"{len(js)} briefs, estimated ${sum(est.values()):.2f}",
          {k: round(v, 2) for k, v in est.items()})
    if a.cmd == "estimate":
        return
    if a.cmd == "mock":
        api, out = Mock(), Path(tempfile.mkdtemp(prefix="rerun_mock_"))
    else:
        cache, out = HERE / "rerun_cache", HERE / "out_rerun"
        cache.mkdir(exist_ok=True); out.mkdir(exist_ok=True)
        api = Api(cache, a.budget)
    rng = np.random.default_rng(7)
    V0 = api.embed([x.lower().strip() for x in P["data/g0.json"]["labels"]])
    e0 = np.array(sorted(edge_set(P["data/g0.json"]["edges"])))

    # check of the scoring chain: the published G2 graphs, embedded afresh
    pub = []
    for s in (1, 2, 3, 4):
        for g in (4, 8, 16, 32, 64):
            C = P[f"data/s{s}g{g}.json"]
            for rep in C["reps"]:
                q = score(api, V0, e0, C["g1"]["labels"], edge_set(C["g1"]["edges"]),
                          rep["g2s"]["labels"], edge_set(rep["g2s"]["edges"]), rng)
                pub.append(dict(cond="published", s=s, g=g, N=s * g, rep=rep["rep"], ok=True,
                                g1_edges=len(edge_set(C["g1"]["edges"])),
                                words=len(rep["brief"].split()), **q))

    rows, graphs, stopped = [], [], False
    with ThreadPoolExecutor(max_workers=16) as ex:
        futs = [ex.submit(one, api, P, j) for j in js]
        for f, j in zip(futs, js):
            try:
                (s, g, c, r), brief, triples, ok = f.result()
            except BudgetReached as e:
                if not stopped:
                    print("budget reached:", e)
                stopped = True
                continue
            except Exception as e:                      # keep the other cells, report this one
                print("failed", j, type(e).__name__, str(e)[:200])
                continue
            G = P[f"data/s{s}g{g}.json"]["g1"]
            L2, e2 = g2_of(triples)
            q = score(api, V0, e0, G["labels"], edge_set(G["edges"]), L2, e2, rng)
            rows.append(dict(cond=c, s=s, g=g, N=s * g, rep=r, ok=ok,
                             g1_edges=len(edge_set(G["edges"])), words=len(brief.split()), **q))
            graphs.append(dict(cond=c, s=s, g=g, rep=r, brief=brief, triples=triples))
    d = pd.DataFrame(pub + rows)
    d.round(5).to_csv(out / "scores.csv", index=False)
    (out / "graphs.json").write_text(json.dumps(graphs, ensure_ascii=False), encoding="utf-8")
    print(f"{len(rows)}/{len(js)} briefs scored, {int((~d.ok).sum())} incomplete, "
          f"${api.spent:.2f} spent, results in {out}")
    ok = d[d.ok]
    for s in sorted(ok.s.unique()):
        for v in ("cov", "k", "rec", "prec", "words"):
            print(f"\n{v}, {s} theme(s)")
            print(ok[ok.s == s].pivot_table(index="cond", columns="N", values=v).round(3).to_string())


if __name__ == "__main__":
    main()
