# Swing entry that gaps away: call spread vs shares vs limit vs skip (2026-12-23)

Script `engine/experiments/swing_wheel/swing_gap_spread.py`, full output `swing_gap_spread.txt`, rows `swing_gap_spread_rows.csv`.
Universe: 4% day pullback10 trades from 2020-03 on (157 after dedup; 3 skipped for missing bars). Gap = entry open / signal close (the planned entry) - 1.
For each trade, all in pt of one slot:
- **Shares at the open:** the live trade (+20% / 21 sessions).
- **Limit at the signal close:** good for 5 sessions, filled from 5m lows, then +20% from the fill on daily highs or the close at session 21.
- **Skip:** 0.
- **Call spread:** 10% of the slot at 15:50 on d_in. Long leg nearest spot at the ask; short leg at spot x 1.10 or x 1.20 at the bid.
  First expiration on or after the 21-session stop. Sold at 15:50 on the trade's exit day.

- Gaps are rare and almost all in-sample: >= 1% n 40 (OOS 4), >= 2% n 27 (OOS 1), >= 3% n 12 (OOS 1). Median gap -0.05%.
- Gapped trades are not worse: shares-at-open median +15.3 pt for gap >= 1% vs +15.0 pt for gap < 1%.

| gap | shares at open sum / median / win | limit sum / median / win | spread +20%, 10% of slot sum / median / win | skip |
|---|---|---|---|---|
| >= 1% (n 40) | +478 / +15.3 / 85% | +463 / +20.0 / 65% | +58.5 / +2.0 / 51% (ex-top10% -2.4) | 0 |
| >= 2% (n 27) | +324 / +20.0 / 81% | +306 / +20.0 / 59% | +19.5 / -0.6 / 46% (ex-top10% -18.0) | 0 |
| >= 3% (n 12) | +179 / +20.0 / 83% | +154 / +20.0 / 67% | +49.5 / +4.1 / 78% | 0 |

- ATM/+10% spread: +5.5 / -13.2 / +23.5 pt (gap >= 1/2/3%), median per $ -0.06 / -0.14 / +0.38. Worse than +20%.
- Spread minus delta-matched shares, per $1 debit: negative in every gap bucket and in IS (+10%: -13.2 / -9.6 / -2.3; +20%: -11.5 / -8.3 / -0.7).
  OOS is +0.1..+0.4 on 1-4 trades. The spread is beta bought at a cost; its sum rests on the top 10% of trades (ex-top10% at gap >= 1%: -2.4 and -36.5).
- Limit at the signal close fills less often (win 59-67% vs 81-85%), and the misses forfeit the big runners. It trails shares by 15-25 pt in every bucket.
- Skipping gapped entries gives up +179..+478 pt.

Verdict: refuted. Keep buying shares at the open on a gap. A small spread or a limit at the planned price does worse, and skipping is worst.
