"""Not in the protocol. (1) Pairs with no link in the source graph: how often does the text name them together, by degree?
(2) Do connectors have support in the corpus graph? (3) Wider search for admissions that relations are left out."""
from aliases import *
pre = sys.argv[1] if len(sys.argv) > 1 else "order_"
rows = []
for g in (32, 64):
    f, L, V = features(g); print(4 * g, "corroborated: connectors", f[f.connector == 1].corroborated.mean().round(2), "others", f[f.connector == 0].corroborated.mean().round(2))
    sets = [(f"{pre}{4*g}", *order_data(pre, g, f, L))] + ([(f"published_{4*g}", *published_data(g, f, L))] if pre == "order_" else [])
    con, back = concepts(L); n = max(con) + 1; names = {flat(l): c for l, c in zip(L, con)}
    for c, k in back.items():
        if isinstance(k, int): names.update({a: c for a in GROUPS[k]})
    th = {c: L_t for c, L_t in zip(con, T.graph(X.P, g)[1])}
    for name, d, text in sets:
        y = merged(d, f, L, text, g); real = y[y.connector == 0]; e = real.drop_duplicates(["i", "j"])
        A = np.zeros((n, n), bool); u = y.drop_duplicates(["i", "j"]); A[u.i, u.j] = A[u.j, u.i] = True
        deg = A.sum(1); C = np.zeros((n, n))
        for t in text.values():
            M = named(t, names, n).astype(int); C += (M.T @ M) > 0
        C /= len(text); I, J = np.triu_indices(n, 1); ok = (deg[I] > 0) & (deg[J] > 0) & (np.array([th[i] == th[j] for i, j in zip(I, J)])); I, J = I[ok], J[ok]
        b = np.digitize(np.minimum(deg[I], deg[J]), [2, 3, 5]); c = np.digitize(np.maximum(deg[I], deg[J]), [6, 11, 21]); l = A[I, J]
        for q in range(4):                      # unlinked pairs weighted to the same high-end degrees as the linked ones
            w = np.array([((b == q) & l & (c == r)).sum() for r in range(4)], float); w /= w.sum()
            un = np.array([C[I, J][(b == q) & ~l & (c == r)].mean() if ((b == q) & ~l & (c == r)).any() else 0 for r in range(4)])
            rows.append(dict(data=name, degree_low_end=["1", "2", "3-4", "5+"][q], linked=C[I, J][(b == q) & l].mean(), unlinked=(w * un).sum()))
        pat = re.compile(r"[^.;]*(incomplete|not (?:exhaustive|all|every|list|cover)|selecti|omit|left out|leav\w+ out|cannot (?:cover|list|include)|further (?:links|edges)|among others|other (?:nodes|links|edges)|additional (?:nodes|links|edges)|numerous|too (?:many|numerous))[^.;]*", re.I)
        h = [[m.group(0).strip() for m in pat.finditer(t)] for t in text.values()]
        print(name, "wider search:", sum(bool(q) for q in h), "of", len(h)); [print("   -", s[:220]) for q in h for s in q[:2]]
r = pd.DataFrame(rows); r["difference"] = r.linked - r.unlinked
r.round(4).to_csv(OUT / f"{'' if pre == 'order_' else pre}unlinked_pairs.csv", index=False); print(r.round(3).to_string())
