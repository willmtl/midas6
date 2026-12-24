# Six bond-trading ideas on ETF total returns (2026-12-24)

Script: `engine/experiments/bond_ideas.py`, run with `deck-stack exec backend -- python -m engine.experiments.bond_ideas`.
Data: cached daily bars plus cash dividends on the ex-date. Nothing new was fetched. The in-sample period runs to 2019-12; the out-of-sample period is 2020 onward.
The corporate bond ETFs (LQD, VCIT, AGG, HYG, JNK, ANGL) have cached history only from 2016-12, so their in-sample period is just 3 years. TLT starts in 2002 and IEF in 2007.

## Verdicts

| # | Idea | Verdict | Key numbers |
|---|---|---|---|
| 1 | Fallen angels (ANGL) | **Refuted as an edge** | ANGL minus HYG returns +0.6%/yr with Sharpe 0.22 in-sample and 0.14 out-of-sample. Beta to HYG is 0.99. Without the top 5% of months the mean is -0.002% in-sample and -0.096% out-of-sample, so the whole edge is a few months (2020 +8.5%). It loses in 5 of 11 years. The equity-options version stays blocked (`fallen_angel_options.md`). |
| 2 | NAV discount in a panic | **Blocked** (unchanged) | No NAV history on disk. See `hyg_nav_discount.md`. |
| 3 | Credit leads stocks | **Refuted** (earlier work, not rerun) | `hyg_credit_putspread.md`: on signal days the 21-day forward QQQ p10 is *better* than on all days. The flagship credit gate (RESEARCH_LOG 2026-12-15) also does better in stress months. |
| 4 | Month-end index extension | **Real, but it is only the Treasury effect** | Last 3 sessions of each month, 1bp per side: VCIT t +2.6 in-sample / +2.7 out-of-sample, AGG +2.9 / +2.3, LQD +2.3 / +1.6, IEF +3.7 / +2.8 (18 of 20 years positive), TLT +3.8 / +1.4. **Duration-hedged, LQD-IEF is -0.08% per trade out-of-sample and positive in only 3-4 of 11 years**, so the corporate credit leg adds nothing. HYG and ANGL show no in-sample effect (t +0.2 / -0.1). Same as `tsy_month_end.md`: IEF Sharpe about 0.85, adds about +0.06 to the stack. |
| 5 | Rate bets (TLT trend) | **Refuted** | Hold TLT when its 3/6/12-month return beats T-bills, else T-bills: Sharpe 0.20-0.35 in-sample and 0.03-0.26 out-of-sample. The median month is 0; without the top 5% of months the mean is -0.29% to -0.39%. TLT buy-and-hold made -4.4%/yr out-of-sample with a -48% drawdown. |
| 6 | Credit carry (HYG minus IEF) | **Refuted: short-tail beta** | Carry made +1.6%/yr with Sharpe 0.26 in-sample and +3.0%/yr with Sharpe 0.33 out-of-sample. Without the top 5% of months the mean is -0.04% in-sample and +0.03% out-of-sample. The worst month was -13.8% (2020-03). Correlation with SPY is 0.6, so this is equity beta. A 200-day moving-average filter (HYG above its average, else IEF) *lowers* Sharpe: 0.99 vs 1.33 in-sample and 0.27 vs 0.40 out-of-sample. |

No new lead. The only effect that survives both halves is the Treasury month-end, and that is already logged as weak for the stack.

## Full output

