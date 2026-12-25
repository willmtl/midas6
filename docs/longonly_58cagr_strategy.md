# Long-only 58% CAGR strategy: guarded stack + three overlays (2026-12-25)

> Superseded 2026-12-25 as the main strategy by the unlevered idle-capital-to-stack mix (engine/reports/mix_sweep.md,
> engine/techniques.md "MAIN STRATEGY"): 67.3% / 2.97 with no margin vs 58.1% / 2.98 levered here.

Backtest 2020-03-03 .. 2026-12-24. Weights are fractions of account equity. Sharpe = excess of bills. Research lives in
`engine/reports/combo_longonly_regime.md` (rounds 1-4); script `engine/experiments/swing_wheel/combo_longonly_cagr50.py`;
daily streams `engine/.cache/combo_longonly3_S.parquet` (excess over bills, plus a `bill` column). No short positions anywhere.

## 1. What it holds

| leg | weight | holds positions | added per year (simple) | 2020-23 | 2024+ |
|---|---|---|---|---|---|
| Guarded stack + swing | 100% | every day, overnight | +36.2% | +36.7% | +35.6% |
| Shares on swing entries | 20% (extra) | 40% of days, overnight | +5.5% | +7.0% | +3.6% |
| Buyback day trade | 10% (extra) | 22% of days, intraday only | +2.3% | +1.9% | +2.7% |
| Noise-band QQQ, long only | 40% (extra) | 23% of days, intraday only | +3.4% | +4.5% | +2.1% |
| Financing cost | | | -0.35% | | |
| **Total (simple sum)** | | | **+47.1%** | | |

Daily compounding turns the 47.1% simple sum into a **58.1% CAGR**: $10,000 on 2020-03-03 grows to about $225,000 by 2026-12-24.

## 2. The legs

**Guarded stack + swing (100%, about 77% of the return).** The live stack:
- the wheel
- a put spread on the shares the wheel holds
- the weekly double calendar on QQQ (0.15 delta, three of them, traded at 15:30)
- the 2%/8% put spread, closed at 4x

Inside it sits the pullback10 swing sleeve:
- 30% of capital, at most 5 trades open.
- It buys a stock on the "4% rule" pullback signal, or the 3%-day variant.
- It exits at +20% or after 21 trading days.
- That money comes out of the stack only while a trade is open.

**Guard:** if QQQ's 5-day realized volatility closed above 35% the previous day, the whole leg is halved and the other half
sits in cash. This is the only market-condition rule that survived testing.

Alone: Sharpe 2.56 (2020-23 2.70, 2024+ 2.40), 14% volatility, best day +6.9%, worst day -4.7%.

**Shares on swing entries (20%).** The same pullback10 signals across every swing name. Each signal is bought in shares at
**2% of equity** (the sleeve puts 10% into each trade, times the 20% weight). Exits follow the same swing rule. There is no
slot limit, so it also takes the trades the stack's 5-slot sleeve has to skip.
- On average 1.8 trades are open, about 4% of equity.
- At the peak, 53 were open at once, about 106% of equity overnight. That happens in crashes, when every name pulls back
  together.
- Alone it is weak: Sharpe 0.86, roughly 0 without its 10 best days, worst drawdown -28%. Its returns come from rare rebounds.
- What it brings is a -0.12 correlation with the stack. It makes money in the sharp-selloff rebounds where the option stack
  suffers, so it lifts the combined Sharpe.

**Buyback day trade (10%).**
- **Trigger:** a company files an 8-K announcing a new buyback authorization of at least 5% of its market cap, with market
  cap at least $1B.
- **Trade:** buy at the next session's open (market-on-open), sell at that day's close (market-on-close). The 10% is split
  equally among that day's names.
- **Cost:** 10 bp per round trip is charged.
- **Hedge:** none. The original study shorted SPY against it, which a long-only book rules out.
- It trades on about 22% of days. Hit rate 55%, best day +1.5%, worst -0.9% for the whole account.
- Its correlation with the stack is about zero (-0.05). Almost all the return it adds comes on top of everything else.

**Noise-band QQQ, long only (40%).**
- **The band:** each morning it sets a "noise band" above the larger of today's open and yesterday's close. The band's width
  is QQQ's typical move from the open at that time of day over recent sessions.
- **Entry:** it checks every hour from 10:00 to 15:30. If QQQ is above the band, it buys 40% of equity in QQQ.
- **Exit:** when price falls back below the band or VWAP (whichever is higher), or at the close. It never holds overnight.
- **Skip rule:** no trading the day after an unusually big QQQ move. The threshold is the 80th percentile, set on 2020-23
  only.
