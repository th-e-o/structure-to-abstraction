"""Second batch: extractor-free survival, position in the prompt, splitting by theme, output cap.
Usage: python exploration/explore2.py     writes exploration/out/*.csv
"""
import re
from explore import *


def norm(t): return re.sub(r"[^a-z0-9%$€. ]+", " ", t.lower().replace("‑", " ").replace("-", " "))


def comention(labels, brief):
    """(nodes named in the brief, pairs named in the same sentence), by literal string match."""
    sents = [" " + norm(x).replace(".", " ") + " " for x in re.split(r"(?<=[.;:!?])\s+", brief)]
    lab = [" ".join(norm(l).replace(".", " ").split()) for l in labels]
    sents = [" " + " ".join(x.split()) + " " for x in sents]
    M = np.array([[f" {l} " in x for x in sents] for l in lab], int)
    return M.sum(1) > 0, (M @ M.T) > 0


def main():
    rows, pos = [], []
    for L in (600, 1000, 2000):
        for s, g in CELLS:
            c0 = cell(s, g); c = c0 if L == 1000 else P.get(f"data/L{L}_s{s}g{g}.json")
            if not c: continue
            lab, th = c0["g1"]["labels"], c0["g1"]["theme"]
            e1 = sorted(eset(c0["g1"]["edges"])); S1 = set(e1); n = len(lab)
            ea = np.array(e1); non = ~np.eye(n, dtype=bool); non[ea[:, 0], ea[:, 1]] = non[ea[:, 1], ea[:, 0]] = False
            for r in c["reps"]:
                nm, co = comention(lab, r["brief"])
                k1, k3 = pairs(r) & S1, pairs(r, "g2u") & S1
                rows.append(dict(length=L, themes=s, N=s * g, m=len(e1), words=len(r["brief"].split()),
                    triples=len(r["g2s"]["edges"]), named=nm.mean(), n_named=nm.sum(), comention=co[ea[:, 0], ea[:, 1]].mean(),
                    n_comention=co[ea[:, 0], ea[:, 1]].sum(), comention_nonedge=co[non].mean() if non.any() else np.nan,
                    single=len(k1), chunked=len(k3)))
                if L == 1000 and s == 4:
                    for i, e in enumerate(e1):
                        pos.append(dict(N=s * g, theme=th[e[0]], cross=th[e[0]] != th[e[1]], third=int(3 * (e[0] % g) / g),
                                        kept=e in k1, com=co[e]))
    d = pd.DataFrame(rows).groupby(["length", "themes", "N"]).mean().reset_index()
    save(d, "extractor_free.csv"); print("\n9. EXTRACTOR-FREE SURVIVAL\n", d.round(3).to_string())
    p = pd.DataFrame(pos)
    print("\n10. POSITION IN THE PROMPT, FOUR THEMES (theme order = order in the prompt)")
    q = p[~p.cross].groupby(["N", "theme"])[["kept", "com"]].mean().unstack(); save(q, "position_theme.csv", True); print(q.round(2).to_string())
    q = p[~p.cross].groupby(["N", "third"])[["kept", "com"]].mean().unstack(); save(q, "position_within_theme.csv", True); print(q.round(2).to_string())

    print("\n11. SPLIT BY THEME: theme-1 edges shared by both graphs, dedicated brief vs four-theme brief")
    out = []
    for g in (8, 16, 32, 64):
        a, b = cell(1, g), cell(4, g); la, lb = a["g1"]["labels"], b["g1"]["labels"]
        nameE = lambda E, l: {tuple(sorted((l[x], l[y]))) for x, y in E}
        sh = nameE(eset(a["g1"]["edges"]), la) & nameE(eset(b["g1"]["edges"]), lb)
        for L in (130, 600, 1000, 2000):
            for who, s, l in (("one theme", 1, la), ("four themes", 4, lb)):
                c = cell(s, g) if L == 1000 else P.get(f"data/L{L}_s{s}g{g}.json")
                if c:
                    for r in c["reps"]:
                        S = eset(cell(s, g)["g1"]["edges"])
                        out.append(dict(nodes_per_theme=g, length=L, brief=who, shared=len(sh),
                            kept=len(nameE(pairs(r) & S, l) & sh) / len(sh)))
    o = pd.DataFrame(out).pivot_table(index=["nodes_per_theme", "shared", "length"], columns="brief", values="kept")
    save(o, "split_by_theme.csv", True); print(o.round(3).to_string())


if __name__ == "__main__":
    main()
