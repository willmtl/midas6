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
