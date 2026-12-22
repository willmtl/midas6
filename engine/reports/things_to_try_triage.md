# things_to_try.md triage (2026-12-22)

Scope: the 99 unticked lines of `docs/things_to_try.md`, except items 47-58 (ThetaData session owned elsewhere).
Pass rule: same sign and |t|>2 in IS 2020-23 and OOS 2024+, plus BH q<0.10 across the item's tests. PIT top-500 universe, delisted names kept, last full month Nov 2026.

Counts: (a) already answered or partly answered 10 · (b) run now 16, plus 4 studies and 9 tooling lines in the second pass (below) · (c) blocked 30 (21 of them need ThetaData chains) · excluded 47-58.

## (b) Run now

| item | result | report |
|---|---|---|
| 11 failed breakdown | refuted; x21 -1.3 / -0.1 (t -0.4/-0.1) | [ttt_11](ttt_11_failed_breakdown.md) |
| 12 bad-news immunity | refuted; x21 -0.10 / -0.63 | [ttt_12](ttt_12_bad_news_immunity.md) |
| 13 good-news rejection | refuted; x21 +1.18 (t 2.0) / -0.18 | [ttt_13](ttt_13_good_news_rejection.md) |
| 14 second wave | refuted; x21 -2.1 (t -1.2) / +0.87 (t 1.2) | [ttt_14](ttt_14_second_wave.md) |
| 15 quiet accumulation | refuted; rising volume slightly less expansion, no direction | [ttt_15](ttt_15_quiet_accumulation.md) |
| 16 panic RS | inconclusive; 17 episodes, 3 OOS | [ttt_16](ttt_16_panic_rs.md) |
| 17 former leader | refuted; x63 -0.5 / -7.9 (t -2.35), q 0.14 | [ttt_17](ttt_17_former_leader.md) |
| 18 fundamental accel | refuted; accel Q5-Q1 x21 +0.60 (t 1.3) / -0.11 | [ttt_18](ttt_18_fundamental_accel.md) |
| 23 staggered rotation | no return gain; removes anchor luck | [ttt_23](ttt_23_staggered_rotation.md) |
| 24 ranking confidence | turnover cut 10.9x to 3.5x (ETF), 11.7x to 6.6x (stocks) at no significant cost | [ttt_24](ttt_24_ranking_confidence.md) |
| 31 news vs price | refuted; gap Q5-Q1 not significant at 1-63 sessions | [ttt_31](ttt_31_news_vs_price.md) |
| 35 earnings quality | weak; x63 -1.2 (t -3.3) / -0.9 (t -2.5) nominal pass, fails non-overlapping subsamples; value veto no pass | [ttt_35](ttt_35_earnings_quality.md) |
| 39 recovery sequencing | refuted; order correlation -0.43..0.3; walk-forward +0.74 pt over 4 episodes | [ttt_39](ttt_39_recovery_sequencing.md) |
| 46 signal expiration | inconclusive; delays 1/3/5 no change, base signal weak IS | [ttt_46](ttt_46_signal_expiration.md) |
| 62 announcement times (stock part) | wrong window: median 3-4 pt reaction error, about 50% sign flips | [ttt_62](ttt_62_announcement_timing.md) |
| 68 post-earnings vol (stock part) | rv20 inflated median 3% (p90 55%) for exactly 20 sessions; EWMA 9.6% to 2.7% by k=20 | [ttt_68](ttt_68_post_earnings_vol.md) |

## (a) Already answered or partly answered (RESEARCH_LOG.md line refs)

- 3 market similarity: market diary, 2026-12-18 entry (partial).
- 5 institutional accumulation: insider cluster buying (5124), FINRA short volume (4927) and dark pool (8351), all refuted (partial).
- 6 counterfactual: flagship entry delay (5512) and rebalance timing (380) (partial).
- 11 baseline: 52-week low (~8261) and xs_buy_lows (~8340); 15 baseline: NR7 (7682), VCP/volume (4771).
- 18: mega-cap revenue growth (3816) (partial). 23: staggered HA rotation (3222) (partial). 35: accruals (3581) (partial).
- 33 buybacks: 8-K buyback announcements refuted (8599); completion-history scoring not done (no program-completion data).
- 38/29: industry momentum and lead-lag, 2026-12-15 (partial). 39: mag7 days-to-regain (~10580) (partial).
- 40: whole-contract rounding (~12829) (partial, replay needs chains). 42: NT 10-K / NT 10-Q refuted (5260, 8539).
- 45 capacity: flagship capacity work (2345, 3113), answered. 59: bug sweep (6533) (partial).

## (c) Blocked: missing input

- 1, 2, 25, 26: no stack/wheel equity curves or position histories locally; the wheel needs chains.
- 4, 60: live order, quote and rejected-order logs. 7: option deltas and ETF constituent history.
- 5 (rest), 36: dark-pool/13F/short-interest tables empty. 27: secfiling empty. 28: no estimate history. 30: newsitem empty. 34, 42 (guidance part): no guidance data.
- 29, 44: no supplier-customer links. 32: no calendar snapshots. 37: synchronized executable quotes and borrow. 38: no sector membership history. 43: no debt-maturity schedule.

**Needs ThetaData option chains:** 19, 20, 21, 22, 40 (replay), 41, 47-58, 61, 63, 64, 65, 66, 67, and the option parts of 62 and 68.

## Second pass (formerly "not done")

| item | result | report |
|---|---|---|
| 3 market similarity (full) | refuted; 0/12 analog-session tests pass (12-feature daily market state, nearest past sessions vs unconditional) | [ttt_3](ttt_3_market_similarity_full.md) |
| 6 counterfactual (flagship) | the timing is not luck: delay 1/5 days OOS -1.1/-1.6 pp/month (t -1.95/-1.25) vs IS ~0; SPY instead -3.2/-5.8 (pass); ETF-only fails IS. Wheel part blocked (chains, fill logs) | [ttt_6](ttt_6_counterfactual.md) |
| 8 registry | `backend/ttt_registry.py` + `engine/registry/studies.jsonl` (11 studies); old put-sale studies findable but none records commit, data version or variant count | [ttt_8](ttt_8_registry.md) |
| 9 semis earnings contagion | same-day peer move passes (simultaneous, not tradable); the 5/21-day drift fails (equip d21 t -0.96/-1.05, chips -0.05/-1.09) | [ttt_9](ttt_9_earnings_contagion.md) |
| 10 briefing | `backend/ttt_10_briefing.py`: flags 5 stale inputs on 2026-12-22; live positions not available | [ttt_10](ttt_10_briefing.md) |
| 59 corporate actions | DB-adjusted = raw re-adjusted (rank corr 0.98-0.99, same verdicts); raw unadjusted flips IS signs; $5 filter needs the traded price; 0/104 unadjusted splits in the DB | [ttt_59](ttt_59_corporate_actions.md) |
| engineering (7 lines) | runner + variant tracking (registry), duplicate-script audit (root is authoritative), root README, engine README section, `forward_marks.py`, `test_ttt_regressions.py` | [duplicates](ttt_eng_duplicate_scripts.md) |
