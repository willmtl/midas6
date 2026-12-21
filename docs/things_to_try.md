# Midas6 things to try

The [experiment guide](experiment_guide.md) covers all 68 entries in the same order. Each plan defines inputs, timing, comparison groups, expected outputs and checks for misleading results.

Before using flagship forward returns to evaluate these ideas, work through the [implementation audit and correction checklist](flagship_audit.md).

These are open research questions. Check the [research log](../engine/RESEARCH_LOG.md) and existing experiments before starting. Link any prior work and record what the new test would add.

## Suggested first pass

Start with the registry, then build historical comparisons, strategy health monitoring and a consolidated exposure report. Use those results to design allocation and execution experiments. Start collecting execution observations early so the sample can grow while other work proceeds.

## Research backlog

### 1. Adaptive strategy allocation

- [ ] Test whether regime and strategy health signals improve allocation across rotation, the QQQ wheel, value, momentum and cash. Freeze the allocation rule before each walk-forward window. Compare net returns, drawdown and turnover against fixed weights and equal weights at comparable risk.

### 2. Strategy decay detector

- [ ] Extend [forward scoring](../backend/forward_score.py) to compare realized excess returns, drawdown, signal frequency, win rate and payoff distributions with historical expectations. Replay alerts on held-out periods and measure false alarms and detection delay before using them for allocation.

### 3. Historical market similarity

- [ ] Use [market diary](../engine/diary.py) features such as breadth, volatility, rates, credit spreads and sector leadership to find 20–50 similar past sessions. Use only outcomes available at the query date and space matches apart to avoid counting one episode repeatedly.
- [ ] Show matching dates, sample size, 5-, 20- and 60-session return distributions, adverse moves and strategy results. Compare forecast accuracy with unconditional history and simple regime buckets.

### 4. Options execution intelligence

- [ ] Extend [wheel replay](../engine/live/replay.py) with observed order and quote histories. Capture submissions, modifications, cancellations, partial fills, unfilled orders and subsequent quotes. Keep simulated and observed fills separate.
- [ ] Compare time of day, midpoint limits, repricing and skipping. Measure fill probability, premium after costs, missed trades and adverse price moves after fills.

### 5. Institutional accumulation signals

- [ ] Test whether sequences of dark pool activity, insider buying, unusual options activity, short interest changes, analyst revisions, holdings changes and price-volume divergence outperform individual signals. Use publication timestamps and remove one input at a time to measure its contribution.

### 6. Counterfactual portfolio simulator

- [ ] Replay trades with a one-day entry delay, five extra holding days, the underlying or a benchmark substitute. Preserve cash, collateral and overlapping position constraints. Report paired return differences and check whether patterns persist in a later period.

### 7. Hidden portfolio exposure

- [ ] Combine direct holdings, ETF constituents and option deltas by issuer and sector. Report shared factor exposures, selloff correlations and cash needed for simultaneous assignments. Replay historical crises and hypothetical shocks across all books together.

### 8. Searchable research registry

- [ ] Index ten existing studies first, including rejected ideas. Record hypothesis, parameters, data version, dates, Git commit, benchmark, metrics, held-out results, number of variants, limitations, verdict and links to code and reports.
- [ ] Try finding prior put-sale studies by overnight gap, IV and earnings exclusions. Record missing metadata before automating registration for new runs.

### 9. Earnings contagion

- [ ] Start with semiconductor suppliers after a major chipmaker reports. Define peer groups before each event, align release times with tradable sessions and exclude overlapping peer earnings. Measure immediate reactions, drift and reversals against sector-matched controls.

### 10. Daily AI research briefing

- [ ] Generate a premarket summary of overnight changes, regime shifts, strategy health, positions requiring review, new signals, historical matches and upcoming events. Link claims to timestamped calculations, flag stale inputs and audit a sample against the source data.

## Additional experiments

Start with news versus price reaction and drawdown attribution. Next try staggered rotation, ranking confidence, expected move exhaustion, assignment recovery and corporate language changes, in that order.

