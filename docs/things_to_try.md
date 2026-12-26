# Midas6 things to try

The [experiment guide](experiment_guide.md) covers all 68 entries in the same order. Each plan defines inputs, timing, comparison groups, expected outputs and checks for misleading results.

Before using flagship forward returns to evaluate these ideas, work through the [implementation audit and correction checklist](flagship_audit.md).

These are open research questions. Check the [research log](../engine/RESEARCH_LOG.md) and existing experiments before starting. Link any prior work and record what the new test would add.

## Suggested first pass

Start with the registry, then build historical comparisons, strategy health monitoring and a consolidated exposure report. Use those results to design allocation and execution experiments. Start collecting execution observations early so the sample can grow while other work proceeds.

## Research backlog

### 1. Adaptive strategy allocation

- [ ] Test whether regime and strategy health signals improve allocation across rotation, the QQQ wheel, value, momentum and cash. Freeze the allocation rule before each walk-forward window. Compare net returns, drawdown and turnover against fixed weights and equal weights at comparable risk. *Blocked: no stack/wheel equity curves locally; wheel needs chains.*

### 2. Strategy decay detector

- [ ] Extend [forward scoring](../backend/forward_score.py) to compare realized excess returns, drawdown, signal frequency, win rate and payoff distributions with historical expectations. Replay alerts on held-out periods and measure false alarms and detection delay before using them for allocation. *Blocked: no stack/wheel equity curves locally.*

### 3. Historical market similarity

- [x] Use [market diary](../engine/diary.py) features such as breadth, volatility, rates, credit spreads and sector leadership to find 20–50 similar past sessions. Use only outcomes available at the query date and space matches apart to avoid counting one episode repeatedly. **Result:** refuted. K=30 analogs at least 20 sessions apart, SPY/QQQ + FRED 1999+, pool = outcomes complete at the query: 0/12 tests pass; analog vs unconditional h20 tilt t +0.30 / -0.76, h5 skill OOS worse (t -2.14 on the 12-feature DB set). [report](../engine/reports/ttt_3_market_similarity.md), [12-feature set](../engine/reports/ttt_3_market_similarity_full.md)
- [x] Show matching dates, sample size, 5-, 20- and 60-session return distributions, adverse moves and strategy results. Compare forecast accuracy with unconditional history and simple regime buckets. **Result:** forecasts too narrow (60d outcome above the analog p90 31% IS / 19% OOS), adverse-move forecast corr -0.14 / -0.04; analog tilt Sharpe 0.15 / Omega 1.11 IS, -0.45 / 0.73 OOS vs long SPY 0.63 / 1.56 and 1.01 / 2.03; regime buckets no better. Wheel 'strategy results' need chains (not done). [report](../engine/reports/ttt_3_market_similarity.md)

### 4. Options execution intelligence

- [ ] Extend [wheel replay](../engine/live/replay.py) with observed order and quote histories. Capture submissions, modifications, cancellations, partial fills, unfilled orders and subsequent quotes. Keep simulated and observed fills separate. *Blocked: needs live order and quote histories.*
- [ ] Compare time of day, midpoint limits, repricing and skipping. Measure fill probability, premium after costs, missed trades and adverse price moves after fills.

### 5. Institutional accumulation signals

- [ ] Test whether sequences of dark pool activity, insider buying, unusual options activity, short interest changes, analyst revisions, holdings changes and price-volume divergence outperform individual signals. Use publication timestamps and remove one input at a time to measure its contribution. *Blocked: dark-pool/13F/short-interest tables empty; insider and FINRA parts refuted (RESEARCH_LOG 2026-12-15/16).*

### 6. Counterfactual portfolio simulator

- [x] Replay trades with a one-day entry delay, five extra holding days, the underlying or a benchmark substitute. Preserve cash, collateral and overlapping position constraints. Report paired return differences and check whether patterns persist in a later period. **Result:** flagship rotation book (one pot, no overlap, no leverage): delay1 -0.02 / -1.1 pp/month (t 0.06 / -1.95), hold+5 (= delay5 under the cash constraint) +0.16 / -1.6 (t 0.18 / -1.25): no pass, OOS costs larger. ETF substitute -2.8 / -5.0 pp (t -1.96 / -3.20); SPY substitute -3.2 / -5.8 (t -2.06 / -3.09, pass): the stock picks, not the sectors, carry the book. Wheel cash/collateral replay needs fill logs and chains. [report](../engine/reports/ttt_6_counterfactual.md)

### 7. Hidden portfolio exposure

- [ ] Combine direct holdings, ETF constituents and option deltas by issuer and sector. Report shared factor exposures, selloff correlations and cash needed for simultaneous assignments. Replay historical crises and hypothetical shocks across all books together. *Blocked: needs option deltas (chains) and ETF constituent history.*

### 8. Searchable research registry

- [x] Index ten existing studies first, including rejected ideas. Record hypothesis, parameters, data version, dates, Git commit, benchmark, metrics, held-out results, number of variants, limitations, verdict and links to code and reports. **Result:** `backend/ttt_registry.py`, store `engine/registry/studies.jsonl` with 11 studies (7 ttt studies + 4 put-sale studies), missing fields listed per entry. [report](../engine/reports/ttt_8_registry.md)
- [x] Try finding prior put-sale studies by overnight gap, IV and earnings exclusions. Record missing metadata before automating registration for new runs. **Result:** search finds the earnings-put, wheel earnings-exclusion, IV z-gate and overnight-gap studies; none records commit, data version, variant count or held-out result (listed as missing). [report](../engine/reports/ttt_8_registry.md)

### 9. Earnings contagion

- [x] Start with semiconductor suppliers after a major chipmaker reports. Define peer groups before each event, align release times with tradable sessions and exclude overlapping peer earnings. Measure immediate reactions, drift and reversals against sector-matched controls. **Result:** 220 reporter events (8 chipmakers, 2020-01..2026-11). Immediate co-move passes (equipment +0.40 / +1.62 pp per event signed vs tech control, t 2.4 / 4.9) but is simultaneous, not tradable. Drift after the reaction fails: equipment 21d -0.7 / -1.5 pp (t -1.0 / -1.0), chips -0.05 / -1.1; big moves the same. No tradable contagion. [report](../engine/reports/ttt_9_earnings_contagion.md)

### 10. Daily AI research briefing

- [x] Generate a premarket summary of overnight changes, regime shifts, strategy health, positions requiring review, new signals, historical matches and upcoming events. Link claims to timestamped calculations, flag stale inputs and audit a sample against the source data. **Result:** `backend/ttt_10_briefing.py` (+ test): diary, FRED, DB, flagship, newest reports, analogs, upcoming earnings, every line with its as-of date; 5 stale inputs flagged on 2026-12-22 (DB closes stop 2026-12-11, FRED 12-11/12-14); audit re-reads 6 claims, 6/6 match. Positions: no live position log. [briefing](../engine/reports/ttt_10_briefing.md)

## Additional experiments

Start with news versus price reaction and drawdown attribution. Next try staggered rotation, ranking confidence, expected move exhaustion, assignment recovery and corporate language changes, in that order.

### Equity signals

- [x] **11. Failed breakdown recovery.** Compare stocks reclaiming a 52-week low within three sessions with those that stay below it. Start both groups at the same decision time. **Result (2026-12-22):** refuted; reclaimers minus non-reclaimers x21 -1.3 IS / -0.1 OOS (t -0.4/-0.1). [report](../engine/reports/ttt_11_failed_breakdown.md)
- [x] **12. Bad news immunity.** Test whether stocks holding steady after negative news outperform peers with similar news. **Result:** refuted; misses that held steady minus misses that fell x21 -0.10 / -0.63, all abs t < 1.3. [report](../engine/reports/ttt_12_bad_news_immunity.md)
- [x] **13. Good news rejection.** Track stocks falling after positive earnings surprises for subsequent weakness. **Result:** refuted; beats that fell minus beats that rose x21 +1.18 (t 2.0) IS / -0.18 OOS, no drift lower. [report](../engine/reports/ttt_13_good_news_rejection.md)
- [x] **14. Second-wave momentum.** Compare initial breakouts with second breakouts after a rally and consolidation. **Result:** refuted; second minus first breakout x21 -2.1 (t -1.2) / +0.87 (t 1.2), sign flips. [report](../engine/reports/ttt_14_second_wave.md)
- [x] **15. Quiet accumulation.** Test whether rising volume during range compression predicts expansion and whether direction is predictable. **Result:** refuted; rising volume gives slightly less expansion (abs r21 -2.2, t -1.7 IS) and no direction. [report](../engine/reports/ttt_15_quiet_accumulation.md)
- [x] **16. Relative strength during panic.** Track recovery leadership among stocks that stay positive through consecutive market selloffs. **Result:** inconclusive; 17 SPY selloffs, only 3 OOS; held-up names x21 +0.35 / -0.6. [report](../engine/reports/ttt_16_panic_rs.md)
- [x] **17. Former leader resurrection.** Compare recovering former leaders with other rebounds after prolonged underperformance. **Result:** refuted; former leaders lag x63 -0.5 (t -0.3) / -7.9 (t -2.35), q 0.14. [report](../engine/reports/ttt_17_former_leader.md)
- [x] **18. Fundamental acceleration.** Compare changes in revenue growth with growth levels using only published results. **Result:** refuted; revenue acceleration Q5-Q1 x21 +0.60 (t 1.3) / -0.11; growth level flat too. [report](../engine/reports/ttt_18_fundamental_accel.md)

### Options

