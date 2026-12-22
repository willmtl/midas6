# ttt_53_intrinsic_marks

Item 53, option valuation during quote outages: how much do intrinsic-only marks understate the risk of the wheel's short put
book vs executable quotes (QQQ, SPY replication; 16:15 EOD chains). Put leg as live: weekly cycle, the ~0.20-delta put in the
expiry closest to 7 DTE (spread <= 10% mid + 0.05), sold at the bid (fee 0.65), held to expiry, 1x strike notional, no
compounding. Daily book P&L under three marks of the open short put: ask (executable buy-back), mid, intrinsic max(K-S, 0)
(what a mark falls back to when the quote is missing). All three end at intrinsic on expiry, so total P&L is identical;
only the path differs: daily vol, 1% VaR / ES, worst day, MaxDD, Sharpe, Omega. Tests: the hidden liability (ask - intrinsic)
/ K on held days, all days and days with a >= 2% drop; and how often the executable quote is missing (one-sided / no row).
Week-clustered t, IS 2020-23 / OOS 2024+, BH across the item.
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python -u -W ignore engine/experiments/ttt_53_intrinsic_marks.py
shortcut: missing executable quotes fall back to the mid, then intrinsic (counted); cash earns 0; 16:15 quotes are wider than
  the 15:50 tradable quote, so the ask mark slightly overstates the buy-back cost.

QQQ: cycles 363, held sessions 1748, executable quote missing on 1.54% (27) of held sessions; hidden liability (ask - intrinsic)/K median 0.194% (q90 0.690%)
SPY: cycles 363, held sessions 1747, executable quote missing on 0.52% (9) of held sessions; hidden liability (ask - intrinsic)/K median 0.147% (q90 0.493%)

## Daily book risk by mark (1x strike notional, sum over open puts per session)

| book / mark | sessions | ann vol % | 1% VaR % | 1% ES % | worst day % | MaxDD % | Sharpe | Omega | zero-P&L days % |
|---|---|---|---|---|---|---|---|---|---|
| QQQ ask (executable) IS | 1006 | 10.88 | -2.072 | -3.880 | -8.79 | -17.02 | 0.50 | 1.16 | 0 |
| QQQ ask (executable) OOS | 743 | 9.04 | -1.956 | -3.403 | -5.56 | -9.94 | 0.34 | 1.10 | 0 |
| QQQ mid IS | 1006 | 10.39 | -2.257 | -3.730 | -8.26 | -16.44 | 0.52 | 1.17 | 0 |
| QQQ mid OOS | 743 | 8.82 | -1.837 | -3.309 | -5.55 | -9.82 | 0.35 | 1.10 | 0 |
| QQQ intrinsic only IS | 1006 | 11.36 | -2.443 | -4.065 | -8.95 | -16.50 | 0.48 | 1.21 | 71 |
| QQQ intrinsic only OOS | 743 | 8.52 | -1.997 | -3.367 | -5.03 | -9.55 | 0.35 | 1.13 | 70 |
| SPY ask (executable) IS | 1006 | 9.56 | -2.066 | -3.585 | -8.17 | -17.50 | 0.05 | 1.02 | 0 |
| SPY ask (executable) OOS | 742 | 6.07 | -1.370 | -2.231 | -5.33 | -10.60 | 0.65 | 1.20 | 0 |
| SPY mid IS | 1006 | 9.38 | -2.059 | -3.538 | -7.93 | -17.23 | 0.05 | 1.02 | 0 |
| SPY mid OOS | 742 | 6.01 | -1.360 | -2.197 | -5.31 | -10.59 | 0.66 | 1.20 | 0 |
| SPY intrinsic only IS | 1006 | 9.87 | -2.100 | -3.595 | -9.41 | -17.52 | 0.05 | 1.02 | 70 |
| SPY intrinsic only OOS | 742 | 6.02 | -1.425 | -2.341 | -5.77 | -10.30 | 0.65 | 1.29 | 71 |

## Tests (week-clustered; BH across all rows)

```
                                                     test   m_is  t_is  m_oos  t_oos  m_all  t_all  n_all  q  pass
           QQQ hidden liability (ask-intr)/K %, held days 0.3065 18.12 0.2523  19.02 0.2834  25.06   1748  0  True
QQQ hidden liability (ask-intr)/K %, days with >= 2% drop 0.7223 14.08 0.6619  10.44 0.7014  17.53    136  0  True
                    QQQ mid-intrinsic gap /K %, held days 0.2956 19.12 0.2406  18.77 0.2722  25.91   1748  0  True
           SPY hidden liability (ask-intr)/K %, held days 0.2415 14.79 0.1724  20.63 0.2121  20.84   1747  0  True
SPY hidden liability (ask-intr)/K %, days with >= 2% drop 0.6678 8.093 0.4502  5.307 0.6056  9.362     71  0  True
                    SPY mid-intrinsic gap /K %, held days 0.2368 15.02 0.1695  20.61 0.2081  21.14   1747  0  True
```

**Verdict:** intrinsic-only marks book the whole premium on the sale day and show zero P&L on ~70% of held days, but they do not systematically understate the curve's risk: vol, 1% VaR/ES and MaxDD stay within about +-10% of the ask-marked curve (often larger, since gains and losses become lumpy); Omega is overstated by 0.03-0.09. What they do hide is the open liability: (ask - intrinsic) is 0.17-0.31% of strike notional on an average held day and 0.45-0.72% on >= 2% drop days (every row passes), so any cap/collateral or stress check on intrinsic marks under-reads the obligation most when it matters. Executable quotes on the wheel's liquid picks are missing on 0.5-1.5% of held days. Use mid or ask marks for risk.

