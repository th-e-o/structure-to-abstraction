"""Part 10: topics of recent financial headlines, checked against GDELT. Design in PROTOCOL.md.
Usage: python evolution/archive/recent.py grid|phrases|file|gdelt|score|lead /catalyst/data /private_folder [MODEL]
Headlines and their filing stay in /private_folder; only the grid and weekly shares go to out/.
"""
import glob
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

import find as F
import grid as G
import run as E
from free_api import Free

FEEDS = ["CNBC Top News", "Google News FT", "Google News Reuters", "Google News WSJ"]
OUT, PER, FIRST, LEAST = F.HERE / "out/recent", 300, 4, 50


def heads(folder, private):
    f = Path(private) / "recent_heads.csv"
    if f.exists():
        return pd.read_csv(f)
    D = [pd.read_csv(p, usecols=["source", "title", "published"], dtype=str).assign(day=p[-14:-4]) for p in sorted(glob.glob(folder + "/articles_2*.csv"))]
    d = pd.concat(D); d = d[d.source.isin(FEEDS)].dropna(subset=["title"]); d["title"] = d.title.str.replace(r"\s+-\s+[^-]{2,30}$", "", regex=True).str.strip()
    lag = (pd.to_datetime(d.day, utc=True) - pd.to_datetime(d.published, errors="coerce", utc=True, format="mixed")).dt.days; d = d[lag.between(-1, 7)].drop_duplicates("title")
    day = pd.to_datetime(d.day); d["week"] = (day - pd.to_timedelta(day.dt.weekday, unit="D")).dt.strftime("%Y-%m-%d"); n = pd.DataFrame(dict(w=d.week, day=d.day)).drop_duplicates().w.value_counts()
    d = d[d.week.map(n) >= 6]; d = d.groupby("week").sample(PER, random_state=0).sort_values(["week", "title"]).reset_index(drop=True); d["id"] = [f"h{i:05d}" for i in range(len(d))]
    d[["id", "week", "source", "title"]].to_csv(f, index=False); return d


def grid(folder, private, model):
    d = heads(folder, private); w = sorted(d.week.unique()); print(len(d), "headlines,", len(w), "weeks"); api = Free(model, F.HERE / "cache" / re.sub(r"\W+", "_", model), 20000)
    old = d[d.week.isin(w[:FIRST])].title.sample(400, random_state=0)
    for k in range(5):
        a = E.R.parse(api.chat(G.SYS, "Here are headlines of the financial and world press.\n\n" + "\n".join(old) + "\n\nWrite the fixed list of topics under which a macro investor would file such headlines, past and future: economic policies, markets, sectors, companies, countries, conflicts and other themes. "
                               "Between 60 and 100 topics, short names, no duplicates. For each, give 1 to 3 short English phrases, of 1 to 3 words, that an article on this topic is likely to contain and other articles are not."
                               '\n\nReturn JSON: {"topics": [{"name": "...", "phrases": ["...", "..."]}, ...]}', f"recent{k}"))
        g = {str(t["name"]).strip(): [re.sub(r'[^\w &\'.-]', "", str(p)).strip() for p in t["phrases"]][:3] for t in a.get("topics", []) if isinstance(t, dict) and t.get("name") and t.get("phrases")}
        if 60 <= len(g) <= 100:
            OUT.mkdir(parents=True, exist_ok=True); (OUT / "grid.json").write_text(json.dumps(g, ensure_ascii=False, indent=1), encoding="utf-8"); print(len(g), g); return
        print("rejected", len(g))


