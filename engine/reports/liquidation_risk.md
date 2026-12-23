# Liquidation risk of every technique and combo (2026-12-23)

Script: `swing_wheel/liquidation_all.py`, output `.cache/liquidation_all.txt`. The detailed write-up is `liquidation_risk.html`.

Model (a shortcut, not real IBKR numbers):
- Requirement = maintenance rate x notional. Long ETFs 25%, ETF shorts 30%, CEF 30% long / 50% short, BTC 50%, small-cap/shell/ATM/VXX shorts 100%.
- The base / stack is sized at 1.20x and needs 25%.
- Gap scenario: -20% overnight QQQ. Stack loss 25% (stack_strategy.html sec 4); other streams = beta x 20%; VIX short uses VXX +100%.
- Notionals stay fixed through the shock; no house-margin increase.
- Cover = equity / requirement after the gap. Risk: < 1.5x HIGH, 1.5-2.5x medium, > 2.5x low.


### Streams alone at 1 unit, on their own cash (excess return; unit = the weight the mixes use)

| name|gross|req %NAV|liq loss|worst 1d|5d|21d|-20% QQQ gap loss|cover after gap|risk |
|---|---|---|---|---|---|---|---|---|---|
| rsi2                              |1.00x|  25%|   75%| -1.7| -2.7| -3.4|  1.2%| 3.95x|low |
| short QQQ                         |1.00x|  30%|   70%|-12.0|-12.5|-22.9|  0.0%| 3.33x|low |
| etf resid L10                     |1.00x|  28%|   72%| -3.4| -6.1| -7.7|  0.4%| 3.62x|low |
| fx carry                          |1.00x|  28%|   72%| -3.0| -6.7|-10.7|  0.7%| 3.61x|low |
| cef L/S quintile                  |2.00x|  80%|   20%| -2.0| -4.0| -4.9|  0.0%| 1.25x|HIGH |
| cef long cheap q                  |1.00x|  30%|   70%|-18.2|-29.5|-14.2|  9.2%| 3.03x|low |
| cef L/S z<-1 vs                   |2.00x|  80%|   20%| -5.8|-10.2|-13.4|  0.0%| 1.25x|HIGH |
| etf trend 252                     |8.40x| 231%| -131%| -5.5| -8.0|-12.7|  1.3%| 0.43x|HIGH |
| etf trend 126                     |8.40x| 231%| -131%| -5.7| -7.9|-11.3|  0.0%| 0.43x|HIGH |
| etf trend 63                      |8.40x| 231%| -131%| -7.4| -8.6|-11.8|  0.0%| 0.43x|HIGH |
| vix short filt                    |1.00x| 100%|    0%|-33.7|-35.0|-45.2|100.0%| 0.00x|HIGH |
| btc 20d trend                     |1.00x|  50%|   50%|-13.3|-18.3|-31.7|  5.9%| 1.88x|medium |
| shells 20%                        |1.00x| 100%|    0%|-23.1|-19.8|-22.7|  0.7%| 0.99x|HIGH |
| atm short ('all', 5)              |1.00x| 100%|    0%|-29.3|-28.9|-37.0|  0.0%| 1.00x|HIGH |
| atm short ('all', 21)             |1.00x| 100%|    0%|-13.9|-28.0|-42.2|  0.0%| 1.00x|HIGH |
| atm short ('all', 63)             |1.00x| 100%|    0%| -9.9|-26.2|-40.8|  0.0%| 1.00x|HIGH |
| atm short ('small', 5)            |1.00x| 100%|    0%| -6.2|-11.7|-18.5|  0.0%| 1.00x|HIGH |
| atm short ('small', 21)           |1.00x| 100%|    0%|-27.0|-24.2|-32.7|  0.0%| 1.00x|HIGH |
| atm short ('small', 63)           |1.00x| 100%|    0%|-15.0|-20.2|-42.9|  0.0%| 1.00x|HIGH |

### No-margin pieces and combos (total return less bills)

