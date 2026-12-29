"""Added after Test A, exploratory: the invented graph with a prompt that says implications can be chained, and a larger writer.
Usage: python graph_tests/maths_added.py run | analyse"""
import sys
from concurrent.futures import ThreadPoolExecutor

_d = list(sys.argv)
from maths import *                                        # noqa: E402,F403

sys.argv = _d
CHAIN = ("write a synthesis for a reader who can chain implications: if X implies Y and Y implies Z, the reader will deduce that X implies Z. State only the implications "
         "from which all the others can be deduced, and leave out those that follow from them.")


def run():
    (R, luna), (_, terra) = client("luna"), client("terra"); cov, E = world("invented"); S = set(E)

    def job(who, p, r):
        rng = np.random.default_rng([r, 5, False]); V = sorted({v for e in E for v in e}); V = [V[i] for i in rng.permutation(len(V))]; e = [E[i] for i in rng.permutation(len(E))]
        q = (f"This knowledge graph spans: four invented fields of mathematics. NODES are variables/entities; EDGES are the stated relationships. Using ONLY this graph, {R.TASK['paper'] if p == 'paper' else CHAIN}\n\nNODES:\n{', '.join(V)}\n\nEDGES:\n"
             + "\n".join(f"{a} --implies--> {b}" for a, b in e) + '\n\nReturn JSON: {"brief": "<180-220 word brief>"}')
        w = (luna if who == "luna" else terra).chat(R.BRIEF_SYS["paper"].replace("950-1050", "180-220"), q, f"maths_added_{p}_{r}"); t = str(R.parse(w).get("brief", ""))
        x = R.parse(luna.chat(EXTRACT[0], EXTRACT[1].format(names=", ".join(V), text=t), f"mxa_{who}_{p}_{r}")).get("pairs", []); low = {v.lower() for v in V}
        A = {(str(y[0]).lower(), str(y[1]).lower()) for y in x if len(y) == 2}; A = {y for y in A if y[0] in low and y[1] in low and y[0] != y[1]}; good = A & S
        return dict(writer=who, prompt=p, rep=r, words=len(t.split()), asserted=len(A), stated=len(good) / len(S), derivable=len(closure(good)) / len(S) if good else 0, wrong=len(A - S) / max(1, len(A)), cover=len(good & set(cov)) / len(cov), brief=t)
    js = [("luna", "chain", r) for r in range(10)] + [("terra", p, r) for r in range(5) for p in ("paper", "chain")]; rows = []
    with ThreadPoolExecutor(4) as ex:
        for j, u in [(j, ex.submit(job, *j)) for j in js]:
            try:
                rows.append(u.result())
            except Exception as e:
                print("failed", j, type(e).__name__, str(e)[:100])
    pd.DataFrame(rows).to_csv(OUT / "maths_added.csv", index=False); print(f"luna ${luna.spent:.3f} terra ${terra.spent:.3f}")


if __name__ == "__main__":
    run() if sys.argv[1] == "run" else None
    m = pd.read_csv(OUT / "maths_added.csv"); print(m.groupby(["writer", "prompt"])[["words", "asserted", "stated", "derivable", "wrong", "cover"]].agg(["mean", "std"]).round(3).to_string())
