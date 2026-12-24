# Sharpe-3 round 45: credible buyback (share-count shrinker book) as a sleeve (2026-12-24) — refuted

Script `backend/sharpe3_round45.py` (execs `backend/buyback_book_perfect.py`, inputs in `backend/_bb/` copied from the project folder).
Backlog 33 (credible buyback = companies that actually retire shares): best cell of the shrinker book (shares shrink < -2%, low-vol half,
large third, inverse-vol weight), monthly, scaled to 10% IS vol, added to the turbulence-gated four-signal portfolio + .5 earnings yield.
Sharpe on monthly returns x sqrt(12) (reference on this measure: IS 3.36 / OOS 3.07 / without 3 best months 3.21; daily OOS is 2.88).

| sleeve | alone IS | alone OOS | corr | w | mix IS | mix OOS | without 3 best months |
|---|---|---|---|---|---|---|---|
| shrinker book (IS pick) | 0.94 | 1.11 | 0.43 | 0.1 | 3.34 | 3.06 | 3.18 |
| shrinker book | | | | 0.5 | 3.18 | 2.98 | 3.03 |
| shrinker book minus SPY | 0.96 | -0.67 | -0.20 | 0.3 | 3.68 | 2.91 | 2.90 |
| shrinker book minus SPY (IS pick) | | | | 1.0 | 4.06 | 1.99 | 1.74 |

Verdict: refuted. The raw book is mostly beta (corr 0.43) and lowers the mix at every weight; minus SPY it wins IS (4.06) and loses OOS
(alone -0.67), the classic IS-fit trap. Item 33's 8-K join adds nothing the share-count rule does not already capture.
