# Bull call spread: every technique, sleeve next to the stack, Sharpe-3 goal; Reddit 10-delta bull put (2026-12-22)

Scripts: `engine/experiments/bull_call/bull_call_all.py` (grid), `bull_call_sleeve.py` (sleeve + blend with the stack),
`bull_put_reddit.py` + `bull_put_paths.py` (Reddit r/options 1kw98a4, title only: the post text could not be fetched).
QQQ + SPY, 2020-03..2026-12, 15:50 NBBO quotes. Trades go back to back, one open at a time. Long legs fill at the ask and short legs at the bid.

## Bull call grid
- 9,408 variants: 7 delta pairs x 7/14/30 DTE x 7 exits (hold, tp50, tp100, w80, sl50, tp50+sl50, half time) x ~33 gates
  (trend, RSI, dips, RV, IV rank, IV vs RV, ATM IV skew, VIX term, MACD, Bollinger, weekly HA, earnings window, combos).
- 8,634 variants have n>=20. 4,230 of them have mean>0. Only 163 (1.9%) pass all of IS>0, OOS>0, trimmed mean>0 and excess>0. That is about the chance rate.
- Excess = return on debit minus the P&L of the entry net delta held in shares. Ungated hold excess is negative in every pair x DTE on both tickers (-0.03..-0.17).
  A bull call is leveraged beta minus the spread cost. Positive ungated means (QQQ 0.30/0.10 30d +0.31) come from beta.
- Stops and time exits (sl50, tp50+sl50, half time) are mostly negative. 0.70/0.50 is the worst pair. The worst trade is -100% in almost every row. Top-5 share is 0.2-0.77.
- Rows that hold up on both tickers (placebo p<=0.005): ATM put IV > call IV, 0.50/0.15 14d hold (QQQ +0.159, IS +0.153, OOS +0.167;
  SPY +0.200). ATM call IV > put IV 0.60/0.40 14d also passes, so the IV-skew sign does not matter. That points to beta timing, not skew.
  VIX backwardation 0.50/0.15 7d (QQQ +0.382 n35, SPY +0.338). Best single row: SPY 0.30/0.10 14d tp50 | EMA50 down
  +0.298 t2.94, but QQQ on the same rule is -0.047.

## Sleeve next to the stack (goal: Sharpe 3)
Base: live stack 'A+3D take 4x, wait' + pullback10 swing sleeve = 48.00% CAGR / Sharpe 2.46 / DD -10.98 (OOS Sharpe 2.28).
Sleeve = f of sleeve equity per trade, marked to market daily at mid. Blend = (1-w) base + w sleeve.
- Ungated 0.50/0.25 7d: the sleeve alone loses money (QQQ f10% -11% CAGR, f25% -68%). Every blend lowers Sharpe.
- Best gated sleeves on their own: Sharpe 0.6-1.1. Correlation to the base is +0.2..+0.35.
- Best blend: SPY 0.30/0.10 14d tp50 | EMA50 down, f10% w10% = 47.87 / **2.55** / -9.92 (OOS 2.46). That is +0.09 Sharpe,
  from the row that fails on QQQ. The next best are 2.46 (no better than base).
- Sharpe 3 cannot be reached with bull calls. Two-asset maximum Sharpe = sqrt((S1²+S2²-2ρS1S2)/(1-ρ²)).
  With S1 2.46, S2 1.04 and ρ 0.22 that is ~2.5. Even at ρ 0 it is 2.67. Sharpe 3 in this repo still needs the shell short book
  (docs/swing_research.md, Guarded Stack + Shells 3.11 / OOS 3.00). Bull calls add nothing on top of it.

## Reddit: 30-45 DTE bull put, short ~0.10 delta
Return = P&L / max risk (width - credit). Pairs (short/long delta) 0.10/0.05, 0.10/0.03, 0.16/0.08, 0.20/0.10, with 30/45 DTE.
- Win rate matches the title: 96-97% of all entry days win (0.10 short).
  The edge is small: mean +2.1..+2.5% of risk per trade (QQQ 0.10/0.05 45d hold, IS +2.8%, OOS +2.1%).
  2.2% of trades lose >=50% of risk. The worst trade is -100%.
- Back-to-back 45d hold from the first day: 54 trades, 100% win, +5.0% per trade. That is one lucky path. Every start day inside
  30 sessions lands on the same monthly expiries. On 30d hold every path hits a -100% trade.
- tp50 (the usual tastytrade exit) is worse than hold in every row, because the big losses stay and the wins get cut.
  tp50+21dte is about flat on 30d and +0.6..+1.6% per trade on 45d. sl2x helps little.
