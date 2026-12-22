# ttt_52_dcal_substitution

Item 52 replay, double-calendar strike substitution (QQQ, 16:15 EOD chains 2020-2026). One double calendar per ~7-DTE
cycle as the live D leg (wheel_ideas_batch6.dcal_weeks): short 0.15-delta put and call in the expiry closest to 7 DTE (3-12),
long the same strikes in the expiry closest to 30 DTE (21-45, >= 7 days after the short), closed at the short expiry (short
at intrinsic, long at the 16:15 mid; natural fill = long bid). When a side's short strike is not quoted (bid > 0, ask >= bid)
in the long expiry, three policies:
  skip     no trade this cycle (what dcal_weeks does now);
  strike   move that side's short AND long leg to the nearest strike quoted in both expiries (identical strikes per side);
  expiry   keep the strikes, move both long legs to the other 21-45 DTE expiry closest to 30 DTE that quotes both (shared
           later expiry).
Per cycle: return on the total debit at mid and natural, $0.65 a contract a fill. Book effect at the live size (3% of equity
in debit a cycle): substitute - skip on the missing cycles (skip = 0), month-clustered, IS 2020-23 / OOS 2024+, BH.
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python -u -W ignore engine/experiments/ttt_52_dcal_substitution.py
shortcut: EOD 16:15 marks, no intraday management; cycles with no long quote at the short expiry are dropped (all policies).

cycles 363, short strike missing in the ~30-DTE long expiry 90 (24.8%; IS 26.3%, OOS 22.7%); strike substitute found 90, median move 0.31% of S; expiry substitute found 66, median shift -3 days

## Per-trade return on debit

| trades | n | q10 | q50 | q90 | win % | mean | mean ex top 5 | IS mean | OOS mean |
|---|---|---|---|---|---|---|---|---|---|
| exact strikes (normal cycles), mid | 272 | -0.189 | 0.041 | 0.250 | 58 | 0.042 | 0.027 | 0.035 | 0.051 |
| exact strikes, natural | 272 | -0.222 | 0.006 | 0.200 | 51 | -0.001 | -0.015 | -0.000 | -0.002 |
| strike substitute (missing cycles), mid | 90 | -0.152 | 0.034 | 0.214 | 60 | 0.016 | -0.003 | 0.022 | 0.007 |
| strike substitute, natural | 90 | -0.187 | -0.006 | 0.171 | 48 | -0.024 | -0.043 | -0.015 | -0.038 |
| expiry substitute (missing cycles), mid | 66 | -0.180 | 0.008 | 0.248 | 53 | -0.001 | -0.025 | 0.028 | -0.064 |
| expiry substitute, natural | 66 | -0.233 | -0.017 | 0.206 | 44 | -0.040 | -0.064 | -0.000 | -0.125 |

## Tests (missing cycles, month-clustered; BH)

```
                                              test     m_is    t_is    m_oos   t_oos      m_all    t_all  n_all       q  pass
  strike substitute - skip, book % (3% debit), mid  0.07147  0.9903 0.003839 0.05877     0.0447   0.8861     90  0.5365 False
    strike substitute trades, return on debit, mid  0.02382  0.9903  0.00128 0.05877     0.0149   0.8861     90  0.5365 False
  strike substitute - skip, book % (3% debit), nat -0.03759 -0.5257  -0.1309  -1.566   -0.07453   -1.374     90  0.4239 False
    strike substitute trades, return on debit, nat -0.01253 -0.5257 -0.04364  -1.566   -0.02484   -1.374     90  0.4239 False
exact trades (normal cycles), return on debit, mid  0.03821   1.738  0.05917   3.352    0.04719    3.226    272 0.01256 False
  expiry substitute - skip, book % (3% debit), mid   0.1201   1.795  -0.1082  -1.465    0.02976   0.5723     90  0.7089 False
    expiry substitute trades, return on debit, mid  0.05051   1.875 -0.07745  -1.567 -0.0006742 -0.02489     66  0.9801 False
  expiry substitute - skip, book % (3% debit), nat   0.0488  0.7727  -0.2235  -2.222   -0.05897    -1.02     90  0.5365 False
    expiry substitute trades, return on debit, nat  0.02084  0.8115  -0.1437  -2.223   -0.04498   -1.393     66  0.4239 False
exact trades (normal cycles), return on debit, nat 0.001346 0.06773 0.007941  0.4368   0.004172   0.3046    272  0.8452 False
```

Tails of strike substitute - skip, book % per missing cycle (mid):
```
        n    q10    q50    q90     win   mean  mean_ex_top5  top5_share
IS   55.0 -0.429  0.047  0.758  54.545  0.065         0.026      61.042
OOS  35.0 -0.627  0.109  0.521  68.571  0.022        -0.014     159.821
all  90.0 -0.455  0.102  0.641  60.000  0.048         0.000      99.179
```

**Verdict:** no test passes (same sign, |t|>2 both halves, q<0.10).

