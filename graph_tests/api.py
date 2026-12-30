"""Two models, one cache and one hard limit each (first round $3.00 small, $1.50 large; lowered to $1.75 and $1.45 for the second)."""
import hashlib
import importlib.util
import json
import sys
import threading
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "reproduction"))
PRICES = {"gpt-6-luna": (0.10, 0.50, 1.75), "gpt-6.1-terra": (1.00, 5.00, 1.45)}
SHORT = {"luna": "gpt-6-luna", "terra": "gpt-6.1-terra"}


# Free models of a public Open WebUI service (third round). Shared service: at most FREE_PARALLEL calls at once, slower after errors.
FREE_URL, FREE_PARALLEL = "https://llm.lab.sspcloud.fr/api/chat/completions", 4
FREE = {"qwen27": "qwen3-8-27b", "gemma": "gemma4-26b-moe", "qwen35": "qwen4-35b-moe", "deepseek": "deepseek-4-1-flash", "mistral": "mistral-5-nano", "inkling": "inkling2-mini"}
LOW = {"qwen35", "deepseek", "mistral", "qwen27"}             # reasoning models, run at low effort like the paid ones; gemma answers without reasoning
GATE = threading.Semaphore(FREE_PARALLEL)


class FreeApi:
    spent, max_out = 0.0, 12000                      # test H uses 24000: its prompt makes one model think longer than 12000 tokens

    def __init__(self, short):
        self.model = FREE[short]; self.extra = dict(reasoning_effort="low") if short in LOW else {}; self.cache = HERE / "cache" / short; self.cache.mkdir(parents=True, exist_ok=True)

    def chat(self, system, user, tag):
        p = self.cache / (hashlib.sha256(json.dumps([self.model, system, user, tag] + (["low"] if self.extra else [])).encode()).hexdigest()[:32] + ".json")
        if p.exists():
            return json.loads(p.read_text(encoding="utf-8"))
        body = json.dumps(dict(**self.extra, model=self.model, stream=False, max_tokens=self.max_out, messages=[dict(role="system", content=system), dict(role="user", content=user)])).encode()
        for k in range(5):
            try:
                with GATE:
                    t = time.time(); req = urllib.request.Request(FREE_URL, body, {"Content-Type": "application/json", "Authorization": "Bearer added-by-the-proxy"}); x = json.load(urllib.request.urlopen(req, timeout=420))
                c = x["choices"][0]; u = x.get("usage") or {}
                rec = dict(tag=tag, model=x.get("model"), text=c["message"].get("content") or "", finish=c.get("finish_reason"), tokens_in=u.get("prompt_tokens"), tokens_out=u.get("completion_tokens"), seconds=round(time.time() - t, 1))
                if rec["text"].strip():
                    p.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
                return rec
            except Exception as e:                       # noqa: BLE001
                err = e; time.sleep(5 * 2 ** k)
        raise err


def client(short):
    if short in FREE:
        M, _ = client("luna"); return M, FreeApi(short)
    spec = importlib.util.spec_from_file_location("rerun_" + short, HERE.parent / "reproduction/rerun_tnl.py")
    M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
    M.MODEL = SHORT[short]
    M.MAX_OUT = 16000
    if short == "terra":
        M.MAX_OUT = 8000                    # the amount held for a call in progress must stay small next to the limit
    M.PRICE_IN, M.PRICE_OUT, lim = PRICES[M.MODEL]
    cache = HERE / "cache" / short; cache.mkdir(parents=True, exist_ok=True)
    return M, M.Api(cache, lim)
