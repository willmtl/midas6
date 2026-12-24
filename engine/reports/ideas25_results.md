# Results: the 25 new ideas (2026-12-24)

Ideas: [new_ideas_2026-12-24.md](new_ideas_2026-12-24.md). Code: `engine/experiments/ideas25/` (`_h.py` lean harness,
`feats.py` features, `gates.py`, `struct1.py`, `struct2.py`, `stack25.py`, `leg_dump.py`). Raw output:
`ideas25_gates.txt`, `ideas25_struct1.txt`, `ideas25_struct2.txt`, `ideas25_stack25.txt`.

Setup. Lean harness: QQQ 15:50 chains (`chain_1550`), own Black-Scholes IV/delta, parity spot, fills mid -/+ 0.25 x
spread, $0.65 a contract, cash settlement on the unadjusted close. Base leg = weekly 0.20-delta put, Friday 15:50, 7 DTE:
9.44 / 1.44 / -9.14 (CAGR / Sharpe / maxDD, weekly, 1x notional), IS 2020-23 Sharpe 2.15, OOS 2024+ 0.67, n 365.
Gates: IS terciles pick the bucket to skip, OOS judges. Stack-level ideas (13, 14, 15, calendar gates) run on the live
stack's own legs (`stack_iter_check.py` namespace dump), baseline "A+3D take 4x, wait".
shortcut: the lean harness is standalone legs; anything that survives here still needs a stack run.

## Verdicts

| # | Idea | Verdict | Key numbers (OOS 2024+ unless said) |
|---|------|---------|------|
| 1 | Fixed-premium strike | Refuted | 0.75x / 1x / 1.25x of IS median credit: Sharpe all 1.11 / 1.14 / 1.15 vs 1.44; OOS 0.40 / 0.48 / 0.55 vs 0.67 |
| 2 | Broken-wing put butterfly vs 2/8% put spread | Refuted as replacement | BWB near free (total -0.35% vs -27.1% of spot over 2020-26) but does not hedge: corr with weekly put +0.01 (spread -0.62); put+hedge worst 5 weeks -30.1% vs -15.6% with the spread. 2022: BWB +2.8% vs spread +9.3% |
| 3 | Deep-ITM call instead of assigned shares | Refuted | 0.85-0.90 delta ~45 DTE call costs 111bp extrinsic; call minus shares per 28 days mean -46.5bp, median -66.5 (IS -52, OOS -38). Pays only when QQQ falls >5% |
| 4 | In-the-money (0.70-delta) covered call after assignment | Mixed, not adopted | Wheel sim: 0.70 vs 0.50 call: all 9.32/1.31/-9.93 vs 9.14/1.01/-12.07, but gain is IS (1.63 vs 1.10); OOS 0.94 vs 0.90 Sharpe, CAGR 7.11 vs 8.02. Kill condition hit: episode P&L mean -0.71% vs -0.66%, worst episode -6.98% vs -5.37% |
| 5 | Variance-swap VRP gate | Refuted | Low-VRP tercile best IS, worst OOS; skip IS-worst: OOS Sharpe 0.27 vs 0.67 |
| 6 | GARCH(1,1) forecast vs implied | Refuted (weak) | Non-monotone terciles; skip middle bucket OOS 0.87 vs 0.67 with same P&L, not a rule |
| 7 | Hidden Markov regime | Refuted | Gated OOS Sharpe 0.03 |
| 8 | CUSUM change-point | Refuted | Only-in-alarm weeks OOS Sharpe 1.65 but loses most P&L (3.9% vs 14.4%) |
| 9 | Vol-of-vol gate | Refuted | Weekly put: OOS Sharpe 0.09 vs 0.67. Live calendar, skip top tercile: stack OOS 2.08 vs 2.17 |
| 10 | Sticky-strike vs sticky-delta | Measured: neither, vol rises on down days | ~30 DTE, day over day: on <= -2% days fixed-strike IV +1.1 (IS) / +2.1 (OOS) vol points, ATM IV +3.5 / +4.2 = 1.6x / 2.1x what sticky-strike predicts. Fixed-strike IV goes up, not flat: no case for a shifted-strike calendar rule |
| 11 | Skew steepening entry | Refuted | OOS Sharpe -0.03 |
| 12 | Semivariance ratio delta selector | Refuted | OOS Sharpe 0.54 vs 0.67 |
| 13 | Half-Kelly per leg | Refuted | Half-Kelly pins wheel and held-shares put spread at the 2x cap: it is just leverage. From 2022-03: 96.36 / 2.01 / -23.91 vs 46.19 / 2.42 / -10.94; cap 1.5: 67.87 / 2.01 / -18.39. OOS Sharpe 1.92 vs 2.17. Kill met (DD far worse) |
| 14 | Leg correlation / drawdown attribution | Measured, no cut | Weekly corr wheel~held-shares put spread +0.63 all, +0.55 in worst-10% weeks; wheel~monthly put spread -0.61 all, -0.93 worst weeks (the hedge works when needed). Worst-10% weeks: wheel -70.6%, held put spread -18.0%, calendar -14.6%, monthly put spread +11.5%. Every drawdown < -3% is wheel-led (2024-04 -10.94%: wheel -7.07, held spread -4.76, calendar -1.79, monthly +2.80). Largest marginal contributor after the wheel = held-shares put spread; cutting it to 0.5x: 42.10 / 2.34 / -8.47 (already in stack_iter_check), same Sharpe, lower CAGR |
| 15 | Volatility-managed stack (Moreira-Muir) | Refuted | Scale by IS-median / trailing 21d vol: cap 1.5 32.99 / 2.30 / -9.22, cap 2 34.92 / 2.31 / -10.17 vs 46.26 / 2.34 / -10.94; OOS Sharpe 2.13-2.15 vs 2.17; normalised to mean scale 1: 2.30-2.31. Lower DD only by holding less |
| 16 | Turbulence gate | Refuted | OOS Sharpe 0.44 |
| 17 | Absorption ratio gate | Refuted (weak) | Skip middle bucket OOS 1.06, sum 11.8% vs 14.4%, worst -3.44 vs -6.72; non-monotone |
| 18 | Weekend theta | Keep Friday entries | Monday 4-DTE entry: 0.78 Sharpe all, OOS 0.03. Short-put mark P&L per span: weekend +6.8bp IS / +6.7bp OOS vs weekday +4.9 / +0.6: weekend decay is not priced away |
| 19 | Quarterly witching weeks | Count only, no rule | Witching expiry weeks n 27: mean +29.6bp, median +35.6, hit 89%, worst -2.09% vs other weeks mean +16.8, median +34.1, worst -7.31%. Medians equal; gap is tail luck of n 27. No mechanism |
| 20 | Nasdaq-100 reconstitution | Count only, no rule | Dec witching weeks n 7 (worst -0.41%), week after n 7 all positive; 2023 special rebalance weeks +28, +34, -78bp. Too few events |
| 21 | Leveraged-ETF close flow | Refuted | Proxy = sign of day move to 15:30 (no AUM fetched). 15:30->close in flow direction, 1-2% days: IS +1.2bp, OOS -5.2bp (hit 40%); >2% days IS +6.6bp, OOS +0.6bp. No continuation OOS; does not change the 15:30 calendar timing |
| 22 | Mega-cap earnings clusters | No rule | 3+ top-8 reports in the week: put IS mean +30.4bp (n 17), OOS +34.5bp (n 12), worst -1.57 / -0.12%; IV/RV median 0.96 / 1.09 (implied is fair, not rich). Not worse; no reason to skip. Calendar: stack section |
| 23 | Buyback-blackout share | Refuted (weak) | IS terciles degenerate (cuts 0.25/1.00); b0 vs b1 no consistent ordering IS vs OOS |
| 24 | Meta-labeling (logistic, walk-forward) | Refuted | Skips have the base loss rate: OOS skipped 52 weeks = 6 losers + 46 winners (12% vs 13% base); gated OOS 2.66/0.44 vs 4.57/0.66 |
| 25 | Conformal strike | Mixed, park | alpha 0.03: OOS Sharpe 1.20 vs 0.67, DD -3.82 vs -9.14, but CAGR 4.2 vs 9.4 (delta ~0.055); alpha 0.10: all 1.45 Sharpe, OOS 0.87, DD -6.79, CAGR 8.17. It is a lower-delta put in disguise; needs a wheel rerun inside the stack to judge |

