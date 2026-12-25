# Sharpe-3 round 48: noise-band momentum + short sleeve on the reference mix (log 217)

Script `backend/sharpe3_round48.py`. Reference mix (turbulence-gated four-signal portfolio + .5 earnings yield) IS 3.17 / OOS 2.82 / no-10-best 2.41.
Added: QQQ noise-band momentum (`noise_band_QQQ.pkl` 'r', hourly 1x, 1 bp a side; alone IS 0.52 / OOS 1.05, corr with reference 0.03) and the
stock offering + reverse split (10% stop) short sleeve (log 215). Both at 10% IS vol, weights IS-picked on a 0.1 grid.

| mix | w short / noise | IS | OOS | no-10-best | 2025+ |
|---|---|---|---|---|---|
| + noise band | 0 / .3 | 3.19 | 2.93 | 2.54 | 3.52 |
| + noise band, its top 5% days removed | 0 / .3 | 2.77 | 2.73 | 2.31 | 3.28 |
| + short sleeve + noise band (IS-picked) | .8 / .2 | 3.48 | **3.28** | 2.90 | 3.93 |
| same, fixed noise .5 | .8 / .5 | 3.45 | 3.33 | 2.95 | 3.89 |
| same, noise band top 5% days removed | .8 / .2 | 3.20 | 3.16 | 2.78 | 3.78 |
| same, short sleeve best 5% events removed | .8 / .2 | 3.24 | 2.61 | 2.19 | 3.13 |
| same, both tails removed | .8 / .2 | 2.97 | 2.49 | 2.07 | 2.97 |

Verdict: new best headline (OOS 3.28-3.33), and the noise band survives losing its top 5% of days (OOS 3.16 in the full mix). The short sleeve
is still the fragile part: without its best 5% of events the mix drops to 2.61, below the reference. Not a robust Sharpe 3. Status: lead
(noise band sleeve on paper already, short sleeve on paper since 2026-12-25). By year in the .txt (2024 weakest).
