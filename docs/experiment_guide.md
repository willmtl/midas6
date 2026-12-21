# Midas6 experiment guide

Use the [backlog](things_to_try.md) to track progress. Use this guide to design a run, inspect the output and decide whether a result warrants another test. Numbers in the examples are hypothetical. Thresholds, dates and sample sizes are proposed starting points unless an entry explicitly refers to an existing implementation. None of these entries establishes a profitable strategy.

## Where to start

- **Infrastructure and portfolio decisions (1–10).** Begin with 8, then test the registry on a rejected study and one that still runs.
- **Event and options studies (11–22).** Use 31 to define shared news data for 12 and 13. Keep price forecasts and volatility forecasts separate.
- **Portfolio and disclosure studies (23–31).** Reconcile the portfolio ledger in 25 before evaluating a new overlay.
- **Issuer behavior and market structure (32–44).** Check historical data availability before designing the sample. Start collecting snapshots if revisions have overwritten original observations.
- **Capacity and execution (45–52).** Measure decay in 46 before estimating capacity in 45. Start the overlay studies from the [execution audit](wheel_audit.md).
- **Valuation and portfolio resilience (53–60).** Start with the [accounting audit](accounting_audit.md). Separate accounting controls from changes in investment policy.
- **Earnings and volatility (61–68).** Use the [input audit](event_volatility_audit.md) to check the data before comparing forecasts. Keep event windows, quote snapshots and exclusions identical across models.

## Shared protocol

1. **Register the question.** Record the decision being changed, the existing policy, expected direction, primary outcome, holding period, cost assumptions, minimum useful change and reasons to abandon the idea. Record every variant tried, including abandoned variants.
2. **Check what was knowable.** Store observation time, public release time, vendor arrival, decision time and earliest possible fill separately. Use timezone-aware timestamps and exchange sessions. For a signal requiring the completed closing bar, use a later executable quote. Preserve corrections as distinct versions.
3. **Build the universe.** Reconstruct membership and eligibility on each decision date. Retain delisted companies, failed orders and missing marks with explicit reasons. Report how many rows each filter removed. Never use future membership to fill historical gaps.
4. **Split by time.** Choose training, validation and final evaluation dates before fitting. Purge training rows whose outcome windows overlap the next split. Use expanding or rolling training windows and record the retraining cadence. A period already inspected for this idea is development data.
5. **Compare like with like.** Use the same timestamps, available capital, financing, dividends, corporate actions, order sizes and fees for the candidate and benchmark. Include idle cash. Report both absolute results and the paired difference. Keep simulated quotes, paper executions and observed fills separate.
6. **Measure uncertainty.** Count independent events alongside trade count. Resample complete dates or episodes together where exposures overlap. Report interval estimates and sensitivity to costs and influential periods. Apply a declared multiple-testing correction across related hypotheses. Preserve an inconclusive verdict when coverage is thin.
7. **Record a verdict.** Distinguish failed data checks, insufficient evidence, rejected hypothesis and a candidate for prospective validation. A candidate must clear the registered economic threshold on untouched data and pass its operational checks. Never connect a research result directly to order submission.

## Minimum evidence to retain

| File or record | Required contents |
|---|---|
| Run manifest | Experiment number, run ID, parent run, commit, data vintage, dependencies, parameters, seed, calendar, units and data source |
| Eligibility table | Stable issuer or contract identifier, observation time, decision time, eligible flag, exclusion reason and available source version |
| Paired outcomes | Decision ID, policy, entry and exit time, requested and filled quantities, cash flows, exposure, costs, benchmark and missing-data reason |
| Validation summary | Fold dates, primary and secondary metrics, event counts, uncertainty, number of variants, worst cases and sensitivity checks |
| Decision record | Prior expectation, actual finding, largest contrary observation, limitations, verdict and next falsifiable question |

For a nontrading tool such as the registry or briefing, use a fixed set of retrieval or reporting tasks in place of trades. Preserve expected answers, source versions, observed answers, mismatches and time to complete each task.

## Experiment plans

### 1. Adaptive strategy allocation

**Data and timing.** Freeze one monthly return stream per strategy after costs. Start with a fixed mix and shift at most ten percentage points per rebalance according to the previous month's regime and health reading. Freeze the mapping for the next year.

**Comparison.** Run fixed weights, equal weights, regime alone, health alone and the combined rule with the same volatility target and cash yield. Charge costs on both the underlying trades and changes in allocations.

**What to report.** Publish monthly target versus realized weights and a return bridge separating timing, cash and costs. Reject a gain that disappears after matching market exposure or removing the strongest year.

### 2. Strategy decay detector

**Data and timing.** Build a reference distribution from historical trades available before each monitoring date. Track rolling 63-session excess returns and the last 30 closed trades separately. Mark insufficient history explicitly.

**Comparison.** Replay normal periods and synthetic deteriorations with lower win rates, larger losses or fewer opportunities. Keep the underlying calendar intact. Distinguish a missing price feed from a strategy that genuinely stopped producing signals.

**What to report.** Report false alarms per strategy-year, median days to detection and missed deteriorations. Choose thresholds on training data against a declared false-alarm budget. Alerts remain advisory during forward validation.

### 3. Historical market similarity

**Data and timing.** Standardize each diary feature using expanding historical medians and interquartile ranges. Compare observations at the same reporting frequency. Carry a weekly value forward only after publication and store its age.

**Comparison.** For a 20-session forecast, exclude candidates whose subsequent 20 sessions are incomplete. Select neighbors greedily by distance and remove overlapping outcome windows. Repeat independently for the other horizons.

**What to report.** Output the neighbor dates, feature distances and forecast intervals. Score the probability of a positive return by mean squared probability error against historical frequency. Show insufficient history when fewer than 20 independent matches remain.

### 4. Options execution intelligence

