"""Added after the results of Test B, not in the protocol: is the small reader too weak to infer? Same texts and same pairs at 256
nodes and 1,000 words, read by gpt-6.1-terra. Usage: python graph_tests/reader_check.py"""
from concurrent.futures import ThreadPoolExecutor

from reader import *


def main():
    R, api = client("terra"); g, w = 64, 1000; f, L, _ = O.features(g); E = [tuple(map(int, e)) for e in f[["i", "j"]].values]
    B = {(b["rep"], b["prompt"]): b["brief"] for b in json.loads((OUT / "reader_briefs.json").read_text(encoding="utf-8")) if b["N"] == 256 and b["words"] == w and b["writer"] == "luna"}
    small = pd.read_csv(OUT / "reader_answers.csv.gz"); small = small[(small.N == 256) & (small.words == w) & (small.writer == "luna")]
    js = []
    for r in range(10):
        # the lists need the prompt's edge order: same generator as in reader.py
        rng = np.random.default_rng([g, r, 2]); Er = [E[i] for i in rng.permutation(len(E))]; b = B[r, "paper"]
        Ls = lists(L, Er, len(b.split()), [g, r, w, 3]); assert len(b.split()) == small[(small.rep == r) & (small.prompt == "paper") & (small.text == "synthesis")].actual_words.iloc[0]
        js += [(r, "no text", ""), (r, "synthesis", b), (r, "synthesis, abstract prompt", B[r, "abstract"]), (r, "random list", Ls["random list"][0]), (r, "grouped list", Ls["grouped list"][0])]

    def one(j):
        r, n, t = j; q = questions(f, g, r); p = []
        for h in (0, 40):
            x = R.parse(api.chat(READER, read_prompt(t, q[h:h + 40], L), f"check_{r}_{n}_{h}")).get("p", []); assert len(x) == 40, len(x)
            p += [float(v) for v in x]
        return [dict(rep=r, text=n, a=L[a], b=L[b], linked=y, p=v) for (a, b, y), v in zip(q, p)]
    rows = []
    with ThreadPoolExecutor(10) as ex:
        for j, u in [(j, ex.submit(one, j)) for j in js]:
            try:
                rows += u.result()
            except Exception as e:
                print("failed", j[:2], type(e).__name__, str(e)[:100])
    d = pd.DataFrame(rows); d.to_csv(OUT / "reader_check.csv.gz", index=False); print(f"terra ${api.spent:.3f}")
    pr = d[d.text == "no text"].set_index(["rep", "a", "b"]).p; res = []
    for n, pt in (("synthesis", "paper"), ("synthesis, abstract prompt", "abstract"), ("random list", "paper"), ("grouped list", "paper")):
        s = small[(small.prompt == pt) & (small.text == n.split(",")[0])].set_index(["rep", "a", "b"])
        for r, x in d[d.text == n].groupby("rep"):
            k = list(zip(x.rep, x.a, x.b)); x = x.assign(prior=pr.loc[k].values, out=~(s.loc[k].stated | s.loc[k].comention).values); o = x[(x.linked == 0) | x.out]
            res.append(dict(text=n, rep=r, auc=auc(x.p, x.linked), auc_prior=auc(x.prior, x.linked), auc_omitted=auc(o.p, o.linked), auc_omitted_prior=auc(o.prior, o.linked)))
    r = pd.DataFrame(res); r["omitted_gain"] = r.auc_omitted - r.auc_omitted_prior; m = r.groupby("text").mean().drop(columns="rep"); W = r.pivot(index="rep", columns="text", values="auc")
    m["p_vs_random_list"] = [flip(W[t] - W["random list"]) for t in m.index]; m["p_omitted"] = [flip(r[r.text == t].omitted_gain) for t in m.index]
    m.round(4).to_csv(OUT / "reader_check_summary.csv"); print(m.round(3).to_string())


if __name__ == "__main__":
    main()
