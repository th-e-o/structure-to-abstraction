"""Test P of PROTOCOL_10.md. Usage: python graph_tests/names_news.py run MODEL | analyse"""
import sys

_q, sys.argv = sys.argv, sys.argv[:1]
from replicate import *                                    # noqa: E402,F403
from strict import Stated                                  # noqa: E402
from rules import flip                                     # noqa: E402

sys.argv = _q


def job(who, r):
    f, L, V = O.features(64); R, api = client(who); rng = np.random.default_rng([64, r, 91]); used = sorted({v for e in f[["i", "j"]].values for v in e}); deal = dict(zip(used, (int(v) for v in rng.permutation(used))))
    E0 = [tuple(map(int, e)) for e in f[["i", "j"]].values]; E = [(deal[a], deal[b]) for a, b in E0]; E = [E[i] for i in rng.permutation(len(E))]; V = [V[i] for i in rng.permutation(len(V))]
    brief = tries(R, api, R.BRIEF_SYS["paper"], write_prompt(R, "paper", L, f, V, E, LENGTHS[1000]), f"deal_{r}", lambda x: len(str(x.get("brief", "")).split()) >= 500)["brief"]
    S = Stated(L); st = S.pairs(brief); c = S.of; pair = lambda e: tuple(sorted((c[L[e[0]]], c[L[e[1]]]))); P = lambda es: {pair(e) for e in es if pair(e)[0] != pair(e)[1]}; given, orig = P(E), P(E0)
    share = lambda es: np.mean([bool(st[p]) for p in es]) if es else np.nan
    null = []
    for k in range(200):
        d = dict(zip(used, (int(v) for v in np.random.default_rng([r, k, 92]).permutation(used)))); null.append(share(P([(d[a], d[b]) for a, b in E0]) - given))
    return dict(writer=who, rep=r, words=len(brief.split()), given=share(given - orig), original=share(orig - given), chance=np.mean(null), leak=share(orig - given) - np.mean(null)), dict(writer=who, rep=r, brief=brief)


def analyse():
    d = pd.concat([pd.read_csv(p) for p in sorted(OUT.glob("names_news_*.csv")) if "means" not in p.stem]); m = d.groupby("writer").agg(n=("rep", "size"), given=("given", "mean"), original=("original", "mean"), chance=("chance", "mean"), leak=("leak", "mean"), p=("leak", flip)); c = pd.read_csv(OUT / "cross.csv").query("text == 'synthesis' and reader == 'qwen35'").groupby("writer").stated.mean()
    m["given, true names"] = c.reindex(m.index); m.round(5).to_csv(OUT / "names_news_means.csv"); print(m.round(4).to_string())


if __name__ == "__main__":
    if sys.argv[1] == "run":
        rows, B = [], []
        with ThreadPoolExecutor(4) as ex:
            for u in [ex.submit(job, sys.argv[2], r) for r in range(10)]:
                try:
                    a, b = u.result(); rows.append(a); B.append(b)
                except Exception as e:                       # noqa: BLE001
                    print("failed", type(e).__name__, str(e)[:120], flush=True)
        pd.DataFrame(rows).to_csv(OUT / f"names_news_{sys.argv[2]}.csv", index=False); (OUT / f"names_news_{sys.argv[2]}_texts.json").write_text(json.dumps(B, ensure_ascii=False), encoding="utf-8")
    analyse()
