# Month seasonality of the S&P 500 / SPY: can the calendar predict a down month? (2026-12-21)

Data: yfinance monthly closes, ^GSPC price 1928+, SPY total return 1993+, ^IRX 3-month T-bill as the cash return.
In-sample (IS) 1950-89, out-of-sample (OOS) 1990+. Month class: up > +1%, down < -1%, neutral otherwise (also swept
0 / 0.5 / 2%). Every table shows P(down), P(< -5%), mean, median, q10/q90, binomial p vs the period base rate.
Base P(down): IS 42%, OOS 36%, SPY 35%.

Scripts / full output:
- `engine/experiments/month_seasonality.py` -> `engine/reports/month_seasonality.txt` (base rates, calendar month,
  streaks, 3-month patterns, momentum quintiles, streak x month, presidential cycle, January barometer, IS rule search)
- `engine/experiments/month_seasonality2.py` -> `engine/reports/month_seasonality2.txt` (which Septembers are bad,
  cycle x month, midterm year, decennial, turn-of-month daily, naive-Bayes score, strategies)
- `engine/experiments/month_seasonality3.py` -> `engine/reports/month_seasonality3.txt` (month x 10-month MA,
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

## Open
- Live check: SPY Nov 2026 close 730.54 vs 10-month MA 727.82 — barely above, so no skip signal now; next flagged
  months are Feb / Jun / Sep 2027 only if SPY closes Jan / May / Aug below its 10-month MA.
- Daily-close version (check MA at the last close of the month vs mid-month) and option overlay (buy puts instead
  of exiting in flagged months) not tested.
- Not tested on other indices (QQQ, IWM, international) as an extra OOS.
