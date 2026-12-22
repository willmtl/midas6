# Month seasonality of the S&P 500 / SPY: can the calendar predict a down month? (2026-12-21)

Data: yfinance monthly closes, ^GSPC price 1928+, SPY total return 1993+, ^IRX 3-month T-bill as the cash return.
In-sample (IS) 1950-89, out-of-sample (OOS) 1990+. Month class: up > +1%, down < -1%, neutral otherwise (also swept
0 / 0.5 / 2%). Every table shows P(down), P(< -5%), mean, median, q10/q90, binomial p vs the period base rate.
Base P(down): IS 42%, OOS 36%, SPY 35%.

Scripts / full output:
- `engine/experiments/month_seasonality.py` -> `engine/reports/month_seasonality.md` (base rates, calendar month,
  streaks, 3-month patterns, momentum quintiles, streak x month, presidential cycle, January barometer, IS rule search)
- `engine/experiments/month_seasonality2.py` -> `engine/reports/month_seasonality2.md` (which Septembers are bad,
  cycle x month, midterm year, decennial, turn-of-month daily, naive-Bayes score, strategies)
- `engine/experiments/month_seasonality3.py` -> `engine/reports/month_seasonality3.md` (month x 10-month MA,
  T-bill strategies, IS-picked month sets judged OOS)
- Run: `deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/<script>.py`

## The user's question: "after 3 up or 3 neutral months, a down month?" — No.

| after | IS P(down) | OOS P(down) | SPY P(down) |
|---|---|---|---|
| 3+ up in a row (T=1%) | 40% (n 43) | 37% (n 65) | 36% (n 70) |
| 4+ up | 17% (n 18) | 44% (n 34) | 47% (n 38) |
| 5+ up | 17% (n 12) | 50% (n 16) | 59% (n 17) |
| 2+ neutral | 21% (n 19) | 23% (n 13) | 40% (n 10) |
| 3+ neutral | 4 cases since 1950, 7 since 1928 | 0 | 0 |

3 up months = base rate (slightly *fewer* downs, and P(< -5%) 4-6% vs 8-11% base). 4-5+ up flips sign IS vs OOS: noise.
Neutral streaks are rare and are followed by *up* months. Threshold sweep (0 / 0.5 / 2%) changes nothing.
Last-3-month patterns: DUN was 87% down IS (n 15) but 44% on SPY: data mining. 3+ up by following calendar month:
cells n 2-8, nothing survives. "Skip after 3+ up" loses 0.7-1.9 pts CAGR in every period.

## What is real

### 1. September is the only weak month on its own
ALL 1928+: Sep P(down) 55% (p 0.005), mean -1.11%, P(< -5%) 17%; IS 57%, OOS 51%. Every other month is near base;
Dec is the strongest (28% down, p 0.01), Nov/Apr strong. Skip Sep (T-bills): CAGR +1.5 IS / +1.2 OOS / +0.9 SPY pts.
"Sep if Aug up" is not better than plain Sep.

### 2. The bad Septembers (and Febs, Junes) are the ones below the 10-month MA  ← main finding
Month return when the index closed the prior month below its 10-month MA:

| month | below MA IS | below MA OOS | above MA IS | above MA OOS |
|---|---|---|---|---|
| Feb | 73% down, mean -1.18 (n 11) | 75%, -3.01, P<-5% 25% (n 8) | 41%, +0.30 | 34%, +0.88 |
| Jun | 64%, -0.73 (n 11) | 75%, -3.49, P<-5% 50% (n 8) | 45%, +0.64 | 31%, +1.09 |
| Sep | 70%, -2.42, P<-5% 30% (n 10) | 70%, -3.66, P<-5% 60% (n 10) | 53%, +0.08 | 44%, +0.38 |
| Oct | 27%, +3.03 (n 15) | 27%, +3.19 (n 11) | 56%, -1.20 | 42%, +0.64 |
| Apr | 31%, +0.99 (n 16) | 22%, +5.64 (n 9) | 33% | 29% |
| all months | 48%, +0.34, P<-5% 14% | 41%, +0.64, P<-5% 22% | 40%, +0.88 | 35%, +0.84 |