- Excess over delta-equivalent shares is about +2% of risk per trade on 45d hold. This is the same short-put premium the live wheel already
  sells (0.20-delta puts), here with defined risk. It is not a new uncorrelated source. Not added to the stack.
- Grid: 2,761 variants n>=20, 817 pass IS/OOS/trim/excess. That count is high because the ungated short-put premium is positive.
  Gated rows that beat the placebo on both tickers: RV high 0.16/0.08 45d hold (QQQ +0.092 p 0.000, SPY +0.085, IS +0.096,
  OOS +0.073) and ATM put IV > call IV 0.10/0.05 45d hold (QQQ +0.051 p 0.02, SPY +0.039). Both are more premium when IV is rich.
  That is the known wheel IV result.

Verdict: the bull call is not profitable beyond beta, and no bull call sleeve gets the stack to Sharpe 3 (best 2.55).
The Reddit bull put's 90% win rate is real, but the edge is small (+2% of risk per trade), the tail is -100%, and it duplicates the wheel.

## Sharpe-3 follow-up: on Guarded Stack + Shells, gate portfolio, hindsight bound (`bull_call_shells.py`)
- Guarded Stack + Shells rebuilt here (60% stack + pullback10, cut to half after QQQ 5d vol > 40%, 40% shells at 20% fee): 40.33 / 2.80 / -10.12, OOS 2.69.
  docs/swing_research.md had 3.11 on an older data end; the same code on this cache gives 2.80.
- The 9 cross-ticker sleeves (f 10%) at w 5/10/20%: best is SPY 0.30/0.10 14d tp50 EMA50-down. On Guarded that reaches 2.87 (OOS 2.84-2.90), and on stack + sleeve 2.55.
  An equal-weight portfolio of all 9 sleeves (Sharpe 1.13, corr +0.28) gives 2.81-2.82 on Guarded and 2.81 on stack + sleeve at w 10%, with full-period CAGR down from 48.0 to 39.6.
- Upper bound: the in-sample tangency mix (any weights, shorts allowed, full hindsight) of base + 9 sleeves gives **2.62** on stack + sleeve and **2.94** on Guarded Stack + Shells,
  with the base taking ~90% of the weight. No weighting of these bull call sleeves reaches Sharpe 3, even with look-ahead.

## All 163 passing variants, re-tuned base, IS-fit / OOS-scored weights (`bull_call_tune.py`)
- 163 sleeves (f 10%; f only rescales a sleeve, so the weight fit covers any f): sleeve Sharpe median 0.54, max 1.04.
- Base re-tuned over shell weight 30/40/50/60% x guard (QQQ 5d vol > 35/40/50%, none). The best base is shells 30% + guard 35-40%: Sharpe 2.90 (IS 3.08, OOS 2.65) with no bull call.
- Long-only max-Sharpe weights fit on IS 2020-23 put 15-40% into 11-16 sleeves. They lift IS to 3.07-3.25 but **lower OOS in all 16 bases** (e.g. 2.65 -> 2.43, 2.70 -> 2.36, 2.54 -> 1.96).
  The sleeves fit IS noise.
- Hindsight full-sample fit (picking among 163 series with look-ahead) peaks at 3.00 on shells 30% + guard 35/40%. The base alone is 2.90 there, so the +0.10 is selection bias, not something to trade.
- Verdict: no bull call configuration reaches Sharpe 3 out of sample. The best tradeable number is the re-tuned base without bull call (2.90 full, 2.65 OOS).

## Single stocks: AAPL, MSFT, NVDA (`TK=AAPL,MSFT,NVDA END=2025-12-31`, 15:50 chains from rotation-3f5-1d5a, 2020-03 to 2025-12)
- Grid: 14,553 variants. 1,923 of the 13,201 with n >= 20 pass IS/OOS/trim/excess (14.6%, vs 1.9% on QQQ/SPY).
  NVDA beats delta-matched shares even ungated (e.g. 0.30/0.10 14d hold +0.33 per trade). AAPL is mixed and MSFT is mostly negative.
- Caveat: the three tickers are hindsight picks (NVDA rose ~20x over 2020-25). This is survivorship, not an ex-ante rule. A real test needs a universe fixed in 2020 and its 15:50 chains (ThetaData terminal down).
- Sleeves (f 10%) on the best base (shells 30%, guard vol>35%; base 2.90, IS 3.08, OOS 2024-25 2.65):

