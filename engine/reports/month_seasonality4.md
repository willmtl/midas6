```text

==============================================================================================================
1. Execution timing and 5 bp per switch, Feb/Jun/Sep-below rule
==============================================================================================================
-- ^GSPC OOS 1990+
buy&hold (close)                             CAGR=+8.80% maxDD=-52.6% inMkt=100% switches/yr=0.0
rule, signal=close, 0 bp                     CAGR=+11.76% maxDD=-33.2% inMkt=94% switches/yr=1.4 excess=+2.97pts
rule, signal=close, 5 bp/switch              CAGR=+11.68% maxDD=-33.5% inMkt=94% switches/yr=1.4 excess=+2.89pts
rule, signal=close, 25 bp/switch             CAGR=+11.37% maxDD=-34.4% inMkt=94% switches/yr=1.4 excess=+2.58pts
buy&hold (prev)                              CAGR=+8.80% maxDD=-52.6% inMkt=100% switches/yr=0.0
rule, signal=prev, 0 bp                      CAGR=+11.79% maxDD=-33.2% inMkt=95% switches/yr=1.3 excess=+2.99pts
rule, signal=prev, 5 bp/switch               CAGR=+11.72% maxDD=-33.5% inMkt=95% switches/yr=1.3 excess=+2.92pts
rule, signal=prev, 25 bp/switch              CAGR=+11.43% maxDD=-34.4% inMkt=95% switches/yr=1.3 excess=+2.63pts
-- SPY TR 1993+
buy&hold (close)                             CAGR=+10.67% maxDD=-50.8% inMkt=100% switches/yr=0.0
rule, signal=close, 0 bp                     CAGR=+13.52% maxDD=-31.5% inMkt=94% switches/yr=1.4 excess=+2.85pts
rule, signal=close, 5 bp/switch              CAGR=+13.44% maxDD=-31.7% inMkt=94% switches/yr=1.4 excess=+2.77pts
rule, signal=close, 25 bp/switch             CAGR=+13.13% maxDD=-32.7% inMkt=94% switches/yr=1.4 excess=+2.46pts
buy&hold (prev)                              CAGR=+10.67% maxDD=-50.8% inMkt=100% switches/yr=0.0
rule, signal=prev, 0 bp                      CAGR=+13.75% maxDD=-31.5% inMkt=94% switches/yr=1.3 excess=+3.08pts
rule, signal=prev, 5 bp/switch               CAGR=+13.67% maxDD=-31.7% inMkt=94% switches/yr=1.3 excess=+3.00pts
rule, signal=prev, 25 bp/switch              CAGR=+13.37% maxDD=-32.7% inMkt=94% switches/yr=1.3 excess=+2.70pts
buy&hold (open)                              CAGR=+10.80% maxDD=-51.3% inMkt=100% switches/yr=0.0
rule, signal=open, 0 bp                      CAGR=+13.54% maxDD=-29.7% inMkt=94% switches/yr=1.4 excess=+2.74pts
rule, signal=open, 5 bp/switch               CAGR=+13.46% maxDD=-29.9% inMkt=94% switches/yr=1.4 excess=+2.67pts
rule, signal=open, 25 bp/switch              CAGR=+13.15% maxDD=-30.9% inMkt=94% switches/yr=1.4 excess=+2.35pts

==============================================================================================================
2. MA length robustness (signal=close, 5 bp)
==============================================================================================================
MA  6m: IS +1.93pts DD -38% vs -46% | OOS +2.10pts DD -40% vs -53% | SPY +2.42pts DD -37% vs -51%
MA  8m: IS +1.61pts DD -38% vs -46% | OOS +2.80pts DD -33% vs -53% | SPY +3.03pts DD -32% vs -51%
MA  9m: IS +1.55pts DD -38% vs -46% | OOS +2.89pts DD -33% vs -53% | SPY +3.17pts DD -32% vs -51%
MA 10m: IS +1.64pts DD -38% vs -46% | OOS +2.89pts DD -33% vs -53% | SPY +2.77pts DD -32% vs -51%
MA 11m: IS +1.49pts DD -38% vs -46% | OOS +2.72pts DD -33% vs -53% | SPY +2.72pts DD -32% vs -51%
MA 12m: IS +1.27pts DD -38% vs -46% | OOS +2.76pts DD -33% vs -53% | SPY +2.73pts DD -32% vs -51%
MA 14m: IS +1.29pts DD -38% vs -46% | OOS +2.85pts DD -33% vs -53% | SPY +3.19pts DD -32% vs -51%

==============================================================================================================
3. All 220 three-month sets, 'skip the set when below MA': is the IS pick persistent?
==============================================================================================================
rank correlation IS vs OOS excess across 220 sets: +0.54
OOS excess: median set -0.27pts, share of sets > 0: 42%
Feb/Jun/Sep: IS rank 5/220 (+1.64pts), OOS rank 1/220 (+2.89pts)
IS top-10 sets: mean OOS excess +1.27pts, OOS ranks [1, 3, 11, 16, 20, 22, 34, 51, 76, 95]
IS top 10 -> OOS: 2/5/9 +1.23  5/6/9 +1.36  5/9/11 -0.02  5/8/9 +0.64  2/6/9 +2.89  5/7/9 +0.22  2/5/6 +0.93  2/9/11 +1.51  2/8/9 +2.18  2/7/9 +1.76
IS bottom-10 sets: mean OOS excess -1.44pts
per-month membership effect OOS (mean excess of sets containing month m minus not):
  1:+0.11  2:+0.94  3:-0.02  4:-1.42  5:-0.72  6:+1.05  7:-0.16  8:+0.28  9:+1.40  10:-0.86  11:-0.42  12:-0.18

==============================================================================================================
4. Other markets (never used to pick the months), signal=close, 5 bp, own 10m MA
==============================================================================================================
^IXIC   1971+ B&H +10.27%/-75% | rule +12.78%/-59% excess +2.51 | trend filter +10.44%/-44% | skipped n=41 down=63% mean=-2.36%
^DJI    1992+ B&H +8.37%/-49% | rule +10.35%/-30% excess +1.98 | trend filter +6.74%/-28% | skipped n=24 down=62% mean=-2.31%
QQQ     2000+ B&H +8.40%/-81% | rule +12.89%/-60% excess +4.49 | trend filter +9.34%/-36% | skipped n=23 down=65% mean=-4.04%
IWM     2001+ B&H +8.39%/-52% | rule +9.57%/-45% excess +1.18 | trend filter +6.07%/-29% | skipped n=21 down=48% mean=-1.01%
EFA     2002+ B&H +7.25%/-57% | rule +9.55%/-40% excess +2.30 | trend filter +7.84%/-27% | skipped n=22 down=64% mean=-2.12%
EWJ     1997+ B&H +3.69%/-58% | rule +4.82%/-48% excess +1.13 | trend filter +4.58%/-29% | skipped n=36 down=47% mean=-0.69%
EWG     1997+ B&H +5.89%/-64% | rule +9.45%/-48% excess +3.56 | trend filter +4.84%/-42% | skipped n=30 down=63% mean=-2.80%
^FTSE   1984+ B&H +5.39%/-49% | rule +7.07%/-33% excess +1.68 | trend filter +4.63%/-32% | skipped n=40 down=55% mean=-1.37%
^N225   1965+ B&H +6.39%/-81% | rule +7.63%/-62% excess +1.24 | trend filter +7.41%/-37% | skipped n=67 down=52% mean=-0.66%
^GDAXI  1988+ B&H +8.19%/-68% | rule +12.44%/-33% excess +4.25 | trend filter +8.67%/-30% | skipped n=31 down=71% mean=-4.21%

==============================================================================================================
5. Every flagged month, SPY TR 1993+ (signal=close): the months the rule sat in T-bills
==============================================================================================================
1994-06 -2.3%  1998-09 +6.4%  2001-02 -9.5%  2001-06 -2.4%  2001-09 -8.2%  2002-02 -1.8%  2002-06 -7.4%  2002-09 -10.5%  2003-02 -1.3%  2004-09 +1.0%  2008-02 -2.6%  2008-06 -8.4%  2008-09 -9.4%  2009-02 -10.7%  2009-06 -0.1%  2010-09 +9.0%  2011-09 -6.9%  2015-09 -2.6%  2016-02 -0.1%  2019-02 +3.2%  2019-06 +7.0%  2022-06 -8.2%  2022-09 -9.2%
n=23 down=78% mean=-3.27% median=-2.55% best=+9.0% worst=-10.7%
```
