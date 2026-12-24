# Brand search spikes (Google Trends) and brand videos (YouTube)

Scripts: `engine/experiments/brand_trend_earnings.py` (events, earnings, returns), `breakout_entry.py` (entry offsets),
`pre_spike.py` (before the spike), `brand_dashboard.py` (`engine/reports/brand_dashboard.html`).
Data: sentiment DB (`sentiment/` Django app): `google_trends_weekquery` (weekly top/rising lists per category since
2004), `querybrand` (Claude labels query -> brand), `brandticker` (Claude Opus owner history), `youtube_video`.

## Design
- Event: brand in a weekly *rising* list. Stock = owner as of the spike week. Entry = first close after the spike
  week (week is known by Sunday; no look-ahead). Same ticker within 90 days = one event.
- Returns split-adjusted, minus SPY. Baseline: every 4th Monday of the same tickers.
- Earnings: first report after the spike week; beat = EPS > estimate; yoy = EPS > same quarter a year earlier
  (matched by date ±45 days, not 4 rows back: EODHD skips quarters).
- Price filter `broken()`: drop a window with a trading pause over 30 days (reused symbol, e.g. BBBY) or a one-day
  move over 5x either way (bad print: SSNLF 2000x, BBI 9.6x, TOM 656x). Real big moves stay (AMC 4x, 2021-01-27).
  Same filter for events and baseline.

## Results (2026-12-21 run, all fixes below)
10,567 events, 1,084 tickers, 2004-01-05 .. 2026-12-07 (36 tickers skipped: HTTP 404).

60 trading days vs SPY (mean / median / % above SPY / t):
| group | n | mean | median | win | t |
|---|---|---|---|---|---|
| baseline, same names | 210,188 | +0.8 | -0.8 | 47% | 8.5 |
| all spikes | 10,567 | +0.5 | -0.7 | 48% | 2.2 |
| breakout (rising >= 2500%) | 502 | -0.9 | -1.1 | 46% | -1.2 |

- EPS beat 67.7% after spikes vs 66.8% baseline; yoy up 62.6% vs 60.6%. No earnings edge.
- Best high within 60d: median +10.8% for spikes and baseline alike; +20% before -20%: 24% both.
- Breakout entry offset (trading days from the spike-week Monday; 5 = tradable next Monday), 60d vs SPY med/mean:
  -5 (hindsight) -0.7/+2.0, 0 -0.8/+1.5, 5 -1.1/-0.6, 10 -1.1/-0.3, 20 -0.1/+0.3. Whatever move there is happens
  before the spike is known. Removing GOOGL changes nothing.
- Tails (60d vs SPY, 10,359 events with 60d data): >= +20% 1,011 (9.8%), <= -20% 989 (9.5%), >= +100% 40.
  Mean +0.47 comes only from the top 1% (their mean +114.8%: Ruby Tuesday 2009 +445, Denny's 2004 +252, AMC 2021
  +251, GameStop 2020 +239); without them -0.69. Median -0.70. Worst: MoviePass/HMNY 2018 -107.
- By period: before 2020 mean +0.82 / median +0.10 (n 7,067); 2020+ mean -0.29 / median -2.30 (n 3,292).
- Pre-spike (`pre_spike.txt`): brand new to the lists (not in any list 1-4 weeks before) 60d median -1.1 vs -0.1 for
  brands seen before; breakout new brands -1.3. The week before and the spike week are up 50% / 50% of the time:
  no run-up to front-run. Biggest week-before moves are meme/penny names (MGT 2016 +504%, NKLA 2020, LUNR 2024).
- Verdict: refuted. Spikes are no better than the same names on random Mondays; breakouts are worse once the spike is public.

## Engineering findings (bugs found and fixed, 2026-12-21)
- Reused ticker symbols mapped events to the wrong company: owner history by date + `broken()` pause check.
- `gap()` / `abs(ex) > 5` filter dropped real 500%+ winners (AMC); replaced by `broken()`, same rule in baseline.
- EPS y/y compared 4 rows back; EODHD skips quarters -> now by date (`merge_asof`, both keys `datetime64[ns]`,
  pandas `MergeError` on us vs s units otherwise).