**Data and timing.** Store decision, submission, acknowledgement, modification, cancellation and execution times in UTC. Join a quote snapshot to each action by contract and record the intended quantity, executed quantity, fees and remaining quantity.

**Comparison.** Compare the original midpoint with each execution using the correct side. For a sale at 1.95 against a 2.00 midpoint the shortfall is $5 per standard 100-share contract before fees. Value unfilled quantities at the same fixed cutoff.

**What to report.** Show completion rate, median and worst-decile shortfall, and subsequent midpoint changes at one and five minutes. Separate stale markets, partial fills and outright rejections. Never infer a fill solely from a displayed midpoint.

### 5. Institutional accumulation signals

**Data and timing.** Create one timestamped row per public observation. Rank each series against the issuer's previous year and attach an explicit missing-data indicator. Treat off-exchange prints as unsigned unless direction can be established independently.

**Comparison.** Start with an insider purchase followed within ten sessions by unusual volume. Compare with reverse order, each event alone and shuffled event dates within the same sector and month. Add further inputs one at a time.

**What to report.** Report distinct issuers, 21-session sector-relative returns and downside tails. Reject a model that learns vendor coverage, company size or the release schedule instead of event ordering.

### 6. Counterfactual portfolio simulator

**Data and timing.** Clone the complete account immediately before each decision. Preserve open orders, unsettled cash, share lots, outstanding option obligations and the next scheduled rebalance. Change one decision in each clone.

**Comparison.** Run both a local trade comparison and a full portfolio replay. An extra five holding days may displace a later trade. Log the displaced order and its subsequent contribution rather than assuming another pool of capital.

**What to report.** Produce one paired row per decision with entry, exit, fees, later trades displaced and final equity difference. Require an unchanged clone to reproduce the original ledger before comparing alternatives.

### 7. Hidden portfolio exposure

**Data and timing.** Join each dated ETF position to the most recently published constituent file. Include residual cash and unknown holdings. Convert options to signed share equivalents with contract multipliers and record gross obligations separately.

**Comparison.** Reconcile a direct holding plus its ETF allocation by issuer. Reprice options under joint spot and volatility shocks because starting delta alone misses nonlinear losses. Stress multiple short puts being assigned on the same day.

**What to report.** Deliver a table of gross and net issuer exposure, unclassified weight, cash required and resulting shortfall. Verify the ETF decomposition sums to its original market value without counting the ETF again.

### 8. Searchable research registry

**Data and timing.** Give each experiment a stable identifier and each execution a distinct run identifier. Save the parent run, code revision, data cutoff, input hashes, parameter file, search count, benchmark, output paths and reason for the verdict.

**Comparison.** Backfill five retained and five rejected studies. Have a reviewer retrieve a known result from its hypothesis alone and reproduce one row from the recorded inputs. Mark missing historical snapshots as unavailable.

**What to report.** Pass when all ten records link to their evidence and a deliberate parameter change creates a distinct run. Never overwrite a failed result with a later success. Store paths relative to the repository.

### 9. Earnings contagion

**Data and timing.** Use the original report timestamp and the peer list known before the announcement. Split premarket and after-close events. Exclude peers with their own results or material disclosures in the reaction window.

**Comparison.** Match each peer with an industry control of similar size and prior market sensitivity. Measure the opening gap separately from the next one, five and ten sessions. Repeat on pseudo-event dates for the same firms.

**What to report.** Report by reporting issuer and event date. Count ten suppliers reacting to a single announcement as one event cluster. Require the effect to survive removal of the largest reporting issuer.

### 10. Daily AI research briefing

**Data and timing.** Build a frozen input bundle at a fixed premarket cutoff. Include the last completed session, feed timestamps, positions, scheduled events, score revisions and citations to underlying records. Generate numerical statements from the bundle.

**Comparison.** Replay a normal morning, a holiday, a missing feed, conflicting timestamps and an amended earnings release. Verify statements against the information available at that cutoff without using later revisions.

**What to report.** Keep the original bundle and generated report together. Every number must reconcile to its source. Suppress stale rankings, identify unknowns and check that the briefing never creates orders or changes strategy settings.

### 11. Failed breakdown recovery

**Data and timing.** Compute the minimum low over the preceding 252 sessions excluding today. Trigger on a close below that level and classify recovery only after the third subsequent close. Reset after a distinct breakdown episode.

**Comparison.** Enter both recovered and unrecovered groups at the next available open after classification. Match initial breach depth, prior volatility, liquidity and industry. Exclude artificial breaks caused by splits.

**What to report.** Compare 5- and 21-session excess returns, additional downside and the fraction falling below the old low again. Include failed and delisted recoveries. Reject results dependent on prices before classification.

### 12. Bad news immunity

**Data and timing.** Deduplicate syndicated stories using issuer, event and first public timestamp. Freeze the sentiment model and classify negative events without viewing subsequent prices. Define resilience as a nonnegative sector-adjusted first-session response.

**Comparison.** Match resilient and declining names on event category, sentiment intensity, prior momentum and market volatility. Separate results announced outside regular hours. Begin measurement after observing the reaction.

**What to report.** Show the response distribution and subsequent 21-session difference by event type. Repeat with earnings removed to isolate ordinary news. Treat this and experiment 31 as related tests.

### 13. Good news rejection

**Data and timing.** Use the last consensus snapshot before the release and the initially announced earnings figure on a consistent per-share basis. Flag positive surprises followed by negative first-session sector-adjusted returns.

**Comparison.** Compare with positive surprises of similar magnitude whose shares rose. Separate guidance cuts, revenue misses and major cost disclosures. Test whether these explain apparent rejection.

**What to report.** Measure continuation and rebound at five and 21 sessions. Compare with a simple negative-price-reaction rule. If guidance explains the entire difference, record a conditional result and avoid counting independent signals.

### 14. Second-wave momentum

