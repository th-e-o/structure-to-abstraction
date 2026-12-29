"""Check added after the first results, not in the protocol: near-synonym labels ("yen" and "japanese yen") make the
published matching count a stated relation as lost. Labels that name the same thing are merged by hand, then every
measure is repeated. The merge list was written from the labels alone. Usage: python omissions/aliases.py [prefix]"""
from omissions import *
from explore2 import norm
import re

# same thing under several names; the last entries of a line are wordings used in briefs, not labels
SAME = """
japanese yen; yen; the yen
united states dollar; us dollar; dollar; the dollar
donald trump; trump; president trump
vladimir putin; putin
volodymyr zelenskyy; volodymyr zelenskiy; zelenskiy; zelenskyy; zelensky
united states stocks; us stocks; u.s. stocks; us equities
the wall street; wall street
united states; us; u.s.
kevin warsh; warsh
lisa cook; cook
federal reserve; fed; the fed
federal reserve decision; federal reserve meeting; fed decision; fed meeting
bank of japan; boj
european central bank; ecb
reserve bank of
european union; eu
united kingdom; uk; britain
united arab emirates; uae
united states treasury; us treasury; u.s. treasury
us treasury yields; u.s. treasury yields; treasury yields
bond market; bond markets
market; markets
asia stocks; asian stocks
united states-japan intervention; u.s.-japan intervention; us-japan intervention; us-japan yen team-up
yen intervention; currency intervention; intervention
inflation data; key inflation data
inflation fears; inflation worries
united states inflation; us inflation; u.s. inflation
rate hike; fed rate hike; rate hikes
interest rates; higher interest rates
saudi oil tanker; saudi oil tankers
drone attack; suspected drone attack; drone attacks
drone; drones
ukrainian drone; ukrainian drones
ukrainian drone attack; ukrainian drone strike; ukrainian drone attacks; ukrainian drone strikes
russian attack; russian attacks; russian strikes
russia sanctions; russia sanctions bill; russia energy sanctions
missile attack; missile attacks; missile strike
united states-iran deal; united states–iran deal; us-iran deal; iran deal; deal between iran
us-iran talks; iran talks
japan earthquake; earthquake; magnitude 4.7 earthquake
strait of hormuz; the strait; strait; iran's hormuz strait
hormuz talks; talks to reopen
wildberries; wildberries warehouse
watchdog; watchdog's reservations
"""
flat = lambda t: " ".join(norm(t.replace("–", "-").replace("’", "'")).replace(".", " ").split())
GROUPS = [[flat(x) for x in line.split(";")] for line in SAME.strip().splitlines()]


def concepts(L):
    of = {a: k for k, g in enumerate(GROUPS) for a in g}; ids = {}
    return [ids.setdefault(of.get(flat(l), "=" + flat(l)), len(ids)) for l in L], {v: k for k, v in ids.items()}


def named(text, names, n):
    """Concepts named per sentence. Longest wording first, so "oil prices" does not also count as "oil"."""
    pat = re.compile(r"\b(" + "|".join(re.escape(x) for x in sorted(names, key=len, reverse=True)) + r")\b")
    out = np.zeros((0, n), bool); rows = []
    for s in re.split(r"(?<=[.;:!?])\s+", text.replace("U.S.", "US")):
        r = np.zeros(n, bool)
        for m in pat.finditer(flat(s)):
            r[names[m.group(1)]] = True
        rows.append(r)
    return np.array(rows) if rows else out