### Equity signals

- [ ] **11. Failed breakdown recovery.** Compare stocks reclaiming a 52-week low within three sessions with those that stay below it. Start both groups at the same decision time.
- [ ] **12. Bad news immunity.** Test whether stocks holding steady after negative news outperform peers with similar news.
- [ ] **13. Good news rejection.** Track stocks falling after positive earnings surprises for subsequent weakness.
- [ ] **14. Second-wave momentum.** Compare initial breakouts with second breakouts after a rally and consolidation.
- [ ] **15. Quiet accumulation.** Test whether rising volume during range compression predicts expansion and whether direction is predictable.
- [ ] **16. Relative strength during panic.** Track recovery leadership among stocks that stay positive through consecutive market selloffs.
- [ ] **17. Former leader resurrection.** Compare recovering former leaders with other rebounds after prolonged underperformance.
- [ ] **18. Fundamental acceleration.** Compare changes in revenue growth with growth levels using only published results.

### Options

- [ ] **19. Volatility surface dislocation.** Test whether outliers relative to nearby strikes and expiries normalize after spreads and fees using synchronized executable quotes.
- [ ] **20. Expected move exhaustion.** Freeze the implied move at the start of each week. After an early approach to that boundary, measure continuation, reversal and volatility expansion or contraction.
- [ ] **21. Earnings uncertainty transfer.** Measure changes in implied volatility for peers yet to report after a major company announces. Compare repricing with subsequent realized moves.
- [ ] **22. Assignment recovery.** Compare immediate, delayed, partial and no covered calls after QQQ assignment. Test waiting for a positive session or normalized volatility. Track recovery time, premium, total return and forgone upside.

### Portfolio construction

- [ ] **23. Staggered rotation.** Rebalance a quarter of the book in each of the first four weeks. Compare timing sensitivity, turnover, drawdown and net return with [single-date rotation](../backend/rebalance_timing_study.py).
- [ ] **24. Ranking confidence.** Keep incumbents until a challenger clears a score margin. Compare turnover savings with missed returns.
- [ ] **25. Drawdown source attribution.** List strategy and position losses, inactive strategies, shared exposures, diversifiers and recovery time for each major drawdown. Check against the [swing study](../engine/reports/swing_calls.md).
- [ ] **26. Capital recycling.** Measure genuinely idle capital after reserving collateral and settlement cash. Simulate temporary uses and stress concurrent assignments and withdrawals.

### Alternative data and news

- [ ] **27. Corporate language changes.** Compare risk disclosures and management commentary across consecutive SEC filings. Test returns after publication.
- [ ] **28. Analyst disagreement.** Compare rapidly widening and narrowing estimate dispersion, controlling for changes in analyst coverage.
- [ ] **29. Supply-chain propagation.** Test whether customer earnings and guidance predict supplier outcomes using relationships known at announcement time.
- [ ] **30. Market narrative lifecycle.** Define emergence, acceleration, saturation and exhaustion from news available at each date. Compare subsequent theme returns by phase.
- [ ] **31. News versus price reaction.** Combine items 12 and 13 with positive news followed by gains, negative news followed by losses and neutral news followed by large moves in either direction. Estimate expected reactions from prior events. Test whether the gap between expected and observed reactions predicts returns over 1, 5, 10, 21 and 63 sessions after the reaction window. Control for market, sector, volatility and earnings.

## Experiments 32–46

Review the [wheel execution audit](wheel_audit.md) before interpreting the contract-sizing and liquidity studies.

Start with 46 to measure how quickly existing signals lose value. For each study, freeze the primary horizon and comparison before testing. Use the first tradable observation after publication, include delisted names, deduct costs and reserve a later period for confirmation. Report sample sizes and confidence intervals clustered by event date. Treat inconclusive results as open questions.

### 32. Earnings date changes

