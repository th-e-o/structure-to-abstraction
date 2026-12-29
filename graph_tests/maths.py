"""Test A of PROTOCOL_2.md. Usage: python graph_tests/maths.py check | run | analyse"""
from concurrent.futures import ThreadPoolExecutor
import sys

_a, sys.argv = sys.argv, sys.argv[:1]
from reader import *                                       # noqa: E402,F403

sys.argv = _a
# X > Y : every X is a Y. Commutative rings with unit; domains; Hausdorff where stated; functions on the real line.
FIELDS = {
    "ring theory": """field > Euclidean domain; Euclidean domain > principal ideal domain; principal ideal domain > unique factorization domain; principal ideal domain > Bezout domain;
principal ideal domain > Dedekind domain; Bezout domain > GCD domain; Bezout domain > Prufer domain; Dedekind domain > Prufer domain; Dedekind domain > Krull domain; Dedekind domain > Noetherian ring;
unique factorization domain > GCD domain; unique factorization domain > Krull domain; GCD domain > integrally closed domain; Prufer domain > integrally closed domain;
Krull domain > integrally closed domain; integrally closed domain > integral domain; integral domain > reduced ring; reduced ring > commutative ring; Noetherian ring > commutative ring;
Artinian ring > Noetherian ring; field > Artinian ring""",
    "topology": """compact metrizable space > separable metrizable space; compact metrizable space > compact Hausdorff space; separable metrizable space > metrizable space;
separable metrizable space > second countable space; second countable space > first countable space; second countable space > Lindelof space; second countable space > separable space; metrizable space > first countable space;
metrizable space > paracompact Hausdorff space; compact Hausdorff space > paracompact Hausdorff space; compact Hausdorff space > locally compact Hausdorff space; compact Hausdorff space > Lindelof space;
paracompact Hausdorff space > normal Hausdorff space; normal Hausdorff space > Tychonoff space; locally compact Hausdorff space > Tychonoff space; Tychonoff space > regular Hausdorff space;
regular Hausdorff space > Hausdorff space; Hausdorff space > T1 space; T1 space > T0 space""",
    "group theory": """finite cyclic group > cyclic group; finite cyclic group > finite abelian group; cyclic group > finitely generated abelian group; finite abelian group > finitely generated abelian group;
finitely generated abelian group > abelian group; abelian group > nilpotent group; finite p-group > nilpotent group; nilpotent group > solvable group; solvable group > group; group > monoid; group > loop;
monoid > semigroup; semigroup > magma; loop > quasigroup; quasigroup > magma""",
    "analysis": """polynomial function > real analytic function; real analytic function > smooth function; smooth function > continuously differentiable function; continuously differentiable function > differentiable function;
continuously differentiable function > locally Lipschitz function; locally Lipschitz function > locally absolutely continuous function; differentiable function > continuous function; locally absolutely continuous function > continuous function;
continuous function > Borel measurable function; Borel measurable function > Lebesgue measurable function"""}
COVER = [tuple(x.strip() for x in e.split(">")) for t in FIELDS.values() for e in t.replace("\n", " ").split(";")]


def closure(E):
    G = nx.DiGraph(E); return {(a, b) for a in G for b in nx.descendants(G, a)}


def invented(names):
    rng = np.random.default_rng(11); C, V, out = "b d f g k l m n p r t v z".split(), "a e i o u".split(), []
    while len(out) < len(names):
        w = "".join(C[rng.integers(13)] + V[rng.integers(5)] for _ in range(3)) + C[rng.integers(13)]
        if w not in out:
            out.append(w)
    return dict(zip(names, out))


NAMES = sorted({v for e in COVER for v in e}); MAP = {"real": {n: n for n in NAMES}, "invented": invented(NAMES)}
EXTRACT = ("You list implications asserted by a text. JSON only.", """List every implication "X implies Y" (every X is a Y) between two of the names below that the text asserts directly. Expand enumerations into separate pairs. Read chains such as "X implies Y, which implies Z" as X-Y and Y-Z. Keep the direction: from the more special to the more general. Do not add consequences the text does not state. Leave out vague links with no direction.

NAMES: {names}

TEXT:
{text}

Return JSON: {{"pairs": [["X", "Y"], ...]}}""")


def world(w):
    m = MAP[w]; cov = [(m[a], m[b]) for a, b in COVER]; return cov, sorted(closure(cov))


def fill(edges, words):
    out, n = [], 0
    for a, b in edges:
        k = len(f"{a} implies {b}.".split())
        if n + k > words:
            break
        out.append((a, b)); n += k
    return " ".join(f"{a} implies {b}." for a, b in out)


