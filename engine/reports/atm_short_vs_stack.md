# ATM-offering 8-K short vs live stack (2026-12-23): small add, post-hoc cell, not a path to 4

Script: `engine/experiments/swing_wheel/merger_arb.py` (side -1 run; 20%/yr borrow on full exposure; EDGAR cache copied from worktree rotation-9kg-5557). CAGR/Sharpe/MaxDD | IS 2020-23 | OOS 2024+, ex = excess-of-bills Sharpe.

```
"at-the-market offering" side -1 events 2097
  ('all', 5)     alone  -8.44/-0.19/-67.85 ex -0.29 | -15.71/-0.48/-67.85 ex -0.55 |   1.91/ 0.21/-31.73 ex  0.05 corr -0.16
     stack+0.2x         42.61/ 2.26/-11.02 ex  2.08 |  42.38/ 2.31/-10.78 ex  2.19 |  42.92/ 2.20/ -9.95 ex  1.95
     stack+0.4x         39.95/ 1.96/-19.73 ex  1.79 |  37.71/ 1.89/-19.73 ex  1.78 |  42.90/ 2.04/-10.70 ex  1.81
  ('all', 21)    alone  -1.26/ 0.14/-71.83 ex  0.06 | -14.35/-0.26/-71.83 ex -0.31 |  18.71/ 0.66/-46.16 ex  0.54 corr -0.22
     stack+0.2x         45.55/ 2.39/-11.65 ex  2.21 |  43.52/ 2.36/-11.65 ex  2.24 |  48.23/ 2.43/-10.49 ex  2.18
     stack+0.4x         45.46/ 2.06/-20.47 ex  1.90 |  39.64/ 1.86/-20.47 ex  1.76 |  53.36/ 2.30/-13.79 ex  2.08
  ('all', 63)    alone -15.06/-0.24/-82.78 ex -0.32 | -11.14/-0.11/-66.96 ex -0.16 | -19.89/-0.41/-63.18 ex -0.53 corr -0.26
     stack+0.2x         41.51/ 2.24/-10.94 ex  2.06 |  44.90/ 2.41/-10.20 ex  2.29 |  37.23/ 2.03/-10.94 ex  1.77
     stack+0.4x         37.40/ 1.76/-17.64 ex  1.60 |  42.20/ 1.90/-17.64 ex  1.80 |  31.42/ 1.56/-14.35 ex  1.33
  ('small', 5)   alone -10.42/-0.51/-65.97 ex -0.68 | -13.66/-0.79/-54.74 ex -0.90 |  -6.04/-0.22/-35.23 ex -0.43 corr -0.11
     stack+0.2x         41.39/ 2.21/-11.13 ex  2.03 |  42.37/ 2.32/ -6.94 ex  2.20 |  40.14/ 2.08/-10.45 ex  1.83
     stack+0.4x         37.78/ 1.96/-12.43 ex  1.79 |  37.94/ 2.02/-10.90 ex  1.91 |  37.58/ 1.89/-12.43 ex  1.65
  ('small', 21)  alone  13.16/ 0.53/-55.64 ex  0.45 |  10.07/ 0.46/-55.64 ex  0.40 |  17.30/ 0.62/-42.96 ex  0.51 corr -0.15
     stack+0.2x         49.38/ 2.49/-12.18 ex  2.31 |  50.48/ 2.61/ -8.71 ex  2.49 |  47.98/ 2.35/-12.18 ex  2.10
     stack+0.4x         53.26/ 2.26/-16.83 ex  2.12 |  53.64/ 2.36/-15.05 ex  2.26 |  52.76/ 2.16/-16.83 ex  1.95
  ('small', 63)  alone  -5.68/ 0.05/-76.08 ex -0.03 | -14.01/-0.18/-76.08 ex -0.23 |   6.32/ 0.35/-39.70 ex  0.24 corr -0.21
     stack+0.2x         44.51/ 2.31/-13.12 ex  2.13 |  44.05/ 2.36/-13.12 ex  2.24 |  45.10/ 2.25/-12.41 ex  2.01
     stack+0.4x         43.24/ 1.89/-24.55 ex  1.75 |  40.50/ 1.81/-24.55 ex  1.72 |  46.87/ 1.99/-17.09 ex  1.78
```

2097 events. Alone every cell has Sharpe <= 0.53 and drawdowns -32% to -83%. Only small/21 (the cell chosen after seeing 2021+ in the 2026-12-16 lead) helps: stack + 0.2x 49.38 / 2.49 / -12.18, IS 2.61, OOS 2.35 vs stack 2.36 (2.53 / 2.17). Post-hoc pick, hard borrow on small caps, -56% standalone DD: +0.13 Sharpe at best. 'per share in cash' merger phrase not run (EDGAR HTTP 500 past the first months).
