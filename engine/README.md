# Adaptive equity + options engine

Research-first implementation of the spec (§25 first deliverables). The engine has three layers with different
guarantees; know which one you are in before you trust a number.

## Research, replay and live

| layer | where | what it does | inputs | what it does NOT do |
|---|---|---|---|---|
| **Research** | `backtest.py`, `run.py`, `experiments/`, `../backend/ttt_*.py` | historical backtests and event studies; reports in `reports/`, findings in `RESEARCH_LOG.md` | cached Polygon/EODHD bars, ThetaData **16:15 EOD** chains, FRED, DB candles | no orders; fills are modelled (closing bid/ask), not observed |
| **Replay** | `live/replay.py`, `live/tiebreak.py`, `live/morning*.py`, `live/gapdown.py` | runs the *live* code (`wheel_live.run()`) over history with a fake IB, to check that the live code reproduces the backtest | QQQ/SPY daily bars + ThetaData chains standing in for IBKR | not a forward test: same data as research, so it can only find code/backtest mismatches |
| **Live** | `live/wheel_live.py`, `live/overlays_live.py`, `live/docker-compose.yml` (IB Gateway) | once a day near the close it drafts the day's QQQ wheel orders on IB Gateway; you transmit them | live IBKR quotes and account | no auto-transmit; no stored order/fill log in this repo, so live results cannot be audited from here |
| read-only live tools | `live/iv_rank.py`, `live/quote_puts.py` | TWS quotes (IV rank, puts near a delta) | IBKR | place no orders |

Rules that cross layers: live and replay quotes are taken at 15:50 ET, but the cached research chains are 16:15 EOD,
so a research result on EOD chains is an approximation of what the live rule would see. Only one ThetaData session
per key: run one chain job at a time. Forward (out-of-sample) scoring of the flagship book is in
`../backend/forward_score.py` (exact closes only) and `../backend/forward_marks.py` (why a mark is missing: stale vs
confirmed delisting, plus recovery sensitivity). Study bookkeeping: `../backend/ttt_registry.py` (store
`registry/studies.jsonl`, variant counts per hypothesis, BH, holdout from 2026-12-01).

## Architecture

```
data.py        market-data service, every fetch cached as parquet under engine/.cache (gitignored)
vol.py         Black-Scholes price/delta, implied vol (vectorized bisection), expected move, RV/EWMA/HAR-RV,
               matched-bucket IV z-score (right x delta bucket x DTE bucket x 5-min slot, past sessions only)
indicators.py  EMA/RSI/MACD/VWAP, lagged rolling beta, Pine "DD Independent" score (EMA return over
               downside deviation + drawdown penalty, on beta-adjusted residual returns), weighted Heikin Ashi,
               SPY market regime (strong_bull..strong_bear, bearish precedence), CPI inflation overlay
events.py      earnings event-risk engine: phase per session, overrides every normal signal; historical report
               moves (median/p90/p95 downside, point in time), stress shock, straddle and two-expiry event move
portfolio.py   ledger: cash, shares, short options, put collateral, assignment/expiry, dividends, splits,
               interest, fees. Enforces: no naked calls, puts fully cash-secured, no leverage
backtest.py    daily event loop on real closing bid/ask chains; variants A-L are flag sets on one Policy
metrics.py     CAGR, max DD, Sharpe, Sortino, Calmar, beta/alpha, capture ratios, P&L attribution
run.py         runs variants, writes reports/<tag>/REPORT.md + equity/ledger CSVs
experiments/   strike_selection.py (Q6), iv_timing.py (Q3, intraday 5-min chains), earnings.py (Module 27
               A-H earnings handling), post_earnings.py (Module 27 event study: stock vs CSP vs covered call)
tests/         payoffs, assignment, collateral, accounting, signals, earnings phases, contract selection
```

Timing contract (no look-ahead): signals use data up to session t's close; orders fill at session t+1's
closing quote (options: bid to sell, ask to buy; stock: raw close). Expiries settle at the raw close.

## Data providers

| Need | Provider (key) | What we get | Limits found |
|---|---|---|---|
| Option chains, EOD | ThetaData VALUE (`THETADATA_API_KEY`) | every contract <= 60 DTE, closing bid/ask, volume | 2020-01 onward only; no vendor IV/greeks (Standard tier) |
| Option quotes, intraday | ThetaData VALUE | whole-chain NBBO at 1m/5m per expiration (bulk `strike="*"`) | 2020+; one request per (ticker, day, expiry) |
| Stock bars | Polygon (`POLYGON_API_KEY`) | daily raw + split-adjusted, 5-minute | `adjusted=true` is split-only (not dividends); OPRA option aggs only 2022-10+ |
| Splits, dividends | Polygon reference | execution dates, ratios, ex-dates, amounts | |
| Renamed tickers | `data.RENAMES` | META before 2022-06-09 fetched as FB from both vendors | add any new rename here |
| Earnings dates | EODHD (`EODHD_API_KEY`) | report date + before/after market | timing missing for some reports (treated as after close) |
| Rates, FX | FRED (no key) | DTB3 (cash interest, BS rate), DEXCAUS (CAD reporting) | |

