"""Second measure of PROTOCOL_23.md: relations extracted by qwen4-35b, names matched by embedding (0.75), loosely or one to one. Usage: python graph_tests/layout_extract.py WRITER..."""
import sys

who_ = sys.argv[1:]; sys.argv = sys.argv[:1] + ["none"]
from layout_paper import *                                 # noqa: E402,F403

sys.path.insert(0, str(HERE.parent / "names_control")); import common as C  # noqa: E402


def extract(b):
    R, api = client("qwen35"); tr = tries(R, api, R.EXTRACT_SYS, R.extract_prompt(b["brief"]), f"layx_{b['writer']}_{b['nodes']}_{b['rep']}_{b['layout']}", lambda x: isinstance(x.get("triples"), list) and len(x["triples"]) > 3)["triples"]
    return [(str(t["s"]), str(t["o"])) for t in tr if isinstance(t, dict) and t.get("s") and t.get("o")]


rows = []
for who in who_:
    B = json.load(open(OUT / f"paperlay_{who}_texts.json"))
    with ThreadPoolExecutor(5) as ex:
        T = list(ex.map(extract, B))
    for b, t in zip(B, T):
        f, L, V = O.features(b["nodes"] // 4); S = Stated(L); src = [L[v] for v in V]; ix = {v: i for i, v in enumerate(V)}; E = np.array([(ix[i], ix[j]) for i, j in f[["i", "j"]].values]); N = sorted({x.lower().strip() for p in t for x in p}); n = {x: i for i, x in enumerate(N)}; e2 = [(n[a.lower().strip()], n[c.lower().strip()]) for a, c in t]
        a, back = C.match(src, N, .75), C.match(N, src, .75); one = np.where((a >= 0) & (np.r_[back, -1][a] == np.arange(len(a))), a, -1)
        rows.append(dict(writer=who, nodes=b["nodes"], rep=b["rep"], layout=b["layout"], triples=len(t), loose=C.coverage(E, a, e2, len(N)), strict=C.coverage(E, one, e2, len(N))))
d = pd.DataFrame(rows); d.to_csv(OUT / "extracted_layout.csv", index=False); print(d.groupby(["writer", "nodes", "layout"])[["triples", "loose", "strict"]].mean().round(3).to_string()); res = []
for w, x in d.groupby("writer"):
    for k in ("loose", "strict"):
        G = {n: (lambda q: q["neighbours"] - q["one per line"])(y.pivot(index="rep", columns="layout", values=k)) for n, y in x.groupby("nodes")}
        for n, v in [*G.items(), ("256 - 64", G[256] - G[64])]:
            v = v.dropna(); res.append(dict(writer=w, kind=k, nodes=n, diff=v.mean(), n=len(v), p=flip(v)))
r = pd.DataFrame(res); r.round(5).to_csv(OUT / "extracted_layout_tests.csv", index=False); print(r.round(4).to_string())
