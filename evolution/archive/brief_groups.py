"""Does the brief gain from topics found by similar articles? Design in PROTOCOL.md, part 2.
Usage: python evolution/archive/brief_groups.py run /folder SOURCE --writer MODEL --readers MODEL MODEL [--windows 40] [--days 7]
       python evolution/archive/brief_groups.py analyse SOURCE
"""
import argparse
import json
import re
import os
import sys
from pathlib import Path

import numpy as np

import find as F
import brief as B
import choose as C
import run as E
from free_api import Free

CONDS = {"wikinews_en": ("articles", "names", "groups", "editors", "names10_told", "groups10_told"), "globalvoices": ("articles", "names", "grid", "editors", "grid10", "names10_told", "grid10_told")}
B.PAIRS = [("own10_told", "articles"), ("own10_told", "names10_told"), ("own10_told", "grid10_told"), ("groups", "names"), ("groups", "articles"), ("names", "articles"), ("editors", "groups"), ("grid", "names"), ("grid", "articles"), ("editors", "grid"), ("grid10_told", "grid"), ("grid10_told", "names10_told"), ("groups10_told", "names10_told"), ("groups10_told", "groups"), ("groups10_told", "articles"), ("names10_told", "names"), ("grid10", "grid"), ("grid10_told", "grid10"), ("grid10_told", "articles"), ("names10_told", "articles")]
LABEL = ("Each group below holds the headlines of press articles that a program found similar. Give each group the short name under which a news editor would file it: a country, a person, an organisation, an event or a subject. "
         "Name what most of its articles share, at most 5 words, and be as specific as the articles allow. Give the name only. If its articles have nothing precise in common, answer \"none\".")
MOST = 1300                                                                 # articles in one prompt


TOLD = "\n\nThe brief must state each change of this list, by name, with its direction, and say from the articles what it was about."
old_prompt = B.write_prompt
B.write_prompt = lambda w, cond: old_prompt(w, cond) if not cond.endswith("_told") else old_prompt(w, cond).replace("\n\nReturn JSON", TOLD + "\n\nReturn JSON")


def cases(folder, source, days, n, api):
    pos, V = F.vectors(folder); out = []; f = F.HERE / "out/grid_codes.json"; g2 = F.HERE / "out/grid_codes_own.json"; own = json.loads(g2.read_text(encoding="utf-8")) if source == "globalvoices" and g2.exists() else {}; grid = json.loads(f.read_text(encoding="utf-8")) if source == "globalvoices" and f.exists() else {}
    for w in F.windows(folder, source, days):
        ch = [r for r in w["R"] if r["kind"]]; q = np.asarray(w["q"]); inw = q >= F.GUARD; y = w["y"]
        if not ch or inw.sum() > MOST:
            continue
        rng = np.random.default_rng([days, w["st"]]); N = list(y.names); G = [set(grid.get(i, [])) for i in y.id] if grid else F.clustered(w, pos, V); cnt = lambda r: np.bincount(q[sorted(r["set"])], minlength=F.GUARD + F.W); C.N = 20
        pick = lambda coded: C.pick(C.candidates(y.assign(names=coded), q, w["vol"]), "mixed"); a, b = pick(N), pick(G if grid else [g | x for g, x in zip(G, N)]); o = pick([set(own[i]) for i in y.id]) if all(i in own for i in y.id) else []; C.N = 10
        fmt = lambda x, name: B.line(name, C.direction(x, "mixed"), x["s"], None if x["rule"] else x["span"])
        still = [r for r in w["R"] if not r["kind"] and len(r["set"]) >= 5]; still = [still[i] for i in rng.permutation(len(still))[:8]]
        ed = [ch[i] for i in rng.permutation(len(ch))[:20]]; topics = [dict(name=r["name"], kind=r["kind"] or "no change") for r in ch + still]
        shown = [[y.title[i] for i in rng.permutation(sorted(x["set"]))[:12]] for x in b if x["name"].startswith("group ")]
        out.append(dict(start=w["st"], part=source, days=days, topics=[topics[i] for i in rng.permutation(len(topics))], shown=shown,
                        articles=[[int(q[i] - F.GUARD), f"{y.title[i]} | {y.lead[i]}"] for i in rng.permutation(len(y)) if inw[i]],
                        lists=dict(names=[fmt(x, x["name"]) for x in a], groups=[(x["name"], fmt(x, "%s")) for x in b], editors=[B.line(r["name"], r["kind"], cnt(r)) for r in ed], own10_told=[fmt(x, x["name"]) for x in o[:10]])))
    out = [out[i] for i in sorted(np.random.default_rng(0).permutation(len(out))[:n])]
    for w in out:
        names = {}
        if w["shown"]:
            p = LABEL + "\n\n" + "\n\n".join(f"GROUP {i + 1}\n" + "\n".join("- " + t for t in g) for i, g in enumerate(w.pop("shown"))) + '\n\nReturn JSON with all groups: {"1": "name", "2": "name", ...}'
            names = E.R.parse(api.chat("You are an archivist in a newsroom.", p, f"label_{source}_{days}_{w['start']}"))
        k = 0; got = []
        for x, line in w["lists"].pop("groups"):
            if x.startswith("group "):
                k += 1; x = str(names.get(str(k)) or "").strip()
                x = re.sub(r"^(country|person|organi[sz]ation|event|subject)s?\s*[:,]\s*", "", x, flags=re.I); x = "" if x.lower() == "none" else x
            if x and not any(g.startswith(x + ": ") for g in got):
                got.append(line.replace("%s", x, 1))
        w["lists"]["grid" if grid else "groups"] = got
        w["lists"].update(names10_told=w["lists"]["names"][:10], groups10_told=got[:10]) if not grid else None
        if grid:                                                             # part 4: the 10 first lines, and an order to state them
            L = w["lists"]; L.update(grid10=got[:10], grid10_told=got[:10], names10_told=L["names"][:10])
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd"); ap.add_argument("args", nargs="+"); ap.add_argument("--writer"); ap.add_argument("--readers", nargs="*")
    ap.add_argument("--conds", nargs="*"); ap.add_argument("--windows", type=int, default=40); ap.add_argument("--days", type=int, default=7); a = ap.parse_args(); out = F.HERE / "out" / f"brief_{a.args[-1]}"; out.mkdir(parents=True, exist_ok=True)
    if a.cmd == "analyse":
        sys.exit(B.analyse(out))
    mk = lambda m: Free(m, F.HERE / "cache" / re.sub(r"\W+", "_", m)); ws = cases(a.args[0], a.args[1], a.days, a.windows, mk("gemma4-26b-moe"))
    ws = [w for w in ws if w["lists"]["own10_told"]] if "own10_told" in (a.conds or []) else ws
    out = out.with_name(out.name + "_own") if "own10_told" in (a.conds or []) else out; out.mkdir(exist_ok=True)      # part 8 has fewer windows
    print(len(ws), "windows,", sum(t["kind"] != "no change" for w in ws for t in w["topics"]), "changes; longest prompt", max(len(B.write_prompt(w, "names")) for w in ws) // 4, "tokens"); print("\n".join(ws[0]["lists"][CONDS[a.args[1]][2]]))
    B.run(ws, mk(a.writer), a.writer, {r: mk(r) for r in a.readers}, out, a.conds or CONDS[a.args[1]])
