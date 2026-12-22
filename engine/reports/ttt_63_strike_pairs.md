# ttt_63_strike_pairs

Item 63 (+52 strike availability), nearby complete call-put pairs and the implied move (QQQ, SPY replication; 16:15 EOD
chains). Per (session, expiry 1-45 DTE): strikes with a valid call AND put quote (bid > 0, ask >= bid) are 'complete'. Reference
implied move = ATM straddle / S, linearly interpolated in strike between the two complete strikes bracketing S. Substitute =
the straddle at the complete strike closest to S, used as is (what a 'nearest complete pair' rule does). (1) how often the
closest listed strike is incomplete; (2) bias of the substitute vs the reference, in % of the reference move, when the
closest strike is complete (substitute = reference strike, control) and in a forced test: drop the closest strike and take
the next complete one (what happens when it is missing). Signed bias by whether the substitute strike is above or below S,
and the fix: interpolating straddles vs nearest-pair. (3) weekly vs monthly strike grid: share of sessions where the strike
nearest S (or the 0.20-delta put strike of the ~7-DTE weekly) is also listed in the third-Friday monthly expiry after it (52).
Session-clustered t, IS 2020-23 / OOS 2024+, BH across the item.
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python -u -W ignore engine/experiments/ttt_63_strike_pairs.py
shortcut: ETF chains, not single stocks around earnings (where incompleteness is common and the item was written for): the
  bias mechanics are the same (straddle convex in K, min near the forward), the frequencies are not.

QQQ: (session, expiry) 23719, closest listed strike incomplete 0.04% (dte<=7 0.03%)
QQQ dte<=7: n 6473, median move 1.60% of S; nearest-pair bias median -0.03% (|bias| q90 1.06%); closest dropped: bias median 0.28% (q10 -1.48, q90 2.67), substitute strike median 0.16% of S away
QQQ dte8-45: n 17218, median move 4.05% of S; nearest-pair bias median 0.00% (|bias| q90 0.67%); closest dropped: bias median -0.11% (q10 -1.08, q90 1.38), substitute strike median 0.19% of S away
QQQ weekly->monthly strike grid (52): of 1582 sessions, the weekly ATM strike is listed and quoted in the next monthly 84.8%, the weekly 0.20-delta put strike 86.0%

SPY: (session, expiry) 27238, closest listed strike incomplete 0.01% (dte<=7 0.00%)
SPY dte<=7: n 7119, median move 1.17% of S; nearest-pair bias median -0.05% (|bias| q90 1.38%); closest dropped: bias median 0.46% (q10 -1.90, q90 3.43), substitute strike median 0.15% of S away
SPY dte8-45: n 20108, median move 3.10% of S; nearest-pair bias median -0.01% (|bias| q90 0.90%); closest dropped: bias median 0.25% (q10 -1.50, q90 1.92), substitute strike median 0.17% of S away
SPY weekly->monthly strike grid (52): of 1701 sessions, the weekly ATM strike is listed and quoted in the next monthly 96.5%, the weekly 0.20-delta put strike 98.0%


## Tests (bias of the implied move vs the interpolated straddle, session-clustered; BH across all rows)

```
                                                       test     m_is   t_is    m_oos  t_oos    m_all  t_all  n_all         q  pass
 QQQ dte<=7: nearest complete pair bias % of move (control)  -0.1276 -5.906 -0.05347   -2.5 -0.09596 -6.229   6473 5.759e-10  True
     QQQ dte<=7: next pair (closest dropped) bias % of move   0.6929  9.997   0.2612  4.648   0.5087   10.9   6473         0  True
             QQQ dte<=7: next pair bias, substitute above S  -0.6596 -10.88  -0.8347 -15.43  -0.7349 -17.61   3258         0  True
             QQQ dte<=7: next pair bias, substitute below S    2.024  21.16    1.525  17.19    1.814  26.97   3215         0  True
QQQ dte8-45: nearest complete pair bias % of move (control) -0.02363 -2.416 -0.01622 -1.267 -0.02048 -2.617  17218   0.00888 False
    QQQ dte8-45: next pair (closest dropped) bias % of move   0.1379  4.864  0.09572  3.085   0.1199  5.721  17218 1.214e-08  True
            QQQ dte8-45: next pair bias, substitute above S  -0.8019 -38.92  -0.9713 -27.38  -0.8761 -44.89   8815         0  True
            QQQ dte8-45: next pair bias, substitute below S    1.166  28.91    1.512  20.43    1.318  33.07   8403         0  True
 SPY dte<=7: nearest complete pair bias % of move (control)  -0.2001 -7.448 -0.06709 -2.436  -0.1435 -7.382   7119 2.271e-13  True
     SPY dte<=7: next pair (closest dropped) bias % of move   0.8726  11.91   0.4121  5.482   0.6765  12.74   7119         0  True
             SPY dte<=7: next pair bias, substitute above S  -0.8237 -11.74   -1.166 -20.39  -0.9701 -20.49   3559         0  True
             SPY dte<=7: next pair bias, substitute below S    2.341  27.74    2.173  22.18    2.276  35.48   3560         0  True
SPY dte8-45: nearest complete pair bias % of move (control)  -0.0587 -3.893 -0.03001  -1.77 -0.04648 -4.123  20108 3.993e-05 False
    SPY dte8-45: next pair (closest dropped) bias % of move   0.2225   5.68   0.1735  3.834   0.2016  6.809  20108 1.315e-11  True
            SPY dte8-45: next pair bias, substitute above S   -1.296 -35.17   -1.201 -17.37   -1.258 -35.54   9874         0  True
            SPY dte8-45: next pair bias, substitute below S    1.678  29.99     2.17   19.3    1.867  33.56  10234         0  True
```

**Verdict:** passes: QQQ dte<=7: nearest complete pair bias % of move (control); QQQ dte<=7: next pair (closest dropped) bias % of move; QQQ dte<=7: next pair bias, substitute above S; QQQ dte<=7: next pair bias, substitute below S; QQQ dte8-45: next pair (closest dropped) bias % of move; QQQ dte8-45: next pair bias, substitute above S; QQQ dte8-45: next pair bias, substitute below S; SPY dte<=7: nearest complete pair bias % of move (control); SPY dte<=7: next pair (closest dropped) bias % of move; SPY dte<=7: next pair bias, substitute above S; SPY dte<=7: next pair bias, substitute below S; SPY dte8-45: next pair (closest dropped) bias % of move; SPY dte8-45: next pair bias, substitute above S; SPY dte8-45: next pair bias, substitute below S.

Reading: on QQQ/SPY the closest strike is almost never incomplete (<= 0.04% of session-expiries), so the substitution problem barely exists on the wheel's underlying. When forced, the next complete pair biases the implied move by a few tenths of a percent of the move on average (sign by side: a substitute above S reads 0.7-1.3% low, below S 1.7-2.3% high, as the straddle is minimal near the forward and skew lifts the lower strike), q10/q90 about -1.5/+3%. Interpolating the two bracketing complete straddles removes it; the plain nearest pair is within 0.1% of the interpolated move. Weekly->monthly grid (52): the weekly 0.20-delta put strike is listed and quoted in the next monthly in 86% (QQQ) / 98% (SPY) of sessions, so a double calendar needs a substitution in about 1 of 7 QQQ weeks.

