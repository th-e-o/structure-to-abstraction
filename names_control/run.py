"""Usage: python names_control/run.py WRITER [first_rep last_rep]   (see PROTOCOL.md)"""
from concurrent.futures import ThreadPoolExecutor
from common import *

ARMS = ("true", "shuffled", "invented"); FIELDS = {1: "one invented field", 2: "two invented fields", 3: "three invented fields", 4: "four invented fields"}
C_, V_ = "b d f g k l m n p r s t v z br dr gr kl pr st tr".split(), "a e i o u".split()


def words(n, rng):
    out = []; seen = set()
    while len(out) < n:
        w = "".join(rng.choice(C_) + rng.choice(V_) for _ in range(rng.integers(2, 4))) + rng.choice(["", "n", "r", "s", "l"])
        if w not in seen:
            seen.add(w); out.append(w)
    return out


def labels(s, g, r, arm):
    L = cell(s, g)["g1"]["labels"]; rng = np.random.default_rng([s, g, r, 7])
    if arm == "true":
        return list(L)
    if arm == "shuffled":
        return [L[i] for i in rng.permutation(len(L))]
    w = iter(words(sum(len(x.split()) for x in L), rng)); return [" ".join(next(w) for _ in x.split()) for x in L]


def prompt(s, g, r, arm):
    G1 = cell(s, g)["g1"]; L = labels(s, g, r, arm); rng = np.random.default_rng([s, g, r, 8]); V = rng.permutation(len(L)); E = [G1["edges"][i] for i in rng.permutation(len(G1["edges"]))]
    p = R.brief_prompt("paper", L, E, G1["theme"]); nodes = f"NODES:\n{', '.join(L)}\n"; assert nodes in p
    p = p.replace(nodes, "NODES:\n" + ", ".join(L[i] for i in V) + "\n")
    if arm == "invented":
        a = p.index("spans: ") + 7; p = p[:a] + FIELDS[s] + p[p.index(". NODES are"):]
    return p


def ask(who, system, user, tag, ok):
    for k in range(4):
        x = R.parse(chat(who, system, user + "\n\nReminder: exactly the requested JSON, complete, and nothing else." * k, f"{tag}_{k}"))
        if ok(x):
            return x
    return None


def job(who, s, g, r, arm):
    tag = f"{who}_{arm}_s{s}g{g}_r{r}"; b = ask(who, R.BRIEF_SYS["paper"], prompt(s, g, r, arm), tag, lambda x: len(str(x.get("brief", "")).split()) >= 200)
    if not b:
        return dict(writer=who, s=s, g=g, rep=r, arm=arm, brief=None, triples=None)
    t = ask("qwen35", R.EXTRACT_SYS, R.extract_prompt(b["brief"]), "x_" + tag, lambda x: isinstance(x.get("triples"), list) and len(x["triples"]) > 0)
    return dict(writer=who, s=s, g=g, rep=r, arm=arm, brief=b["brief"], triples=t and [[str(y.get(k, "")) for k in ("s", "r", "o")] for y in t["triples"] if isinstance(y, dict)])


if __name__ == "__main__":
    who = sys.argv[1]
    if who == "show":
        for a in ARMS:
            print(prompt(1, 4, 0, a), "\n-----")
        sys.exit()
    a, b = (int(x) for x in (sys.argv[2:4] or (0, 5))); js = [(who, s, g, r, arm) for r in range(a, b) for s in S for g in G for arm in ARMS]; out = []; t0 = time.time()
    with ThreadPoolExecutor(4) as ex:
        for i, f in enumerate([ex.submit(job, *j) for j in js]):
            try:
                out.append(f.result())
            except Exception as e:                       # noqa: BLE001
                print("failed", js[i], type(e).__name__, str(e)[:100], flush=True)
            if i % 20 == 19:
                print(i + 1, "/", len(js), round(time.time() - t0), "s", flush=True)
    (OUT / f"briefs_{who}_{a}_{b}.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print("done", len(out), "missing", sum(not x["triples"] for x in out))
