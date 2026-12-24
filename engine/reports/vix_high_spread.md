# VIX>30 midday 0DTE spread lead: robustness check (2026-12-24)

Script `engine/experiments/vix_high_spread.py` (reads the `intraday_short_cond_{tk}.pkl` trades; no new data). Raw: `vix_high_spread.txt`.
Lead from `short_option_followups.md`: 0DTE put spread / trend spread sold 12:30 after a prior VIX close > 30, held to the close.
P&L in % of max risk; settle = held to the 16:00 close, exe = closed at the 15:55 bid/ask.

## Verdict: not confirmed. Fragile cut, few independent episodes. Watch-list only, no capital.
- **Threshold sensitivity.** The gain only shows up at exactly 30. SPY put spread settle: VIX 25-30 -0.7 (n 137), >28 +3.9 (t 2.6),
  >30 +5.8 (t 5.2). SPXW put spread >28 +1.4 (t 0.6); QQQ trend spread >28 +0.5. A real "rich premium in fear" effect
  should rise smoothly with VIX, but the 25-30 bucket is negative.
- **Few episodes.** SPY VIX>30 days: 2020 47, 2021 3, 2022 27, 2024 1, 2025 12, 2026 3. In practice that is March-April 2020 plus 2022.
  Month-clustered t: 2.3-3.6 (SPY), 2.0-3.1 (SPXW), versus day t 3-5.
- **Out-of-sample thin.** 16 days for SPY/SPXW in 2024+ (put spread settle +2.6, exe -0.8); QQQ 2.
- **Same days, not 3 tests.** SPY, QQQ and SPXW share the VIX>30 days, so the cross-ticker agreement is one signal counted three times.
- **Structure-dependent.** SPXW: trend spread +7.1 (t 5.4) but put spread +3.3 (t 1.6). SPY 14:00 iron fly on its one 2024 VIX>30 day: -100.
- Tails are mild: SPY put spread worst -57, mean without the 5 best days +5.4. So it isn't driven by a few big days. It is driven by a single regime.

Next: log live 12:30 SPXW put spread / trend spread quotes on VIX>25 days (paper only), re-judge once 2024+ reaches ~50 days.
