# Ideas 326-338: better 4% day signals for the shares leg (2026-12-27)

Source: `engine/reports/new_ideas_2026-12-27.md` (section "shares leg: 4% day signals"). Frame: the main strategy (unlevered
idle-capital-to-stack mix, overlays x0.5 after VIX/VIX3M > 1.05), baseline 60.3 / 2.66 / -12.4 (IS 2020-23 70.5 / 2.93, OOS 2024+
48.1 / 2.29, without the top 10 days 49.9 / 2.39). No margin (peak capital use printed), no shorting.

## Method
- Signals are rebuilt with features by `engine/experiments/ideas100d/swing_feat.py` (the `swing_dump.py` loop with the scanner at a 2.5%
  day floor, so sub-4% days exist for idea 326). Output: `engine/.cache/ideas100d_swing_feat.csv` (1097 rows: entry pb3 = the live 3%
  pullback within 10 sessions, plus ATR pullbacks 0.75 / 1.0 / 1.25).
- Harness `engine/experiments/ideas100d/sh.py`: shares column rebuilt from those trades plus the 3%-day trades (`swing_entry3.csv`),
  first-come 20 slots that refill after any filter. Filters drop trades before slotting; sizing rules scale a trade's P&L and capital.
- Rebuild check: the rebuilt shares column has corr 0.986 with the harness column; the rebuilt-base main strategy is 60.0 / 2.64
  (IS -0.7 / -0.05, OOS +0.0 / +0.01, without top 10 -0.6 / -0.03 vs the harness baseline). So each rule is shown against both: the
  baseline (pass criterion) and the rebuilt base (like-for-like effect of the rule).
- Controls: random removal / random resizing of the same number of trades (20 seeds), or the plain flat threshold of the same count.
- Live shares-leg trades 2020+: 162, mean +11.65%, median +15.16%, hit 83%.

## Results (deltas IS / OOS / without top 10 days, CAGR / Sharpe)