- [ ] Archive successive calendar snapshots with retrieval timestamps. Separate company-confirmed changes from vendor estimates and calendar corrections. If historical snapshots are missing, collect prospectively.
- [ ] Compare five-session sector-relative returns after advances, delays and unchanged dates matched on original reporting week and company size. Keep the signal only if the direction repeats outside the discovery period after excluding simultaneous guidance.

### 33. Buyback credibility

- [ ] Join [8-K buyback announcements](../engine/experiments/buyback_8k.py) to the next four reported quarters of repurchase spending, issuance and split-adjusted shares. Separate companies that retire shares from those offsetting compensation.
- [ ] At each new announcement, score only previously completed programs. Compare 63-session returns with the announcement-only baseline and a trailing net-buyback-yield control. Require incremental performance beyond both.

### 34. Management forecast accuracy

- [ ] Save original revenue guidance ranges and first reported actuals on the same fiscal and accounting basis. Score the last eight completed quarters by midpoint error, range width and persistent optimism.
- [ ] Compare drift over 21 sessions after similar guidance increases from historically accurate and inaccurate issuers. Match on analyst surprise. Drop the signal if broad guidance ranges or one industry explain the result.

### 35. Earnings quality deterioration

- [ ] From as-filed statements, flag rising trailing earnings alongside declining operating cash flow. Split working-capital changes into receivables, inventory and payables. Compare the same fiscal quarters to limit seasonality.
- [ ] Test whether a veto improves the value book over 63 sessions relative to both the unchanged book and its existing accrual factor. Track avoided losses and missed winners separately.

### 36. Institutional exits

- [ ] Measure worsening reactions to favorable news and abnormal downside volume before the next ownership filing. Use subsequently published reductions in institutional ownership as labels, respecting filing delays and amendments.
- [ ] Compare prediction accuracy against volume alone. Separately measure 21-session returns starting when the price signal was known. Retain as a risk flag only if it improves both ownership prediction and downside outcomes.

### 37. Dual-class share divergence

- [ ] Map simultaneous share classes to issuers. Adjust for conversion terms, dividends and splits. Estimate each pair's normal premium from trailing observations and flag unusually wide deviations.
- [ ] Measure five-session convergence using synchronized executable quotes on both legs. Include borrow availability, fees and failed fills. Reject apparent convergence driven by stale quotes or unavailable short inventory.

### 38. Sector leadership persistence

- [ ] For each leading sector, decompose the previous month's gain into the largest three contributors and the remaining historical constituents. Record equal-weight breadth alongside cap-weighted performance.
- [ ] Match sectors on prior momentum and volatility. Compare next-month rank retention and drawdown for narrow versus broad rallies. Require improvement over the [rotation baseline](../engine/experiments/etf_rotation_momentum.py) across multiple sectors.

### 39. Recovery sequencing

- [ ] Start an episode at the first 10% benchmark drawdown and classify it using rates, credit and breadth known that day. Measure the order in which sectors regain their prior highs, including unrecovered sectors.
- [ ] Learn sector order from earlier episodes only. On the next episode compare a fixed 63-session allocation with equal weights. Report results leaving out each crisis in turn and avoid a conclusion from a single recovery.

### 40. Contract sizing sensitivity

- [ ] Extend the [whole-contract study](../engine/RESEARCH_LOG.md) by replaying identical paths with cash just above and below each additional contract threshold. Perturb deposits, fees and assignment cash independently.
- [ ] Count changed orders, idle cash, time until paths reconverge and worst drawdown differences. Compare a fixed cash reserve with simple rounding down. Require lower sensitivity without violating collateral limits.

### 41. Options liquidity deterioration

- [ ] Compare bid-ask spreads with the same underlying, delta, expiry bucket and time of day over the prior month. Remove crossed and stale quotes. Separate underlying volatility from changes in option liquidity.
- [ ] Test next-session realized volatility and execution cost against an implied-volatility-only model. Evaluate whether skipping unusually wide quotes improves net results after counting missed fills.