## Stack section (live stack legs, `ideas25_stack25.txt`)

Base here = `G['A+3D take 4x, wait']` over the full dump window: 46.26 / 2.34 / -10.94, IS 2.47, OOS 2.17, Sharpe 2.17
without the top 2 months (the 44.90 / 2.36 / -10.98 baseline is the same curve cut to the 15:50 wheel sessions).

Calendar gates on the live 3x weekly double calendar (skip the week's calendar when the entry-Friday feature is in the
IS-worst tercile; stack OOS Sharpe vs 2.17, CAGR vs 43.40): variance risk premium 2.19 / 41.55, GARCH ratio 2.14,
HMM 1.99, CUSUM 2.14, vol-of-vol 2.08, skew change 1.99, semivariance 2.15, turbulence 1.99, absorption ratio 2.14,
witching weeks 2.15, earnings-cluster weeks (skip 0-report weeks) 2.13 / 39.72 with DD -9.29. None beats the base OOS
beyond noise and all but one lose CAGR: no calendar gate adopted. The lean calendar (K in `ideas25_gates.txt`) loses
money and is not the live calendar; its gate rows are superseded by these.

## Takeaways

- 0 of 25 ideas beat the live stack. Every gate tried (12 features) fails out-of-sample on both the weekly put and the
  live calendar.
- Worth a later stack run: conformal strike (25) and ITM 0.70-delta covered call (4) both cut drawdown in the lean
  harness, but both trade return for it and neither improves OOS Sharpe clearly.
- Measurements kept: down days are not sticky-delta (10); weekend spans carry the theta (18); wheel and held-shares put
  spread co-move (+0.55 in bad weeks) while the monthly put spread offsets the wheel (-0.93) (14).