def merged(d, f, L, text, g):
    con, back = concepts(L); n = max(con) + 1
    names = {flat(l): c for l, c in zip(L, con)}
    for c, k in back.items():
        if isinstance(k, int):
            names.update({a: c for a in GROUPS[k]})
    x = d.copy(); p = np.sort(np.c_[[con[i] for i in x.i], [con[j] for j in x.j]], 1); x["i"], x["j"] = p[:, 0], p[:, 1]
    x = x[x.i != x.j]
    f2 = x.groupby(["i", "j"]).agg(corroborated=("corroborated", "max"), connector=("connector", "min"), a=("a", "first"), b=("b", "first"),
                                   ta=("ta", "first"), tb=("tb", "first"), cross=("cross", "min")).reset_index()
    y = x.groupby(["brief", "i", "j"]).agg(kept=("kept", "max"), rank=("rank", "min")).reset_index().merge(f2, on=["i", "j"])
    G = nx.Graph(list(zip(f2.i, f2.j))); deg = dict(G.degree())
    red = {(a, b): int(bool(set(G[a]) & set(G[b]))) for a, b in zip(f2.i, f2.j)}
    y["dmin"] = [min(deg[a], deg[b]) for a, b in zip(y.i, y.j)]; y["dmax"] = [max(deg[a], deg[b]) for a, b in zip(y.i, y.j)]
    y["log_dmin"], y["log_dmax"] = np.log2(y.dmin), np.log2(y.dmax); y["central"] = (y.log_dmin + y.log_dmax) / 2
    y["redundant"] = [red[k] for k in zip(y.i, y.j)]
    y["text"], y["ends_named"] = 0.0, 0
    for b, t in text.items():
        M = named(t, names, n); co = (M.T.astype(int) @ M.astype(int)) > 0; nm = M.any(0); m = (y.brief == b).values
        y.loc[m, "text"] = co[y.i[m], y.j[m]].astype(float); y.loc[m, "ends_named"] = nm[y.i[m]].astype(int) + nm[y.j[m]]
    y["either"] = np.maximum(y.kept, y.text)
    return y


def main(pre="order_"):
    rng = np.random.default_rng(0); R = {k: [] for k in ("tests", "rates", "structure", "silence", "repeatability", "relations")}
    for g in (32, 64):
        f, L, V = features(g); sets = [(f"{pre}{4*g}", *order_data(pre, g, f, L))]
        if pre == "order_":
            sets.append((f"published_{4*g}", *published_data(g, f, L)))
        for name, d, text in sets:
            y = merged(d, f, L, text, g); real = y[y.connector == 0]
            for m in ("kept", "text", "either"):
                for lab, x, props in (("joint", real, PROPS), ("connector", y, ["connector"]), ("ends", real, ["corroborated", "log_dmin", "log_dmax"]),
                                      ("connector vs real cross-theme", y[(y.connector == 1) | (y.cross == 1)], ["connector"]),
                                      ("connector vs real, one end of degree 1-2", y[(y.connector == 1) | (y.dmin <= 2)], ["connector"])):
                    r = fit(x, props, m); r.insert(0, "measure", m); r.insert(0, "model", lab); r.insert(0, "data", name); R["tests"].append(r)
            for v in ("kept", "either"):
                z = y.copy(); z["kept"] = y[v]; tag = f"{name}_{v}"
                R["rates"] += rates(tag, z); R["structure"] += structure(tag, z, rng); R["silence"].append(silence(tag, z))
                a, b = repeatability(tag, z, rng); R["repeatability"].append(a); R["relations"].append(b)
    pd.set_option("display.width", 200); pd.set_option("display.max_rows", 500); tag = "merged_" if pre == "order_" else f"{pre}merged_"
    for k, v in R.items():
        r = pd.concat(v) if isinstance(v[0], pd.DataFrame) else pd.DataFrame(v)
        r.round(5).to_csv(OUT / f"{tag}{k}.csv", index=False)
        if k == "structure": r = r.drop(columns="brief").groupby("data").mean()
        if k != "relations": print(f"\n{k}\n", r.round(3).to_string())
    r = pd.concat(R["relations"]); x = r[(r.data == f"{pre}256_either") & (r.corroborated == 1)].sort_values("keep_rate")
    print("\nlost in every brief, corroborated\n", x[x.keep_rate == 0][["a", "b", "dmin", "dmax"]].to_string())


if __name__ == "__main__":
    main(*sys.argv[1:2])
