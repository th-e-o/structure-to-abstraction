"""Checks chosen after seeing the results of omissions.py: not in the protocol. Usage: python omissions/checks.py [prefix]"""
import re
from omissions import *

PRE = sys.argv[1] if len(sys.argv) > 1 else "order_"


def named_in_g0(f, L, g):
    """Do the two entities exist in the corpus graph at all? Separates a corroborated link from clean labels."""
    m = X.assign(X.cell(4, g)["m_g0_g1"]["ba"], 80); f["clean"] = [int(m[i] >= 0) + int(m[j] >= 0) for i, j in zip(f.i, f.j)]
    return f


def main():
    rng = np.random.default_rng(1); rows, ent, st = [], [], []
    for g in (32, 64):
        f, L, V = features(g); f = named_in_g0(f, L, g)
        sets = [(f"{PRE}{4*g}", *order_data(PRE, g, f, L))]
        if PRE == "order_":
            sets.append((f"published_{4*g}", *published_data(g, f, L)))
        for name, d, text in sets:
            real = d[d.connector == 0]
            for y in ("kept", "text"):
                def add(label, x, props):
                    r = fit(x, props, y); r.insert(0, "measure", y); r.insert(0, "check", label); r.insert(0, "data", name); rows.append(r)
                add("corroborated, given clean labels", real, PROPS + ["clean"])
                add("corroborated, both labels clean", real[real.clean == 2], ["central", "corroborated"])
                add("corroborated, exact degrees", real.assign(d1=np.log2(real.dmin), d2=np.log2(real.dmax)), ["corroborated", "d1", "d2"])
                hubs = [L.index(h) for h in ("federal reserve", "iran") if h in L]
                h = d[d.i.isin(hubs) | d.j.isin(hubs)]
                add("connector against real links of the same two hubs", h, ["connector"])
                add("connector against real links to an entity of degree 1 or 2 left without it",
                    d[(d.connector == 1) | (d.dmin <= 2)], ["connector"])
                add("connector against real cross-theme links", d[(d.connector == 1) | (d.cross == 1)], ["connector"])
            # entities: named in how many briefs, against their share of lost links
            for v in V:
                n = [comention([L[v]], t)[0][0] for t in text.values()]
                x = real[(real.i == v) | (real.j == v)]
                ent.append(dict(data=name, entity=L[v], degree=len(x) // real.brief.nunique(), named=np.mean(n), kept=x.kept.mean()))
            s = pd.DataFrame(structure(name, d, rng))
            for a in ("two_steps", "joined", "entities"):
                z = s[a] - s[a + "_control"]
                st.append(dict(data=name, measure=a, observed=s[a].mean(), control=s[a + "_control"].mean(), briefs=len(z), below=int((z < 0).sum()),
                               p=stats.wilcoxon(z).pvalue if len(z) > 5 else np.nan))
            pat = re.compile(r"[^.]*\b(omit|not all|leave[s]? out|left out|exhaustive|selected|only some|not every|remaining|other (?:links|edges|connections|relationships)|many (?:other|additional)|too many)\b[^.]*\.", re.I)
            hit = [[m.group(0).strip() for m in pat.finditer(t)] for t in text.values()]
            print("\n", name, "briefs with a possible admission:", sum(bool(h) for h in hit), "of", len(hit))
            for h in [q for h in hit for q in h][:14]: print("   -", h[:230])
    for k, r in (("checks", pd.concat(rows)), ("entities", pd.DataFrame(ent)), ("structure_tests", pd.DataFrame(st))):
        r.round(5).to_csv(OUT / f"{'' if PRE == 'order_' else PRE}{k}.csv", index=False)
        if k != "entities": print("\n", r.round(3).to_string())
    e = pd.DataFrame(ent)
    print(e.groupby("data")[["named"]].agg(lambda s: (s == 0).mean()))
    print(e.groupby("data")[["named"]].agg(lambda s: (s == 1).mean()))


if __name__ == "__main__":
    main()