### 42. Reporting delays and withdrawn guidance

- [ ] Distinguish formal postponements, late-filing notices and guidance withdrawals from routine rescheduling in 32. Timestamp the first public notice and group repeated announcements into one episode.
- [ ] Measure 1-, 5- and 21-session downside relative to matched distressed firms. Compare a temporary exclusion with the [late filing study](../engine/experiments/late_filing.py). Require fewer severe losses after accounting for rebound opportunities.

### 43. Debt maturity pressure

- [ ] Extract debt due within 12 months, unrestricted cash, trailing free cash flow and debt coupons from published filings. Compare the uncovered maturity amount with available refinancing rates at the filing date.
- [ ] Match on industry, leverage and size. Compare subsequent 126-session drawdowns and equity issuance in rising and falling rate periods. Keep the measure only if it adds information beyond leverage alone.

### 44. Customer concentration

- [ ] Build dated supplier-customer links from disclosed revenue shares. Keep anonymous customers unassigned and expire stale relationships. Tag customer guidance cuts after each disclosure.
- [ ] Compare 21-session reactions among suppliers with high and low disclosed exposure to the same customer. Require a consistent relationship with exposure after sector adjustment and excluding supplier earnings dates.

### 45. Strategy capacity

- [ ] Replay frozen orders at increasing portfolio sizes using trailing dollar volume, quoted depth and participation limits. Carry unfilled quantities forward only until signal expiry and count missed trades.
- [ ] Plot net excess return, fill rate and days to liquidate by size. Report the first size at which net excess return disappears or the strategy cannot exit within its holding window. Repeat with lower depth during drawdowns.

### 46. Signal expiration

- [ ] Replay each timestamped signal at the first executable price and after 1, 3, 5 and 10 sessions. Keep the original exit fixed in the primary test and repeat with a constant holding period to isolate entry timing. Record signals that expire before entry.
- [ ] Plot paired net excess returns, drawdowns and sample counts by delay. Estimate the last delay with positive net excess return supported by the held-out confidence interval. Mark uncertain cases unresolved and compare capacity estimates from 45 with this window.

## Experiments 47–52 from the overlay review

The [overlay audit](wheel_audit.md) identified cases where order timing can change what the portfolio holds. Replay these studies offline under the same cost and held-out evaluation rules as experiments 32–46.

### 47. Cost of waiting for settlement

- [ ] Compare waiting for settlement, buying back before replacement and the historical same-day overlap as a simulation-only reference. Retain intraday quotes, assignments and outstanding collateral at each decision.
- [ ] Report idle sessions, execution costs, peak obligations and next-day losses. Compare only policies that stay under the same aggregate cap. Separate near-strike expiries from comfortably out-of-the-money contracts.

### 48. Protection gaps after a missed spread purchase

- [ ] Record every intended protective spread purchase, missing leg, rejected order and first subsequent executable pair. Compare daily retries with waiting for the next scheduled trigger. Simulate consecutive outages during volatile weeks.
- [ ] Measure unprotected hours, worst market move during each gap, hedge cost and portfolio drawdown. Retain retries if they improve held-out downside protection after costs.

### 49. Take-profit sensitivity to actual debit

- [ ] For each spread retain the original midpoint, average fill, commissions and exit quotes. Compare the 4x midpoint trigger with 4x actual all-in debit using executable closing proceeds.
- [ ] Count disagreeing exits and compare realized profit, holding time and drawdowns after selling the hedge. Report partial fills separately. Label paper fills separately from observed executions.

### 50. Competition for the same contract

- [ ] Log cases where the wheel, calendar and protective spread want the same contract. Compare skipping the later trade, moving to an adjacent strike and reserving the contract for the hedge. Keep original risk limits.
- [ ] Compare missed protection, changes in delta, execution costs and portfolio results. Reject any policy that leaves ownership ambiguous or unintentionally offsets another strategy's position.

### 51. Shortened trading sessions