| sleeve set | IS-fit mix full / IS / OOS | equal weight w10% full / IS / OOS | hindsight fit |
|---|---|---|---|
| top 150 passing (filter uses OOS > 0) | 3.18 / 3.62 / 2.56 | **3.01** / 3.22 / 2.72 | 3.26 |
| top 150 by IS mean only | 3.15 / 3.63 / 2.45 | **3.00** / 3.25 / 2.64 | 3.27 |
| all 441 ungated rows (no selection) | 2.97 / 3.19 / 2.66 | 2.66 / 2.81 / 2.45 | 3.01 |

- A full-period Sharpe of 3.0 is reachable only when the sleeves are picked with knowledge of results: either the OOS > 0 filter (OOS +0.07 over the base) or IS selection on hindsight tickers. With IS-only selection, OOS is 2.64 vs 2.65 for the base, and the 3.00 comes entirely from 2020-23.
  With no selection, sleeves cost Sharpe at every weight.
- Verdict unchanged: no bull call variant lifts out-of-sample Sharpe to 3. The best honest number is still the base without bull call (2.90 / OOS 2.65).

## Ex-ante universe: 10 largest US market caps at 2019-12-31 (AAPL MSFT GOOGL AMZN META BRK.B JPM V JNJ WMT)
16:15 EOD chains, because 15:50 is not cached and ThetaData was busy with another session's fetch. 2020-03 to 2025-12, OOS 2024-25.
- Grid: 48,084 variants. 2,138 of the 40,997 with n >= 20 pass (5.2%). Ungated excess over delta-equivalent shares is negative in most ticker/pair/DTE cells.
- Sleeves on the best base (base 2.90, IS 3.08, OOS 2.65):

| sleeve set | IS-fit mix full / IS / OOS | equal weight full / IS / OOS | hindsight fit |
|---|---|---|---|
| top 150 by IS mean only | 3.25 / 4.21 / **1.94** | w10% 2.99 / 3.27 / **2.59**; w20% 3.02 / 3.39 / 2.49 | 3.54 |
| all 1,470 ungated rows (sleeve Sharpe median -0.12) | degenerate (1,470 series > IS days) | w10% 2.64 / 2.75 / 2.50 | 3.03 |

- With a universe fixed in advance, IS-selected sleeves raise IS and lower OOS: weight fit 2.65 -> 1.94, equal weight 2.65 -> 2.59/2.49. The full-period ~3.0 is all 2020-23 selection.
- Correction: 15:50 is slightly better than 16:15 for bull calls. On AAPL/MSFT, which have both, the ungated per-trade median is +0.02 higher and the pass share is +1 pt (AAPL 13.3% vs 12.4%, MSFT 1.4% vs 1.0%). So the 16:15 result is a lower bound. 15:50 chains for the other 8 tickers are being fetched to rerun it.
- Verdict: bull call does not reach Sharpe 3 out of sample on index ETFs, on hindsight stocks, or on an ex-ante stock universe.
- Top-5 subset (AAPL MSFT GOOGL AMZN META, the 2019 top-5) at 16:15, the baseline for the 15:50 rerun: 1,619 of 21,602 variants pass (7.5%).
  - IS-selected 150: fitted mix OOS 2.09 (IS 3.84). Equal weight w10% 2.98 / IS 3.26 / OOS 2.58.
  - Unselected 735: fitted OOS 2.59. Equal weight w10% 2.59 / OOS 2.43.
  - Base OOS is 2.65.

## Top-5 rerun at 15:50 (`QUOTE=15:50 TK=AAPL,MSFT,GOOGL,AMZN,META END=2025-12-31`)
15:50 chains: AAPL/MSFT from rotation-3f5-1d5a, GOOGL/AMZN/META 2020-23 fetched here, META 2024-25 from rotation-u8n-66c7 (2023 file identical to ours apart from row order). All year files checked: no dates outside their year.
- Grid: 1,804 of 21,771 variants with n >= 20 pass (8.3%, vs 7.5% at 16:15). Same shape as EOD: hold passes most (20%), tp50+sl50 least (0.4%); OTM 30d pairs pass most (0.50/0.15 30d 22%), deep ITM short-dated least.
- Sleeves on the best base (at 15:50 the base is 2.89, IS 3.08, OOS 2.64):

| sleeve set | IS-fit mix full / IS / OOS | equal weight w10% full / IS / OOS | hindsight fit |
|---|---|---|---|
| top 150 by IS mean (15:50) | 2.97 / 3.79 / **1.81** | 2.98 / 3.27 / **2.57** | 3.22 |
| top 150 by IS mean (16:15) | - / 3.84 / 2.09 | 2.98 / 3.26 / 2.58 | - |
| all 735 ungated rows (15:50) | 2.93 / 3.17 / **2.59** | 2.62 / 2.76 / 2.42 | 2.98 |
| all 735 ungated rows (16:15) | - / - / 2.59 | 2.59 / - / 2.43 | - |

