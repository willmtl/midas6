# 100 new ideas, batch 2026-12-26b: improve the main strategy's own legs

Baseline for every test: the main strategy, `mix_sweep.md` (unlevered idle-capital-to-stack mix: weekly QQQ puts +
shares leg, buyback day trade, BTC sleeve gated + ungated, BTC capitulation sleeve, bull call, noise band, RSI(2), CEF),
67.3 / 2.97 / -12.5, OOS 2024+ 55.3 / 2.80. Leads to beat or stack on top of: IBIT weekly covered call on the BTC
sleeve, Cal-Maine (CALM) on egg-price jumps (12% sleeve), overlays x0.5 while VIX/VIX3M > 1.05, buyback cap 12% per name.

Dedup: checked against `new_ideas_2026-12-25.md`, `new_ideas_2026-12-26.md`, `docs/ideas100_positive.md`, the 1,484
`RESEARCH_LOG.md` headings and a keyword grep of `engine/reports/*.md` + `docs/*.md`. Where a related test exists it is
named as "Prior:" and the idea says what is different. Dropped as already done: stock replacement with calls, collars,
risk reversals, box spreads, SGOV, VRP / skew / semivariance / fixed-premium put strikes (Sharpe-3 rounds 31, 41, 42,
46), delta tranches, ladders, VIX / VVIX hedges, stress put hedge, BTC weekend hedge, IBIT wheel, sleeve momentum,
tolerance bands, vol-targeted stack, FTD, FINRA short volume, insider, news sentiment, AAII.

House rules for every idea: buy-only (inverse ETFs allowed, cash-secured puts allowed), no margin, strikes by delta,
15:50 option quotes, IS 2020-23 picks / OOS 2024+ read once, never a mean-only verdict (split tails, drop the top 10
days, worst 5 weeks, per-year). Default kill (applies to every idea on top of its own): no gain in both CAGR and
Sharpe over the main strategy in both IS and OOS, or the gain disappears when the top 10 days are dropped.
"Data:" on disk = path under `engine/.cache/` (run `engine/cache_share.sh seed` first); fetch = source and cost.

## 1. Weekly QQQ put leg and its execution (1-9)

1. **Intraweek second put after a dip.** If QQQ is >= 1.5% under the Friday sale price at Tuesday or Wednesday 15:50,
   sell a second 0.20-delta put on the same Friday expiry, cash-secured from the T-bill slice the overlays are not using.
   Test triggers 1 / 1.5 / 2%. Data: on disk (`chain_1550/QQQ`, `bars`). Kill: worst 5 weeks deeper by > 1 pt of equity.
2. **Half size instead of skipping in the mega-cap earnings window.** The final wheel goes to cash in the earnings skip
   window; sell 0.5x notional at 0.12 delta instead. Data: on disk (`chain_1550/QQQ`, `earnings/`). Kill: the added
   weeks' worst 3 outcomes cost more than all their credits.
3. **Same-strike roll-out instead of assignment.** Friday 15:50, put in the money by < 1%: buy it back and sell next
   Friday's put at the same strike if that nets a credit, else take assignment. Prior: assignment-cycle study
   (2026-12-20) measured cycles, never this roll. Data: on disk. Kill: rolled cycles not better than assigned cycles in
   both halves, or 2022 worse.
4. **Limit-order ladder 15:40-15:50.** Post the put at mid at 15:40, step one tick toward the bid each minute, cross at
   15:50. Measures realised vs assumed fill. Data: on disk if `chain1m/QQQ` / `q1s` cover enough Fridays, else IBKR paper.
   Kill: median improvement < 0.5 bp of strike.
5. **Pullback-depth delta.** 0.25 delta when QQQ is >= 5% under its 20-day high at the Friday sale, 0.15 within 1% of a
   new high, else 0.20. Prior: 0.50-delta calls on weak days (calls only). Data: on disk. Kill: thresholds picked IS fail
   OOS, or the gain is only 2020-03.
6. **Put-call parity fill switch.** When the 0.20-delta put's bid-ask (as % of mid) is > 1.5x that of the matching
   0.80-delta call, put on the same exposure as a buy-write (buy 100 shares, sell the call). Data: on disk
   (`chain_1550/QQQ`, `bars1m`). Kill: < 0.3 bp a week saved after stock commission and spread.