**Data and timing.** Freeze a first breakout at a close above the prior 63-session high. Define consolidation as ten sessions with a range smaller than the initial advance. Require a second close above that range before entry.

**Comparison.** Compare buying the second breakout with buying all initial breakouts. Also evaluate a matched first-breakout group held until the second decision date. Include first breakouts that never produce a second signal in the strategy simulation.

**What to report.** Report opportunities lost while waiting, capital utilization, 21-session returns and worst excursion. Reject apparent improvement caused by excluding failed first breakouts from the initial strategy.

### 15. Quiet accumulation

**Data and timing.** Rank the last ten sessions of share turnover and high-low range relative to each stock's prior year. Start with turnover above the 80th percentile and range below the 20th. Remove share-count discontinuities.

**Comparison.** Compare high volume alone, compressed range alone, their intersection and neither. Measure realized volatility over the next ten sessions separately from signed price change. Separate scheduled earnings windows.

**What to report.** Report expansion frequency, median absolute move and net directional return. If only volatility is predictable, retain it as a volatility feature and record the directional hypothesis as unsupported.

### 16. Relative strength during panic

**Data and timing.** Define a panic episode using two consecutive benchmark losses and a cumulative decline below the trailing fifth percentile. Freeze survivors with positive returns on both days. Suppress repeated triggers during the same episode.

**Comparison.** Compare with low-beta and defensive-sector controls matched on prior momentum. Measure the next 5 and 21 sessions from a common entry irrespective of whether the benchmark subsequently recovers.

**What to report.** Break down results by rebound and continuing selloff after calculating the full sample. Report evidence by independent panic episode and check whether leadership survives excluding the strongest recovery.

### 17. Former leader resurrection

**Data and timing.** At each month-end identify firms previously in the top decile of 12-month industry-relative performance that subsequently spent six months below the industry median. Flag the first return to positive three-month relative performance.

**Comparison.** Compare with firms recovering from similar drawdowns without prior leadership. Match liquidity, sector and size, and separately test whether simple current momentum selects the same names.

**What to report.** Report subsequent 63-session returns, repeat failure below the recovery level and concentration by market cycle. Require incremental performance after controlling for current momentum.

### 18. Fundamental acceleration

**Data and timing.** Use first-published quarterly revenue and calculate year-over-year growth. Subtract the preceding quarter's year-over-year growth to measure acceleration in percentage points. Flag acquisitions, currency changes and fiscal-calendar shifts.

**Comparison.** Form groups with similar growth levels but different acceleration. Compare within industry using the first session after filing availability. Repeat excluding acquisitions and exceptionally small prior-year revenue bases.

**What to report.** Report monotonicity across acceleration groups and 63-session returns. Compare with growth alone and analyst revisions. Flag data restatements that would have changed the historical signal.

### 19. Volatility surface dislocation

**Data and timing.** Use a single synchronized chain snapshot. Exclude adjusted contracts, locked or crossed markets, missing bids and stale legs. Fit the local volatility surface without the contract under test using neighboring strikes and maturities.

**Comparison.** Compare the model residual with the contract's bid-ask interval. Track convergence over a fixed interval using executable sides for entry and unwind. Include hedging costs and identify whether convergence came from a stale neighbor refreshing.

**What to report.** Report residual size in spread units, executable opportunities, hedge turnover and net results. Reject anomalies that exist only at midpoint or disappear when timestamps are tightened.

### 20. Expected move exhaustion

**Data and timing.** Freeze Friday's underlying close and the following weekly expiry's at-the-money straddle midpoint as a move proxy. With spot at 500 and a premium of 10, reaching 508 or 492 uses 80% of that proxy. Keep the denominator fixed.

**Comparison.** Record the first crossing by Tuesday's close. Match on starting implied volatility, direction, event calendar and days remaining. Compare subsequent movement from the next tradable quote through expiry with similar weeks below the threshold.

**What to report.** Report separate probabilities of reversal, continuation and finishing outside the original band. Measure remaining realized volatility separately. Do not interpret a straddle premium as a calibrated confidence interval.

### 21. Earnings uncertainty transfer

**Data and timing.** Select peers with upcoming reports whose dates were already known. Capture fixed-delta, constant-maturity implied volatility immediately before and after the reporting company's announcement. Record whether each option spans the peer's own event.

**Comparison.** Subtract sector-wide volatility changes using matched nonreporting peers. Separate the period before the peer's report from its own earnings jump. Match the realized variance window to the option horizon.

**What to report.** Report peer volatility repricing, subsequent realized variance and executable returns by earnings spacing. Reject transfer effects caused by a contract rolling across the peer's report date.

### 22. Assignment recovery

**Data and timing.** Start all branches from identical assigned shares, strike, premium, fees and cash. Record assignment time and first available trading session. Define recovery against pre-assignment account equity including realized option income.

**Comparison.** Compare immediate calls, a three-session delay, first positive close, volatility normalization, half coverage where whole contracts permit and uninterrupted shares. Keep strike selection and expiry policy constant once eligible.

**What to report.** Report median recovery time, unresolved recoveries, additional drawdown and upside forgone. Include accounts that never recover by sample end. Verify that one assigned lot cannot support a fractional call.

### 23. Staggered rotation

**Data and timing.** Partition capital into four fixed accounts. Rebalance on the first session of each of the first four calendar weeks with trading days in the month. Use only data available before each tranche's decision.

**Comparison.** Simulate independent lots and an aggregated account that nets opposing trades when operationally possible. Compare with each single-date strategy and their average. Keep cash, distributions and turnover costs consistent.

**What to report.** Measure dispersion across starting dates, worst rolling year and net return. Reject a timing benefit that depends on using month-end rankings unavailable to earlier tranches.

### 24. Ranking confidence

