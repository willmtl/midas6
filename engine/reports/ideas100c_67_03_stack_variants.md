# Ideas 67 and 3: put-sale rules inside the live stack (2026-12-26)

Scripts:
- `engine/experiments/ideas100c/stack_var.py` builds the stack. It uses the same machinery as ideas100b `n01_02_stack.py`, run via `_run_cached.py` with QUOTE=15:50 and THREADS=1. VAR is d12 or roll, and TH sets the threshold.
- `n_stack.py` swaps each stack into the main strategy, with the same swap as the baseline.

Both rules only touch the QQQ wheel inside the stack: the 0.20-delta put, about 7 DTE. Strikes are picked by delta, at 15:50 quotes.
Baseline is the rerun main at the main weights: 60.3 / 2.66 / -12.4.

## Stack alone

| stack | CAGR | Sharpe | IS CAGR | IS Sharpe | OOS CAGR | OOS Sharpe | Sharpe ex top 10 days |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| rerun base | 37.0% | 1.75 | 41.9% | 2.00 | 31.0% | 1.41 | 1.36 |
[… 37 lines elided …]
- **Robustness test:** gating at VIX / VIX3M > 1.00 adds 30 more cut sales. That drops the OOS stack from 31.2% to 19.2%, and the
  main strategy fails everywhere. The positive result depends on one threshold and six trades.

**Verdict:** not robust, so it is not adopted. It is not added to the positives list. If the overlays x0.5 lead goes live, the 1.05-gated 0.12-delta put
can be watched in paper trading, but the evidence is n = 6.

## Idea 3: same-strike roll-out instead of assignment

Rule: on the expiry session, a put that is in the money by less than 1% at 15:50 is bought back at the ask. The same strike is sold about 7 DTE
out at the bid, but only if that nets a credit.

- **Trades:** 7 unique rolls, 2 IS (2021) and 5 OOS, with credits of $2.0k to $11.9k. Each roll appears twice in the diagnostics because the wheel is run twice.
- **Stack alone:** IS 35.8% vs 41.9%, OOS 31.9% vs 31.0%.
- **Main:** 57.9 / 2.62 / -12.0 (IS 65.1 / 2.79, OOS 49.1 / 2.39). That is IS -5.4 / -0.13, OOS +1.0 / +0.10, ex-top-10
  -2.2 / -0.04. Fails.

**Verdict:** refuted. Two 2021 rolls change the wheel's later path (assignment timing), and that costs far more than the credits.
