"""Test Q of PROTOCOL_11.md: codes in place of names while writing. Usage: python graph_tests/codes.py planted MODEL | news MODEL | analyse"""
import sys

_z, sys.argv = sys.argv, sys.argv[:1]
from meaning import *                                      # noqa: E402,F403
from rules import unmask                                   # noqa: E402
from replicate import tries                                # noqa: E402
from strict import Stated                                  # noqa: E402
import re                                                  # noqa: E402

sys.argv = _z
CAT = {w.lower(): i for i, c in enumerate(CATEGORIES) for w in c}; PAT = re.compile(r"\b(" + "|".join(CAT) + r")s?\b")


def in_a_row(text):
    out, cur, mem = set(), None, []
    for m in PAT.finditer(text.lower()):
        c = CAT[m[1]]; mem = mem + [m[1]] if c == cur else [m[1]]; cur = c
        if len(set(mem)) >= 6:
            out.add(c)
    return len(out)


def planted_(who):
    R, api = client(who); rows, B = [], []
    def go(k, x, s, t, coded):
        L = names(k, x, s); code = [NAMES[i] for i in np.random.default_rng([s, 101]).permutation(64)] if coded else None
        a, b = one(R, api, x, s, [t], planted(x, s)[0], L, "objects", mark="_code" if coded else "", mask=code); return dict(names=k, codes=coded, grouped=in_a_row(b[0]["brief"]), **a[0]), dict(names=k, codes=coded, **b[0])
    with ThreadPoolExecutor(8) as ex:
        for j, f in [(j, ex.submit(go, *j)) for j in [(k, x, s, t, c) for s in range(40, 50) for x in LV for k in KIND for t in ("guided", "condensed first") for c in (False, True)]]:
            try:
                a, b = f.result(); rows.append(a); B.append(b)
            except Exception as e:                           # noqa: BLE001
                print("failed", j, type(e).__name__, str(e)[:100], flush=True)
    pd.DataFrame(rows).to_csv(OUT / f"codes_planted_{who}.csv", index=False); (OUT / f"codes_planted_{who}_texts.json").write_text(json.dumps(B, ensure_ascii=False), encoding="utf-8")


def news_(who):
    f, L, V = O.features(64); R, api = client(who); reader = client("qwen35")[1]; S = Stated(L); all_codes = list(invented(list(range(len(L)))).values()); rows, B = [], []

    def go(r):
        q = questions(f, 64, r); rng = np.random.default_rng([64, r, 2]); E = [tuple(map(int, e)) for e in f[["i", "j"]].values]; E = [E[i] for i in rng.permutation(len(E))]; W = [V[i] for i in rng.permutation(len(V))]
        code = [all_codes[i] for i in np.random.default_rng([r, 102]).permutation(len(L))]; ok = lambda x: len(str(x.get("brief", "")).split()) >= 500; out = []
        for c in (False, True):
            X = code if c else L; t = tries(R, api, R.BRIEF_SYS["paper"], write_prompt(R, "paper", X, f, W, E, LENGTHS[1000]), f"news_{r}" + ("_code" if c else ""), ok)["brief"]; t = unmask(t, code, L) if c else t
            p = [float(v) for h in (0, 40) for v in tries(R, reader, READER, read_prompt(t, q[h:h + 40], L), f"codes_{who}_{r}_{c}_{h}", lambda x: len(x.get("p", [])) == 40)["p"]]
            st, of = S.pairs(t), S.of; k = [bool(st[of[L[a]], of[L[b]]]) for a, b in E if of[L[a]] != of[L[b]]]; out.append((dict(writer=who, rep=r, codes=c, words=len(t.split()), stated=np.mean(k), auc=auc(p, [y for *_, y in q])), dict(writer=who, rep=r, codes=c, brief=t)))
        return out
    with ThreadPoolExecutor(4) as ex:
        for u in [ex.submit(go, r) for r in range(10)]:
            try:
                for a, b in u.result():
                    rows.append(a); B.append(b)
            except Exception as e:                           # noqa: BLE001
                print("failed", type(e).__name__, str(e)[:100], flush=True)
    pd.DataFrame(rows).to_csv(OUT / f"codes_news_{who}.csv", index=False); (OUT / f"codes_news_{who}_texts.json").write_text(json.dumps(B, ensure_ascii=False), encoding="utf-8")


def analyse():
    res = []
    add = lambda test, m, n, v: res.append(dict(test=test, model=m, comparison=n, diff=v.mean(), sd=v.std(), n=len(v), p=flip(v)))
    for p in sorted(OUT.glob("codes_planted_*.csv")):
        d = pd.read_csv(p); m = p.stem[14:]; print(m); print(d.pivot_table(index=["text", "names", "codes"], columns="moved", values="auc").round(3).to_string()); print(d.groupby(["text", "names", "codes"]).grouped.mean().round(2).unstack().to_string())
        w = d.pivot_table(index=["graph", "moved"], columns=["text", "names", "codes"], values="auc")
        for t in ("guided", "condensed first"):
            for k in KIND:
                add("planted", m, f"{t}, {k}: codes - names", (w[t, k, True] - w[t, k, False]).dropna().groupby("graph").mean())
    N = [pd.read_csv(p) for p in sorted(OUT.glob("codes_news_*.csv"))]
    if N:
        N = pd.concat(N); g = N.groupby(["writer", "codes"])[["stated", "auc", "words"]].mean().unstack(); g.round(4).to_csv(OUT / "codes_means_news.csv"); print(g.round(3).to_string())
        for m, d in N.groupby("writer"):
            for c in ("stated", "auc"):
                w = d.pivot(index="rep", columns="codes", values=c); add("news", m, f"{c}: codes - names", (w[True] - w[False]).dropna())
    r = pd.DataFrame(res); r.round(5).to_csv(OUT / "tests_codes.csv", index=False); print(r.round(4).to_string())


if __name__ == "__main__":
    {"planted": planted_, "news": news_}[sys.argv[1]](sys.argv[2]) if sys.argv[1] != "analyse" else analyse()
