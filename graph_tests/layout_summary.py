"""Test AA of PROTOCOL_22.md. Usage: python graph_tests/layout_summary.py run KG ICEWS WRITER... | again KG | analyse"""
import re
import sys

_l, sys.argv = sys.argv, sys.argv[:1]
from sorting import *                                      # noqa: E402,F403
from sorting import W                                      # noqa: E402

sys.argv = _l
LAY, N = {"one per line": "random order", "neighbours": "full neighbour list"}, 600


def said(text, A, L):
    ix = {n: i for i, n in enumerate(L)}; P = set()
    for x in re.split(r"(?<=[.!?;])\s+|\n", text.lower()):
        v = sorted({ix[t] for t in re.findall(r"[a-z]+", x) if t in ix}); P |= {(a, b) for i, a in enumerate(v) for b in v[i + 1:]}
    t = sum(A[a, b] for a, b in P); return t / (A.sum() / 2), t / len(P) if P else np.nan


def one_(who, g, A, s, lay):
    s += 20; L = names(len(A), s); R, _ = client("gemma"); api = FreeApi({"fast": "deepseek", "gemma": "gemma", "qwen35": "qwen35"}[who])
    if who == "fast":
        api.extra = dict(reasoning_effort="none")
    V = np.random.default_rng([s, 143]).permutation(len(A)); x = order(LAY[lay], A, L, s)
    if lay == "one per line":
        x = "\n".join(" -- ".join(l.rstrip(".").split(" is linked to ")) for l in x.split("\n"))
    p = f"This knowledge graph links {len(A)} objects. NODES are the objects; EDGES are the links (they have no direction). Using ONLY this graph, {R.TASK['paper']}\n\nNODES:\n{', '.join(L[v] for v in V)}\n\nEDGES:\n{x}\n\nReturn JSON: {{\"brief\": \"<{N - 20}-{N} word brief>\"}}"
    b = tries(R, api, R.BRIEF_SYS["paper"].replace("950-1050", f"{N - 20}-{N}"), p, f"lay_{who}_{g}_{s}_{lay}", lambda y: len(str(y.get("brief", "")).split()) >= .4 * N)["brief"]; full = len(b.split()); b = " ".join(b.split()[:N]); st, pr = said(b, A, L)
    return {**W.other("deepseek", A, g, s, "lay" + who, lay, b), "writer": who, "full": full, "stated": st, "precision": pr}, dict(writer=who, graph=g, rep=s, text=lay, brief=b)


def analyse(pat="layout_*.csv", out="layout_tests"):
    d = pd.concat([pd.read_csv(p) for p in sorted(OUT.glob(pat)) if "tests" not in p.stem]); d["two"] = d[["alike", "between"]].mean(axis=1); d["overall"] = d[list(KIN)].mean(axis=1); c = ["overall", "two", *KIN, "stated", "precision", "words"]; print(d.groupby(["writer", "text"])[c].mean().round(3).to_string()); res = []
    for w, x in d.groupby("writer"):
        for k in c:
            q = x.pivot_table(index=["graph", "rep"], columns="text", values=k); v = (q["neighbours"] - q["one per line"]).dropna().groupby("graph").mean(); res.append(dict(writer=w, kind=k, diff=v.mean(), above=int((v > 0).sum()), graphs=len(v), p=flip2(v.values)))
    r = pd.DataFrame(res); r.round(5).to_csv(OUT / f"{out}.csv", index=False); print(r.round(4).to_string())


if __name__ == "__main__":
    if sys.argv[1] == "run":
        D = ten(*sys.argv[2:4])
        for who in sys.argv[4:]:
            rows, B = [], []
            with ThreadPoolExecutor(6) as ex:
                for j, f in [((g, s, l), ex.submit(one_, who, g, D[g], s, l)) for s in range(3) for g in D for l in LAY]:
                    try:
                        a, b = f.result(); rows.append(a); B.append(b)
                    except Exception as e:                   # noqa: BLE001
                        print("failed", who, j, type(e).__name__, str(e)[:100], flush=True)
            pd.DataFrame(rows).to_csv(OUT / f"layout_{who}.csv", index=False); (OUT / f"layout_{who}_texts.json").write_text(json.dumps(B, ensure_ascii=False), encoding="utf-8")
    if sys.argv[1] == "again":                              # replication on the eight graphs of test X
        D = load8(sys.argv[2])
        with ThreadPoolExecutor(6) as ex:
            Z = list(ex.map(lambda j: one_("qwen35", j[1], D[j[1]][0], j[0], j[2]), [(s, g, l) for s in range(4) for g in D for l in LAY]))
        pd.DataFrame([a for a, _ in Z]).to_csv(OUT / "again_layout.csv", index=False); (OUT / "again_layout_texts.json").write_text(json.dumps([b for _, b in Z], ensure_ascii=False), encoding="utf-8")
        analyse("again_layout.csv", "again_layout_tests"); sys.exit()
    analyse()
