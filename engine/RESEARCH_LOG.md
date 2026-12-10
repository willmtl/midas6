# Research log

Every result here comes from a run of the code in this folder on real cached data; reports live under
`engine/reports/`. Nothing is estimated by hand.

## Assumptions and known biases

- Universe is fixed (`config.SECTOR`: the spec's 9 names plus 25 sector candidates), picked today:
  survivorship and hindsight bias toward winners. SNDK trades only from its 2025 relisting; GE only from
  2024-04-02 (spin-offs before that are not modelled).
- History starts 2020-01 (ThetaData VALUE). Backtests start 2020-03-02 so EMA/beta windows warm up on 2019
  bars. One bull-heavy regime cycle (2020 crash, 2022 bear, 2023-25 rally) is a small sample.
- Fills: next session's closing quote, bid when selling and ask when buying, contracts with spread
  > 10% of mid + $0.05 rejected. No size limits or market impact at the bid (1M USD account).
- IV/delta: European Black-Scholes on American options, rate = DTB3, no dividend yield. Deep ITM puts and
  calls before ex-dates are slightly mispriced; affects strike choice only, never P&L (P&L uses quotes).
- Early assignment modelled only for ITM short calls the session before an ex-dividend date when the
  ask's extrinsic value is below the dividend. Other early exercise is ignored.
- Open options are bought back the session before a split; stock is split by the ledger.
- Cash (including put collateral) earns the 3-month T-bill rate daily; no margin, no leverage.
- Costs: 0.005 USD/share (min 1), 0.65 USD/contract; FX 2 bp noted in config but reporting in CAD is a
  translation of the USD curve by DEXCAUS, not a converted account.
- Spec §17 caps apply to every active variant: 10% per name, 30% per sector bucket (the spec's tech cap,
  extended to every sector in `config.SECTOR`). With the 9-name universe the active book could not exceed
  ~40% of equity; results from before the sector expansion are not comparable.
- Earnings phases are the conservative initial rules from the spec addendum, not optimized. Report timing
  missing = treated as after the close (later session, more conservative).
- RSI with no down days in the window = 100. Missing or unknown earnings timing = after the close.
- Alpha and beta are computed on returns in excess of DTB3; capture ratios on raw returns.
- The running year's option chains and the reference data (splits, dividends, earnings) are cached per
  month, so a run can be up to a month behind.
- Daily IV z-score (variants H-J) = z of the ~25-delta ~30-DTE put's closing IV vs the previous 20 sessions.
  The intraday matched-bucket z-score is used in the Q3 experiment, which samples sessions, so its
  "previous 20" are the previous 20 sampled sessions; a bucket unseen in that window has no z.
  Q3 drops samples with a split during the hold.

- Module 27 (earnings): report timing only as EODHD's date + before/after market (no timestamps, no
  confirmed-vs-estimated flag, no revenue/guidance, no macro calendar). EPS estimates are as EODHD stores
  them today; point in time is not verifiable from one source (post_earnings reports beat rate and exact
  matches as a check). Stress for event sizing = max(10%, the name's p95 historical report-day drop, known
  at the time); a first-ever large drop (FB 2022-02-03, -26%) exceeds it. Daily IV z (H-J) baseline excludes
  sessions whose ~30-DTE put spans a report (rule 9); the current value is still compared.
- Ticker renames: both vendors key history by the symbol of the day. `data.RENAMES` maps META to FB before
  2022-06-09; ticker `META` before that date is an unrelated Roundhill ETF (strikes near 15).
- Transient ThetaData errors (UNAUTHENTICATED when a second client logs in with the same key) are retried
  with a fresh login and never cached as empty months.

## Entries

(appended below by date as runs complete)

### 2026-12-10: full 34-name run, A / J / K (`reports/rank/`)

2020-03-02..2026-12-09, 1M USD. A buy-hold SPY: CAGR 14.7%, max DD -27.4%, Sharpe 0.67. J full adaptive: CAGR 6.4%,
max DD -6.6%, Sharpe 0.66, beta 0.12, average gross exposure 25%, 29% of days all cash; 238k of J's 520k total P&L
is T-bill interest on idle cash (stock 209k, puts 67k, calls -26k). K (J + separate per-strategy top-10 rankings):
CAGR 5.3%, Sharpe 0.49; rankings cut stock P&L to 107k and barely changed puts (71k). Rankings as built do not help.
ThetaData greeks/IV endpoints need a STANDARD subscription (PERMISSION_DENIED on VALUE); IV stays our Black-Scholes.
L (K + REGIME_TABLE, `reports/regime/`): CAGR 6.6%, max DD -5.5%, Sharpe 0.74, Sortino 1.08, beta 0.12, average
gross 23%. Puts P&L 136k (K 71k), stock 177k, calls -26k, interest 237k. Best risk-adjusted of J/K/L, but still
under half of SPY's return; the regime table's far-OTM bear puts and per-regime DTE/take-profit roughly doubled put
P&L. Covered calls lose money in every adaptive variant.
