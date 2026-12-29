"""Test B of PROTOCOL_2.md. Usage: python graph_tests/structure.py mock | run | analyse"""
import sys
from concurrent.futures import ThreadPoolExecutor

_b = list(sys.argv)
from strict import *                                       # noqa: E402,F403
from shape import louvain                                  # noqa: E402

sys.argv = _b
g, W, REPS = 64, 1000, range(100, 120)
f, L, V0 = O.features(g); E0_ = [tuple(map(int, e)) for e in f[["i", "j"]].values]; G = nx.Graph(E0_); D = dict(nx.all_pairs_shortest_path_length(G)); deg = dict(G.degree())
TH = {**dict(zip(f.i, f.ta)), **dict(zip(f.j, f.tb))}; S = Stated(L)
GUIDED = ABSTRACT


def program():
    """Groups, hubs, members and main links between groups, as text."""
    V = sorted(G); lab = dict(zip(V, louvain(V, E0_, 0))); out = []; groups = sorted({v: [u for u in V if lab[u] == v] for v in set(lab.values())}.values(), key=len, reverse=True); name = {}
    for k, m in enumerate(groups, 1):
        inner = {v: sum(lab[u] == lab[v] for u in G[v]) for v in m}; m = sorted(m, key=lambda v: -inner[v]); hubs = m[:3]; name.update({v: (k, m[0]) for v in m})
        out.append(f"Group {k} has {len(m)} nodes. Its hubs are " + ", ".join(f"{L[h]} (linked to {inner[h]} of them)" for h in hubs) + ". Other members: " + ", ".join(L[v] for v in m[3:]) + ".")
    c = {}
    for a, b in E0_:
        if lab[a] != lab[b]:
            c.setdefault(tuple(sorted((name[a], name[b]))), []).append((a, b))
    for (a, b), e in sorted(c.items(), key=lambda x: -len(x[1]))[:12]:
        x, y = max(e, key=lambda p: deg[p[0]] + deg[p[1]]); out.append(f"Groups {a[0]} and {b[0]} are joined by {len(e)} links, such as {L[x]} with {L[y]}.")
    return " ".join(out)


def overview(r):
    """(a, b, 1 if they share a neighbour), then (a, b, 1 if a has more links)."""
    rng = np.random.default_rng([r, 7]); V = sorted(G); q1, q2, seen = [], [], set()
    while len(q1) < 40:
        a, b = (int(x) for x in rng.choice(V, 2, replace=False))
        if D[a].get(b, 99) != 2 or frozenset((a, b)) in seen:
            continue
        cand = [v for v in V if TH[v] == TH[b] and D[a].get(v, 99) > 2 and frozenset((a, v)) not in seen]
        if not cand:
            continue
        gap = np.array([abs(np.log2(deg[v] / deg[b])) for v in cand]); c = int(rng.choice(np.array(cand)[gap == gap.min()])); q1 += [(a, b, 1), (a, c, 0)]; seen |= {frozenset((a, b)), frozenset((a, c))}
    while len(q2) < 40:
        a, b = (int(x) for x in rng.choice(V, 2, replace=False))
        if TH[a] == TH[b] and deg[a] >= 2 * deg[b] and frozenset((a, b)) not in seen:
            seen.add(frozenset((a, b))); y = len(q2) % 2; q2.append((a, b, 1) if y else (b, a, 0))
    return [q1[i] for i in rng.permutation(40)], [q2[i] for i in rng.permutation(40)]


ASK = {"neighbour": "the probability (0 to 100) that some third node is directly linked to both of them", "more links": "the probability (0 to 100) that the first node has more direct links than the second"}


def ask(R, api, text, q, kind, tag):
    p = read_prompt(text, q, L)
    if kind != "link":
        a = p.index("For each pair, give") ; b = p.index(" Use what is stated,"); p = p[:a] + f"For each pair, give {ASK[kind]}." + p[b:]
    for t in range(3):
        x = R.parse(api.chat(READER, p, f"{tag}_{t}")).get("p", [])
        if len(x) == len(q):
            return [float(v) for v in x]
    raise ValueError("wrong number of answers")


