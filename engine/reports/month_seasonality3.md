```text

==============================================================================================================
1. Calendar month x trend (10-month MA): P(down) / P(<-5%) / mean of that month, IS | OOS
==============================================================================================================
                 above MA IS           above MA OOS            below MA IS           below MA OOS
  Jan  n= 29  38%  10% +1.19  n= 26  35%   8% +0.79  n= 11  45%  18% +2.26  n= 10  50%  30% +0.20
  Feb  n= 29  41%   0% +0.30  n= 29  34%   3% +0.88  n= 11  73%   9% -1.18  n=  8  75%  25% -3.01
  Mar  n= 26  31%   4% +1.31  n= 28  39%   7% +0.87  n= 14  43%   0% +0.67  n=  9  33%  22% +0.68
  Apr  n= 24  33%   4% +1.61  n= 28  29%   7% +0.49  n= 16  31%   6% +0.99  n=  9  22%   0% +5.64
  May  n= 27  44%  11% +0.22  n= 28  29%  11% +0.69  n= 13  62%  23% -1.45  n=  9  11%   0% +3.01
  Jun  n= 29  45%   7% +0.64  n= 29  31%   0% +1.09  n= 11  64%  18% -0.73  n=  8  75%  50% -3.49
  Jul  n= 28  36%   7% +1.65  n= 31  35%   0% +1.40  n= 12  58%  17% +0.04  n=  6  50%  17% +1.53
  Aug  n= 27  44%   4% +0.67  n= 31  45%  16% -0.32  n= 13  46%  31% +0.19  n=  6  33%  17% -0.83
  Sep  n= 30  53%   7% +0.08  n= 27  44%   4% +0.38  n= 10  70%  30% -2.42  n= 10  70%  60% -3.66
  Oct  n= 25  56%  12% -1.20  n= 26  42%   4% +0.64  n= 15  27%   0% +3.03  n= 11  27%   9% +3.19
  Nov  n= 24  33%   0% +2.61  n= 28  25%   0% +1.99  n= 16  38%  19% +0.04  n=  9  33%  22% +2.14
  Dec  n= 28  21%   0% +1.64  n= 27  30%   7% +1.25  n= 12  42%   0% +1.41  n=  9  22%  11% +1.20
  ALL  n=326  40%   6% +0.88  n=338  35%   6% +0.84  n=154  48%  14% +0.34  n=104  41%  22% +0.64
cell = n, P(down), P(<-5%), mean %. Question: is Sep-below worse than ALL-below (else it is just the trend filter)?

==============================================================================================================
2. Rank of each month among below-MA months, both halves (is Sep an outlier or noise?)
==============================================================================================================
IS: Feb 73%(11)  Sep 70%(10)  Jun 64%(11)  May 62%(13)  Jul 58%(12)  Aug 46%(13)  Jan 45%(11)  Mar 43%(14)  Dec 42%(12)  Nov 38%(16)  Apr 31%(16)  Oct 27%(15)
OOS: Feb 75%(8)  Jun 75%(8)  Sep 70%(10)  Jan 50%(10)  Jul 50%(6)  Mar 33%(9)  Nov 33%(9)  Aug 33%(6)  Oct 27%(11)  Apr 22%(9)  Dec 22%(9)  May 11%(9)

==============================================================================================================
3. Strategies with T-bill cash (skip = hold T-bills that month)
==============================================================================================================
-- ^GSPC price IS 1960-89
buy&hold                           CAGR=+6.11% maxDD=-46.2% inMkt=100% worst5 avg=-12.9% skipped-month mean=+0.00%
skip Sep                           CAGR=+7.63% maxDD=-40.8% inMkt=92% worst5 avg=-12.3% skipped-month mean=-0.81%
skip Sep only if below 10m MA      CAGR=+6.97% maxDD=-40.8% inMkt=98% worst5 avg=-12.3% skipped-month mean=-2.27%
skip every month below 10m MA      CAGR=+7.62% maxDD=-24.2% inMkt=65% worst5 avg=-11.3% skipped-month mean=+0.37%
skip May-Oct if below MA           CAGR=+7.72% maxDD=-30.2% inMkt=83% worst5 avg=-12.3% skipped-month mean=-0.02%
skip Sep, and below MA             CAGR=+8.28% maxDD=-22.3% inMkt=59% worst5 avg=-11.0% skipped-month mean=+0.28%
skip Feb/Jun/Sep if below MA       CAGR=+7.90% maxDD=-38.2% inMkt=92% worst5 avg=-12.3% skipped-month mean=-1.19%
below MA, but hold Apr/Oct/Nov     CAGR=+8.53% maxDD=-30.6% inMkt=75% worst5 avg=-12.3% skipped-month mean=-0.04%
   Feb/Jun/Sep-below rule minus buy&hold by decade, pts: 1960s +36.7  1970s +22.2  1980s +41.9
-- ^GSPC price OOS 1990+
buy&hold                           CAGR=+8.80% maxDD=-52.6% inMkt=100% worst5 avg=-13.2% skipped-month mean=+0.00%
skip Sep                           CAGR=+9.96% maxDD=-48.8% inMkt=92% worst5 avg=-12.9% skipped-month mean=-0.71%
skip Sep only if below 10m MA      CAGR=+10.03% maxDD=-47.7% inMkt=98% worst5 avg=-12.9% skipped-month mean=-3.66%
skip every month below 10m MA      CAGR=+8.07% maxDD=-22.0% inMkt=76% worst5 avg=-10.1% skipped-month mean=+0.64%
skip May-Oct if below MA           CAGR=+9.34% maxDD=-31.6% inMkt=89% worst5 avg=-11.3% skipped-month mean=+0.04%
skip Sep, and below MA             CAGR=+8.00% maxDD=-22.0% inMkt=70% worst5 avg=-10.1% skipped-month mean=+0.59%
skip Feb/Jun/Sep if below MA       CAGR=+11.76% maxDD=-33.2% inMkt=94% worst5 avg=-12.5% skipped-month mean=-3.41%
below MA, but hold Apr/Oct/Nov     CAGR=+10.75% maxDD=-23.2% inMkt=83% worst5 avg=-11.8% skipped-month mean=-0.51%
   Feb/Jun/Sep-below rule minus buy&hold by decade, pts: 1990s +13.2  2000s +91.9  2010s -4.4  2020s +47.4
-- SPY TR 1993+
buy&hold                           CAGR=+10.67% maxDD=-50.8% inMkt=100% worst5 avg=-12.9% skipped-month mean=+0.00%
skip Sep                           CAGR=+11.55% maxDD=-46.5% inMkt=92% worst5 avg=-12.7% skipped-month mean=-0.46%
skip Sep only if below 10m MA      CAGR=+11.83% maxDD=-45.6% inMkt=98% worst5 avg=-12.7% skipped-month mean=-3.39%
skip every month below 10m MA      CAGR=+9.87% maxDD=-21.6% inMkt=78% worst5 avg=-9.5% skipped-month mean=+0.65%
skip May-Oct if below MA           CAGR=+11.14% maxDD=-29.9% inMkt=89% worst5 avg=-11.1% skipped-month mean=+0.07%
skip Sep, and below MA             CAGR=+9.60% maxDD=-21.6% inMkt=72% worst5 avg=-9.5% skipped-month mean=+0.65%
skip Feb/Jun/Sep if below MA       CAGR=+13.52% maxDD=-31.5% inMkt=94% worst5 avg=-12.1% skipped-month mean=-3.27%
below MA, but hold Apr/Oct/Nov     CAGR=+13.00% maxDD=-22.3% inMkt=84% worst5 avg=-11.2% skipped-month mean=-0.76%
   Feb/Jun/Sep-below rule minus buy&hold by decade, pts: 1990s -10.3  2000s +105.6  2010s -28.8  2020s +51.3
```