- [x] **19. Volatility surface dislocation.** Test whether outliers relative to nearby strikes and expiries normalize after spreads and fees using synchronized executable quotes. **Result:** refuted as a trade (QQQ/SPY 16:15 EOD); strike outliers >= 2 vol pts revert next session (93-97%, mid-to-mid fly P&L > 0 passes) but executable P&L after spread and fees is negative in every row (QQQ -0.29 to -1.04 $/sh, t -3 to -10 both halves); hard fly arbitrage 6 of 1.77M QQQ quotes. Outliers are the quoted spread. [report](../engine/reports/ttt_19_surface_dislocation.md)
- [x] **20. Expected move exhaustion.** Freeze the implied move at the start of each week. After an early approach to that boundary, measure continuation, reversal and volatility expansion or contraction. **Result:** refuted; 363 weeks QQQ/SPY, no test passes: after a 0.75-move touch QQQ continuation -0.06 / -0.20 moves IS/OOS (t -0.5 / -1.7), finish-beyond vs frozen-IV odds ~0; down touches lift next-week IV IS only (t 3.9 / 1.6). [report](../engine/reports/ttt_20_expected_move.md)
- [ ] **21. Earnings uncertainty transfer.** Measure changes in implied volatility for peers yet to report after a major company announces. Compare repricing with subsequent realized moves. *Blocked: needs single-stock option chains (peers' ATM IV around each mega-cap announcement); only QQQ/SPY EOD chains are cached.*
- [x] **22. Assignment recovery.** Compare immediate, delayed, partial and no covered calls after QQQ assignment. Test waiting for a positive session or normalized volatility. Track recovery time, premium, total return and forgone upside. **Result:** 46 assignments (IS 28 / OOS 18). Over 63 sessions, holding the shares returns +2.00% mean (q10 -10.95, q90 14.44, Omega 1.64). Immediate 0.50-delta calls return -1.46% (Omega 0.26): every lot is called away, and 6.02% of upside is given up for 2.56% premium. Immediate minus none: -4.6 IS / -4.0 OOS, t below -2 in both halves; passes BH. Delayed (5 sessions) and positive-session starts behave the same. The live down+intra rule is level with holding (1.91%, Omega 2.05) but recovers more slowly (median 18 sessions). No change to the live rule. [report](../engine/reports/ttt_22_assignment_recovery.md)

### Portfolio construction

- [x] **23. Staggered rotation.** Rebalance a quarter of the book in each of the first four weeks. Compare timing sensitivity, turnover, drawdown and net return with [single-date rotation](../backend/rebalance_timing_study.py). **Result:** staggered book = average of anchors (no return gain, t 1.6/0.3) but removes anchor luck (ETF IS CAGR 6.9-16.4 by anchor, staggered 11.9). [report](../engine/reports/ttt_23_staggered_rotation.md)
- [x] **24. Ranking confidence.** Keep incumbents until a challenger clears a score margin. Compare turnover savings with missed returns. **Result:** no pass; margins/buffers cut turnover 10.9x to 3.5x (ETF) and 11.7x to 6.6x (stocks) with no significant return change. [report](../engine/reports/ttt_24_ranking_confidence.md)
- [x] **25. Drawdown source attribution.** List strategy and position losses, inactive strategies, shared exposures, diversifiers and recovery time for each major drawdown. Check against the [swing study](../engine/reports/swing_calls.md). **Result:** 12 live-stack drawdowns deeper than 4% (6 IS / 6 OOS; 1x max DD -11.22% on 2024-01-04); the wheel is the largest loss in 11 of 12 (summed wheel -78.1 vs A -18.3, D -13.0, H +22.2 pts), H diversifies in 11 (corr with QQQ about -0.95), median recovery 12 sessions (max 150), consistent with swing_calls (the drawdowns are the wheel's); the deepest episode is D's, mostly one -3.42% D mark on 2023-12-27 with QQQ +0.15% (suspected calendar-mark artifact, unverified). Per-leg curves now in engine/.cache/studies/ttt_stack_legs.parquet ([ttt_stack_legs.py](../engine/experiments/ttt_stack_legs.py)). [report](../engine/reports/ttt_25_dd_attribution.md)
- [ ] **26. Capital recycling.** Measure genuinely idle capital after reserving collateral and settlement cash. Simulate temporary uses and stress concurrent assignments and withdrawals. *Blocked: no collateral/position histories locally; wheel needs chains.*

### Alternative data and news

- [ ] **27. Corporate language changes.** Compare risk disclosures and management commentary across consecutive SEC filings. Test returns after publication. *Blocked: secfiling table empty, no disclosure text.*
- [ ] **28. Analyst disagreement.** Compare rapidly widening and narrowing estimate dispersion, controlling for changes in analyst coverage. *Blocked: no analyst estimate history.*
- [ ] **29. Supply-chain propagation.** Test whether customer earnings and guidance predict supplier outcomes using relationships known at announcement time. *Blocked: no supplier-customer links.*
- [ ] **30. Market narrative lifecycle.** Define emergence, acceleration, saturation and exhaustion from news available at each date. Compare subsequent theme returns by phase. *Blocked: newsitem table empty.*
- [x] **31. News versus price reaction.** Combine items 12 and 13 with positive news followed by gains, negative news followed by losses and neutral news followed by large moves in either direction. Estimate expected reactions from prior events. Test whether the gap between expected and observed reactions predicts returns over 1, 5, 10, 21 and 63 sessions after the reaction window. Control for market, sector, volatility and earnings. **Result:** refuted; reaction-gap Q5-Q1 not significant at 1-63 sessions (best x5 t 1.9/1.5, q 0.10). [report](../engine/reports/ttt_31_news_vs_price.md)

## Experiments 32–46

Review the [wheel execution audit](wheel_audit.md) before interpreting the contract-sizing and liquidity studies.

Start with 46 to measure how quickly existing signals lose value. For each study, freeze the primary horizon and comparison before testing. Use the first tradable observation after publication, include delisted names, deduct costs and reserve a later period for confirmation. Report sample sizes and confidence intervals clustered by event date. Treat inconclusive results as open questions.

### 32. Earnings date changes

- [ ] Archive successive calendar snapshots with retrieval timestamps. Separate company-confirmed changes from vendor estimates and calendar corrections. If historical snapshots are missing, collect prospectively. *Blocked: no archived calendar snapshots.*
- [ ] Compare five-session sector-relative returns after advances, delays and unchanged dates matched on original reporting week and company size. Keep the signal only if the direction repeats outside the discovery period after excluding simultaneous guidance.

### 33. Buyback credibility

- [x] Join [8-K buyback announcements](../engine/experiments/buyback_8k.py) to the next four reported quarters of repurchase spending, issuance and split-adjusted shares. Separate companies that retire shares from those offsetting compensation. *Baseline refuted (RESEARCH_LOG 2026-12-16 8-K buyback); program-completion data missing.* **Result (Sharpe-3 round 45):** share-count shrinker book as a sleeve on the Sharpe-3 mix refuted; raw lowers OOS 3.07 to 3.06 (monthly), minus SPY alone OOS -0.67. [report](../engine/reports/sharpe3_round45_shrinker_sleeve.md)
- [ ] At each new announcement, score only previously completed programs. Compare 63-session returns with the announcement-only baseline and a trailing net-buyback-yield control. Require incremental performance beyond both.

### 34. Management forecast accuracy

- [ ] Save original revenue guidance ranges and first reported actuals on the same fiscal and accounting basis. Score the last eight completed quarters by midpoint error, range width and persistent optimism. *Blocked: no guidance data.*
- [ ] Compare drift over 21 sessions after similar guidance increases from historically accurate and inaccurate issuers. Match on analyst surprise. Drop the signal if broad guidance ranges or one industry explain the result.

### 35. Earnings quality deterioration

- [x] From as-filed statements, flag rising trailing earnings alongside declining operating cash flow. Split working-capital changes into receivables, inventory and payables. Compare the same fiscal quarters to limit seasonality. **Result:** weak; flagged minus unflagged x63 -1.2 (t -3.3) / -0.9 (t -2.5), nominal pass but fails on non-overlapping subsamples. [report](../engine/reports/ttt_35_earnings_quality.md)
- [x] Test whether a veto improves the value book over 63 sessions relative to both the unchanged book and its existing accrual factor. Track avoided losses and missed winners separately. **Result:** no pass; value-book veto +0.24 (t 1.8) / +0.14 (t 0.9); receivables/payables not in data.

### 36. Institutional exits

- [ ] Measure worsening reactions to favorable news and abnormal downside volume before the next ownership filing. Use subsequently published reductions in institutional ownership as labels, respecting filing delays and amendments. *Blocked: short-interest/dark-pool tables empty.*
- [ ] Compare prediction accuracy against volume alone. Separately measure 21-session returns starting when the price signal was known. Retain as a risk flag only if it improves both ownership prediction and downside outcomes.

### 37. Dual-class share divergence

- [ ] Map simultaneous share classes to issuers. Adjust for conversion terms, dividends and splits. Estimate each pair's normal premium from trailing observations and flag unusually wide deviations. *Blocked: needs synchronized executable quotes and borrow.*
- [ ] Measure five-session convergence using synchronized executable quotes on both legs. Include borrow availability, fees and failed fills. Reject apparent convergence driven by stale quotes or unavailable short inventory.

### 38. Sector leadership persistence

- [ ] For each leading sector, decompose the previous month's gain into the largest three contributors and the remaining historical constituents. Record equal-weight breadth alongside cap-weighted performance. *Blocked: no sector membership history.*
- [ ] Match sectors on prior momentum and volatility. Compare next-month rank retention and drawdown for narrow versus broad rallies. Require improvement over the [rotation baseline](../engine/experiments/etf_rotation_momentum.py) across multiple sectors.

### 39. Recovery sequencing

- [x] Start an episode at the first 10% benchmark drawdown and classify it using rates, credit and breadth known that day. Measure the order in which sectors regain their prior highs, including unrecovered sectors. **Result:** refuted; recovery order correlation between episodes -0.43 to 0.3. [report](../engine/reports/ttt_39_recovery_sequencing.md)
- [x] Learn sector order from earlier episodes only. On the next episode compare a fixed 63-session allocation with equal weights. Report results leaving out each crisis in turn and avoid a conclusion from a single recovery. **Result:** walk-forward top-3 +0.74 pt over 4 episodes (lost -8.6 in 2022), leave-one-out mostly negative.

### 40. Contract sizing sensitivity

- [x] Extend the [whole-contract study](../engine/RESEARCH_LOG.md) by replaying identical paths with cash just above and below each additional contract threshold. Perturb deposits, fees and assignment cash independently. **Result:** whole-contract QQQ wheel replay on the cached EOD chains (thresholds n x 100 x K0, n = 1..10, K0 = 212): moving start cash $200 across a threshold, fees 0 / 1.30, a +$1k deposit or -$1k assignment cash changes a median 2-6 of 288 orders (IS and OOS alike), and the paths fail to reconverge (10 agreeing orders) in 7-8 of 50 cases per rule; median |final equity diff| 0.48% (floor), worst assignment-cash case -2.7% and MaxDD -2.5 pts at q10. Below ~3 contracts the threshold dominates: 1 contract leaves 99% of cash idle after the first loss (CAGR 0.1%), 2 contracts 71%. [report](../engine/reports/ttt_40_contract_sizing.md)
- [x] Count changed orders, idle cash, time until paths reconverge and worst drawdown differences. Compare a fixed cash reserve with simple rounding down. Require lower sensitivity without violating collateral limits. **Result:** a fixed 5% reserve is not less sensitive than rounding down (median |final diff| 0.60% vs 0.48%, max |MaxDD diff| 4.62 vs 4.13 pts) and idles 3-5 pts more cash (n >= 5: 12-18% vs 7-15%) for slightly lower CAGR (5.4-6.0 vs 5.4-6.2%) but shallower MaxDD (-14.4 to -15.9 vs -16.5 to -17.2); round-nearest halves the worst MaxDD difference (2.30 pts) but breaks collateral on 129-170 orders per path, so it is out. Keep rounding down. [report](../engine/reports/ttt_40_contract_sizing.md)

### 41. Options liquidity deterioration

- [x] Compare bid-ask spreads with the same underlying, delta, expiry bucket and time of day over the prior month. Remove crossed and stale quotes. Separate underlying volatility from changes in option liquidity. **Result (EOD part):** wheel bucket (0.20-delta 5-9 DTE put) median relative spread QQQ 2.7%, SPY 1.6%; liquidity residual (after IV, |return|, premium) mean-reverts next session (QQQ -0.35 / -0.77 log, passes). Same-time-of-day comparison still needs intraday chains (chain_5m not cached). [report](../engine/reports/ttt_41_liquidity.md)
- [x] Test next-session realized volatility and execution cost against an implied-volatility-only model. Evaluate whether skipping unusually wide quotes improves net results after counting missed fills. **Result:** refuted for the wheel; wide QQQ residual does not predict next |r| beyond IV (t 1.2 / 2.6), half-spread cost only +0.01 / +0.03% notional higher, put P&L on wide days no different; waiting out wide days flips sign between halves (QQQ Sharpe 1.03 -> 0.32 IS, 0.62 -> 1.95 OOS). [report](../engine/reports/ttt_41_liquidity.md)

### 42. Reporting delays and withdrawn guidance

- [ ] Distinguish formal postponements, late-filing notices and guidance withdrawals from routine rescheduling in 32. Timestamp the first public notice and group repeated announcements into one episode. *Baseline NT 10-K refuted (RESEARCH_LOG 2026-12-15); guidance withdrawals need guidance data.*
- [ ] Measure 1-, 5- and 21-session downside relative to matched distressed firms. Compare a temporary exclusion with the [late filing study](../engine/experiments/late_filing.py). Require fewer severe losses after accounting for rebound opportunities.

### 43. Debt maturity pressure

- [ ] Extract debt due within 12 months, unrestricted cash, trailing free cash flow and debt coupons from published filings. Compare the uncovered maturity amount with available refinancing rates at the filing date. *Blocked: no debt-maturity schedule.*
- [ ] Match on industry, leverage and size. Compare subsequent 126-session drawdowns and equity issuance in rising and falling rate periods. Keep the measure only if it adds information beyond leverage alone.

### 44. Customer concentration

- [ ] Build dated supplier-customer links from disclosed revenue shares. Keep anonymous customers unassigned and expire stale relationships. Tag customer guidance cuts after each disclosure. *Blocked: no supplier-customer links.*
- [ ] Compare 21-session reactions among suppliers with high and low disclosed exposure to the same customer. Require a consistent relationship with exposure after sector adjustment and excluding supplier earnings dates.

### 45. Strategy capacity

- [ ] Replay frozen orders at increasing portfolio sizes using trailing dollar volume, quoted depth and participation limits. Carry unfilled quantities forward only until signal expiry and count missed trades. *Largely answered: RESEARCH_LOG 2026-12-14 flagship cost/capacity sections.*
- [ ] Plot net excess return, fill rate and days to liquidate by size. Report the first size at which net excess return disappears or the strategy cannot exit within its holding window. Repeat with lower depth during drawdowns.

### 46. Signal expiration

- [x] Replay each timestamped signal at the first executable price and after 1, 3, 5 and 10 sessions. Keep the original exit fixed in the primary test and repeat with a constant holding period to isolate entry timing. Record signals that expire before entry. **Result:** inconclusive; delays 1/3/5 no significant change, base swing-dip signal weak IS (t -0.1) / OOS +3.1 (t 2.2). [report](../engine/reports/ttt_46_signal_expiration.md)
- [x] Plot paired net excess returns, drawdowns and sample counts by delay. Estimate the last delay with positive net excess return supported by the held-out confidence interval. Mark uncertain cases unresolved and compare capacity estimates from 45 with this window. **Result:** delay 10 fixed exit +3.0 (t 2.2) IS / +0.6 (t 0.4) OOS, no pass.

## Experiments 47–52 from the overlay review

The [overlay audit](wheel_audit.md) identified cases where order timing can change what the portfolio holds. Replay these studies offline under the same cost and held-out evaluation rules as experiments 32–46.

### 47. Cost of waiting for settlement

- [ ] Compare waiting for settlement, buying back before replacement and the historical same-day overlap as a simulation-only reference. Retain intraday quotes, assignments and outstanding collateral at each decision. *Blocked: needs intraday option quotes at each decision time and the live assignment and collateral history; only 16:15 EOD QQQ/SPY chains are cached.*
- [ ] Report idle sessions, execution costs, peak obligations and next-day losses. Compare only policies that stay under the same aggregate cap. Separate near-strike expiries from comfortably out-of-the-money contracts.

### 48. Protection gaps after a missed spread purchase

- [ ] Record every intended protective spread purchase, missing leg, rejected order and first subsequent executable pair. Compare daily retries with waiting for the next scheduled trigger. Simulate consecutive outages during volatile weeks. *Blocked: needs order and rejection logs plus intraday quotes of both spread legs (to measure unprotected hours); none archived.*
- [ ] Measure unprotected hours, worst market move during each gap, hedge cost and portfolio drawdown. Retain retries if they improve held-out downside protection after costs.

### 49. Take-profit sensitivity to actual debit

- [ ] For each spread retain the original midpoint, average fill, commissions and exit quotes. Compare the 4x midpoint trigger with 4x actual all-in debit using executable closing proceeds. *Blocked: needs fill records (average fill, commissions, partial fills) per spread; only EOD paper marks exist.*
- [ ] Count disagreeing exits and compare realized profit, holding time and drawdowns after selling the hedge. Report partial fills separately. Label paper fills separately from observed executions.

### 50. Competition for the same contract

- [ ] Log cases where the wheel, calendar and protective spread want the same contract. Compare skipping the later trade, moving to an adjacent strike and reserving the contract for the hedge. Keep original risk limits. *Blocked: needs multi-strategy order logs (each strategy's intended contract); not archived.*
- [ ] Compare missed protection, changes in delta, execution costs and portfolio results. Reject any policy that leaves ownership ambiguous or unintentionally offsets another strategy's position.

### 51. Shortened trading sessions

- [ ] Compare the early-close skip with a simulated decision 15 minutes before the actual close and a next-session decision. Use timestamped quotes and the exchange calendar. *Blocked: needs timestamped option quotes 15 minutes before the 13:00 close (intraday chains not cached); EOD half-day pricing is in [67](../engine/reports/ttt_67_short_sessions.md).*
- [ ] Compare missed rolls, assignment exposure and execution costs with ordinary sessions matched for volatility and time to expiry. Report event counts and leave the rule unchanged if too few independent holidays are available.

### 52. Double-calendar strike substitutions

- [x] When the desired weekly strike is missing in the monthly chain, compare skipping with moving both expiries to the nearest common strike. Require identical strikes per side and a shared later expiry for both long legs. *Partial: the weekly 0.20-delta put strike is listed and quoted in the next monthly in 86% (QQQ) / 98% (SPY) of sessions ([63](../engine/reports/ttt_63_strike_pairs.md)).* **Result:** replaying the live D leg (0.15-delta double calendar, ~7 / ~30 DTE) over the cached QQQ EOD chains, the short strike is missing in the long expiry in 90 of 363 cycles (24.8%; IS 26.3%, OOS 22.7%); a nearest-common-strike substitute exists for all 90 (median move 0.31% of S), a shared later expiry for 66 (median -3 days). Substitutes earn less than exact trades (return on debit mean at mid 0.016, ex top 5 -0.003, vs exact 0.042 / 0.027; natural -0.024 strike, -0.040 expiry, OOS -0.125, vs exact -0.001) and no test passes: keep skipping. [report](../engine/reports/ttt_52_dcal_substitution.md)
- [ ] Measure changes in initial delta, debit, bid-ask cost and worst weekly loss across calm and volatile weeks. Accept substitutions only within a predefined delta tolerance and the existing debit budget.

## Experiments 53–60 from the accounting review

Read the [accounting audit](accounting_audit.md) before comparing archived and regenerated reports. Start with 59 as a deterministic control, then run 53 and 57 to quantify uncertainty in the reported figures.

### 53. Option valuation during quote outages

- [x] Measure how intrinsic-only marks change reported risk relative to executable quotes. **Result:** intrinsic marks hide the open liability, not the curve risk: on the QQQ 0.20-delta weekly put book (ask - intrinsic) is 0.25-0.31% of strike on held days and 0.66-0.72% on >= 2% drop days (passes both halves, SPY same), while vol/VaR/MaxDD stay within ~10% and Omega is overstated 0.03-0.09; executable quote missing on 1.5% of held days. [report](../engine/reports/ttt_53_intrinsic_marks.md)

### 54. Portfolio resilience to trading halts

- [x] Test whether delayed liquidation changes which strategies survive a drawdown. **Result:** yes for the set, not for the outcome: with per-leg kill switches (k = 1.5/2/3 x IS 63-day std) a 1-5 session halt cancels 1-5 stops and moves others (Jaccard vs immediate 0.43-0.81; halt-window leg P&L q10 -0.09 to -0.80%, q90 up to +0.66%), the wheel is never stopped, and stack CAGR/Sharpe/Omega stay within 44.0-45.8 / 2.18-2.30 / 1.59-1.62 (no stops 45.28 / 2.31 / 1.62; MaxDD -10.3 to -12.5 vs -11.22), IS and OOS alike. [report](../engine/reports/ttt_54_delayed_liquidation.md)

### 55. Earnings concentration across holdings

- [ ] Test whether a shared event budget reduces losses when several issuers report together. *Blocked: needs single-stock option positions and chains around earnings; the wheel holds QQQ only.*

### 56. Expiry concentration and cash demand

- [x] Compare clustered and staggered expirations while holding initial option risk approximately constant. **Result:** staggering 0.20-delta cash-secured puts across 2-4 weekly expiries cuts the peak assignment cash demand per expiry date (max 106-111% of equity clustered vs 55% / 39% / 31% staggered-2/3/4w) and slightly softens the worst weeks (worst week -7.5 vs -9.1, -6.4 vs -7.4, -6.2 vs -6.5%; in the clustered book's worst 5% weeks 0.17-0.44 pts less loss, weekly corr 0.88-0.91), but does not improve return: clustered CAGR/Sharpe/Omega 8.9/1.04/1.35 (2w), 9.1/0.97/1.34 (3w), 5.5/0.60/1.20 (4w) vs staggered 6.9/0.83/1.25, 6.4/0.75/1.24, 5.5/0.67/1.20; no paired test passes. [report](../engine/reports/ttt_56_expiry_concentration.md)

### 57. Dependence on the valuation clock

- [ ] Find out whether apparent diversification comes from pricing the two books at different times. *Blocked: needs option quotes synchronized with the stock book's 16:00 close (cached chains are 16:15 EOD only; intraday chains not cached).*

### 58. Cash-flow sequence risk

- [x] Measure whether scheduled withdrawals force position reductions during recoveries. **Result:** not more than outside them: on the live stack ($100k / $250k / $1M, 4% or 8% a year) monthly withdrawals force a contract cut or share sale on 27-41% of recovery withdrawals vs 53-64% outside (shares are held less in recoveries, 33% vs 54% of sessions); recovery to the prior peak lengthens from median 12 to 16-24 sessions (max 150 -> 190-198), every drawdown is regained; CAGR 45.3 -> 43.4 (4%) / 41.3 (8%), Sharpe 2.31 -> 2.23 / 2.14, IS and OOS alike; yearly lumps deepen MaxDD to -13.1. A one-year cash reserve removes all forced reductions for 0.8-1.8 CAGR pts. [report](../engine/reports/ttt_58_withdrawals.md)

### 59. Corporate-action invariance

- [x] Verify that economically equivalent share and price representations lead to the same research conclusions. **Result:** holds for correct representations, fails for raw. Q5-Q1 momentum / 1m reversal / 52w-high on PIT top-500, 2020+: DB split-adjusted vs raw Polygon re-adjusted with Polygon splits give the same verdicts (rank corr 0.98-0.99; one rev month off by 58 pp from a split missing in the cache); a per-ticker price rescale is exactly invariant. Raw unadjusted prices flip IS momentum (-2.2 vs +0.02 pp/month) and add +-100 pp months. DB audit: 104 split dates, 0 unadjusted jumps. A $5 filter on adjusted prices misclassifies 2.4 names a month: price-level rules must use the traded price. [report](../engine/reports/ttt_59_corporate_actions.md)

### 60. Cost of rejected orders

- [ ] Quantify how frequently order rejection changes the portfolio path and masks implementation problems. *Blocked: no rejected-order logs.*

## Experiments 61–68 on earnings and volatility

Read the [earnings and volatility audit](event_volatility_audit.md) first. Start with 61 and 62 to verify the event labels. Run 63 before interpreting 64 so both estimates use the same eligible strikes.

### 61. Earnings shock sensitivity to missing observations

- [ ] Measure how missing reaction prices affect stress estimates and position eligibility. *Blocked: needs single-stock option chains around earnings (reaction-day quotes per issuer); only QQQ/SPY EOD chains are cached.*

### 62. Uncertain announcement times

- [x] Quantify how the before-open versus after-close assumption changes event windows and simulated decisions. **Result (stock part):** wrong window gives median 3.1-4.1 pt reaction error, sign flip about 50%; larger-move inference right 70-80%; option part needs ThetaData. [report](../engine/reports/ttt_62_announcement_timing.md)

### 63. Strike availability and implied earnings moves

- [x] Test whether choosing a nearby complete call-put pair introduces bias when the closest strike is incomplete. **Result (QQQ/SPY proxy):** closest strike incomplete in <= 0.04% of session-expiries; when forced, the next complete pair biases the implied move +0.2 to +0.7% of the move (substitute above S -0.7 to -1.3%, below S +1.7 to +2.3%, passes both halves); interpolating the bracketing straddles removes it. Single-stock earnings frequencies need single-stock chains. [report](../engine/reports/ttt_63_strike_pairs.md)

### 64. Reliability of two-expiry event estimates

- [x] Determine when the two-expiry variance estimate adds predictive information beyond the first straddle. **Result (QQQ/SPY proxy):** refuted; weekly front-vs-next-weekly excess variance adds nothing to the front straddle for front-window realized variance (no split passes; OOS MSE worse, B/A 1.02 QQQ, 1.12 SPY). Earnings version needs single-stock chains. [report](../engine/reports/ttt_64_two_expiry.md)

### 65. Disagreement between American and European option models

- [x] Identify contracts where the pricing model changes strike selection or rejects an otherwise plausible signal. **Result:** only with an ex-dividend date inside the ~7-DTE window (8% of sessions): tree-with-dividends vs plain BS moves the QQQ 0.20-delta put to a lower strike in 31% (SPY 76%) and the 0.50 call in 28% (SPY 58%), IV gaps -1.1 / +0.9 vol pts (SPY -2.6 / +2.3); otherwise picks change 0.1-2%. The changed picks do not differ in P&L (t < 2). It is the missing dividend, not early exercise. [report](../engine/reports/ttt_65_american_european.md)

### 66. Volatility signal sensitivity to quote density

- [x] Test whether adding more simultaneous contracts changes a signal even when the market has not changed. **Result:** yes, modestly; same 16:15 snapshot thinned to the $5 grid or a random half of strikes: 7-DTE ATM IV unbiased (t < 1) but |diff| 0.4-0.8 vol pts (q90 0.9-1.5), z > 1 IV signal flips on 1.8-3.4% of days (passes), IV/RV > 1.2 flips 2.4-4.0%. [report](../engine/reports/ttt_66_quote_density.md)

### 67. Volatility around shortened sessions

- [x] Measure sensitivity of same-day implied volatility to the time remaining until the actual expiry cutoff. **Result:** 14 XNYS half days; T to 13:00 instead of 16:00 raises IV of half-day expiries 1.07x at 1 DTE (+1.4 vol pts), 1.01x at 7 DTE, never changes the 0.20-delta strike (0/45); market prices less variance into half-day expiries (Q 0.70 vs 1.35 at 2 DTE, passes, Thanksgiving confounded); realized half sessions no different. [report](../engine/reports/ttt_67_short_sessions.md)

### 68. Post-earnings volatility forecast recovery

- [x] Measure how long a single earnings jump distorts volatility estimates used beyond the announcement. **Result (stock part):** jump inflates 20-day vol median 3% (p90 55%) for exactly 20 sessions; EWMA 9.6% falling to 2.7% by k=20; IV part needs ThetaData. [report](../engine/reports/ttt_68_post_earnings_vol.md)

## Engineering work to support the experiments

- [x] Create a shared experiment runner that saves registry entries and reproducible results. **Done (minimal):** `ttt_registry.run()` runs a study function, stamps params/commit/data version/dates, counts variants per hypothesis and writes the entry (test: `backend/test_ttt_registry.py`). [report](../engine/reports/ttt_8_registry.md)
- [x] Compare duplicate root and backend scripts, then document the authoritative implementation for each workflow. **Done:** 91 same-named root/backend scripts; docker-compose mounts the root copy over `/app/<name>.py` for 89 of them, so the root file is authoritative (85 backend copies are empty placeholders, 4 differ and the root is the newer superset, 2 identical). [report](../engine/reports/ttt_eng_duplicate_scripts.md)
- [x] Add a root README covering architecture, data dependencies and common commands. **Done:** [README](../README.md).
- [x] Update the [engine README](../engine/README.md) to distinguish research, replay and live capabilities. **Done:** new 'Research, replay and live' section at the top.
- [x] Flag stale marks in forward scoring and distinguish missing quotes from confirmed delistings. Report sensitivity to unresolved recovery values. **Done (minimal):** [forward_marks.py](../backend/forward_marks.py) classifies each missing mark as stale / confirmed delisted (DelistedCompany) / missing and re-scores at recovery 0 / 50 / 100% of the last close; forward_score.py unchanged (test: `backend/test_forward_marks.py`).
- [x] Add regression cases for duplicate ETF picks, execution timing, financing and partial reporting periods. **Done:** [test_ttt_regressions.py](../backend/test_ttt_regressions.py), 6 cases (same ETF twice = one pick with summed weight, after-close record enters next session, event book enters the close after the signal, cash earns 0 and exposure > 1 rejected, open month flagged, partial-period metrics).
- [x] Track all tested variants per hypothesis, apply multiple-testing controls and reserve an untouched evaluation period. **Done (minimal):** registry keeps every variant per hypothesis, BH across a hypothesis family, and refuses runs that touch the holdout (2026-12-01 onward: every existing study already used data through 2026-11-30, so only forward data is untouched). [report](../engine/reports/ttt_8_registry.md)

## Options idea batch (2026-12-23)

43 options ideas pasted in five lists, all queued for testing. Rule for each: test the share/ETF effect first, and price options only if it holds IS 2020-23 and OOS 2024+ and the top events don't drive it. Ideas whose data can't be obtained are marked blocked, with what would unblock them.

### List 1
- [x] Keep upside after the +20% swing target (call or call spread with 10% of the gain). Refuted. [report](../engine/reports/swing_target_upside.md)
- [x] Sector ETF call spread when the swing slots are full. Refuted. [report](../engine/reports/swing_sector_spread.md)
- [x] IWM put-spread hedge for the washout basket. Refuted; the IWM short is better. [report](../engine/reports/washout_iwm_putspread.md)
- [x] Earnings spillover from chipmakers to peers. Refuted; peer straddles are already overpriced for their own move, the leader report adds nothing. [report](../engine/reports/earn_spillover_opt.md)
- [x] First mix: base plus the SPY bull-call spread vs T-bills and delta-matched SPY shares. Already covered: the best blend is 2.55 vs 2.46, it fails on QQQ, and the excess over delta shares is negative ungated. [report](../engine/reports/bull_call_all.md)

### List 2
- [x] HYG put spread when credit weakens before stocks. Refuted; signal does not lead QQQ. [report](../engine/reports/hyg_credit_putspread.md)
- [x] IEF after a Treasury auction surprise. Refuted. [report](../engine/reports/ief_auction_surprise.md)
- [x] Index rebalance volatility. Refuted; adds move more and long straddles beat the control, but lose after the spread IS (OOS +12.5% median on n 7); do not short adds. [report](../engine/reports/index_add_opt.md)
- [ ] Earnings moved across an expiration. *Blocked: needs point-in-time earnings-calendar revision timestamps (e.g. Wall Street Horizon).* [report](../engine/reports/earn_date_move_expiry.md)
- [x] Call spread when a swing entry gaps away. Refuted. [report](../engine/reports/swing_gap_spread.md)
- [x] Collateral priority, wheel vs swing sleeve. Refuted. [report](../engine/reports/stack_collateral_priority.md)
- [x] Price both QQQ hedges together. No change. [report](../engine/reports/stack_hedge_pair.md)
- [x] Net opposing orders across sleeves. Zero overlap. [report](../engine/reports/stack_netting.md)

### List 3
- [x] VXX puts in place of QQQ puts after a spike. Not adopted (8 events, all the gain IS). [report](../engine/reports/vxx_qqq_put_swap.md)
- [x] Put skew to rank competing 4%-day entries. Refuted; only 15 days with competing signals. [report](../engine/reports/swing_skew_rank.md)
- [x] USO second move after the EIA report. Refuted. [report](../engine/reports/eia_uso_second_move.md)
- [x] ETF creations to pick sector call spreads. Refuted at the ETF level. [report](../engine/reports/etf_creation_follow.md)
- [x] EWJ/DXJ after Bank of Japan decisions. Refuted. [report](../engine/reports/boj_ewj_session.md)
- [x] Bank capital requirement changes. Refuted; 5 releases, only the untradable overnight gap is positive, 5/20d gone (OOS -0.7/-1.1 pt). [report](../engine/reports/bank_scb.md)
- [x] RSP/SPY breadth reversal. Refuted. [report](../engine/reports/rsp_spy_breadth_reversal.md)
- [x] UUP call spreads as a dollar sleeve. Refuted. [report](../engine/reports/uup_dollar_sleeve.md)
- [x] IPO lockups sized by shares released. Refuted; largest-release third no 5d drop, 20d OOS drop matches the day-210 placebo; size doesn't rank (|rho| ≤ 0.13). [report](../engine/reports/ipo_lockup_shares.md)
- [x] Debit spreads after news halts. Refuted; up reopens fade like ordinary gaps; put debit spreads lose 75-104% of debit (legs' bid-ask ~16% of spot). [report](../engine/reports/halt_resume.md)
- [x] Follow-ups from halts/lockups: (a) stocks keep falling after a down volatility pause (~+3 pt both halves), up pauses fade 5-12 pt; needs borrow cost and fills. (b) IPO day 150 down in every size group, both halves (-1.6 to -4.3 pt); needs real lockup dates from 424B4. [halts](../engine/reports/halt_resume.md) [lockups](../engine/reports/ipo_lockup_shares.md) Options priced: refuted; pause puts cost 10.6% of spot on 11.1% width (n 14), IPO-150 put spread median -65% (event and control alike). [report](../engine/reports/put_spread_leads.md)

### List 4
- [x] Temporary put when the monthly QQQ hedge can't fill (see item above at line 185). Works; bridge put tracks the missed spread (+1.8/-0.8/-4.6 bp at 1/3/5-day delay) and covers crashes (+143 vs +96 bp on QQQ ≤ -2% windows). Adopt as an operational rule; fill-failure rate unknown. [report](../engine/reports/hedge_bridge_put.md)
- [ ] SPY options around buffer-ETF reset dates. Refuted at the share level (OOS reset-day effect negative). *Blocked part: no per-series AUM/option notional history.* [report](../engine/reports/buffer_etf_reset.md)
- [x] Leveraged-ETF (TQQQ/SQQQ) rebalance demand into the close, QQQ debit spread. Refuted; QQQ 15:30-close move signed by day direction |t| ≤ 1.1 in every bucket, no growth with move size. [report](../engine/reports/lev_etf_close.md)
- [x] Weekend IBIT put spread hedge for BTC trend exposure (prior: night_day_misc.md). Refuted; weekend tails not fatter than weekday; IBIT options only 2024-11+. [report](../engine/reports/btc_weekend_hedge.md)
- [x] XHB put spreads when the mortgage rate diverges from the 10y yield (Freddie Mac archive). Refuted; correlation +0.01, IS -0.12, OOS -0.01; subset flips by era. [report](../engine/reports/xhb_mortgage_spread.md)
- [x] Call spread after a discounted secondary offering holds above the offer price. Refuted; held-above n=134 20d excess median -72 bp; paired gap driven by single biotechs. [report](../engine/reports/secondary_above_offer.md)
- [x] Corn vs soybeans after opposite USDA ending-stock revisions. Refuted; reaction happens before the close (+65 bp), no follow-through after (5d -50 bp). [report](../engine/reports/wasde_corn_soy.md)
- [x] GDX put spread plus GLD call spread after an oil shock with gold flat. Refuted; wrong direction, GDX beats GLD after oil-up shocks. [report](../engine/reports/gdx_gld_oil_shock.md)
- [ ] Equity options after a downgrade to junk (fallen angels). *Blocked: no point-in-time rating history; needs NRSRO 17g-7 XBRL files or a ratings feed.* [report](../engine/reports/fallen_angel_options.md)
- [ ] Insurer put spreads after hurricane forecast shifts, one event per storm. *Blocked: no parsed NHC forecast-cone archive; HURDAT2 landfalls too few.* [report](../engine/reports/hurricane_insurers.md)

### List 5
- [x] Hedge the biggest single-company exposure (QQQ weight + assigned shares + swing sleeve) vs the same premium on QQQ. Refuted; name 95/85 put spread -421 pt (IS -324, OOS -97), pays only on worst 10%; mean trade +11.85% to +9.05%, 5th pct barely moves. Keep 6% slot size. [report](../engine/reports/swing_name_hedge.md)
- [x] UNG spreads after winter heating-demand forecast revisions (NOAA GEFS). Refuted; priced when published. [report](../engine/reports/ung_hdd_revision.md)
- [x] Power producers after PJM capacity auctions, one event per auction. Refuted; 7 auctions, one surprise. [report](../engine/reports/pjm_capacity_auction.md)
- [x] KRE put spread when SOFR stays above IORB, outside month-/quarter-end. Refuted on KRE; 6 episodes, KRE better after signal; real crashes had SOFR below IORB. [report](../engine/reports/sofr_iorb_kre.md)
- [x] GLD calls when Shanghai gold leads while London is flat. Refuted on GLD; IS GLD falls after Shanghai leads (-9 bp, n 81), OOS open prices ~75%. [report](../engine/reports/sge_gold_lead.md)
- [x] XRT put spreads on first-print Census inventories up / sales down vs sales only. Refuted on XRT; combined signal -0.68% vs -0.74% when sales rose, OOS n 7. [report](../engine/reports/retail_inv_xrt.md)
- [x] Accelerated buybacks ranked by initial shares delivered / float. Refuted; no IS drift. [report](../engine/reports/asr_initial_delivery.md)
- [x] Reprice rejected strategies after Penny Interval Program tick changes. Refuted; no strategy flips. [report](../engine/reports/pip_tick_change.md)
- [x] Hospital options on the CMS final Medicare rule vs the proposal. Refuted; n=7. [report](../engine/reports/cms_ipps_final_rule.md)
- [ ] Options after a contested board vote is resolved. *Blocked: no vote-outcome dataset (SharkRepellent/ISS) or hand-labelled 8-K 5.07 results.* [report](../engine/reports/proxy_contest_outcome.md)

### List 6
- [x] Enter the 4%-day swing with a cash-secured put near the entry price vs shares or a stock limit order (same cash, same exit date; missed rallies, premium, losses after assignment). Refuted; shares at next open +1840 pt vs puts +915/+1126; puts miss 58-63 of 80 big rallies, assigned left tail to -56%. [report](../engine/reports/swing_csp_entry.md)
- [x] Treasury month-end signal in IEF call spreads vs IEF shares at the same initial dollar delta (prior: [tsy_month_end](../engine/reports/tsy_month_end.md)). Refuted; ATM call median -0.41% vs shares +0.19% per $ delta, loses in 93% of months. [report](../engine/reports/ief_month_end_calls.md)
- [ ] HYG below NAV, confirmed by trades in the underlying bonds; call spreads on the discount. *Blocked: TRACE needs FINRA licence/WRDS; no HYG NAV history.* [report](../engine/reports/hyg_nav_discount.md)
- [ ] SLV options after CME silver margin hikes (announced and effective times) vs equally volatile selloffs with no margin change. *Blocked: CME notices 403; 8 hikes from news, 1 in IS.* Partial: hikes after ≥10% rallies followed by -2.6 to -28.5% next day. [report](../engine/reports/slv_margin_hike.md)
- [ ] Put spreads after expensive refinancing (new coupon vs replaced coupon, extra interest vs cash flow); cheaper refinancers as controls (related: debt-maturity item above, line 156). *Blocked: needs per-issuer new vs replaced coupon (Mergent FISD or parsed 424B).* [report](../engine/reports/refi_coupon.md)
- [x] Call spreads after a stock joins the Reg SHO threshold list vs equally shorted breakouts that did not join. Refuted as a squeeze; bearish instead: 20d excess median -15.6% (t -4.6, IS -4.1, OOS -22.0, ex-top5% -15.0), mostly days-to-cover ≤ 3; optionable ≥$10 names -5.3%. [report](../engine/reports/regsho_threshold_breakout.md)
- [ ] Railroad options when intermodal and carload traffic diverge (weekly AAR data), ranked by freight mix; vs a stock pair. *Blocked: AAR weekly per-railroad data behind JS/PDF; FRED monthly only.* [report](../engine/reports/rail_traffic_divergence.md)
- [ ] Wheel strike selector vs saved IBKR model deltas and quotes, run side by side in paper (prior: [ttt_65_american_european](../engine/reports/ttt_65_american_european.md)). Needs live data collected going forward. *Blocked: live state saves only date/action/conId/fill; needs a forward candidate-chain + modelGreeks logger.* [report](../engine/reports/ibkr_delta_replay.md)
- [x] USO futures roll: do the affected WTI maturities move during the transfer and reverse afterward; can USO options capture it after costs. Refuted; pre-2020 roll drag -5 bp/day (t -2.8) gone since the April 2020 rule change. [report](../engine/reports/uso_roll_window.md)
- [x] Same gold signal priced in GLD and IAU spreads; pick the cheaper executable spread vs always GLD (commissions, whole contracts). Done; always GLD: round trip median 0.22% vs IAU 2.57% of delta notional, IAU never cheaper. [report](../engine/reports/gld_iau_spread_choice.md)
- [x] Follow-up to the Reg SHO lead (line 355): price 30-day put spreads on optionable ≥$10 names joining the threshold list; IS/OOS, ex-top events. [prior](../engine/reports/regsho_threshold_breakout.md) Refuted: put spread median -83% (OOS 0% win), debit ~ width; the stock effect holds (short stock OOS +16%) but needs borrow data. [report](../engine/reports/put_spread_leads.md)

### List 7
- [x] Replay the whole basket through actual gap-day option repricing: historical IV, skew and spread changes from prior close to open instead of fixed IV; does the monthly hedge still cover the wheel and swing sleeve (prior: [stack_hedge_pair](../engine/reports/stack_hedge_pair.md)). Done; hedge covers only median 24% of other losses on gap-downs (shares and wheel dominate); same-IV shortcut is fine (-0.03 pt median error). [report](../engine/reports/gapday_basket.md)
- [x] SMH call spreads after TSMC monthly sales releases (seasonally strong), SMH vs QQQ control, from the first executable U.S. quote. Refuted; +31 bp 5d drift 2016-23 flips to -15 bp 2024+ (approx release dates). [report](../engine/reports/smh_tsmc_sales.md)
- [x] IBIT call spreads after a funding washout (perp funding very negative, BTC stops making new lows) vs IBIT shares and the BTC trend rule (prior: [stack_crypto_carry](../engine/reports/stack_crypto_carry.md)). Refuted; IS gain from 2020 events, 2024+ -2.1% vs -0.4% base. [report](../engine/reports/funding_washout.md)
- [ ] FCX call spreads when LME copper stocks fall across several warehouses at once vs a copper breakout alone, with the publication lag. *Blocked: no per-warehouse LME stock history; needs LME subscription.* [report](../engine/reports/lme_copper_fcx.md)
- [ ] Listed calls near a disclosed capped-call strike after convertible pricing vs adjacent strikes and deals without capped calls, net of bid-ask. *Blocked: no cap/strike deal table; several hundred 8-Ks plus chains.* [report](../engine/reports/capped_call_strike.md)
- [x] Parent options after a spin-off, once standard parent-only series quote: does the first post-separation move continue; vs parent shares (prior: `engine/experiments/spinoff.py`). Refuted; first move reverses in week 1, 2024+ negative ex top 2. [report](../engine/reports/spinoff_parent.md)
- [x] EWJ on U.S. days when Tokyo is closed: fair move from Japanese index futures and yen; debit spread on divergence; what happens after Tokyo reopens. Refuted; divergence doesn't revert (-3 bp IS, +7 bp OOS); proxy fair value (no Nikkei futures). [report](../engine/reports/ewj_tokyo_holiday.md)
- [ ] Complete option spreads as a flow signal: link legs of large opening trades, classify, test opening put-spread demand for the next QQQ wheel decision vs plain put volume (Cboe data, actual delivery time). *Blocked: needs Cboe complex-order open/close flags or ThetaData Pro trade conditions.* [report](../engine/reports/linked_spread_flow.md)
- [ ] Which midpoint fills are worth getting: actual filled/canceled wheel orders, waiting vs repricing vs skipping, including P&L of missed trades (execution item above, line 28). *Blocked: no real fill/cancel records; needs forward order logging.* [report](../engine/reports/midpoint_fill_choice.md)
- [x] Wheel decisions on early-close days: execute 15 min before the actual close vs wait for the next session; net credit, idle collateral, overnight exposure (prior: [ttt_67_short_sessions](../engine/reports/ttt_67_short_sessions.md); replay item above, line 200). Done; selling at 12:45 beat next-session 15:50 on all 3 wheel sales (+0.16 to +0.27 pt); keep live rule. [report](../engine/reports/halfday_decisions.md)

### List 8
- [x] Overnight vs Friday protection: on dates with AM- and PM-settled SPX options, same-strike put spreads at Thursday's close, scored on the basket's overnight and full-Friday losses with actual settlement values. Mixed, no change; AM ATM/-3% spread tracks the overnight drop (corr +0.72) but loses -1.83% of spot; PM +5.24 is driven by 4 bad Fridays. [report](../engine/reports/spx_am_pm.md)
- [x] Stock-and-cash benchmark for the whole options book: options' prior-close dollar delta as shares plus cash, same swing positions, rebalancing charged; what options add to return and worst-week protection. Done; stack beats delta-matched shares (46.2 vs 33.9 CAGR, Sharpe 2.34 vs 2.18) IS and OOS but loses more in the worst QQQ weeks (-14.2% vs +2.7%; 11 pt from Mar 2020): options add carry, not protection. [report](../engine/reports/stack_delta_benchmark.md)
- [ ] EU carbon put spreads after weak allowance auctions (EEX clearing price vs secondary market), only if follow-through after results are public. *Blocked: no EEX auction results history (clearing price, cover).* [report](../engine/reports/eu_carbon_auctions.md)
- [x] XLU call spreads when utilities hold up much better than their usual yield beta predicts, vs XLU shares and utility momentum. Refuted; 12 signals, OOS negative, plain momentum better. [report](../engine/reports/xlu_yield_divergence.md)
- [x] Debt-ceiling bill spread (bills just before vs after the X-date) to time SPY put spreads; score per impasse. Refuted; 8 impasses, drawdowns came from unrelated shocks. [report](../engine/reports/debt_ceiling_bills.md)
- [x] XLI spreads when ISM new orders strengthen vs inventories, vs headline PMI and XLI shares. Refuted; rank correlation IS ~0, OOS +0.43 (unstable); revised data. [report](../engine/reports/ism_orders_inventories.md)
- [x] Partial early assignment of deep-ITM puts across the whole cash account (swing + hedges open): reserve cash vs close/reduce assigned shares; forced sales and missed entries (prior: `engine/experiments/wheel_ideas_batch8b.py`). Refuted; 5/159 puts at risk, -0.17% to -0.46% equity, no cash-account effect. [report](../engine/reports/stack_partial_assign.md)
- [ ] Spread prices from the exchange package quote (complex order book) vs legged prices for wheel rolls and protective spreads, with displayed size. *Blocked: ThetaData has no complex-order quotes; backtests already use worst legged prices.* [report](../engine/reports/package_vs_legged_quotes.md)
- [ ] Treasury futures options when the cheapest-to-deliver bond changes vs contracts whose deliverable stayed stable, duration-adjusted. *Blocked: no futures, futures options or per-bond Treasury prices.* [report](../engine/reports/treasury_ctd_switch.md)
- [x] MOVE vs TLT implied vol lag: when MOVE jumps and TLT IV barely moves, does buying TLT vol pay after spreads and delta-hedging. Refuted; 3 events, catch-up is ordinary mean reversion, TLT RV-IV median -8.9 vol pts. [report](../engine/reports/move_tlt_iv_lag.md)

### List 9
- [x] Wheel at the contract count actually needed: timestamped bid sizes and partial fills, one order vs smaller clips, partly filled rolls (prior bid-size test blocked, RESEARCH_LOG ~line 8801). Done; 1x size fits displayed size on 59% of legs, excess at one spread worse costs $21.9k (3.6% of premium); no change at current size. *Partial fills blocked: need runner logs of size/fills/cancels.* [report](../engine/reports/wheel_fill_size.md)
- [x] Buffer ETF ladder in place of part of the equity exposure: funds with staggered outcome dates, picked on cap and buffer at the actual purchase price, vs QQQ plus own put spread, including losses before outcome dates. Refuted; ladders match a plain QQQ/SPY + BIL mix (Nasdaq 9.2%/-16.6% vs 9.7%/-16.1%). *Picking by remaining cap/buffer blocked: no history.* [report](../engine/reports/buffer_ladder.md)
- [x] Airline put spreads after a sharp rise in jet fuel over crude (EIA), vs crude-only signal; less-hedged airlines react more? Refuted; 23 events, sign flips IS/OOS, IS driven by 2020-03. [report](../engine/reports/jet_fuel_airlines.md)
- [x] UNG put spreads after confirmed LNG export outages, call spreads after confirmed restarts, entered after the public notice; vs same-size ordinary gas moves. Lead (n=4): outages 4/4 down, 21d median -15.4% vs -4.4% control; restart calls refuted. Needs a full outage list (15+) before pricing puts. [report](../engine/reports/ung_lng_outage.md)
- [x] Guidance withdrawals vs same-size earnings gaps that kept guidance: extra downside beyond the put-spread price; for swing names, protection vs exiting (related: item above, line 151). Refuted/unproven; 66 of 88 are the COVID wave (rebounds by 21d); ex-COVID n 9 IS / 3 OOS. [report](../engine/reports/guidance_withdrawal.md)
- [ ] Card-lender put spreads when credit-card trust filings show accelerating delinquencies and charge-offs (filing timestamps), beyond bank-sector returns and the lender's own earnings. *Blocked: 10-D layouts differ per trust.* COF 8-K partial (26 months): no signal. [report](../engine/reports/card_metrics.md)
- [x] Recovery after a merger officially breaks: targets below sector-adjusted pre-deal price, call spreads vs shares vs same-size gaps (prior: [merger_arb_cash](../engine/reports/merger_arb_cash.md)). Refuted; 109 breaks, targets keep falling (63d median -5.5%, OOS -6.8%) vs -3.4% control. Short side untested. [report](../engine/reports/merger_break.md)
- [x] Restart after a major strike ends (ratification plus confirmed production restart): call spreads on the producer and exposed suppliers, after the first jump. Too few events (7 producers, 1 OOS); supplier calls refuted. Needs BLS work-stoppage file. [report](../engine/reports/strike_end.md)
- [ ] TLT put spreads when estimated MBS duration jumps after yields rise, vs a yield-only trigger. *Blocked: no MBS duration series.* Proxy n=7: TLT 5d median -1.45% (6/7 down), gone by 21d. [report](../engine/reports/tlt_mbs_extension.md)
- [ ] Commodity-index reweights: pressure from target weight vs pre-implementation weight, options on the largest changes vs volume; priced before the rebalance starts? *Blocked: no BCOM weights.* ETF proxy refuted (winners beat losers in roll window, +0.7%). [report](../engine/reports/bcom_reweight.md)

### List 10
- [x] One longer-dated QQQ put reused across several wheel cycles in place of the monthly put spread, on the full basket with the 4%-day sleeve, equal premium, daily executable marks (prior bare-wheel result, RESEARCH_LOG ~line 8673). Refuted; 6 long-put variants lose 15-17 pt CAGR vs monthly H, maxDD -17 to -20% vs -11%; 2022 decay. H holds at real fills (44.06 vs 46.22 at mid). [report](../engine/reports/stack_long_put_reuse.md)
- [x] Collateral through the actual IBKR cash ledger: cash vs SGOV vs reserve plus SGOV with IBKR interest tiers and settlement dates; forced sales, lost entries, extra income after costs (prior estimate, RESEARCH_LOG ~line 2032). Marginal; SGOV adds ~$600-900/yr (0.06% equity); cash used for assignments 48% of days. 10-20% reserve cuts forced sales 115-169 to 16. [report](../engine/reports/ibkr_cash_ledger.md)
- [ ] ETP premium after the issuer publishes a firm date to resume creations: put spread; split P&L into premium closing vs index falling. *Blocked: few suspension/resumption events, no iNAV/premium history.* [report](../engine/reports/etp_resumption_premium.md)
- [ ] Material federal contract obligations (USAspending, committed dollars, not ceiling) vs segment revenue: call spreads after first disclosure vs headline-only awards. *Blocked: needs contractor segment revenue + first-disclosure dates.* [report](../engine/reports/federal_contract_obligations.md)
- [ ] Pharma put spreads after a major generic actually launches vs patent expiries with delayed entry. *Blocked: needs confirmed launch dates and branded-drug revenue share.* [report](../engine/reports/generic_launch_puts.md)
- [x] GLD call spreads when real yields fall while nominal yields barely move (breakevens offset) vs a falling-rate rule, dollar controlled. Inconclusive, leaning refuted; IS n16 median +0.82% at 10d, OOS n3; sign flips. [report](../engine/reports/gld_real_yield.md)
- [x] Stock-borrow data (fee up, availability down before the signal) to split 4%-day recoveries: shares vs call spreads vs skip. *Unblocked 2026-12-24: borrow history 2015+ in `engine.data.borrow()`.* [report](../engine/reports/swing_borrow_split.md) **Refuted 2026-12-24:** large caps fee median 0.25%, 2-5 flagged trades, none OOS; keep shares.
- [ ] Overnight index put spread when futures cross a loss threshold: buy before the close vs SPX overnight session after the trigger vs the U.S. open, same premium, including losses before the first overnight quote. *Blocked: no SPX overnight-session quote history on our ThetaData tier.* [report](../engine/reports/overnight_spx_put_trigger.md)
- [x] Recovery spread after a short-seller report once the stock reclaims its first post-report session high vs shares vs matched selloffs without a report (prior headline study, RESEARCH_LOG ~line 8526). Refuted; 48 events, reclaim rate 50% vs 52% controls, OOS ex-top negative. [report](../engine/reports/short_report_recovery.md)
- [ ] Investor-day revisions to multi-year targets: debit spreads vs same-size moves where targets were reiterated. *Blocked: needs targets extracted from 8-K exhibits and labelled.* [report](../engine/reports/investor_day_targets.md)

### List 11
- [x] Sell one fewer QQQ put when protection is expensive vs a hedge sized to the same modeled 5%-gap loss limit; net carry, actual drawdown, 10% gap. No effect; CAGR 46.22 to 46.29 (trim) / 46.31 (hedge), maxDD unchanged; dollar gains from one week; hedge covers ~72% of a 10% gap. [report](../engine/reports/stack_put_trim.md)
- [x] NUE/STLD spreads on finished-steel price vs scrap (calls when the margin widens, puts when it compresses) vs steel price alone. Refuted (BLS PPI proxy); margin signal negative ex-top 10% IS and OOS. [report](../engine/reports/steel_scrap.md)
- [x] Auto-lender put spreads after a large drop in wholesale used-car prices (Manheim), separate rule when delinquencies also rise; vs a broad financial ETF. Refuted; IS -19.7 pt, OOS gain matches ordinary months; delinquency filter changes nothing. [report](../engine/reports/used_car_lenders.md)
- [x] IEF/TLT debit spreads after strong Treasury buyback take-up vs ordinary buyback days. Refuted (small); 69 ops since 2024-11, TLT 5d -0.35% strong vs -0.27% ordinary. [report](../engine/reports/treasury_buyback.md)
- [ ] Analyst forecast dispersion changes vs realized range, controlling for consensus changes; bounded option position after spreads (backlog item above, line 90). *Blocked: needs point-in-time analyst estimate snapshots (I/B/E/S, Zacks, FactSet).* [report](../engine/reports/analyst_dispersion.md)
- [x] PFF call spreads when preferreds fall while issuers' senior bond spreads stay stable vs PFF shares and a duration-matched bond; check option liquidity first. Refuted; IS median +1.55% (62% win), OOS -0.71% (29%). [report](../engine/reports/pff_upside.md)
- [x] After-tax break-even between SPY and XSP spreads: same signal, real quotes, whole contracts, settlement rules; tax-rate gap needed to offset execution (tax backlog, RESEARCH_LOG ~line 12776). Done; at the bid SPY wins after tax at every bracket IS and OOS; at mid XSP wins for 32%+ from 2024. Fill quality decides; paper-trade XSP limits near mid. [report](../engine/reports/spy_xsp_tax.md)
- [x] Strip borrow costs out of the single-name put screen (put-call parity, dividends, borrow fees) vs the plain IV-vs-RV screen. Refuted on mega caps (borrow moves IV ~0.12 pts, rho 0.999), both lose OOS. *Hard-to-borrow part unblocked 2026-12-24: `engine.data.borrow()`.* [report](../engine/reports/borrow_put_screen.md)
- [ ] SPX option pricing around clustered autocall dates (live notes near redemption thresholds), matched for expiry and month-end effects. *Blocked: needs autocall note terms at scale (SRP/Bloomberg or a 424B2 parser).* [report](../engine/reports/spx_autocall.md)
- [x] FXI after an unexpected yuan fixing (fixing vs a frozen forecast), after the U.S. open, net of the Hong Kong session. Refuted; no follow-through after the US open (|rho| < 0.08), OOS sign reversed. [report](../engine/reports/fxi_yuan_fix.md)
- [x] Short-squeeze early warning: label past squeezes (high short interest, +50% in 10 sessions), test which signals flagged them before the move (short interest/float, days to cover, FINRA short volume, SEC fails-to-deliver, Reg SHO list, call skew/volume, volume breakouts); pick thresholds on IS 2020-23, check hit rate and false alarms OOS 2024+. Uses: call-spread entry at ask/bid, and a risk filter for the Reg SHO short lead and swing-sleeve shorts. Borrow fee missing (iborrowdesk key). Prior: [52wh](../engine/reports/short_squeeze_52wh.md). Ranks well (AUC 0.80 IS and OOS, also ex-2021) but top-0.5% alarms hit only ~1 in 13 (7.4% OOS vs 1.1% base); call spreads median -70/-76%; does not catch the Reg SHO short losses. Not a trade or filter. [report](../engine/reports/short_squeeze_warn.md)
- [x] CRCL (Circle): wheel / covered calls on its rich premiums, USDC supply and BTC as signals, pair vs COIN. Options income and pair refuted; BTC signal refuted; USDC 28d supply growth > 0 is a lead on CRCL (+109% vs -44% hold, placebo p 0.06) but fails on COIN 2021+; follow-up refuted it (one IPO spell, fragile window, a 2025-26 crypto-bear filter on every crypto name). [report](../engine/reports/crcl_three.md), [follow-up](../engine/reports/crcl_usdc.md)

### List 12
Execution and contract selection
- [x] Synchronized quotes: score trades only when underlying and both legs refreshed in the same short window; measure edge lost when stale combinations are excluded. Refuted, no effect; wheel pick stale on 0.5% of days, dropping stale quotes moves IS mean +0.005 per $100 strike. [report](../engine/reports/list12_stale_quotes.md)
- [x] Wait for the opening chain to fill (enough nearby strikes with firm two-sided quotes) vs fixed opening entry; charge the move missed while waiting. Refuted; QQQ chain full at 09:35 on 93% of days, waiting gains median 0 (OOS not-ready days median -0.005 per $100). [report](../engine/reports/list12_open_chain_fill.md)
- [x] Statement-level fees by order type (singles, spreads, rolls); which trades drop below minimum net credit. *Blocked: no broker statements in the repo.* Partial: no wheel put below a $30 credit; fees 1% of mean P&L on the wheel put, 10% credit spread, 15% double calendar. [report](../engine/reports/list12_fees_by_order_type.md)
- [x] One adverse tick on the widest leg of each spread; rank strategies by extra slippage absorbed before edge is gone. Ranking: wheel put absorbs 116 / 168 ticks (IS / OOS median), credit spread 62 / 90, double calendar 29 / 7.5 (half-spread $43 already exceeds its OOS edge). [report](../engine/reports/list12_adverse_tick.md)
- [x] Hedge-first vs short-first vs simultaneous entry: net cost, time exposed, setups abandoned when the second leg can't fill. Refuted for hedge-first (median 0 vs simultaneous); short-first +0.4-0.6 per $100 width but the second leg is not firm on 26-44% of 2020-23 days. Keep simultaneous. [report](../engine/reports/list12_leg_order.md)
- [x] Failed roll rule: old put closed, replacement missed; wait for next original signal vs retry once next session. Mixed; retry next session beats waiting median +$41 IS / +$68 OOS per contract, IS mean -$6, down legs q50 -$171 / -$224. Weak lead, no rule change. [report](../engine/reports/list12_failed_roll.md)
- [x] Wider spreads, fewer contracts at the same max dollar loss; per-contract fees, whole-contract sizing, cost of closing the wider spread. Refuted; wider/fewer saves $2-4 fees and $5-16 closing cost per month, while the current 8% short has the best IS down-month payoff (median $5,643). [report](../engine/reports/list12_spread_width.md)
- [x] Verify suspicious quotes across two feeds (aligned timestamps, contract IDs); replay trades that flip sign on the second feed. *Blocked: only ThetaData option quotes on disk.* Partial: chain_1550 and chain5m 15:50 identical on 100% of 65,244 quotes (same vendor). Unblock: log broker quotes at order time. [report](../engine/reports/list12_two_feeds.md)
- [x] Zero-bid long wings: sell rest of spread and keep the wing vs close the package at an executable price; residual cash flows, exercise outcomes. Keep the wing (saves $0.65 fee); zero-bid OTM puts paid at expiry on 0.01% of 80,581 quotes. 15% of credit spreads see a zero-bid wing. [report](../engine/reports/list12_zero_bid_wings.md)
- [x] Strike selection by delta range from both quote sides (closest plausible range to target) vs midpoint-delta selection. Refuted, no effect; picks differ on 1.4% of days, median delta range width 0.004. [report](../engine/reports/list12_delta_range.md)
Options on the 4%-day swing sleeve
- [x] Protect only the first two nights with a put spread vs protection for the whole swing; when losses occur, premium spent. Refuted; 2-night put spread median IS +10.3 / OOS +13.9 vs shares +15.1 / +17.7, worst unchanged (-28.0 vs -28.3); only 26% of troughs fall in the first 2 sessions. [report](../engine/reports/swing_two_night_puts.md)
- [x] Earnings during open swing: hold with put spread vs close and re-enter vs hold shares. Refuted; holding through the report is best (median IS +11.8 / OOS +19.8 vs hedge +11.2 / +17.6, re-enter +9.8 / +17.5), n 26. [report](../engine/reports/swing_earnings_hold.md)
- [x] Mid-trade odds of the +20% target from call prices; does it improve hold/exit over price and time alone. Refuted; implied odds rank weakly (spearman IS +0.05 / OOS +0.17) but the exited third still earns +1.9% / +4.7% median. [report](../engine/reports/swing_target_odds.md)
- [x] Downside-skew jump as exit (stock flat, puts reprice sharply) vs reducing on a matched stock decline. Refuted; after a skew jump with the stock flat the rest of the trade median is +8.0% IS / +5.3% OOS (20% / 29% negative), cutting loses. [report](../engine/reports/swing_skew_exit.md)
- [x] Consolidate correlated swing positions into one sector call spread; lost stock-specific upside, cash released. Refuted; ETF ATM/+5% call spread median -9.7% IS (wide EOD ETF quotes) vs keeping both stocks +12.8%; 87% cash released, stock upside lost +2.8% median; OOS n 5. [report](../engine/reports/swing_consolidate_etf.md)
- [x] Shares vs call vs call spread on the same swing entry; has premium for upside beyond the target earned its cost. Refuted; the +20% wing alone has median -99% / -100% and costs -0.34% / -0.63% of position median; the trade exits at the target. [report](../engine/reports/swing_call_wing.md)
- [x] Call butterfly centered at the profit target vs shares and vertical; how often the stock overshoots the payoff range. Refuted; butterfly 1.10/1.20/1.30 median -94.6% IS / +90.4% OOS of debit, 0% of trades close above +30%, early exit and 4-leg unwind kill it. [report](../engine/reports/swing_butterfly.md)
- [x] Options only after the same stock qualifies a second time within a window vs on the first signal. Refuted; second-signal spread median -0.01 IS / +26.0 OOS vs first +7.0 / +11.7; sign flips. [report](../engine/reports/swing_second_signal.md)
- [x] Spread for half the max holding period, renewed only if setup still qualifies, vs one full-period spread; cost and late-recovery capture. Refuted; half-period + renewal costs 8.9% vs 6.9% of position IS, median P&L +2.8 vs +1.7 IS but +6.6 vs +7.7 OOS, worse q05 (-9.1 vs -7.0). [report](../engine/reports/swing_half_period_spread.md)
- [x] Stock debit spreads when the company supplies most of the 4% move, sector spreads when shared; each vs shares. Refuted; stock-specific 4% days (n 30): stock spread median +55 IS / +2.7 OOS; sector-shared (n 72): ETF spread -62.7 IS / +51.0 OOS; no split holds. [report](../engine/reports/swing_stock_vs_sector.md)
Market structure and settlement
- [x] Put pricing after SEC Rule 201 trigger vs declines just short of it; are put spreads unusually expensive/cheap. Refuted: triggered put spreads lose like near misses (sum per $ -30% IS / -23% OOS vs -13% / -22%; median -100%). [report](../engine/reports/rule201_puts.md)
- [ ] Dual-class conversions: listed options converge after ratio adjustment; vs stock pair, deliverable changes. *Blocked: second classes rarely have listed options; 1-3 cases ever.* [report](../engine/reports/dual_class_conversion.md)
- [ ] First month of options on newly eligible stocks: first-week skew vs stock vol for predicting risk; established-chain controls. *Blocked: needs a new-listing list plus first-week chains (heavy ThetaData fetch).* [report](../engine/reports/new_option_listings.md)
- [ ] Real Nasdaq closing-auction imbalance for the QQQ spread decision beyond the afternoon move (prior proxy test, RESEARCH_LOG ~line 9167). *Blocked: Nasdaq NOII history is paid.* [report](../engine/reports/nasdaq_imbalance_real.md)
- [x] New weekly expiration added to an ETF: volume/spread migration, does the wheel's expiry preference hold. No change: new expiries take 10-16% of volume, incumbent spreads don't widen; Friday stays tightest (QQQ OOS 3.3% vs 3.9-4.0%). [report](../engine/reports/new_weekly_expiry.md)
- [ ] Futures-roll basis dislocation predicting next-session index option repricing (after rates, dividends). *Blocked: no ES futures data.* [report](../engine/reports/futures_roll_basis.md)
- [x] T+2 vs T+1 stock settlement replay after assignments in a cash account; how often entry is possible a day earlier. Irrelevant: 1.6 entries/yr a session earlier, worth median +0.03% of strike (sum driven by 3 days). [report](../engine/reports/t1_settlement.md)
- [x] Bond-market holidays (equities open, Treasuries closed): short-dated index spread pricing vs matched days. Note only: holiday implied move slightly lower, realized/implied 0.39 vs 0.68 IS, 0.34 vs 0.69 OOS (QQQ); n 14. [report](../engine/reports/bond_holiday_options.md)
- [ ] Liquidating ETF holdings: rank constituents by position vs normal volume; options on most exposed names around the window. *Blocked: needs 497 filings + N-PORT holdings; liquidating funds tiny vs ADV.* [report](../engine/reports/liquidating_etf.md)
- [x] Cash merger closes: last executable exit of adjusted options vs holding for settlement; capital tie-up. Hold for settlement: last-day bid is 3-14% (median ~$200/contract) below intrinsic in 6 deals; mid is about intrinsic. [report](../engine/reports/cash_merger_exit.md)
Company events
- [x] Convertible called for redemption: skew change or follow-through, controlling for prior rally. Refuted: 612 events, 21d within ±0.6% vs matched; 63d -2.65% IS / -2.67% OOS (win 44-47%), too small for puts; skew not tested. [report](../engine/reports/convert_call_redemption.md)
- [x] Actual tender-offer proration disclosed: continuation or reversal; options vs ordinary buybacks of similar size. Refuted: 82 events, 63d vs matched +1.81% IS / -0.61% OOS; ordinary buybacks no better. [report](../engine/reports/tender_proration.md)
- [x] End of rights offering: call spread vs shares if stock stabilizes above subscription price. *Blocked: only 10 liquid events; IS 21d raw -7.2% (win 25%) points down, not up.* [report](../engine/reports/rights_offering_end.md)
- [x] Going-concern warning removed (first qualifying auditor filing): call spreads on liquid names vs distressed recoveries. Refuted: 59 events, 21d vs matched -5.64% IS / +3.79% OOS, sign flips; options not priced. [report](../engine/reports/going_concern_removed.md)
- [x] Product recall sized by disclosed reserve vs operating profit: put spreads vs recall headlines without a material reserve. Refuted: 74 recalls with a quantified charge, 63d vs matched -1.98% IS / +0.86% OOS; headline-only recalls -6.57% OOS but +1.17% IS. *Blocked part: reserve vs operating profit scaling.* [report](../engine/reports/recall_reserve.md)
- [x] Final damages award vs existing litigation reserve: further repricing after the award, controlling for gap and appeal. Refuted: 170 jury verdicts, 21d vs matched +0.98% IS / +1.39% OOS but mean without top 10% negative both periods; appeal split no edge. *Blocked part: award vs reserve.* [report](../engine/reports/damages_award.md)
- [x] Confirmed loss of a major customer scaled by disclosed revenue share: put spreads vs ordinary guidance cuts. Lead (stock only): 213 events, 63d vs matched -3.46% IS / -6.04% OOS (win 43%/40%); guidance cuts ~0. Put spreads not priced; *Blocked part: revenue-share scaling.* [report](../engine/reports/customer_loss.md)
- [x] Asset sale closes, proceeds to debt vs cash: debit spreads when leverage changes materially vs sales leaving leverage intact. Refuted: 324 debt-repay sales, 21d -1.56% IS / -2.91% OOS; buyback-use sales similar; *Blocked part: leverage change filter.* [report](../engine/reports/asset_sale_proceeds.md)
- [x] Permanent CEO after interim, internal vs external: follow-through in first executable option prices; matched controls. *Blocked: only 13 internal promotions found (21d -7.89% IS n8, 63d flips OOS); external hires flat (63d +0.99% / +0.73%).* [report](../engine/reports/ceo_permanent.md)
- [x] Industrial backlog cancellations/delays rising while headline backlog flat: put spreads vs backlog-growth rule. Refuted: 590 cancellation mentions, 63d vs matched +0.16% IS / +1.14% OOS; record-backlog set -4.12% IS / +0.89% OOS. [report](../engine/reports/backlog_cancel.md)
Rates and credit
- [x] Near-term inflation expectations jump, long-term flat: IEF vs TLT spread payoffs; general rate-rise control. Refuted; TLT−IEF 10d median −0.11 IS / −0.10 OOS, same as the rate-rise control. [report](../engine/reports/breakeven_shape.md)
- [x] CLO spreads widen while loan prices hold: loan-fund options respond later? Screen coverage first. Refuted; BKLN 21d after a JAAA drop −0.14 / −0.14, no worse than when both fell; no delayed loan drop. [report](../engine/reports/clo_loans.md)
- [x] FX-hedged Treasury yield for foreign investors vs domestic bonds: IEF options, controlling for outright yield. Needs FX-forward history. Refuted on a monthly covered-interest-parity proxy; signs flip between halves (JPY down −0.98 OOS vs +0.05 IS). Daily FX forwards still missing. [report](../engine/reports/hedged_ust.md)
- [ ] Issuer short bonds underperform long bonds before refinancing: equity put spreads vs issuer equity skew alone. *Blocked: needs TRACE or CDS by maturity.* [report](../engine/reports/issuer_curve_puts.md)
- [x] MUB vs duration-matched Treasuries after a relative yield shock: call spread only if convergence survives. Refuted; hedged 21d median −0.12 IS / −0.06 OOS, below base; no convergence, so no call spread. [report](../engine/reports/muni_shock.md)
- [x] Intermediate yields move vs both short and long: IEF spreads vs simple 10-year signal. Refuted; belly signal IEF 10d +0.21 IS / −0.00 OOS, no better than the plain 10y signal. [report](../engine/reports/belly_move.md)
- [ ] Fed meeting outcome distribution (two plausible vs one dominant): equity hedge pricing; vs date-only Fed tests. Needs meeting rates-option data. *Blocked: needs fed-funds or SOFR futures and options history.* [report](../engine/reports/fed_meeting_distribution.md)
- [x] Primary-dealer Treasury inventories plus financing conditions for TLT puts beyond yield trend (NY Fed data). Refuted; TLT 20d +0.96 IS / −1.57 OOS vs all weeks +0.16 / −1.29, no edge beyond the trend. [report](../engine/reports/dealer_inventory.md)
- [x] LQD call spread paired with duration-matched Treasury put spread when credit spreads tighten vs LQD alone. Weak lead, not adopted; LQD rates-hedged 21d +0.26 IS / +0.27 OOS vs LQD alone +0.03 / +0.20, ~+0.2 pt a month, too small for four option legs. [report](../engine/reports/lqd_credit.md)
- [ ] Treasury follow-through after heavy corporate issuance days vs matched days; options only if move left. *Blocked: needs a daily IG issuance calendar (SIFMA is monthly only).* [report](../engine/reports/corporate_issuance_treasury.md)
Commodities and energy
- [x] VLO/MPC spreads when crack spreads widen vs crude; vs oil-price or XLE signal. Refuted; hedged vs XLE IS -21.8 / OOS -22.1 pt, pre-2020 negative. [report](../engine/reports/refiner_crack.md)
- [x] OIH call spreads when land rig count rises faster than oil predicts; vs OIH shares and oil alone. Refuted; excess-rig rule without top 10% IS -4.7 / OOS -12.6 pt (monthly EIA counts). [report](../engine/reports/oih_rigs.md)
- [x] Salt-cavern gas withdrawals vs headline storage for UNG after total change and weather (EIA). Refuted; salt residual IS +134.7 pt, OOS -70.1 pt (median -0.44%). [report](../engine/reports/ung_salt.md)
- [x] COMEX vs LME copper gap (units, FX, month): closes through a move FCX or copper options capture? Refuted; gap closes but both legs move; CPER OOS -64.8 pt, FCX OOS -112.4 pt (monthly IMF LME only). [report](../engine/reports/copper_comex_lme.md)
- [x] Silver underreacts to gold and industrial metals moving together: SLV spreads. Refuted; 5d IS median -0.18%, 10d IS -1.54% on n31; controls as good OOS. [report](../engine/reports/slv_underreact.md)
- [ ] Lithium price turning up with shipment volume: calls vs price-only; check options liquidity. *Blocked: no free lithium price or shipment history; no ALB/SQM/LIT chains.* [report](../engine/reports/lithium_turn.md)
- [x] Nitrogen fertilizer prices vs natural gas: producer spreads; regional cost exposure. Refuted; CF margin rule OOS -54.5 pt (median -2.99%), US-gas producers worst; NTR PPI-only +43 pt OOS noted. [report](../engine/reports/nitrogen_gas.md)
- [x] Weekly grain export inspections vs seasonal and supply forecast: grain options beyond monthly WASDE (USDA). Weak lead, not adopted; ETF 5d drift positive all grains IS, OOS small (SOYB 4-week +23.1 pt, without top 10% +17.9, n72; CORN/WEAT ~0 without top 10%). No grain options on disk. [report](../engine/reports/grain_inspections.md)
- [ ] Front-month gold backwardation after carry: GLD spreads vs plain gold breakout. *Blocked: no COMEX curve by contract month (CME paid/unreachable).* [report](../engine/reports/gold_backwardation.md)
- [ ] Cattle on Feed placements/weights as forward supply: nearby vs deferred cattle options (USDA). *Blocked: no per-contract cattle futures/options history.* [report](../engine/reports/cattle_on_feed.md)
Industry activity
- [ ] Homebuilder cancellation rates rising vs orders merely slowing; match mortgage rates and initial move. *Blocked: per-builder cancellation rates are press-release text, not XBRL; needs an 8-K parser or a KPI vendor.* [report](../engine/reports/homebuilder_cancellations.md)
- [x] Airline traffic vs ticket yields diverging: airline spreads vs passenger-count signal alone. Refuted; fares-up/traffic-down IS 63d median +9.2% (n 18), OOS -11.7% (n 6); traffic-only control no edge. [report](../engine/reports/airline_traffic_fares.md)
- [ ] Hotel RevPAR from rate vs occupancy: hotelier options. Needs timestamped hotel data. *Blocked: no dated hotel rate/occupancy history (STR/CoStar paid).* [report](../engine/reports/hotel_revpar.md)
- [x] Trucking shipments vs revenue per shipment diverging: carrier options vs industrial ETF and own return. Refuted; shipments-up/rate-down fires 1 month in 10 years; other quadrants flip IS to OOS, rank corr 0.04. [report](../engine/reports/trucking_cass.md)
- [ ] Regional peak-load forecast revisions: generators with local exposure vs out-of-region utilities. *Blocked: ISO/EIA archives keep one forecast per hour, no revision vintages; generator exposure needs hand mapping.* [report](../engine/reports/peak_load_revisions.md)
- [ ] Architecture billings up while construction spending lags: building-product supplier spreads (AIA). *Blocked: AIA billings history not public as a dated series.* [report](../engine/reports/aia_billings.md)
- [x] Hyperscaler capex changes mapped to disclosed supplier exposure: options after filings vs sector move. Refuted; acceleration IS 63d +4.2% (75%, n 12), OOS -3.8% (45%, n 11). *Exposure weighting blocked: needs supply-chain data.* [report](../engine/reports/hyperscaler_capex.md)
- [ ] Hospital procedure volumes for medical-device options vs broad healthcare and the maker's earnings signal. *Blocked: no timely public procedure-volume series.* [report](../engine/reports/device_procedure_volumes.md)
- [ ] Spot vs contract DRAM divergence: MU options only if one leads after costs. Needs dated pricing history. *Blocked: dated DRAM spot/contract history is paid (TrendForce).* [report](../engine/reports/dram_spot_contract.md)
- [ ] Cross-border vs domestic payment volume acceleration: payment-network spreads; control FX. *Blocked: Visa/MA volumes only in release text; needs a parser.* [report](../engine/reports/crossborder_payments.md)
International markets
- [x] Europe–US manufacturing survey gap: FEZ options vs equity pair, adjusted for EUR/USD. Refuted: 92 releases, rank corr IS +0.03 / OOS −0.16, both halves negative without the top 10%. [report](../engine/reports/eu_us_pmi_gap.md)
- [x] Divergent ECB vs Fed rate-path surprises: FXE spreads only beyond the currency's own move. Refuted: 127 decisions, FXE prices the divergence at once (corr −0.47); follow-through flips sign by half and horizon, ≈0 without the top 10%. [report](../engine/reports/ecb_fed_divergence.md)
- [x] Yen options after confirmed MoF intervention vs similar yen jumps without one. Refuted / too few: 6 episodes, FXY 21d median −1.07% after confirmation vs −0.86% after non-intervention jumps (n 25). [report](../engine/reports/yen_intervention.md)
- [x] Large Brazilian central bank FX operations: EWZ beyond the real and Brazil futures before US open. Refuted: 137 BCB spot-sale days; IS open→5d +1.16 median but −11.4 without the top 10% (March 2020); OOS open→close median −0.40. [report](../engine/reports/brazil_fx_ops.md)
- [x] Mexico industrial shipment data vs recent equity returns: EWW spreads vs peso-only signal. Refuted: data-surprise divergence IS f21 −32.3 without the top 10%; OOS +49.0 but fading the 21d move alone on the same days does +56.2. [report](../engine/reports/mexico_shipments.md)
- [ ] Indian regional monsoon revisions mapped to industries: INDA options beyond shares (IMD). *Blocked: IMD regional revisions only in PDFs, no industry-region map, no INDA chains.* [report](../engine/reports/blocked_intl_76_78_79_80.md)
- [x] Korea lifting short-sale ban: EWY skew and returns vs other Asian ETFs. Inconclusive (2 lifts): EWY 21d +3.5 / +4.8 vs controls, skew unchanged (2021 3.35→3.78 vs EWJ 4.84→5.14); 2025 swamped by tariff crash. [report](../engine/reports/korea_short_ban.md)
- [ ] South African power availability deteriorating: EZA or miner spreads, control commodities and rand. *Blocked: no Eskom load-shedding / EAF history reachable.* [report](../engine/reports/blocked_intl_76_78_79_80.md)
- [ ] Australian iron-ore shipments vs Chinese demand diverging: EWA spreads vs shares. *Blocked: no Port Hedland shipment history.* [report](../engine/reports/blocked_intl_76_78_79_80.md)
- [ ] WCS–WTI discount: Canadian-heavy producer spreads vs crude-only rule and less-exposed producers. *Blocked: no WCS price history (Alberta API 403, not on EODHD).* [report](../engine/reports/blocked_intl_76_78_79_80.md)
Funds, relative pricing, and hedge instruments
- [ ] Dividends implied by index option forwards vs CME dividend futures, synchronized prices and financing. *Blocked: no CME dividend futures history; the implied-vs-realized half is buildable from chain_1550/SPY but not run.* [report](../engine/reports/dividend_futures_implied.md)
- [x] Oil curve shape change with XOP lagging XLE: paired options vs ETF pair. *Curve part blocked (no oil futures curve); WTI-spot version scripted in engine/experiments/hedge_instruments.py, not run yet.* Run 2026-12-24: refuted (4-5 IS trades, 0% wins, no OOS); engine/reports/hedge_instruments.md.
- [ ] Structured-note payoff priced with listed options and bills (early redemption, issuer credit) vs actual offer price. *Blocked: needs note terms (424B2 parser or SRP) and issuer CDS.* [report](../engine/reports/structured_note_pricing.md)
- [ ] Fund option holdings from N-PORT on filing date vs contemporaneous OI and price (SEC). *Blocked: needs an N-PORT derivatives-section parser with filing dates.* [report](../engine/reports/nport_option_holdings.md)
- [x] Price-weighted index split: DIA vs SPY option repricing around effective date. *Two events since 2020 (AAPL 2020-08-31, WMT 2024-02-26); scripted in engine/experiments/hedge_instruments.py, not run yet.* Run 2026-12-24: no tradable effect (straddle gap moves inside normal noise); engine/reports/hedge_instruments.md.
- [ ] ADR vs home listing gap (synchronized, ratio, FX): US spreads only if gap closes through the ADR. *Blocked: no synchronized home-market intraday prices.* [report](../engine/reports/adr_home_gap.md)
- [ ] VIX futures options vs VIX index options at matched budget and horizon during basket losses. *Blocked: no options-on-VIX-futures data; VIX index call spreads already refuted as a hedge (RESEARCH_LOG ~line 8814).* [report](../engine/reports/vix_futures_options.md)
- [x] Stocks and bonds both fall: equal-premium GLD vs UUP vs QQQ spreads; inflation vs liquidity shocks. *UUP has no cached chain (shares only); scripted in engine/experiments/hedge_instruments.py, not run yet.* Run 2026-12-24: refuted (QQQ spread IS +0.57 without top 2, OOS -0.64; GLD/UUP about 0); engine/reports/hedge_instruments.md.
- [ ] TBF call spread vs TLT put spread at matched rate exposure; multi-day payoff after costs. *Blocked: no TBF chain on disk (needs a ThetaData fetch; options thin).* [report](../engine/reports/tbf_vs_tlt.md)
- [x] KRE vs XLF put spreads by actual bank constituent exposure on the same stress signal. *Constituent part blocked (no point-in-time holdings); same-signal KRE vs XLF scripted in engine/experiments/hedge_instruments.py, not run yet.* Run 2026-12-24: refuted (both lose about the whole debit, IS and OOS); engine/reports/hedge_instruments.md.
BTC sleeves and portfolio validation
- [x] Recorded BTC signals (trend+NUPL, OI reset) via IBIT call spreads vs IBIT shares vs bills (RESEARCH_LOG ~line 16490). Partly confirmed: OI-reset sleeve, 10%-premium call spread sleeve +57% vs shares +48% over 14 episodes, worst -9.7% vs -19.9%; main sleeve lost in every form 2024-11 to 2026-10 (bills win). [report](../engine/reports/btc_sleeves_ibit_spreads.md)
- [x] #91 follow-up: OI-reset IBIT call spread sleeve stress test (exit fills, 243-cell grid, BTC proxy 2021-2024, tails, paper-trade spec). Refuted: edge came from the intrinsic-floor exit; at mid +31.8% vs shares +47.6% (without top 3 -9.3% vs -3.5%), proxy +38.2% vs BTC +96.8%; keep shares. [report](../engine/reports/btc_oi_reset_sleeve_deep.md)
- [x] ETH ETF call spread only when ETH leads BTC vs simple ETH trend vs IBIT spread on same dates. Refuted: ETHA 10%-premium call spread sleeve -34% (ETH leads, 25 episodes) / -41% (ETH trend, 30) 2025-04 to 2026-10, win 24-28%; IBIT spread on the same dates -7% / +25%; the ETH-leads filter cuts ETHA share gains (+68% vs +102%). [report](../engine/reports/eth_etf_spreads.md)
- [ ] Stablecoin discount confirmed across venues: IBIT put spread vs reducing BTC; one event per dislocation. *Blocked: no USDT/USDC discount day since 2023-03-11, so zero events in the IBIT options era (2024-11+). BTC-only partial: discounts did not precede worse paths (USDT < 0.995, 10 events: worst 20d drop median -3.3% vs -5.1% on all days). Unblocks on the next real depeg.* [report](../engine/reports/stablecoin_discount_btc.md)
- [x] CME basis vs perp funding conflict: does BTC move exceed what IBIT options charge. Refuted (proxies: Binance quarterly basis, Deribit DVOL): on first day of each episode, basis hot / funding cold 30d move/implied 0.99 vs 0.37 other IS, then 0.52 vs 0.85 OOS; the reverse state flips the other way. [report](../engine/reports/basis_funding_conflict.md)
- [x] Deribit vs IBIT option vol at the same instant: does offshore vol lead listed pricing. Refuted: same-session beta 1.10 (corr 0.87); next-day IBIT IV change on today's DVOL change corr -0.05 (halves -0.09 / -0.04). [report](../engine/reports/deribit_ibit_vol_lead.md)
- [x] Miner hashprice vs power costs: miner spreads vs IBIT at matched BTC beta. Refuted: low-margin days gave miners +7.5% 20d over beta-matched BTC IS (62% win), -3.5% OOS (46%); high-margin -4.1% / -7.8% holds sign but on 5 independent OOS windows. [report](../engine/reports/miner_hashprice.md)
- [x] BTC–QQQ downside correlation rising: equal budget IBIT puts vs QQQ puts vs smaller BTC; days both fall. Refuted as a regime signal: each hedge covers 6-10% of the both-fall loss in either regime; QQQ 95% put costs -5.69 per $100 over all days vs IBIT 90% put +2.25. [report](../engine/reports/btc_qqq_downside_hedges.md)
- [x] Score hedges by timing of payoff vs basket drawdown trough (before, at, after). Done: QQQ monthly 95% put pays back +6% / +11% (IS/OOS median) of the stack drawdown loss by the trough, then loses -17% / -9% after it, -136k total; 95/85 spread similar. Puts only help if sold at the trough; GLD 10% is the only line that adds in the 8 worst months (+13%). [report](../engine/reports/hedge_payoff_timing.md)
- [x] Event sleeves without their biggest issuer or event family: still add value to funded basket? Mixed: BTC main 15% lifts OOS stack Sharpe 1.69 to 1.87, without its top OOS episode 1.75, without top 3 1.61; OI reset 5% 1.73, without top 3 1.68 (= stack alone). Both OOS gains rest on 1-3 episodes. [report](../engine/reports/sleeve_concentration.md)
- [x] Two paths to the same QQQ price (sudden drop/rebound vs slow decline): assignments, hedge exits, re-entry, swing cash. Partial (stack equity only; assignments, hedge exits and swing cash need the backend simulator's trade log): over 30-session windows with QQQ -2% to -10%, V paths ended higher for the stack (median +4.6% IS / +5.2% OOS vs slow +3.1% / +1.6%) but with deeper in-window drawdowns (-3.5% / -6.3% vs -2.3% / -2.0%; worst V -10.3% in 2020-09). n 9/3 V, 11/9 slow. [report](../engine/reports/two_paths_qqq.md) Deep dive (engine/reports/two_paths_deep.md): real data shows no reliable path effect (depth slope sign flips across offsets IS, +0.03 OOS); a synthetic replay says a deep V hurts badly (V-20 -10.8% vs slow +3.1%, same -8% end), almost all from the wheel's calls being called away on the rebound. Lead: test the live wheel's call strike after a fast drop in the backend simulator.
- [x] 101. NTR on the nitrogen fertilizer PPI alone (side result of #57: OOS +43 pt on 24 trades). Lead, sector effect: holds 2018-19, IS and OOS, ex-top-10% and SPY-hedged (OOS +39 pt), robust to entry a week or a month later; gone when hedged with MOS or CF, which earn as much on the same signal. Next: fertilizer basket minus SPY, then a monthly call spread (engine/reports/ntr_ppi.md). Basket follow-up: refuted; MOS+CF minus SPY 2005-2019 (141 trades) about zero (mean -10 bp, median +7 bp); works only in the 2020+ fertilizer cycle, mostly on the short side
- [x] Short-squeeze early warning: label past squeezes (high short interest, +50% in 10 sessions), test which signals flagged them before the move (short interest/float, days to cover, FINRA short volume, SEC fails-to-deliver, Reg SHO list, call skew/volume, volume breakouts); pick thresholds on IS 2020-23, check hit rate and false alarms OOS 2024+. Uses: call-spread entry at ask/bid, and a risk filter for the Reg SHO short lead and swing-sleeve shorts. Borrow fee missing (iborrowdesk key). Prior: [52wh](../engine/reports/short_squeeze_52wh.md). *Running.* **Borrow inputs added 2026-12-24:** +0.01 AUC, still ~9 in 10 alarms false. [report](../engine/reports/squeeze_warn_borrow.md)
- [x] 101. NTR on the nitrogen fertilizer PPI alone (side result of #57: OOS +43 pt on 24 trades). Lead, sector effect: holds 2018-19, IS and OOS, ex-top-10% and SPY-hedged (OOS +39 pt), robust to entry a week or a month later; gone when hedged with MOS or CF, which earn as much on the same signal. Next: fertilizer basket minus SPY, then a monthly call spread (engine/reports/ntr_ppi.md). Basket follow-up: refuted; MOS+CF minus SPY 2005-2019 (141 trades) about zero (mean -10 bp, median +7 bp); works only in the 2020+ fertilizer cycle, mostly on the short side Revised: forward lead for the regime since 2020 (2024+ +46 pt NTR, holds without the top 10%); paper-trade monthly, short side first, stop after 12 trades if negative.
- [x] 102. Wheel call strike after a fast QQQ drop (#100 follow-up): floor calls at the cost basis, or no calls under basis, for 20/60 sessions after an 8/10/12% drop in 8 sessions. Refuted: never better in both halves, ~0 without the top 10% of weeks; 8% floor costs 16 pt in 2025-04. [report](../engine/reports/wheel_fast_drop_calls.md)
- [ ] Short-squeeze early warning: label past squeezes (high short interest, +50% in 10 sessions), test which signals flagged them before the move (short interest/float, days to cover, FINRA short volume, SEC fails-to-deliver, Reg SHO list, call skew/volume, volume breakouts); pick thresholds on IS 2020-23, check hit rate and false alarms OOS 2024+. Uses: call-spread entry at ask/bid, and a risk filter for the Reg SHO short lead and swing-sleeve shorts. Borrow fee missing (iborrowdesk key). Prior: [52wh](../engine/reports/short_squeeze_52wh.md). *Running.*
- [x] Option flow from ThetaData EOD chains: O/S ratio (Johnson-So), daily quote-rule signed flow (both directions), pre-earnings flow sign. Refuted: OOS −0.01 / −0.69 / −0.12 / 0.30, none lifts p4. [report](../engine/reports/sharpe3_round30_option_flow.md)
- [x] IV call-put spread on the full OOS history (round 22 lead, IS 1.53 on 66 days). Refuted: OOS −0.01, negative in 3 of 4 OOS years. [report](../engine/reports/sharpe3_iv_full_history.md)
- [x] Variance premium and term structure, top 200 every 5th day (round 31, interim). Variance premium refuted: monthly IS 0.16 / OOS −0.09, k = 0; weekly partial −0.27. Term structure weekly partial −0.50; skew weekly partial 1.08 but monthly OOS −1.02. **Final (2026-12-25, 208 dates, 2020-2026): all four signals refuted; no-10-best OOS all negative, every blend lowers p4 OOS (2.53 to 2.37-2.49).** [report](../engine/reports/sharpe3_round31_weekly_iv.md)
- [ ] Cross-sectional option strategies on full daily chains for every name (variance premium, skew, term-structure, calendar spreads at scale). *Blocked: Pro bought 2026-12-24, but flat files start at the subscription date (20261217), so no 2020-26 history; only a broader per-name sample (8 concurrent) or forward collection is possible.*
- [ ] Trade-signed option flow (Lee-Ready on every option trade, not the daily close-vs-mid proxy), long-short and pre-earnings. *Blocked: needs ThetaData Pro (flat files / every-trade stream); trade_quote on Standard takes ~60 s per name-day.*
- [x] Short-squeeze entry, two stages: `squeeze_score` top-k as a watchlist, then buy shares only on a confirmed start (day return, relative volume, close near high, gap; grid fit on IS 2020-23), exit by stop / trailing stop / target / time stop with gap-through-stop fills and small-cap costs. OOS 2024+, ex-2021, ex-top 5%; compare with the 4%-day swing sleeve. Intraday 5m entry if daily holds. Live `squeeze_entries(date)`. Prior: [warn](../engine/reports/short_squeeze_warn.md). **Refuted** (log 188): median trade = stop-out, OOS median -8.5%; [report](../engine/reports/squeeze_entry.md).
- [x] Multi-timeframe sweep-and-reclaim at prior-day levels (Tom Vorwald video 7vVlKQRJ4lE): spike below the prior low and back = long, acceptance = short. **Result (2026-12-24): refuted**, reclaim long t -2.0 / -2.2 OOS on QQQ / SPY, ex-top5 negative everywhere (reports/mtf_sweep_reclaim.md).
- [x] Reg SHO threshold-list shorts with real IBKR borrow fee and availability (`engine.data.borrow()`), plus capped-loss versions: buy stop at +15/+25/+40% (fill at stop or gapped open, worse of the two) and short stock + long OTM call; IS/OOS, ex-top events, worst losses. [prior](../engine/reports/regsho_threshold_breakout.md) **Refuted 2026-12-24:** shortable median +2.3%, ex-top5% -3.9%, worst -209%; stops worse; call hedge (53 events) median -1.4 to -4.2%, refuted. [report](../engine/reports/regsho_short_borrow.md)
- [x] Multi-timeframe follow-up (same video): value area / 80% rule, P/b/D profile shape, footprint absorption, the DAX, 1-minute. **Result (2026-12-24): refuted**, reclaim loses after 2021 on QQQ / SPY / DAX, absorption makes it worse (reports/mtf_profile.md).
- [x] Ross Cameron small-cap first pullback, five pillars (YouTube xGIa8Vg0PWM). **Result (2026-12-24): refuted**, 4,371 trades lose before costs in both halves (-0.27% / -0.34% gross), more pillars lose more (reports/warrior_pullback.md).
- [x] Low-float runners (Finviz EHGO: 1.1M float, +95% on 64x volume, no news, after reverse split and direct offerings): long and short, overnight, after hours, day 2, 20 days, options, borrow. **Result (2026-12-24): decay is real, not tradeable**: EHGO-type runners OOS -33% median over 20 days, every long leg loses; short book +19%/yr at 100%/yr borrow, -1.5% at 300%, stops kill it; optionable runners don't decay OOS so puts can't help. *Blocked: true float, borrow history, offering filings.* [report](../engine/reports/low_float_runners.md)

## Bond trading ideas (2026-12-24, engine/reports/bond_ideas.md)
- [x] Fallen angels (ANGL vs HYG). **Refuted**: +0.6%/yr, Sharpe 0.22 / 0.14; the edge is all 2020. The equity-options version is *Blocked: no point-in-time ratings history* (fallen_angel_options.md).
- [ ] Bond ETF discount to NAV in a panic. *Blocked: no ETF NAV history* (hyg_nav_discount.md).
- [x] Credit spreads lead stocks (HYG/IEF, BAA10Y). **Refuted** (hyg_credit_putspread.md, flagship credit gate).
- [x] Month-end index extension on LQD/VCIT/AGG/HYG. **Real, but only the Treasury duration effect**: hedged LQD-IEF is about 0 (tsy_month_end.md).
- [x] Interest-rate trend on TLT (3/6/12-month vs T-bills). **Refuted**.
- [x] Credit carry (HYG minus IEF, with and without a 200-day moving-average filter). **Refuted**: short-tail equity beta.
- [x] Ross Cameron small-cap first pullback, five pillars (YouTube xGIa8Vg0PWM). **Result (2026-12-24): refuted**, 4,371 trades lose before costs in both halves (-0.27% / -0.34% gross), more pillars lose more (reports/warrior_pullback.md).

- [x] ATM-offering shorts filtered to IBKR fee >= 10% at entry: median +13% over SPY (n 125) in atm overlay rerun; test IS/OOS, ex-top, worst losses, call cap. [report](../engine/reports/short_leads_real_borrow.md) **Result (Sharpe-3 round 44):** lead, tail-driven; SPY-hedged sleeve at w .5 lifts the mix OOS 2.88 to 3.12 (no-10-best 2.73), survives +25 bp and a one-day-late entry, but without the best 5% of events the sleeve is flat OOS. [report](../engine/reports/sharpe3_round44_short_sleeves.md)
- [x] De-SPAC shell shorts with a fee-spike exit (cover when fee doubles from entry): real borrow cut median over SPY +32 to +25, worst 5% -61 to -124. [report](../engine/reports/short_leads_real_borrow.md) **Result (Sharpe-3 round 44):** refuted; cover-when-fee-doubles sleeve alone OOS 0.32-0.50, mix OOS 2.88 to 2.91 at most. [report](../engine/reports/sharpe3_round44_short_sleeves.md)
- [x] Auditor-resignation shorts as a daily sleeve on the Sharpe-3 mix (real borrow, SPY-hedged and raw). **Result (Sharpe-3 round 44):** refuted; alone OOS -0.81 raw / 0.02 hedged, mix OOS at most 2.88 base; pooling with ATM shorts dilutes. [report](../engine/reports/sharpe3_round44_short_sleeves.md)
- [~] Paper-trade the ATM-offering short (fee >= 10%, SPY-hedged, ~22 sessions): measure fills vs open, whether borrow is actually located at the IBorrowDesk fee, recalls and capacity at $1-10M daily volume. Backtest lifts the mix OOS 2.88 to 3.12 but is tail-driven. [report](../engine/reports/sharpe3_round44_short_sleeves.md) **Running** since 2026-12-25 (log 209): `atm_paper.py`, Celery atm-paper-daily; verdict after >= 30 closed shorts. [paper report](../engine/reports/atm_paper.md)
- [ ] Rerun leveraged-ETF decay with the real SQQQ fee (1.2% vs 4% assumed; ~+0.13 Sharpe estimate, still refuted). Needs ThetaData caches. [report](../engine/reports/etf_borrow_check.md)
- [ ] Load the other IBorrowDesk regions (Canada, Europe, Asia, Mexico zips in project .data) only if a non-US short idea needs them.
- [x] Barchart highest-IV scanner. **Already covered (2026-12-24)**: single-stock IV signals and high-IV premium selling refuted earlier; open only as tie-break score for the top-100 swing sleeve (barchart_high_iv_scanner.md).
- [x] Short-squeeze entry, round 2 (after log 188): (a) precision filters on the watchlist: small shares outstanding / float proxy, SI change between FINRA reports, Reg SHO list + rising FTD; (b) intraday 5m entry on watchlist names (EODHD 1m 2020+: break of prior high / opening-range breakout with relative volume, stop under the breakout bar); (c) short-dated call spreads (7-21d) only after confirmation, 15:50 ThetaData quotes, ask/bid; (d) daily IBKR borrow snapshot started for forward borrow-fee tests. IS 2020-23 / OOS 2024+, medians, ex-top-5%. *Running.* **Options part (c) refuted (log 191)**: 48 long-call and ATM/+20-30% spread configs (7d/14d expiry, exit 2x/5d/10d), every IS and OOS median -45% to -100%, win 12-30%; best intraday long call 14d exit 5d IS -45% OOS -61%.
- [x] IV as the tie-break for the 4% up-day top-100 swing sleeve when slots are full. **Refuted (2026-12-24)**: only 2-3 of 73 trades ever contested; every order within random noise (stack_sleeve_iv.md).
- [ ] Rising single-stock IV (Barchart "IV trend rising"; An-Ang-Bali-Cakici 2014 IV changes). *Blocked: month-end IV cache empty for 2020-05..2023-04; refetch on ThetaData* (stack_sleeve_iv.md).
- [x] Short-squeeze with IBorrowDesk borrow history (fee, fee change, available shares vs 60d peak, previous-day snapshot) in detection and entry. **Refuted** (log 190): AUC 0.804 -> 0.812 OOS, top-0.5% precision 7.4 -> 8.8%; every stock entry OOS median negative (borrow watchlist -8.5%, fee-spike trigger -19.2%). [report](../engine/reports/squeeze_borrow.md).

## New ideas batch (2026-12-24, engine/reports/new_ideas_2026-12-24.md)
All 25 tested 2026-12-24: 0 beat the live stack; verdicts in engine/reports/ideas25_results.md (park: 4 ITM call, 25 conformal strike). Stack runs (engine/reports/ideas25_park.md): ITM call refuted; conformal 10% band lone peak, watch item, recheck OOS mid-2027.

Checked against RESEARCH_LOG and this file: none tried yet. Baseline = full live stack.

- [x] 1. Fixed-premium strike instead of fixed 0.20 delta.
- [x] 2. Broken-wing put butterfly in place of the monthly 2/8% put spread.
- [x] 3. Deep-ITM call as stock replacement for assigned shares.
- [x] 4. In-the-money covered call (0.65-0.75 delta) to exit assigned shares fast.
- [x] 5. Variance-swap-replicated variance risk premium as a size gate.
- [x] 6. GARCH(1,1) / EGARCH forecast vs implied.
- [x] 7. Hidden Markov regime model.
- [x] 8. Change-point detection on QQQ volatility.
- [x] 9. Vol-of-vol gate for the weekly double calendar.
- [x] 10. Sticky-strike vs sticky-delta after down days.
- [x] 11. Skew steepening day-over-day as entry timing.
- [x] 12. Downside / upside semivariance ratio as delta selector.
- [x] 13. Half-Kelly sizing per stack leg.
- [x] 14. Component drawdown / leg correlation risk budget.
- [x] 15. Volatility-managed stack (Moreira-Muir).
- [x] 16. Turbulence index gate.
- [x] 17. Absorption ratio.
- [x] 18. Weekend theta: Friday vs Monday entry.
- [x] 19. Quarterly witching weeks.
- [x] 20. Nasdaq-100 annual reconstitution and special rebalances.
- [x] 21. Leveraged-ETF rebalancing flow at the close.
- [x] 22. Mega-cap earnings-cluster weeks.
- [x] 23. Buyback-blackout share of QQQ cap.
- [x] 24. Meta-labeling the wheel entries.
- [x] 25. Conformal prediction band for the weekly strike.
- [x] 1. Fixed-premium strike instead of fixed 0.20 delta. Refuted, round 41 (engine/reports/sharpe3_round41_wheel_entry_premium.md).
- [x] 2. Broken-wing put butterfly in place of the monthly 2/8% put spread. Refuted, round 43 (engine/reports/sharpe3_round43_rebuilt_legs.md).
- [x] 3. Deep-ITM call as stock replacement for assigned shares. Refuted, round 43 (engine/reports/sharpe3_round43_rebuilt_legs.md).
- [x] 4. In-the-money covered call (0.65-0.75 delta) to exit assigned shares fast. Refuted, round 42 (engine/reports/sharpe3_round42_wheel_strike_timing.md).
- [x] 5. Variance-swap-replicated variance risk premium as a size gate. Proxy VXN - realized tested (round 39): sign flips IS/OOS, not adopted; true replication needs option strip (ThetaData). [report](../engine/reports/sharpe3_round39_garch_vxn.md) **Result (Sharpe-3 round 46):** replicated from the cached QQQ 15:50 chains (corr with VXN 0.987); refuted, IS pick OOS 2.91 / no-10-best 2.50 vs 2.88 / 2.47. [report](../engine/reports/sharpe3_round46_variance_swap_gate.md)
- [x] 6. GARCH(1,1) / EGARCH forecast vs implied. Round 39: VXN - GARCH sign consistent IS/OOS (top decile p4 3.55/5.82, bottom 1.43/1.61) but no sizing beats turbulence + .5 EY on IS; OOS max 2.99. Not adopted. [report](../engine/reports/sharpe3_round39_garch_vxn.md)
- [x] 7. Hidden Markov regime model. Refuted (round 37): best IS pick (turbulence + HMM p>.8) OOS 2.78 < turbulence alone 2.88. [report](../engine/reports/sharpe3_round37_regime_gates.md)
- [x] 8. Change-point detection on QQQ volatility. Refuted (round 37): CUSUM best OOS 2.95 rests on 7% of OOS days; IS-ranked below turbulence alone. [report](../engine/reports/sharpe3_round37_regime_gates.md)
- [x] 9. Vol-of-vol gate for the weekly double calendar. Refuted, round 43 (engine/reports/sharpe3_round43_rebuilt_legs.md).
- [x] 10. Sticky-strike vs sticky-delta after down days. Refuted, round 43 (engine/reports/sharpe3_round43_rebuilt_legs.md).
- [x] 11. Skew steepening day-over-day as entry timing. Refuted, round 42 (engine/reports/sharpe3_round42_wheel_strike_timing.md).
- [x] 12. Downside / upside semivariance ratio as delta selector. Refuted, round 42 (engine/reports/sharpe3_round42_wheel_strike_timing.md).
- [x] 13. Half-Kelly sizing per stack leg. Refuted (round 40, per-leg streams built): half-Kelly OOS 2.74 vs live legs 2.91. [report](../engine/reports/sharpe3_round40_leg_sizing.md)
- [x] 14. Component drawdown / leg correlation risk budget. Refuted (round 37 on EY weight; round 40 on stack legs): mean-variance IS pick OOS 2.89 vs live 2.91. [report](../engine/reports/sharpe3_round40_leg_sizing.md)
- [x] 15. Volatility-managed stack (Moreira-Muir). Refuted on p4 (round 32): every 1/vol, 1/var variant lowers IS (2.95 to 2.01-2.53); best OOS 2.58 vs 2.53. [report](../engine/reports/sharpe3_round32_vol_managed.md)
- [x] 16. Turbulence index gate. LEAD (round 33): halving p4 the day after turbulence > trailing 90th percentile: IS 3.09, OOS 2.78 (p4 2.95 / 2.53); gated p4 + .5 EY OOS 2.88 (was 2.62); tradable QQQ-hedge version OOS 2.78. Next: paper-trade. Universe variants (round 35): OOS 2.79-2.88, IS pick 2.79: honest estimate ~2.8. [report](../engine/reports/sharpe3_round35_turbulence_universe.md) [report](../engine/reports/sharpe3_round33_turbulence_gate.md)
- [x] 17. Absorption ratio. Refuted as a gate (round 34): p4 earns more on high-AR days (IS 4.42 / OOS 3.76). Reversed sizing (1.5x on high AR + round 33 turbulence half-gate) + .5 EY OOS 2.94: weak, direction picked after the fact, not adopted. [report](../engine/reports/sharpe3_round34_absorption_ratio.md)
- [x] 18. Weekend theta: Friday vs Monday entry. Refuted, round 41 (engine/reports/sharpe3_round41_wheel_entry_premium.md).
- [x] 19. Quarterly witching weeks. Refuted on p4 (round 36): flat in witching weeks OOS 2.53 = p4; low inside-Sharpe comes from 2021-22 and 2026 only. [report](../engine/reports/sharpe3_round36_calendar_gates.md)
- [x] 20. Nasdaq-100 annual reconstitution and special rebalances. Refuted (round 38): effect flips sign IS 4.71 / OOS -0.26 inside window; IS pick OOS 2.83 < 2.88. [report](../engine/reports/sharpe3_round38_recon_blackout.md)
- [x] 21. Leveraged-ETF rebalancing flow at the close. Already refuted at the underlying: [lev_etf_close](../engine/reports/lev_etf_close.md)
- [x] 22. Mega-cap earnings-cluster weeks. Refuted (round 36, EODHD calendar): p4 earns more in clusters (IS 5.54 / OOS 3.27), but neither gating nor sizing up beats the turbulence gate alone (best OOS 2.84 vs 2.88). [report](../engine/reports/sharpe3_round36_calendar_gates.md)
- [x] 23. Buyback-blackout share of QQQ cap. Refuted (round 38, 7 mega-cap proxy): heavy-blackout days IS 3.09 / OOS 2.11, sign flips; IS-consistent sizing OOS 2.68. [report](../engine/reports/sharpe3_round38_recon_blackout.md)
- [x] 24. Meta-labeling the wheel entries. Refuted, round 42 (engine/reports/sharpe3_round42_wheel_strike_timing.md).
- [x] 25. Conformal prediction band for the weekly strike. Refuted, round 42 (engine/reports/sharpe3_round42_wheel_strike_timing.md).
- [x] Short-squeeze other side after confirmation: bear call spreads (ATM/+20-30%, +20%/+40%) and long ATM puts. **Refuted** (log 192): spreads held to expiry have positive medians (+4% to +11%, win 57-82%) but every sum negative (full-loss squeezes outweigh credits); puts median -48% to -99%. [report](../engine/reports/squeeze_entry2.md) part (e).
- [ ] Short-squeeze fade: short the stock after the peak (log 193). **Weak lead**: IS-picked config OOS median +2.8% (n22), 60% of configs positive OOS; paper-trade top-0.5% alarm, +40% in 10 days, close 25% under the 5-day high (OOS +17.1%, n46) and the no-detector baseline with real IBKR locates/fees. [report](../engine/reports/squeeze_fade.md). Forward test running since 2026-12-24 (log 195): ledger engine/.cache/paper/squeeze_fade.jsonl, Celery squeeze-fade-paper-daily.
- [x] Short-squeeze bullish premium selling after confirmation: bull put spreads and covered calls. **Refuted** (log 194): positive medians held to expiry (bull put -20%/-40% +2% to +5%; covered call ATM 14d OOS +3.1%) but every sum negative. [report](../engine/reports/squeeze_entry2.md) part (f).
- [x] Short-squeeze long entries at other times (first alarm day, early +15/25%, second leg after a pullback) and a hard-to-borrow universe (fee >= 20%). **Refuted** (log 196): 3% of configs positive median in either half; IS-best +3.6% IS, -7.8% OOS.
- [x] Short-squeeze with short interest / free float (SEC EntityPublicFloat). **Refuted** (log 197): detection no better OOS, long entries 0% positive IS. Needs a point-in-time vendor float history to retest.
- [x] Short-squeeze intraday long entries on the log 196 setups (open, prior-day-high, opening range, 5% dip). **Refuted** (log 198): 0% of configs positive median OOS; the lone dip survivor fails its neighbours.
- [x] Short-squeeze dip entry (log 199) tested properly: walk-forward median -11.3%, neighbours flip. **Refuted** (log 216); ledger paper/squeeze_dip.jsonl keeps running, no longer a lead.
- [x] Short-squeeze way in with an earnings catalyst (hold through the report, or buy after a gap, by alarm / high short interest / control). **Refuted** (log 217): walk-forward alarm -6.6%, high short interest -1.4%. engine/reports/squeeze_earn.md
- [x] Short-squeeze waves: hold the most-shorted basket after it starts beating the market. **Refuted** (log 219): walk-forward hedged -0.1%, raw ex-2021 -1.9%. engine/reports/squeeze_wave.md
- [x] Short-squeeze way in on the short-interest report day (covering under way / shorts piling into a rally). **Refuted** (log 220): walk-forward -3.5% / -5.7%, below all-report control -1.7%. engine/reports/squeeze_siprint.md
- [x] Gamma squeeze: near-the-money call open interest vs share volume on squeeze alarms. **Refuted** (log 222): call OI AUC 0.42 | 0.52, combo 0.63 -> 0.52 OOS; entries negative IS. engine/reports/squeeze_gamma.md
- [x] Short-squeeze way in: calls bought on the alarm day, before confirmation (all 1,993 alarms). **Refuted** (log 223): mean -42% at delta 0.50, spreads 40-110% of mid, mid-to-mid ~0. engine/reports/squeeze_calls.md
- [x] Short-squeeze way in on the Rule 201 short-sale restriction (high-SI names, 10% intraday drop). **Refuted** (log 224): hold 3 -2.3% / -2.4% vs near miss -1.3% / -1.2%; restricted names keep falling. engine/reports/squeeze_ssr.md
- [x] Short-squeeze fade, walk-forward by year with borrow fees. **Still weak** (log 225): next-year mean ex-top 5% +0.7% (n 63) at best; loses in squeeze-wave years. Paper only. engine/reports/squeeze_fade_wf.md
- [x] Squeeze signals (short interest, alarm score, squeeze waves) as accelerant to the buyback lead and the QQQ wheel: none ([report](../engine/reports/squeeze_accel.md), log 236)
- [x] Bull call spread to reach Sharpe 3 (grid, sleeves, overlay on the stack + shells; QQQ/SPY, AAPL/MSFT/NVDA, top-5, top-10, sector ETFs + IWM; 16:15 and 15:50). **Refuted** (engine/reports/bull_call_all.md): no out-of-sample result beats the base (best 2.62 vs 2.65).
- [x] Bull call on the stack's own entry days (pullback10 swing trades, 15:50). *Top-20 names (88 of 163 trades): best 30d expiry w10% full 2.98, OOS 2.68 vs base 2.65 on 14 OOS trades; noise-sized. Next: all ~100 names (day-only fetch, ~20 min), then paper-trade (engine/reports/bull_call_all.md).*
- [ ] Paper-trade the shares sleeve on swing entries (pullback10, 4% rule, top 100, +20% / 21 sessions, 10% per trade, 10% of the stack): 3.08 / OOS 2.77 backtest, the bull call version fails when marked daily (engine/reports/bull_call_all.md). Check overlap with the stack's own swing exposure first.
- [ ] Swing entries on the top 300 with per-trade size scaled by trade count (ranks 101-300 work: +9.4% per trade, 77% win; at fixed 10% the sleeve gets too volatile).
- [ ] IV rank on swing entries needs more full-chain names (only 13 trades on 8 names); calls when IV/RV is cheap win per trade (median +82%) but not at equal risk.
- [ ] Polymarket crypto up/down market making (thread 2026-12-24). *Blocked: no Polymarket book data, needs sub-100 ms infra; unblock with a trade archive + queue-aware backtester (engine/reports/polymarket_mm_thread.md).*
- [ ] Bull call on the stack's own entry days. *Blocked: the swing sleeve's 163 trades span about 100 names, only 20 have 15:50 chains; about 300 h of fetch to unblock (engine/reports/bull_call_all.md).*
- [ ] Polymarket crypto up/down market making (thread 2026-12-24). Built polymm/ (log 204): recorder + queue-aware backtester + paper runner. Next: `deck-stack up polymm-recorder` for 2-4 weeks, then backtest (engine/reports/polymm_build.md).
- [ ] Calendar paper trade: log fill vs mid plus markout at +5/30/60 s and time resting per leg (engine/reports/polymarket_mm_thread.md).
- [ ] Option leg capacity: our size vs quoted bid/ask size at 15:50 (engine/reports/polymarket_mm_thread.md).
- [x] Short-squeeze with a different squeeze definition (shorts covered / run held), alarm refit. **Refuted** (log 200): no better detection, 0 configs positive in both halves.
- [x] Reg SHO threshold-list joiners >= $10, optionable, shortable at IB: plain 20-session short median +4.4% (ex-top5% +3.8%, OOS +10.0%, n 53, worst -60%). Post-hoc subset: confirm on more years / small size. [report](../engine/reports/regsho_short_borrow.md)
- [x] Reg SHO options gated by implied volatility / IV rank (52-week percentile) and IV/RV. **Result:** refuted; low IV rank is the worst bucket (30-day ATM put -53%), high IV rank puts IS +33% / OOS -28% on n 7/8; IV is below realized vol in 62%, so the loss is spread plus the small stock move, not overpriced IV. `engine/reports/regsho_iv_rank.md`
- [ ] Lead from the IV rank split: Reg SHO joiners with IV rank >= 0.5 had plain short median +16.7% (n 13, IS +5.7 / OOS +16.7) vs +1.1% below 0.5. Post-hoc, tiny n; recheck as a stock-short filter when more events exist
- [x] Short-squeeze covering label from IBorrowDesk daily availability. **Refuted** (log 201).
- [x] Short-squeeze stock selection by stacked classic conditions (SI/float, fee, availability, alarm). **Refuted** (log 202). Untested: float size, retail attention.
- [x] Reg SHO lead, deeper look: wider joiner set, holding 5-40 sessions, IWM hedge, squeeze flag, fee buckets. **Result:** the breakout/optionable lead is refuted on n 307 (IS -1.2%). Fee >= 100% at entry on joiners >= $10 holds in both halves. `engine/reports/regsho_lead_deep.md`
- [ ] LEAD: paper trade the Reg SHO joiner short, >= $10, IBKR borrow fee >= 100% at entry, 20 sessions, IWM-hedged, 2-3% per name (backtest median +11%, IS +6.3 n 17 / OOS +11.4 n 46, worst -93%). Log the live fee, availability and recalls **Mix sleeve refuted** (log 211): 31 clean events, sleeve OOS Sharpe 0.14, mix 2.84 vs 2.88. [report](../engine/reports/regsho_short_mix.md)
- [x] High-fee short outside Reg SHO: does an IBKR fee >= 100% (shortable) predict 20-session underperformance on any >= $10 name? **Result:** refuted; the fee alone loses (median -5.7%, n 890, IS and OOS). On the Reg SHO list it holds: +6.9% (n 43, IS +2.9 / OOS +12.2). `engine/reports/fee_shock_short.md`
- [x] High-fee short outside Reg SHO: does an IBKR fee >= 100% (shortable) predict 20-session underperformance on any >= $10 name? This would test whether the fee itself is the signal **Refuted** (log 210): 807 fee crossings, short median -6.9% after fee, long side -2.2%; fee prices the lag. [report](../engine/reports/high_fee_short.md)
- [x] Short-squeeze detection combining volume, option skew / IV, borrow, EODHD news attention, days to cover and insider buying in one model. **Refuted** (log 207).
- [x] Squeeze detection + float size, borrow utilisation proxy (SI / (SI + available)) and retail order flow (Boehmer-Jones-Zhang-Zhang, Polygon trades). **Refuted** (log 208).
- [ ] Squeeze detection + WallStreetBets mention counts. **Blocked** (log 208): Arctic Shift API down 2026-12-25, dated WSB dump on Hugging Face gated. Retry Arctic Shift, get an HF token, or use the Pushshift torrents.
- [x] Crypto funding carry (BTC+ETH basis, minus T-bill) as a Sharpe-3 mix sleeve: refuted, needs 5-10x leverage, negative 2025-26, gain gone at T-bill + 1% financing ([report](../engine/reports/sharpe3_round47_crypto_carry.md), log 212)
- [x] Underwritten follow-on offering short (>= $10) as a Sharpe-3 sleeve: refuted, sleeve OOS -0.48, mix 2.76 vs 2.82 ([report](../engine/reports/followon_short_mix.md), log 213)
- [x] Reverse-split short with real borrow as a Sharpe-3 sleeve: refuted, squeeze tail cancels the +3.4% median ([report](../engine/reports/rsplit_short_mix.md), log 214)
- [~] RUNNING since 2026-12-25 in `atm_paper.py` (src=rsplit, Celery atm-paper-daily). LEAD (log 215): add reverse-split shorts (>= $3, $1M+ dollar volume, shortable, first open > 10 days after execution, 10% close stop) to the stock-offering paper trade; measure locates, fees and stop fills ([report](../engine/reports/short_stop_mix.md))
- [x] REFUTED (log 216) Pool all short event sleeves for breadth: mix OOS 2.46-2.80, worse than the two-leg sleeve. engine/reports/short_pool_mix.md
- [~] LEAD (log 217) Reference + short sleeve + noise band: OOS 3.28, fragile on short-sleeve tails; verdict waits on both paper trades. engine/reports/sharpe3_round48_noise_band.md
- [ ] Borrow-stress dip timing (robust, but hurts the wheel as leveraged overlay; idle-cash only), paper trade: when the market hard-to-borrow share z-score > 1.46 and IWM / QQQ past-20-session return is in its bottom third, add exposure / size up wheel puts for 20 sessions. Recheck monthly; widen n with sector ETFs. `engine/reports/market_borrow_stress.md`
- [x] Long puts after the IBKR fee shock: refuted (spread eats it). `engine/reports/fee_shock_puts.md`
- [x] Long after the fee collapses: refuted. `engine/reports/fee_collapse.md`

## 100 new ideas batch (2026-12-25, engine/reports/new_ideas_2026-12-25.md)
Keyword-checked (with synonyms) against RESEARCH_LOG, pending log, this file, techniques.md and every report: none tried yet. Baseline = full live stack; buy-only.

- [ ] 1. Open-interest wall strike.
- [ ] 2. Smile-residual strike.
- [ ] 3. Underlying rotation by volatility risk premium rank.
- [ ] 4. QQQ-vs-SPY skew selector.
- [ ] 5. QQQ-vs-SPY term-slope selector.
- [ ] 6. SMH wheel sleeve.
- [ ] 7. IBIT wheel sleeve.
- [ ] 8. Cash-settled mini-NDX (XND) / NDX puts instead of QQQ.
- [ ] 9. Delta-hedged wheel put.
- [ ] 10. SPY puts as the crash hedge for a QQQ book.
- [ ] 11. SMH put spread as the crash hedge.
- [ ] 12. Spot-up / vol-up warning gate.
- [ ] 13. QQQ volatility risk premium seasonality.
- [ ] 14. Portfolio-margin sizing.
- [ ] 15. Hierarchical risk parity across legs and sleeves
- [ ] 16. Constant-proportion portfolio insurance on the whole stack.
- [ ] 17. Stack equity-curve filter.
- [ ] 18. Leg losing-streak pause.
- [ ] 19. Margin-requirement change events.
- [ ] 20. Rebalancing tolerance bands for long-only sleeves.
- [ ] 21. Home-made economic surprise index.
- [ ] 22. GDPNow revisions
- [ ] 23. Recession probability + Sahm rule
- [ ] 24. Senior Loan Officer survey tightening
- [ ] 25. Bank reserves weekly change
- [ ] 26. Discount window / emergency lending spikes
- [ ] 27. ACM term premium
- [ ] 28. Lumber futures momentum -> homebuilders
- [ ] 29. Baltic Dry Index momentum -> EEM / industrials.
- [ ] 30. OPEC+ meeting days.
- [ ] 31. EIA natural-gas storage (Thursday 10:30).
- [ ] 32. Heat waves / cooling degree days
- [ ] 33. FX volatility spike gate.
- [ ] 34. Korea first-20-days exports -> SMH
- [ ] 35. Japan MoF weekly foreign portfolio flows -> EWJ.
- [ ] 36. Stock-bond correlation sign gate.
- [ ] 37. Quarter-end window dressing.
- [ ] 38. Bank earnings kickoff day
- [ ] 39. European close reversal (11:30 ET)
- [ ] 40. Friday afternoon drift
- [ ] 41. Fed communication days other than decisions:
- [ ] 42. MSCI index review effective dates.
- [ ] 43. S&P 500 deletions rebound.
- [ ] 44. IPO quiet-period end (day 25) analyst initiations.
- [ ] 45. IPO first anniversary
- [ ] 46. Uplisting
- [ ] 47. Big sell-side investor conferences.
- [ ] 48. CME Bitcoin futures weekend gap.
- [ ] 49. Cybersecurity breach 8-K Item 1.05
- [ ] 50. Securities class action filing
- [ ] 51. Convertible pricing-day dip.
- [ ] 52. Guidance raise without an EPS beat
- [ ] 53. AI-mention intensity in earnings releases
- [ ] 54. Director (non-CEO/CFO) resignation 8-K Item 5.02
- [x] 55. Insider share pledging REFUTED (log 243): flagged -0.08%/mo, removal gain 0. `engine/reports/ideas100_sec_events.md`
- [x] 56. Bitcoin-treasury companies' mNAV. NEAR-MISS (log 243): mNAV<=1.5 MSTR else BTC 43.8%/0.80/-65% vs MSTR 31.4%/0.72; 45 months, stale XBRL holdings; needs weekly 8-K holdings. `engine/reports/ideas100_sec_events.md`
- [ ] 57. Rising-star upgrades
- [ ] 58. Founder-led companies
- [x] 59. Beneish M-score REFUTED (log 243): flagged names do not lag. `engine/reports/ideas100_sec_factors.md`
- [x] 60. R&D-capitalised value. REFUTED (log 243): +0.05%/mo, OOS -0.29. `engine/reports/ideas100_sec_factors.md`
- [x] 61. Quality minus junk REFUTED (log 243): -0.01%/mo, OOS -0.42. `engine/reports/ideas100_sec_factors.md`
- [x] 62. Asset growth REFUTED (log 243): +0.09%/mo t 0.8, ex best 10 months -0.12. `engine/reports/ideas100_sec_factors.md`
- [x] 63. Net-net (NCAV) stocks. REFUTED (log 243): median month -0.05%, DD -72.7%. `engine/reports/ideas100_sec_factors.md`
- [x] 64. Acquirer's multiple REFUTED (log 243): -0.13%/mo. `engine/reports/ideas100_sec_factors.md`
- [ ] 65. Dogs of the Dow / Small Dogs.
- [ ] 66. Analyst neglect. *Blocked: no analyst-coverage history.* `engine/reports/ideas100_sec_blocked_66_67.md`
- [ ] 67. Headcount growth *Blocked: employee count not in XBRL frames; needs per-company companyfacts / 10-K text.* `engine/reports/ideas100_sec_blocked_66_67.md`
- [ ] 68. Lobbying spend
- [ ] 69. Tax-refund season.
- [ ] 70. Stocktwits message volume and bull ratio.
- [ ] 71. Robinhood popularity
- [ ] 72. App downloads / web traffic
- [x] 73. BDC NAV discount. REFUTED (log 243, thin data): cheapest tercile -0.21%/mo. `engine/reports/ideas100_sec_events.md`
- [ ] 74. Port of LA/Long Beach container imports
- [ ] 75. Ichimoku cloud on QQQ
- [ ] 76. Nasdaq-100 new highs minus new lows
- [ ] 77. QQQ total option volume spike.
- [ ] 78. Parabolic SAR trailing stop
- [ ] 79. Aroon trend filter
- [ ] 80. Efficiency-ratio allocator.
- [ ] 81. Semiconductor billings (WSTS/SIA monthly)
- [ ] 82. Gasoline demand (EIA weekly product supplied)
- [ ] 83. Cocoa futures -> HSY/MDLZ
- [ ] 84. USDA egg prices -> Cal-Maine (CALM)
- [ ] 85. Coffee futures -> SBUX
- [ ] 86. Cass freight shipments / truck tonnage
- [ ] 87. ETH/BTC ratio momentum rotation.
- [ ] 88. Kalshi CPI distribution vs option-implied CPI-day move.
- [ ] 89. Kalshi S&P / Nasdaq daily range markets vs SPY/QQQ 0DTE options.
- [ ] 90. Kalshi city high-temperature markets vs NOAA forecast.
- [ ] 91. Polymarket Fed-decision odds vs fed funds futures.
- [ ] 92. Favorite-longshot bias on Polymarket.
- [ ] 93. Binance / Coinbase new listing announcement drift
- [ ] 94. Weekly fund flows.
- [ ] 95. Polymarket recorder: book imbalance as BTC 15m predictor.
- [ ] 96. Deribit 25-delta risk reversal extremes -> IBIT call / put spread choice
- [ ] 97. CPI component surprise.
- [x] 98. Semiconductor inventory days. REFUTED (log 243): SMH when inventory days fall 10.0%/0.60 vs hold 27.8%/0.97. `engine/reports/ideas100_sec_events.md`
- [ ] 99. GPU rental prices.
- [ ] 100. Foreign Treasury holdings (TIC).
- [ ] Borrow-stress gates, paper-track: skip buyback-authorization trades when stress z > IS 80th pct; 1.5x wheel puts for 20 sessions after QQQ dip + stress. `engine/reports/borrow_stress_gate.md`
- [ ] Short-interest avoid list for long picks: drop top-quintile % shorted names (FINRA), and sectors with short covering (-0.70%/month). `engine/reports/stock_short_interest.md`, `sector_short_interest.md`
- [ ] Buyback-authorization trades: prefer high % shorted names (+0.65 vs +0.17, p 0.04), paper-track. Recheck sector short interest industrials when OOS n >= 15.
- [x] Finish market short-interest dynamics: done (250); lead = dip + low daily short-volume ratio.
- [ ] Dip + low FINRA daily short-volume ratio (250): overlap with borrow stress dip; test as gate / sizing on the main strategy; paper-track IWM / QQQ.

## 100 new ideas batch (2026-12-26, engine/reports/new_ideas_2026-12-26.md)

Keyword-checked against engine/RESEARCH_LOG.md, docs/things_to_try.md, engine/techniques.md, docs/*.md, all engine/reports and the 2026-12-24 / 2026-12-25 batches. Baseline: main strategy (mix_sweep). Buy-only, strikes by delta, IS 2020-23 / OOS 2024+.

- [ ] 1. Theta-per-day expiry picker.
- [ ] 2. Intraday implied-volatility spike entry.
- [ ] 3. Thursday close-out of the weekly put.
- [ ] 4. Event-free vs event-spanning expiry.
- [ ] 5. Component put basket vs index put.
- [ ] 6. Ratio put calendar as the crash hedge.
- [ ] 7. Long call calendar as the bull leg.
- [ ] 8. Call-skew-picked bull call deltas.
- [ ] 9. Bull call delta reset.
- [ ] 10. Post-FOMC afternoon put sale.
- [ ] 11. Opex-week vanna drift with shares.
- [ ] 12. TQQQ cash-secured put at matched tail risk.
- [ ] 13. Assigned-shares exit on the noise-band sell signal.
- [ ] 14. Cross-underlying double calendar.
- [ ] 15. Risk-neutral skewness and kurtosis gate.
- [ ] 16. Martin SVIX expected-return bound.
- [ ] 17. Jump-variation gate.
- [ ] 18. Jobless-claims trend regime.
- [ ] 19. NY Fed Weekly Economic Index momentum.
- [ ] 20. Money-market fund asset surge.
- [ ] 21. QQQ creations and redemptions.
- [ ] 22. Bank credit growth regime (H.8).
- [x] 23. Bottom-up Nasdaq-100 earnings growth. REFUTED (log 243): IS works, OOS reverses; QQQ-when-rising 10.1%/0.84 vs QQQ 18.9%/1.00. `engine/reports/ideas100b_sec_macro.md`
- [ ] 24. Withheld-tax nowcast.
- [ ] 25. Liquidity-drain days.
- [ ] 26. Exponentiated-gradient online weights.
- [ ] 27. James-Stein shrinkage of the mix weights.
- [ ] 28. Maximum-diversification weights.
- [ ] 29. CVaR-constrained fit.
- [ ] 30. Quarterly profit ratchet.
- [ ] 31. Overlay correlation spike cut.
- [ ] 32. Crude-oil implied-volatility spike gate.
- [ ] 33. Gold implied-volatility lead.
- [ ] 34. Japanese 10-year yield jump gate.
- [ ] 35. Semis-vs-software tilt of the shares slice.
- [ ] 36. European bank stress lead.
- [ ] 37. Foreign net purchases of US equities (TIC).
- [ ] 38. Bitcoin-leads-Nasdaq breakout.
- [ ] 39. Asian tech currencies.
- [ ] 40. Safe-haven bid gate.
- [ ] 41. Deribit put/call volume ratio.
- [ ] 42. Deribit block call buying.
- [ ] 43. Deribit term-structure inversion as capitulation buy.
- [ ] 44. Deribit quarterly expiry drift.
- [ ] 45. BTC volatility risk premium sizing.
- [ ] 46. Binance listing count as froth gate.
- [ ] 47. IBIT covered call on the BTC sleeve.
- [ ] 48. Spot-BTC ETF creation flow.
- [ ] 49. BTC hour-of-day entry.
- [ ] 50. Bitcoin miner equities lead.
- [ ] 51. Far-out-of-the-money call open interest as froth exit.
- [ ] 52. BTC on US CPI days.
- [x] 53. Billings growth minus revenue growth. REFUTED (log 243): +0.14%/mo, ex best 10 -0.30. `engine/reports/ideas100b_sec_fetched.md`
- [x] 54. Remaining performance obligation acceleration. REFUTED (log 243): +0.10%/mo, ex best 10 -0.44. `engine/reports/ideas100b_sec_fetched.md`
- [x] 55. Stock-compensation-adjusted free-cash-flow yield. REFUTED (log 243): -0.02%/mo. `engine/reports/ideas100b_sec_fetched.md`
- [x] 56. Operating leverage. REFUTED (log 243): -0.02%/mo, gated +0.07. `engine/reports/ideas100b_sec_factors.md`
- [x] 57. Effective tax rate drop as an avoid filter. REFUTED (log 243). `engine/reports/ideas100b_sec_factors.md`
- [x] 58. Goodwill impairment kitchen sink. REFUTED (log 243): median -0.22%, drop 10 best -3.48%. `engine/reports/ideas100b_sec_fetched.md`
- [x] 59. Interest coverage in rising-rate regimes. REFUTED (log 243): IS +0.23 / OOS -0.31 flip. `engine/reports/ideas100b_sec_factors.md`
- [x] 60. Days-sales-outstanding jump as an avoid filter. REFUTED as avoid; long leg NEAR-MISS (log 243): flagged +0.38%/mo t 2.4, 0 weight in main. `engine/reports/ideas100b_sec_factors.md`
- [x] 61. Capex-to-depreciation harvest. REFUTED (log 243): median -0.43%/mo. `engine/reports/ideas100b_sec_fetched.md`
- [x] 62. Gross-margin stability. REFUTED (log 243). `engine/reports/ideas100b_sec_factors.md`
- [x] 63. R&D jump. NEAR-MISS (log 243): +0.42%/mo t 2.7 (OOS +0.83), half Nasdaq tilt, 0 weight in main. `engine/reports/ideas100b_sec_factors.md`
- [x] 64. Net operating assets. NEAR-MISS weak (log 243): +0.17%/mo t 1.6, ex best 10 months +0.03, 0 weight in main. `engine/reports/ideas100b_sec_factors.md`
- [x] 65. Cash-based operating profitability. REFUTED (log 243). `engine/reports/ideas100b_sec_factors.md`
- [x] 66. Diluted-vs-basic share gap. REFUTED as avoid; largest-gap long leg NEAR-MISS (log 243): +0.26%/mo t 2.6, 0 weight in main. `engine/reports/ideas100b_sec_fetched.md`
- [x] 67. Late 10-Q vs own history. REFUTED (log 243): late filers -0.35% vs on-time -0.10% over 60 sessions. `engine/reports/ideas100b_sec_late10q.md`
- [x] 68. Fundamentally weighted Nasdaq-100. REFUTED on return (log 243): revenue-weighted 16.1%/1.09/-24% vs cap 17.3%/1.02/-32%. `engine/reports/ideas100b_sec_macro.md`
- [ ] 69. Dow Jones Industrial Average additions and deletions.
- [ ] 70. Product-launch keynotes.
- [ ] 71. Social Security payment Wednesdays.
- [ ] 72. Dividend initiations.
- [ ] 73. Negative pre-announcement count.
- [ ] 74. Year-end bank balance-sheet window.
- [ ] 75. Hedge-fund crowding from 13F.
- [ ] 76. Fed speech blackout window.
- [ ] 77. China Golden Week.
- [ ] 78. 10b5-1 plan adoptions (Item 408, 2023+).
- [ ] 79. Polymarket recession odds as stack gate.
- [ ] 80. Policy odds swings -> sector ETFs.
- [ ] 81. Category calibration.
- [ ] 82. Kalshi CPI mean vs consensus.
- [ ] 83. Tariff odds gate.
- [ ] 84. Kalshi year-end index range vs options.
- [ ] 85. Prediction-market uncertainty index.
- [ ] 86. Late-market momentum.
- [ ] 87. Earnings markets vs implied move.
- [ ] 88. First-hour range sets the put delta.
- [ ] 89. Intraday option-volume bursts.
- [ ] 90. Fear-price divergence at 11:00.
- [ ] 91. Monday-morning dip buy.
- [ ] 92. Top-20 intraday breadth.
- [ ] 93. IBIT opening premium/discount to BTC.
- [ ] 94. Software job postings.
- [ ] 95. Container freight rates.
- [ ] 96. Bond fund outflow streaks.
- [ ] 97. Defense vendor payments.
- [ ] 98. Customs deposits.
- [ ] 99. Strategic Petroleum Reserve releases.
- [ ] 100. First-time lobbying registrants.
