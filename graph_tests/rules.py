"""Test E of PROTOCOL_3.md: a program condenses, then the model writes. Usage: python graph_tests/rules.py show | trial MODEL | run MODEL | analyse"""
import re
import sys
from concurrent.futures import ThreadPoolExecutor

_c, sys.argv = sys.argv, sys.argv[:1]
from reader import *                                       # noqa: E402,F403
from condense import condense, list_cost, planted          # noqa: E402
from maths import invented                                 # noqa: E402

sys.argv = _c
LEVELS, WORDS = (0, .1, .2, .4, 1), 200
NAMES = list(invented(list(range(64))).values())
CONDENSED = "\n\nREGULARITIES found in the graph by a program (complete and exact; use them to organise the synthesis):\n"
TOLD = (" The objects fall into hidden groups: the members of a group are linked to the members of the same other groups, with some exceptions. First find the groups, by comparing which objects each object is linked to; "
        "then state who belongs to each group and which groups are linked to each other.")
AGAIN = "\n\nReminder: exactly the requested JSON, with all the numbers and nothing else."                          # some models answer the same prompt identically: each new try adds one reminder
TEXTS = ["no text", "random list", "hub list", "program", "paper", "guided", "condensed first"]


def cut(sentences, words=WORDS):
    """Whole sentences up to the word count; the last enumeration may be shortened."""
    out, n = [], 0
    for s in sentences:
        w = s.split(); left = words - n
        if len(w) > left:
            if left >= 5 and "," in s:
                out.append(" ".join(w[:left]).rstrip(",") + ".")
            break
        out.append(s); n += len(w)
    return " ".join(out)


def program(A, L):
    """Definitions, rules, exceptions, then remaining links, as sentences."""
    _, _, x = condense(A); num = {f"G{g}": k for k, g in enumerate(sorted(x["groups"], key=lambda g: -len(x["groups"][g])), 1)}
    nm = lambda v: v if isinstance(v, str) else v
    said = lambda v: f"group {num[v]}" if isinstance(v, str) else L[v]
    D = [f"Group {num[f'G{g}']}: {', '.join(L[v] for v in m)}." for g, m in x["groups"].items()]; D.sort(key=lambda s: int(s.split(":")[0].split()[1])); R, rest = [], []
    for h, t in x["items"]:
        a = [said(v[0]) if isinstance(v, tuple) else said(nm(v)) for v in t]; g = [z for z, v in zip(a, t) if isinstance(v, str) or isinstance(v, tuple)]; o = [z for z in a if z not in g]
        if isinstance(h, str):
            R.append(f"All members of {said(h)} are linked to {', '.join(g + o)}.")
        else:
            R += [f"{said(h)} is linked to all members of {', '.join(g)}."] if g else []
            rest += [f"{said(h)} is linked to {', '.join(o)}."] if o else []
    ex = [f"{L[h]} not linked to {', '.join(L[v] for v in t)}." for h, t in list_cost(x["exceptions"])]
    return D + R + (["Exceptions:"] if ex else []) + ex + rest


def hub(A, L):
    return [f"{L[h]} is linked to {', '.join(L[v] for v in t)}." for h, t in list_cost([tuple(map(int, e)) for e in np.argwhere(np.triu(A))])]


def ask(A, seed):
    rng = np.random.default_rng([seed, 21]); d = A.sum(1); T, F, used = [], [], set()
    for a, b in (e if rng.random() < .5 else e[::-1] for e in rng.permutation(np.argwhere(np.triu(A)))):
        c = np.array([v for v in np.flatnonzero(A[a] == 0) if v != a and frozenset((a, v)) not in used])
        if not len(c):
            continue
        gap = abs(d[c] - d[b]); v = int(rng.choice(c[gap == gap.min()])); used.add(frozenset((int(a), v))); T.append((int(a), int(b), 1)); F.append((int(a), v, 0))
        if len(T) == 40:
            break
    q = T + F
    return [q[i] for i in rng.permutation(80)]


