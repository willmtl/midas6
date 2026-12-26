# 100-ideas leads as unlevered overlays in the main strategy (2026-12-26)

User: "we like to distribute capital at the right moment like when qqq is low volatility and not profitable to sell put,
instead of just adding leverage (margin)". Script: `engine/experiments/ideas100/mix_new.py`; output: `ideas100_mix_new.txt`.

## Method
- Each lead is an overlay in mix_sweep's main strategy (max CAGR, IS Sharpe >= 3.1: 67.3 / 2.97 / -12.5, OOS 55.3 / 2.80).
  It takes weight x its activity from the stack, so there is no margin.
- Leads:
  - crypto rotation (idea 87): BTC/ETH by 14-day ratio, while BTC > 50-day;
  - SMH 0.20-delta weekly put (6), while SMH > 200-day;
  - CALM while the egg price 3m change > +20% (84);
  - ITB while the lumber PPI 3m change < 0 (28 inverted).
- Each lead runs under three triggers:
  - none;
  - "QQQ put cheap": this Friday's 0.20-delta 5-9 day QQQ put premium is below its trailing 52-week median (on 50% of days);
  - "QQQ calm": QQQ 20-day realized vol is below its trailing 252-day median (on 49% of days).
- Weights are refit on IS 2020-23 with the same objective, starting from the main weights plus zeros.

## Verdict
**No lead improves the main strategy enough to adopt; the low-volatility triggers make them worse, not better.**
- **Capital is the binding constraint.** The main strategy's overlays already use up to 98% of equity. A new overlay only
  enters by pushing that above 100%, which means some margin in OOS. The fit gives the new leads 0-12%.
- **Crypto rotation is redundant.** The main strategy already holds three BTC sleeves. The fit gives the rotation 2%:
  69.2 / 2.97, OOS Sharpe 2.79 vs 2.80.
- **The SMH put gets 0% under every trigger.** Its premium is too small for the capital it ties up once the stack's own
  puts are in.
- **CALM eggs is the only lift, with no trigger.** At 12% weight: 68.2 / 3.00 / -11.2, OOS 56.6 / 2.87 vs 55.3 / 2.80,
  drop top 10 days 2.74 vs 2.71. But the peak use is 116% of equity (2024-25 episodes) and it rests on n = 6 episodes.
  Paper-trade only.
- **"QQQ put cheap" and "QQQ calm" triggers: no gain.**
  - Every lead gets about 0 weight under "QQQ put cheap" (all four: 67.5 / 2.97).
  - Under "QQQ calm", all four together: 69.4 / 2.95, OOS 2.76.
  - Low QQQ premium weeks are the trend-up weeks, when the stack itself does well. Moving capital out of it then costs more
    than the leads add.
- **All four with no trigger:** 70.7 / 2.95, OOS 2.73. Higher CAGR, lower Sharpe, more drawdown (-13.7).
