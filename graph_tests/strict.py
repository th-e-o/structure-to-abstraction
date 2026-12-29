"""Stricter "not stated": synonyms merged (list of omissions/aliases.py), and the two nodes never named in one sentence, or in two
consecutive ones (window 2). Usage: python graph_tests/strict.py     re-reads the first reader test (added, exploratory)"""
import sys

_argv, sys.argv = sys.argv, sys.argv[:1]
from reader import *                                       # noqa: E402,F403
import aliases as A                                        # noqa: E402

sys.argv = _argv


class Stated:
    def __init__(self, L):
        self.con, back = A.concepts(L); self.n = max(self.con) + 1; self.names = {A.flat(l): c for l, c in zip(L, self.con)}; self.of = {}
        for l, c in zip(L, self.con):
            self.of[l] = c
        for c, k in back.items():
            if isinstance(k, int):
                self.names.update({a: c for a in A.GROUPS[k]})

    def pairs(self, text, window=1):
        M = A.named(text, self.names, self.n).astype(int)
        if window == 2 and len(M) > 1:
            M = ((M[:-1] + M[1:]) > 0).astype(int)
        return (M.T @ M) > 0

    def __call__(self, text, a, b, window=1):
        return self.pairs(text, window)[self.of[a], self.of[b]]


if __name__ == "__main__":
    B = {(b["N"], b["rep"], b["words"], b["prompt"], b["writer"]): b["brief"] for b in json.loads((OUT / "reader_briefs.json").read_text(encoding="utf-8"))}
    d = pd.read_csv(OUT / "reader_answers.csv.gz"); d["reader"] = "luna"; c = pd.read_csv(OUT / "reader_check.csv.gz"); rows = []
    c = c[c.text.str.startswith(("syn", "no"))].assign(N=256, words=1000, writer="luna", reader="terra", prompt=lambda x: np.where(x.text.str.contains("abstract"), "abstract", "paper"))
    c["text"] = c.text.str.split(",").str[0]
    for N, g in ((128, 32), (256, 64)):
        S = Stated(O.features(g)[1])
        for D in (d, c):
            pr = D[(D.text == "no text") & (D.N == N)].set_index(["rep", "a", "b"]).p
            for (w, p, who, rd, r), x in D[(D.N == N) & (D.text == "synthesis") & (D.words == 1000)].groupby(["words", "prompt", "writer", "reader", "rep"]):
                x = x.assign(prior=pr.loc[list(zip(x.rep, x.a, x.b))].values, ca=[S.of[a] for a in x.a], cb=[S.of[b] for b in x.b]); x = x[x.ca != x.cb]
                for win in (1, 2):
                    M = S.pairs(B[N, r, w, p, who], win); st = M[x.ca, x.cb]
                    for neg in ("all false pairs", "false pairs not named together"):
                        o = x[(~st) & (x.linked == 1) | (x.linked == 0) & ((neg[:3] == "all") | ~st)]
                        rows.append(dict(N=N, prompt=p, writer=who, reader=rd, window=win, negatives=neg, rep=r, true_pairs=int(o.linked.sum()), gain=auc(o.p, o.linked) - auc(o.prior, o.linked)))
    r = pd.DataFrame(rows); t = r.groupby(["N", "prompt", "writer", "reader", "window", "negatives"]).agg(true_pairs=("true_pairs", "mean"), gain=("gain", "mean"), sd=("gain", "std"), p=("gain", flip))
    t.round(4).to_csv(OUT / "strict_first_test.csv"); print(t.round(3).to_string())