| idea | rule | full CAGR / Sharpe / DD | vs baseline | vs rebuilt base | control | verdict |
|---|---|---|---|---|---|---|
| 326 | sigma trigger: day return >= 2.0 x 60-day sd and >= 2.5% | 60.2 / 2.64 / -12.4 | +0.2/-0.01, -0.5/-0.02, -0.5/-0.02 | +0.9/+0.04, -0.5/-0.03, +0.1/+0.01 | flat 4.63% same count: +0.0/+0.00, -0.3/-0.03, -0.2/-0.01 (rebuilt) | killed (OOS down) |
| 326 | sigma 1.75 sd and >= 2.5% | 60.8 / 2.66 / -12.4 | +0.2/-0.02, +0.6/+0.03, +0.1/+0.00 | +0.9/+0.03, +0.6/+0.02, +0.7/+0.03 | random drop of 14 live: 0/20 seeds pass | **fragile**: passes only vs the rebuilt base; 40 trades changed (26 added, 14 dropped); -6.1% without its 10 best diff days |
| 326 | sigma 1.75, add-only (keep every 4% day) | 60.6 / 2.66 / -12.4 | -0.2/-0.04, +0.8/+0.05, +0.1/-0.00 | +0.5/+0.01, +0.8/+0.04, +0.6/+0.02 | | fragile, same caveat |
| 326 | sigma 2.25 / 1.5 | 59.6 / 2.62; 59.6 / 2.63 | negative | negative | | killed: not a plateau |
| 327 | ATR pullback 0.75 / 1.0 / 1.25 x ATR14 instead of 3% | 60.1 / 2.64; 59.9 / 2.64; 59.3 / 2.61 | -0.4/-0.04, -0.0/+0.00, -0.4/-0.02 (0.75) | +0.2/+0.01, -0.1/-0.01, +0.1/+0.00 (0.75) | | killed: a tie at best |
| 328 | volume >= 1.5 x 50-day average (drops 60 of 162) | 59.0 / 2.58 / -12.4 | -1.9/-0.10, -0.6/-0.06, -2.0/-0.09 | -1.3/-0.04, -0.6/-0.07, -1.5/-0.07 | random drop: -1.5/-0.08, -0.6/-0.03, -1.2/-0.06 | killed (no better than random); 1.25x and 2.0x also fail |
| 329 | close location >= 0.75 (drops 32) | 59.5 / 2.63 / -12.2 | -1.0/-0.05, -0.6/-0.02, -1.0/-0.04 | -0.3/+0.00, -0.6/-0.03, -0.5/-0.01 | random: -1.2/-0.07, -0.2/-0.01, -0.9/-0.04 | killed; 0.6 also fails |
| 330 | idiosyncratic move (ret - beta x QQQ ret) >= 4% (68 trades 2020+) | 59.3 / 2.61 / -12.4 | -0.2/-0.03, -2.0/-0.08, -1.3/-0.06 | +0.5/+0.02, -2.0/-0.09, -0.8/-0.03 | raw >= 8.6% same count: worse IS, better OOS | killed |
| 331 | QQQ red on the signal day: 1.5x slot (11 trades) | 60.2 / 2.64 / -12.5 | -0.4/-0.04, +0.1/+0.01, -0.4/-0.02 | +0.3/+0.01, +0.0/+0.00, +0.2/+0.01 | random 1.5x: 0/20 pass | killed: 11 trades, those 11 average +4.7% vs +12.2% |
| 332 | gap-built (gap >= 70% of the move) vs intraday-built (<= 30%) | drop gap-built 59.6 / 2.62; drop intraday 59.2 / 2.60; 1.25x either ~60.1 / 2.64 | all negative | ties | | killed: gap-built only 17 trades; no stable side |
| 333 | earnings within 1 session 1.25x, news-free 0.75x | 59.0 / 2.63 / -12.5 | -1.9/-0.05, -0.7/-0.02, -1.1/-0.04 | -1.2/+0.01, -0.7/-0.03, -0.5/-0.01 | earnings-only 1.25x: random 0/20 | killed: only 8 earnings-day trades 2020+, and they are the worst (+1.5% mean) |
| 334 | 252-day range position: drop bottom third / drop top third | 57.9 / 2.55; 59.9 / 2.63 | -3.6/-0.14, -1.0/-0.06, -2.6/-0.12 (bottom) | | random: 0/20 | killed: almost all signals (125 of 162) are in the bottom third, top third has 1 trade |
| 335 | lone day (<= 2 same-day signals) 1.25x | 60.3 / 2.65 / -12.5 | -0.5/-0.05, +0.4/+0.03, -0.2/-0.02 | +0.2/+0.00, +0.4/+0.02, +0.3/+0.01 | random 1.25x: 0/20 | killed: lone trades are the weak ones (+5.5% mean, 62% hit) |
| 335 | thrust day (>= 5 same-day signals) 1.25x | 60.3 / 2.59 / -12.4 | -0.3/-0.12, +0.3/+0.01, -1.1/-0.07 | +0.3/-0.07, +0.3/-0.00, -0.6/-0.05 | random: 0/20 | killed: thrust trades are better per trade (+15.1% vs +7.5%) but cluster in the same days, so Sharpe falls and capital hits 112% |
| 336 | second-day hold (day+1 close >= signal-day midpoint) | 59.8 / 2.62 / -12.4 | -0.6/-0.05, -0.5/-0.03, -1.0/-0.05 | +0.1/+0.01, -0.5/-0.04, -0.4/-0.02 | random drop of 79: -0.8/-0.05, -1.0/-0.05, -1.3/-0.05 | killed (removed and kept trades are the same quality) |
| 337 | quiet pullback (pullback volume < 0.7 x signal-day volume) | 58.0 / 2.54 / -12.4 | -3.1/-0.15, -1.5/-0.09, -3.1/-0.14 | | random: similar | killed; 0.5x keeps 9 trades, worse |
| 338 | pullback speed: fast (<= 2 sessions) 0.5x, slow (>= 5) 1.25x | 59.4 / 2.66 / -12.5 | -1.1/-0.00, -0.8/-0.01, -0.4/-0.00 | -0.4/+0.05, -0.8/-0.02, +0.1/+0.02 | fast-only 0.5x random: 0/20 | killed: fast trades are the best OOS (+14.2%, 94% hit); slow ones fail OOS (n 8, +4.9%) |

## Notes
- Signal-day features mostly sort trades in the right direction per trade (volume-confirmed kept trades +13.8% vs removed +8.0%; close
  location kept +12.7% vs +7.4%), but every filter loses CAGR in the main strategy: removed trades are still clearly positive, and the
  slots they free are refilled by later, average trades. Random removal of the same count costs about the same, so none of the filters
  adds information beyond "fewer trades".
- The sigma trigger at 1.75 sd is the only rule that is positive in IS, OOS and without the top 10 days against the like-for-like
  rebuilt base. Against the harness baseline it fails IS Sharpe (-0.02), the gain sits in its 10 best diff days (-6.1% without them),
  1.5 sd and 2.25 sd are negative, and it changes 40 trades (26 added 2.5-4% days, 14 dropped low-vol 4% days). Fragile; paper only.

## Verdict
No robust positive. 326 (sigma 1.75 sd and 2.5%) fragile, paper only. 327-338 killed. Blocked: none.

Scripts: `engine/experiments/ideas100d/swing_feat.py`, `sh.py`, `n326_338.py`, `n326x.py`. Raw output:
`engine/reports/ideas100d_out/n326_338_raw.txt`.