**Data and timing.** Convert scores to same-date within-sector percentiles. Retain an eligible incumbent unless a challenger exceeds it by five percentile points. Always honor hard eligibility and risk exclusions. Specify deterministic handling of ties.

**Comparison.** Compare zero, five and ten point buffers with the same turnover model. Log every blocked replacement and track both securities through the next rebalance. Keep the five-point rule primary.

**What to report.** Decompose the net difference into avoided costs and missed relative return. Report holding duration, turnover and sector drift. A buffer fails when it merely postpones losses or materially increases concentration.

### 25. Drawdown source attribution

**Data and timing.** Use a daily portfolio equity series adjusted for external transfers. Locate the last high, trough and first recovery for each nonoverlapping drawdown. Keep unrecovered episodes open. Reconcile each day's equity movement to position P&L, financing, fees and cash.

**Comparison.** For a 100 to 90 decline, contributions of −7, −4 and +1 reconcile to −10. Do not add each sleeve's independent worst day. Rebuild the portfolio without one sleeve at a time, retaining cash and constraints.

**What to report.** Publish peak-to-trough and trough-to-recovery contributions separately. Verify the known swing inactivity window against the original report. Identify hedges that helped inside the actual loss window and flag unexplained residuals.

### 26. Capital recycling

**Data and timing.** Construct an intraday cash ledger distinguishing settled cash, receivables, pending purchases, reserved collateral and withdrawal requests. Deduct each obligation once. Track the earliest time each temporary placement can be liquidated.

**Comparison.** Replay an idle-cash baseline and a short-duration alternative after spreads, settlement delays and yield. Stress simultaneous assignment, a delayed liquidation and an unexpected withdrawal on a shortened trading day.

**What to report.** Report incremental net income alongside minimum available cash, forced liquidations and missed orders. A single uncovered obligation disqualifies a policy under the tested constraints.

### 27. Corporate language changes

**Data and timing.** Match successive filings of the same form and issuer. Extract risk factors and management discussion, strip repeated headers and normalize table formatting. Keep added and removed passages with accession and publication times.

**Comparison.** Compare changes in uncertainty, financing constraints and customer dependence with the issuer's own prior variation. Use document-length changes and industry boilerplate revisions as controls. Manually label a blinded sample of differences.

**What to report.** Report extraction errors, substantive change frequency and 63-session industry-relative downside. Require results to survive removal of template revisions and lengthy acquisition disclosures.

### 28. Analyst disagreement

**Data and timing.** Select outstanding estimates for the same fiscal period and measure dispersion using the median absolute deviation scaled by share price. Record active analyst count, age of estimates and the direction of the consensus revision.

**Comparison.** Compare widening with narrowing dispersion holding revision direction constant. Repeat with the same analyst panel at both dates to isolate forecaster entry and exit. Exclude mechanical fiscal-year rollover.

**What to report.** Report next-report surprise magnitude separately from 21-session signed returns. Retain as a risk indicator only if dispersion improves uncertainty forecasts without relying on coverage changes.

### 29. Supply-chain propagation

**Data and timing.** Use dated reports and previously disclosed supplier links. Store customer report timestamp, guidance direction and supplier exposure at the time. Exclude supply relationships discovered from later filings.

**Comparison.** Start with multiple suppliers of the same reporting company. Benchmark against industry peers with similar size and price sensitivity. Separate the supplier's immediate opening gap from subsequent drift before its own report.

**What to report.** Measure whether information arrives immediately or over several sessions. Cluster inference by customer announcement and rerun without the largest network. Experiment 44 tests exposure intensity within this design.

### 30. Market narrative lifecycle

**Data and timing.** Build theme dictionaries using only documents available before each training cutoff. Count distinct publishers and issuers, merge syndicated stories and measure weekly attention relative to the prior year.

**Comparison.** Define emergence by rising coverage from a low base, acceleration by widening issuer breadth, saturation by high but flat coverage, and exhaustion by falling breadth. Assign states prospectively without referencing the later price peak.

**What to report.** Record transitions, state duration and 21-session theme returns after controlling for momentum. Test an untouched set of themes and report how often apparent emergence fades without a rally.

### 31. News versus price reaction

**Data and timing.** Assign sentiment using only the first public story. Estimate expected first-session sector-relative reaction from earlier events of the same type with similar intensity and pre-event volatility. Save actual minus expected reaction. A predicted −4% and observed −1% produces a +3 percentage point residual.

**Comparison.** Cross negative, neutral and positive news with positive and negative reactions. Compare residual ranks with raw sentiment and raw reaction separately. Enter after the full reaction window, merge duplicate stories and separate earnings.

**What to report.** Choose 21 sessions as the primary horizon and disclose the four secondary horizons. Show cell counts, gross and net differences and uncertainty by issuer and event date. Count experiments 12 and 13 within this family.

### 32. Earnings date changes

**Data and timing.** Preserve every calendar version with issuer, fiscal period, first-seen timestamp, announced date and confirmation status. A date moving from Thursday to Monday is a change only if both records refer to the same fiscal quarter.

**Comparison.** Measure session displacement and time remaining to the revised event. Compare advances and delays separately. Use unchanged announcements sampled on the same observation date to avoid choosing controls based on future stability.

**What to report.** Show a revision timeline for sampled issuers. Report how many events lack a reliable prior snapshot and whether results change when the actual earnings day is excluded.

### 33. Buyback credibility

**Data and timing.** Maintain separate fields for authorization size, gross repurchases, employee issuance, acquisition shares and actual split-adjusted outstanding shares. A 5% reduction from purchases offset by 4% new issuance produces only a 1% net reduction on a common starting base.

**Comparison.** Distinguish authorizations renewed before expiry from new programs. At the next announcement use only completed programs with all four quarters already public. Match on starting valuation, balance sheet and cash generation.

**What to report.** Publish authorization-to-spend and spend-to-retirement ratios. Report firms with no history separately. Reject apparent credibility built from the future completion rate of the program being traded.

