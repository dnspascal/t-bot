"""Pre-registered daily trend-following portfolio test (see PREREGISTERED.md). Arguments: <raw ctrader folder> [spreads.csv]"""
import glob, os, sys
import numpy as np
import pandas as pd

RAW = sys.argv[1]
SPREADS = sys.argv[2] if len(sys.argv) > 2 else None
SECTOR = {"XAUUSD": "metals", "XAGUSD": "metals", "SpotCrude": "energy", "SpotBrent": "energy", "NatGas": "energy",
          "US500": "indices", "NAS100": "indices", "US30": "indices", "GER40": "indices", "UK100": "indices",
          "JPN225": "indices", "EURUSD": "fx", "GBPUSD": "fx", "USDJPY": "fx", "AUDUSD": "fx", "USDCAD": "fx",
          "USDCHF": "fx", "NZDUSD": "fx"}
FALLBACK = {"fx": 0.00010, "XAUUSD": 0.00010, "XAGUSD": 0.00040, "SpotCrude": 0.00030, "SpotBrent": 0.00030,
            "NatGas": 0.0020, "indices": 0.00020}
FIN, WARM, MIN_ACTIVE, NULLS = 0.03, 312, 10, int(os.environ.get("NULLS", 500))
OUT = os.environ.get("OUT", "research/data/backtests/daily_trend")


def load():
    closes = {}
    for m in SECTOR:
        paths = sorted(glob.glob(f"{RAW}/{m}/*_from2010_d1/D1.csv"))
        if not paths:
            print("missing", m); continue
        d = pd.read_csv(paths[-1], header=None, names=["ts", "o", "h", "l", "c", "v"])
        d["date"] = pd.to_datetime(d.ts + 12 * 3600, unit="s").dt.normalize()  # D1 opens the evening before
        closes[m] = d.groupby("date").c.last()
    return pd.DataFrame(closes).sort_index()


def costs(markets):
    sp = pd.read_csv(SPREADS, index_col=0).iloc[:, 0] if SPREADS else pd.Series(dtype=float)
    out = {}
    for m in markets:
        out[m] = 1.5 * sp[m] if m in sp and sp[m] > 0 else FALLBACK.get(m, FALLBACK.get(SECTOR[m]))
    return pd.Series(out)


def signal(close, horizons):
    return sum(np.sign(close / close.shift(h) - 1) for h in horizons) / len(horizons)


def backtest(close, sig, cost, weekly=True, fin=FIN):
    ret = close.pct_change(fill_method=None).fillna(0.0)
    vol = close.pct_change(fill_method=None).ewm(span=60).std() * np.sqrt(252)
    have = close.notna().cumsum()
    active = (have >= WARM) & close.notna()
    s = sig.where(active).ffill().where(have >= WARM)
    n = active.sum(axis=1)
    w = (s * (0.10 / np.sqrt(n.replace(0, np.nan))).values[:, None] / vol.ffill()).fillna(0.0)
    if weekly:
        wk = w.index.to_series().dt.isocalendar()
        last = (wk.week != wk.week.shift(-1)) | (wk.year != wk.year.shift(-1))
        w = w.mask(~last, axis=0).ffill().fillna(0.0)
    held = w.shift(1).fillna(0.0)
    days = w.index.to_series().diff().dt.days.fillna(1).values[:, None]
    gross = held * ret
    net = gross - (w.diff().abs().fillna(w.abs()) * cost[w.columns].values) - held.abs() * fin / 365 * days
    judged = n.shift(1).fillna(0) >= MIN_ACTIVE
    return net[judged], gross[judged], w[judged]


def sharpe(x):
    x = x.sum(axis=1) if x.ndim == 2 else x
    return float(x.mean() / x.std() * np.sqrt(252)) if x.std() > 0 else 0.0


def drawdown(x):
    eq = x.sum(axis=1).cumsum(); dd = eq - eq.cummax()
    under = (dd < 0).astype(int); runs = under.groupby((under == 0).cumsum()).cumsum()
    return float(dd.min()), int(runs.max())


def main():
    close = load(); cost = costs(close.columns)
    print("markets", len(close.columns), "from", close.index[0].date(), "to", close.index[-1].date())
    for m in close.columns:
        c = close[m].dropna(); print(f"  {m:9s} {c.index[0].date()} -> {c.index[-1].date()} {len(c):5d} days cost {cost[m]*100:.4f}%")
    H = (63, 126, 252)
    net, gross, w = backtest(close, signal(close, H), cost)
    S = sharpe(net); idx = net.index
    print(f"\njudged {idx[0].date()} -> {idx[-1].date()} ({len(idx)} days)")
    print(f"PRIMARY net Sharpe {S:.3f}  gross {sharpe(gross):.3f}  annual net {net.sum(axis=1).mean()*252*100:.2f}%  "
          f"vol {net.sum(axis=1).std()*np.sqrt(252)*100:.2f}%  avg gross leverage {w.abs().sum(axis=1).mean():.2f}")
    thirds = [sharpe(net.iloc[i * len(idx) // 3:(i + 1) * len(idx) // 3]) for i in range(3)]
    print("thirds", [round(t, 3) for t in thirds])
    rng = np.random.default_rng(20261229); sig = signal(close, H); nulls = []
    for _ in range(NULLS):
        sh = pd.DataFrame({m: np.roll(sig[m].values, rng.integers(252, len(sig) - 252)) for m in sig.columns}, index=sig.index)
        sh = sh.where(close.notna())
        nulls.append(sharpe(backtest(close, sh, cost)[0]))
    p95 = float(np.percentile(nulls, 95))
    print(f"null 95th pct {p95:.3f}  median {np.median(nulls):.3f}  share of nulls >= real {np.mean(np.array(nulls) >= S):.3f}")
    contrib = net.sum().sort_values()
    best = contrib.index[-1]
    S4 = sharpe(backtest(close.drop(columns=best), signal(close.drop(columns=best), H), cost)[0])
    print(f"without best market ({best}) Sharpe {S4:.3f}")
    checks = [S >= 0.40, min(thirds) > 0, S > p95, S4 >= 0.30]
    print("checks", checks, "->", "PASS" if all(checks) else "FAIL")

    print("\nREPORTED (not judged)")
    print("contribution by market (sum of daily net returns):"); print((contrib * 100).round(2).to_string())
    print(f"daily rebalance net {sharpe(backtest(close, signal(close, H), cost, weekly=False)[0]):.3f}")
    print(f"12-month only net {sharpe(backtest(close, signal(close, (252,)), cost)[0]):.3f}")
    print(f"long-only vol-weighted net {sharpe(backtest(close, (signal(close, H) * 0 + 1), cost)[0]):.3f}")
    for sec in ("metals", "energy", "indices", "fx"):
        cols = [m for m in close.columns if SECTOR[m] == sec]
        print(f"sector {sec:8s} share of net {net[cols].sum().sum()*100:7.2f}%  Sharpe of its slice {sharpe(net[cols]):.3f}")
    dd, longest = drawdown(net)
    print(f"worst drawdown {dd*100:.2f}% (at {net.sum(axis=1).std()*np.sqrt(252)*100:.1f}% vol), longest {longest} trading days")
    yr = net.sum(axis=1).groupby(net.index.year).sum() * 100
    print("net by year %:", yr.round(1).to_dict())
    os.makedirs(OUT, exist_ok=True); w.iloc[-1].to_csv(f"{OUT}/last_weights.csv"); net.to_csv(f"{OUT}/net_by_market.csv")


if __name__ == "__main__":
    main()
