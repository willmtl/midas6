# Idea 57: lower put delta, not size, after a bad main-strategy week (2026-12-26)

Scripts: `engine/experiments/ideas100c/stack_var.py` VAR=badwk (BW = -0.02 / -0.03 / -0.04, TAGX _m2 / _m3 / _m4; live stack rerun,
15:50 quotes) and `engine/experiments/ideas100c/n57_badwk.py` (MODE=dump writes the baseline main strategy's daily return; the default
mode swaps each stack run into the main strategy at the main weights, as `n_putleg.py` does). Docker, `deck-stack exec backend`.

Rule: if the main strategy's last 5 sessions returned less than -2 / -3 / -4%, the stack's Friday put is sold at 0.12 delta instead of
0.20. Same size. Shortcut: the trigger uses the baseline main strategy's returns, not the variant's own, so the rule does not feed back.

Baseline (rerun main, main weights): 60.3 / 2.66 / -12.4; IS 2020-23 70.5 / 2.93; OOS 2024+ 48.1 / 2.29; without the top 10 days 49.9 / 2.39.

| threshold | puts at 0.12 (of ~308) | full CAGR / Sharpe / DD | vs baseline IS / OOS / ex-top10 (CAGR, Sharpe) | max use | verdict |
| --- | ---: | --- | --- | ---: | --- |
| -2% | 14 | 60.3 / 2.66 / -12.4 | -0.1/-0.00, -0.1/-0.00, -0.1/-0.00 | 98% | refuted |
| -3% | 6 | 60.3 / 2.66 / -12.4 | -0.0/-0.00, +0.0/-0.00, -0.0/-0.00 | 98% | refuted (fragile, n = 6) |
| -4% | 2 | 60.3 / 2.66 / -12.4 | -0.0/-0.00, +0.0/-0.00, -0.0/-0.00 | 98% | refuted (fragile, n = 2) |

- 5-session main return under -2 / -3 / -4% on 126 / 60 / 33 days, but only 14 / 6 / 2 of them fall on a put-sale Friday with the
  wheel flat (no assigned shares, no open put).
- Daily diff vs baseline: -2%: IS -0.17%, OOS -0.19%, without its 10 best diff days -0.99%. -3%: IS -0.06%, OOS +0.03%, -0.20% without
  the 10 best. -4%: IS -0.06%, OOS +0.03%, -0.16%.
- Max DD is unchanged at -12.4 in every row. The worst stack weeks come from puts that were already open when the bad week started.

**Verdict: refuted.** The rule fires too rarely to matter (2-14 puts in 6.8 years). Where it fires most (-2%) it costs a little in both halves.