def run():
    R, api = client("luna")

    def job(w, p, r):
        cov, E = world(w); rng = np.random.default_rng([r, 5, w == "real"]); V = sorted({v for e in E for v in e}); V = [V[i] for i in rng.permutation(len(V))]; e = [E[i] for i in rng.permutation(len(E))]
        head = ", ".join(FIELDS) if w == "real" else "four invented fields of mathematics"
        q = (f"This knowledge graph spans: {head}. NODES are variables/entities; EDGES are the stated relationships. Using ONLY this graph, {R.TASK['paper'] if p == 'paper' else ABSTRACT}\n\nNODES:\n{', '.join(V)}\n\nEDGES:\n"
             + "\n".join(f"{a} --implies--> {b}" for a, b in e) + '\n\nReturn JSON: {"brief": "<180-220 word brief>"}')
        brief = str(R.parse(api.chat(R.BRIEF_SYS["paper"].replace("950-1050", "180-220"), q, f"maths_{w}_{p}_{r}")).get("brief", "")); n = len(brief.split()); assert n > 100, n
        o = [cov[i] for i in rng.permutation(len(cov))]; rows = []
        for t, text in ((p, brief), ("random list", fill(e, n)), ("program", fill(o, n))):
            x = R.parse(api.chat(EXTRACT[0], EXTRACT[1].format(names=", ".join(V), text=text), f"mx_{w}_{p}_{r}_{t}")).get("pairs", [])
            low = {v.lower(): v for v in V}; A = {(low.get(str(y[0]).lower()), low.get(str(y[1]).lower())) for y in x if len(y) == 2}; A = {y for y in A if None not in y and y[0] != y[1]}
            S = set(E); good = A & S; der = closure(good) if good else set(); truth = {tuple(z[:-1].split(" implies ")) for z in re_split(text)} if t in ("random list", "program") else None
            rows.append(dict(world=w, prompt=p, rep=r, text=t, words=len(text.split()), asserted=len(A), stated=len(good) / len(S), derivable=len(der) / len(S), wrong=len(A - S) / max(1, len(A)), cover=len(good & set(cov)) / len(cov),
                             extractor_recall=len(truth & A) / len(truth) if truth else np.nan))
        return rows, dict(world=w, prompt=p, rep=r, brief=brief)
    js = [(w, p, r) for w in MAP for p in ("paper", "abstract") for r in range(10)]; rows, B = [], []
    with ThreadPoolExecutor(20) as ex:
        for j, f in [(j, ex.submit(job, *j)) for j in js]:
            try:
                a, b = f.result(); rows += a; B.append(b)
            except Exception as e:
                print("failed", j, type(e).__name__, str(e)[:100])
    pd.DataFrame(rows).to_csv(OUT / "maths.csv", index=False); (OUT / "maths_briefs.json").write_text(json.dumps(B, ensure_ascii=False), encoding="utf-8"); print(f"luna ${api.spent:.3f}")


def re_split(t):
    return [x + "." for x in t.rstrip(".").split(". ")]


def analyse():
    d = pd.read_csv(OUT / "maths.csv"); m = d.groupby(["world", "prompt", "text"]).mean(numeric_only=True).drop(columns="rep"); m.round(4).to_csv(OUT / "maths_means.csv"); print(m.round(3).to_string()); res = []
    for w, x in d.groupby("world"):
        for meas in ("stated", "derivable"):
            W = {(p, t): y.set_index("rep")[meas] for (p, t), y in x.groupby(["prompt", "text"])}
            for n, v in (("paper - random list", W["paper", "paper"] - W["paper", "random list"]), ("guided - random list", W["abstract", "abstract"] - W["abstract", "random list"]), ("guided - paper", W["abstract", "abstract"] - W["paper", "paper"]),
                         ("paper - program", W["paper", "paper"] - W["paper", "program"]), ("guided - program", W["abstract", "abstract"] - W["abstract", "program"])):
                res.append(dict(world=w, measure=meas, comparison=n, diff=v.mean(), sd=v.std(), p=flip(v)))
    r = pd.DataFrame(res); r.round(5).to_csv(OUT / "maths_tests.csv", index=False); print(r.round(3).to_string())


if __name__ == "__main__":
    if sys.argv[1] == "check":
        for w in MAP:
            cov, E = world(w); G = nx.DiGraph(cov); assert nx.is_directed_acyclic_graph(G); print(w, len(G), "concepts", len(cov), "covering", len(E), "implications; reduction", len(nx.transitive_reduction(G).edges), "words", len(fill(cov, 9999).split()), len(fill(E, 9999).split()))
            print(set(cov) - set(nx.transitive_reduction(G).edges))
    else:
        run() if sys.argv[1] == "run" else None
        analyse()
