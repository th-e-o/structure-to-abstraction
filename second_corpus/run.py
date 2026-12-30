"""Usage: python second_corpus/run.py paper|icews|old|list WRITER DIR   (DIR: train.jsonl of linxy/ICEWS14 and meta.json; see PROTOCOL.md)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "names_control"))
import common as C                                         # noqa: E402
from common import *                                       # noqa: E402,F403
import collections, networkx as nx                         # noqa: E402

HERE2 = Path(__file__).resolve().parent; OUT2 = HERE2 / "out"
C.MODELS.update(gemma="gemma4-26b-moe", deepseek="deepseek-4-1-flash"); C.GATE = threading.Semaphore(2)
THEMES = ["China, Japan and Korea", "Nigeria and its neighbours", "United States, Russia and NATO", "India"]


def icews(d):
    m = json.load(open(Path(d) / "meta.json")); name = {e["id"]: e["name"] for e in m["entity2idx"]}; month = [int(t["name"][5:7]) for t in sorted(m["timestamp2idx"], key=lambda t: t["id"])]; seen = collections.defaultdict(set)
    for x in open(Path(d) / "train.jsonl"):
        q = json.loads(x); h, _, t = q["query"]
        for o in q["answer"]:
            if o != h: seen[min(h, o), max(h, o)].add(month[t])
    E = sorted(e for e, v in seen.items() if len(v) >= 4); G_ = nx.Graph(E); com = sorted(nx.community.louvain_communities(G_, seed=0), key=len, reverse=True)[:4]
    order = [sorted(c, key=lambda v: (-G_.degree(v), v)) for c in com]; cells = {}
    for s in S:
        for g in G:
            V = [(v, t) for t in range(s) for v in order[t][:g]]; ix = {v: i for i, (v, _) in enumerate(V)}
            cells[s, g] = dict(ids=[v for v, _ in V], labels=[name[v] for v, _ in V], theme=[t for _, t in V], edges=[(ix[a], ix[b]) for a, b in E if a in ix and b in ix])
    return dict(E=E, names=name, cells=cells)


def ask(who, system, user, tag, ok):
    for k in range(4):
        x = R.parse(chat(who, system, user + "\n\nReminder: exactly the requested JSON, complete, and nothing else." * k, f"{tag}_{k}"))
        if ok(x): return x


def prompt(c, s, g, r, corpus):
    L = c["labels"]; rng = np.random.default_rng([s, g, r, 8]); V = rng.permutation(len(L)); E = [c["edges"][i] for i in rng.permutation(len(c["edges"]))]; p = R.brief_prompt("paper", L, E, c["theme"])
    nodes = f"NODES:\n{', '.join(L)}\n"; assert nodes in p; p = p.replace(nodes, "NODES:\n" + ", ".join(L[i] for i in V) + "\n")
    if corpus == "icews":
        a = p.index("spans: ") + 7; p = p[:a] + ", ".join(THEMES[:s]) + p[p.index(". NODES are"):]; p = p.replace(" --influences--> ", " --interacts with--> ")
    return p


def extract(brief, tag):
    t = ask("qwen35", R.EXTRACT_SYS, R.extract_prompt(brief), "x_" + tag, lambda x: isinstance(x.get("triples"), list) and len(x["triples"]) > 0)
    return t and [[str(y.get(k, "")) for k in ("s", "r", "o")] for y in t["triples"] if isinstance(y, dict)]


def job(corpus, who, c, s, g, r, brief=None):
    tag = f"{corpus}_{who}_s{s}g{g}_r{r}"
    if brief is None:
        b = ask(who, R.BRIEF_SYS["paper"], prompt(c, s, g, r, corpus), tag, lambda x: len(str(x.get("brief", "")).split()) >= 200); brief = b and b["brief"]
    return dict(corpus=corpus, writer=who, s=s, g=g, rep=r, brief=brief, triples=brief and extract(brief, tag))


if __name__ == "__main__":
    corpus, who, d = sys.argv[1:4]
    if corpus == "icews":
        D = icews(d)["cells"]; js = [("icews", who, D[s, g], s, g, r) for r in range(3) for s in S for g in G]
    elif corpus == "paper":
        js = [("paper", who, cell(s, g)["g1"], s, g, r) for r in range(3) for s in S for g in G]
    elif corpus == "list":
        D = icews(d)["cells"]; js = [("list", who, None, 4, g, 0, " ".join(f"{D[4, g]['labels'][a]} interacts with {D[4, g]['labels'][b]}." for a, b in D[4, g]["edges"])) for g in G]
    else:                                                  # old: briefs that exist, read again by the common extractor
        js = [("paper", "gpt-5-mini", None, s, g, r, x["brief"]) for s in S for g in G for r, x in enumerate(cell(s, g)["reps"])] if who == "mini" else [("paper", "gpt-6.1-terra", None, x["s"], x["g"], x["rep"], x["brief"]) for x in json.loads((HERE.parent / "reproduction/out_rerun/graphs.json").read_text()) if x["cond"] == "paper"]
    out, t0 = [], time.time()
    with ThreadPoolExecutor(2) as ex:
        for i, f in enumerate([ex.submit(job, *j) for j in js]):
            try: out.append(f.result())
            except Exception as e: print("failed", js[i][3:6], type(e).__name__, str(e)[:100], flush=True)      # noqa: BLE001
            if i % 10 == 9: print(i + 1, "/", len(js), round(time.time() - t0), "s", flush=True)
    (OUT2 / f"briefs_{corpus}_{who}.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8"); print("done", len(out), "missing", sum(not x["triples"] for x in out))
