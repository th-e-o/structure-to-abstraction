"""Added after test L: when names are shuffled, categories say nothing about links. How often do briefs still group nodes by category?
A category counts as grouped when at least 6 of its 8 members appear in a row, with no other node between them. No model. Usage: python graph_tests/false_groups.py"""
import re
import sys

_h, sys.argv = sys.argv, sys.argv[:1]
from meaning import *                                      # noqa: E402,F403

sys.argv = _h
CAT = {w.lower(): i for i, c in enumerate(CATEGORIES) for w in c}; PAT = re.compile(r"\b(" + "|".join(CAT) + r")s?\b"); rows = []
for p in sorted(OUT.glob("meaning_*_texts.json")):
    for b in json.loads(p.read_text(encoding="utf-8")):
        if b["text"] not in ("paper", "guided", "condensed first"):
            continue
        seq, best, cur, members = [CAT[m[1]] for m in PAT.finditer(b["brief"].lower())], set(), None, []
        words = [m[1] for m in PAT.finditer(b["brief"].lower())]
        for w, c in zip(words, seq):
            members = members + [w] if c == cur else [w]; cur = c
            if len(set(members)) >= 6:
                best.add(c)
        rows.append(dict(model=p.stem[8:-6].replace("_program", ""), prompt=b["text"], names=b["names"], moved=b["moved"], grouped=len(best)))
d = pd.DataFrame(rows); d.to_csv(OUT / "false_groups.csv", index=False); t = d.groupby(["model", "prompt", "names"]).agg(briefs=("grouped", "size"), categories=("grouped", "mean"), any=("grouped", lambda v: (v > 0).mean())); t.round(4).to_csv(OUT / "false_groups_means.csv"); print(t.round(2).to_string())
