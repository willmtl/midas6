# Sharpe-3 round 46: variance-swap-replicated variance risk premium as a size gate (2026-12-24) — refuted

Script `backend/sharpe3_round46.py` (backlog 5). No ThetaData fetch needed: model-free 30d QQQ implied variance (CBOE VIX method, r = 0) from the
cached 15:50 chains `engine/.cache/chain_1550/QQQ/days` (1,753 days 2020-2026; every day has expirations out to 42-53 DTE). Replicated vol median
24.1%, correlation with VXN 0.987, median gap +0.27 vol points, so the "true replication" adds almost nothing over round 39's VXN proxy.
Gate as round 39: halve (or x1.5) the turbulence-gated four-signal portfolio when the prior day's premium is in its trailing 252d (min 126) decile; + .5 EY.

| premium decile | days IS / OOS | p4 inside IS / OOS | mix IS | mix OOS | no-10-best |
|---|---|---|---|---|---|
| reference (no gate) | | | 3.22 | 2.88 | 2.47 |
| swap - realized bottom x.5 | 70 / 137 | 2.41 / 3.04 | 3.19 | 2.80 | 2.37 |
| swap - realized bottom x1.5 | | | 3.23 | 2.86 | 2.45 |
| swap - realized top x.5 | 60 / 130 | 4.26 / 2.19 | 3.17 | 3.00 | 2.59 |
| swap - realized top x1.5 | | | 3.19 | 2.67 | 2.24 |
| swap - GARCH bottom x.5 | 92 / 139 | 2.91 / 3.06 | 3.14 | 2.79 | 2.36 |
| swap - GARCH bottom x1.5 (best IS) | | | 3.26 | 2.91 | 2.50 |
| swap - GARCH top x.5 | 85 / 100 | 4.41 / 5.52 | 3.11 | 2.64 | 2.23 |
| swap - GARCH top x1.5 | | | 3.20 | 3.00 | 2.59 |

Verdict: refuted. The IS pick (GARCH bottom x1.5) reads OOS 2.91 / no-10-best 2.50, a tie with the reference; the swap - realized decile flips
sign between IS and OOS, as the VXN proxy did. Backlog 5 closed.
