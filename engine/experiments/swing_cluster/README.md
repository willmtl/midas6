# Swing research scripts, 2026-12-22 (high-vol names, washout clusters, sectors)

Results: `docs/swing_research.md` and `engine/RESEARCH_LOG.md` (2026-12-22 entries). Yahoo prices (yfinance), today's index lists (survivor bias).
Run from this folder with `backend/swing_scanner.py` on the path (`scan()`); scripts write pickles next to themselves.

| script | what |
|---|---|
| hivol*.py | swing playbook on ~85 high-volatility names; filters (close near high, depth, cluster) |
| dec.py | December 2026 breadth and live signals |
| clus.py -> clus_a..d.py | all BUY signals on ~500 names + breadth; cluster win rates; target / hold grid; robustness |
| clus_cap.py | same rule on S&P 400 / 600 (sp400.txt, sp600.txt) |
| clus_sharpe.py, clus_mix.py | portfolio sims: cash at 0, then QQQ / SPY base (never in cash) |
| clus_book.py | daily cluster stream -> engine/reports/cluster_sleeve.csv (used by engine/experiments/wheel_cluster.py) |
| alone_up.py | stocks rising alone vs with the crowd |
| sect.py, sect2.py | sector capture, sector washouts / rallies, rotation (sectors.csv = GICS from Wikipedia) |
| style.py | value / defensive / managed-futures ETFs standalone |
