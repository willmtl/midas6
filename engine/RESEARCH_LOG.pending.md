
### 2026-12-13: covered calls, pre-earnings drift, P/E-bottom combo (`backend/cc_*_study.py`, `backend/earnings_drift_study.py`)

Covered calls on real Polygon OPRA closes (top 20, 2022-10..2025-12, raw strikes vs raw spot; the dividend-adjusted
Candle close bug had produced every earlier "edge"). Covered minus hold, per cycle: 30d +5/+10/+15/+20% -0.99 /
-0.59 / -0.46 / -0.39pp; weekly -0.29 / -0.13 / -0.06 / -0.02pp. Gates (rich IV -1.20pp, calm + IV spike +0.67pp
t 0.8, call into earnings -0.58 / -0.50 / -0.34pp at ATM/+5/+10%, quiet day after a storm) all fail. Buy back at 50%
profit (`cc_takeprofit_study.py`, daily option closes): +10%/30d win 84% -> 89%, excess unchanged (-0.59 -> -0.60pp);
buy back then resell same expiry -0.71pp; 45d -1.12..-2.31pp; t -2.2..-4.4 everywhere. No covered-call rule beats holding.

Pre-earnings drift, buy t-21 sell t-1 vs SPY, every EODHD calendar report 2015-2026 with a Candle price (78,099
events, 4,870 names incl. delisted, close >= $5, 20d median $vol >= $1M): -0.16% (t 0.9 on monthly means, win 48%);
control window t-41 -> t-21 -0.07%; small / mid / large -0.25 / -0.13 / -0.10%. The top-20 +1.23pp (t 2.9, 315
events) was megacap survivor bias: no drift on the broad universe.

Sector P/E bottom scan rerun with 1,420 delisted names: bottom rel6 +1.2% vs all sector-months +0.9% (hit6 53%), so
~+0.3pp of edge, down from +2.0%. Combo (name in a sector with a bottom in the 6 months before entry): drift +0.72%
t 2.8 (n 3,830) but its own control window is +0.60%: it is sector momentum after a bottom, not an earnings effect;
bottom at entry month +0.09% (n 1,595). Best rule after this batch: none new; hold beats every option overlay tested.
2021+ -3% CAGR Sharpe -0.18 DD -38%. Refuted. SPY 2021+ 11.3% / 0.72.

## 2026-12-16 Open buyback authorization / buyback yield, refuted
`backend/buyback_backtest.py` (live list: `backend/buyback_scan.py`). SEC XBRL frames point-in-time: remaining
authorization (`StockRepurchaseProgramRemainingAuthorizedRepurchaseAmount1`, tagged 2014+ only, ~300-490 filers),
dei shares YoY (split-adjusted via EODHD splits), last-CY buyback cash. Quarter data used 3 months after quarter end,
3m hold, equal weight, excess vs the universe ($300M+ mcap, $5+, incl. 1,396 delisted names matched by name).
Remaining auth / mcap quintiles: non-monotonic, top quintile +0.86%/yr (t 0.48), 2014-17 -4.64% (t -1.10), 2018+
+3.16% (t 1.08). Net share shrink top quintile +1.96%/yr (t 1.51), 2018+ +2.83% (t 1.41). Buyback cash / mcap top
quintile +2.53% (t 1.58): 2010-17 -0.02%, 2018+ +4.91% (t 1.82), works only in the second half. Long-only: top
shrink quintile 14.5% CAGR Sharpe 0.82 vs SPY 14.3% / 0.98 (2009+); top auth quintile 10.6% / 0.52 (2014+). No book
beats SPY on Sharpe. Refuted. Untested: announcement-day event (8-K/press release dates, not in XBRL).
2021+ only (`START=2021 MID=2024`, 23 quarters, ~2,000 names/qtr): tagged authorization vs universe +3.7%/yr (t 1.92).
Remaining auth / mcap quintiles flat (top +3.0% t 1.2, 3rd best +6.6%). Share shrink top +3.5% (t 1.4): 2021-23 +7.9%
(t 2.7), 2024+ -1.0%; top issuers 2021-23 -9.0%, 2024+ +2.5%. Buyback cash top +4.1% (t 1.8): 2021-23 +7.5% (t 2.8),
2024+ +0.6% (t 0.2). The 2022 value/buyback rally only, gone since 2024. Long-only 2021+: shrink 10.0% CAGR Sharpe 0.80,
top auth 8.7% / 0.56, SPY 12.0% / 0.82. Refuted.

