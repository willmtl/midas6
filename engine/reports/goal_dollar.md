# Goal: the dollar as an indicator for the main strategy (2026-12-26)

User goal: "find a way to use the dollar as indicator to make our strategy better". Follow-up: "could be a coincidence".
Scripts `engine/experiments/swing_wheel/goal_dollar.py` (raw `goal_dollar.txt`) and `goal_dollar_placebo.py` (raw
`goal_dollar_placebo.txt`). Numbers below are after main's bill fix (BIL bills now earn DTB3; first run had bills ~0%, same verdict).

Setup: baseline = adopted main (goal_round6: overlays x0.5 after VIX / VIX3M > 1.05). Dollar = UUP (ETF on the ICE DXY futures),
change over N days known at the prior close. Each candidate refits the 9 overlay weights (max IS CAGR at IS Sharpe >= 3.1, no margin).
Goal = full and OOS CAGR and Sharpe and Sharpe without the best 10 days all >= main; strict = also IS; bootstrap = paired block
bootstrap P(better CAGR and Sharpe). IS 2020-23, OOS 2024+.

Baseline: full 66.0% / Sharpe 2.91 / DD -11.9% | IS 73.5% / 3.10 | OOS 56.8% / 2.65 | ex best 10 Sharpe 2.65.

## Candidates (weights refit)

| candidate | full CAGR / Sharpe / DD | IS | OOS | ex10 | goal / strict / boot |
|---|---|---|---|---|---|
| BTC legs x0 while UUP 63d > +2% | 67.3% / 2.95 / -10.1% | 74.5 / 3.10 | 58.4 / 2.75 | 2.70 | YES / no / 63% |
| BTC legs x0.5 while UUP 63d > +2% | 68.8% / 2.93 / -11.7% | 77.0 / 3.10 | 58.8 / 2.71 | 2.68 | YES / no / 67% |
| BTC legs x1.5 while UUP 63d < -2% | 68.2% / 2.93 / -11.6% | 75.5 / 3.10 | 59.2 / 2.69 | 2.67 | YES / YES / 62% |
| all overlays x0.5 while UUP 63d > +2% | 64.7% / 2.93 / -10.6% | 70.3 / 3.10 | 57.7 / 2.70 | 2.68 | no |
| stack x0.5 while UUP 20d > +1% | 49.7% / 2.96 / -8.1% | 52.9 / 3.10 | 45.8 / 2.78 | 2.71 | no (CAGR) |
| UUP hedge sleeve 5-30% | 63.3-50.3% / 2.90-2.72 | | | | no, all worse |

BTC legs = btc sleeve gated, btc sleeve, btc capitulation.

## Robustness band (BTC legs, weights refit)

Passes only at the 63-day lookback, thresholds 0-2% (63d > 0% x0.5 strict, boot 56%; 63d > 1% x0.5 boot 58%). 42d and 126d
lookbacks and 3-4% thresholds all fail. Narrow band.

Fixed main weights (no refit): x0 full 65.3% / 2.98, IS 3.14, OOS 58.1% / 2.76, ex10 2.73, DD -9.9%; x0.5 65.7% / 2.98, OOS 2.72.
Mostly a risk reducer: Sharpe +0.07, CAGR flat.

## By year (fixed main weights, CAGR main / x0.5 / x0)

2020 140.6 / 130.6 / 120.9 | 2021 24.9 / 27.0 / 29.0 | 2022 68.6 / 73.5 / 78.6 | 2023 88.5 / 82.0 / 75.4 | 2024 34.6 / 34.0 / 33.4 |
2025 73.8 / 75.1 / 76.3 | 2026 65.2 / 66.8 / 68.3. Daily difference main - x0: 10 biggest gains given up +26.1%, 10 biggest losses
avoided +17.0%. Helps 4 years, hurts 3 (2020, 2023 big; 2024 small).

## Controls: BTC's own trend or the stock trend instead of the dollar (weights refit)

BTC 63d < 0, QQQ 63d < 0, QQQ < 200d: all fail (full Sharpe 2.89-2.91, OOS 2.62-2.66). The dollar rule restricted to BTC 63d >= 0
still passes (2.94, OOS 2.72); restricted to QQQ 63d >= 0 passes strict (77.2% / 2.93, IS 91.4%, OOS 60.4% / 2.72, boot 63%).
So it is not BTC's or QQQ's trend in disguise.

## Placebo: is it a coincidence? (fixed main weights, 200 circular shifts of the on/off mask, offset >= 126 days)

Same share of days on and same streak lengths, link to the dollar removed.

| rule | real full / IS / OOS Sharpe, ex10, DD | placebo median | placebos >= real (full, IS, OOS, ex10, DD) | placebos beating real on full + OOS + ex10 | placebos beating main on full + OOS + ex10 |
|---|---|---|---|---|---|
| x0 | 2.98 / 3.14 / 2.76, 2.73, -9.9% | 2.84 / 3.00 / 2.61, 2.58, -11.9% | 7%, 24%, 14%, 6%, 13% | 3.5% | 15.5% |
| x0.5 | 2.98 / 3.17 / 2.72, 2.73, -10.9% | 2.93 / 3.14 / 2.66, 2.68, -11.9% | 19%, 37%, 12%, 15%, 22% | 4.5% | 42.5% |

Reading: the real dollar timing beats ~96% of random timings jointly, but each metric alone is 6-37%, and the 63d / +2% setting was
picked after looking at several lookbacks and thresholds (and after the dollar_effect study saw both halves), so ~4% is weaker than it
looks. Random BTC cuts on 38% of days often help too (x0.5: 43% of placebos beat main), meaning part of the gain is just less BTC.

## Verdict

Candidate, not adopted. Rule: BTC legs x0 (or x0.5) while UUP 63-day change > +2% at the prior close. Better than random timing
(placebo p ~0.04) and not explained by BTC or QQQ trend, but fragile (one lookback), hurts 2020 and 2023, mostly cuts risk, and the OOS
read is not clean. Paper-follow; adopting needs the user's decision (not wired into plan_live).
