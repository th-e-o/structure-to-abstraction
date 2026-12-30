"""Usage: python peak_test/run18.py WRITER DIR [reverse]"""
from base import *
if __name__ == "__main__":
    who, d = sys.argv[1:3]; D = graphs(d)["cells"]; js = [("ev18", who, D[s, g], s, g, r) for r in range(2) for s in S for g in G]; fill = len(sys.argv) > 3; js = js[::-1][:22] if fill else js; out = []; t0 = time.time()

    def one(c, w, k, s, g, r):
        tag = f"ev18_{w}_s{s}g{g}_r{r}"; b = ask(w, R.BRIEF_SYS["paper"], prompt(k, s, g, r, "icews"), tag, lambda x: len(str(x.get("brief", "")).split()) >= 200); b = b and b["brief"]; return dict(corpus="ev18", writer=w, s=s, g=g, rep=r, brief=b, triples=b and extract(b, tag))
    with ThreadPoolExecutor(2) as ex:
        for i, f in enumerate([ex.submit(one, *j) for j in js]):
            try: out.append(f.result())
            except Exception as e: print("failed", js[i][3:], type(e).__name__, str(e)[:100], flush=True)      # noqa: BLE001
            if i % 10 == 9: print(i + 1, "/", len(js), round(time.time() - t0), "s", flush=True)
    if not fill: (OUT3 / f"briefs_{who}.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print("done", len(out), "missing", sum(not x["triples"] for x in out))
