"""ADDED after the results. (a) Same texts, two references. (b) Why does the size of the change fail for gemma: loose name matching? Usage: python peak_test/added.py DIR [FIGURE]"""
from base import *
import itertools
D = graphs(sys.argv[1]); d = pd.read_csv(OUT3 / "scores.csv"); flip = lambda v: (abs(np.array(list(itertools.product([-1, 1], repeat=len(v)))) @ v) >= abs(v.sum()) - 1e-12).mean()
y = d.assign(l=np.log(d.recovery.clip(lower=1e-4))).pivot_table(index=["writer", "s", "rep"], columns=["ref", "g"], values="l"); z = (y["broad"][64] - y["broad"][16]) - (y["strong"][64] - y["strong"][16])
print("(a) change with broad above change with strong, per writer:", {w: (int((v > 0).sum()), len(v), round(flip(v.values), 4)) for w, v in z.groupby("writer")})
X = [x for w in WRITERS for x in json.loads((OUT3 / f"briefs_{w}.json").read_text(encoding="utf-8"))]; rows = []
for x in X:
    s, g = x["s"], x["g"]; c = D["cells"][s, g]; L1 = c["labels"]; L2, e2 = R.g2_of([dict(s=a, r=b, o=o) for a, b, o in x["triples"]]); f, bk = match(L1, L2, .75), match(L2, L1, .75); one = np.where((f >= 0) & (np.r_[bk, -1][f] == np.arange(len(f))), f, -1); b = back(D, s, g)
    r = dict(writer=x["writer"], s=s, g=g, rep=x["rep"], shared=1 - len(set(f[f >= 0])) / max(1, (f >= 0).sum()))
    for ref, e0 in D["refs"].items():
        for n, h in (("loose", f), ("one_to_one", one)): r[f"{ref}_{n}"] = coverage(e0, through(b, h), e2, len(L2))
    rows.append(r)
q = pd.DataFrame(rows); q.round(5).to_csv(OUT3 / "one_to_one.csv", index=False); m = q.groupby(["writer", "g"]).mean(numeric_only=True); print("(b) source names that share a text entity\n", m.shared.unstack().round(3).to_string())
p = pd.read_csv(OUT3 / "predictions.csv").groupby(["ref", "writer", "g"]).recovery.mean(); T = []
for ref in ("broad", "strong"):
    for w in WRITERS:
        a, l = m.loc[w][f"{ref}_one_to_one"], m.loc[w][f"{ref}_loose"]; u = p.loc[ref, w]; T.append(dict(ref=ref, writer=w, predicted=u[64] / u[16] - 1, loose=l[64] / l[16] - 1, one_to_one=a[64] / a[16] - 1, err_loose=abs(np.log(l[64] / l[16]) - np.log(u[64] / u[16])), err_one=abs(np.log(a[64] / a[16]) - np.log(u[64] / u[16])), best_one=a.idxmax(), best_pred=u.idxmax()))
t = pd.DataFrame(T); t.round(4).to_csv(OUT3 / "tests_added.csv", index=False); print(t.round(3).to_string()); print(t[["err_loose", "err_one"]].mean().round(3).to_dict(), "without gemma", t[t.writer != "gemma"][["err_loose", "err_one"]].mean().round(3).to_dict()); print(t.groupby("writer")[["err_loose", "err_one"]].mean().round(3).to_string())
own = dict(deepseek=.064, gemma=-.516, mistral=-.308, qwen35=.001); print("own-past error on one-to-one", round(np.mean([abs(np.log(1 + r.one_to_one) - np.log(1 + own[r.writer])) for r in t.itertuples()]), 3))
if len(sys.argv) > 2:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "serif", "font.size": 8, "axes.spines.top": False, "axes.spines.right": False}); fig, ax = plt.subplots(2, 4, figsize=(7, 3.2), sharey="row"); o = d.groupby(["ref", "writer", "g"]).recovery.agg(["mean"])["mean"]
    N = dict(deepseek="deepseek-4-1-flash", qwen35="qwen4-35b-moe", mistral="mistral-5-nano", gemma="gemma4-26b-moe")
    for i, ref in enumerate(("broad", "strong")):
        for j, w in enumerate(WRITERS):
            k = ax[i, j]; k.plot(G, p.loc[ref, w].loc[list(G)], "--", color="#999999", lw=1.2, label="computed before any text"); k.plot(G, o.loc[ref, w].loc[list(G)], "-o", color="#1f4e9e", ms=3, lw=1.3, label="observed"); k.set_xscale("log", base=2); k.set_xticks(G, [str(g) for g in G]); k.minorticks_off(); k.set_ylim(0)
            if i == 0: k.set_title(N[w], fontsize=8)
            else: k.set_xlabel("nodes per theme")
        ax[i, 0].set_ylabel(("all 1960 links" if ref == "broad" else "235 strong links") + "\nshare recovered", fontsize=7)
    fig.legend(*ax[0, 0].get_legend_handles_labels(), ncol=2, frameon=False, loc="upper center", bbox_to_anchor=(.5, 1.04)); fig.tight_layout(rect=(0, 0, 1, .97)); fig.savefig(sys.argv[2], bbox_inches="tight", dpi=200)