Above the MA, September is a normal month (OOS mean +0.38%). Below it, Feb / Jun / Sep are down ~70-75% in both
halves, while Oct / Apr rebound (27% / 22-31% down). Below-MA ranking IS: Feb 73, Sep 70, Jun 64, May 62 ... Oct 27;
OOS: Feb 75, Jun 75, Sep 70 ... May 11. May is the one IS top-4 month that fails OOS.

Worst 12 Septembers since 1928: 10 of 12 were below the 10-month MA at the end of August (1931 -29.9%, 1974, 2002,
2008, 2022 ...).

Strategy, month set picked from the IS ranking only (skip = T-bills):

| rule | IS 1960-89 | OOS 1990+ (^GSPC price) | SPY TR 1993+ |
|---|---|---|---|
| buy & hold | 6.11% / DD -46% | 8.80% / -53% | 10.67% / -51% |
| skip Sep | 7.63% / -41% | 9.96% / -49% | 11.55% / -47% |
| skip Sep only if below MA | 6.97% / -41% | 10.03% / -48% | 11.83% / -46% |
| **skip Feb/Jun/Sep if below MA** (in market 92-94%) | 7.90% / -38% | **11.76% / -33%** | **13.52% / -32%** |
| skip every month below MA (trend filter) | 7.62% / -24% | 8.07% / -22% | 9.87% / -22% |
| below MA, but hold Apr/Oct/Nov | 8.53% / -31% | 10.75% / -23% | 13.00% / -22% |

Tails: skipped months average -3.3 / -3.4% OOS; worst-5-month average barely changes (-12.9 -> -12.1/-12.5%) — it
dodges the medium-bad months in downtrends, not the single crash months. By decade vs buy & hold (SPY TR, cumulative
pts): 1990s -10, 2000s +106, 2010s -29, 2020s +51. It loses in the bull-market decade (2010s) and wins in bear decades.
Risk: OOS n is 26 skipped months (8 + 8 + 10); three months were picked from 12 in IS. Consistent across IS, OOS and
SPY, but small.

"Below MA, but hold Apr/Oct/Nov" keeps the trend filter's -22% drawdown and adds 2.7-3.1 pts CAGR OOS / SPY over the
plain trend filter (beats buy & hold on SPY with half the drawdown).

### 3. Presidential cycle: year-3 Nov-Apr is strong; year-2 (midterm) May-Oct has fat left tails
yr3 Nov-Apr P(down) 22% IS / 24% OOS / 23% SPY, mean +2.1-2.7%, P(< -5%) 0-2%. Midterm-year Nov -> pre-election Apr:
18% IS / 27% OOS. yr3 April: 10% IS, 0% OOS down (n 10 / 9). yr2 May-Oct: P(< -5%) 22% IS / 18% OOS / 21% ALL, but
mean ~0 and P(down) only 45-47%; skipping it adds 0.4 pts OOS, not a clean edge. yr2 June 70% / 60% down (n 10 each).
Cycle x month grid: 48 cells, 3 agree across halves (~2-3 expected by chance per side), so treat cells as anecdotes.