- [ ] Compare the early-close skip with a simulated decision 15 minutes before the actual close and a next-session decision. Use timestamped quotes and the exchange calendar.
- [ ] Compare missed rolls, assignment exposure and execution costs with ordinary sessions matched for volatility and time to expiry. Report event counts and leave the rule unchanged if too few independent holidays are available.

### 52. Double-calendar strike substitutions

- [ ] When the desired weekly strike is missing in the monthly chain, compare skipping with moving both expiries to the nearest common strike. Require identical strikes per side and a shared later expiry for both long legs.
- [ ] Measure changes in initial delta, debit, bid-ask cost and worst weekly loss across calm and volatile weeks. Accept substitutions only within a predefined delta tolerance and the existing debit budget.

## Experiments 53–60 from the accounting review

Read the [accounting audit](accounting_audit.md) before comparing archived and regenerated reports. Start with 59 as a deterministic control, then run 53 and 57 to quantify uncertainty in the reported figures.

### 53. Option valuation during quote outages

- [ ] Measure how intrinsic-only marks change reported risk relative to executable quotes.

### 54. Portfolio resilience to trading halts

- [ ] Test whether delayed liquidation changes which strategies survive a drawdown.

### 55. Earnings concentration across holdings

- [ ] Test whether a shared event budget reduces losses when several issuers report together.

### 56. Expiry concentration and cash demand

- [ ] Compare clustered and staggered expirations while holding initial option risk approximately constant.

### 57. Dependence on the valuation clock

- [ ] Find out whether apparent diversification comes from pricing the two books at different times.

### 58. Cash-flow sequence risk

- [ ] Measure whether scheduled withdrawals force position reductions during recoveries.

### 59. Corporate-action invariance

- [ ] Verify that economically equivalent share and price representations lead to the same research conclusions.

### 60. Cost of rejected orders

- [ ] Quantify how frequently order rejection changes the portfolio path and masks implementation problems.

## Experiments 61–68 on earnings and volatility

Read the [earnings and volatility audit](event_volatility_audit.md) first. Start with 61 and 62 to verify the event labels. Run 63 before interpreting 64 so both estimates use the same eligible strikes.

### 61. Earnings shock sensitivity to missing observations

- [ ] Measure how missing reaction prices affect stress estimates and position eligibility.

### 62. Uncertain announcement times

- [ ] Quantify how the before-open versus after-close assumption changes event windows and simulated decisions.

### 63. Strike availability and implied earnings moves

- [ ] Test whether choosing a nearby complete call-put pair introduces bias when the closest strike is incomplete.

### 64. Reliability of two-expiry event estimates

- [ ] Determine when the two-expiry variance estimate adds predictive information beyond the first straddle.

### 65. Disagreement between American and European option models

- [ ] Identify contracts where the pricing model changes strike selection or rejects an otherwise plausible signal.

### 66. Volatility signal sensitivity to quote density

- [ ] Test whether adding more simultaneous contracts changes a signal even when the market has not changed.

### 67. Volatility around shortened sessions

- [ ] Measure sensitivity of same-day implied volatility to the time remaining until the actual expiry cutoff.

### 68. Post-earnings volatility forecast recovery

- [ ] Measure how long a single earnings jump distorts volatility estimates used beyond the announcement.

## Engineering work to support the experiments

- [ ] Create a shared experiment runner that saves registry entries and reproducible results.
- [ ] Compare duplicate root and backend scripts, then document the authoritative implementation for each workflow.
- [ ] Add a root README covering architecture, data dependencies and common commands.
- [ ] Update the [engine README](../engine/README.md) to distinguish research, replay and live capabilities.
- [ ] Flag stale marks in forward scoring and distinguish missing quotes from confirmed delistings. Report sensitivity to unresolved recovery values.
- [ ] Add regression cases for duplicate ETF picks, execution timing, financing and partial reporting periods.
- [ ] Track all tested variants per hypothesis, apply multiple-testing controls and reserve an untouched evaluation period.
