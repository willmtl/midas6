# New ideas 1 and 2 inside the live stack and the main strategy: expiry picker and 11:00 Friday put (2026-12-26)

**Verdict: REFUTED (both leads, alone and together, inside the live stack and the main strategy).**

Script: `engine/experiments/ideas100b/n01_02_stack.py` (MODE=run VAR=base/pick/pickfri/t11/both, then MODE=report).
The stack's put leg is not the standalone Friday put: it is the wheel's put, sold whenever the wheel is flat (any weekday;
44 of 153 sales on Fridays), so each lead's rule was put on the wheel's own put sales, rest of the stack unchanged.

Baseline caveat: `engine/.cache/stack_equity.csv` (44.90 / 2.36, dumped 2026-12-21) predates the 2026-12-23 15:50 bug-fix
reruns; today's code gives 36.99 / 1.92 / -16.41 (IS 41.86 / 2.11, OOS 30.97 / 1.66), matching the current
`engine/reports/stack_iter_check.txt` (IS 41.85 / 2.11 / -16.41). All comparisons below are against that rerun.

Stack alone (full CAGR / Sharpe / DD | IS 2020-23 | OOS 2024+ | Sharpe without top 10 days | worst week):
- live stack (rerun): 36.99 / 1.92 / -16.41 | 41.86 / 2.11 | 30.97 / 1.66 | 1.55 | -10.44%
- expiry picker, every put sale: 29.19 / 1.53 / -19.22 | 21.85 / 1.18 | 39.30 / 2.02 | 1.15 | -9.17%.
  OOS better (+18 pp) but IS collapses (-58 pp; 2021 0.0% vs 10.7%, 2022 5.6% vs 61.8%): path-driven (wheel shifts to 4-5 DTE
  Mon/Tue expiries, changes assignment timing), no stable edge.
- expiry picker, Friday sales only: 32.04 / 1.71 / -22.91 | 44.66 / 2.22 | 17.39 / 1.03 | 1.33 | -15.11%. Sign flips: IS +7 pp, OOS -33 pp.
- Friday put at 11:00: 34.54 / 1.79 / -16.64 | 40.71 / 2.06 | 26.99 / 1.46 | 1.42 | -10.32%. Worse in both halves;
  5 Fridays where the old put was then assigned forced a 15:50 buy-back of the 11:00 put (net -$18k).
- both: 33.01 / 1.69 / -20.88 | 27.93 / 1.47 | 39.85 / 1.98 | 1.32 | -9.33%.

Main strategy (unlevered idle-capital-to-stack mix; logged 67.3 / 2.97 / -12.5, IS 77.4 / 3.10, OOS 55.3 / 2.80), stack swapped:
- with the rerun live stack, main weights: 63.2 / 2.77 / -13.0 (IS 75.0 / 2.95, OOS 49.2 / 2.51), worst week -9.83%
- expiry picker every sale, main weights: 55.9 / 2.45 (IS 57.4 / 2.34, OOS 54.0 / 2.64); refit cannot reach IS Sharpe 3.1
- expiry picker Fridays only, main weights: 59.6 / 2.65 (IS 77.3 / 3.02, OOS 39.3 / 2.11); refit 56.5 / 2.69
- Friday put at 11:00, main weights: 60.8 / 2.66 (IS 74.3 / 2.93, OOS 44.9 / 2.28); refit 47.4 / 2.76 (lower stack weight, not edge)
- both, main weights: 59.3 / 2.58 (IS 63.1 / 2.56, OOS 54.6 / 2.63); refit cannot reach IS Sharpe 3.1

Why the standalone gains do not carry: the standalone tests sell only on Fridays, always at 7 DTE vs the picked expiry;
the wheel sells on whatever day it goes flat and spends long stretches holding shares, so a different expiry/entry changes
which weeks it gets assigned in, and that path effect swamps the few bp of extra credit. The 11:00 entry also has to sell
before knowing whether the expiring put is assigned.
Shortcuts: 11:00 put and the expiring put overlap ~5 h on Fridays (two notionals); the assigned-Friday round trip is
added to the wheel equity after the run (not re-sized); 11:00 spot = open of the 11:00 5-minute bar.

