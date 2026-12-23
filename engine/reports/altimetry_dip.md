# Altimetry "buy the AI dip" (Joel Litman / Rob Spivey), MarketBeat video lBnUjkG25pI, 2026-12-23

**Verdict: the price rule is refuted; the picks themselves are untestable.** Buying top-500 stocks after a 35-50% fall from their 252-session high, even once they have "leveled off" (no lower than 21 sessions ago), trails SPY. It also trails a random member stock at the median, in hit rate and with the top 5% of events removed, both IS and OOS. The only year it paid was 2020 (the V-shaped crash). Their real edge is "uniform accounting" ROA and "embedded expectations", which we have no data for.

Script: `engine/experiments/altimetry_dip.py`. Raw output: `engine/reports/altimetry_dip.txt`.

## Claim
- AI capex is not over: hyperscalers fund it from cash; credit is open (SLOOS not tightening, spreads tight). Cloud revenue growth is accelerating (Google Cloud 60/80/100% y/y).
- The bear case (election backlash against data centers, the Nvidia/financing scare, slowing OpenAI/Anthropic growth and token usage) is "narrative without facts".
- **Buy:** URI (United Rentals: uniform ROA about 2x the reported figure; priced for zero growth), DELL (servers; uniform ROA 40%, not the reported 6%; priced at $11B earnings vs a $17.5B forecast; "down ~38%"), MTZ (MasTec, EPC for power and data centers; "down 50%+ since June, leveled off"). "Leg in over the next couple of months", hold 1-5 years.
- **Avoid:** CRWV (neocloud, ROA ~3% below its cost of capital, credit risk), ORCL (ROA 40% to 10%, becoming a neocloud). A dead-cat bounce is possible; sell into it.

## Test
- **Universe.** Each January, the top 500 US stocks by dollar volume (Polygon grouped, delisted names included, same as `stock_factors`), 2017-2026.
- **Event.** A member stock closes at least 35% (or 50%) below its 252-session high. The 'flat' variant also requires the close to be no lower than 21 sessions ago. One event per ticker per 126 sessions.
- **Measure.** Forward 126- and 252-session total return minus SPY's. Delisted names exit at their last close.
- **Baseline.** Every member stock, sampled every 21 sessions.

## Results (excess vs SPY, 252 sessions; median / hit / mean / mean ex-top-5%)
| group | IS 2017-2021 | OOS 2022+ |
|---|---|---|
| baseline | -5.9% / 39% / -4.1% / -10.0% | -8.8% / 36% / -5.0% / -12.0% |
| dd -35% | -6.6% / 44% / -0.8% / -11.1% | -12.3% / 39% / -3.2% / -14.6% |
| dd -35% flat | -6.4% / 45% / +6.1% / -7.0% | -13.8% / 36% / -6.5% / -17.5% |
| dd -50% | -6.6% / 46% / +12.6% / -4.5% | -19.6% / 38% / -6.1% / -17.6% |
| dd -50% flat | -12.9% / 42% / +6.0% / -8.5% | -22.7% / 35% / -6.2% / -20.2% |

The 126-session results have the same shape (dd -35% flat: median -7.2% IS, -8.2% OOS, vs a baseline of -2.6% and -3.9%).

## Tails (no-average rule)
- The positive IS means (+6% to +13%) come from 2020 and the top 5% of events. Without that 5%, every dip group is negative and worse than or equal to the baseline.
- Dip events have fatter tails both ways (dd -50%: p10 -76%, p90 +113% IS): lottery-ticket payoff, a lower median.
- By year (dd -35% flat, 252 sessions): only 2020 is positive (median +33%). 2021 is -46%, 2023 -34%, 2026 -21%. 2025 has a mean of +11% but a median of -7%.

## The video's names (2026-12-22 close)
| ticker | vs 252d high | 21d | video |
|---|---|---|---|
| URI | -7.9% | +13.4% | buy (no dip at all) |
| DELL | -40.7% | +25.4% | buy |
| MTZ | -58.2% | +26.4% | buy |
| CRWV | -62.1% | +32.3% | avoid |
| ORCL | -52.4% | +16.7% | avoid |

- On price alone, their buys and their avoids sit in the same state: deep drawdown, sharp 21-day rebound. Everything that separates them is their accounting call.
- Those are forward picks. Check them on 2027-12-22.

## Read
- "Buy the dip once it levels off" is not an edge by itself in large caps. It loses to SPY and to a random member stock, except in a V-shaped market-wide crash.
- Untested: uniform-accounting ROA and embedded expectations (no data), and their earlier picks' track record (last month's video not fetched).
- Nothing here for the stack.
