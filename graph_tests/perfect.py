"""What would a perfect reader get from the computed texts of tests E and J? Added after the first results, to separate what a text says from what the model reads in it. No model.
Usage: python graph_tests/perfect.py [DATA_DIR of condense.py]"""
import re
import sys

_p, sys.argv = sys.argv, sys.argv[:1]
from tolerant import *                                     # noqa: E402,F403

sys.argv = _p


def says(text, L):
    """Matrix of links asserted by a computed text; exceptions removed."""
    ix = {v: i for i, v in enumerate(L)}; G = {}; Y = np.zeros((len(L), len(L)), bool); NO = Y.copy()
    who = lambda t: [m for p in re.split(r", | and ", t) for p in [re.sub(r"^(all members of|most members of) ", "", p.strip())] if p in ix or p in G for m in ([ix[p]] if p in ix else G[p])]
    for s in re.split(r"(?<=\.)\s+", text):
        s = s.rstrip(".")
        if m := re.match(r"Group (\d+): (.*)", s):
            G[f"group {m[1]}"] = [ix[v] for v in m[2].split(", ") if v in ix]
        elif m := re.match(r"Most members of (group \d+) are linked to each other", s):
            i = G.get(m[1], []); Y[np.ix_(i, i)] = True
        elif m := re.match(r"(?:All|Most) members of (group \d+) are linked to (.*)", s):
            Y[np.ix_(G.get(m[1], []), who(m[2]))] = True
        elif m := re.match(r"(\w+) not linked to (.*)", s):
            NO[ix[m[1]], who(m[2])] = True
        elif m := re.match(r"(\w+) is linked to (.*)", s):
            Y[ix[m[1]], who(m[2])] = True
    return (Y | Y.T) & ~(NO | NO.T)


def planted_texts():
    rows = []
    for name, seeds, levels, texts in (("E", range(10), LEVELS, ("random list", "hub list", "program")), ("J", range(10, 20), (.1, .2, .4, .6), ("hub list", "program", "tolerant"))):
        for s in seeds:
            for x in levels:
                A = planted(x, s)[0]; rng = np.random.default_rng([s, 31]); L = [NAMES[i] for i in rng.permutation(64)]; q = ask(A, s); E = [tuple(map(int, e)) for e in rng.permutation(np.argwhere(np.triu(A)))]
                T = {"random list": lambda: cut([f"{L[a]} is linked to {L[b]}." for a, b in E]), "hub list": lambda: cut(hub(A, L)), "program": lambda: cut(program(A, L)), "tolerant": lambda: cut(program2(A, L))}
                for t in texts:
                    Y = says(T[t](), L); rows.append(dict(test=name, graph=s, moved=x, text=t, auc=auc([Y[a, b] for a, b, _ in q], [y for *_, y in q]), covered=(Y & (A > 0)).sum() / A.sum(), wrong=(Y & (A == 0)).sum() / max(1, Y.sum())))
    d = pd.DataFrame(rows); d.round(5).to_csv(OUT / "perfect.csv", index=False); print(d.pivot_table(index=["test", "text"], columns="moved", values=["auc", "covered", "wrong"]).round(2).to_string())


def public(data):
    """Same reading for the graphs of test I: does the advantage of the program follow the excess saving when the reader makes no mistake?"""
    from scipy.stats import spearmanr
    from which_graphs import chosen
    c = pd.read_csv(OUT / "condense.csv"); c["key"] = c.graph + " #" + c["sample"].astype(str); ex = c[c.control == 0].set_index("key").saving - c[c.control > 0].groupby("key").saving.mean(); rows = []
    for n, A in chosen(data):
        for s in range(500, 505):
            m = len(A); names = NAMES if m == 64 else list(invented(list(range(m))).values()); rng = np.random.default_rng([s, 31]); L = [names[i] for i in rng.permutation(m)]; q = ask(A, s)
            for t, text in (("hub list", cut(hub(A, L))), ("program", cut(program(A, L))), ("tolerant", cut(program2(A, L)))):
                Y = says(text, L); rows.append(dict(graph=n, shuffle=s, text=t, auc=auc([Y[a, b] for a, b, _ in q], [y for *_, y in q]), covered=(Y & (A > 0)).sum() / A.sum()))
    d = pd.DataFrame(rows); w = d.pivot_table(index="graph", columns="text", values=["auc", "covered"]); w["excess"] = ex.reindex(w.index); w.columns = [" ".join(x).strip() if isinstance(x, tuple) else x for x in w.columns]
    w["gain"] = w["auc program"] - w["auc hub list"]; w.round(5).to_csv(OUT / "perfect_public.csv"); print(w.sort_values("excess").round(2).to_string()); print("rank correlation %.2f, p = %.4f" % spearmanr(w.excess, w.gain))


if __name__ == "__main__":
    public(sys.argv[1]) if len(sys.argv) > 1 else planted_texts()