IV and delta are computed in-house from quote midpoints (European Black-Scholes on American options;
see RESEARCH_LOG). Upgrading ThetaData to Standard would add pre-2020 history and vendor greeks.

## Data schema (parquet cache)

Cache layout and sharing it between worktrees (`engine/cache_share.sh`): [../DATA.md](../DATA.md).

| File | Columns |
|---|---|
| `bars/<TK>_<start>_<end>` | index date; open, high, low, close, volume (raw); adj_open/high/low/close (split-adjusted) |
| `bars5m/<TK>/<day>` | index bar start (NY tz); open, high, low, close, volume |
| `chain_eod/<TK>/<year>` | date, expiration, strike, right (C/P), bid, ask, close, volume |
| `chain5m/<TK>/<day>_<exp>` | timestamp (NY tz), expiration, strike, right, bid, ask, bid_size, ask_size |
| `splits/<TK>`, `dividends/<TK>` | execution_date, split_from, split_to / ex_dividend_date, pay_date, cash_amount |
| `earnings/<TK>_eps_<yyyymm>` | report_date, when, eps_actual, eps_estimate, surprise_pct |
| `fred/<SERIES>_<yyyymm>` | date, value |

Ledger rows (portfolio.py): day, kind (buy/sell/fee/sell_P/sell_C/buyback_*/expire_*/assign_*/dividend/
interest/split), tk, amount (cash delta), cash (balance after), plus qty, px, strike, exp, realized,
stock_realized where relevant. Rolls are a buyback row + a sell row, never netted.

## Running (inside the backend image)

```
deck-stack exec backend -- python -m unittest discover -s engine/tests -t .
deck-stack exec backend -- python -m engine.data fetch --start 2020-01-01          # hours: ~1.2M chain rows per ticker-year; one process at a time (one ThetaData session per key)
deck-stack exec backend -- python -m engine.run                                      # variants A-L -> engine/reports/main/
deck-stack exec backend -- python -m engine.experiments.strike_selection
deck-stack exec backend -- python -m engine.experiments.iv_timing --tickers SPY,AAPL,NVDA,MSFT
deck-stack exec backend -- python -m engine.experiments.earnings
deck-stack exec backend -- python -m engine.experiments.post_earnings
```

Variants: A buy-hold SPY, B buy-hold universe, C reversal + 30-day hold, D reversal + dynamic exit,
E traditional wheel, F + market regime, G + stock momentum + earnings engine, H + daily IV z-score gate,
I + regime-dynamic strikes, J full adaptive (stock entries, calls only when momentum fades, profit-taking,
drawdown overlay), K = J with separate daily rankings per strategy (new stock buys, puts and calls
only in that strategy's top 10; `Backtest._rank`), L = K with `REGIME_TABLE` (per-regime put delta, distance
below spot and 20-session support, DTE, take-profit, exposure; far-OTM puts allowed in bear regimes), M = L with position management (buy back a call when the stock reverses up
through 98% of its strike, buy back an in-the-money put when the stock breaks down instead of taking the shares,
re-sell a call right after a profit-take buyback, calls only at or above the shares' cost basis), N = L with free
cash beyond put collateral and a 1% buffer parked in SPY instead of T-bills, O = M with the same sleeve,
P = L with the inflation overlay (trend regime one step lower while CPI YoY > 3% and rising, 45-day release lag),
Q = N with the inflation overlay; ablations of N: R without calls, S without rankings, T with sleeve + active
exposure held within the regime's max exposure (T-bills beyond), U with a weekly weighted Heikin Ashi gate (reversals
and puts need it rising, a falling one allows calls; completed weeks only); gates on N: V sells puts only when SPY 20-day
realized vol >= 15%, W sells calls only on names with DD Independent score > 0; X is T with V's put gate; Y fills stock sells at the next open
(keeps the overnight move), Z does so except while SPY is in bear; AA is T without calls, AB is AA selling puts at IV z > 0 (`put_iv`), AC is AA selling puts without the momentum gate. Reversal (C onward) = RSI(14) crossing up its EMA(14), with the DD Independent
score positive and rising, positive 20-bar residual momentum and a rising weighted Heikin Ashi. Parameters live in config.py (frozen dataclasses; override with `dataclasses.replace`).

Experiments (`engine/experiments/`): `lag_check` (indicators one session staler), `scenarios` (option P&L of a ledger
by entry regime/trend/DD sign/SPY RV), `event_study` (path-free: real ~25-delta put, ~20-delta call and stock held to a
~30-DTE expiry on every sampled name-day, sliced by scenario, move into entry, volume, put/call volume and open interest,
skew and calendar). Open interest: `python -m engine.data fetch --oi` (ThetaData, cached per ticker-year).
TradingView: `engine/tv.py` reads bars the Node `tv` service fetches (`tv/tv_fetch.js`, paid session from the root
`.env`) into `engine/.cache/tv`: `deck-stack exec tv -- /repo/tv/tv_fetch.js SPY D 3000`, then `tv.bars("SPY", "D")`.
Used for history before Polygon's (2015+): `experiments/month_weeks` (week-of-month returns).
Indicators also come on weekly bars (`indicators.weekly`, suffix `_w`: DD Independent score, rolling Sortino, RSI of
the score and its signal, RSI(14) of price), as of the last completed week.