- 15:50 quotes raise the pass share but not out-of-sample Sharpe: IS-selected sleeves score 1.81 fitted (2.09 at 16:15) and 2.57 equal weight, both below the base's 2.64. Without selection, the fit puts 95% on the base and still loses (2.59). Equal weight w20%/w30% falls to 2.44/2.24 (IS-selected) and 2.12/1.78 (all).
- Verdict, final: no honest bull call sleeve reaches Sharpe 3, and none beats the base out of sample, whether on index ETFs, hindsight stocks, the ex-ante top-10 or the top-5, at 16:15 or 15:50. The 3.0 full-period numbers all come from choosing sleeves with 2020-23 results.

## Top-10 rerun at 15:50 (`QUOTE=15:50 TK=AAPL,MSFT,GOOGL,AMZN,META,BRK.B,JPM,V,JNJ,WMT END=2025-12-31`)
BRK.B/JPM/V/JNJ/WMT 2020-25 fetched at 15:50 here (about 19 h of ThetaData time, THREADS=1). All 60 year files checked: no dates outside their year.
- Grid: 2,381 of 41,546 variants with n >= 20 pass (5.7%). Adding the five non-tech names lowers the pass share.
- Sleeves on the same base (2.89, IS 3.08, OOS 2.64):

| sleeve set | IS-fit mix IS / OOS | equal weight w10% full / IS / OOS | w20% OOS | w30% OOS | hindsight fit |
|---|---|---|---|---|---|
| top 150 by IS mean (15:50) | 4.19 / **1.78** (base wt 41%) | 3.00 / 3.28 / **2.60** | 2.50 | 2.35 | 3.57 |
| top 150 by IS mean (16:15) | - / 1.94 | - / - / 2.59 | - | - | - |
| all 1,470 ungated rows (15:50) | 1.52 / 0.90 (fit did not converge, base wt 0%) | 2.65 / 2.76 / **2.51** | 2.31 | 2.04 | 3.08 |

- The pattern is the same as top-5: IS selection gives Sharpe 3.0-3.04 for the full period, but every OOS number is below the base's 2.64. The best OOS is equal weight w10% at 2.60. The 1,470-sleeve tangency fit failed (IS 1.52, below the base alone), so for the ungated set use the equal-weight rows. Their median sleeve Sharpe is -0.09.
- Verdict holds at 15:50 on the full ex-ante top-10: bull call does not beat the stack out of sample, and Sharpe 3 is reached only with sleeves selected on 2020-23 data.

## Sector ETFs + IWM at 15:50 (`QUOTE=15:50 TK=XLK,XLF,XLE,XLV,IWM END=2025-12-31`)
XLK/XLF/XLE/XLV 2020-25 fetched at 15:50 here (about 10 h, THREADS=1), IWM from the shared store. All 30 year files checked: no dates outside their year. The chains are published to the shared store and listed in DATA.md.
- Grid: 517 of 20,808 variants with n >= 20 pass (2.5%), the lowest pass share of any universe tested. Only 25% of variants have a positive mean.
- Sleeves on the base (this run: 2.90, IS 3.08, OOS 2.65):

| sleeve set | IS-fit mix IS / OOS | equal weight w10% full / IS / OOS | w20% OOS | w30% OOS | hindsight fit |
|---|---|---|---|---|---|
| top 150 by IS mean | 3.64 / **2.11** (base wt 55%) | 2.97 / 3.22 / **2.62** | 2.54 | 2.39 | 3.19 |
| all 735 ungated rows | 3.14 / 2.56 (base wt 93%) | 2.49 / 2.62 / 2.31 | 1.87 | 1.37 | 2.94 |

- Same result as the top-5 and top-10: IS selection lifts the full period to about 2.97, but every OOS number is below the base's 2.65. The best OOS is equal weight w10% at 2.62. The median ungated sleeve Sharpe is -0.39.
- Verdict: bull call on sector ETFs does not beat the stack out of sample. Across every universe tested (QQQ/SPY, AAPL/MSFT/NVDA, top-5, top-10, sector ETFs + IWM) and both quote times, Sharpe 3 out of sample is not reached.

