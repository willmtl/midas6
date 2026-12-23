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
| rsi2|1.00x|25%|75%|-1.7|-2.7|-3.4|1.2%|3.95x|low |
| short QQQ|1.00x|30%|70%|-12.0|-12.5|-22.9|0.0%|3.33x|low |
| etf resid L10|1.00x|28%|72%|-3.4|-6.1|-7.7|0.4%|3.62x|low |
| fx carry|1.00x|28%|72%|-3.0|-6.7|-10.7|0.7%|3.61x|low |
| cef L/S quintile|2.00x|80%|20%|-2.0|-4.0|-4.9|0.0%|1.25x|HIGH |
| cef long cheap q|1.00x|30%|70%|-18.2|-29.5|-14.2|9.2%|3.03x|low |
| cef L/S z<-1 vs|2.00x|80%|20%|-5.8|-10.2|-13.4|0.0%|1.25x|HIGH |
| etf trend 252|1.00x|25%|75%|-5.5|-8.0|-12.7|1.3%|3.95x|low |
| etf trend 126|1.00x|25%|75%|-5.7|-7.9|-11.3|0.0%|4.00x|low |
| etf trend 63|1.00x|25%|75%|-7.4|-8.6|-11.8|0.0%|4.00x|low |
| vix short filt|1.00x|100%|0%|-33.7|-35.0|-45.2|100.0%|0.00x|HIGH |
| btc 20d trend|1.00x|50%|50%|-13.3|-18.3|-31.7|5.9%|1.88x|medium |
| shells 20%|1.00x|100%|0%|-23.1|-19.8|-22.7|0.7%|0.99x|HIGH |
| atm short ('all', 5)|1.00x|100%|0%|-29.3|-28.9|-37.0|0.0%|1.00x|HIGH |
| atm short ('all', 21)|1.00x|100%|0%|-13.9|-28.0|-42.2|0.0%|1.00x|HIGH |
| atm short ('all', 63)|1.00x|100%|0%|-9.9|-26.2|-40.8|0.0%|1.00x|HIGH |
| atm short ('small', 5)|1.00x|100%|0%|-6.2|-11.7|-18.5|0.0%|1.00x|HIGH |
| atm short ('small', 21)|1.00x|100%|0%|-27.0|-24.2|-32.7|0.0%|1.00x|HIGH |
| atm short ('small', 63)|1.00x|100%|0%|-15.0|-20.2|-42.9|0.0%|1.00x|HIGH |
|  |

### No-margin pieces and combos (total return less bills)

| name|gross|req %NAV|liq loss|worst 1d|5d|21d|-20% QQQ gap loss|cover after gap|risk |
|---|---|---|---|---|---|---|---|---|---|
| stack alone|1.20x|30%|70%|-6.7|-10.1|-7.6|25.0%|2.50x|low |
| + 4% sleeve|1.20x|30%|70%|-6.5|-10.1|-7.8|25.0%|2.50x|low |
| + RSI(2) carve-out|1.20x|30%|70%|-6.7|-9.7|-6.3|25.0%|2.50x|low |
| + 4% sleeve + RSI(2)|1.20x|30%|70%|-6.5|-9.7|-6.3|25.0%|2.50x|low |
| + sleeve + RSI(2) + shells 30% fee 20%|1.50x|60%|40%|-6.5|-7.2|-7.3|25.0%|1.25x|HIGH |
|  |

### Margin combos (best_mix_regime.py)

| name|gross|req %NAV|liq loss|worst 1d|5d|21d|-20% QQQ gap loss|cover after gap|risk |
|---|---|---|---|---|---|---|---|---|---|
| base (no margin)|1.20x|30%|70%|-6.5|-9.7|-6.3|25.0%|2.50x|low |
| base + inv-vol overlays (gross .5)|1.70x|53%|47%|-6.1|-10.2|-6.6|26.5%|1.38x|HIGH |
| IS-fit no shells cap 0.25 gross 1.0|2.20x|97%|3%|-5.2|-10.5|-8.8|22.6%|0.80x|HIGH |
| IS-fit all cap 0.25 gross 1.0|2.20x|103%|-3%|-5.4|-10.6|-7.6|23.5%|0.74x|HIGH |
| IS-fit no shells cap 0.5 gross 1.5|2.70x|130%|-30%|-5.2|-10.9|-9.6|22.8%|0.59x|HIGH |
| IS-fit all cap 0.5 gross 1.5|2.70x|137%|-37%|-5.9|-11.1|-9.1|23.7%|0.56x|HIGH |
| IS-fit no shells cap 1.0 gross 3.0|2.75x|134%|-34%|-5.2|-10.9|-9.8|22.8%|0.58x|HIGH |
| IS-fit all cap 1.0 gross 3.0|3.15x|169%|-69%|-6.3|-11.4|-9.8|23.6%|0.45x|HIGH |
| regime calm/stress|2.70x|129%|-29%|-5.5|-10.0|-10.1|24.4%|0.58x|HIGH |
| regime VIX 3 bands|2.70x|160%|-60%|-10.0|-11.2|-13.2|51.2%|0.30x|HIGH |

## By technique family

| technique family (techniques.md) | how it is funded | liquidation risk | why |
|---|---|---|---|
| Wheel: cash-secured puts, covered calls, swing / hybrid CC | cash; peak need 1.03x | none to low | Puts are cash-secured; assignment buys shares with that cash. The calls are covered. |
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
| Any overlay mix on top of the stack (combo_is_fit, combo_lev, best_mix_regime, flagship + BTC + shells 60/3.01) | margin, 1.5-3.2x | HIGH | 97-169% requirement: these either can't open under Reg-T or are liquidated by a single -20% gap. |
