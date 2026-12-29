"""Test B of PROTOCOL_paid.md: what can a reader recover from a synthesis of fixed length?
Usage: python graph_tests/reader.py run [reps] | analyse"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd
from scipy.stats import rankdata

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "omissions")]
import omissions as O                                      # noqa: E402
from direction import norm                                 # noqa: E402
from explore2 import comention                             # noqa: E402
from api import client                                     # noqa: E402

OUT = HERE / "out"
SIZES, LENGTHS = (16, 32, 64), {300: "270-330", 1000: "950-1050"}
WRITERS = [("paper", "luna"), ("abstract", "luna"), ("paper", "terra")]
ABSTRACT = ("write a synthesis for a reader who will later have to say which nodes are linked. You cannot list every relationship: "
            "state higher-level relationships that cover many edges at once (which groups of nodes are tied together, through which "
            "hubs, and what the exceptions are), so that the reader can infer the edges you do not state.")
READER = "You judge which pairs of nodes are linked in a graph you cannot see. Return strict JSON only."


def write_prompt(R, kind, L, th, V, E, words):
    task = R.TASK["paper"] if kind == "paper" else ABSTRACT
    return (f"This knowledge graph spans: {', '.join(R.THEME)}. NODES are variables/entities; EDGES are the stated relationships. "
            f"Using ONLY this graph, {task}\n\nNODES:\n{', '.join(L[v] for v in V)}\n\nEDGES:\n"
            + "\n".join(f"{L[a]} --influences--> {L[b]}" for a, b in E) + f'\n\nReturn JSON: {{"brief": "<{words} word brief>"}}')


def questions(f, g, rep):
    """40 true relations and 40 false ones: one end replaced by a node of the same theme and closest degree."""
    rng = np.random.default_rng([g, rep, 1]); G = nx.Graph(); G.add_edges_from(zip(f.i, f.j)); d = dict(G.degree())
    th = {**dict(zip(f.i, f.ta)), **dict(zip(f.j, f.tb))}; lab = {**dict(zip(f.i, f.a)), **dict(zip(f.j, f.b))}
    m = O.X.assign(O.X.cell(4, g)["m_g0_g1"]["ba"]); T, F = [], []
    ok = f[f.connector == 0].reset_index(drop=True)
    for n in rng.permutation(len(ok)):
        a, b = int(ok.i[n]), int(ok.j[n])
        if rng.random() < .5:
            a, b = b, a
        used = {frozenset(p) for p in F}
        cand = [v for v in G if v not in (a, b) and th[v] == th[b] and not G.has_edge(a, v) and frozenset((a, v)) not in used
                and norm(lab[v]) != norm(lab[a]) and not (m[a] >= 0 and m[v] >= 0 and (m[a] == m[v] or tuple(sorted((m[a], m[v]))) in O.E0))]
        if not cand:
            continue
        gap = np.array([abs(np.log2(d[v]) - np.log2(d[b])) for v in cand]); best = [v for v, z in zip(cand, gap) if z == gap.min()]
        T.append((a, b)); F.append((a, int(best[rng.integers(len(best))])))
        if len(T) == 40:
            break
    q = [(*p, 1) for p in T] + [(*p, 0) for p in F]
    return [q[i] for i in rng.permutation(len(q))]


def lists(L, E, words, seed):
    """Random list and grouped list, filled up to the word count."""
    rng = np.random.default_rng(seed); o = [E[i] for i in rng.permutation(len(E))]
    def flat(k):
        return " ".join(f"{L[a]} influences {L[b]}." for a, b in o[:k])
    def grouped(k):
        deg = {}
        for e in o[:k]:
            for v in e:
                deg[v] = deg.get(v, 0) + 1
        by = {}
        for a, b in o[:k]:
            h, t = (a, b) if (deg[a], -a) >= (deg[b], -b) else (b, a); by.setdefault(h, []).append(t)
        return " ".join(f"{L[h]} is linked to {', '.join(L[t] for t in ts[:-1]) + ' and ' + L[ts[-1]] if len(ts) > 1 else L[ts[0]]}." for h, ts in by.items())
    out = {}
    for n, fn in (("random list", flat), ("grouped list", grouped)):
        k = max([k for k in range(1, len(o) + 1) if len(fn(k).split()) <= words] or [1]); out[n] = (fn(k), {frozenset(e) for e in o[:k]})
    return out


def read_prompt(text, qs, L):
    head = ("A knowledge graph about current affairs (energy, war, trade rivalry, currencies) was described in the text below, which may leave many of its links out.\n\nTEXT:\n" + text
            if text else "A knowledge graph about current affairs (energy, war, trade rivalry, currencies) was built from news headlines. No description of it is available.")
    return (head + "\n\nFor each pair, give the probability (0 to 100) that the graph contains a direct link between the two nodes. Use what is stated, "
            "what can be inferred from it, and general knowledge. Use the whole range.\n\nPAIRS:\n"
            + "\n".join(f"{i+1}. {L[a]} / {L[b]}" for i, (a, b, _) in enumerate(qs)) + f'\n\nReturn JSON: {{"p": [{len(qs)} numbers, in order]}}')


def run(reps):
    (R, luna), (_, terra) = client("luna"), client("terra"); api = dict(luna=luna, terra=terra)
    feat = {g: O.features(g) for g in SIZES}; qs = {(g, r): questions(feat[g][0], g, r) for g in SIZES for r in range(reps)}

    def read(text, g, r, tag):
        L = feat[g][1]; q = qs[g, r]; p = []
        for h in (0, 40):
            for t in range(3):
                x = R.parse(luna.chat(READER, read_prompt(text, q[h:h + 40], L), f"read_{tag}_{h}_{t}")).get("p", [])
                if len(x) == 40:
                    break
            else:
                raise ValueError("reader returned a wrong number of answers")
            p += [float(v) for v in x]
        return p

    def job(g, r, words, kind, who):
        f, L, V = feat[g]; rng = np.random.default_rng([g, r, 2])
        E = [tuple(map(int, e)) for e in f[["i", "j"]].values]
        E = [E[i] for i in rng.permutation(len(E))]; V = [V[i] for i in rng.permutation(len(V))]; tag = f"g{g}_r{r}_w{words}_{kind}_{who}"
        w = api[who].chat(R.BRIEF_SYS["paper"].replace("950-1050", LENGTHS[words]), write_prompt(R, kind, L, feat[g][0], V, E, LENGTHS[words]), "write_" + tag)
        brief = str(R.parse(w).get("brief", "")); n = len(brief.split())
        if w["finish"] != "stop" or n < words / 2:
            raise ValueError(f"brief of {n} words")
        x = luna.chat(R.EXTRACT_SYS, R.extract_prompt(brief), "x_" + tag); tr = [t for t in (R.parse(x).get("triples") or []) if isinstance(t, dict)]
        pairs = {frozenset((norm(t.get("s", "")), norm(t.get("o", "")))) for t in tr}; _, co = comention(L, brief)
        texts = {"synthesis": (brief, None), **lists(L, E, n, [g, r, words, 3])}; rows = []
        for c, (t, listed) in texts.items():
            for (a, b, y), p in zip(qs[g, r], read(t, g, r, f"{tag}_{c}")):
                st = frozenset((norm(L[a]), norm(L[b]))) in pairs if listed is None else frozenset((a, b)) in listed
                rows.append(dict(N=4 * g, rep=r, words=words, prompt=kind, writer=who, text=c, a=L[a], b=L[b], linked=y, p=p, stated=st, comention=bool(co[a, b]) if listed is None else st, actual_words=len(t.split())))
        return rows, dict(N=4 * g, rep=r, words=words, prompt=kind, writer=who, brief=brief, triples=len(tr), random_list=len(texts["random list"][1]), grouped_list=len(texts["grouped list"][1]))

    def prior(g, r):
        return [dict(N=4 * g, rep=r, words=0, prompt="-", writer="-", text="no text", a=feat[g][1][a], b=feat[g][1][b], linked=y, p=p, stated=False, comention=False, actual_words=0)
                for (a, b, y), p in zip(qs[g, r], read("", g, r, f"prior_g{g}_r{r}"))], None
    js = [(prior, (g, r)) for g in SIZES for r in range(reps)] + [(job, (g, r, w, k, m)) for r in range(reps) for g in SIZES for w in LENGTHS for k, m in WRITERS]
    rows, briefs = [], []
    with ThreadPoolExecutor(32) as ex:
        for j, f in [(j, ex.submit(j[0], *j[1])) for j in js]:
            try:
                a, b = f.result(); rows += a; briefs += [b] if b else []
            except Exception as e:
                print("failed", j[1], type(e).__name__, str(e)[:120])
    print(len(briefs), "syntheses", f"luna ${luna.spent:.3f} terra ${terra.spent:.3f}")
    suffix = "" if reps >= 10 else "_trial"
    pd.DataFrame(rows).to_csv(OUT / f"reader_answers{suffix}.csv.gz", index=False); (OUT / f"reader_briefs{suffix}.json").write_text(json.dumps(briefs, ensure_ascii=False), encoding="utf-8")


def auc(p, y):
    p, y = np.asarray(p, float), np.asarray(y, bool); n, m = y.sum(), (~y).sum()
    return (rankdata(p)[y].sum() - n * (n + 1) / 2) / (n * m) if n and m else np.nan


def flip(v):
    v = np.asarray(v, float); v = v[~np.isnan(v)]; n = len(v)
    S = 1 - 2 * ((np.arange(2 ** n)[:, None] >> np.arange(n)) & 1)
    return (np.abs(S @ v) >= abs(v.sum()) - 1e-9).mean()


def analyse(suffix=""):
    d = pd.read_csv(OUT / f"reader_answers{suffix}.csv.gz"); pr = d[d.text == "no text"].set_index(["N", "rep", "a", "b"]).p; rows = []
    d["prior"] = [pr.get(k, np.nan) for k in zip(d.N, d.rep, d.a, d.b)]
    for k, x in d[d.text != "no text"].groupby(["N", "words", "prompt", "writer", "text", "rep"]):
        out = x[(x.linked == 0) | ~(x.stated | x.comention)]; T = x[x.linked == 1]
        rows.append(dict(zip(["N", "words", "prompt", "writer", "text", "rep"], k), auc=auc(x.p, x.linked), auc_prior=auc(x.prior, x.linked), stated=T.stated.mean(), stated_or_together=(T.stated | T.comention).mean(),
                         auc_omitted=auc(out.p, out.linked), auc_omitted_prior=auc(out.prior, out.linked), actual_words=x.actual_words.iloc[0]))
    r = pd.DataFrame(rows); r.round(5).to_csv(OUT / f"reader_scores{suffix}.csv", index=False)
    keys = ["N", "words", "prompt", "writer"]; m = r.groupby(keys + ["text"]).mean(numeric_only=True).drop(columns="rep"); m.round(4).to_csv(OUT / f"reader_means{suffix}.csv"); print(m.round(3).to_string())
    res = []
    for k, x in r.groupby(keys):
        w = x.pivot(index="rep", columns="text"); s = "synthesis"
        for n, v in (("synthesis - random list", w["auc"][s] - w["auc"]["random list"]), ("synthesis - grouped list", w["auc"][s] - w["auc"]["grouped list"]), ("synthesis - no text", w["auc"][s] - w["auc_prior"][s]),
                     *((f"omitted, {t} - no text", w["auc_omitted"][t] - w["auc_omitted_prior"][t]) for t in (s, "random list", "grouped list"))):
            res.append(dict(zip(keys, k), comparison=n, diff=v.mean(), sd=v.std(), p=flip(v), briefs=v.notna().sum()))
    q = pd.DataFrame(res); q.round(5).to_csv(OUT / f"reader_tests{suffix}.csv", index=False); print(q.round(3).to_string())


if __name__ == "__main__":
    if sys.argv[1] == "run":
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 10; run(n); analyse("" if n >= 10 else "_trial")
    else:
        analyse()