## Bull call on the stack's own entry days (top-20 swing names, 15:50)
Idea: open the spread only when the stack enters, as leverage on its picks. The wheel (A+3D) holds QQQ nearly every day, so its entry days are close to the ungated QQQ bull call, already refuted above. So the test uses the pullback10 swing sleeve (4% rule): one spread per swing trade, opened at the 15:50 quote on its entry day. Long ~ATM, short +5% or +10%, expiry nearest 14 or 30 calendar days. Exit at the swing's own exit (long bid - short ask) or held to expiry (intrinsic). Only entry/exit/expiry days were fetched (`data.chain_day`, ~1 h instead of whole years). Names: the 8 already cached + the 20 most-traded uncached swing names: 88 of the 163 trades since 2020, on 28 tickers: SBUX 7, GOOGL 7, META 6, MS/BAC/WFC/INTU/CRM/TSLA 4, INTC/SCHW/GS/TGT/JPM/LRCX/GE/BA/ADBE/GM 3, MMM/CSCO/CVS/PFE/AMZN 2, NFLX/SHOP/AVGO/AAPL 1. OOS (2024-25, 16 trades): GOOGL/TGT/TSLA 2, MS/GS/BAC/CRM/BA/ADBE/AMZN/SHOP/AVGO/AAPL 1. Sleeve f 10% booked on the exit day (no daily marks), blended with the base (Guarded Stack + Shells). Script: `engine/experiments/bull_call/bull_call_swing.py`.

| variant | n | mean | median | win | mean w/o top 5 | IS mean | OOS mean (n) | blend w10% full / IS / OOS |
|---|---|---|---|---|---|---|---|---|
| 14d +5% swing exit | 68 | +9% | +13% | 57% | -1% | +3% | +30% (16) | 2.70 / 2.79 / 2.58 |
| 14d +5% expiry | 67 | +18% | +36% | 63% | +8% | +14% | +32% (16) | 2.71 / 2.79 / 2.61 |
| 14d +10% swing exit | 74 | +22% | +15% | 54% | +5% | +23% | +18% (16) | 2.59 / 2.63 / 2.63 |
| 14d +10% expiry | 73 | +26% | +12% | 53% | +9% | +28% | +16% (16) | 2.49 / 2.48 / 2.64 |
| 30d +5% swing exit | 77 | -9% | 0% | 49% | -16% | -9% | -7% (14) | below base |
| 30d +5% expiry | 67 | +24% | +56% | 72% | +17% | +27% | +13% (14) | **2.98 / 3.19 / 2.68** |
| 30d +10% swing exit | 82 | +20% | +22% | 59% | +10% | +21% | +15% (15) | 2.96 / 3.17 / 2.67 |
| 30d +10% expiry | 71 | +38% | +63% | 68% | +27% | +43% | +17% (15) | 2.96 / 3.17 / 2.68 |

Base 2.90 / IS 3.08 / OOS 2.65. At w20% every variant's OOS is at or below base (best 2.64).

Verdict: the first bull call result that does not lower the stack out of sample, but it does not reach Sharpe 3 either. Best: 30d expiry at w10%, full 2.98, OOS 2.68 vs 2.65 (+0.03).
- Tails: the 30d edge survives dropping the 5 biggest wins (+17% to +27% per trade). The 14d swing-exit edge does not.
- OOS is only 14-16 trades per variant. +0.03 Sharpe on 15 trades is noise-sized. IS and OOS means fall from +27-43% to +13-17%.
- The 4 30d variants were picked after seeing the table; no single rule was fixed in advance.
- Shortcut: P&L is booked on the exit day, without daily marks. Mark it daily before any live use.
- Unblock a fuller test: chains for the other ~75 swing names (75 trades, ~20 min of day-only fetching). Then paper-trade 30d +10% at w10%.

- Would unblock: 15:50 chains 2020-25 for the roughly 100 swing names (at about 2.5-3 h per name with THREADS=1, around 300 h of ThetaData time). Not worth it given that every universe tested so far fails OOS.

### All swing names (`NAMES=all`, 153 trades on 77 names, stock return per trade +12.0%)
Day-only 15:50 chains were fetched for every swing name, not only the top 20. Best row: 30d +10%, swing exit, w10%: blend **3.07 / IS 3.34 / OOS 2.69** (base 2.90 / 3.08 / 2.65). 30d +10% held to expiry, w10%: 2.95 / 3.20 / 2.58. At w20% the OOS falls to 2.33, below base. Again only +0.04 OOS, and the sleeve is still booked on the exit day.

### Spread vs just buying the shares (same 88 top-20 trades, booked on the exit day)
| sleeve | blend | IS | OOS |
|---|---|---|---|
| shares f10% w10% | 3.00 | 3.24 | 2.67 |
| shares f10% w20% | 3.08 | 3.38 | 2.67 |
| shares f30% w10% | 3.11 | 3.43 | 2.66 |
| best spread (30d +5% expiry, w10%) | 2.98 | 3.19 | 2.68 |

