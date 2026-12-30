"""Shared pieces: free models of a public Open WebUI service, cached calls, scores."""
import hashlib, json, sys, threading, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; OUT = HERE / "out"; CACHE = HERE / "cache"; CACHE.mkdir(exist_ok=True); OUT.mkdir(exist_ok=True)
sys.path.insert(0, str(HERE.parent / "reproduction"))
from recompute_from_explorer import assign as stored_assign, coverage, edge_set, load, transmission  # noqa: E402,F401
import rerun_tnl as R                                                                              # noqa: E402

URL = "https://llm.lab.sspcloud.fr/api/"
GATE = threading.Semaphore(4)                    # shared service: at most 4 calls at once
MODELS = {"qwen35": "qwen4-35b-moe", "mistral": "mistral-5-nano"}
S, G = (1, 2, 3, 4), (4, 8, 16, 32, 64)


def post(path, body, timeout=420):
    err = None
    for k in range(5):
        try:
            with GATE:
                q = urllib.request.Request(URL + path, json.dumps(body).encode(), {"Content-Type": "application/json", "Authorization": "Bearer added-by-the-proxy"})
                return json.load(urllib.request.urlopen(q, timeout=timeout))
        except Exception as e:                   # noqa: BLE001
            err = e; time.sleep(5 * 2 ** k)
    raise err


def chat(who, system, user, tag):
    p = CACHE / (hashlib.sha256(json.dumps([MODELS[who], system, user, tag]).encode()).hexdigest()[:32] + ".json")
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    x = post("chat/completions", dict(model=MODELS[who], reasoning_effort="low", stream=False, max_tokens=16000, messages=[dict(role="system", content=system), dict(role="user", content=user)]))
    c = x["choices"][0]; rec = dict(tag=tag, text=c["message"].get("content") or "", finish=c.get("finish_reason"))
    if rec["text"].strip():
        p.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
    return rec


VEC, LOCK = {}, threading.Lock()
VF = CACHE / "vectors.npz"
if VF.exists():
    z = np.load(VF, allow_pickle=False); VEC.update(zip(z["t"].tolist(), z["v"]))


def embed(texts):
    todo = [t for t in dict.fromkeys(texts) if t not in VEC]; parts = [todo[i:i + 128] for i in range(0, len(todo), 128)]

    def go(c):
        for t, y in zip(c, sorted(post("embeddings", dict(model="qwen3-embedding-8b", input=c), 180)["data"], key=lambda y: y["index"])):
            v = np.array(y["embedding"], np.float32); VEC[t] = v / np.linalg.norm(v)
    for i in range(0, len(parts), 16):
        with ThreadPoolExecutor(4) as ex:
            list(ex.map(go, parts[i:i + 16]))
        save_vectors(); print("embedded", min(len(todo), (i + 16) * 128), "/", len(todo), flush=True)
    return np.stack([VEC[t] for t in texts])


def save_vectors():
    np.savez(VF, t=np.array(list(VEC)), v=np.stack(list(VEC.values())))


def match(A, B, tau):
    m = embed([a.lower().strip() for a in A]) @ embed(B).T; return np.where(m.max(1) >= tau, m.argmax(1), -1)


P = load(); L0 = P["data/g0.json"]["labels"]; E0 = np.array(sorted(edge_set(P["data/g0.json"]["edges"])))
cell = lambda s, g: P[f"data/s{s}g{g}.json"]


def through(b01, b12):
    """G0 node -> its G1 node (fixed, real names) -> its G2 node: the names dealt to G1 do not enter the first step."""
    return np.where(b01 >= 0, np.r_[b12, -1][b01], -1)
