```text

==============================================================================================================
1. Stack return in flagged months vs the rest
==============================================================================================================
QQQ signal: flagged months 2022-02 stack +5.3% / QQQ -4.5%  2022-06 stack -0.9% / QQQ -8.9%  2022-09 stack +5.7% / QQQ -10.5%
  stack: flagged n=3 mean=+3.40% | other months mean=+3.21% median=+1.78% down=25%
SPY signal: flagged months 2022-06 stack -0.9% / SPY -8.2%  2022-09 stack +5.7% / SPY -9.2%
  stack: flagged n=2 mean=+2.43% | other months mean=+3.24% median=+1.95% down=25%

==============================================================================================================
2. Gate the stack in flagged months (0.1% cost per switch)
==============================================================================================================
stack alone                            CAGR=+44.90% sharpe=2.36 maxDD=-11.0% worst month=-5.1%
QQQ flag: T-bills                      CAGR=+42.76% sharpe=2.30 maxDD=-11.0% worst month=-5.1%
QQQ flag: half stack, half T-bills     CAGR=+43.85% sharpe=2.34 maxDD=-11.0% worst month=-5.1%
SPY flag: T-bills                      CAGR=+43.90% sharpe=2.35 maxDD=-11.0% worst month=-5.1%
SPY flag: half stack, half T-bills     CAGR=+44.41% sharpe=2.36 maxDD=-11.0% worst month=-5.1%

==============================================================================================================
3. Rule as a sleeve beside the stack, monthly rebalance (sleeve = SPY or QQQ, T-bills when flagged)
==============================================================================================================
-- SPY: daily corr with stack, B&H +0.42, rule +0.41
SPY B&H alone                          CAGR=+15.10% sharpe=0.80 maxDD=-28.3% worst month=-16.1%
SPY rule alone                         CAGR=+18.28% sharpe=0.95 maxDD=-28.3% worst month=-16.1%
stack 80% + SPY B&H 20%                CAGR=+38.82% sharpe=2.24 maxDD=-9.2% worst month=-4.9%
stack 80% + SPY rule 20%               CAGR=+39.57% sharpe=2.29 maxDD=-9.2% worst month=-4.9%
stack 60% + SPY B&H 40%                CAGR=+32.79% sharpe=1.96 maxDD=-10.7% worst month=-4.6%
stack 60% + SPY rule 40%               CAGR=+34.23% sharpe=2.06 maxDD=-10.7% worst month=-4.6%
stack 80% + T-bills 20%                CAGR=+35.62% sharpe=2.41 maxDD=-8.8% worst month=-4.0%
-- QQQ: daily corr with stack, B&H +0.43, rule +0.43
QQQ B&H alone                          CAGR=+19.01% sharpe=0.82 maxDD=-35.1% worst month=-13.6%
QQQ rule alone                         CAGR=+23.50% sharpe=0.99 maxDD=-25.4% worst month=-13.6%
stack 80% + QQQ B&H 20%                CAGR=+39.93% sharpe=2.20 maxDD=-9.5% worst month=-4.9%
stack 80% + QQQ rule 20%               CAGR=+40.93% sharpe=2.26 maxDD=-9.5% worst month=-4.9%
stack 60% + QQQ B&H 40%                CAGR=+34.82% sharpe=1.87 maxDD=-10.7% worst month=-4.8%
stack 60% + QQQ rule 40%               CAGR=+36.78% sharpe=1.98 maxDD=-10.7% worst month=-4.8%
stack 80% + T-bills 20%                CAGR=+35.62% sharpe=2.41 maxDD=-8.8% worst month=-4.0%
```