- Breakout cutoff was 5000% in some summaries, 2500% in others: 2500% everywhere.
- Dashboard JS sort used `parseFloat` (read 2020-12-21 as 2020) and sorted blanks first.
- `engine/data.py` parquet cache now written atomically (a killed run left broken files). 0 corrupt files found.
- Haiku/Opus answers cut off at `max_tokens` were saved as "no brand": now skipped and retried.
- Video brand `spread()`: no transcript gave count 0 ("never said"); now unknown. `\b` missed names ending in a symbol
  (Yahoo!). 195 stored videos recomputed.
- `brands` command re-bought (paid) its own failed videos in every following batch of a run: now skipped within a
  run. Null product / non-string brand from Haiku crashed it.
- `transcripts`: single-thread run crashed on proxy errors; a video deleted mid-run crashed `save(update_fields)`.
- `history`: a week without a related-queries widget burned proxy requests every run; now stored as `none`.
- `backfill` counted only weeks with stored non-trending videos as done: all-music weeks (nothing stored) were
  refetched every run (101 quota units each). Now a `BackfilledWeek` table (migration 0004).
- `interest`: each fetch rescales the 5-year series; older weeks kept the old scale. Now older weeks are rescaled by the overlap with the new fetch (main's fix, kept at merge 2026-12-22).
- Music: category 10 was filtered, but artists upload under Entertainment etc. `youtube.api.is_music` (bracketed
  Official Video/Audio/Lyric tags, VEVO channels; reaction videos kept) now filters trending, Kaggle import and
  backfill. 348 stored music videos (+2,041 trending rows) deleted; backup
  `engine/reports/backup/music_videos_removed.json`.
- Query labels: the Haiku prompt excluded "shows", so film/TV queries were mostly "no brand" ('minions movie',
  'minions 3', 'jurassic world dominion'; only 'minions' -> Illumination). 59,967 of 84,501 queries had no brand.
  Prompt now includes films, TV shows, games and apps (brand = studio / franchise owner). Test on 99 no-brand
  queries (2026-12-22): every Minions query -> Illumination, Jurassic World Dominion -> Universal Pictures,
  'chick fil a gay' -> Chick-fil-A; people, places, news stay no brand. `query_brands --relabel` re-asks the no-brand
  queries (rows updated, not deleted). Relabel done 2026-12-22 (2 batches, 59,467 queries): no brand 59,967 -> 51,460
  (8,507 newly branded; all Minions queries -> Illumination). 6,763 brands, 3,019 new for `brand_tickers` (Opus, running).
  The study's results above predate this: rerun after `brand_tickers`.

## Download operations (2026-12-21)
- `sentiment` service start: the network was not up yet, so every outgoing call in the daily loop (transcripts,
  brand_tickers, interest) got "Connection refused", then the loop slept 4h. Transient; later connections work.
- ProtonVPN exit IP is blocked by YouTube (`IpBlocked` on the first video): no transcripts through the VPN.
- Through the IPRoyal rotating proxy (`proxy.env`, `--threads 8`): 10M+ view videos: 367 transcripts fetched in
  two passes, 236 without captions, 134 still blocked after 6 tries each (about 1 in 5 attempts passes).
  Haiku labels (batch msgbatch_01GnVa49Wv3imvhqiDQKbpov): 364 of 367 labeled, 3 failed (retried next run).
  The service loop still uses the VPN (`TRANSCRIPT_PROXY`); switching it to IPRoyal is the user's call.

- `brand_tickers` after the relabel (2026-12-22): 3,203 brands asked, mapped 3,744 -> 4,538; 2,322 still without owners.
  Opus leaves out brands it doesn't know (test group of 20 obscure brands: 2 answered, both private), and those were
  re-asked (paid) every run. Now a complete answer saves the left-out ones with owners [] ("model did not know"), not re-asked.
- Study crash after the new mappings: a ticker's close held None / 0 (object dtype, ZeroDivisionError in `broken()`).
  Prices now cast to numbers; a zero or missing close counts as a bad print in `broken()`. Scan: `data.bars` returns
  object-dtype prices for some tickers (AVG, SRR, RLRN, HSH, ARXT; others empty), with no None/0 in adj_close itself.

## Why people searched (sources tested 2026-12-22)
- Google Trends rising related queries for the brand in a 3-week window around the spike, through the IPRoyal proxy:
  works for old weeks. chipotle 2015-10-25..2015-11-14 -> 'chipotle e coli', 'chipotle outbreak' (Breakout).
- `spike_why` (2026-12-22): table `google_trends_spikewhy` (migration 0007). `brand_successes.py` queues every
  60d success, every failure and 1,000 random others; the command fetches top + rising related queries for the week
  before to the week after through IPRoyal (6 tries), then Haiku (batch) picks one reason: launch, scandal,
  recall_safety, outage, earnings_stock, deal_promo, merger, bankruptcy_closing, lawsuit_regulation, ad_event,
  viral_meme, seasonal, other. The study then shows reason as a trait.
- EODHD news by ticker: nothing for CMG 2015-11 or RT 2009-03; AMC 2021-01 only generic headlines. Not usable before ~2018.

## What the successes have in common (`brand_successes.py`, 2026-12-22, after relabel + brand_tickers)
Report `engine/reports/brand_successes.txt`. 11,108 events with 60d data (last spike week 2026-09-14: later ones lack
60 trading days), 10,650 with 180d. Success = vs SPY >= +20%, failure <= -20%. Edge = success % - failure %, per period.
- 60d: success 9.8%, failure 9.6%, median -0.8%. 180d: 19.1% / 22.1%, median -2.4%.
- Period dominates: before 2016 edge +3.1 (60d) / +4.7 (180d); 2016+ -2.5 / -10.6. Almost every trait is positive
  before 2016 and negative after: no trait other than hindsight EPS holds in both halves at 180d.
- Successes come with failures: volatility Q5 21.1% succ / 22.0% fail; Q1 calmest 2.5 / 1.7. Price < $5: 27.8 / 16.5
  (edge +22.2 before 2016, -6.4 2016+). Momentum Q1 worst and Q5 best both 13-15% each way. Pure plays 12.3 / 13.0.
  The successes are wild, cheap names, not better ones.
- Consistently negative both periods: price > $100 (edge -3.8 / -3.9 at 60d, -8 / -13 at 180d); query words
  'airlines', 'flight', 'status' (outages/delays).
- Positive both periods (60d only, small n): words 'com' (138), 'recall' (73), 'menu' (144), 'login' (79); EPS beat
  next report (hindsight, not tradable) +5.6 / +2.4; EPS miss 2016+ -11.7.
- Repeat winners NFLX 17, ANF 13, NTDOY 12, AAPL 11, AMZN 11: big-name volatility, not a pattern.
- Verdict: no tradable trait.
- Reason (why people searched): first `spike_why` run hit a stack restart (`failed to resolve host 'db'`); rerun
  fetched 2,086 of 2,086, Haiku batch msgbatch_01GcoHWjm74VVTXy9zrR83Kn labeled 3,136 of 3,151. Sample = all
  successes + failures + 1,000 others, so rates are inflated: compare reasons with each other. 60d succ / fail %,
  edge before 2016 / 2016+:
  seasonal n1093 36/32 +17.7/-6.5; launch 504 34/31 +13.0/-6.0; ad_event 344 30/37 +7.0/-18.3; other 342 35/29 +8.2/+2.0;
  earnings_stock 257 37/48 (median -14.1) -7.9/-11.0; outage 133 25/32 +8.6/-13.3; scandal 108 31/37 -2.5/-8.8;
  deal_promo 102 47/31 +26.0/+5.8; lawsuit_regulation 76 26/37 -13.3/-8.7; bankruptcy_closing 51 45/37 +11.1/+4.2;
  viral_meme 49 27/35 +42.9/-28.6; recall_safety 43 40/30 +5.3/+12.5; merger 34 21/53 (median -21.8) -42.9/-25.0.
  Negative both periods: earnings_stock (searched because the stock moved: the move is already in), merger,
  lawsuit_regulation, scandal. Positive both at 60d: deal_promo, recall_safety, bankruptcy_closing (n 43-102, all
  turn negative or mixed at 180d in 2016+). Only `other` positive both periods at 180d. Too few events for a rule.
- Relabel with one-line `why` (2026-12-22, batch msgbatch_014WdK7jmM6ChsqetRaoNWAT, 3,128 of 3,151; 271 "-" = no
  event known). Categories shifted; edge 60d before 2016 / 2016+: earnings_stock (262, median -15.2) -2.9/-10.6, merger
  (37, -23.6) -47.1/-20.0, lawsuit_regulation (52) -13.0/-6.9 negative both; bankruptcy_closing (47, median +19.4)
  +16.0/+18.2, recall_safety (35) +18.8/+5.3, other (457) +13.4/+4.1 positive both; deal_promo flipped to -6.9 in 2016+.
  Same verdict: n too small, 180d 2016+ mostly negative. Bug: the study's raw insert left `why` null (NotNullViolation)
  so one rerun silently reported the old table; fixed.
- Top 1% winners with their why: Ruby Tuesday 2009 (store closings/coupons), AMC 2020-12 and 2021-04 (meme squeeze),
  GameStop 2020-11 (PS5 launch), AIG 2009-02 (bailout), Party City 2020 (Halloween; COVID closures), Scripps 2009
  (Spelling Bee). The winners are crashed sub-$5 stocks in 2009 / 2020 rebounds: the search reason is unrelated.

## Buying on the spike day (`spike_day_entry.py`, 2026-12-22)
Sentiment `spike_day` fetches daily Trends (US, all categories) for each event's query, 30 days before to 37 after
the spike week (table `google_trends_spikeday`, migration 0009); spike day = highest daily value inside the week.
8,234 of 11,335 fetched in the first pass (the run stopped when deck-stack lost the app; resumed); 7,601 events
with a spike day. Spike weekday: Sat 1,421, Sun 1,390, Fri 1,327 ... Mon 675 (weekend spikes buy Monday anyway).
60d vs SPY %, median / mean / mean ex top 1% / win %:
| entry | all | before 2016 | 2016+ | breakout |
|---|---|---|---|---|
| spike-day close | -0.42 / +0.50 / -0.64 / 48.6 | +0.66 / +1.76 / +0.73 / 52.0 | -1.71 / -0.68 / -1.90 / 45.5 | -1.14 / -1.56 / -2.32 / 46.8 |
| next-day close | -0.49 / +0.44 / -0.66 / 48.5 | +0.82 / +1.83 / +0.84 / 52.6 | -1.81 / -0.85 / -2.03 / 44.8 | -1.27 / -1.17 / -1.95 / 47.1 |
| Monday after week | -0.55 / +0.43 / -0.66 / 48.6 | +0.91 / +1.91 / +0.86 / 52.5 | -1.77 / -0.93 / -2.07 / 45.0 | -1.02 / -1.14 / -1.89 / 46.4 |
- Spike-day close to Monday entry, stock vs SPY: median +0.00%, mean +0.04%. No move to catch between the spike and
  the weekly list. Success / failure rates within 0.4 points across entries.
- Verdict: entry timing doesn't matter; the weekly list loses nothing. (The earlier offset test's better
  "hindsight" Mondays came from moves before the spike, which caused the searches.)

