# New ideas 46-50 and 52: crypto (2026-12-26)

Script: `engine/experiments/ideas100b/n46_52_crypto.py` (harness `mixh.py` + `xh.py`, IBIT options via `ideas100/puts.py` on chain_1550).
Raw output: `ideas100b_46_52_crypto.txt`.
Baseline = MAIN (unlevered idle-capital-to-stack mix): 67.3% / 2.97 / -12.5%, IS 2020-23 77.4 / 3.10, OOS 2024+ 55.3 / 2.80,
ex best 10 days 55.0 / 2.71. Gates scale the two BTC sleeve legs (`btc sleeve gated`, `btc sleeve`) by a signal known the day
before; freed capital earns bills. Timing check: sleeve per-$1 return correlates 0.990 with BTC close-to-close on the session date.

| # | idea | verdict | key numbers (full CAGR / Sharpe / DD; OOS; ex best 10 days) |
|---|---|---|---|
| 46 | Binance new-listing count as a froth gate | REFUTED | 15 hot months (above trailing 36-month 90th pct). 2019-23 hot months were bullish (BTC 30d median +18.5% vs +3.3%), 2024+ n = 2 (-8.8%). Sleeve off next month: main 60.9 / 2.87, OOS 56.5 / 2.86, ex top 10 days 49.2; refit 54.9 / 3.00. 3-month variant: 61.3 / 2.89, OOS 56.4, ex top 10 days 49.5. 2 variants |
| 47 | IBIT 0.20-delta weekly covered call on the BTC sleeve | POSITIVE (lead, OOS-only, n = 30; paper-trade first) | 30 calls on sleeve-held Fridays 2024-11..2026-12, hit 97%, per call median +48 bp, worst -55 bp, sum +17.5% per $1. Main 68.7 / 3.02 / -12.5, OOS 58.2 / 2.92, ex top 10 days 56.3 / 2.76 (vs 67.3 / 2.97, 55.3 / 2.80, 55.0 / 2.71). Leg alone OOS 13.3 / 0.77 -> 19.0 / 1.04. Positive in rally months too |
| 48 | IBIT creation/redemption (shares outstanding) flow | BLOCKED | needs IBIT daily shares-outstanding history: iShares fund xls (`ishares.com/us/products/333011/...ajax?fileType=xls&dataType=fund`) returns HTML to scripted requests; alternative Farside daily ETF flows (farside.co.uk/bitcoin-etf-flow-all-data, Cloudflare-blocked) |
| 49 | hour-of-day execution of sleeve entries/exits | REFUTED | entries (IS n 12, OOS 14): best IS offset -14h IS median +441 bp hit 100%, OOS +7.6 bp hit 55%. Exits (IS 13, OOS 17): best IS +20h IS +96 bp, OOS +12.6 bp, mean -125 bp; size-weighted OOS saving -84 bp/yr. IS pick does not carry |
| 50 | miner basket (MARA/RIOT/CLSK) 5d return minus BTC | REFUTED | BTC next 5 sessions by IS tercile: IS medians 148 / 33 / 179 bp, OOS 69 / -43 / 97 bp. Sleeve off in IS-worst tercile T2: main 65.8 / 2.93 / -13.2, OOS 53.4 / 2.73, ex top 10 days 53.6; refit 65.1 / 2.95, OOS 52.9. 1 gate |
| 52 | BTC on US CPI days | REFUTED (as a sleeve gate) | 68 CPI days: realized / DVOL-implied daily move median 0.69 IS, 0.67 OOS vs 0.41 / 0.48 on other days (CPI days move ~1.5x normal relative to implied; share > 1: 27-29% vs 16-22%). Sleeve on CPI sessions: IS n 10 sum +10.6%, OOS n 10 sum -0.9%. Pause on CPI: main 66.1 / 2.94 / -13.0, OOS 54.4 / 2.76, ex top 10 days 53.9 |

## 47 details and caveats

- Mechanics: each Friday the leg is held (pos > 0), sell the IBIT call nearest 0.20 delta (Black-Scholes IV from the
  15:50 mid, chain_1550), expiry nearest 7 days within 5-9 days, at the bid. If the sleeve goes flat before expiry, buy back
  at the 15:50 ask that day (no quote: intrinsic + half the credit); else settle at intrinsic on the IBIT close. P&L =
  pos x (bid - buyback) / spot, booked on the close-out day. 166 Fridays with a usable call: median delta 0.19,
  strike/spot 1.056, credit 49 bp, IV 41%. 20 of 30 calls were bought back early (the sleeve exits fast), which keeps
  losses small: the sleeve tends to exit after drops, when the calls are cheap.
- Per month: 11 months with calls; rally months (IBIT > +10%) n 3 sum +7.3%, other months n 8 sum +10.2%; no losing month.
- Caveats: (1) OOS only (IBIT options listed 2024-11), 30 trades; (2) P&L is booked at close-out, not marked to market
  daily, so the leg path is smoother than reality (Sharpe flattered a bit, DD unchanged at portfolio level);
  (3) covers BTC exposure with IBIT calls (basis: BTC trades 24/7, IBIT does not; weekend gaps not hedged);
  (4) cap on upside is real: a sustained rally while the sleeve holds would cost up to (move - 5.6%) per week.
  Next step: IBKR paper trade alongside the sleeve; re-test monthly as n grows.

## Method notes

- 46: monthly count of Binance announcements with "Will List" in the title (298 since 2017), hot = above trailing
  36-month 90th pct of prior months, acted on from the next month (sleeve 0 for 1 or 3 months).
- 49: crypto1h BTC open prices, offsets -23h..+23h from the modeled fill (UTC close of t-1); saving = log(P_model / P_offset)
  for entries, reverse for exits; offset picked in IS (2020-10..2023), read OOS.
- 50: basket = equal-weight MARA/RIOT/CLSK adj close 5-session return minus BTC 5-day (crypto1h at the US close hour),
  IS tercile cut-offs -4.1% / +5.5%.
- 52: CPI dates from the econ events cache; implied daily move = DVOL(prior UTC day) / sqrt(365); realized = |BTC UTC-day
  return|. Gate pauses the sleeve on CPI sessions (dates are scheduled in advance, no lag needed).
- Variants tried: 46 two, 47 one (no tuning: 0.20 delta, 5-9 days fixed in advance), 49 IS-picked offset, 50 one, 52 one.
