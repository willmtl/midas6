# ttt_9_earnings_contagion

Item 9, earnings contagion in semiconductors. Reporters (major chipmakers): NVDA AMD INTC AVGO QCOM TXN MU TSM. EODHD
Earnings::History with a BeforeMarket/AfterMarket stamp; reaction window = BeforeMarket close(r-1) -> close(r), AfterMarket
close(r) -> close(r+1). Peer groups are fixed lists written before the test (current and acquired names, so delisted
peers count while they traded): EQUIP = equipment / materials suppliers, CHIPS = other chipmakers. Control = non-semi
large tech (sector-matched control). At each event a peer or control name counts only if it has a DB close on the
window start and is not within its own earnings window: own report in [a-1, b+6] (immediate, 5d) or [a-1, b+22] (21d).
Measures per event (equal-weight across group names, excess vs the EW PIT top-500 universe):
  immediate = window return; drift = close(b+1) -> close(b+1+h), h = 5 / 21 (entry the session after the reaction is known).
  Signed by the reporter's own excess reaction: >0 = moves with the reporter (contagion / continuation), <0 = reversal.
  Tested quantity = signed (peer - control). One observation per event, clustered by month (C.halves).
Subsets: all events and big reporter moves (|excess reaction| >= 5%). IS 2020-23, OOS 2024+, last full month Nov 2026.

Reporter events 220 ({'AMD': 28, 'INTC': 28, 'QCOM': 28, 'TXN': 28, 'AVGO': 27, 'MU': 27, 'NVDA': 27, 'TSM': 27}); big moves 103. Names with DB closes 57 of 79.

## Tests (signed peer minus control, % per event; >0 = moves with the reporter)

```
    item                                                   test   d_is   t_is  d_oos  t_oos  d_all  t_all   nA  nB      p      q   pass
0      9          all equip signed imm minus ctrl equip_imm_sig  0.404  2.399  1.623  4.865  0.924  5.038  220 NaN  0.000  0.000   True
1      9            all equip signed d5 minus ctrl equip_d5_sig  0.069  0.185 -0.723 -0.835 -0.269 -0.631  220 NaN  0.528  0.704  False
2      9          all equip signed d21 minus ctrl equip_d21_sig -0.735 -0.961 -1.534 -1.045 -1.071 -1.417  220 NaN  0.156  0.375  False
3      9          all chips signed imm minus ctrl chips_imm_sig  0.416  2.951  1.033  4.697  0.680  5.324  220 NaN  0.000  0.000   True
4      9            all chips signed d5 minus ctrl chips_d5_sig  0.343  1.497 -0.291 -0.464  0.072  0.244  220 NaN  0.808  0.914  False
5      9          all chips signed d21 minus ctrl chips_d21_sig -0.052 -0.101 -1.090 -1.224 -0.495 -1.029  220 NaN  0.303  0.552  False
6      9  big |rx|>=5 equip signed imm minus ctrl equip_imm_sig  0.600  2.122  2.035  4.519  1.329  4.733  103 NaN  0.000  0.000   True
7      9    big |rx|>=5 equip signed d5 minus ctrl equip_d5_sig -0.295 -0.441 -0.770 -0.901 -0.536 -0.991  103 NaN  0.322  0.552  False
8      9  big |rx|>=5 equip signed d21 minus ctrl equip_d21_sig -0.107 -0.089  0.517  0.329  0.200  0.204  103 NaN  0.838  0.914  False
9      9  big |rx|>=5 chips signed imm minus ctrl chips_imm_sig  0.527  2.381  1.430  3.940  0.986  4.480  103 NaN  0.000  0.000   True
10     9    big |rx|>=5 chips signed d5 minus ctrl chips_d5_sig  0.262  0.504 -0.212 -0.316  0.021  0.050  103 NaN  0.960  0.960  False
11     9  big |rx|>=5 chips signed d21 minus ctrl chips_d21_sig -0.129 -0.140 -0.862 -0.799 -0.502 -0.709  103 NaN  0.479  0.704  False
```

## Immediate co-movement (same window, excess vs EW; descriptive, not tradable)

```
  period  group  events  beta_on_reporter   corr  mean_names
0     IS  equip     128             0.153  0.423       9.195
1     IS  chips     128             0.132  0.459      14.773
2     IS   ctrl     128             0.052  0.362      15.898
3    OOS  equip      92             0.175  0.518       9.467
4    OOS  chips      92             0.116  0.452      16.630
5    OOS   ctrl      92            -0.003 -0.021      15.565
```

## Tails (signed peer minus control)

```
                     n  mean   med     p5   p25   p75    p95    win  top5_share  mean_ex_top1
group                                                                                        
equip_d5_sig IS    128 -0.18  0.04  -6.21 -2.30  1.76   5.52  51.56     -222.81         -0.26
equip_d5_sig OOS    92 -0.74 -0.97  -9.22 -3.04  1.56  10.26  44.57      -81.16         -0.94
equip_d21_sig IS   125 -0.56 -1.01 -11.68 -5.12  5.05  10.29  44.00     -121.73         -0.74
equip_d21_sig OOS   86 -1.10 -1.06 -22.93 -7.26  5.55  16.23  45.35     -106.93         -1.57
chips_d5_sig IS    128  0.19  0.29  -4.57 -1.75  2.13   4.81  53.12      151.44          0.14
chips_d5_sig OOS    92 -0.38 -0.72  -8.80 -3.40  2.29   7.47  43.48     -121.10         -0.53
chips_d21_sig IS   128 -0.16 -0.03 -10.63 -3.46  4.24   8.58  50.00     -282.01         -0.26
chips_d21_sig OOS   92 -0.65 -0.66 -12.63 -7.36  5.67  13.49  47.83     -113.29         -0.85
```

## Per-event long/short units (21 sessions)

- equip signed d21 minus ctrl IS: mean -0.56%, Sharpe/event -0.08, Omega 0.83, n 125
- equip signed d21 minus ctrl OOS: mean -1.10%, Sharpe/event -0.09, Omega 0.77, n 86
- chips signed d21 minus ctrl IS: mean -0.16%, Sharpe/event -0.03, Omega 0.93, n 128
- chips signed d21 minus ctrl OOS: mean -0.65%, Sharpe/event -0.07, Omega 0.84, n 92

## Largest equipment 21-session signed moves

```
        t          d     rx  equip_imm  equip_d21  ctrl_d21  equip_d21_sig
84     MU 2026-06-25  15.35       6.81     -29.86      9.25         -39.11
86     MU 2025-12-18   9.97       2.16      26.05    -12.61          38.66
31   AVGO 2025-12-12 -10.80      -4.01      24.47    -10.54         -35.02
85     MU 2026-03-19  -3.69       2.18      25.29      0.18         -25.11
83     MU 2026-10-01   2.55       1.37     -35.36    -10.32         -25.03
111  NVDA 2026-05-21  -2.14       1.22      18.94     -5.60         -24.54
193   TXN 2026-07-23  -2.58       0.18      -6.21     15.79          22.00
180   TSM 2022-10-13   1.67       1.36      22.63      1.69          20.94
```