| name|gross|req %NAV|liq loss|worst 1d|5d|21d|-20% QQQ gap loss|cover after gap|risk |
|---|---|---|---|---|---|---|---|---|---|
| stack alone                       |1.20x|  30%|   70%| -6.7|-10.1| -7.6| 25.0%| 2.50x|low |
| + 4% sleeve                       |1.20x|  30%|   70%| -6.5|-10.1| -7.8| 25.0%| 2.50x|low |
| + RSI(2) carve-out                |1.20x|  30%|   70%| -6.7| -9.7| -6.3| 25.0%| 2.50x|low |
| + 4% sleeve + RSI(2)              |1.20x|  30%|   70%| -6.5| -9.7| -6.3| 25.0%| 2.50x|low |
| + sleeve + RSI(2) + shells 30% fee 20%|1.50x|  60%|   40%| -6.5| -7.2| -7.3| 25.0%| 1.25x|HIGH |

### Margin combos (best_mix_regime.py)

| name|gross|req %NAV|liq loss|worst 1d|5d|21d|-20% QQQ gap loss|cover after gap|risk |
|---|---|---|---|---|---|---|---|---|---|
| base (no margin)                  |1.20x|  30%|   70%| -6.5| -9.7| -6.3| 25.0%| 2.50x|low |
| base + inv-vol overlays (gross .5)|1.70x|  79%|   21%| -6.1|-10.2| -6.6| 26.5%| 0.93x|HIGH |
| IS-fit no shells cap 0.25 gross 1.0|2.20x| 149%|  -49%| -5.2|-10.5| -8.8| 22.6%| 0.52x|HIGH |
| IS-fit all cap 0.25 gross 1.0     |2.20x| 144%|  -44%| -5.4|-10.6| -7.6| 23.5%| 0.53x|HIGH |
| IS-fit no shells cap 0.5 gross 1.5|2.70x| 202%| -102%| -5.2|-10.9| -9.6| 22.8%| 0.38x|HIGH |
| IS-fit all cap 0.5 gross 1.5      |2.70x| 199%|  -99%| -5.9|-11.1| -9.1| 23.7%| 0.38x|HIGH |
| IS-fit no shells cap 1.0 gross 3.0|2.75x| 206%| -106%| -5.2|-10.9| -9.8| 22.8%| 0.37x|HIGH |
| IS-fit all cap 1.0 gross 3.0      |3.15x| 251%| -151%| -6.3|-11.4| -9.8| 23.6%| 0.30x|HIGH |
| regime calm/stress                |2.70x| 222%| -122%| -5.5|-10.0|-10.1| 24.4%| 0.34x|HIGH |
| regime VIX 3 bands                |2.70x| 222%| -122%|-10.0|-11.2|-13.2| 51.2%| 0.22x|HIGH |

## By technique family

