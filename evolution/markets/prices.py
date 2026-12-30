"""Daily changes from the downloaded files. Usage: prices.py folder"""
import sys, json, pathlib
import numpy as np, pandas as pd
D = pathlib.Path(sys.argv[1]); H = pathlib.Path(__file__).parent
def yahoo(n):
    r = json.load(open(D / f"{n}.json"))["chart"]["result"][0]
    s = pd.Series(r["indicators"]["quote"][0]["close"], pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").tz_localize(None).normalize())
    return s.dropna().groupby(level=0).last()
def fred(n):
    return pd.read_csv(D / f"{n}.csv", parse_dates=[0], index_col=0).iloc[:, 0].dropna()
lv = pd.DataFrame(dict(oil=yahoo("oil"), inflation=fred("DGS10"), fed=fred("DGS2"), war=yahoo("gold"), tariffs=yahoo("dxy"), ai=yahoo("spx"))).loc[:"2026-12-29"].dropna()
ch = 100 * np.log(lv).diff(); ch[["inflation", "fed"]] = 100 * lv[["inflation", "fed"]].diff()
ch = ch.dropna(); ch.index.name = "day"; ch.round(4).to_csv(H / "out/changes.csv")
print(len(ch), lv.index[0], lv.index[-1]); print(ch.describe().round(2)); print(lv.iloc[::60].round(2))
s = fred("DCOILWTICO"); print("oil futures against spot, r of changes", (100*np.log(s).diff()).corr(ch.oil).round(3)); s = fred("SP500"); print("spx", (100*np.log(s).diff()).corr(ch.ai).round(3))
