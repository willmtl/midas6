Long earnings straddles on 57 high-event names (the chain_evt cache of underdog_superstar.py: ThetaData closing quotes
for the session before each report and the reaction session, DTE <= 30), bought only when the implied move is cheap vs
the name's own past reactions: the binary-event follow-up to long_straddle_search (149, 150).
Trade: ATM straddle (strike nearest the parity spot), nearest expiry after the reaction session, bought at the closing
ask before the report, sold at the closing bid of the reaction session. Implied move = straddle ask / spot; reaction =
|parity spot reaction / spot - 1|. Signals use the name's earlier reports only (at least 4):
  ratio    implied / mean past reaction < 0.8, < 0.6
  hits     share of past reports whose reaction beat their own implied move >= 0.6
  last     the previous report's reaction beat its implied move
Book: one week = equal premium in each trade of the week, cash in weeks without one; Sharpe = weekly mean / sd * sqrt(52).
Halves 2020..2022 | 2023+; pass = Sharpe >= 3 in both. Tails per trade. Shortcut: today's names (survivorship).
  cd backend && deck-stack exec backend -- env PYTHONPATH=/app python -m engine.experiments.earnings_straddle_cheap
```
972 reports (57 names) with >= 4 earlier ones, 2021-01-19..2026-12-10; move > implied in 29%, median implied 0.114 vs move 0.069
signal                                sh1   n1    sh2   n2     sh    n     q10     q50     q90    mean    trim
all                                 -2.36  285  -2.35  687  -2.35  972  -0.649  -0.300  +0.523  -0.153  -0.238
implied/past < 0.8                   0.29   21  -0.57   50  -0.20   71  -0.599  -0.260  +0.783  -0.069  -0.149
implied/past < 0.6                  -0.78    3  -0.59   11  -0.62   14  -0.629  -0.302  +0.440  -0.215  -0.280
hits >= 0.6                         -0.61   16   0.09   15  -0.21   31  -0.621  -0.210  +0.874  -0.037  -0.122
last beat                           -2.47   90  -0.44  203  -1.09  293  -0.621  -0.308  +0.528  -0.120  -0.213
implied/past < 0.8 + hits >= 0.6    -0.18    6   0.22   13   0.08   19  -0.554  -0.179  +0.815  +0.025  -0.037
```