| technique family (techniques.md) | how it is funded | liquidation risk | why |
|---|---|---|---|
| Wheel: cash-secured puts, covered calls, swing / hybrid CC | cash; peak need 1.03x | none once assigned; low before expiry | Once assigned the shares are fully paid and cannot be liquidated. Before expiry (7 days at most) the margin-account short-put formula applies: only an overnight gap of -47% or worse triggers it (full model below). |
| Live stack: wheel + overlays A+D+S (put spreads, calendars), VIX>13 gate, take-4x | peak 1.16x (1.20x with debits), about 25% of days over cash | low | Defined-risk spreads. A -20% gap costs about 25%; cover after it is 2.50x. |
| Stack variants with a > 1 or m > 1 (e.g. c6 a1.5 m2) | borrows more | medium | Bigger gap losses (stack_strategy.html section 4). Not adopted. |
| Long-only sleeves funded from the stack: 4%-day sleeve, RSI(2) 1/15, floor+1 sizing, Mag7 / buyback books without margin | cash taken from the stack | none extra | No added borrowing: same 1.20x, 30% requirement and 2.50x cover as the stack alone. |
| RSI(2) 2x shares, any long book on margin | margin loan | low to medium | Long ETFs need 25%. RSI(2) is only about 12% invested on average, but peak days double that. |
| Put hedges (QQQ day<-2%, 3% OTM, 0.25% budget) | premium from cash | reduces it | Long puts pay off in the gap. The cost is capped at the budget. |
| 0DTE condors / iron flies (Dale, tick-stop) | defined risk | low if max loss ≤ cash | Max loss is known per trade. The risk is sizing several at once on margin. |
| Naked short puts in a crash (panic put-write VIX>30) | margin unless cash-secured | HIGH on margin, none if cash-secured | The requirement grows as puts go in the money while the account falls. |
| Short books: shells, ATM-offering shorts, short VXX, short QQQ | margin, 30-100%+ requirement | HIGH | Unlimited loss, squeezes and buy-ins. Short VXX loses 100% in a Feb-2018-type spike. |
| Long/short books at 1 long + 1 short (CEF L/S quintile, CEF z<-1) | margin, 2x gross | HIGH at 1 unit | 80% requirement per unit; cover only 1.25x. |
| BTC 20d trend overlay | margin or cash | medium on margin | 50% requirement; worst 21 days -31.7%. |
| ETF trend 252 / 126 / 63 (vol-targeted, mostly bond ETFs) | margin, 4.0x gross on average, 8.4x at most | HIGH at 1 unit | At 8.4x gross the requirement is 231% of NAV; usable only at a small weight (0.1 unit = 23%). |
| Any overlay mix on top of the stack (combo_is_fit, combo_lev, best_mix_regime, flagship + BTC + shells 60/3.01) | margin, 1.5-3.2x | HIGH | 79-251% requirement (ETF trend at its real 8.4x gross): these either can't open under Reg-T or are liquidated by a single -20% gap. |


## Full model of the live stack (`swing_wheel/liquidation_model.py`, output `.cache/liquidation_model.txt`)

Black-Scholes marks, QQQ IV 0.21 before the gap and 0.40 / 0.60 / 0.80 / 0.95 after a -10 / -20 / -30 / -40% gap. One position set per wheel phase, each with the D calendars and the S put spread.
Rule sets: Reg-T (naked put = value + max(20% S - OTM, 10% K), stock 25%); Reg-T with the put assigned (shares fully paid, we hold the stock); portfolio margin (worst P&L over +-15%, plus -30% concentration); crisis house (Reg-T stock 50%, PM scan 25% / concentration 40%).
CAD cash: P&L and requirement scaled by the USD/CAD move (beta to QQQ, plus the worst 5-day USD rise at gaps of -30% or worse).