7. **Wide-spread Friday delay.** If the put's 15:50 bid-ask is > 4% of mid (stress Fridays), sell Monday 10:00 instead.
   Data: on disk (`chain_1550`, `chain5m`). Kill: Monday credit lost > spread saved; must hold in 2020-03 and 2022.
8. **Expiry pin exit.** Friday 14:00, QQQ within 0.3% of the short strike: close at 15:50 instead of risking
   after-hours moves on an uncertain assignment. Data: on disk (`chain1m`, `bars1m`). Kill: < 5 cases a year or cost >=
   the measured after-hours loss.
9. **Put delta tied to the stack's share of equity.** When overlays use > 60% of equity (stack small) sell 0.25 delta
   on the smaller stack; when the stack is > 80% sell 0.15. Keeps total tail risk flatter across days. Data: on disk
   (mix_sweep overlay activity). Kill: max DD not lower at equal CAGR.

## 2. Assigned shares and the call leg (10-12)

10. **Covered strangle while assigned.** While holding assigned QQQ with the 0.50 call, also sell a 0.15-delta put on
    the same expiry, cash-secured from idle cash, to average down. Data: on disk. Kill: worst assignment cycle deeper by
    > 0.5% of equity.
11. **Ex-dividend early-assignment guard.** Day before a QQQ ex-date, short in-the-money call with extrinsic < the
    dividend: roll up and out, or accept and log the dividend lost. First measure what the backtest's no-early-exercise
    assumption hides. Data: on disk (`dividends/`, `chain_1550`). Kill: < 2 bp a year at stake (document and stop).
12. **Assigned-shares beta netting.** While the stack holds assigned QQQ, cut shares-leg slots in top-10 QQQ names by the
    same dollar beta. Data: on disk. Kill: top-5 drawdowns not shallower.

## 3. Hedge legs inside the stack (13-16)

Check first which of these legs the main strategy's stack still carries (`stack_nocal_grid.md` vs `mix_sweep.py`).

13. **Re-buy the monthly put spread on a volatility crush.** Replace "re-buy after +3%" with "re-buy when VIX is 20%
    under its 10-day high" (hedge bought after it got cheap). Data: on disk (`chain_1550/QQQ`, VIX bars). Kill: hedge
    payoff in the top-5 drawdowns smaller than the current rule's.
14. **Staged take-profit.** Close half the put spread at 2x, the rest at 4x or expiry. Data: on disk. Kill: no tail gain.
15. **Hedge payoff to the cheapest overlay.** When the put spread's take-profit fires, put the cash into the overlay
    with the most open slots that day (shares leg, RSI(2)) instead of back into the stack. Data: on disk. Kill: no gain
    in the 2020, 2022, 2025-04 rebounds.
16. **Asymmetric double calendar.** Put side 0.15, call side 0.10 delta (QQQ drifts up). Data: on disk. Kill: no gain.

## 4. Covered calls and income on the BTC, gold, egg and crypto sleeves (17-30)

17. **IBIT covered-call delta by DVOL.** 0.10 when DVOL < 45, 0.20 at 45-60, 0.30 above 60, on top of the IBIT covered
    call lead. Data: DVOL on disk (`deribit/dvol_btc_1d_*`); IBIT 15:50 chains fetch (ThetaData, THREADS=1). Kill: no
    gain over the fixed-delta lead in both 2024 and 2025-26.
18. **No IBIT call near a breakout.** Skip the call when BTC is within 3% of its 20-day high or after a +8% week. Data:
    as 17. Kill: forgone premium > capped upside avoided.
19. **Monthly 0.15 vs weekly 0.20 IBIT call.** Same sleeve, compare income per unit of capped upside. Data: as 17.
    Kill: monthly not better in both years.
20. **Covered call on the BTC capitulation sleeve (44% weight).** The biggest BTC slice; its entries coincide with high
    IV. Sell 0.20-delta 14-DTE IBIT calls while it is on. Data: as 17 + `onchain_btc/`. Kill: calls cap the top-10
    rebound weeks by more than they collect.
21. **Which BTC slice to overwrite.** Covered calls only on the gated sleeve, only on the ungated 20%, or both. Data: as
    17. Kill: none better than overwriting all.
22. **IBIT call at 09:45 after an overnight BTC jump.** If BTC moved > 3% since the prior 16:00, sell at 09:45 (IV pop)
    instead of 15:50. Data: `crypto1h` on disk; IBIT `chain5m` fetch. Kill: credit gain < 1% of premium.