def reading(text, q, L, what="objects with invented names"):
    n = len(L)
    head = (f"A graph links {n} {what}. The text below describes it and may leave many of its links out. Links have no direction.\n\nTEXT:\n" + text
            if text else f"A graph links {n} {what}. No description of it is available.")
    return (head + "\n\nFor each pair, give the probability (0 to 100) that the graph contains a direct link between the two objects. Use what is stated and what can be inferred from it. Use the whole range.\n\nPAIRS:\n"
            + "\n".join(f"{i+1}. {L[a]} / {L[b]}" for i, (a, b, _) in enumerate(q)) + f'\n\nReturn JSON: {{"p": [{len(q)} numbers, in order]}}')


def unmask(text, codes, names):
    d = dict(zip(codes, names)); return re.sub(r"\b(" + "|".join(sorted(codes, key=len, reverse=True)) + r")\b", lambda m: d[m[1].lower()], text, flags=re.I)


def one(R, api, x, s, texts=TEXTS, A=None, L=None, what="objects with invented names", reader=None, mark="", mask=None):
    if A is None:
        A = planted(x, s)[0]
    n = len(A); names = NAMES if n == 64 else list(invented(list(range(n))).values())
    rng = np.random.default_rng([s, 31]); L0 = [names[i] for i in rng.permutation(n)]; L = L or L0; q = ask(A, s); E = [tuple(map(int, e)) for e in rng.permutation(np.argwhere(np.triu(A)))]; V = rng.permutation(n)
    shown = L; L = mask or L                               # mask: codes seen by the writer, replaced by the names afterwards
    prog = program(A, L); rows, B = [], []
    for t in texts:
        if t in ("paper", "guided", "condensed first", "told", "tolerant first"):
            p = (f"This knowledge graph links {n} objects. NODES are the objects; EDGES are the links (they have no direction). Using ONLY this graph, {R.TASK['paper'] if t == 'paper' else ABSTRACT + (TOLD if t == 'told' else '')}\n\nNODES:\n{', '.join(L[v] for v in V)}\n\nEDGES:\n"
                 + "\n".join(f"{L[a]} -- {L[b]}" for a, b in E) + (CONDENSED + "\n".join(prog) if t == "condensed first" else CONDENSED.replace("complete and exact", "approximate, exceptions not listed") + "\n".join(program2(A, L)) if t == "tolerant first" else "") + '\n\nReturn JSON: {"brief": "<180-200 word brief>"}')
            for k in range(5 if t != "told" else 2):        # up to five tries when the format is wrong; two for test H, whose failures are long
                brief = str(R.parse(api.chat(R.BRIEF_SYS["paper"].replace("950-1050", "180-200"), p + AGAIN.replace("with all the numbers", "with a brief of 180 to 200 words") * k, f"rules_{x}_{s}_{t}" + (f"_try{k}" if k else ""))).get("brief", ""))
                if len(brief.split()) >= 80:
                    break
            assert len(brief.split()) >= 80, f"brief of {len(brief.split())} words"
            brief = unmask(brief, mask, shown) if mask else brief; full = len(brief.split()); text = " ".join(brief.split()[:WORDS])
        else:
            text = {"no text": lambda: "", "random list": lambda: cut([f"{L[a]} is linked to {L[b]}." for a, b in E]), "hub list": lambda: cut(hub(A, L)), "program": lambda: cut(prog), "tolerant": lambda: cut(program2(A, L))}[t](); full = len(text.split())
        p = []
        for h in (0, 40):
            for k in range(6):
                z = R.parse((reader or api).chat(READER, reading(text, q[h:h + 40], shown, what) + AGAIN * k, f"rules_{x}_{s}_{t}{mark}_{h}_{k}")).get("p", [])
                if len(z) == 40:
                    break
            else:
                raise ValueError("wrong number of answers")
            p += [float(v) for v in z]
        rows.append(dict(moved=x, graph=s, text=t, words=full, auc=auc(p, [y for *_, y in q]))); B.append(dict(moved=x, graph=s, text=t, brief=text))
    return rows, B