### 34. Management forecast accuracy

**Data and timing.** Record each original range, midpoint, publication date, forecast horizon and accounting definition. Match full-year estimates with full-year results. Keep shortened fiscal years and withdrawn forecasts in explicit categories.

**Comparison.** Use absolute midpoint error normalized by prior-year revenue for accuracy and signed error for bias. Compare forecasts issued equally far ahead. Restart the manager-specific history when leadership changes and retain a firm-level control.

**What to report.** Show how many forecasts support each score, calibration by range width and the effect of removing chronically conservative issuers. Never count revised guidance as the original forecast.

### 35. Earnings quality deterioration

**Data and timing.** Convert year-to-date cash flow disclosures into standalone quarters before constructing trailing totals. Align currency, fiscal period and restatement vintage. Scale the earnings-to-cash gap by lagged assets.

**Comparison.** Attribute the gap to receivables, inventory, payables and other adjustments. Compare with same-quarter industry peers and a control for rapid sales growth. Inspect whether the gap reverses in the following filing.

**What to report.** Show the baseline and filtered books with identical rebalance dates. Report contributions by issuer and how often the veto blocks a future winner. Flag sectors where the cash-flow measure lacks comparable definitions.

### 36. Institutional exits

**Data and timing.** Freeze a manager cohort before the prediction quarter. Adjust holdings for stock splits, identify reporting amendments and track the changing shares-outstanding denominator. Never code a missing filing as an observed sale.

**Comparison.** Use the change in shares reported by continuing managers as the primary label. Hold out entire quarters and compare precision among the highest-risk decile at a common alert count. Run a price-only baseline.

**What to report.** Publish label coverage and false positives by sector. Describe the label as a delayed reported ownership change. It cannot establish which institution initiated a specific transaction.

### 37. Dual-class share divergence

**Data and timing.** Verify matching economic interests and track voting differences, conversion ratios, dividends and class-specific events. Model the log price ratio using the previous 126 common sessions. Exclude periods with announced conversion or tender terms.

**Comparison.** Enter a paper pair only after both executable sides are observed. Compare a two-standard-deviation deviation with matched ordinary days. Charge financing on both legs, recall costs and failed second-leg execution.

**What to report.** Report half-life estimates with unresolved events retained, drawdown per pair and contribution of the largest issuer. A persistent voting premium invalidates a mechanical parity assumption.

### 38. Sector leadership persistence

**Data and timing.** Reconstruct beginning-of-month constituent weights. A sector gaining 4% with 3 percentage points from three constituents has a 75% concentration share. For flat or negative returns use absolute contributions to avoid division by near-zero gains.

**Comparison.** Compare leadership persistence across narrow and broad months conditional on previous rank. Repeat after removing the largest constituent and with an equal-weight sector proxy. Keep the historical member list fixed within each month.

**What to report.** Report next-month transition probabilities, benchmark-relative loss and how many sectors produced the finding. Separate broad participation from a single company's sustained momentum.

### 39. Recovery sequencing

**Data and timing.** Mark the first drawdown threshold crossing and prevent a second episode until recovery. Freeze sector reference highs at the trigger. Track days to regain each high, including censored observations when the sample ends first.

**Comparison.** Compare early recovery order with a baseline ranked by drawdown depth. Recompute predictions excluding each past episode and show separate results for rate-driven, credit-driven and unclassified declines.

**What to report.** Publish an episode-by-sector table of recovery days and the tradeable return from the decision date. Qualify the estimate if the episode count is small or one crisis determines the entire order.

### 40. Contract sizing sensitivity

**Data and timing.** For a 550 strike and 100-share multiplier, one contract requires 55,000 in strike notional. With no other obligations, 109,999 supports one contract and 110,000 supports two before fees and reserves.

**Comparison.** Replay paired accounts just above and below each threshold using identical subsequent quotes. Apply actual fees before sizing and keep the configured cap constant. Trace divergent assignments through the next time positions coincide.

**What to report.** Report the fraction of days with different quantities, median time to reconverge and the sensitivity of worst loss to a small cash change. Distinguish an order threshold effect from return differences caused by starting wealth.

### 41. Options liquidity deterioration

**Data and timing.** Use time-stamped bid, ask, quote size, underlying price, delta, maturity and quote age. Scale the spread by midpoint and also retain absolute cents so low-priced options do not dominate. Align observations to a fixed time of day.

**Comparison.** Compare instruments with similar spot moves and implied volatility but different spread changes. Repeat excluding the first and last minutes of trading. Require both sides to be executable for the intended size or model partial fills.

**What to report.** Publish the incremental error reduction for next-session volatility and realized shortfall by spread group. Count opportunities lost to skipped trades. Reject an effect that disappears after age and depth controls.

### 42. Reporting delays and withdrawn guidance

**Data and timing.** Group notices by issuer and fiscal period. Record first public notice, promised date, subsequent clarification and final filing date separately. Classify each event using only the reason disclosed at that instant.

**Comparison.** Compare formal delays with issuers facing similar prior drawdowns and leverage. Count repeated postponements as one episode. Include suspensions and unresolved listings in a separate missing-outcome table.

**What to report.** Measure the number of severe losses avoided per excluded trade and rebound return forgone. Report calendar-only changes from 32 separately. Retain unknown causes as unknown.

### 43. Debt maturity pressure

**Data and timing.** Extract contractual maturities by year and identify secured debt, variable rates, unrestricted cash and committed financing. Keep source filing references for each amount. Flag currency mismatches and unavailable terms.

**Comparison.** For 120 million due, 40 million usable cash and 30 million expected free cash flow, the scenario gap is 50 million before committed facilities. Stress a lower cash-flow case and higher funding costs using assumptions fixed before evaluation.