23. **Sell IBIT calls only when IBIT IV is rich to DVOL.** Sell when IBIT 0.20-delta call IV >= DVOL + 3 vol pts, else
    wait a day. Data: as 17. Kill: waiting days lose more than the richer days add.
24. **IBIT expiry around weekends.** BTC trades on weekends, IBIT does not: compare calls expiring Friday vs the next
    expiry after the weekend. Data: as 17. Kill: no difference beyond spread.
25. **ETHA covered call on the ETH half of the crypto rotation sleeve.** 0.20-delta weekly. Data: ETHA chains fetch
    (ThetaData, 2025-04+). Kill: spread > 10% of mid or < 12 months of data (park).
26. **GLD covered call on the GLD 10% sleeve** (drawdown goal round 1). 0.15-delta weekly. Data: GLD `chain_eod` on
    disk (16:15, for a first look); 15:50 fetch for the verdict. Kill: gold's big up-weeks capped away.
27. **GLD sleeve via cash-secured put.** Sell 0.30-delta 30-DTE GLD puts instead of holding GLD. Data: as 26. Kill:
    drawdown benefit (the reason GLD is there) lost.
28. **CALM covered call during the egg sleeve.** 0.20-delta 30-DTE; CALM IV jumps with egg prices. Data: CALM chains
    fetch (ThetaData). Kill: median bid-ask > 15% of mid.
29. **CALM entry via cash-secured 0.40-delta put at the egg trigger.** Data: as 28. Kill: missed fills on the fast
    episodes (2022, 2024-25) cost more than the premium.
30. **Bull call overlay financed by a 0.10-delta cash-secured QQQ put.** Data: on disk. Kill: no Sharpe gain.

## 5. Hedges that cost less than they save (31-39)

31. **Hedge on the overlays-x0.5 trigger.** When VIX/VIX3M > 1.05 also spend 0.1% of equity on 21-DTE 0.10-delta QQQ
    puts, sell when the gate clears. Prior: stress put hedge used a QQQ -2% day. Data: on disk. Kill: hedge P&L negative
    in the top-5 drawdowns.
32. **GLD calls instead of GLD shares.** Replace the 10% GLD sleeve (which needed margin) with 1-1.5% in 0.30-delta
    90-DTE GLD calls; the rest stays in the stack, unlevered. Prior: GLD call spread = gold beta (fine here). Data: as 26.
    Kill: not at >= 67 CAGR with max DD <= -11.
33. **TLT calls when stocks and bonds move opposite.** 60-day QQQ/TLT correlation < -0.3: buy 0.25-delta 45-DTE TLT
    calls, 0.2% budget a month. Data: TLT `chain_eod` on disk, 15:50 fetch. Kill: cost > payoff in drawdowns.
34. **Drawdown-triggered put, no de-risking.** Main equity 4% under its high: buy a 30-DTE 0.15-delta QQQ put (0.3%
    budget), sell at a new high or expiry. Prior: throttle refuted (sat flat); this keeps exposure. Data: on disk. Kill:
    knife-edge across 3 / 4 / 5%.
35. **Shares-leg crowding hedge.** When >= 15 of 20 shares-leg slots are open, buy a 14-DTE 0.25/0.10 QQQ put spread
    sized to the leg's beta. Data: on disk. Kill: no tail gain.
36. **IBIT put spread at funding extremes.** Binance perpetual funding in its top decile: buy a 30-DTE 0.25/0.10 IBIT
    put spread on the BTC sleeves. Data: `onchain_btc/bn_funding` on disk; IBIT fetch. Kill: < 3 episodes since 2024.
37. **Six-month tail put when skew is flattest.** Buy a 180-DTE 0.05-delta QQQ put only when 25-delta skew is in its
    flattest decile. Prior: skew timing for the put sale (refuted), not for buying. Data: on disk (`leaps`, `chain_eod`;
    15:50 for fills). Kill: cost > payoff 2020-26.
38. **Overnight hedge on mega-cap earnings nights.** 1-DTE 0.10-delta QQQ put on nights when >= 2 of the top 5 report.
    Prior: round 36 used these clusters as a gate. Data: on disk. Kill: net cost > 1 bp a month without a payoff.
39. **Knife-catch put spread on the capitulation sleeve.** First 30 days after a capitulation entry, buy a 30-DTE
    0.25/0.10 IBIT put spread. Data: as 36. Kill: n < 3 or payoff only in one episode.

## 6. Capital allocation between sleeves, no leverage (40-52)

