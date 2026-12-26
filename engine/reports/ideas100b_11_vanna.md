# New idea 11: opex-week vanna drift with QQQ shares (2026-12-26)

**Verdict: REFUTED.** There is no expiry-week drift to harvest: QQQ's Monday-to-Wednesday move is weaker in monthly
expiry weeks than in other weeks, and the put-OI / falling-IV rule does not fix it.
- Monday close to Wednesday close, median: expiry weeks 0.0 bp (up 49%, n 83; IS +37.4, OOS -38.0) vs non-expiry weeks
  +25.7 bp (up 59%, n 277). All weeks +20.3 bp.
- Rule (put OI heavy below spot AND 30-day ATM IV falling): n 17, median -4.1 bp, up 47%, IS +12.1 (n 12), OOS -30.9
  (n 5); by year 2022 / 2024 / 2026 negative. Each condition alone is no better (OI heavy -4.1 bp, IV falling -20.0 bp).
- As a weekly stream: rule -0.18% CAGR / -0.09 Sharpe (IS 0.27, OOS -0.51); all expiry weeks 0.87% / 0.17 (OOS -0.64);
  plain every-week Monday-to-Wednesday 12.79% / 0.94 beats both. Inside the stack (20% / 50% of capital in shares on rule
  days): 44.80 / 2.36 and 44.63 / 2.35 vs stack 44.90 / 2.36: nothing added.
- Not inconclusive, and the two gates the idea itself names were tested; no further gates tried.

Method: `engine/experiments/ideas100b/n11_vanna.py`; QQQ adjusted daily closes; monthly expiry = third Friday; OI from
open_interest/QQQ for the monthly expiry on the entry day (put OI 85-100% of spot / call OI 100-115%, above its expanding
median); 30-day 0.50-delta put IV from chain_1550 15:50 vs 5 sessions earlier; stack sleeve via h.sleeve.

```
sessions 2020-01-02 .. 2026-12-17; ATM IV days 1750; OI days 1746
weeks with Mon-Wed window: 360; expiry weeks 83, with OI ratio 82, OI ratio (puts 85-100% / calls 100-115%) median 2.19
== QQQ Monday close -> Wednesday close, bp
  all weeks                                      n 360 | med   20.3 bp p10  -211.7 p90  245.9 worst  -506.7 | up  57% | IS med   20.9 (n 208) OOS med   19.8 (n 152)
  non-expiry weeks                               n 277 | med   25.7 bp p10  -212.1 p90  246.0 worst  -506.7 | up  59% | IS med   19.9 (n 160) OOS med   44.0 (n 117)
  expiry weeks                                   n  83 | med    0.0 bp p10  -206.5 p90  222.7 worst  -473.4 | up  49% | IS med   37.4 (n 48) OOS med  -38.0 (n 35)
  expiry weeks, put OI heavy                     n  33 | med   -4.1 bp p10  -174.2 p90  146.6 worst  -403.2 | up  48% | IS med   28.3 (n 21) OOS med  -39.8 (n 12)
  expiry weeks, IV falling                       n  47 | med  -20.0 bp p10  -235.3 p90  222.2 worst  -473.4 | up  43% | IS med   -4.1 (n 29) OOS med  -38.5 (n 18)
  expiry weeks, put OI heavy AND IV falling (rule) n  17 | med   -4.1 bp p10  -134.4 p90  131.5 worst  -288.8 | up  47% | IS med   12.1 (n 12) OOS med  -30.9 (n 5)
  expiry weeks, rule not met                     n  66 | med    1.4 bp p10  -220.0 p90  248.8 worst  -473.4 | up  50% | IS med   43.6 (n 36) OOS med  -38.5 (n 30)
  non-expiry weeks, IV falling (control)         n 130 | med   20.0 bp p10  -196.0 p90  200.7 worst  -506.7 | up  57% | IS med   13.7 (n 75) OOS med   31.6 (n 55)
  rule by year: 2020: n 3 sum  0.40% med    28 2021: n 3 sum -0.55% med    -5 2022: n 1 sum -1.37% med  -137 2023: n 5 sum  3.42% med    79 2024: n 2 sum -1.63% med   -82 2025: n 2 sum  1.50% med    75 2026: n 1 sum -2.89% med  -289
  all expiry weeks by year: 2020: n 12 sum  7.52% 2021: n 12 sum  0.61% 2022: n 12 sum  3.63% 2023: n 12 sum  6.46% 2024: n 11 sum -5.82% 2025: n 12 sum -0.96% 2026: n 12 sum -4.00%
rule: expiry week, OI heavy, IV falling        CAGR  -0.18 Shrp -0.09 DD   -3.03 | IS  0.27 OOS -0.51 | -top5wk -0.76 | worst wk  -2.89 | yrs 2020:0.3 2021:-0.5 2022:-1.0 2023:1.3 2024:-1.2 2025:1.1 2026:-1.0
all expiry weeks                               CAGR   0.87 Shrp  0.17 DD  -12.16 | IS  0.66 OOS -0.64 | -top5wk -0.36 | worst wk  -4.73 | yrs 2020:1.1 2021:0.2 2022:0.4 2023:1.1 2024:-0.9 2025:-0.2 2026:-0.7
every week Mon->Wed                            CAGR  12.79 Shrp  0.94 DD  -13.27 | IS  0.89 OOS  1.02 | -top5wk  0.64 | worst wk  -5.07 | yrs 2020:2.7 2021:0.1 2022:0.3 2023:0.3 2024:0.6 2025:1.6 2026:0.8
stack (baseline)                               44.90  2.36  -10.98 | IS  46.77  2.53 | OOS  42.52  2.17   -9.19 | -top10  2.05
shares sleeve, rule days w0.5                  44.63  2.35  -10.98 | IS  46.56  2.51 | OOS  42.18  2.15   -9.41 | -top10  2.04
shares sleeve, rule days w0.2                  44.80  2.36  -10.98 | IS  46.68  2.52 | OOS  42.39  2.16   -9.19 | -top10  2.05
```