### Spike-day entry, full set (2026-12-22)
All 11,335 daily series fetched; 11,172 with a spike day. 60d vs SPY median (mean ex top 1%):
| entry | all | before 2016 | 2016+ | breakout >= 2500% |
|---|---|---|---|---|
| spike-day close | -0.70 (-0.71) | +0.50 (+0.65) | -1.99 (-1.93) | -1.27 (-1.98) |
| next-day close | -0.74 (-0.74) | +0.56 (+0.71) | -2.03 (-2.05) | -1.56 (-1.75) |
| Monday after week | -0.82 (-0.77) | +0.59 (+0.72) | -1.95 (-2.10) | -1.16 (-1.69) |
- Spike-day close to Monday: median +0.00%, up only 30%. Same-day entry gains ~0.1%: noise; no period agrees.
- 37% of spike days are Sat/Sun (Sun 2,112, Sat 2,079): no same-day trade possible; next session = Monday.
- Same-day entry live needs intraday Trends (daily data is 1-2 days late). Not worth building: no edge to capture.

## Stock, near-me and is-open searches (`stock_query.py`, 2026-12-23)
Report `engine/reports/stock_query.txt`. Query kinds by regex, vs spikes of no listed kind, vs SPY %, median / mean ex top 1%:
| kind | n before 2016 / 2016+ | 20d 2016+ | 60d before 2016 | 60d 2016+ |
|---|---|---|---|---|
| other spikes | 5,319 / 5,297 | -0.56 / -0.74 | +0.64 / +0.75 | -1.95 / -2.08 |
| stock ("avgo stock") | 5 / 377 | -1.90 / -3.01 | n 5 | -2.15 / -1.98 |
| near me ("kroger near me") | 32 / 167 | -0.03 / -0.39 | -0.58 / -0.10 | +1.18 / -1.20 |
| hours / open ("is dollar general open") | 30 / 89 | -1.07 / -1.14 | -1.04 / -2.02 | -2.71 / -3.94 |
- Stock searches do NOT mark a bottom: worse than other spikes at 5/20d in 2016+, even after the stock fell > 15% in
  the 20 days before (20d median -2.02, n 40; other spikes after such a fall +0.43). After a rise > 5% (n 197): -2.51.