40. **Where BTC capital goes when its gate is off.** Stack vs GLD vs T-bills vs the covered IBIT slice. Data: on disk.
    Kill: nothing beats the stack.
41. **Where the overlays-x0.5 cash goes.** Stack vs T-bills vs GLD during the gate. Data: on disk. Kill: as 40.
42. **BTC weight by BTC-QQQ correlation.** Full when 60-day correlation < 0.3, half above 0.6. Data: on disk. Kill:
    thresholds unstable across neighbours.
43. **Overlay priority queue.** When overlays together want more than equity, fund by IS return per unit of drawdown
    contribution, not pro rata. Data: on disk. Kill: queue order changes OOS.
44. **Shares-leg slot size by free cash.** Size each new trade at free cash / open slots instead of a fixed 3.6%. Data:
    on disk. Kill: no gain.
45. **Where the CALM sleeve's 12% comes from.** BTC slice vs stack vs overlays pro rata. Data: on disk. Kill: no
    difference (pick the simplest).
46. **Cash buffer floor.** Keep 3 / 5 / 8% in T-bills always; count backtest days where overlays plus assignment would
    have overdrawn. Data: on disk. Kill: overdraft days are 0 already.
47. **Stack floor.** Never let overlays push the stack under 30% of equity. Data: on disk. Kill: no gain.
48. **Sleeve regime-break cap.** A sleeve losing more than 1.2x its IS max drawdown goes to half weight until a new
    high. Data: on disk. Kill: fires only in-sample.
49. **Overlay count scaling.** When >= 3 overlays are on at once, each gets 0.8x (they tend to fire together). Data: on
    disk. Kill: no DD gain.
50. **Dispersion decides stack vs single-name overlays.** High realised dispersion among the top 50 names: more to the
    shares leg; low: more to the stack. Prior: correlation gates on the bare wheel, not as an allocator. Data: on disk.
    Kill: no gain in both halves.
51. **Capitulation weight by depth.** Scale the BTC capitulation sleeve with how far NUPL is under 0. Data: on disk
    (`onchain_btc`). Kill: n of episodes too small (< 3).
52. **Non-equity sleeves joint cap.** BTC + GLD + CALM <= 40% of equity. Data: on disk. Kill: no DD gain.

## 7. Drawdown reduction without CAGR loss (53-67)

53. **One single-name cap across all sleeves.** Extend buyback's 12% cap to buyback + shares leg combined. Data: on
    disk. Kill: costs > 1 CAGR.
54. **Sector cap across overlays.** <= 35% of overlay capital in semis. Data: on disk. Kill: no DD gain.
55. **QQQ beta budget.** Sum of 60-day betas of every open position <= 1.0; trim overlays, never the stack. Data: on
    disk. Kill: costs > 1 CAGR.
56. **Staggered re-entry after the VIX/VIX3M gate.** Overlays come back a third a week. Data: on disk. Kill: no gain.
57. **Lower put delta, not size, after a bad week.** After a main-strategy week worse than -3%, next put at 0.12 delta.
    Data: on disk. Kill: knife-edge across -2 / -3 / -4%.
58. **Drawdown attribution first.** Split the top 10 main-strategy drawdowns by leg and day; aim the next tests at the
    leg that owns them. Data: on disk. Kill: no leg owns > 40% of drawdown in >= 3 episodes (stop leg-specific work).
59. **GLD 10% taken from the overlays, not the stack.** Unlevered version of the drawdown goal. Data: on disk. Kill:
    not at >= 67 CAGR.
60. **BTC sleeve stop and re-arm.** -15% from entry: out until the gate re-arms on a fresh cross. Data: on disk. Kill:
    whipsaw cost > saved tail.
61. **Buyback trades per name per month.** Max 2 entries per name per month (2024-03: 24% of trade days in one name).
    Data: on disk. Kill: costs more CAGR than the 12% cap.
62. **Port the turbulence gate to the main strategy.** Round 33 lead (p4, OOS 2.88): gate overlays on Kritzman-Li
    turbulence. Data: on disk. Kill: no gain on top of VIX/VIX3M.
63. **Intraday stop on buyback day trades.** Exit at -3% intraday. Data: on disk (`bars1m` / `bars5m`). Kill: stops
    on noise (> 30% of stopped trades close green).
64. **DVOL jump gate for the BTC legs.** DVOL up > 20% in 5 days: BTC legs x0.5 (crypto twin of the VIX/VIX3M lead).
    Data: on disk. Kill: n < 5 or no tail gain.
