# Verify suspicious quotes across two feeds (List 12 #8)

Code: `engine/experiments/list12_exec/chain_rules.py`.

**Blocked: only one vendor of option quotes on disk.** Every option quote in the repo comes from ThetaData (chain_1550,
chain5m, chain EOD). Polygon's tier here has option daily bars but no NBBO quotes, and EODHD has no options (see
DATA.md, `package_vs_legged_quotes.md`). A second feed with timestamped NBBO (Polygon Options Advanced, Cboe DataShop,
or the broker's own quotes logged by the live wheel at order time) unblocks it: align by OCC symbol and timestamp,
flag |mid diff| > $0.05 or crossed quotes, replay the trades that flip sign on the second feed.

**Partial result (same vendor, not independent):** chain_1550 vs the chain5m 15:50 snapshot, every 15th file: 65,244
quotes, identical bid and ask on 100.0%, no crossed or zero-ask quotes in either. The two caches are the same ThetaData
snapshot, so they cannot catch vendor errors; they only rule out cache-building bugs.

**Verdict: blocked.** Cheapest unblock: have `wheel_live.py` log the broker's bid/ask next to the ThetaData quote at each
order; after a month that is a two-feed sample on exactly the contracts traded.
