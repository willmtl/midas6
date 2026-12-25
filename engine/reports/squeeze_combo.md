# Squeeze detection: volume, option skew, borrow, retail attention, days to cover and insider buying combined: refuted

**Verdict: refuted.** One logistic model on 1,993 first-day top-2% alarm events (2020+, IS 2020-23 n 1,193, OOS 2024+ n 800)
combining every input we have does not pick squeezes better than the alarm score out of sample, and buying the events it
ranks highest loses more than buying all of them. Script: `engine/experiments/squeeze_combo.py`, output `squeeze_combo.txt`.

## Inputs (all known on the alarm day d)
- Alarm score; Polygon short-interest days to cover; relative volume; FINRA short-volume share; 5-day return; breakout.
- ThetaData EOD chain (95% of events): call/put volume, skew (IV 10% OTM call - 10% OTM put, first expiry >= 20 days),
  ATM IV and its 5-session change, option volume vs share volume.
- IBorrowDesk fee and shares available.
- EODHD news sentiment (retail attention): articles d-4..d, their change vs the 60 sessions before, mean sentiment.
- EODHD insider purchases (Form 4 code P, >= $25k, 90 days to d): dollars and distinct buyers. Only 280 of 1,993 events have any.

## (a) Detection (label: +50% run in the next 10 sessions; base rate IS 7.5%, OOS 5.5%)

| score | IS AUC | IS top-third precision | OOS AUC | OOS top-third precision |
|---|---|---|---|---|
| alarm alone | 0.514 | 8.5% | 0.608 | 7.4% |
| combined | 0.743 | 14.6% | 0.618 | 6.7% |

The IS gain is overfit: OOS AUC +0.01, OOS precision lower. Largest weights: ATM IV +0.59 (high IV, the only stable
hit/miss gap: medians 1.38 vs 1.00 IS, 1.13 vs 0.98 OOS), 5-day return -0.34, breakout -0.27, relative volume -0.22,
news count -0.19, days to cover -0.15. Skew, option volume, fee, availability, sentiment and insider buying: hit and miss
medians equal in both halves. An earlier run without days to cover and insider buying: OOS AUC 0.614, precision 7.8%.

## (b) Buy the next open (squeeze_entry3 grid, 0.2% round trip)
Every config negative in both halves for the combined top third, and the top third is worse than all events. Example,
time 10 / stop -25% / target +30%:

| pool | half | n | median | win | mean ex-top 5% | median ex-GME/AMC/BBBY |
|---|---|---|---|---|---|---|
| all events | IS | 1,188 | -3.1% | 43% | -3.3% | -2.9% |
| all events | OOS | 790 | -0.2% | 49% | -0.8% | -0.2% |
| combined top third | IS | 396 | -3.6% | 43% | -3.2% | -3.2% |
| combined top third | OOS | 191 | -2.1% | 45% | -4.0% | -2.1% |

## Takeaway
Six data families on top of the alarm add nothing out of sample. The detection ceiling is the alarm (~7% precision at
2% of name-days); the way in remains unsolved apart from the dip-entry paper test (log 199).

## Follow-up (log 208, 2026-12-25): float size, borrow utilisation, retail order flow; Reddit blocked
Added to the same model and rerun (`squeeze_combo.txt` now holds this run):
- Float (squeeze_float: 10-K cover public float, from its filing date; 60% of events): log float shares, SI / float, daily share turnover of the float.
- Borrow utilisation proxy (no utilisation history exists for us): SI shares / (SI shares + IBorrowDesk available); 52% of events.
- Retail order flow (Boehmer-Jones-Zhang-Zhang on Polygon trades, d-4..d, 100% of events): off-exchange sub-penny prints
  above / below the half cent = retail buys / sells -> retail share of volume and retail buy-sell imbalance. Cached per ticker-day
  under engine/.cache/studies/squeeze_retail (shared via cache_share.sh).

| score | IS AUC | IS top-third precision | OOS AUC | OOS top-third precision |
|---|---|---|---|---|
| alarm alone | 0.514 | 8.5% | 0.608 | 7.4% |
| combined, all inputs | 0.755 | 15.1% | 0.621 | 5.8% |

Single-input AUC IS | OOS: float size 0.47 | 0.44, SI / float 0.57 | 0.55 (the only stable one, already known from squeeze_classic),
float turnover 0.51 | 0.56, utilisation 0.54 | 0.45 (flips), retail share 0.50 | 0.57, retail imbalance 0.43 | 0.58 (flips).
Hit / miss medians: retail share 8% vs 9% IS, 12% vs 10% OOS; retail imbalance about 0 in both. Entries: combined top third
still worse than all events in every config (time 10 / stop -25% / target +30%: OOS median -2.4% vs -0.2%, ex-GME/AMC/BBBY
the same). **Refuted.**

Reddit mentions (WallStreetBets): **blocked, not tested.** Arctic Shift API returned 500 / redirect loops on every query
(Retried 2026-12-25 noon: 403 without a browser user agent, 500 with one.)
(direct and via the VPN proxy, 2026-12-25); the dated WSB dump on Hugging Face (DataDump1/wallstreetbets_reddit) is gated
behind a login; zchengc/wsb_full has no dates. Unblock: retry Arctic Shift later, a Hugging Face token for the gated set, or
the Pushshift academic torrents.

Reddit unblock path found (2026-12-25):
- The Pushshift per-subreddit torrent (2005-06 to 2024-12, infohash 1614740ac8c94505e4ecb9d88be8bed7b6afddd4) has
  `reddit/subreddits24/wallstreetbets_submissions.zst` at 0.55 GB. Metadata was fetched over DHT with libtorrent (pip, in the container).
- The download was not run: a torrent client opens a listening port and uploads, which needs the user's permission.
- The ungated Hugging Face mirror Binxk/pushshift-reddit has only whole-site monthly dumps: 974 GB for 2019-2025, too big.
- Test once the file is on disk: daily WallStreetBets mentions per ticker (cashtags and uppercase tickers in titles and text),
  d-4..d count and change vs 60 sessions, added to this model. OOS is 2024 only (the torrent ends 2024-12).
