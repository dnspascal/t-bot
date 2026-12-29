# Fixed before downloading or looking at any daily data (29 Dec 2026)

Question: does trend-following on daily bars across many markets make money at Pepperstone after costs and financing?
Reference: Moskowitz, Ooi & Pedersen, "Time Series Momentum" (2012).

## Markets (18)
XAUUSD, XAGUSD, SpotCrude, SpotBrent, NatGas, US500, NAS100, US30, GER40, UK100, JPN225, EURUSD, GBPUSD, USDJPY,
AUDUSD, USDCAD, USDCHF, NZDUSD. If the broker's name differs, the same underlying is picked from the symbol list (names
only, before any prices are seen). A market enters once it has 312 days of history. Nothing is added or removed later.

## Rules
- Data: cTrader D1 bid bars from 2010 or the first available day. Return = close / previous close - 1.
- Signal at the close of day t: s = mean(sign(r63), sign(r126), sign(r252)), rN = close / close N days earlier - 1.
- Size: w = s x (0.10 / sqrt(markets active)) / vol, vol = annualised EWMA (span 60) standard deviation of daily returns
  up to t. Weights held from the close of t to the close of t+1; no same-day information.
- Rebalance weekly, on the last trading day of the week (primary). Daily rebalance reported as secondary.
- Trading cost: |change in w| x 1.5 x the median live spread as a fraction of price, sampled from the broker. If a market
  could not be sampled: FX 0.010%, gold 0.010%, silver 0.040%, oil 0.030%, natural gas 0.20%, indices 0.020%.
- Financing: 3.0% a year on |w|, charged every calendar day, long and short alike (conservative: index and commodity
  CFDs charge benchmark +/- ~2.5%; FX swaps vary). Gross results reported too.
- Judged period: every day with at least 10 markets active.

## PASS needs all four (net of costs and financing, weekly rebalance)
1. Sharpe (daily, x sqrt(252)) of at least 0.40 over the judged period.
2. Sharpe above 0 in each of the three equal-length thirds of the judged period.
3. Sharpe above the 95th percentile of 500 null portfolios, in each of which every market's signal series is circularly
   shifted by its own random offset of at least 252 days (same exposure and trading, timing broken).
4. Removing the single best market still leaves a Sharpe of at least 0.30.

PASS: propose a demo implementation. FAIL: drop it. No parameter is changed after the result; any other variant run
afterwards is labelled exploratory.

## Reported, not judged
Daily rebalance; 12-month signal only; each sector alone; a long-only volatility-weighted basket; worst and longest
drawdown; the account size needed for every position to be at least the broker's minimum trade.