**What to report.** Show estimated gaps under each scenario and subsequent issuance, refinancing or missed maturity outcomes. Compare with a simple net-debt ratio. Exclude periods where maturity dates cannot be aligned reliably.

### 44. Customer concentration

**Data and timing.** Use the disclosed percentage of sales to a named customer as of the customer event. Keep ranges as intervals. Store disclosure age and concentration at the previous filing and avoid guessing identities of unnamed customers.

**Comparison.** Compare high and low exposure to the same guidance shock and repeat using only disclosures less than one year old. Include a group of unrelated firms. Separate recent customer losses from reductions in quarterly guidance.

**What to report.** Report the return difference per ten percentage points of disclosed exposure and confidence intervals by customer. Re-estimate without the largest customer and disclose selection bias from unnamed firms.

### 45. Strategy capacity

**Data and timing.** Use an asset grid spanning the intended account size. At each size scale target orders, round to allowed lots and cap participation using lagged volume. Keep outstanding orders in the allocation ledger. Use option depth separately from underlying volume.

**Comparison.** At 5% participation in 100,000 shares of daily volume, a 12,000-share order needs at least three sessions under a constant-volume assumption. Compare this horizon with the remaining signal life. Stress half-depth and doubled spreads.

**What to report.** Output the first binding constraint by symbol and account size, including missed exits. Report an interval between the last passing size and first failing size. Avoid interpolating beyond measured liquidity.

### 46. Signal expiration

**Data and timing.** Preserve the original decision time, entry eligibility, planned exit and signal version. Generate delayed entries from the same signal even if it disappears later. Record three outcomes separately for filled, expired and untradeable opportunities.

**Comparison.** A five-session delay on a trade scheduled to exit after three sessions becomes a missed trade under the fixed-exit rule. Keep its cash in the portfolio. In the constant-duration comparison allow the exit to move and account for overlap.

**What to report.** Show net returns across all opportunities and among fills only. Compare delay curves across regimes and identify whether decay comes from lost winners or increased costs. Do not promote the best delay selected from the holdout.

### 47. Cost of waiting for settlement

**Data and timing.** Save the old option's strike, remaining quantity, current spot, closing ask, new contract bid and available collateral before each candidate replacement. Distinguish position removal from submission of a closing order.

**Comparison.** Three outstanding 550 puts reserve 165,000 of strike notional. A new identical lot would raise the combined obligation to 330,000 until release. Use this as a regression case alongside partial fills and assignment near the strike.

**What to report.** Publish idle days and foregone premium beside maximum simultaneous obligations and closing costs. Any policy exceeding the account cap fails the operational check regardless of average return.

### 48. Protection gaps after a missed spread purchase

**Data and timing.** Start the gap clock at the missed purchase decision. Link each later attempt to that decision until a confirmed fill or strategy cancellation. Distinguish unavailable strikes, unavailable quotes, rejected orders and parked drafts.

**Comparison.** Reproduce the missed-pair case with spot fixed at 600 and a valid pair available the next session. Repeat with spot falling before the retry. Log the intended strikes and updated strikes to measure basis changes.

**What to report.** Report unprotected time by cause, price movement during gaps, cost of retrying and protection at the next shock. Count unresolved gaps through the last observation instead of dropping them.

### 49. Take-profit sensitivity to actual debit

**Data and timing.** For a quoted debit of 2.00 and an actual debit of 2.15, the two fourfold thresholds are 8.00 and 8.60 before fees. Calculate closing proceeds from selling the long leg and buying back the short leg at executable sides.

**Comparison.** Replay both triggers from the same filled quantity. Apply entry and exit charges once and separate triggered, submitted and filled times. Count a touched midpoint without a tradable exit as an unfilled opportunity.

**What to report.** Report the number and direction of differing exits, average realized multiple and loss after early removal of protection. Preserve actual fill provenance so a simulated fill cannot be mistaken for broker evidence.

### 50. Competition for the same contract

**Data and timing.** Build a table keyed by account, contract identifier, expiry, right, strike and owning strategy. Include pending orders and filled positions. Identify both opposite-side netting and same-side contracts with ambiguous attribution.

**Comparison.** Construct a collision between a calendar long put and the proposed spread's long put. Compare the original strike, a valid adjacent strike and skipping. Recompute width, delta, debit and maximum loss after any substitution.

**What to report.** Verify that closing either strategy leaves the other's position unchanged. Report conflicts per rebalance, change in expected protection and days with no acceptable substitute. Reject contracts with unresolved ownership.

### 51. Shortened trading sessions

**Data and timing.** Generate decision times from actual session closes in exchange time. For a 13:00 local close the experimental observation is 12:45. Keep the default runner's 15:30 window unchanged while measuring this offline.

**Comparison.** Separate expiring positions from optional new trades. Match shortened sessions to full sessions by remaining time, volatility and moneyness. Flag stale quotes and any event occurring after the simulated decision cutoff.

**What to report.** Report eligible events, skipped obligations and adverse overnight movement by policy. List the underlying dates so a single exceptional holiday can be identified. No live schedule change follows automatically.

### 52. Double-calendar strike substitutions

**Data and timing.** Record desired and available strikes in both expirations. If a weekly 653 put has monthly candidates at 650 and 655, compare only strikes listed in both chains. Reprice both weekly and monthly legs after the change.

**Comparison.** Require the two short contracts to have the same expiry and both longs to share a strictly later expiry. Compare exact matches, substitutions and skipped pairs under identical time and cash budgets. Reject duplicate contract identifiers.

**What to report.** Report the debit difference per complete calendar, shift in net delta and missed trades. Verify expiry order, strike equality for each side and sufficient capital before any performance comparison.

### 53. Option valuation during quote outages

**Data and timing.** Archive the contract, spot, days remaining, last valid bid and ask, intervening dividends and volatility at each valuation. Flag whether the quote was absent, crossed or stale. Keep estimated marks out of the execution ledger.

