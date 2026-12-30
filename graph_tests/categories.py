"""Test G of PROTOCOL_4.md. Usage: python graph_tests/categories.py run MODEL | analyse"""
import sys

_g, sys.argv = sys.argv, sys.argv[:1]
from replicate import *                                    # noqa: E402,F403
from condense import adjacency, rewire                     # noqa: E402

sys.argv = _g
CATS = ["country or bloc", "leader or official", "institution", "company", "energy or commodity", "market or asset", "economic variable", "military action or weapon", "talks or agreement", "place or infrastructure", "policy, law or sanction", "other event"]


def run(who):
    R, api = client(who); L = O.features(64)[1]; got = {}
    size = 32
    for h in range(0, len(L), size):
        part = L[h:h + size]; x = tries(R, api, "You classify labels. Return strict JSON only.", "Put each label, taken from news headlines, in exactly one category. Answer with the category number.\n\nCATEGORIES:\n" + "\n".join(f"{i+1}. {c}" for i, c in enumerate(CATS))
                                      + "\n\nLABELS:\n" + "\n".join(f"{i+1}. {v}" for i, v in enumerate(part)) + f'\n\nReturn JSON with one entry per label number: {{"1": category, ..., "{len(part)}": category}}', f"cat_{h}", lambda x: all(str(x.get(str(i + 1), "")).isdigit() and 1 <= int(x[str(i + 1)]) <= 12 for i in range(len(part))))
        got.update({h + i: int(v) - 1 for i, v in ((i, x[str(i + 1)]) for i in range(len(part)))})
    pd.DataFrame([dict(i=i, label=L[i], category=CATS[c]) for i, c in got.items()]).to_csv(OUT / f"categories_{who}.csv", index=False)


def bits(A, lab):
    k = lab.max() + 1; Z = np.eye(k)[lab]; C = Z.T @ A @ Z; d = C.sum(1); m = C.sum(); e = np.outer(d, d) / m; ok = C > 0
    return (C[ok] * np.log2(C[ok] / e[ok])).sum() / m


def draws(A, n=200):
    out = []; full = A.sum(1)
    for s in range(n):
        rng = np.random.default_rng([s, 41]); e = np.argwhere(np.triu(A)); h = e[rng.permutation(len(e))[: len(e) // 10]]; B = A.copy(); B[h[:, 0], h[:, 1]] = B[h[:, 1], h[:, 0]] = 0; d = B.sum(1); Q = []
        for a, b in h:
            if rng.random() < .5:
                a, b = b, a
            c = np.flatnonzero((A[a] == 0) & (np.arange(len(A)) != a) & (full > 0)); gap = abs(np.log1p(d[c]) - np.log1p(d[b])); Q.append((a, b, rng.choice(c[gap == gap.min()])))
        out.append((B, np.array(Q)))
    return out


def guess(D, lab=None):
    r = []
    for B, Q in D:
        d = B.sum(1)
        if lab is None:
            w = np.where(d > 1, 1 / np.log(np.maximum(d, 2)), 0); S = (B * w) @ B
        else:
            Z = np.eye(lab.max() + 1)[lab]; C = Z.T @ B @ Z; g = C.sum(1); S = ((C + 1) / (np.outer(g, g) / g.sum() + 1))[np.ix_(lab, lab)]
        t, f = S[Q[:, 0], Q[:, 1]], S[Q[:, 0], Q[:, 2]]; r.append(((t > f) + .5 * (t == f)).mean())
    return np.array(r)


def analyse():
    f, L, _ = O.features(64); th = {**dict(zip(f.i, f.ta)), **dict(zip(f.j, f.tb))}; f = f[f.connector == 0]; A, V = adjacency(list(zip(f.i, f.j))); D = draws(A); null = [rewire(A, 1000 + s) for s in range(200)]
    theme = np.unique([th[v] for v in V], return_inverse=True)[1]; labs = {"themes": theme}
    for p in sorted(OUT.glob("categories_*.csv")):
        if p.stem[11:] in ("summary",):
            continue
        c = pd.read_csv(p).set_index("i").category; c = np.unique([c[v] for v in V], return_inverse=True)[1]; labs[f"categories ({p.stem[11:]})"] = c; labs[f"theme x category ({p.stem[11:]})"] = np.unique(theme * 12 + c, return_inverse=True)[1]
    base = guess(D, theme); rows = [dict(labels="shared neighbours", guess=guess(D).mean())]
    for n, lab in labs.items():
        b0 = np.array([bits(x, lab) for x in null]); g = guess(D, lab); row = dict(labels=n, classes=lab.max() + 1, bits=bits(A, lab), bits_control=b0.mean(), excess=bits(A, lab) - b0.mean(), p_bits=(1 + (b0 >= bits(A, lab)).sum()) / 201, guess=g.mean(), gain_over_themes=g.mean() - base.mean())
        if "x" in n and "theme" in n:
            z = []
            for s in range(200):
                rng = np.random.default_rng([s, 43]); q = lab.copy()
                for t in np.unique(theme):
                    i = np.flatnonzero(theme == t); q[i] = lab[i][rng.permutation(len(i))]
                z.append(guess(D[:40], q).mean() - base[:40].mean())
            row.update(shuffled_gain=np.mean(z), p_gain=(1 + (np.array(z) >= g[:40].mean() - base[:40].mean()).sum()) / 201)
        rows.append(row)
    r = pd.DataFrame(rows); r.round(5).to_csv(OUT / "categories_summary.csv", index=False); print(r.round(3).to_string())
    C = [v for k, v in labs.items() if k.startswith("cat")]; print("agreement between models", (pd.read_csv(OUT / "categories_gemma.csv").category == pd.read_csv(OUT / "categories_qwen35.csv").category).mean() if len(C) == 2 else "")


if __name__ == "__main__":
    run(sys.argv[2]) if sys.argv[1] == "run" else analyse()
