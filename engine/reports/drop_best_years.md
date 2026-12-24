# drop_best_years: the RIP Backtest "delete the two best years" check on our stack (video w-bPC7_LuQw)

Video (RIP Backtest channel, with Quantpedia): three profitable 15-year strategies (Nasdaq ORB, wide-trail trend, Fed-day fade)
keep 1-5% of their profit after deleting their two best years and lose after deleting three; a steady edge puts about 2/3 of
its profit in its best two years (2,000 trade reshuffles), these put >95%.

Applied to the wheel + flagship blend at 1.5x (yearly returns logged in RESEARCH_LOG, "wheel 45/mix 10/flag 15/GLD 15/MF 15"
section: 2020 +177%, 2021 +30, 2022 +41, 2023 +54, 2024 +40, 2025 +83, 2026 +70):
- Best two years (2020, 2025) = 46% of log growth, below the ~2/3 a steady edge shows.
- CAGR 65.5% all years, 46.4% without the best two, 41.0% without the best three; every year positive.

Verdict: the stack passes. Caveats: yearly returns are from that blend's backtest at 1.5x, not the current live mix; only
7 years; the stack's period-level luck (assignment periods, lucky.py) is a separate, known issue in RESEARCH_LOG.
