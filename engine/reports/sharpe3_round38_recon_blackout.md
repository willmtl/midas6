# Sharpe-3 round 38: Nasdaq-100 reconstitution window, mega-cap buyback-blackout share (2026-12-24)

Script: `backend/sharpe3_round38.py`. Base: four-signal portfolio (p4), round-33 turbulence gate, + .5 earnings yield (EY). IS = 2020-03-03..2022, OOS = 2023+.

- **Reconstitution window (backlog 20):** Monday after the 2nd Friday of December through the 3rd Friday (announcement to effective date), plus the July 2023 special rebalance (2023-07-10..21). 15 IS days, 30 OOS days.
- **Buyback-blackout share (backlog 23):** each of AAPL MSFT NVDA AMZN GOOGL META TSLA counted as blacked out from the 15th of the quarter's last month to 2 trading days after its report date (EODHD dates, `_megacap_earn.csv`). Share = blacked-out names / 7. Proxy only: equal weights, assumed blackout rule, 7 names, not the full QQQ cap.
- **Leveraged-ETF flow at the close (backlog 21):** already refuted at the underlying, see [lev_etf_close.md](lev_etf_close.md).

p4 inside vs outside each window:

| window | inside IS | inside OOS | outside IS | outside OOS |
|---|---|---|---|---|
| reconstitution | 4.71 | -0.26 | 2.92 | 2.60 |
| blackout share >= 5/7 (372 IS / 510 OOS days) | 3.09 | 2.11 | 2.82 | 3.21 |
| blackout share <= 2/7 (322 / 434 days) | 2.84 | 3.07 | 3.05 | 2.23 |
| blackout share 3-4/7 (21 / 51 days, too few) | 3.93 | 6.26 | - | - |

Sizing on top of turbulence + .5 EY:

| variant | IS | OOS | OOS no-10-best |
|---|---|---|---|
| turbulence + .5 EY (reference) | 3.22 | 2.88 | 2.47 |
| reconstitution x.5 | 3.18 | 2.91 | 2.50 |
| reconstitution x1.5 | 3.24 | 2.83 | 2.42 |
| blackout >= 5/7 x.5 | 3.09 | 2.96 | 2.52 |
| blackout >= 5/7 x1.5 | 3.12 | 2.68 | 2.25 |
| size 1.25 - .5*share | 3.18 | 2.95 | 2.53 |
| size .75 + .5*share | 3.10 | 2.70 | 2.26 |

Both effects flip sign between the halves: p4 does better in reconstitution and heavy-blackout windows in sample, worse out of sample. Picked on IS, you would size up (reconstitution x1.5, 3.24), which scores OOS 2.83, below the reference. The blackout variants that score 2.95-2.96 OOS are the ones the in-sample data argues against, so they are not a fair pick.
The reconstitution window has only 15 IS days, too few to trust either way.

Verdict: refuted. The honest best stays about 2.8 OOS (turbulence gate + .5 EY).
