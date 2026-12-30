"""Test C of PROTOCOL_2.md. Usage: python graph_tests/signs.py run | analyse"""
import sys
from concurrent.futures import ThreadPoolExecutor

_c = list(sys.argv)
from strict import *                                       # noqa: E402,F403

sys.argv = _c
g = 32; f, L, V0 = O.features(g); S = Stated(L); f = f[f.connector == 0].reset_index(drop=True)
EXTRA = " For every relationship you mention, say explicitly which node acts on which, and whether it strengthens or weakens it."


def signed(r):
    rng = np.random.default_rng([r, 21]); e = [(int(a), int(b), int(s)) if rng.random() < .5 else (int(b), int(a), int(s)) for a, b, s in zip(f.i, f.j, rng.permutation(len(f)) % 2)]
    return [e[i] for i in rng.permutation(len(e))]


def run():
    R, api = client("luna")
    say = lambda a, b, s: f"{L[a]} {'strengthens' if s else 'weakens'} {L[b]}."

    def job(r):
        e = signed(r); rng = np.random.default_rng([r, 22]); q = [e[i] for i in rng.permutation(len(e))[:40]]; q = [(a, b, 1, s) if rng.random() < .5 else (b, a, 0, s) for a, b, s in q]; V = [V0[i] for i in rng.permutation(len(V0))]; texts = {"no text": ""}
        for n in ("paper", "explicit"):
            p = (f"This knowledge graph spans: {', '.join(R.THEME)}. NODES are variables/entities; EDGES are the stated relationships. Using ONLY this graph, {R.TASK['paper']}{EXTRA if n == 'explicit' else ''}\n\nNODES:\n{', '.join(L[v] for v in V)}\n\nEDGES:\n"
                 + "\n".join(f"{L[a]} --{'strengthens' if s else 'weakens'}--> {L[b]}" for a, b, s in e) + '\n\nReturn JSON: {"brief": "<950-1050 word brief>"}')
            texts[n] = str(R.parse(api.chat(R.BRIEF_SYS["paper"], p, f"sg_{n}_{r}")).get("brief", "")); assert len(texts[n].split()) > 500
        out, k = [], 0
        for a, b, s in e:
            k += len(say(a, b, s).split())
            if k > len(texts["paper"].split()):
                break
            out.append(say(a, b, s))
        texts["random list"] = " ".join(out); rows = []
        for n, t in texts.items():
            head = ("A signed graph about current affairs (energy, war, trade rivalry, currencies) is described in the text below. Its arrows may be surprising; trust the text over general knowledge.\n\nTEXT:\n" + t) if t else "A signed graph about current affairs (energy, war, trade rivalry, currencies) was built from news headlines. No description of it is available."
            p = head + ("\n\nThe two nodes of each pair below are linked by one arrow, which either strengthens or weakens its target. Give two probabilities from 0 to 100: that the arrow goes from the first node to the second, and that it "
                        "strengthens. If the text does not say, use general knowledge.\n\nPAIRS:\n" + "\n".join(f"{i+1}. {L[a]} / {L[b]}" for i, (a, b, *_) in enumerate(q)) + '\n\nReturn JSON: {"p": [[direction, sign], ...]} with 40 entries, in order.')
            for u in range(3):
                x = R.parse(api.chat(READER, p, f"sr_{n}_{r}_{u}")).get("p", [])
                if len(x) == 40 and all(len(y) == 2 for y in x):
                    break
            else:
                raise ValueError("wrong number of answers")
            rows += [dict(rep=r, text=n, a=L[a], b=L[b], forward=d, sign=s, p_forward=float(y[0]), p_sign=float(y[1]), together=bool(t) and bool(S(t, L[a], L[b])), words=len(t.split())) for (a, b, d, s), y in zip(q, x)]
        return rows, [dict(rep=r, text=n, brief=t) for n, t in texts.items() if n in ("paper", "explicit")]
    rows, B = [], []
    with ThreadPoolExecutor(10) as ex:
        for r, u in [(r, ex.submit(job, r)) for r in range(10)]:
            try:
                a, b = u.result(); rows += a; B += b
            except Exception as e:
                print("failed", r, type(e).__name__, str(e)[:100])
    pd.DataFrame(rows).to_csv(OUT / "signs.csv", index=False); (OUT / "signs_briefs.json").write_text(json.dumps(B, ensure_ascii=False), encoding="utf-8"); print(f"luna ${api.spent:.3f}")


def analyse():
    d = pd.read_csv(OUT / "signs.csv"); pr = d[d.text == "no text"].set_index(["rep", "a", "b"]).p_sign; acc = lambda p, y: np.where(p == 50, .5, (p > 50) == (y == 1)).astype(float)
    d["dir_ok"], d["sign_ok"] = acc(d.p_forward, d.forward), acc(d.p_sign, d.sign); d["natural"] = pr.loc[list(zip(d.rep, d.a, d.b))].values; d["agrees"] = np.where(d.natural == 50, np.nan, (d.natural > 50) == (d.sign == 1)); rows = []
    for sub, x0 in (("all", d), ("named together", d[d.together])):
        for (t, r), x in x0.groupby(["text", "rep"]):
            rows.append(dict(subset=sub, text=t, rep=r, n=len(x), direction=x.dir_ok.mean(), sign=x.sign_ok.mean(), sign_expected=x[x.agrees == 1].sign_ok.mean(), sign_surprising=x[x.agrees == 0].sign_ok.mean()))
    r = pd.DataFrame(rows); r["pull"] = r.sign_expected - r.sign_surprising; m = r.groupby(["subset", "text"]).mean().drop(columns="rep"); m.round(4).to_csv(OUT / "signs_means.csv"); print(m.round(3).to_string(), "\nnatural sign: strengthens for", (pr > 50).mean()); res = []
    for sub, x in r.groupby("subset"):
        for k in ("direction", "sign", "pull"):
            w = x.pivot(index="rep", columns="text", values=k)
            for a, b in (("explicit", "paper"), ("paper", "random list"), ("explicit", "random list")):
                res.append(dict(subset=sub, measure=k, comparison=f"{a} - {b}", diff=(w[a] - w[b]).mean(), sd=(w[a] - w[b]).std(), p=flip(w[a] - w[b])))
    q = pd.DataFrame(res); q.round(5).to_csv(OUT / "signs_tests.csv", index=False); print(q.round(3).to_string())


if __name__ == "__main__":
    run() if sys.argv[1] == "run" else None
    analyse()
