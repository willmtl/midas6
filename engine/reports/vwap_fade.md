# VWAP failed-breakout fade (IQCapital video Hk2kAEa9phM, Dan Cooke), 2026-12-23

**Verdict: refuted.** Negative Sharpe overall in all 12 variants. Win rate 53-61%, not the claimed 70-80%.

Script: `engine/experiments/vwap_fade.py`. Raw output: `engine/reports/vwap_fade.txt`.

## Claim
He scalps NQ/ES. Price breaks the opening range and traps breakout traders. He enters when price closes back through the session VWAP, against the break. Stop at the session extreme; target the other side of the range. He claims a 70-80% win rate at below 1:1 reward/risk. Filter: NVDA/AAPL and the Magnificent 7 must agree with the trade's side of their own VWAP. He also says not to chase an entry stretched far from VWAP.

## Test
- Instruments: QQQ / SPY 1-minute Polygon bars, 2020-01 to 2026-11, standing in for MNQ / MES.
- Opening range: 9:30-9:44. The first close beyond it is the break.
- Entry: the first close back across the 9:30-anchored VWAP, against the break. No entry after 11:00; one trade per day.
- Stop at the session extreme; target the other side of the opening range; otherwise exit at the close.
- Costs: 1 bp a side. Sizing: 1% risk, leverage capped at 4x.
- Variants:
  - `m7`: NVDA and AAPL on the trade's side of their own VWAP.
  - `m7x4`: 4 or more of the 7 on that side.
  - `nochase`: skip an entry more than a third of the opening range past VWAP.

## Results (Sharpe all / IS 2020-23 / OOS 2024+)
| variant | QQQ n | QQQ win | QQQ Sh | IS | OOS | SPY n | SPY win | SPY Sh | IS | OOS |
|---|---|---|---|---|---|---|---|---|---|---|
| base | 1145 | 54% | -0.39 | -0.16 | -0.72 | 1144 | 54% | -1.06 | -1.44 | -0.47 |
| base nochase | 1117 | 53% | -0.43 | -0.21 | -0.74 | 1100 | 53% | -1.03 | -1.45 | -0.40 |
| m7 | 442 | 57% | -0.34 | -0.63 | +0.08 | 483 | 57% | -0.37 | -0.34 | -0.41 |
| m7 nochase | 415 | 56% | -0.34 | -0.64 | +0.11 | 448 | 57% | -0.23 | -0.30 | -0.13 |
| m7x4 | 781 | 56% | -0.25 | -0.11 | -0.45 | 748 | 56% | -0.64 | -1.02 | -0.06 |
| m7x4 nochase | 750 | 55% | -0.27 | -0.13 | -0.46 | 702 | 56% | -0.53 | -0.95 | +0.11 |

Max drawdown ranges from -19% to -62%.

## Tails (no-average rule)
- Per-trade quantiles for QQQ base (%): q01 -1.00, q05 -0.65, q25 -0.34, q50 +0.10, q75 +0.30, q95 +0.69, q99 +1.05. SPY is similar, scaled by about 0.7.
- The tails are roughly symmetric. There is no fat right tail to rescue it. The median win is small, and the losses that hit the stop are larger.
- The "top 5% share" is undefined because the total is negative. Exception: QQQ m7 nochase, where the top 5% of trades make 1128% of a near-zero total.
- Long and short means are both about 0, within ±0.02% a trade, before sizing.
- The only positive cells are OOS m7 (+0.08 / +0.11) and SPY m7x4 nochase (+0.11). IS is negative in each. That is noise, not edge.

## Caveats
- He trades discretionary order flow (absorption, the tape). The mechanical rules cannot reproduce that, and we have no futures tick data.
- ETF bars stand in for futures.
