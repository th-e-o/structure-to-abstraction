"""The 36 tests of PROTOCOL.md. prices.csv: day, then one daily change per theme (log return in %, or basis points)."""
import sys, pathlib
import numpy as np, pandas as pd
H = pathlib.Path(__file__).parent
TH = ["oil", "inflation", "fed", "war", "tariffs", "ai"]; Q = ["with", "after", "before"]; SPLIT = pd.Timestamp("2026-08-31"); L = 5; MIN = 20


def load(prices, kind=""):
    p = pd.read_csv(prices, parse_dates=["day"], index_col="day")[TH].dropna()
    c = pd.read_csv(H / "out/counts.csv", parse_dates=["day"], index_col="day")
    c = c[c.index <= p.index[-1]]
    pos = p.index.searchsorted(c.index)                      # a market holiday joins the next trading day
    c = c.groupby(p.index[pos]).sum(); p = p.loc[c.index[0]:]; c = c.reindex(p.index)
    x = pd.DataFrame({k: np.log((c[k + kind] + .5) / (c.n - c[k + kind] + .5)) for k in TH})
    return (x - x.shift(1).rolling(20, min_periods=20).mean()).iloc[20:], p.iloc[20:]


def ols_t(y, x, C):
    """t of x in y ~ 1 + x + C, by partialling out."""
    Z = np.column_stack([np.ones(len(y)), C]); q, _ = np.linalg.qr(Z)
    yr = y - q @ (q.T @ y); xr = x - q @ (q.T @ x); b = xr @ yr / (xr @ xr); e = yr - b * xr
    dof = len(y) - Z.shape[1] - 1
    return b / np.sqrt(e @ e / dof / (xr @ xr)), b * xr.std() / yr.std(), dof


def lags(a, t, first):
    return np.column_stack([a[t - k] for k in range(first, first + L)])


def one(x, r, q):
    n = len(x); t = np.arange(L, n - 1)
    if q == "with":
        return ols_t(r[t], x[t], np.column_stack([lags(r, t, 1), lags(x, t, 1)]))
    if q == "after":
        return ols_t(x[t + 1], r[t], np.column_stack([lags(r, t, 1), lags(x, t, 0)]))
    return ols_t(r[t + 1], x[t], np.column_stack([lags(r, t, 0), lags(x, t, 1)]))


def family(X, P):
    rows = [(k, m, q, *one(X[k].values, (P[k].abs() if m == "size" else P[k]).values, q)) for k in TH for m in ("size", "direction") for q in Q]
    return pd.DataFrame(rows, columns=["theme", "measure", "question", "t", "r", "dof"])


def shifts(X, P):
    n = len(X); return np.array([family(pd.DataFrame(np.roll(X.values, s, 0), X.index, X.columns), P).t.values for s in range(MIN, n - MIN + 1)])


def run(prices, kind=""):
    X, P = load(prices, kind); a = X.index <= SPLIT; f = family(X[a], P[a]); S = np.abs(shifts(X[a], P[a]))
    crit = np.quantile(S.max(1), .95)
    f["p_alone"] = ((S >= f.t.abs().values).sum(0) + 1) / (len(S) + 1)
    f["p_family"] = ((S.max(1)[:, None] >= f.t.abs().values).sum(0) + 1) / (len(S) + 1); f["pass"] = f.t.abs() > crit
    return f, crit, S, X, P


if __name__ == "__main__":
    kind = sys.argv[2] if len(sys.argv) > 2 else ""
    f, crit, S, X, P = run(sys.argv[1], kind); a = (X.index <= SPLIT).sum()
    print(f"first period {a} days, kept aside {len(X) - a}, critical |t| {crit:.2f}, shifts {len(S)}"); print(f.round(3).to_string())