```
ANGL  2016-12-20 IS CAGR +6.6% Sharpe 1.37 DD -8.8% | OOS CAGR +4.0% Sharpe 0.42 DD -29.3%
HYG   2016-12-20 IS CAGR +6.0% Sharpe 1.33 DD -6.4% | OOS CAGR +3.4% Sharpe 0.40 DD -22.0%
JNK   2016-12-20 IS CAGR +7.3% Sharpe 1.56 DD -7.1% | OOS CAGR +3.4% Sharpe 0.40 DD -22.9%
LQD   2016-12-20 IS CAGR +6.9% Sharpe 1.55 DD -5.6% | OOS CAGR +0.7% Sharpe 0.12 DD -25.0%
VCIT  2016-12-20 IS CAGR +6.0% Sharpe 1.79 DD -4.5% | OOS CAGR +1.8% Sharpe 0.28 DD -20.6%
AGG   2016-12-20 IS CAGR +4.2% Sharpe 1.45 DD -3.5% | OOS CAGR +0.8% Sharpe 0.16 DD -18.4%
TLT   2002-07-29 IS CAGR +5.3% Sharpe 0.45 DD -26.6% | OOS CAGR -4.4% Sharpe -0.19 DD -48.3%
IEF   2007-01-04 IS CAGR +4.8% Sharpe 0.73 DD -10.4% | OOS CAGR -0.2% Sharpe 0.01 DD -23.9%
SHY   2016-12-20 IS CAGR +1.8% Sharpe 1.76 DD -1.1% | OOS CAGR +1.8% Sharpe 1.02 DD -5.7%
BIL   2016-12-20 IS CAGR +1.5% Sharpe 6.12 DD -0.0% | OOS CAGR +2.8% Sharpe 10.87 DD -0.2%
SPY   2016-12-21 IS CAGR +14.5% Sharpe 1.12 DD -19.3% | OOS CAGR +13.8% Sharpe 0.74 DD -33.7%

== 1 Fallen angels: ANGL vs HYG (common span)
  beta ANGL on HYG 0.99
  ANGL IS CAGR +6.6% Sharpe 1.37 DD -8.8% | OOS CAGR +4.0% Sharpe 0.42 DD -29.3%
  HYG  IS CAGR +6.0% Sharpe 1.33 DD -6.4% | OOS CAGR +3.4% Sharpe 0.40 DD -22.0%
  ANGL-HYG IS CAGR +0.6% Sharpe 0.22 DD -5.0% | OOS CAGR +0.6% Sharpe 0.14 DD -12.7%
  ANGL-beta*HYG IS CAGR +0.6% Sharpe 0.25 DD -5.1% | OOS CAGR +0.6% Sharpe 0.15 DD -12.8%
  monthly ANGL-HYG IS: n 37 mean +0.047% median +0.105% mean w/o top 5% -0.002% p5 -0.831% min -1.712%
  monthly ANGL-HYG OOS: n 84 mean +0.052% median +0.013% mean w/o top 5% -0.096% p5 -1.478% min -3.869%
  by year: 2016:-0.8% 2017:+3.1% 2018:-3.9% 2019:+3.5% 2020:+8.5% 2021:+3.0% 2022:-3.7% 2023:+0.8% 2024:-1.8% 2025:+0.4% 2026:-2.7%

== 4 Month-end extension: last 3 sessions of the month vs other days, 1bp/side
  LQD   IS: ME +0.079%/d other +0.018%/d t +2.32 | per trade mean +0.219% median +0.165% win 62% n 37
  LQD   OOS: ME +0.051%/d other -0.003%/d t +1.60 | per trade mean +0.134% median +0.184% win 57% n 84
  LQD month-end trade all: n 121 mean +0.160% median +0.176% mean w/o top 5% +0.080% p5 -1.009% min -1.782%
    years positive 10/11: 2016:+0.89% 2017:+1.93% 2018:+1.74% 2019:+3.53% 2020:+4.11% 2021:+0.28% 2022:+2.83% 2023:+2.88% 2024:+1.69% 2025:+0.73% 2026:-1.29%
  VCIT  IS: ME +0.071%/d other +0.015%/d t +2.62 | per trade mean +0.192% median +0.187% win 70% n 37
  VCIT  OOS: ME +0.067%/d other -0.002%/d t +2.67 | per trade mean +0.180% median +0.203% win 67% n 84
  VCIT month-end trade all: n 121 mean +0.184% median +0.189% mean w/o top 5% +0.119% p5 -0.592% min -1.468%
    years positive 9/11: 2016:+0.83% 2017:+1.27% 2018:+1.97% 2019:+3.04% 2020:+5.32% 2021:-0.10% 2022:+3.30% 2023:+2.75% 2024:+2.08% 2025:+1.83% 2026:-0.09%
  AGG   IS: ME +0.061%/d other +0.009%/d t +2.86 | per trade mean +0.162% median +0.179% win 70% n 37
  AGG   OOS: ME +0.048%/d other -0.003%/d t +2.29 | per trade mean +0.123% median +0.181% win 61% n 84
  AGG month-end trade all: n 121 mean +0.135% median +0.179% mean w/o top 5% +0.082% p5 -0.582% min -1.059%
    years positive 10/11: 2016:+0.65% 2017:+0.94% 2018:+2.14% 2019:+2.25% 2020:+2.08% 2021:+0.72% 2022:+2.27% 2023:+1.46% 2024:+2.08% 2025:+2.01% 2026:-0.33%
  HYG   IS: ME +0.028%/d other +0.023%/d t +0.20 | per trade mean +0.063% median +0.127% win 65% n 37
  HYG   OOS: ME +0.046%/d other +0.010%/d t +1.09 | per trade mean +0.118% median +0.030% win 51% n 84
  HYG month-end trade all: n 121 mean +0.101% median +0.093% mean w/o top 5% -0.002% p5 -0.803% min -1.708%
    years positive 9/11: 2016:+0.01% 2017:+1.97% 2018:+0.00% 2019:+0.33% 2020:+2.97% 2021:-1.64% 2022:+2.47% 2023:+5.81% 2024:+0.44% 2025:+0.52% 2026:-0.65%
  ANGL  IS: ME +0.023%/d other +0.026%/d t -0.11 | per trade mean +0.050% median +0.049% win 57% n 37
  ANGL  OOS: ME +0.062%/d other +0.010%/d t +1.46 | per trade mean +0.167% median +0.085% win 55% n 84
  ANGL month-end trade all: n 121 mean +0.131% median +0.059% mean w/o top 5% +0.019% p5 -0.967% min -1.275%
    years positive 6/11: 2016:-0.63% 2017:+1.87% 2018:-0.75% 2019:+1.36% 2020:+4.45% 2021:-1.14% 2022:+3.74% 2023:+6.97% 2024:-0.05% 2025:+1.34% 2026:-1.30%
  TLT   IS: ME +0.136%/d other +0.005%/d t +3.76 | per trade mean +0.389% median +0.507% win 65% n 210
  TLT   OOS: ME +0.060%/d other -0.025%/d t +1.37 | per trade mean +0.157% median +0.180% win 55% n 84
  TLT month-end trade all: n 294 mean +0.323% median +0.371% mean w/o top 5% +0.170% p5 -1.813% min -5.063%
    years positive 23/25: 2002:+4.66% 2003:+0.62% 2004:-0.36% 2005:+4.66% 2006:+0.38% 2007:+7.47% 2008:+7.44% 2009:+0.83% 2010:+11.84% 2011:+6.27% 2012:+5.75% 2013:+1.40% 2014:+6.19% 2015:+2.27% 2016:+5.53% 2017:+2.82% 2018:+6.31% 2019:+7.55% 2020:+2.45% 2021:+3.59% 2022:+2.22% 2023:+2.16% 2024:+4.80% 2025:+3.77% 2026:-5.79%
  IEF   IS: ME +0.082%/d other +0.009%/d t +3.70 | per trade mean +0.227% median +0.225% win 65% n 156
  IEF   OOS: ME +0.069%/d other -0.011%/d t +2.77 | per trade mean +0.186% median +0.136% win 60% n 84
  IEF month-end trade all: n 240 mean +0.213% median +0.186% mean w/o top 5% +0.135% p5 -0.790% min -1.997%
    years positive 18/20: 2007:+3.83% 2008:+5.22% 2009:-0.11% 2010:+5.45% 2011:+2.31% 2012:+3.84% 2013:+0.15% 2014:+2.32% 2015:+1.35% 2016:+3.81% 2017:+0.72% 2018:+3.33% 2019:+3.23% 2020:+3.84% 2021:+0.51% 2022:+4.19% 2023:+1.16% 2024:+3.08% 2025:+3.30% 2026:-0.43%
  LQD-IEF IS: ME -0.001%/d other +0.013%/d t -0.83 | per trade mean -0.024% median +0.004% win 54% n 37
  LQD-IEF OOS: ME -0.021%/d other +0.008%/d t -1.42 | per trade mean -0.083% median -0.035% win 48% n 84
  LQD-IEF month-end trade all: n 121 mean -0.065% median -0.014% mean w/o top 5% -0.117% p5 -0.669% min -1.351%
    years positive 4/11: 2016:-0.08% 2017:+0.97% 2018:-1.83% 2019:+0.06% 2020:+0.04% 2021:-0.45% 2022:-1.60% 2023:+1.48% 2024:-1.62% 2025:-2.81% 2026:-2.03%
  LQD-.5TLT-.5IEF IS: ME -0.045%/d other +0.012%/d t -2.12 | per trade mean -0.154% median -0.172% win 32% n 37
  LQD-.5TLT-.5IEF OOS: ME -0.019%/d other +0.015%/d t -1.22 | per trade mean -0.077% median +0.005% win 50% n 84
  LQD-.5TLT-.5IEF month-end trade all: n 121 mean -0.100% median -0.071% mean w/o top 5% -0.171% p5 -0.890% min -1.975%
    years positive 3/11: 2016:-0.21% 2017:-0.07% 2018:-3.33% 2019:-2.07% 2020:+0.69% 2021:-2.03% 2022:-0.64% 2023:+0.95% 2024:-2.46% 2025:-3.06% 2026:+0.10%
  VCIT-IEF IS: ME -0.010%/d other +0.010%/d t -1.42 | per trade mean -0.050% median -0.068% win 35% n 37
  VCIT-IEF OOS: ME -0.006%/d other +0.009%/d t -0.96 | per trade mean -0.037% median +0.009% win 54% n 84
  VCIT-IEF month-end trade all: n 121 mean -0.041% median -0.017% mean w/o top 5% -0.082% p5 -0.564% min -1.121%
    years positive 3/11: 2016:-0.14% 2017:+0.32% 2018:-1.60% 2019:-0.43% 2020:+1.24% 2021:-0.84% 2022:-1.13% 2023:+1.35% 2024:-1.24% 2025:-1.71% 2026:-0.83%

== 5 Rate trend: hold TLT when its 12m (or 6m) total return > BIL's, else BIL; signal at month close
  3m: IS CAGR +3.4% Sharpe 0.35 DD -19.1% | OOS CAGR +0.0% Sharpe 0.03 DD -15.2% | in TLT 53%
  3m excess over T-bills by month: n 291 mean +0.157% median +0.000% mean w/o top 5% -0.294% p5 -3.931% min -13.071%
  6m: IS CAGR +1.7% Sharpe 0.20 DD -27.0% | OOS CAGR +1.2% Sharpe 0.19 DD -17.1% | in TLT 52%
  6m excess over T-bills by month: n 288 mean +0.096% median +0.000% mean w/o top 5% -0.390% p5 -4.329% min -13.071%
  12m: IS CAGR +2.0% Sharpe 0.22 DD -21.3% | OOS CAGR +1.6% Sharpe 0.26 DD -17.5% | in TLT 55%
  12m excess over T-bills by month: n 282 mean +0.120% median +0.000% mean w/o top 5% -0.375% p5 -4.226% min -13.071%
  TLT buy&hold: IS CAGR +5.3% Sharpe 0.46 DD -21.8% | OOS CAGR -4.3% Sharpe -0.24 DD -47.6%

== 6 Credit carry: HYG minus IEF (duration-matched-ish), raw and with HYG > 200d MA filter
  carry IS CAGR +1.6% Sharpe 0.26 DD -10.2% | OOS CAGR +3.0% Sharpe 0.33 DD -28.7%
  monthly carry IS: n 37 mean +0.149% median +0.109% mean w/o top 5% -0.044% p5 -3.522% min -4.867%
  monthly carry OOS: n 84 mean +0.274% median +0.291% mean w/o top 5% +0.028% p5 -2.415% min -13.821%
  HYG buy&hold     IS CAGR +6.0% Sharpe 1.33 DD -6.4% | OOS CAGR +3.4% Sharpe 0.40 DD -22.0%
  HYG else IEF 200d IS CAGR +4.1% Sharpe 0.99 DD -7.3% | OOS CAGR +1.6% Sharpe 0.27 DD -17.6% | in HYG 73%
  IEF buy&hold     IS CAGR +4.1% Sharpe 0.90 DD -6.5% | OOS CAGR -0.0% Sharpe 0.03 DD -23.9%
  60/40 SPY/IEF ref IS CAGR +10.5% Sharpe 1.44 DD -10.8% | OOS CAGR +8.4% Sharpe 0.72 DD -21.0%
  corr monthly carry vs SPY: 0.6
```
