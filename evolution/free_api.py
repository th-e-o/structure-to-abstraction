"""Client for a free OpenAI-compatible service. The key is added by the network proxy, never read here. Every answer is stored; nothing is billed."""
import hashlib
import json
import os
import re
import time

import requests

URL = os.environ.get("FREE_LLM_URL", "https://llm.lab.sspcloud.fr/api/chat/completions")


class Free:
    spent = 0.0

    def __init__(self, model, cache, max_out=20000):
        self.model, self.cache, self.max_out = model, cache, max_out; cache.mkdir(parents=True, exist_ok=True)

    def chat(self, system, user, tag):
        p = self.cache / (hashlib.sha256(json.dumps([self.model, system, user, tag]).encode()).hexdigest()[:32] + ".json")
        if p.exists():
            return json.loads(p.read_text(encoding="utf-8"))
        body = dict(model=self.model, max_tokens=self.max_out, temperature=0.1, messages=[{"role": "system", "content": system}, {"role": "user", "content": user}])
        for wait in (5, 20, 60, None):
            r = requests.post(URL, json=body, timeout=580)
            if r.status_code not in (408, 429, 500, 502, 503, 504) or wait is None:
                break
            time.sleep(wait)
        r.raise_for_status(); j = r.json(); c = j["choices"][0]
        text = re.sub(r"<think>.*?</think>|<details.*?</details>", "", c["message"].get("content") or "", flags=re.S)
        u = j.get("usage") or {}
        rec = dict(tag=tag, text=text, finish=c.get("finish_reason") or "stop", tokens_in=u.get("prompt_tokens", 0), tokens_out=u.get("completion_tokens", 0))
        if text.strip():
            p.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
        return rec