Per share trade: mean +12.3%, median +16.7%, 84% win, OOS +12.7%. **The spread adds nothing over the shares**: the entry signal does the work, and the spread caps the upside. Round 2 (daily marks, gates, placebo, IS-only pick) is in `bull_call_swing2.py`.

### Round 2: daily marks, IS-only pick, gates, placebo (`bull_call_swing2.py`, 158 trades on 78 names incl. 5 from the 3% rule)
48 variants: expiry 30/45/60d, long leg ATM or 5% ITM, short +5/+10%, exit at expiry / swing exit / take profit. The sleeve is now **marked every session** (Black-Scholes at the entry IVs between real quotes), not booked on the exit day.
- **With daily marks every spread variant hurts the stack**: the best (picked on IS) is 45d ATM +5% held to expiry: blend 2.30 / IS 2.30 / OOS 2.32 vs base 2.90 / 3.08 / 2.65. All 48 variants are between 1.9 and 2.3. Round 1's 2.98-3.07 came from booking on the exit day, which hid the daily swings of a leveraged position.
- Per-trade returns are positive (picked rule: mean +19%, median +42%, 70% win, OOS +46%), so the signal works. The problem is sleeve volatility.
- **Shares on the same 97 trades, also marked daily: 3.04 / 3.25 / 2.75**: above base OOS.
- Gates on the picked rule: no earnings before expiry 2.65 / 2.76 / 2.51 (38 trades); IV/RV <= IS median 0.85 2.50 / 2.54 / 2.46; QQQ vol <= 35% 2.75 / 2.94 / 2.49 (35 trades); all three 2.84 / 3.02 / 2.59 on only 7 trades. None reaches base.
- Placebo (random sessions, same names and hold): per trade mean -14%, median -69%, 46% win vs +19% / +42% / 70% real, so the entry signal is real. The placebo blend is 2.54 only because it has fewer trades in the sleeve.
- Bug found and fixed after the run: the take-profit trigger was 50/75% of the width, not of the max profit, so with a debit near half the width it fired almost at once (tp rows -1% to -38% per trade). Rerun with `ONLY=tp` is pending; it cannot reach base, because daily marks put every variant below 2.4.
- **Verdict: bull call on swing entries does not reach Sharpe 3 when marked honestly; shares on the same entries do (3.04, OOS 2.75).**

### Does the swing signal only work on the top 100? (`swing_dump.py TOP=300`, `swing_universe.py`; shares, f 10%, marked daily, w10%)
Universe = pit_top: top N by the prior year's dollar volume, $5B+ revenue, no ETFs (not market cap).
| group | trades | names | mean | median | win | IS mean | OOS mean | blend | IS | OOS |
|---|---|---|---|---|---|---|---|---|---|---|
| top 100 | 153 | 79 | +12.0% | +16.0% | 84% | +11.7% | +13.1% | 3.08 | 3.30 | 2.77 |
| ranks 101-300 only | 276 | 155 | +9.4% | +13.1% | 77% | +9.8% | +8.3% | 2.87 | 2.97 | 2.77 |
| top 300 | 429 | 234 | +10.4% | +14.2% | 80% | +10.5% | +10.0% | 2.71 | 2.73 | 2.81 |
The signal works outside the top 100 too (ranks 101-300: +9.4% per trade, 77% win, OOS +8.3%), but a bit weaker. With a fixed 10% per trade, more trades overlap and the sleeve gets more volatile, so the blend falls IS; size per trade would need to shrink with the trade count (not tested). Top 100 stays the best version. The **top-100 shares sleeve on all 153 trades: 3.08 / 3.30 / 2.77**, above base 2.90 / 3.08 / 2.65.

### Does implied vol at entry decide the instrument? (`bull_call_ivr.py`, log `engine/.cache/bull_call_ivr.log`; f 10%, daily marks, w10%)
**1. Buckets by ATM IV / 20d realized vol at entry** (IS terciles 0.81 / 0.97):
| bucket | shares mean / med / win | 45d ATM call mean / med / win | spread (45d ATM +5% expiry) mean / med | blend shares / call / spread |
|---|---|---|---|---|
| low (cheap options) | +14% / +18% / 91% | **+69% / +82% / 74%** (OOS +102%) | +25% / +56% | 3.00 / 2.48 / 2.64 |
| mid | +11% / +14% / 84% | +44% / +40% / 73% | +26% / +39% | 2.98 / 2.54 / 2.74 |
| high (rich options) | +8% / +10% / 74% | +33% / **+0.7%** / 50% | +4% / +24% | 2.97 / 2.46 / 2.72 |
The user's hunch holds per trade: calls work far better when IV is cheap vs realized vol (median +82% vs +0.7%), and the signal itself is stronger then (shares +14% vs +8%). But at the same 10% stake, every option sleeve has a lower blend than shares, because it is several times more leveraged.

