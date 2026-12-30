"""Test N2 of PROTOCOL_8.md. Usage: python graph_tests/medical.py run MODEL DATA_DIR | analyse"""
import sys
from pathlib import Path

_d, sys.argv = sys.argv, sys.argv[:1]
from rules import *                                        # noqa: E402,F403
from condense import adjacency, walk                       # noqa: E402

sys.argv = _d
TX = ("no text", "hub list", "paper", "guided")


def relations(data):
    t = pd.read_csv(Path(data) / "UMLS" / "train.csv", dtype=str, keep_default_na=False); out = []
    for z in t.relation.value_counts().index[:5]:
        A, V = adjacency(walk(sorted(set(map(tuple, t[t.relation == z][["head", "tail"]].values))), 0)); out.append((z, A, [v.replace("_", " ") for v in V]))
    return out


def run(who, data):
    R, api = client(who); rows, B = [], []
    with ThreadPoolExecutor(6) as ex:
        F = []
        for s in range(700, 705):
            for z, A, V in relations(data):
                p = np.random.default_rng([s, 81]).permutation(len(V))
                F += [((z, k, s, t), ex.submit(one, R, api, "med_" + z, s, [t], A, L, "medical concepts")) for k, L in (("real", V), ("shuffled", [V[i] for i in p])) for t in TX]
        for (z, k, s, t), f in F:
            try:
                a, b = f.result(); rows += [dict(relation=z, names=k, shuffle=s, text=t, words=a[0]["words"], auc=a[0]["auc"])]; B += [dict(relation=z, names=k, shuffle=s, text=t, brief=b[0]["brief"])]
            except Exception as e:                           # noqa: BLE001
                print("failed", z, k, s, t, type(e).__name__, str(e)[:80], flush=True)
    pd.DataFrame(rows).to_csv(OUT / f"medical_{who}.csv", index=False); (OUT / f"medical_{who}_texts.json").write_text(json.dumps(B, ensure_ascii=False), encoding="utf-8")


def analyse():
    for p in sorted(OUT.glob("medical_*.csv")):
        d = pd.read_csv(p); print(p.stem); print(d.pivot_table(index=["relation", "names"], columns="text", values="auc").round(2).to_string()); w = d.pivot_table(index=["relation", "shuffle"], columns=["names", "text"], values="auc")
        for t in TX[1:]:
            v = ((w["real", t] - w["real", "no text"]) - (w["shuffled", t] - w["shuffled", "no text"])).dropna(); print(t, "gain, real - shuffled: %.3f, by relation" % v.mean(), v.groupby("relation").mean().round(2).to_dict())


if __name__ == "__main__":
    run(sys.argv[2], sys.argv[3]) if sys.argv[1] == "run" else None
    analyse()