```
USD/CAD: beta to QQQ 0.004; mean on QQQ < -4% days -0.10% (n 28); worst 5d USD rise 4.9%
phase | margin | gap | IV | equity after | req before | req after | cover after | CAD cash: equity / cover
put        |Reg-T       | -10%|0.40| 95.5%| 18.4%| 26.4%| 3.62x| 95.5% /  3.62x
put        |Reg-T       | -20%|0.60| 85.3%| 18.4%| 34.5%| 2.48x| 85.3% /  2.48x
put        |Reg-T       | -30%|0.80| 74.8%| 18.4%| 42.6%| 1.75x| 73.5% /  1.64x
put        |Reg-T       | -40%|0.95| 64.0%| 18.4%| 50.8%| 1.26x| 62.3% /  1.17x
put        |Reg-T, put a| -10%|0.40| 95.5%| 25.6%| 23.0%| 4.14x| 95.5% /  4.14x
put        |Reg-T, put a| -20%|0.60| 85.3%| 25.6%| 20.5%| 4.16x| 85.3% /  4.16x
put        |Reg-T, put a| -30%|0.80| 74.8%| 25.6%| 17.9%| 4.17x| 73.5% /  3.91x
put        |Reg-T, put a| -40%|0.95| 64.0%| 25.6%| 15.4%| 4.17x| 62.3% /  3.86x
put        |PM          | -10%|0.40| 95.5%| 26.3%| 28.9%| 3.30x| 95.5% /  3.30x
put        |PM          | -20%|0.60| 85.3%| 26.3%| 25.7%| 3.31x| 85.3% /  3.31x
put        |PM          | -30%|0.80| 74.8%| 26.3%| 22.2%| 3.37x| 73.5% /  3.16x
put        |PM          | -40%|0.95| 64.0%| 26.3%| 18.6%| 3.44x| 62.3% /  3.19x
put        |crisis house| -10%|0.40| 95.5%| 36.5%| 38.1%| 2.50x| 95.5% /  2.50x
put        |crisis house| -20%|0.60| 85.3%| 36.5%| 34.5%| 2.48x| 85.3% /  2.48x
put        |crisis house| -30%|0.80| 74.8%| 36.5%| 42.6%| 1.75x| 73.5% /  1.64x
put        |crisis house| -40%|0.95| 64.0%| 36.5%| 50.8%| 1.26x| 62.3% /  1.17x
shares+call|Reg-T       | -10%|0.40| 94.2%| 25.0%| 22.5%| 4.19x| 94.2% /  4.19x
shares+call|Reg-T       | -20%|0.60| 84.2%| 25.0%| 20.0%| 4.21x| 84.2% /  4.21x
shares+call|Reg-T       | -30%|0.80| 73.9%| 25.0%| 17.5%| 4.22x| 72.6% /  3.96x
shares+call|Reg-T       | -40%|0.95| 63.4%| 25.0%| 15.0%| 4.22x| 61.6% /  3.91x
shares+call|Reg-T, put a| -10%|0.40| 94.2%| 25.0%| 22.5%| 4.19x| 94.2% /  4.19x
shares+call|Reg-T, put a| -20%|0.60| 84.2%| 25.0%| 20.0%| 4.21x| 84.2% /  4.21x
shares+call|Reg-T, put a| -30%|0.80| 73.9%| 25.0%| 17.5%| 4.22x| 72.6% /  3.96x
shares+call|Reg-T, put a| -40%|0.95| 63.4%| 25.0%| 15.0%| 4.22x| 61.6% /  3.91x
shares+call|PM          | -10%|0.40| 94.2%| 27.2%| 28.3%| 3.33x| 94.2% /  3.33x
shares+call|PM          | -20%|0.60| 84.2%| 27.2%| 25.2%| 3.35x| 84.2% /  3.35x
shares+call|PM          | -30%|0.80| 73.9%| 27.2%| 21.7%| 3.41x| 72.6% /  3.20x
shares+call|PM          | -40%|0.95| 63.4%| 27.2%| 18.2%| 3.49x| 61.6% /  3.23x
shares+call|crisis house| -10%|0.40| 94.2%| 50.0%| 45.0%| 2.09x| 94.2% /  2.09x
shares+call|crisis house| -20%|0.60| 84.2%| 50.0%| 40.0%| 2.10x| 84.2% /  2.10x
shares+call|crisis house| -30%|0.80| 73.9%| 50.0%| 35.0%| 2.11x| 72.6% /  1.98x
shares+call|crisis house| -40%|0.95| 63.4%| 50.0%| 30.0%| 2.11x| 61.6% /  1.96x
shares+A   |Reg-T       | -10%|0.40| 89.6%| 29.3%| 26.8%| 3.34x| 89.6% /  3.34x
shares+A   |Reg-T       | -20%|0.60| 79.0%| 29.3%| 24.3%| 3.25x| 79.0% /  3.25x
shares+A   |Reg-T       | -30%|0.80| 68.7%| 29.3%| 21.8%| 3.15x| 67.2% /  2.94x
shares+A   |Reg-T       | -40%|0.95| 58.2%| 29.3%| 19.3%| 3.02x| 56.1% /  2.78x
shares+A   |Reg-T, put a| -10%|0.40| 89.6%| 29.3%| 26.8%| 3.34x| 89.6% /  3.34x
shares+A   |Reg-T, put a| -20%|0.60| 79.0%| 29.3%| 24.3%| 3.25x| 79.0% /  3.25x
shares+A   |Reg-T, put a| -30%|0.80| 68.7%| 29.3%| 21.8%| 3.15x| 67.2% /  2.94x
shares+A   |Reg-T, put a| -40%|0.95| 58.2%| 29.3%| 19.3%| 3.02x| 56.1% /  2.78x
shares+A   |PM          | -10%|0.40| 89.6%| 32.3%| 28.9%| 3.10x| 89.6% /  3.10x
shares+A   |PM          | -20%|0.60| 79.0%| 32.3%| 25.2%| 3.14x| 79.0% /  3.14x
shares+A   |PM          | -30%|0.80| 68.7%| 32.3%| 21.7%| 3.17x| 67.2% /  2.96x
shares+A   |PM          | -40%|0.95| 58.2%| 32.3%| 18.2%| 3.20x| 56.1% /  2.95x
shares+A   |crisis house| -10%|0.40| 89.6%| 54.3%| 49.3%| 1.82x| 89.6% /  1.82x
shares+A   |crisis house| -20%|0.60| 79.0%| 54.3%| 44.3%| 1.78x| 79.0% /  1.78x
shares+A   |crisis house| -30%|0.80| 68.7%| 54.3%| 39.3%| 1.75x| 67.2% /  1.63x
shares+A   |crisis house| -40%|0.95| 58.2%| 54.3%| 34.3%| 1.70x| 56.1% /  1.56x
  liquidation gap put         Reg-T       : -47%
  liquidation gap put         Reg-T, put a: none down to -70%
  liquidation gap put         PM          : none down to -70%
  liquidation gap put         crisis house: -47%
  liquidation gap shares+call Reg-T       : none down to -70%
  liquidation gap shares+call Reg-T, put a: none down to -70%
  liquidation gap shares+call PM          : none down to -70%
  liquidation gap shares+call crisis house: none down to -70%
  liquidation gap shares+A    Reg-T       : none down to -70%
  liquidation gap shares+A    Reg-T, put a: none down to -70%
  liquidation gap shares+A    PM          : none down to -70%
  liquidation gap shares+A    crisis house: none down to -70%
stack                      44.90 /  2.36 / -10.98 |  46.77 /  2.53 /  -7.27 |  42.52 /  2.17 /  -9.19
22 ETFs, 2016-01-04 to 2026-12-22
etf trend 252: gross mean 4.01 max 8.43; long max 7.72, short max 4.49
etf trend 126: gross mean 4.01 max 8.43; long max 7.62, short max 6.09
etf trend 63: gross mean 4.01 max 8.43; long max 7.70, short max 7.53
fx carry: 0.5 long + 0.5 short by construction (W = +-1/2 on top/bottom 2), gross <= 1.00
```

- Put phase, Reg-T: cover 2.48x at -20%, 1.75x at -30%, 1.26x at -40%. A margin call needs a gap of -47% or worse before the 7-DTE put expires (Reg-T and crisis house).
- Put assigned, holding the stock: cover 4.14-4.17x; no liquidation down to -70%. PM: 3.30-3.44x; no liquidation.
- Shares + call and shares + A: no liquidation down to -70% under any rule set.
- FX: USD/CAD beta to QQQ 0.004; mean -0.10% on QQQ < -4% days (n 28); worst 5-day USD rise 4.9%. It cuts cover by about 0.1x at -30 / -40%.
- fx carry gross is 1.0x (0.5 long + 0.5 short). ETF trend gross is 4.0x on average and 8.4x at most, so it is HIGH (tables above use 8.4x).
- Not modelled: skew, real IBKR positions (use the margin preview), single-name squeezes, per-contract IBKR minimums.