**2. True IV rank** (8 names with all six years of chains: META JPM GOOGL TSLA MSFT AMZN AAPL AVGO): only **13 trades**, too few to read.

**3. Hybrid (shares when IV/RV is in the top IS tercile, a call otherwise), f 10%**: 2.18 / 2.18 / 2.27 vs all shares 3.08 / 3.31 / 2.76. Worse, because of the call leverage.

**4. IV cooling** (low IV rank; IV down 20% from its 5/10/20/60d max; IV rank > 2/3 within 5-60d and now < 1/2; IV drop + sideways 10/20d range < 10%):
- On the stock's own IV: 13 trades, nothing to read.
- On QQQ's IV (96 trades from mid-2020): no hybrid beats all-shares IS (best "QQQ IV rank > 2/3 within 5d, now < 1/2": 3.01 / IS 3.17 / OOS 2.81 vs all shares 3.01 / IS 3.18 / OOS 2.77; only 3 trades switch). Calls after "QQQ IV down 20% from its 5-20d max" make +64-78% per trade at 72-80% win, but 22 of 25 are OOS (mostly 2025) and the IS mean is -11% for the 5d version: one episode, not a rule.

**5. Same risk** (each call trade scaled by k = 0.19 = IS daily vol of the shares sleeve / calls sleeve): low-IV calls +13% / trade vs shares +14%; all calls 2.76 / 2.87 / 2.61; hybrid (shares when IV high, scaled call otherwise) 2.90 / 3.07 / 2.66; all shares **3.08 / 3.31 / 2.76**. At equal risk, calls never beat shares, in any bucket.

**Verdict:** bull call (and single calls) do not reach Sharpe 3 on swing entries once marked daily. The swing entries in **shares** do: 3.08 / IS 3.30 / OOS 2.77. Next: paper-trade the shares sleeve; size per trade by trade count before widening to the top 300.

