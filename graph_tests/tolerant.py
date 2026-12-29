"""Test J of PROTOCOL_5.md. Usage: python graph_tests/tolerant.py show | bits DATA_DIR | run MODEL | analyse"""
import sys
from concurrent.futures import ProcessPoolExecutor
from math import lgamma, log

_t, sys.argv = sys.argv, sys.argv[:1]
import rules as RU                                         # noqa: E402
from rules import *                                        # noqa: E402,F403
from condense import graphs, planted, rewire               # noqa: E402

sys.argv = _t
lb = lambda n, k: (lgamma(n + 1) - lgamma(k + 1) - lgamma(n - k + 1)) / log(2)


def length(A, lab):
    """Bits to give the partition, the number of links per pair of groups, and which links they are."""
    n, k = len(A), lab.max() + 1; Z = np.eye(k)[lab]; s = Z.sum(0); C = Z.T @ A @ Z; bits = np.log2(n) + lb(n - 1, k - 1) + (lgamma(n + 1) - sum(lgamma(x + 1) for x in s)) / log(2)
    for g in range(k):
        for h in range(g, k):
            N, e = (s[g] * (s[g] - 1) / 2, C[g, g] / 2) if g == h else (s[g] * s[h], C[g, h]); bits += np.log2(N + 1) + lb(N, e)
    return bits


def fit(A, k, seed):
    """One local optimum of the block model with k groups, from a spectral start."""
    from scipy.cluster.vq import kmeans2
    n = len(A); d = A.sum(1) + A.sum() / n; w, U = np.linalg.eigh(A / np.sqrt(np.outer(d, d))); U = U[:, np.argsort(-abs(w))[:k]]; rng = np.random.default_rng([seed, k]); U = U / (np.linalg.norm(U, axis=1, keepdims=True) + 1e-9)
    lab = kmeans2(U, k, minit="++", seed=rng, missing="warn")[1]
    for _ in range(30):
        Z = np.eye(k)[lab]; s = Z.sum(0); C = Z.T @ A @ Z; N = np.outer(s, s) - np.diag(s); P = np.clip((C + .1) / (N + 1), 1e-4, 1 - 1e-4); D = A @ Z
        like = D @ np.log(P).T + (s - Z - D) @ np.log(1 - P).T; new = like.argmax(1)
        if (new == lab).all():
            break
        move = rng.random(n) < .7; lab = np.where(move, new, lab)
    return np.unique(lab, return_inverse=True)[1]


def blocks(A, kmax=16, starts=8):
    import warnings
    warnings.simplefilter("ignore"); best = (length(A, np.zeros(len(A), int)), np.zeros(len(A), int)); one = best[0]
    for k in range(2, min(kmax, len(A) // 2) + 1):
        for s in range(starts):
            lab = fit(A, k, s); b = length(A, lab)
            if b < best[0]:
                best = (b, lab)
    return one, *best


def program2(A, L):
    _, _, lab = blocks(A); k = lab.max() + 1
    if k == 1:
        return hub(A, L)                                   # no group is worth its description: fall back to the hub list
    order = np.argsort(-np.bincount(lab), kind="stable"); num = {g: i + 1 for i, g in enumerate(order)}; Z = np.eye(k)[lab]; s = Z.sum(0); C = Z.T @ A @ Z; dens = A.sum() / (len(A) * (len(A) - 1)); R = []
    for g in range(k):
        for h in range(g, k):
            N, e = (s[g] * (s[g] - 1) / 2, C[g, g] / 2) if g == h else (s[g] * s[h], C[g, h])
            if N and e / N >= max(.3, 2 * dens):
                R.append((e, f"Most members of group {num[g]} are linked to each other." if g == h else f"Most members of group {num[g]} are linked to most members of group {num[h]}."))
    return [f"Group {num[g]}: {', '.join(L[v] for v in np.flatnonzero(lab == g))}." for g in order] + [r for _, r in sorted(R, key=lambda r: -r[0])]


def job(a):
    n, s, r, A = a; A = rewire(A, r) if r else A; one, b, lab = blocks(A, 12, 4); return dict(graph=n, sample=s, control=r, bits_one=one, bits=b, saving=1 - b / one, groups=lab.max() + 1)


def bits(data):
    G = [(n, s, A) for n, s, A in graphs(data) if s == 0 and len(A) <= 256]
    with ProcessPoolExecutor(4) as ex:
        d = pd.DataFrame(ex.map(job, [(n, s, r, A) for n, s, A in G for r in range(21)]))
    o, c = d[d.control == 0].set_index("graph"), d[d.control > 0].groupby("graph").saving.agg(["mean", "max"]); t = o[["bits_one", "bits", "saving", "groups"]].assign(control=c["mean"], control_max=c["max"]); t["excess"] = t.saving - t.control
    t.round(5).to_csv(OUT / "tolerant_bits.csv"); print(t.round(3).to_string())


def analyse():
    res = []
    for p in sorted(OUT.glob("tolerant_*.csv")):
        who = p.stem[9:]
        if who in ("bits", "tests"):
            continue
        d = pd.read_csv(p); print(who); print(d.pivot_table(index="text", columns="moved", values="auc").round(3).to_string()); w = d[d.moved >= .2].pivot_table(index=["graph", "moved"], columns="text", values="auc")
        for a, b in (("tolerant", "program"), ("tolerant first", "paper"), ("tolerant", "hub list"), ("tolerant first", "tolerant")):
            v = (w[a] - w[b]).dropna().groupby("graph").mean(); res.append(dict(model=who, comparison=f"{a} - {b}", diff=v.mean(), sd=v.std(), n=len(v), p=flip(v)))
    r = pd.DataFrame(res); r.round(5).to_csv(OUT / "tolerant_tests.csv", index=False); print(r.round(4).to_string())


if __name__ == "__main__":
    if sys.argv[1] == "show":
        for x in (.1, .2, .4, .6, 1):
            A, true, _ = planted(x, 99); one, b, lab = blocks(A); from sklearn.metrics import adjusted_rand_score as ari
            print("\n==", x, "groups", lab.max() + 1, "agreement with the hidden ones %.2f" % ari(true, lab), "bits %.0f -> %.0f" % (one, b)); print(" ".join(program2(A, NAMES))[-420:])
    elif sys.argv[1] == "bits":
        bits(sys.argv[2])
    elif sys.argv[1] == "run":
        RU.program2 = program2; RU.TEXTS = ["program", "tolerant", "hub list", "paper", "tolerant first"]; RU.run(sys.argv[2], range(10, 20), (.1, .2, .4, .6), "_tolerant")
        (OUT / f"rules_{sys.argv[2]}_tolerant.csv").rename(OUT / f"tolerant_{sys.argv[2]}.csv"); (OUT / f"rules_{sys.argv[2]}_tolerant_texts.json").rename(OUT / f"tolerant_{sys.argv[2]}_texts.json")
    else:
        analyse()