**Comparison.** Hide quotes in a complete historical sample for one, two and five sessions. Compare intrinsic, last valid time value plus current intrinsic, and neighboring-strike estimates with the withheld ask. Mask entire volatile sessions as well as independent quotes. A 100 put at spot 90 has 10 intrinsic. If the withheld ask is 12.50, intrinsic alone understates a standard contract's liability by 250.

**What to report.** Show median and worst-decile liability error, changes in maximum drawdown and strategy rank reversals. Repeat on real outages using the first subsequent valid quote as a separate, imperfect check. Label estimates as uncertain if errors cluster in crashes.

### 54. Portfolio resilience to trading halts

**Data and timing.** Join timestamped halt and resumption records to held quantities, working orders, corporate actions and the last executable price. Distinguish exchange halts from vendor gaps by cross-checking another feed. If halt history is unavailable, identify all injected cases as synthetic.

**Comparison.** Freeze the affected position through the halt. Prevent fills, reserve collateral and queue risk exits until executable quotes resume. Compare the result with a clean-data replay and a stress case in which several correlated names halt together. Include names that never reopen.

**What to report.** Measure days trapped, unmet liquidation targets, blocked replacement orders and loss at reopening. Separate the estimated mark during suspension from the price obtained afterward. Reject policies that require proceeds from an unavailable sale to fund another trade.

### 55. Earnings concentration across holdings

**Data and timing.** Before each close, map known announcements to their first tradable session. Build groups by sector and common revenue exposure. Capture shares, short puts and ETF look-through weights at that instant. Include a separate category for uncertain announcement timing.

**Comparison.** Compare the existing name-level limits with a group limit at the same overall exposure. Stress all members of a group together using historical shocks estimated before that date. For a company reporting after Monday's close and another before Tuesday's open, both reactions belong to Tuesday.

**What to report.** Report maximum loss in overlapping windows, missed upside, turnover and the number of times the group limit binds. Cluster observations by reporting week. Require a benefit across multiple earnings seasons after matching average cash balances.

### 56. Expiry concentration and cash demand

**Data and timing.** For every open contract retain expiration, multiplier, underlying, strike, signed quantity, collateral and settlement assumption. Aggregate obligations by settlement date across strategies. Count reserved cash once even when multiple reports reference it.

**Comparison.** Compare a single weekly expiry with a split across adjacent listed expiries, matching initial delta, capital and maximum eligible quantity. Reprice positions through a common shock and let assignments settle before reusing cash. Exclude fractional contracts and report unmatched starting risk.

**What to report.** Show peak cash requirement, duration of collateral lockup, forced reductions and net premium per unit of reserved capital. Retain staggered expiry as a candidate only if the reduction in peak demand survives a stress scenario with simultaneous assignments.

### 57. Dependence on the valuation clock

**Data and timing.** Capture synchronized prices for holdings and benchmark at common timestamps, including the strategy decision time and the regular close. Record each quote's actual exchange timestamp and age. Exclude stale quotes from the synchronized control.

**Comparison.** Hold positions constant and revalue both books at each common cutoff. Then deliberately lag one series by a session as a diagnostic. Compare contemporaneous and lagged correlations, beta, downside capture and combined drawdown. Preserve missing observations instead of inserting zero returns.

**What to report.** Publish return-pair counts and changes in hedge requirements by cutoff. If diversification disappears under synchronized prices, label the original estimate timing-sensitive. Avoid selecting the most favorable clock after evaluating results.

### 58. Cash-flow sequence risk

**Data and timing.** Start from the same daily portfolio and external cash-flow schedule. Separate deposits and withdrawals from strategy profits, interest and trading fees. Test fixed withdrawals and withdrawals proportional to starting equity using declared hypothetical amounts.

**Comparison.** Replay the actual chronology and resampled blocks of consecutive sessions. For each path compare no withdrawals, fixed withdrawals and a predefined cash reserve. Recompute whole-contract feasibility after every transfer. Keep inflow and outflow dates independent of future returns.

**What to report.** Show time-weighted strategy performance separately from ending wealth, missed withdrawals, forced closes and recovery time. Report the fraction of paths with insufficient cash. Reject reserve rules that depend on knowing future drawdown dates.

### 59. Corporate-action invariance

**Data and timing.** Create paired fixtures from raw share counts, prices and effective corporate-action dates. Include reserve holdings, directly traded shares and pending orders. Begin with whole-share splits. Keep fractional cash settlements and nonstandard option deliverables in separate cases with verified terms.

**Comparison.** Run an unchanged price path and a split-transformed copy. For a 2-for-1 split convert 100 shares at 80 into 200 at 40 and keep aggregate cost basis unchanged. Repeat with a missing effective-day quote and with both reserve and active holdings. Compare pre-cost wealth before testing genuine fee or rounding differences.

**What to report.** Require identical pre-cost equity and unchanged economic exposure for equivalent cases. Identify the first divergent ledger row and distinguish quantity, price basis, dividend and stale-mark discrepancies. Quarantine unsupported deliverables from the comparison.

### 60. Cost of rejected orders

**Data and timing.** Record an immutable decision identifier, requested order, available cash, collateral, quote status and rejection reason. Separate policy exclusions from invalid data, risk limits, broker rejections and deliberate cancellations. Capture retries under the original identifier.

**Comparison.** Compare the realized path with a constrained alternative that retries at the next valid opportunity before signal expiry. Never bypass a collateral or position limit. Include already filled quantities and competing orders when calculating remaining capacity.

**What to report.** Report rejection rate by reason, missed and avoided losses, incremental fees and time to resolution. Reconcile every original order to a terminal outcome or explicit pending state. Treat unexplained disappearances as a data-quality failure before interpreting profitability.

### 61. Earnings shock sensitivity to missing observations