## Calls by delta (bull_call_delta.py, 2026-12-24)
User: "percentage is generally a bad idea" / "did we make the delta dynamic". One 45d call per trade at delta 0.30 / 0.50 / 0.70 / 0.85 / 0.95
(strike nearest the target Black-Scholes delta from each quote's IV), held to the swing exit, marked daily, scaled to the shares' IS risk.

| sleeve (151 trades) | win | blend | IS | OOS |
|---|---|---|---|---|
| shares | 83% | 3.08 | 3.31 | 2.76 |
| call delta 0.30 | 55% | 2.74 | 2.85 | 2.60 |
| call delta 0.50 | 64% | 2.76 | 2.87 | 2.61 |
| call delta 0.70 | 73% | 2.76 | 2.88 | 2.62 |
| call delta 0.85 | 76% | 2.76 | 2.88 | 2.62 |
| call delta 0.95 | 77% | 2.76 | 2.87 | 2.64 |

Dynamic delta (per IS tercile, pick shares or a delta on IS blend): by IV / realized vol and by drawdown from the 252d high,
the IS pick is **shares in every bucket**, so the dynamic sleeve = all shares (3.08 / 3.31 / 2.76). Delta choice doesn't rescue calls.

## Shares vs calls by true IV rank (bull_call_ivrank.py, 2026-12-24)
User: "did we test stock vs calls depending on ivr" / "fix the data issue and keep trying". The old IV rank test covered 8 names (13 trades).
New data: ThetaData EOD greeks (`iv_eod/` cache, `data.iv_day`), 30d ATM IV every other week over the year before each entry plus the
session before entry; rank = (last - min) / (max - min). Bug fixed on the way: samples came from the backtest calendar (starts 2020), so
early-2020 entries had no year before (KO, LMT, QCOM: 2 points); now the full QQQ calendar (2019 greeks exist). 155 of 158 trades ranked
(XYZ missing: Block traded as SQ before 2025-01, no rename for options yet).

Pullback entries happen at high IV: IV rank quartiles 0.68 / 0.92 / 1.00 (118 of 155 trades in the top third).
Calls = one 45d call at delta 0.5 / 0.7, held to the swing exit, scaled to the shares' IS risk (k 0.19 / 0.25).

| bucket | n | shares win / blend IS / OOS | call d0.5 blend IS / OOS | call d0.7 blend IS / OOS |
|---|---|---|---|---|
| IV rank < 1/3 | 10 | 0.90 / 3.10 / 2.65 | 3.10 / 2.64 | 3.10 / 2.64 |
| IV rank 1/3-2/3 | 27 | 0.70 / 3.15 / 2.64 | 3.12 / 2.62 | 3.11 / 2.62 |
| IV rank > 2/3 | 118 | 0.86 / 3.24 / 2.78 | 2.82 / 2.65 | 2.84 / 2.66 |

Hybrid (call when IV rank < cut, shares otherwise): best on IS is d0.7 below 0.20: blend 3.085 / IS 3.313 / OOS 2.766 vs all shares
3.082 / 3.308 / 2.766. That is a tie: only ~5 trades switch, OOS unchanged. Wider cuts (0.33, 0.50) are worse than all shares.

Verdict: IV rank does not rescue calls. Low IV rank is where calls should win, but the swing entry almost never fires there (10 trades,
1 OOS), and even there calls only tie shares. At high IV rank (most trades) calls lose 0.4 IS. No gain worth the option friction.

## Bull call spreads with both legs picked by delta (bull_call_delta_spread.py, 2026-12-24)
Rerun of the round-2 grid with delta legs instead of % from spot: expiry nearest 30 / 45 / 60d, long leg delta 0.5 / 0.7 / 0.85,
short leg delta 0.2 / 0.3, exit at the swing exit / expiry / 50% of max profit (54 variants). Every sleeve scaled to the shares' IS risk.

| sleeve | n | win | blend | IS | OOS |
|---|---|---|---|---|---|
| all shares | 158 | 0.84 | 3.08 | 3.31 | 2.77 |
| best on IS: 30d long d0.85 short d0.2, to expiry | 121 | 0.79 | 2.77 | 2.90 | 2.61 |
| shares on the same 121 trades | 121 | 0.86 | 3.06 | 3.29 | 2.74 |
| 30d long d0.85 short d0.2, take profit 50% | 141 | 0.82 | 2.76 | 2.89 | 2.60 |
| worst: 60d long d0.5 short d0.3, take profit 50% | | | 2.62 | | |

All 54 variants land in 2.62-2.77, below shares by ~0.3 overall and ~0.4 IS. Picking legs by delta moves the best spread from 2.22
(% strikes, take profit) to 2.77, but deep-ITM long / short near 0.2 delta is just a capped, costlier share. The cap and the spread
cost are what lose, not the strike rule.

### Long expiries (MAXDTE=200 DTES=90,120,180, 2026-12-24)
Same grid at 90 / 120 / 180d (chains fetched to 200d at entry and exit days, `chain_1550/<tk>/days/<date>_dte200`).

| sleeve | n | win | blend | IS | OOS |
|---|---|---|---|---|---|
| all shares | 158 | 0.84 | 3.08 | 3.31 | 2.77 |
| best on IS: 90d long d0.85 short d0.2, swing exit | 150 | 0.79 | 2.75 | 2.85 | 2.63 |
| shares on the same 150 trades | 150 | 0.84 | 3.08 | 3.31 | 2.76 |
| worst: 180d long d0.5 short d0.3, swing exit | | | 2.63 | | |

All 36 in 2.63-2.75: longer expiry does not close the gap (slightly worse than 30d, 2.77). Across every tested family (% strikes,
delta legs 30-180d, take profit, gates, IV/RV, IV rank, cooling, single calls by delta) bull call tops out at 2.77 vs shares 3.08 on
the same trades. Risk-matched, a spread is a capped share plus bid/ask cost; the swing's edge lives partly in the uncapped right tail.

### Sleeve size and shares + spread mix (bull_call_sizing.py, 2026-12-24)
Every test above fixed the sleeve at the shares' IS risk (m 1) and blend weight 10%. Grid m 0.5-4 (x the shares' IS risk), picked on IS.

| sleeve | m | blend | IS | OOS |
|---|---|---|---|---|
| shares | 1 | 3.08 | 3.31 | 2.77 |
| 30d long d0.85 short d0.2, to expiry | 0.5 (best) | 2.86 | 3.02 | 2.64 |
| 30d long d0.7 short d0.2, take profit 50% | 0.5 (best) | 2.85 | 3.01 | 2.63 |
| 50/50 shares + 30d d0.85/d0.2 spread | 1.0 (best) | 2.99 | 3.19 | 2.71 |

The spread sleeve's best size is the smallest one, and even then the stack (2.86) sits below the base alone (2.90): the spread
subtracts. Mixing it into shares pulls shares down (3.08 to 2.99). Sizing does not rescue bull call.