def phrases(folder, private, model):
    f = OUT / "grid.json"; g = json.loads(f.read_text(encoding="utf-8")); api = Free(model, F.HERE / "cache" / re.sub(r"\W+", "_", model), 20000)
    for k in range(5):
        a = E.R.parse(api.chat(G.SYS, "TOPICS\n" + "\n".join(g) + "\n\nFor each topic, give 1 to 3 English phrases of 1 to 3 words that journalists use for this topic at any date, so that counting the articles that contain one of them measures how much the press talks about it. "
                               "Take the most usual words, never a detail of one event or one date, and avoid words that mostly mean something else."
                               '\n\nReturn JSON with every topic: {"topic": ["...", "..."], ...}', f"phrases{k}"))
        new = {n: [re.sub(r"[^\w &'.-]", "", str(p)).strip() for p in a[n]][:3] for n in g if isinstance(a.get(n), list) and a[n]}
        if len(new) >= .95 * len(g):
            f.write_text(json.dumps(new, ensure_ascii=False, indent=1), encoding="utf-8"); print(len(new), new); return


def file(folder, private, model):
    d = heads(folder, private); w = sorted(d.week.unique()); d = d[d.week.isin(w[FIRST:])]; g = json.loads((OUT / "grid.json").read_text(encoding="utf-8"))
    G.ASK = "For each numbered headline, give every topic of the list that applies. Use only names of the list, copied exactly. Give an empty list if none applies."
    G.file_under(Free(model, F.HERE / "cache" / re.sub(r"\W+", "_", model), 20000), dict(zip(d.id, d.title)), sorted(g), Path(private) / "recent_codes.json", 40, "recent")


def gdelt(folder, private, model):
    g = json.loads((OUT / "grid.json").read_text(encoding="utf-8")); f = OUT / "gdelt.json"; S = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    for n, p in g.items():
        q = " OR ".join(f'"{x}"' if " " in x or "-" in x else x for x in p); q = f"({q})" if len(p) > 1 else q
        for k in range(4):
            if S.get(n):
                break
            time.sleep(60 if k == 0 else 600)                                # the service refuses quick requests
            try:
                u = "https://api.gdeltproject.org/api/v2/doc/doc?" + urllib.parse.urlencode(dict(query=q + " sourcelang:english", mode="timelinevol", format="json", startdatetime="20250728000000", enddatetime="20261228000000"))
                r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8", "replace")
                S[n] = {x["date"][:8]: x["value"] for x in json.loads(r)["timeline"][0]["data"]}; f.write_text(json.dumps(S), encoding="utf-8")
            except Exception as e:
                print("failed", n, type(e).__name__, str(e)[:100], flush=True)
    print(sum(bool(S.get(n)) for n in g), "of", len(g), "topics measured")


def score(folder, private, model):
    from scipy.stats import spearmanr
    d = heads(folder, private); w = sorted(d.week.unique())[FIRST:]; d = d[d.week.isin(w)]; g = json.loads((OUT / "grid.json").read_text(encoding="utf-8")); S = json.loads((OUT / "gdelt.json").read_text(encoding="utf-8"))
    C = json.loads((Path(private) / "recent_codes.json").read_text(encoding="utf-8")); d = d[d.id.isin(C)]; rows, X = [], {}; weekly = []
    rho = lambda a, b: 0.0 if np.std(a) == 0 or np.std(b) == 0 else float(spearmanr(a, b)[0])
    step = lambda a: np.diff([np.mean(a[i:i + 4]) for i in range(0, len(a) - 3, 4)])
    for n, p in g.items():
        ser = lambda hit: d.assign(h=hit).groupby("week").h.mean().reindex(w).values
        coded = np.array([n in C[i] for i in d.id]); word = d.title.str.contains("|".join(rf"\b{re.escape(x)}\b" for x in p), case=False).values
        if not S.get(n) or coded.sum() < LEAST:
            print("left out:", n, int(coded.sum())); continue
        s = pd.Series(S[n]); s.index = pd.to_datetime(s.index); s.index = (s.index - pd.to_timedelta(s.index.weekday, unit="D")).strftime("%Y-%m-%d"); X[n] = (ser(coded), ser(word), s.groupby(level=0).mean().reindex(w).values, int(coded.sum()), int(word.sum()))
        weekly += [dict(topic=n, week=k, filed=a, word=b, gdelt=c) for k, a, b, c in zip(w, *X[n][:3])]
    names = list(X); rng = np.random.default_rng(0); other = names[1:] + names[:1]
    for n, o in zip(names, other):
        a, b, c, i, j = X[n]; z = X[o][2]
        rows.append(dict(topic=n, n_filed=i, n_word=j, filed=rho(a, c), word=rho(b, c), other=rho(a, z), filed_step=rho(step(a), step(c)), word_step=rho(step(b), step(c)), other_step=rho(step(a), step(z))))
    r = pd.DataFrame(rows); r.round(4).to_csv(OUT / "topics.csv", index=False); pd.DataFrame(weekly).round(5).to_csv(OUT / "weekly.csv", index=False)
    print(len(w), "weeks,", len(d), "headlines,", len(r), "topics"); print(r.drop(columns="topic").agg(["median", "mean"]).round(3).to_string())
    t = pd.DataFrame([dict(contrast=f"{a} - {b}", **E.test(r[a] - r[b], rng)) for a, b in (("filed", "word"), ("filed_step", "word_step"), ("filed", "other"), ("filed_step", "other_step"))]); t.round(4).to_csv(OUT / "tests.csv", index=False); print(t.round(3).to_string())