def run(mock=False):
    (R, luna), (_, terra) = client("luna"), client("terra"); prog = program(); print(len(prog.split()), "words from the program"); Q = {r: (questions(f, g, r), *overview(r)) for r in REPS}
    if mock:
        print(prog[:900], "\n...", prog[-500:]); print([(L[a], L[b], y) for a, b, y in Q[100][1][:6] + Q[100][2][:6]]); return

    def text(r, n):
        rng = np.random.default_rng([g, r, 2]); e = [E0_[i] for i in rng.permutation(len(E0_))]; V = [V0[i] for i in rng.permutation(len(V0))]
        if n in ("no text", "program only"):
            return "" if n == "no text" else prog
        if n == "random list":
            return lists(L, e, len(text(r, "guided").split()), [g, r, W, 3])[n][0]
        p = write_prompt(R, "paper" if n == "paper" else "abstract", L, f, V, e, LENGTHS[W])
        if n == "structure first":
            p = p.replace("\n\nReturn JSON:", "\n\nSTRUCTURE computed from the graph by a program (use it to organise the synthesis):\n" + prog + "\n\nReturn JSON:")
        t = str(R.parse(luna.chat(R.BRIEF_SYS["paper"], p, f"st_{n}_{r}")).get("brief", "")); assert len(t.split()) > 500, len(t.split())
        return t

    def job(r, n):
        t = text(r, n); q, o1, o2 = Q[r]; rows = []; st = S.pairs(t) if t else None
        for who, api in (("luna", luna), ("terra", terra)):
            if who == "terra" and n not in ("no text", "guided", "structure first", "program only"):
                continue
            a = [v for h in (0, 40) for v in ask(R, api, t, q[h:h + 40], "link", f"st_{n}_{r}_{h}")]
            rows += [dict(text=n, rep=r, reader=who, kind="link", a=L[x], b=L[y], y=z, p=v) for (x, y, z), v in zip(q, a)]
        for k, o in (("neighbour", o1), ("more links", o2)):
            rows += [dict(text=n, rep=r, reader="luna", kind=k, a=L[x], b=L[y], y=z, p=v) for (x, y, z), v in zip(o, ask(R, luna, t, o, k, f"st_{n}_{r}_{k}"))]
        for w in rows:
            ca, cb = S.of[w["a"]], S.of[w["b"]]; w["same"] = ca == cb; w["stated"] = bool(st[ca, cb]) if t else False
        return rows, dict(text=n, rep=r, words=len(t.split()), brief=t)
    names = ["no text", "program only", "paper", "guided", "structure first", "random list"]; js = [(r, n) for r in REPS for n in names if n != "random list"]; rows, B = [], []
    for part in (js, [(r, "random list") for r in REPS]):          # the lists wait for the guided briefs, whose length they copy
        with ThreadPoolExecutor(12) as ex:
            for j, u in [(j, ex.submit(job, *j)) for j in part]:
                try:
                    a, b = u.result(); rows += a; B.append(b)
                except Exception as e:
                    print("failed", j, type(e).__name__, str(e)[:100])
    pd.DataFrame(rows).to_csv(OUT / "structure_answers.csv.gz", index=False); (OUT / "structure_briefs.json").write_text(json.dumps(B, ensure_ascii=False), encoding="utf-8"); print(f"luna ${luna.spent:.3f} terra ${terra.spent:.3f}")


def flip2(v, n=20000):
    v = np.asarray(v, float); v = v[~np.isnan(v)]; s = np.random.default_rng(0).choice([-1, 1], (n, len(v))); return (1 + (np.abs(s @ v) >= abs(v.sum()) - 1e-9).sum()) / (n + 1)


def analyse():
    d = pd.read_csv(OUT / "structure_answers.csv.gz"); d = d[~d.same]; rows = []
    for (rd, k), D in d.groupby(["reader", "kind"]):
        pr = D[D.text == "no text"].set_index(["rep", "a", "b"]).p
        for (t, r), x in D.groupby(["text", "rep"]):
            row = dict(reader=rd, kind=k, text=t, rep=r, auc=auc(x.p, x.y))
            if k == "link" and t != "no text" and all(i in pr.index for i in zip(x.rep, x.a, x.b)):
                x = x.assign(prior=pr.loc[list(zip(x.rep, x.a, x.b))].values); o = x[(x.y == 0) | ~x.stated]; row.update(unstated=int(o.y.sum()), gain=auc(o.p, o.y) - auc(o.prior, o.y), auc_unstated=auc(o.p, o.y))
            rows.append(row)
    r = pd.DataFrame(rows); r.round(5).to_csv(OUT / "structure_scores.csv", index=False)
    m = r.groupby(["reader", "kind", "text"]).agg(n=("auc", "size"), auc=("auc", "mean"), unstated=("unstated", "mean"), auc_unstated=("auc_unstated", "mean"), gain=("gain", "mean"), sd=("gain", "std"), p_gain=("gain", lambda v: flip2(v) if v.notna().any() else np.nan))
    m.round(5).to_csv(OUT / "structure_means.csv"); print(m.round(3).to_string()); res = []
    ga = {rd: x.pivot(index="rep", columns="text", values="gain") for rd, x in r[r.kind == "link"].groupby("reader")}; ov = r[r.kind != "link"].groupby(["text", "rep"]).auc.mean().unstack(0); au = {rd: x.pivot(index="rep", columns="text", values="auc") for rd, x in r[r.kind == "link"].groupby("reader")}
    for rd in ga:
        for a, b in (("structure first", "guided"), ("guided", "program only"), ("structure first", "program only"), ("guided", "paper")):
            if a in ga[rd] and b in ga[rd]:
                res.append(dict(measure=f"gain on unstated links, {rd}", comparison=f"{a} - {b}", v=ga[rd][a] - ga[rd][b])); res.append(dict(measure=f"all links, {rd}", comparison=f"{a} - {b}", v=au[rd][a] - au[rd][b]))
    for a, b in (("guided", "random list"), ("paper", "random list"), ("structure first", "random list"), ("program only", "random list"), ("structure first", "guided"), ("structure first", "program only"), ("guided", "no text"), ("paper", "no text")):
        res.append(dict(measure="overview", comparison=f"{a} - {b}", v=ov[a] - ov[b]))
    q = pd.DataFrame([dict(measure=x["measure"], comparison=x["comparison"], diff=x["v"].mean(), sd=x["v"].std(), n=x["v"].notna().sum(), p=flip2(x["v"])) for x in res]); q.round(5).to_csv(OUT / "structure_tests.csv", index=False); print(q.round(4).to_string())


if __name__ == "__main__":
    run(True) if sys.argv[1] == "mock" else run() if sys.argv[1] == "run" else None
    analyse() if sys.argv[1] != "mock" else None