**Data and timing.** Build one row per known announcement with the reaction session, prior close, reaction close, quote status and reason for exclusion. Preserve the event even when its return cannot be measured. Store the number of valid observations available on each decision date.

**Comparison.** Start with complete histories. Remove one random reaction, the worst reaction, and a consecutive block separately. Compare the existing minimum-shock rule with a prespecified sector fallback estimated only from earlier announcements. For an issuer with fewer than four valid reactions, record the fallback used.

**What to report.** Report changes in estimated downside, risk-budget usage and the fraction of later losses exceeding each estimate. Break down results by valid history length. Treat selective gaps in severe events as a separate stress scenario. More observations alone do not establish unbiased coverage.

### 62. Uncertain announcement times

**Data and timing.** Archive the first publication timestamp, exchange time zone, vendor timing code and any later correction. Create a reference set with independently timestamped releases. Keep reports on nontrading days and near the first available session visible in the coverage table.

**Comparison.** Hide the timing label on known events. Replay three assumptions, assigning the reaction to the report day, assigning it to the following session or blocking new exposure across both possible sessions. Evaluate only information available when the order would have been decided.

**What to report.** Report reaction-session classification errors, missed trades, unplanned event exposure and change in downside stress. Stratify by holidays and publication hour. The reference sample needs both before-open and after-close cases. Do not select timing separately for each event based on its subsequent return.

### 63. Strike availability and implied earnings moves

**Data and timing.** Save both sides of each quote, quote age, spot, strike spacing, expirations and contract identifiers. Retain a complete reference chain before selectively hiding one leg. Record distance from spot as a percentage and in units of local strike spacing.

**Comparison.** Compare the nearest complete pair, a bracketed interpolation from surrounding paired strikes and abstention when the closest pair is unavailable. Keep the report date and expiries fixed. Test missing calls and missing puts independently. Never combine different strikes into a single observed straddle.

**What to report.** Measure coverage, signed move-estimation error and realized absolute reaction by distance group. Report how often the estimates disagree on whether realized movement exceeded the quoted move. Reject a method whose extra coverage relies mainly on distant strikes.

### 64. Reliability of two-expiry event estimates

**Data and timing.** For each issuer use the first two listed expirations containing the event. Record their remaining time, implied volatility, spreads, intervening dividends and other scheduled announcements. Flag nonpositive raw variance estimates separately from failed implied-volatility calculations.

**Comparison.** Compare the single-straddle proxy, the current two-expiry estimate and the median absolute response to prior announcements. Perturb both put mids within their observed bid-ask ranges and repeat the calculation. Keep the initial estimate independent of any later reaction.

**What to report.** Publish median absolute forecast error, percentage of unstable estimates and sample loss by expiry spacing. Measure how often quote perturbations reverse the ranking of firms. Require improvement on the same paired events before counting extra coverage as a benefit.

### 65. Disagreement between American and European option models

**Data and timing.** Use a common timestamp, bid, ask, spot, rate curve and dividend schedule available at the decision. Test a sample spanning calls, puts, days to expiry and proximity to an ex-dividend date. Preserve failed inversions and model version identifiers.

**Comparison.** Fit both models to identical midpoint inputs and compare delta at a common target. Repeat the tree calculation at increasing step counts. Separate a price outside the supported inversion range from a numerical failure or missing dividend assumption.

**What to report.** Report paired strike choices, delta differences, invalid-quote rates, convergence and resulting collateral. Show the largest disagreements with full inputs. Require stable tree results under step refinement before using the model comparison to explain portfolio changes.

### 66. Volatility signal sensitivity to quote density

**Data and timing.** Archive a panel indexed by session, time slot, option right, delta bucket, maturity bucket and contract. Retain duplicate vendor records for a diagnostic copy. Distinguish several contracts in one bucket from repeated messages about one contract.

**Comparison.** Shuffle rows within each slot, duplicate selected messages, then remove half the strikes in a separate run. Compare equal weighting per unique contract with a liquidity-weighted slot estimate. Keep the rolling reference window restricted to past sessions. Compare smoothing enabled and disabled.

**What to report.** Require identical results under permutation after restoring original row IDs. Measure changes in threshold crossings, rank correlation and signal frequency under duplication and thinning. Check whether apparent predictiveness arises only during periods with denser feeds.

### 67. Volatility around shortened sessions

**Data and timing.** Collect synchronized quotes for regular and early-close sessions. Verify the product-specific expiration time and convert observations and expiries to one time zone. For a 12:45 quote on a 13:00 expiry day, 15 minutes remain. A fixed 16:00 convention gives 195 minutes.

**Comparison.** Reprice the same quote under the documented fixed-close convention and an explicit exchange-aware expiration timestamp. Match regular sessions by minutes to expiry. Exclude expired contracts and keep overnight daylight-saving changes in the elapsed-time calculation.

**What to report.** Show errors in time fraction, implied volatility and target-delta strike. Report the number of decisions that would have changed and whether discrepancies concentrate in the final hour. Separate these measurement effects from the trading-window policy studied in 51.

### 68. Post-earnings volatility forecast recovery

**Data and timing.** Store pre-event forecasts, the event-session return and subsequent daily returns. For each issuer distinguish the overnight gap from the intraday move when both prices exist. Keep forecasts timestamped so the observed jump enters only after its release.

**Comparison.** Compare ordinary rolling volatility, exponentially weighted volatility and a version replacing the realized event jump with a trailing non-event estimate for the continuing-risk forecast. Retain the actual jump in portfolio P&L and in the separate event-risk history. Score forecasts over the next 5 and 20 sessions.

**What to report.** Report forecast error by days since announcement, realized loss exceedances and changes in exposure. Separate isolated jumps from persistent volatility increases. Reject an adjustment that reduces average error by suppressing genuine multi-session risk after adverse news.
