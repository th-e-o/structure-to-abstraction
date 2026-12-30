"""Test L of PROTOCOL_6.md: groups with a meaning. Usage: python graph_tests/meaning.py run MODEL | analyse"""
import sys

_m, sys.argv = sys.argv, sys.argv[:1]
from rules import *                                        # noqa: E402,F403

sys.argv = _m
CATEGORIES = ["France, Germany, Italy, Spain, Poland, Sweden, Greece, Portugal", "iron, copper, zinc, nickel, silver, tin, aluminium, cobalt", "apple, pear, banana, cherry, mango, peach, plum, grape", "violin, piano, flute, trumpet, cello, harp, guitar, clarinet",
              "tennis, football, rugby, hockey, golf, boxing, rowing, judo", "horse, wolf, otter, lion, rabbit, bear, deer, camel", "nurse, lawyer, baker, plumber, teacher, farmer, pilot, judge", "table, chair, sofa, wardrobe, desk, bed, bookcase, stool"]
CATEGORIES = [c.split(", ") for c in CATEGORIES]
TX, LV, KIND = ("no text", "hub list", "paper", "guided"), (0, .1, .2, .4), ("aligned", "shuffled")


def names(kind, x, s):
    lab = planted(x, s)[1]; rng = np.random.default_rng([s, 61]); order = rng.permutation(8); place = [list(rng.permutation(c)) for c in CATEGORIES]; L = [str(place[order[g]].pop()) for g in lab]
    return L if kind == "aligned" else [L[i] for i in rng.permutation(64)]


def run(who, TX=TX, suffix=""):
    R, api = client(who); rows, B = [], []; slow = who in ("mistral", "deepseek"); reader = client("qwen35")[1] if slow else None      # test N1: these two only write
    with ThreadPoolExecutor(6) as ex:
        for j, f in [((k, x, s, t), ex.submit(one, R, api, x, s, [t], planted(x, s)[0], names(k, x, s), "objects", reader, "_by_" + who if slow else "")) for s in range(20, 30) for x in LV for k in KIND for t in (TX if not slow else [t for t in TX if t in ("paper", "guided", "condensed first")])]:
            try:
                a, b = f.result(); rows += [dict(names=j[0], **v) for v in a]; B += [dict(names=j[0], **v) for v in b]
            except Exception as e:                           # noqa: BLE001
                print("failed", j, type(e).__name__, str(e)[:100], flush=True)
    d = pd.DataFrame(rows); d.to_csv(OUT / f"meaning_{who}{suffix}.csv", index=False); (OUT / f"meaning_{who}{suffix}_texts.json").write_text(json.dumps(B, ensure_ascii=False), encoding="utf-8"); print(d.pivot_table(index=["text", "names"], columns="moved", values="auc").round(3).to_string())


def analyse():
    res = []
    for p in sorted(OUT.glob("meaning_*.csv")):
        who = p.stem[8:]
        if who == "tests" or who.endswith("_program"):
            continue
        d = pd.read_csv(p); print(who); print(d.pivot_table(index=["text", "names"], columns="moved", values="auc").round(3).to_string()); w = d.pivot_table(index=["graph", "moved"], columns=["text", "names"], values="auc"); al = {t: w[t, "aligned"] - w[t, "shuffled"] for t in TX if t in d.text.values}
        C = [(f"{t}: aligned - shuffled", al[t]) for t in al]
        if "hub list" in al:
            C += [(f"aligned: {t} - hub list", w[t, "aligned"] - w["hub list", "aligned"]) for t in ("paper", "guided")] + [(f"{t} gain - hub list gain", al[t] - al["hub list"]) for t in ("paper", "guided")]
        for n, v in C:
            v = v.dropna().groupby("graph").mean(); res.append(dict(model=who, comparison=n, diff=v.mean(), sd=v.std(), n=len(v), p=flip(v)))
    r = pd.DataFrame(res); r.round(5).to_csv(OUT / "meaning_tests.csv", index=False); print(r.round(4).to_string())


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(sys.argv[2])
    elif sys.argv[1] == "program":                         # test O of PROTOCOL_9.md
        run(sys.argv[2], ("condensed first", "program"), "_program")
    else:
        analyse()
        res = []
        for p in sorted(OUT.glob("meaning_*_program.csv")):
            who = p.stem[8:-8]; d = pd.concat([pd.read_csv(p), pd.read_csv(OUT / f"meaning_{who}.csv")]); w = d.pivot_table(index=["graph", "moved"], columns=["text", "names"], values="auc"); print("test O,", who); print(d.pivot_table(index=["text", "names"], columns="moved", values="auc").round(3).to_string())
            for n, v in (("shuffled: condensed first - guided", w["condensed first", "shuffled"] - w["guided", "shuffled"]), ("condensed first: aligned - shuffled", w["condensed first", "aligned"] - w["condensed first", "shuffled"]), ("aligned: condensed first - guided", w["condensed first", "aligned"] - w["guided", "aligned"]),
                         ("shuffled: condensed first - program", w["condensed first", "shuffled"] - w["program", "shuffled"] if "program" in w else None)):
                if v is None:
                    continue
                v = v.dropna().groupby("graph").mean(); res.append(dict(model=who, comparison=n, diff=v.mean(), sd=v.std(), n=len(v), p=flip(v)))
        r = pd.DataFrame(res); r.round(5).to_csv(OUT / "program_names_tests.csv", index=False); print(r.round(4).to_string())