65. **VIX futures front-spread gate.** VX1/VX2 backwardation as a faster version of VIX/VIX3M > 1.05. Data: fetch
    (Cboe settlement CSVs, free). Kill: no gain over VIX/VIX3M.
66. **BTC concentration cap.** All BTC legs (gated, ungated, capitulation) together <= 40% of equity. Data: on disk.
    Kill: costs > 1 CAGR.
67. **Put delta cut on the VIX/VIX3M gate.** Same trigger as the lead, but sell 0.12-delta puts instead of only
    halving overlays. Data: on disk. Kill: no gain on top of the lead.

## 8. Sleeve rules: exits, instruments, second names (68-75)

68. **CALM exit at the egg-price peak.** Sell when the BLS 1-month change turns negative instead of the fixed hold.
    Data: on disk (`fred/APU0000708111`). Kill: n = 6 episodes, exit worse in >= 3.
69. **CALM through the ex-dividend date.** CALM pays a variable dividend (a third of earnings), huge after egg spikes;
    hold through vs exit before. Data: on disk (`dividends/`). Kill: no after-tax difference.
70. **Capitulation exit on DVOL normalising.** Exit the BTC capitulation sleeve when DVOL falls below its 90-day
    median, vs the NUPL latch. Data: on disk. Kill: shortens the big winners.
71. **Oversold mega-caps instead of QQQ in the RSI(2) sleeve.** Buy the 3 most oversold top-cap names; prior splice on
    an older stack was 38.67 vs 34.43, never on the main mix. Data: on disk. Kill: edge from < 3 days.
72. **Noise band on SPY and IWM too.** Diversify the 0.3 crash-hedge sleeve. Data: SPY/IWM `bars1m` on disk. Kill:
    cost > 0.3 bp per trade erases it.
73. **RSI(2) dip buy on IBIT in a BTC uptrend.** Buy-only. Data: on disk (`crypto1h`, `bars`). Kill: no gain over the
    BTC sleeve already on.
74. **Vital Farms (VITL) as the second egg name.** Half the egg sleeve in VITL to spread single-name risk. Data: bars
    on disk or Polygon fetch. Kill: VITL does not respond to egg prices (it sells pasture-raised at fixed prices).
75. **Buyback cap overflow to the next name.** What the 12% cap cuts goes to the second-ranked signal, not cash. Data:
    on disk. Kill: no CAGR recovered.

## 9. New data, free, on disk or cheap to fetch (76-100)

76. **USDA AMS daily wholesale egg price.** Faster than BLS (45-day lag) for the CALM trigger. Data: fetch (USDA
    Market News, free). Kill: no earlier entry than BLS in >= 4 of 6 episodes.
77. **HPAI detections in commercial table-egg layers.** Birds affected per month (USDA APHIS) as the earliest trigger.
    Data: fetch (APHIS table, free). Kill: no lead over the price trigger.
78. **Table-egg layer flock count.** NASS monthly Chickens and Eggs: layers down > 3% y/y -> CALM. Data: fetch (NASS
    QuickStats, free). Kill: as 77.
79. **Wikipedia pageviews for "avian influenza".** Attention spike as an earlier CALM trigger. Data: fetch (Wikimedia
    pageviews API, free, 2015+). Kill: spikes without price moves > half the time.
80. **Egg price minus feed cost.** CALM margin proxy: BLS egg price vs corn and soybean-meal PPI. Data: fetch (FRED
    PPI series, free). Kill: no better than egg price alone.
