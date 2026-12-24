# Buybacks: search for a tradable form, four new angles, all refuted (2026-12-24)

Goal (user): "explore it until you find a way to trade it". Earlier work (see `buyback_book_perfect.md`, `buyback_explore.md`,
`treasury_buyback.md`, RESEARCH_LOG 2026-12-15/16 insider and 8-K entries, round 171 accelerated buybacks, round 190 tender
proration) left one lead: share-count shrinker + low vol + large cap book, which is real inside its universe but not better than
USMV. This round tried the forms that had not been tested. Data: point-in-time SEC XBRL panel (`_bb/buyback_panel.csv`, rebuilt
with `START=2009` because the cached copy was a 2021+ run), Polygon whole-market grouped days 2017+, EODHD earnings dates,
ThetaData 16:15 EOD chains (210 names).

## 1. Long shrinkers / short diluters, dollar neutral (`backend/buyback_ls.py`, raw `buyback_ls.txt`)
75 cells (long: shrink < -2% / < -4% / bottom share-change quintile; short: share change > +5/+10/+20%, top quintile, top decile;
universe: all, low-vol half, large half, large third, both). 10 bp a side, 2%/yr borrow on the short leg (5% shown too).
- Median cell Sharpe: 2010-20 0.05, 2021-23 1.19, out-of-sample 2024+ -0.20; 68% of cells were positive in the 2021-only run, not
  in the full one.
- In-sample best (low-vol half, shrink < -2% vs share change > +20%): 2010-23 5.5% / Sharpe 0.58, 2024+ -4.6% / -0.44.
- Verdict: refuted. The spread only worked in 2021-23.

## 2. Post-earnings buyback window (`backend/buyback_window.py`, raw `buyback_window.txt`)
Companies can't buy back in the blackout before earnings. Test: excess vs SPY after the report (entry at the reaction close or
one day later, hold 5/10/20/40 sessions), heavy buyback cash (top quintile of cash / market cap) vs bottom 2 quintiles; also the
21 sessions before the report (blackout). 60,392 events, 2017+.
- 10 sessions: heavy-buyback stocks 2017-23 +0.01% (t 0.1), 2024+ -0.41% (t -2.7). 40 sessions, 2024+: -1.21% (t -4.5). The top
  minus bottom gap is +0.03..+0.51%, significant only in-sample at 20-40 sessions, and gone after 2024 (t 0.2).
- Diluters (share change > +2%) lag in-sample (10 sessions -0.62%, t -6.3) but beat the all-stock baseline after 2024 (40 sessions
  -0.80% vs -1.30%).
- Verdict: refuted. No window effect.

## 3. Short puts on buyback names (`backend/buyback_puts.py`, raw `buyback_puts.txt`)
118 names with chains and a panel row. First Friday of each month: sell the put nearest 5% OTM, expiry nearest 30 days (21-45), at
the bid, hold to expiry, settle on the raw close; 6,771 trades 2020-01..2026-11. P&L % of strike.
- 2020-23: shrink < -2% -0.28%/trade (book Sharpe -0.03), all -0.19% (-0.49), heavy buyback cash -0.18%. Gap of heavy cash minus
  bottom 2 quintiles per month: +0.07% (t 0.3).
- 2024+: shrinkers +0.38% (Sharpe 0.96), all about flat. That's 33 months, and in-sample gives it no support.
- Diluters have the richest premium (4-5%) and the worst P&L and ITM rate (34-36%) in both halves.
- Verdict: refuted. Buybacks give no downside support that put sellers get paid for.

## 4. Index-level blackout timing (`backend/buyback_blackout.py`, raw `buyback_blackout.txt`)
Daily share of buyback dollars (cash / market cap x market cap) outside the blackout (blackout = the 15/25/35 sessions up to the
reaction day), 1,790 companies. Next-day SPY and QQQ returns by quintile of that share, and a rule that holds the ETF only when
the share is above the in-sample median or top tercile, with a placebo using random days at the same rate.
- In-sample 2017-23 quintiles aren't monotonic (SPY 15 sessions: +6.7, +13.8, +10.2, 0.0, -5.9 bp, which is backwards). Placebo
  p 0.28-0.98 in-sample, 0.15-0.61 out of sample. Every timed version has a lower CAGR than buy and hold.
- Verdict: refuted.

## Bottom line
No tradable buyback edge. Across this round and the earlier ones, the tested forms are: announcements (8-K, accelerated buybacks,
Dutch auctions, issuer tenders, proration), actual share shrinking (long-only book, long/short, flagship gate, wheel/put
underlyings), insider buying (cluster, conviction, tilt, veto, sentiment), the post-earnings window, index blackout timing and
Treasury buybacks. The only thing that survives is the shrinker book's low-vol/large-cap exposure, and USMV gets the same
Sharpe on the stack with one ticker. Shrinking share count, if used at all, works as a tiebreaker (+2.5%/yr over its own universe,
t 2.5 in-sample, t 1.0 out of sample), not as a strategy.
Not tried: authorization size as % of market cap (needs dollar amounts parsed from 8-K text), and buyback completion history
(no program-completion data). Recheck the Treasury buyback study around 2028.
