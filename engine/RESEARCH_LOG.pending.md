
### 2026-12-13: covered calls, pre-earnings drift, P/E-bottom combo (`backend/cc_*_study.py`, `backend/earnings_drift_study.py`)

Covered calls on real Polygon OPRA closes (top 20, 2022-10..2025-12, raw strikes vs raw spot; the dividend-adjusted
Candle close bug had produced every earlier "edge"). Covered minus hold, per cycle: 30d +5/+10/+15/+20% -0.99 /
-0.59 / -0.46 / -0.39pp; weekly -0.29 / -0.13 / -0.06 / -0.02pp. Gates (rich IV -1.20pp, calm + IV spike +0.67pp
t 0.8, call into earnings -0.58 / -0.50 / -0.34pp at ATM/+5/+10%, quiet day after a storm) all fail. Buy back at 50%
profit (`cc_takeprofit_study.py`, daily option closes): +10%/30d win 84% -> 89%, excess unchanged (-0.59 -> -0.60pp);
buy back then resell same expiry -0.71pp; 45d -1.12..-2.31pp; t -2.2..-4.4 everywhere. No covered-call rule beats holding.

Pre-earnings drift, buy t-21 sell t-1 vs SPY, every EODHD calendar report 2015-2026 with a Candle price (78,099
events, 4,870 names incl. delisted, close >= $5, 20d median $vol >= $1M): -0.16% (t 0.9 on monthly means, win 48%);
control window t-41 -> t-21 -0.07%; small / mid / large -0.25 / -0.13 / -0.10%. The top-20 +1.23pp (t 2.9, 315
events) was megacap survivor bias: no drift on the broad universe.

Sector P/E bottom scan rerun with 1,420 delisted names: bottom rel6 +1.2% vs all sector-months +0.9% (hit6 53%), so
~+0.3pp of edge, down from +2.0%. Combo (name in a sector with a bottom in the 6 months before entry): drift +0.72%
t 2.8 (n 3,830) but its own control window is +0.60%: it is sector momentum after a bottom, not an earnings effect;
bottom at entry month +0.09% (n 1,595). Best rule after this batch: none new; hold beats every option overlay tested.