81. **Egg template across BLS average prices.** Scan FRED APU series for single dominant US producers (chicken ->
    Pilgrim's Pride) with the same 3-month-change rule; Bonferroni over the scan. Data: fetch (FRED, free). Kill: nothing
    survives the multiple-test penalty.
82. **Lumber-PPI inverted ITB slice, unlevered.** The 12-25 near-miss ran on margin; test a 5% slice inside the mix.
    Data: on disk. Kill: no gain without margin.
83. **CALM reported price per dozen vs BLS.** Check the transmission lag from CALM 10-Q/10-K to size the hold. Data:
    on disk (`edgar/`) or SEC XBRL fetch. Kill: diagnostic only.
84. **Buyback execution filter.** Keep buyback-day-trade names whose share count actually fell over the prior two
    filings. Prior: round 45 refuted share-count shrinkers as a sleeve; new use as a filter on the lead. Data: on disk
    (`edgar/dei_shares`). Kill: no gain.
85. **Reg SHO threshold exclusion.** Skip shares-leg and buyback entries on names on the threshold list. Data: on disk
    (`regsho/`). Kill: < 10 excluded trades.
86. **Dividend-cut exclusion.** Skip shares-leg entries within 60 days of a dividend cut. Data: on disk (`dividends/`).
    Kill: < 10 excluded trades.
87. **QQQ quoted spread at 15:45 as a risk signal.** Wider than its 20-day median by 2x: next put at 0.15 delta. Data:
    on disk (`ib1m/QQQ/BID_ASK`; check history length). Kill: under 2 years of history (park).
88. **Crash-breadth washout.** Share of US stocks down > 10% in a day spikes: overlays come back early after the
    VIX/VIX3M gate. Data: on disk (`grouped/`). Kill: no gain over plain gate clearing.
89. **New 52-week lows spike as a shares-leg size-up.** Data: on disk (`grouped/`). Kill: edge from 2020-03 only.
90. **MSTR / COIN borrow fee as BTC froth gate.** Fee jump: trim the ungated BTC slice. Data: on disk
    (`iborrowdesk/usa.parquet`). Kill: no tail gain.
91. **Treasury auction tails.** Weak 10- or 30-year auction (tail > 2 bp): overlays x0.5 next day. Data: fetch
    (TreasuryDirect, free). Kill: no gain.
92. **Repo stress.** SOFR minus IORB > 5 bp: overlays x0.5. Data: IORB on disk, SOFR fetch (FRED, free). Kill: < 5 events.
93. **T-bill-aware put delta.** When the 3-month bill yields more than half the 0.20-delta put's annualised credit,
    drop to 0.15 (collateral earns enough). Data: on disk (`fred/DTB3`). Kill: no Sharpe gain.
94. **GLD covered-call delta by gold implied volatility.** 0.10 when GVZ is low, 0.25 when high. Data: on disk
    (`fred/GVZCLS`). Kill: no gain over fixed delta in idea 26.
95. **Wikipedia "Bitcoin" pageviews as a froth exit.** Top-decile attention: trim the ungated BTC slice. Data: fetch
    (Wikimedia, free). Kill: no tail gain.
96. **Wikipedia "stock market crash" pageviews.** Attention spike as a complement to VIX/VIX3M for the overlays. Data:
    fetch (Wikimedia, free). Kill: no gain over the lead.
97. **Cboe SKEW index for tail-put timing.** Use as the timer of idea 37. Data: fetch (Cboe CSV, free). Kill: no gain.
98. **IBIT open-interest call wall.** Pick the covered call's strike at the nearest big-OI strike around 0.20 delta.
    Prior: QQQ put OI wall near-miss (1.59 vs 1.42); new use. Data: fetch (ThetaData IBIT OI). Kill: no gain.
99. **QQQ open-interest wall for the assigned-shares call.** Data: on disk (`open_interest/QQQ`). Kill: no gain.
100. **Real-yield gate for GLD.** GLD sleeve only while the 10-year real yield 3-month change <= 0. Data: on disk
    (`fred/DFII10`). Kill: gate cuts the 2024-26 gold run.

## Test first (ranked)

1. Idea 20, covered call on the BTC capitulation sleeve: the largest BTC slice, the IBIT covered-call lead already
   works, and capitulation entries come when IV is high.
2. Idea 32, GLD calls instead of GLD shares: the only route to the drawdown goal (-10.5 DD at 69 CAGR) without margin.
3. Idea 58, drawdown attribution: cheap, aims every later drawdown test at the right leg.
4. Idea 67, put delta cut on the VIX/VIX3M gate: extends the newest lead to the biggest leg.
5. Idea 17, IBIT call delta by DVOL: refines a working lead; DVOL is on disk.
6. Idea 76, USDA daily egg price for CALM: removes the 45-day BLS lag from a working lead; free.
7. Idea 61, buyback trades per name per month: hits the cause of the 2024-03 max drawdown directly.
8. Idea 64, DVOL jump gate for the BTC legs: crypto twin of the VIX/VIX3M lead; BTC was -3.2% of the max drawdown.
9. Idea 3, same-strike roll-out instead of assignment: assignment cycles drive the stack's worst weeks.
10. Idea 40, where BTC capital goes when its gate is off: allocation only, no new data, quick in `mix_sweep.py`.