- AVGO: 8 stock-search spikes 2024-2026, 60d vs SPY -16% to +17%, 2 of 7 positive. No pattern.
- Near me: 2016+ 60d median +1.18 but mean ex top 1% -1.20 (a few big wins), before 2016 negative. Not consistent.
  KR / DG near-me wins are single names; DG 'near me' 2023-04-03 60d -29.5%.
- Near me, full list `engine/reports/near_me_spikes.html`. 10d: 2016+ n 168 median +0.70, mean ex top 1% +0.26,
  win 56%; before 2016 n 32 median -0.45, win 41%. Same 2016+ spikes at 5d -0.2 / 20d 0.0: a 10d-only bump between
  two flat horizons, one period only = likely noise. Paper-watch new near-me spikes at 10d before trusting it.
- Near-me losers are the stock, not the market (vs SPY already subtracts SPY). 20d: 100 lost; SPY fell in 35% of
  them (winners: 38%); 38 = SPY up and stock down, 35 = both down with the stock down more, 27 = both up, stock less.
  Losers' median stock -3.05% while SPY +1.7%. 60d: 91 lost, SPY fell in 24% (winners 34%); 55 of 91 = SPY up,
  stock down; losers' stock -6.7%, SPY +3.8%.
- Do near-me stocks amplify SPY? No: beta 0.97 (20d) / 0.98 (60d). SPY up: stock median +2.6 vs SPY +2.7 (20d),
  +4.9 vs +4.75 (60d). SPY down 60d (n 58): stock -2.45 vs SPY -4.1, beat SPY 62% = falls less (stores defensive?);
  20d SPY down: +0.1, 50%. Small n, one horizon.
