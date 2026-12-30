"""Length control of test S, added after its results: the list by hub cut to 650 words, shorter than every average written text. Usage: python graph_tests/dense_short.py DIR"""
import sys

d = sys.argv[1]; sys.argv = [sys.argv[0], "run", d, "invented"]
from dense_news import *                                   # noqa: E402,F403


def short(k, s, A, L):
    R, _ = client("qwen35"); api = client("qwen35")[1]; q = ask(A, s); text = cut(hub(A, L), 650)
    p = [float(v) for h in (0, 40) for v in tries(R, api, READER, read(text, q[h:h + 40], L), f"denseinv_short_{k}_{s}_{h}", lambda x: len(x.get("p", [])) == 40)["p"]]
    return dict(graph=k, sample=s, words=len(text.split()), auc=auc(p, [y for *_, y in q]))


with ThreadPoolExecutor(4) as ex:
    r = pd.DataFrame(ex.map(lambda g: short(*g), graphs_(d)))
r.to_csv(OUT / "short_denseinv.csv", index=False); print(r.groupby("graph")[["auc", "words"]].mean())
w = pd.concat([pd.read_csv(OUT / f"denseinv_{m}.csv") for m in ("qwen35", "deepseek")])
for (k, m, t), y in w[w.writer != "-"].groupby(["graph", "writer", "text"]):
    x = y.merge(r, on=["graph", "sample"]); v = x.auc_x - x.auc_y; print(k, m, t, "minus short list %+.3f" % v.mean(), "n", len(v), "p %.4f" % flip(v), "words %d (min %d)" % (x.words_x.mean(), x.words_x.min()))