## 2026-12-16 Buyback + fundamentals/price combos, 2021+ (lead, defensive)
`backend/buyback_combo.py`, `backend/buyback_combo_check.py`. Bases: shrinking shares (YoY < -2%), top-quintile buyback
cash / mcap, top-quintile remaining authorization; cuts = top/bottom half (within base, per quarter) of FCF yield,
earnings yield, ROA, OCF/assets, leverage, dividend yield, shareholder yield, 12-1 momentum, 6m return, 12m vol, 52w-high
distance, size, FCF-funded. 78 single cuts + 7 two-way cuts, picked on 2021-23, checked 2024+. 0.2%/quarter cost.
SPY 2021+: 12.0% CAGR Sharpe 0.82 DD -23.9 (2024+ Sharpe 0.95).
- shrink + low vol + large: 12.9% / 1.11 / -16.1, 2024+ Sharpe 1.75; same cuts on all stocks 8.6% / 0.77, non-buyers 4.8% / 0.42.
- shrink + large + dividend: 13.7% / 1.15 / -15.3, 2024+ Sharpe 1.48.
- buyback cash top5 + low vol + large: 14.5% / 1.15 / -16.1, 2024+ Sharpe 1.86.
Placebo (random same-size draws from the same cuts on all stocks, 2000x): Sharpe 95th pct 0.88-0.92, p 0.000.
Shrink threshold dose-response: 0% / -1% / -2% / -4% Sharpe 0.85 / 0.93 / 1.11 / 1.16 (low vol + large).
But excess return vs SPY only +0.3..+1.9%/yr (t 0.1-0.5): the Sharpe gain is lower drawdown (2022: -1..-4% vs SPY -8%),
not more return; 2023-25 lag SPY in most years. 23 quarters, Sharpe SE ~0.4. Lead only: a defensive large-cap
buyback book, not alpha. Buyback condition itself adds +4..+6% CAGR over the same style without it.

## 2026-12-16 — Does yesterday's daily range (ADR) predict the next day? Volatility yes, direction no
`engine/experiments/adr_next_day.py`. Range = (H-L)/prev close; ratio = today's range / prior 20d ADR. ETFs pooled
(index + sector, 2009+) and 390 liquid stocks (2015-12+, excess vs universe mean), next-day close-to-close.
- Volatility: ratio rank corr with next |ret| 0.10, next range 0.19 — wide day = wide next day (vol clustering, known).
- Direction, ETFs: rank corr ratio vs next ret +0.02. Wide down day (q5) next +11.2 bps t 3.9, wide up day -13.1 bps
  t -4.3 = 1-day reversal on big days, but era-bound: 2009-19 wide down +1.4 bps t 0.4, 2020-26 +16.8 t 4.1.
- Books (long next day only on signal, no fees): QQQ wide-down Sharpe 1.02 vs B&H 0.85 but in market 12%, CAGR 9.8 vs
  18.1, 2009-19 Sharpe 0.21; SPY 0.86 vs 0.81 (2009-19 -0.02); IWM 0.16 vs 0.50. Narrow-range days 0.16-0.34. Wide-up
  days negative (-0.56..-0.62) on SPY/QQQ = skip-day idea only.
- Stocks: unsigned ratio IC +0.001 t 0.5 (none); signed ratio (x day sign) IC -0.012 t -4.1 both halves = plain
  1-day reversal, not an ADR effect.
Verdict: ADR forecasts tomorrow's size, not tomorrow's direction. Wide-down bounce is 2020+ crash clustering (same as
BB+RSI). No edge.