- Is-open / hours: worst kind, negative in both periods.
- Verdict: no edge in any of the three. The remembered wins are the lucky half.

## Short holds and 5-day continuation (`short_hold.py`, 2026-12-22)
Report `engine/reports/short_hold.txt`. vs SPY %, median / mean ex top 1%, against the same names on random Mondays:
| hold | baseline | all spikes | before 2016 | 2016+ |
|---|---|---|---|---|
| 5d | -0.07 / -0.27 | -0.07 / -0.26 | -0.04 / -0.15 | -0.12 / -0.36 |
| 10d | -0.13 / -0.34 | -0.16 / -0.38 | -0.03 / -0.13 | -0.32 / -0.60 |
| 20d | -0.31 / -0.52 | -0.19 / -0.49 | +0.25 / -0.03 | -0.66 / -0.90 |
- Groups (growth band, category, reason; n >= 50 per period) positive on median AND mean ex top 1% in both periods:
  10d 0 of 31; 20d 2 of 31 (category 78 +0.20 / +0.22 in 2016+, reason other +0.32 / +0.34): what chance gives in 31
  tests, and under half a percent.
- Rose in the first 5 days -> keeps rising? No. Buying at day 5 (after seeing the move), day 5 -> 20 vs SPY median:
  first 5d > +5%: -0.68 (before 2016 -0.72, 2016+ -0.65); 0..+5%: -0.08; -5..0%: -0.21; <= -5%: -0.19. The biggest
  5-day risers do worst afterwards (mild reversal), in both periods.
- Verdict: no 10-20 day edge. The "some look good" ones are the random half of a coin flip around SPY.
- MCD 'home alone meal' 2026-11-30: data had ex5 +4.5%, ex10 -2.3%; only the dashboard HTML was stale (built
  2026-12-21 18:07, manual). New `brand-dashboard` compose service rebuilds it daily (starts once pushed to main).
- EODHD answered `HTTP 402 Payment Required` for a fresh MCD price request (2026-12-22): API quota or plan limit;
  cached prices still work. If it persists, prices stop updating.

## Open items
- YouTube backfill blocked: `YOUTUBE_API_KEY` not set (only `docker-compose.yml` `${YOUTUBE_API_KEY:-}`). No proxy
  route: `youtube.com/feed/trending` through IPRoyal (2026-12-22) returns an empty shell (0 videos; YouTube retired
  the Trending page in 2025), and the web search has no date-range filter, so past weeks' top videos need the Data API.
- `interest` refetches brands with no data every run (wastes requests only).
- (fixed 2026-12-22) `brand_tickers` re-asked Opus every run for brands it left out.
- No unit test for `broken()`.
