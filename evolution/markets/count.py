"""Counts of titles per theme and New York trading day. Input: pickle of distinct titles (title, seen)."""
import sys, pathlib
import pandas as pd
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from themes import RX, MV
d = pd.read_pickle(sys.argv[1])
t = d.seen.dt.tz_convert("America/New_York")
day = (t + pd.Timedelta(hours=8)).dt.tz_localize(None).dt.normalize()
wd = day.dt.weekday
d["day"] = day + pd.to_timedelta(wd.map({5: 2, 6: 1}).fillna(0), unit="D")
out = {"n": pd.Series(1, index=d.index)}
mv = d.title.str.contains(MV)
for k, (a, b) in RX.items():
    hit = d.title.str.contains(a); own = hit & mv & d.title.str.contains(b)
    out[k] = (hit & ~own).astype(int); out[k + "_all"] = hit.astype(int); out[k + "_own"] = (mv & d.title.str.contains(b)).astype(int)
c = pd.DataFrame(out).groupby(d.day).sum(); c.index.name = "day"
c.to_csv(pathlib.Path(__file__).parent / "out/counts.csv"); print(c.describe().T.round(1)); print(c.n.nsmallest(12))
