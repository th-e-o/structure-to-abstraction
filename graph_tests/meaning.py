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


def run(who):
    R, api = client(who); rows, B = [], []
    with ThreadPoolExecutor(6) as ex:
        for j, f in [((k, x, s, t), ex.submit(one, R, api, x, s, [t], planted(x, s)[0], names(k, x, s), "objects")) for s in range(20, 30) for x in LV for k in KIND for t in TX]:
            try:
                a, b = f.result(); rows += [dict(names=j[0], **v) for v in a]; B += [dict(names=j[0], **v) for v in b]
            except Exception as e:                           # noqa: BLE001
                print("failed", j, type(e).__name__, str(e)[:100], flush=True)
    d = pd.DataFrame(rows); d.to_csv(OUT / f"meaning_{who}.csv", index=False); (OUT / f"meaning_{who}_texts.json").write_text(json.dumps(B, ensure_ascii=False), encoding="utf-8"); print(d.pivot_table(index=["text", "names"], columns="moved", values="auc").round(3).to_string())


def analyse():
    res = []
    for p in sorted(OUT.glob("meaning_*.csv")):
        who = p.stem[8:]
        if who == "tests":
            continue
        d = pd.read_csv(p); print(who); print(d.pivot_table(index=["text", "names"], columns="moved", values="auc").round(3).to_string()); w = d.pivot_table(index=["graph", "moved"], columns=["text", "names"], values="auc"); al = {t: w[t, "aligned"] - w[t, "shuffled"] for t in TX}
        for n, v in [(f"{t}: aligned - shuffled", al[t]) for t in TX] + [("aligned: paper - hub list", w["paper", "aligned"] - w["hub list", "aligned"]), ("aligned: guided - hub list", w["guided", "aligned"] - w["hub list", "aligned"]), ("paper gain - hub list gain", al["paper"] - al["hub list"]), ("guided gain - hub list gain", al["guided"] - al["hub list"])]:
            v = v.dropna().groupby("graph").mean(); res.append(dict(model=who, comparison=n, diff=v.mean(), sd=v.std(), n=len(v), p=flip(v)))
    r = pd.DataFrame(res); r.round(5).to_csv(OUT / "meaning_tests.csv", index=False); print(r.round(4).to_string())


if __name__ == "__main__":
    run(sys.argv[2]) if sys.argv[1] == "run" else analyse()