```
== stack alone ('A+3D take 4x, wait', all-in), full CAGR / Sharpe / DD | IS 2020-23 | OOS 2024+
check: rerun base vs stack_equity.csv: max |daily return diff| 8.36e-02, last 2026-12-24 vs 2026-12-18
stack_equity.csv (logged live stack)      44.90 / 2.36 / -10.98 | IS  46.77 / 2.53 | OOS  42.52 / 2.17 /  -9.19 | -top10d Sharpe 2.05 | worst day -6.69 week  -7.35 (2024-01-05)
live stack (7 DTE at 15:50)               36.99 / 1.92 / -16.41 | IS  41.86 / 2.11 | OOS  30.97 / 1.66 / -11.93 | -top10d Sharpe 1.55 | worst day -8.49 week -10.44 (2025-04-04)
expiry picker, every put sale             29.19 / 1.53 / -19.22 | IS  21.85 / 1.18 | OOS  39.30 / 2.02 /  -9.54 | -top10d Sharpe 1.15 | worst day -8.15 week  -9.17 (2020-09-04)
                                         vs live: daily diff sum -39.21 pp (IS -57.64, OOS +18.43), without its 10 best diff days -78.11 pp; diff-day median  -0.1 bp, worst -5.08%
expiry picker, Friday sales only          32.04 / 1.71 / -22.91 | IS  44.66 / 2.22 | OOS  17.39 / 1.03 / -22.91 | -top10d Sharpe 1.33 | worst day -12.02 week -15.11 (2025-04-04)
                                         vs live: daily diff sum -25.01 pp (IS  +7.49, OOS -32.50), without its 10 best diff days -50.56 pp; diff-day median  -0.0 bp, worst -4.81%
Friday put at 11:00                       34.54 / 1.79 / -16.64 | IS  40.71 / 2.06 | OOS  26.99 / 1.46 / -11.81 | -top10d Sharpe 1.42 | worst day -8.41 week -10.32 (2025-04-04)
                                         vs live: daily diff sum -12.03 pp (IS  -3.07, OOS  -8.96), without its 10 best diff days -34.66 pp; diff-day median  +0.0 bp, worst -5.98%
expiry picker + Friday put at 11:00       33.01 / 1.69 / -20.88 | IS  27.93 / 1.47 | OOS  39.85 / 1.98 /  -9.82 | -top10d Sharpe 1.32 | worst day -8.27 week  -9.33 (2020-09-04)
                                         vs live: daily diff sum -19.28 pp (IS -39.18, OOS +19.90), without its 10 best diff days -52.60 pp; diff-day median  -0.0 bp, worst -5.22%

CAGR by year (stack): live stack (7 DTE at 15:50): 2020:70.8 2021:10.7 2022:61.8 2023:24.7 2024:6.4 2025:66.6 2026:25.7 | expiry picker, every put sale: 2020:70.8 2021:0.0 2022:5.6 2023:18.1 2024:7.1 2025:64.4 2026:52.1 | expiry picker, Friday sales only: 2020:70.8 2021:12.7 2022:64.2 2023:30.1 2024:11.1 2025:28.6 2026:12.8 | Friday put at 11:00: 2020:68.3 2021:11.4 2022:56.7 2023:25.9 2024:10.7 2025:63.0 2026:12.7 | expiry picker + Friday put at 11:00: 2020:68.3 2021:-1.5 2022:23.6 2023:25.3 2024:9.1 2025:64.0 2026:51.5

put sales per variant (wheel): count, DTE used, entry weekday (0=Mon), 11:00 fills / Friday sales without an 11:00 chain (both summed over the two wheel runs), assigned-Friday round trips
  live stack (7 DTE at 15:50)              n 153 | DTE {'4': 2, '6': 3, '7': 130, '8': 11, '9': 5, '10': 2} | entry wd {'0': 30, '1': 18, '2': 29, '3': 32, '4': 44} | 11:00 0 fallback 0 | assigned-Friday buybacks 0 sum $0
  expiry picker, every put sale            n 169 | DTE {'4': 63, '5': 26, '6': 19, '7': 35, '8': 8, '9': 13, '10': 5} | entry wd {'0': 40, '1': 26, '2': 21, '3': 24, '4': 58} | 11:00 0 fallback 0 | assigned-Friday buybacks 0 sum $0
  expiry picker, Friday sales only         n 158 | DTE {'4': 7, '5': 11, '6': 4, '7': 118, '8': 11, '9': 5, '10': 2} | entry wd {'0': 39, '1': 24, '2': 39, '3': 21, '4': 35} | 11:00 0 fallback 0 | assigned-Friday buybacks 0 sum $0
  Friday put at 11:00                      n 159 | DTE {'4': 2, '6': 4, '7': 133, '8': 12, '9': 5, '10': 3} | entry wd {'0': 35, '1': 25, '2': 24, '3': 29, '4': 46} | 11:00 92 fallback 0 | assigned-Friday buybacks 5 sum $-18,047
      2020-03-20 K 167 sold 11:00 2.35 bought 15:50 6.69 x11: -4,774 (-2.40% of wheel equity)
      2021-11-26 K 378 sold 11:00 1.98 bought 15:50 2.16 x10: -180 (-0.05% of wheel equity)
      2022-09-02 K 292 sold 11:00 1.40 bought 15:50 4.02 x14: -3,668 (-0.83% of wheel equity)
      2024-09-06 K 435 sold 11:00 2.17 bought 15:50 1.78 x13: +507 (+0.08% of wheel equity)
      2026-06-05 K 706 sold 11:00 2.76 bought 15:50 10.40 x13: -9,932 (-1.06% of wheel equity)
  expiry picker + Friday put at 11:00      n 183 | DTE {'4': 46, '5': 26, '6': 16, '7': 70, '8': 10, '9': 11, '10': 4} | entry wd {'0': 36, '1': 20, '2': 31, '3': 22, '4': 74} | 11:00 146 fallback 2 | assigned-Friday buybacks 11 sum $-8,633
      2020-03-20 K 167 sold 11:00 2.35 bought 15:50 6.69 x11: -4,774 (-2.40% of wheel equity)
      2021-05-14 K 315 sold 11:00 1.42 bought 15:50 1.07 x10: +350 (+0.10% of wheel equity)
      2021-11-26 K 378 sold 11:00 1.98 bought 15:50 2.16 x9: -162 (-0.04% of wheel equity)
      2022-01-07 K 367 sold 11:00 1.82 bought 15:50 1.58 x9: +216 (+0.06% of wheel equity)
      2022-09-02 K 292 sold 11:00 1.40 bought 15:50 4.02 x11: -2,882 (-0.83% of wheel equity)
      2022-11-04 K 254 sold 11:00 1.47 bought 15:50 1.69 x13: -286 (-0.08% of wheel equity)
      2022-12-09 K 274 sold 11:00 1.75 bought 15:50 2.50 x12: -900 (-0.24% of wheel equity)
      2023-08-11 K 357 sold 11:00 1.25 bought 15:50 1.02 x10: +230 (+0.06% of wheel equity)
      2024-09-06 K 435 sold 11:00 2.17 bought 15:50 1.78 x9: +351 (+0.08% of wheel equity)
      2025-01-10 K 492 sold 11:00 2.04 bought 15:50 1.68 x9: +324 (+0.07% of wheel equity)
      2025-04-04 K 409 sold 11:00 3.07 bought 15:50 4.17 x10: -1,100 (-0.24% of wheel equity)
shell shorts book: peak gross 1.66 since 2020 (sleeve scaled to 1 at that peak)

check: S.G rebuilt from stack_equity.csv, max |diff| 8.56e-03, mean |diff| 1.02e-05

== main strategy (unlevered idle-capital-to-stack mix)
row                                full CAGR / Sharpe / DD | IS | OOS | ex-2020 | ex best 10 days of the mix | CAGR by year [2020, 2021, 2022, 2023, 2024, 2025, 2026]
stack alone                         42.1% 2.56 -11.0% | IS  42.9% 2.70  -7.0% | OOS  41.1% 2.40  -9.3% | ex-2020  38.2% 2.45 | ex best 10 days  34.3% 2.29 | +73% +15% +60% +34% +4% +62% +67%
MAIN (max CAGR, IS Sharpe >= 3.1)   67.3% 2.97 -12.5% | IS  77.4% 3.10  -9.4% | OOS  55.3% 2.80 -12.5% | ex-2020  57.4% 2.81 | ex best 10 days  55.0% 2.71 | +159% +26% +70% +90% +36% +70% +62%
    MAIN worst week -7.52 (2024-04-19)
    (stack_equity.csv predates the 2026-12-23 15:50 bug-fix reruns; the rerun live stack below is the like-for-like baseline)

-- live stack (7 DTE at 15:50)
  stack stream alone                36.1% 2.19 -11.0% | IS  39.3% 2.38 -11.0% | OOS  32.0% 1.95 -10.4% | ex-2020  32.3% 2.10 | ex best 10 days  28.4% 1.89 | +66% +15% +56% +30% +8% +67% +27%
  main weights                      63.2% 2.77 -13.0% | IS  75.0% 2.95 -12.2% | OOS  49.2% 2.51 -13.0% | ex-2020  53.8% 2.62 | ex best 10 days  51.5% 2.50 | +149% +25% +70% +87% +40% +78% +33%
    worst week -9.83 (2024-04-19)
  refit                             52.0% 2.85 -11.0% | IS  61.7% 3.10 -10.3% | OOS  40.4% 2.50 -11.0% | ex-2020  44.5% 2.72 | ex best 10 days  42.8% 2.59 | +118% +22% +64% +65% +29% +67% +28%
    worst week -8.50 (2024-04-19)
    refit overlays: shares 60%, buyback 16%, noise long 12%, bull call 4%, btc sleeve gated 12%, btc sleeve 16%, btc capitulation 26% | stack weight mean 67% (main 73%)

-- expiry picker, every put sale
  stack stream alone                29.3% 1.76 -13.2% | IS  22.9% 1.43 -13.2% | OOS  38.0% 2.18  -9.9% | ex-2020  24.8% 1.59 | ex best 10 days  22.0% 1.44 | +66% +4% +13% +23% +7% +64% +50%
  main weights                      55.9% 2.45 -12.7% | IS  57.4% 2.34 -12.2% | OOS  54.0% 2.64 -12.7% | ex-2020  45.9% 2.23 | ex best 10 days  44.7% 2.17 | +149% +16% +28% +79% +41% +74% +48%
    worst week -9.48 (2024-04-19)
  refit (IS Sharpe 3.1 infeasible: max Sharpe)  20.9% 2.68  -5.0% | IS  22.6% 2.75  -5.0% | OOS  18.7% 2.59  -4.8% | ex-2020  17.9% 2.51 | ex best 10 days  16.9% 2.42 | +44% +10% +16% +26% +14% +25% +17%
    worst week -3.61 (2024-04-19)
    refit overlays: shares 30%, buyback 4%, noise long 34%, bull call 2%, rsi2 32%, btc sleeve 12%, btc capitulation 10% | stack weight mean 25% (main 73%)

-- expiry picker, Friday sales only
  stack stream alone                33.1% 2.06 -13.6% | IS  42.0% 2.50 -11.0% | OOS  22.4% 1.48 -13.6% | ex-2020  29.0% 1.94 | ex best 10 days  25.7% 1.75 | +66% +17% +59% +36% +13% +41% +16%
  main weights                      59.6% 2.65 -13.4% | IS  77.3% 3.02 -12.2% | OOS  39.3% 2.11 -13.4% | ex-2020  49.9% 2.48 | ex best 10 days  48.1% 2.38 | +149% +27% +72% +92% +45% +53% +21%
    worst week -9.46 (2024-04-19)
  refit                             56.5% 2.69 -13.4% | IS  73.3% 3.10 -11.7% | OOS  37.2% 2.10 -13.4% | ex-2020  47.3% 2.52 | ex best 10 days  46.1% 2.42 | +140% +26% +70% +85% +40% +53% +21%
    worst week -9.30 (2024-04-19)
    refit overlays: shares 72%, buyback 18%, bull call 4%, btc sleeve gated 12%, btc sleeve 20%, btc capitulation 40% | stack weight mean 76% (main 73%)

-- Friday put at 11:00
  stack stream alone                33.8% 2.05 -11.1% | IS  38.3% 2.34 -11.1% | OOS  28.1% 1.70 -10.4% | ex-2020  29.7% 1.94 | ex best 10 days  26.3% 1.75 | +66% +16% +49% +31% +12% +64% +15%
  main weights                      60.8% 2.66 -13.0% | IS  74.3% 2.93 -12.3% | OOS  44.9% 2.28 -13.0% | ex-2020  51.1% 2.49 | ex best 10 days  49.2% 2.39 | +150% +26% +65% +88% +45% +74% +20%
    worst week -9.82 (2024-04-19)
  refit                             47.4% 2.76 -10.4% | IS  57.5% 3.10  -9.8% | OOS  35.3% 2.29 -10.4% | ex-2020  40.5% 2.62 | ex best 10 days  38.8% 2.49 | +107% +21% +58% +62% +30% +63% +17%
    worst week -8.05 (2024-04-19)
    refit overlays: shares 60%, buyback 16%, noise long 16%, bull call 4%, btc sleeve gated 12%, btc sleeve 12%, btc capitulation 26% | stack weight mean 64% (main 73%)

-- expiry picker + Friday put at 11:00
  stack stream alone                33.1% 1.98 -14.0% | IS  28.2% 1.78 -14.0% | OOS  39.8% 2.22 -10.2% | ex-2020  29.0% 1.85 | ex best 10 days  25.8% 1.67 | +66% +3% +26% +31% +10% +65% +51%
  main weights                      59.3% 2.58 -12.9% | IS  63.1% 2.56 -12.3% | OOS  54.6% 2.63 -12.9% | ex-2020  49.5% 2.39 | ex best 10 days  47.9% 2.31 | +150% +15% +40% +89% +43% +75% +48%
    worst week -9.67 (2024-04-19)
  refit (IS Sharpe 3.1 infeasible: max Sharpe)  19.5% 2.80  -4.6% | IS  21.6% 2.99  -4.6% | OOS  16.9% 2.55  -4.3% | ex-2020  17.1% 2.67 | ex best 10 days  15.8% 2.56 | +38% +9% +19% +24% +12% +23% +16%
    worst week -3.28 (2024-04-19)
    refit overlays: shares 26%, buyback 4%, noise long 36%, bull call 2%, rsi2 34%, btc sleeve 10%, btc capitulation 6% | stack weight mean 22% (main 73%)
```
