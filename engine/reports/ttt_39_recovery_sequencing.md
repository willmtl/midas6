# ttt_39_recovery_sequencing

Item 39, recovery sequencing. Episode = first close with SPY at least 10% below its running high (DB closes, price only),
next episode only after SPY regains that high. For each SPDR sector ETF (XLC from 2018): sessions from the episode start
until it regains its own pre-episode high (max close before the start), unrecovered marked. Order consistency between
episodes (Spearman rank correlation of recovery order). Walk-forward: at each episode start, rank sectors by average
recovery rank in EARLIER episodes only, hold the 3 earliest recoverers for 63 sessions (entry next close) vs equal-weight
sectors. Rates/credit/breadth classification of episodes is not attempted (too few episodes to split).

Episodes: [datetime.date(2018, 2, 8), datetime.date(2018, 12, 14), datetime.date(2020, 2, 27), datetime.date(2022, 2, 22), datetime.date(2025, 3, 13), datetime.date(2026, 11, 20)]

## Sessions to regain the pre-episode high (NaN = not yet)

```
      2018-02-08  2018-12-14  2020-02-27  2022-02-22  2025-03-13  2026-11-20
XLB        613.0         399          98          40         208         NaN
XLC          NaN         153          93         573          70         NaN
XLE         67.0         778         477           4         204         NaN
XLF        437.0         223         217         502          73         NaN
XLI        156.0         151         178         330          45         NaN
XLK         11.0          74          71         330          63         NaN
XLP        298.0          84         116          31         104         4.0
XLRE       101.0          31         277        1077         311         NaN
XLU        179.0          45         363           9          45         NaN
XLV        132.0         219          96          32         176         NaN
XLY         81.0          75          70         681         126         NaN
```

Spearman correlation of recovery order between consecutive episodes: [0.3, 0.1, -0.43, 0.11, 0.0]

## Walk-forward 63-session allocation

```
        start          pick   top3     ew  diff
0  2018-12-14   XLK,XLE,XLY  13.94  10.49  3.45
1  2020-02-27  XLK,XLRE,XLY   4.69   0.71  3.98
2  2022-02-22  XLK,XLY,XLRE  -9.72  -1.12 -8.60
3  2025-03-13   XLK,XLY,XLU   7.97   3.84  4.12
```

Mean difference 0.74 pt over 4 episodes; leave-one-out means: [np.float64(-0.17), np.float64(-0.34), np.float64(3.85), np.float64(-0.39)]