- **Cost:** 0.3 bp per side. The real IBKR half-spread was measured at about 0.22 bp.
- It is active on 23% of days. Hit rate 55%, best day +3.4%, worst only -0.6%.
- It is the steadiest leg (Sharpe 1.55, still 1.23 without its 10 best days), but it is fading: 2.14 in 2020-23, only 0.89
  from 2024.

## 3. Why it works as a mix

Correlations with the stack over 2020-23: shares -0.12, buyback -0.05, noise band +0.15. The three add-ons rarely lose on
the same day the stack loses, so their gains (+11.2% a year together) come with little extra risk. Volatility only rises
from 14.1% to 15.7%.

The two intraday legs hold nothing overnight. They run on daytime buying power, so they don't take capital from the stack.
That's why they sit on top of the 100% stack instead of being carved out of it.

## 4. Risk profile

| | value |
|---|---|
| CAGR | 58.1% (2020-23 62.4%, 2024+ 52.7%) |
| Sharpe | 2.98 (2020-23 3.20, 2024+ 2.72); 2.75 without its 10 best days |
| Max drawdown | -11.3%: peak 2023-12-26, bottom 2024-01-05, recovered 2024-02-09 |
| Worst month | -3.8% (2024-04); best month +21.1% |
| Positive months | 78% |
| Negative quarters | 2 of 28, worst -2.9% (2024 Q3) |
| Worst 21 trading days | -7.9% |
| By year | 2020 +88%, 2021 +19%, 2022 +92%, 2023 +50%, 2024 +8%, 2025 +89%, 2026 +72% |

The 50%+ is an average over the years. Calm, steadily rising years (2021, 2024) earn little because the stack and the swing
trades need volatility and pullbacks. Choppy years (2020, 2022, 2025) earn the most.

## 5. How the weights were chosen, and how much to trust them

- The four legs and their proportions came from round 3. The weights that gave the best 2020-23 Sharpe were stack 40 /
  shares 10 / buyback 10 / noise band 40. They were then rescaled as overlays on a 100% stack.
- The 20% on shares is a hand-picked step up from 10%, to get more CAGR. It was not fitted. It is +4% CAGR over the 10%
  version, and the Sharpe is about the same.
- 2024 onward was never used to pick anything. Its 52.7% CAGR at Sharpe 2.72 is the honest out-of-sample read.
- Rejected:
  - Weights that switch with market condition (200-day trend, 20-day volatility, QQQ 10% off its high, QQQ down more than
    3% over 5 days) beat static weights on 2020-23 and lost to them from 2024.
  - Volatility targeting hurt.
  - Bull call spreads, RSI(2) and cheap closed-end funds got weight 0.

## 6. Daily routine

1. **Before the open:** check the prior close. If QQQ 5-day vol is above 35%, run the stack at half size. Scan EDGAR for new
   buyback 8-Ks and place market-on-open orders (10% of equity, split equally).
2. **Through the day:** run the hourly noise-band checks on QQQ at 40% of equity. Trade the weekly double calendar at 15:30.
   Run the wheel and put-spread rules as now.
3. **At the close:** buyback names exit market-on-close; any noise-band position is flat. New swing signals: buy 2% of
   equity each in the shares leg, plus the stack's own sleeve if a slot is free.

Dry-run advisor: `engine/live/plan_live.py` computes these steps and alerts them (stdout, `engine/live/state/plan.log`,
`$ALERT_WEBHOOK`); it places no orders. `open` before the open, `nb` after each hourly check, `loop` runs both every
session. The stack itself still runs through `engine/live` (wheel / overlays) at the size the `open` alert gives.

## 7. What could make it worse than the backtest

- **Margin:** on a busy day you hold up to 50% extra intraday exposure on top of a stack that sells options. The broker has
  to allow it.
- **Shares pile-up:** in a crash the shares leg can reach about 106% extra overnight exposure. A cap, say 20 open trades,
  would be prudent. It is untested.
- **Buyback capacity and fills:** the edge sits in names trading under $284M a day, so size is limited. Real open and close
  fills have not been measured.
- **Noise band is decaying:** Sharpe 0.89 from 2024 and 0.5 in 2026.
- **Cash interest is not counted:** BIL is priced without its dividends, so cash earns 0 here. That understates idle cash
  slightly. Borrowing for the shares leg is charged only 0.5%, not bills + 0.5%, which flatters it slightly.
- **Not paper traded:** none of the legs except the stack have run live.