## Refuted / no edge
- January barometer: Jan down -> Feb-Dec 53% down IS, 41% OOS (base 36%), p 0.23 OOS: faded.
- Momentum quintiles (cum 3/6/12 months, # up months in 12, 6-month vol): only the tails move — weakest quintile
  has P(< -5%) 22-25% vs 2-8% elsewhere, P(down) barely changes. That is the volatility regime, which the 10m MA
  already captures.
- Decennial cycle (year's last digit): years ending 5 strongest both halves (mean +1.0-1.8%, P(< -5%) 2-4%); every
  other digit flips IS vs OOS.
- Turn-of-month (last day + first 3 trading days): IS 90% of all log return came from those 4 days; OOS 1990+ only
  39% (+7.4 bp vs +3.1 bp other days). Decayed after publication; first trading day still +19 bp OOS.
- Naive-Bayes down-month score (month, cycle, half, previous class, cum12<0, above MA, vol quintile), fitted IS:
  AUC IS 0.63, OOS 0.54. Calendar-only 0.61 / 0.54. Top decile OOS 38% down vs 36% base. Mixing everything is
  worse than the one interaction above.
- IS rule search over (calendar month x streak class x N), n >= 10, P(down) >= 60%: 4 pass of ~169 (chance ~8);
  only "Sep after an up month" stays > 55% OOS (62% / 56%), which is the September effect again.

## Appendix: every other result (full tables in `engine/reports/month_seasonality{,2,3}.md`)
- Base P(down): IS 1950-89 42% (P<-5% 8%), OOS 1990+ 36% (10%), ALL 1928+ 40% (11%), SPY 1993+ 35% (9%).
- Calendar month P(down) ALL 1928+: Jan 37, Feb 48, Mar 39, Apr 34, May 39, Jun 43, Jul 39, Aug 41, Sep 55 (p 0.005),
  Oct 41, Nov 38, Dec 28 (p 0.010). Strongest months both halves: Dec (28% / 28%), Nov (35 / 27), Apr (32 / 27).
  Aug OOS has the fattest tail after Sep (P<-5% 16%). "Sell in May" is IS only: May 50% down IS, 24% OOS, 29% SPY.
- Streaks: 1-3+ up never raises P(down) (ALL 3+ up 35%, 6+ up 25%). Down streaks: ALL 2+ down 48% (p 0.10),
  4+ down 50% with P<-5% 36% (n 14) — downtrends fatten tails, no direction edge. Threshold sweep T = 0 / 0.5 / 1 /
  2%: 3+ up P(down) 31-40% at every T; 3+ neutral only exists at T = 2% (41% IS / 36% OOS, n 27 / 28) = base.
- 3+ up x next calendar month (n 2-8 per cell): no cell holds both halves; May after 3+U mean -0.9% ALL (n 8), Oct
  after 3+U 75% down OOS / SPY (n 4) — anecdotes.
- Last-3-month U/N/D patterns: DUN 87% down IS (n 15), 74% ALL (n 34), but SPY 44% (n 9) and OOS n < 15: fails.
  UNN 23% down ALL (n 26). Nothing else differs from base by > 10 pts in both halves.
- Septembers split by features known end of Aug (P(down) IS / OOS, mean OOS): Aug up 59 / 52%, -0.79; Aug down
  56 / 50%, -0.61; cum12 < 0 58 / 86% (n 12 / 7), -5.97; cum12 >= 0 57 / 43%, +0.52; midterm yr2 50 / 60%, -1.23;
  not yr2 60 / 48%; cum6 > 10% 45 / 64%. Below/above the 10m MA is the cleanest split (section 2).
- Cycle x month cells passing both halves: yr2 Jun 70 / 60% down (mean -2.2 / -1.9%), yr3 Apr 10 / 0%, yr3 Sep
  60 / 67%. yr2 May-Oct with cum12 < 0: 52 / 60% down, P<-5% 24 / 40%; with cum12 >= 0: 37 / 42%.
- Decennial: year ending 0 OOS 51% down; 8 IS 29% vs OOS 42% with P<-5% 22%: flips.
- Day-of-month mean bp IS | OOS: day1 +8.8 | +19.2, day2 +16.5 | +7.9, day3 +16.9 | +3.4, last day +16.5 | -1.2,
  back-4 +4.6 | +15.3, back-2 +4.5 | +12.0. Only day 1 holds OOS.
- Naive-Bayes single-feature AUC IS / OOS: month 0.60 / 0.56, cycle 0.57 / 0.49, half 0.56 / 0.53, prev class
  0.53 / 0.49, cum12<0 0.51 / 0.52, above MA 0.54 / 0.53, vol quintile 0.54 / 0.49.
- Round 1-2 strategies (cash 0%, ^GSPC price; CAGR / maxDD IS | OOS): buy & hold 7.68 / -46 | 8.80 / -53; skip
  Sep 8.36 / -41 | 9.70 / -49; skip May-Oct 6.71 / -30 | 6.10 / -32; skip after 3+ up 6.94 / -46 | 7.26 / -50; skip
  after 3+ neutral 7.40 | 8.80 (never fires OOS); skip cum12 < 0 6.19 / -30 | 8.35 / -20; skip Sep if Aug up 7.86 |
  9.35; skip yr2 May-Oct 7.55 / -30 | 9.15 / -53; skip Sep + yr2 May-Oct 8.07 / -32 | 9.64 / -49; skip Sep or below
  MA 6.75 / -25 | 7.16 / -23; skip May-Oct if below MA 8.01 / -30 | 9.04 / -32; skip NB top 20% 8.66 / -30 | 8.17
  / -44 (fails OOS). SPY TR 1993+ (cash 0%): buy & hold 10.62 / -51, skip Sep 11.27, skip May-Oct 6.59, skip after
  3+ up 8.74, skip cum12 < 0 10.84 / -19.
- With T-bill cash: skip May-Oct if below MA 7.72 / -30 IS, 9.34 / -32 OOS, 11.14 / -30 SPY; skip Sep and below MA
  8.28 / -22 IS, 8.00 / -22 OOS, 9.60 / -22 SPY.
- Data caveat: ^GSPC is price only (no dividends, ~2-4%/yr less than total return); SPY rows are total return.

## Is it tradable? (round 4, `engine/experiments/month_seasonality4.py` -> `engine/reports/month_seasonality4.md`)

Rule: at each month-end close, if the index is below its 10-month MA and the next month is Feb, Jun or Sep, hold
T-bills (SGOV/BIL) for that month, else hold the index. 1.3-1.4 switches a year, in the market 94%.

Execution and costs (excess CAGR vs buy & hold):

| variant | ^GSPC OOS 1990+ | SPY TR 1993+ |
|---|---|---|
| signal and trade at month-end close, 0 bp | +2.97 pts (DD -33% vs -53%) | +2.85 pts (DD -32% vs -51%) |
| same, 5 bp per switch | +2.89 | +2.77 |
| same, 25 bp per switch | +2.58 | +2.46 |
| signal from the day-before close, trade at the last close | +2.92 (5 bp) | +3.00 (5 bp) |
| signal at close, trade next morning's open (SPY) | - | +2.74 (0 bp), +2.35 (25 bp), DD -30% |

MA length (5 bp, excess IS / OOS / SPY): 6m +1.9 / +2.1 / +2.4; 8m +1.6 / +2.8 / +3.0; 9m +1.6 / +2.9 / +3.2;
10m +1.6 / +2.9 / +2.8; 11m +1.5 / +2.7 / +2.7; 12m +1.3 / +2.8 / +2.7; 14m +1.3 / +2.9 / +3.2. Not tuned to 10.

All 220 three-month sets ("skip the set when below MA"): IS vs OOS excess rank correlation +0.54 (month ranking
persists); median set OOS -0.27 pts and only 42% of sets beat buy & hold OOS, so being out in random downtrend
months does not help: the months matter. Feb/Jun/Sep: IS rank 5/220, OOS rank 1/220. IS top-10 sets: OOS mean
+1.27 pts, 9 of 10 positive (2/5/9 +1.23, 5/6/9 +1.36, 5/9/11 -0.02, 5/8/9 +0.64, 2/6/9 +2.89, 5/7/9 +0.22, 2/5/6
+0.93, 2/9/11 +1.51, 2/8/9 +2.18, 2/7/9 +1.76). IS bottom-10 sets: OOS mean -1.44 pts. September is in 9 of the
top 10.

Markets never used to pick the months (own 10m MA, 5 bp): every one beats buy & hold with a smaller drawdown.

| market | B&H CAGR / DD | rule | excess | skipped months: n, down, mean |
|---|---|---|---|---|
| ^IXIC 1971+ | 10.27% / -75% | 12.78% / -59% | +2.51 | 41, 63%, -2.36% |
| QQQ 2000+ | 8.40% / -81% | 12.89% / -60% | +4.49 | 23, 65%, -4.04% |
| IWM 2001+ | 8.39% / -52% | 9.57% / -45% | +1.18 | 21, 48%, -1.01% |
| EFA 2002+ | 7.25% / -57% | 9.55% / -40% | +2.30 | 22, 64%, -2.12% |
| EWJ 1997+ | 3.69% / -58% | 4.82% / -48% | +1.13 | 36, 47%, -0.69% |
| EWG 1997+ | 5.89% / -64% | 9.45% / -48% | +3.56 | 30, 63%, -2.80% |
| ^FTSE 1984+ | 5.39% / -49% | 7.07% / -33% | +1.68 | 40, 55%, -1.37% |
| ^N225 1965+ | 6.39% / -81% | 7.63% / -62% | +1.24 | 67, 52%, -0.66% |
| ^GDAXI 1988+ | 8.19% / -68% | 12.44% / -33% | +4.25 | 31, 71%, -4.21% |

Plain trend filter (out every below-MA month) on the same markets: smaller DD (-27..-44%) but CAGR at or below buy &
hold on most; the Feb/Jun/Sep version keeps the return.

Every SPY month the rule sat out (1993+, n 23, 78% down, mean -3.27%, median -2.55%): 1994-06 -2.3, 1998-09 +6.4,
2001-02 -9.5, 2001-06 -2.4, 2001-09 -8.2, 2002-02 -1.8, 2002-06 -7.4, 2002-09 -10.5, 2003-02 -1.3, 2004-09 +1.0,
2008-02 -2.6, 2008-06 -8.4, 2008-09 -9.4, 2009-02 -10.7, 2009-06 -0.1, 2010-09 +9.0, 2011-09 -6.9, 2015-09 -2.6,
2016-02 -0.1, 2019-02 +3.2, 2019-06 +7.0, 2022-06 -8.2, 2022-09 -9.2.

Verdict: tradable as a low-turnover overlay (one or two switches a year, SPY <-> SGOV/BIL at the close, costs < 0.1
pt/yr). Caveats: the 23 skipped months come from about 5 bear markets (2001-03, 2008-09, 2011, 2015-16, 2022), so the
effective sample is small; it loses in V-shaped recoveries (1998-09, 2010-09, 2019-02/06, -29 pts cumulative in the
2010s); in a taxable account each exit realises gains (use an IRA or a tax-free swap such as a futures/put hedge).
Expect about +1.5-3 pts a year and a much smaller drawdown over a full cycle, nothing in bull-only years.

## Mixing it with the live stack (round 5, `engine/experiments/month_seasonality5.py` -> `engine/reports/month_seasonality5.md`)

Stack = `A+3D take 4x, wait` daily equity 2020-03 to 2026-12 (`engine/.cache/stack_equity.csv` from
`swing_wheel/stack_equity_dump.py`). Only 3 months were flagged in that window (QQQ signal: 2022-02, 2022-06,
2022-09; SPY signal: the last two).

- The stack makes money in the flagged months: +5.3% / -0.9% / +5.7% while QQQ fell -4.5% / -8.9% / -10.5%. It sells
  puts into the fall, the same reason the moving-average put gate was refuted.
- Moving the stack to T-bills in flagged months lowers it: 42.76% / Sharpe 2.30 vs 44.90% / 2.36. Half stack + half
  T-bills: 43.85% / 2.34. maxDD -11.0% either way.
- As a 20% sleeve beside the stack, the rule beats buy-and-hold of the same index: SPY 39.57% vs 38.82%, QQQ 40.93% /
  2.26 vs 39.93% / 2.20. At 40% QQQ: 36.78% / 1.98 vs 34.82% / 1.87. But 20% T-bills gives the best Sharpe (35.62% /
  2.41 / maxDD -8.8%). Any equity sleeve dilutes the stack (daily correlation +0.41 to +0.43).

Verdict: never gate the stack with it. Apply it only to plain index exposure held outside the stack (index sleeve,
retirement account, parked cash in SPY/QQQ): there it adds about 1-3 pts a year. 3 flagged months cannot validate
anything on the stack itself; the evidence for the rule is still rounds 3-4.

## Open
- Live check: SPY Nov 2026 close 730.54 vs 10-month MA 727.82 — barely above, so no skip signal now; next flagged
  months are Feb / Jun / Sep 2027 only if SPY closes Jan / May / Aug below its 10-month MA.
- Daily-close version (check MA at the last close of the month vs mid-month) and option overlay (buy puts instead
  of exiting in flagged months) not tested.
- Not tested on other indices (QQQ, IWM, international) as an extra OOS.