def run(who, seeds, levels, suffix=""):
    R, api = client(who); api.max_out = 24000 if suffix == "_told" else 12000; js = [(x, s, t) for s in seeds for x in levels for t in TEXTS]; rows, B, bad = [], [], 0
    with ThreadPoolExecutor(6) as ex:
        for j, f in [(j, ex.submit(one, R, api, j[0], j[1], [j[2]])) for j in js]:
            try:
                a, b = f.result(); rows += a; B += b
            except Exception as e:                           # noqa: BLE001
                bad += 1; print("failed", j, type(e).__name__, str(e)[:100], flush=True)
    d = pd.DataFrame(rows); d.to_csv(OUT / f"rules_{who}{suffix}.csv", index=False); (OUT / f"rules_{who}{suffix}_texts.json").write_text(json.dumps(B, ensure_ascii=False), encoding="utf-8")
    print(who, "failures", bad, f"${api.spent:.3f}"); print(d.pivot_table(index="text", columns="moved", values="auc").reindex(TEXTS).round(3).to_string()); print(d.groupby("text").words.mean().round().to_dict())


def flip(v, n=20000):
    v = np.asarray(v, float); s = np.random.default_rng(0).choice([-1, 1], (n, len(v))); return (1 + (np.abs(s @ v) >= abs(v.sum()) - 1e-9).sum()) / (n + 1)


def analyse():
    res, tab = [], []
    for f in sorted(OUT.glob("rules_*.csv")):
        who = f.stem[6:]
        if "trial" in who or "told" in who or "tolerant" in who or who in ("tests", "means"):
            continue
        d = pd.read_csv(f); more = f.with_name(f.stem + "_told.csv"); d = pd.concat([d, pd.read_csv(more)]) if more.exists() else d; tab.append(d.groupby(["text", "moved"]).agg(n=("auc", "size"), auc=("auc", "mean"), words=("words", "mean")).reset_index().assign(model=who))
        for name, lv in (("10 to 40 % moved", (.1, .2, .4)), ("0 %", (0,)), ("100 %", (1,))):
            w = d[d.moved.isin(lv)].pivot_table(index=["graph", "moved"], columns="text", values="auc")
            for a, b in (("condensed first", "paper"), ("condensed first", "program"), ("paper", "hub list"), ("guided", "paper"), ("condensed first", "guided"), ("program", "hub list"), ("paper", "no text"), ("told", "guided"), ("told", "condensed first"), ("told", "paper")):
                if a not in w or b not in w:
                    continue
                v = (w[a] - w[b]).dropna().groupby("graph").mean(); res.append(dict(model=who, level=name, comparison=f"{a} - {b}", diff=v.mean(), sd=v.std(), n=len(v), p=flip(v)))
    m = pd.concat(tab); m.round(5).to_csv(OUT / "rules_means.csv", index=False); r = pd.DataFrame(res); r.round(5).to_csv(OUT / "rules_tests.csv", index=False)
    print(m.pivot_table(index=["model", "text"], columns="moved", values="auc").round(3).to_string()); print(r[r.level == "10 to 40 % moved"].round(4).to_string())


if __name__ == "__main__":
    if sys.argv[1] == "show":
        for x in LEVELS:
            A, *_ = planted(x, 0); print("\n==", x); print(cut(program(A, NAMES))[:1400])
    elif sys.argv[1] == "trial":
        run(sys.argv[2], [1000], [.1], "_trial")
    elif sys.argv[1] == "run":
        run(sys.argv[2], range(10), LEVELS)
    elif sys.argv[1] == "told":                             # test H of PROTOCOL_4.md
        TEXTS = ["told"]; run(sys.argv[2], range(10), LEVELS[:4], "_told")
    else:
        analyse()