def rises(a, back=8, quiet=4):
    out = []
    for t in range(back, len(a)):
        if a[t] > a[t - back:t].mean() + 2 * a[t - back:t].std(ddof=1) and not any(t - quiet <= u < t for u in out):
            out.append(t)
    return out


def match(h, g, far=4):
    """Counts for one topic: GDELT rises with the headlines before, together, after or none, then headline rises and false ones."""
    c = np.zeros(6)
    for t in g:
        near = [u - t for u in h if abs(u - t) <= far]; k = min(near, key=lambda x: (abs(x), x)) if near else None
        c[3 if k is None else 0 if k < 0 else 1 if k == 0 else 2] += 1
    c[4] = len(h); c[5] = sum(not any(0 <= t - u <= far for t in g) for u in h); return c


def lead(folder, private, model):
    """Part 11, from the weekly shares of part 10."""
    d = pd.read_csv(OUT / "weekly.csv"); rng = np.random.default_rng(0); res, tests = [], []
    for col in ("filed", "word"):
        S = [(x[col].values, x.gdelt.values) for _, x in d.sort_values("week").groupby("topic") if x.gdelt.notna().all()]; M = np.array([match(rises(a), rises(b)) for a, b in S]); n = M[:, :4].sum(1); ok = n > 0; t = M.sum(0)
        fake = np.array([np.sum([match(rises(np.roll(a, rng.integers(5, len(a) - 4))), rises(b)) for a, b in S], axis=0) for _ in range(1000)]); fa = fake[:, 5] / fake[:, 4]; hit = fake[:, :2].sum(1) / fake[:, :4].sum(1)
        res.append(dict(series=col, topics=len(S), gdelt_rises=t[:4].sum(), before=t[0] / t[:4].sum(), together=t[1] / t[:4].sum(), after=t[2] / t[:4].sum(), none=t[3] / t[:4].sum(), alarms=t[4], false_alarms=t[5] / t[4], false_by_chance=fa.mean(),
                        p_false=(1 + (fa <= t[5] / t[4]).sum()) / 1001, found_by_chance=hit.mean(), p_found=(1 + (hit >= t[:2].sum() / t[:4].sum()).sum()) / 1001))
        tests.append(dict(series=col, contrast="before - after", **E.test(pd.Series((M[ok, 0] - M[ok, 2]) / n[ok]), rng)))
    r, t = pd.DataFrame(res), pd.DataFrame(tests); r.round(4).to_csv(OUT / "lead.csv", index=False); t.round(4).to_csv(OUT / "lead_tests.csv", index=False); print(r.round(3).T.to_string()); print(t.round(3).to_string())


if __name__ == "__main__":
    globals()[sys.argv[1]](sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "")
