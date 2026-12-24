## Sharpe-3 round 30: option flow from ThetaData EOD chains — O/S ratio, signed flow, pre-earnings flow (2026-12-24) — refuted

Code: `backend/sharpe3_flow_fetch.py` (data, `backend/_flow/`, one parquet per day) and `backend/sharpe3_flow.py` (writes `backend/_eq_flow.csv`, output `backend/_flow_r30.txt`).
Data: ThetaData Standard `option_history_eod`, whole chain per stock-day. Universe = top 50 by 60d median dollar volume, price > $5, at the previous month-end (top 100 on the first 13 days). 169 days fetched, every 20th trading day 2020-01-02..2026-12-04, plus a few early weekly days (the shared key gives ~20 days/hour). Signed volume = volume × sign(contract close − closing mid), a daily quote-rule proxy for buyer- vs seller-initiated flow; tick trade_quote takes ~60 s per name-day, too slow.
Trades: on each fetched day d, quintile long-short, enter at the close of d+1, hold 5 days, 10 bp per side on both legs. Pre-earnings: for names reporting within 1-5 days of a flow day, trade sign(flow) in the stock vs SPY through the reaction day. Blend: p4 + k·z (z = 10% IS vol), k picked on IS (2020-03-03..2022) over 0..2.

| Stream | Days held | S IS | S OOS | OOS without 10 best days | corr p4 | IS k | p4 blend IS / OOS | p4 + .5 z OOS |
|---|---|---|---|---|---|---|---|---|
| 1. O/S low − high (Johnson-So) | 805 | 0.59 | −0.01 | −1.40 | 0.01 | 0.5 | 3.00 / 2.53 | 2.53 |
| 2. Signed flow high − low | 805 | −1.21 | −0.69 | −1.51 | 0.01 | 0 | 2.95 / 2.53 | 2.42 |
| 2b. Signed flow low − high (contrarian, added after 2 came out negative) | 805 | 0.76 | −0.12 | −0.87 | −0.01 | 0.5 | 3.04 / 2.50 | 2.50 |
| 3. Pre-earnings flow sign | 463 | −0.19 | 0.30 | −0.65 | −0.03 | 0 | 2.95 / 2.53 | 2.53 |

By year: O/S −0.78, 1.0, 0.5, 0.18, −1.39, −0.14, 1.2 (2020..2026); signed flow high − low negative in 6 of 7 years (only 2026 +0.84), but the contrarian side nets only 0.76 IS / −0.12 OOS after 20 bp per round trip on both legs. Pre-earnings: positive OOS (0.30) but every OOS gain sits in the 10 best days.

Caveats: holdings cover 805 of ~1,750 days because only every ~4th week is fetched. The full daily set (5× the API time, about 3 more days of fetching) would fill the gaps but cannot turn an OOS Sharpe near 0 into the 1.6 needed. The daily quote-rule sign is a coarse proxy. True tick-signed flow needs trade_quote (~60 s per name-day) or ThetaData Pro flat files.

Verdict: refuted. Option volume and signed-flow signals in the top-50 large caps carry no tradable edge after costs. Best result unchanged: p4 + .5 EY, OOS 2.62.
