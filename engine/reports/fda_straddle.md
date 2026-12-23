Long straddles over FDA approvals of small/mid-cap biotechs: the binary-event follow-up to earnings_straddle_cheap (151).
Events: openFDA drugsfda, original NDA (class TYPE 1, new molecular entity) and BLA approvals 2020+, sponsor mapped to its
US ticker (SPONSORS; big pharma left out, an approval barely moves them). ThetaData closing quotes (DTE <= 30) of the
sessions around each approval date d, one call per event (cache chain_evt/<TK>/fda_<d>, same fetcher as underdog_superstar).
Trade: ATM straddle (strike nearest the parity spot), nearest expiry after the exit, bought at the closing ask of the last
session before d, sold at the closing bid of d ("d") or of the first session after d ("d+1": approvals often land after
the close). Shortcuts: approvals only (openFDA has no rejection letters; a rejection moves the stock more, so this
understates the long side), and the entry assumes the decision date is known (the PDUFA date; early approvals flatter it).
Signals: all; implied move (straddle / spot) below the median of earlier events (expanding, 20 warm-up); entry premium
under 15% of spot. Book: equal premium in each trade of a week, cash otherwise; Sharpe = weekly mean / sd * sqrt(52).
Halves 2020..2022 | 2023+; pass = Sharpe >= 3 in both. Tails per trade (q10 / q50 / q90, mean without the top 5%).
  cd backend && deck-stack exec backend -- env PYTHONPATH=/app timeout 3h python -m engine.experiments.fda_straddle
```
73 approvals traded (69 tickers), 2020-01-09..2026-11-24; d+1: move > implied in 5%, median implied 0.229 vs move 0.071
exit  signal                          sh1   n1    sh2   n2     sh    n     q10     q50     q90    mean    trim
d     all                           -1.03   30  -2.95   43  -1.86   73  -0.719  -0.361  -0.065  -0.319  -0.389
d     implied < past median         -1.00    3  -2.05   22  -1.66   25  -0.646  -0.385  -0.106  -0.357  -0.410
d     premium < 15% of spot         -1.28    6  -1.25   13  -1.26   19  -0.715  -0.281  -0.079  -0.313  -0.357
d+1   all                           -1.62   32  -2.89   41  -2.30   73  -0.729  -0.410  -0.053  -0.373  -0.436
d+1   implied < past median         -0.36    4  -2.16   23  -1.59   27  -0.715  -0.404  -0.036  -0.370  -0.423
d+1   premium < 15% of spot         -1.38    6  -1.54   13  -1.44   19  -0.704  -0.314  -0.139  -0.363  -0.387
```
