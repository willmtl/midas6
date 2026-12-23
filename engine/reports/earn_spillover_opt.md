# Earnings spillover in chip option prices (docs/things_to_try.md:77)

**Verdict: refuted.** Peer straddles do not under-reprice after a chip leader reports. They are already overpriced
for the peer's own earnings move, and the leader's report adds no information to them.

Script: `engine/experiments/earn_spillover_opt.py`. Output: `earn_spillover_opt.txt`, rows `earn_spillover_opt_rows.csv`.

## Setup
- Leaders: NVDA AMD AVGO TSM MU INTC ASML QCOM. Peers (ThetaData EOD chains): NVDA AMD AVGO MU INTC ASML QCOM AMAT LRCX
  KLAC MRVL TXN ARM SMCI.
- Leader reaction day dL: BeforeMarket = report date, AfterMarket = next session. Unknown timing is dropped.
- A peer qualifies when its own reaction day dP falls 2+ sessions after dL and within 35 days.
- Peer straddle: ATM strike, first expiration ≥ dP. Spot comes from put-call parity. Buys fill at the ask, sells at the bid.
- Trades:
  - `rep`: buy at d0 (the day before dL), sell at dL. This measures the repricing itself.
  - `hold`: buy at dL, sell at dP.
  - `short`: the reverse of `hold`.
  - `hold_mid`: `hold` priced at mid.
- Buckets: terciles of leader |move| and of peer ATM IV change d0 to dL. Tercile edges are fixed on IS 2020-23. OOS is 2024+.

## Results (625 pairs: IS 322, OOS 303)
- Repricing is small: the median peer ATM IV change d0 to dL is +0.05 vol pts. The median straddle spread is 5.4% of mid.

| trade | median | IS med | OOS med | win | ex-top5% mean | worst |
|---|---|---|---|---|---|---|
| rep | -6.9% | -7.7 | -5.8 | 16% | -10.1 | -93 |
| hold (buy peer after leader) | -38.6% | -43.2 | -31.4 | 28% | -31.8 | -99 |
| hold at mid | -31.2% | -36.3 | -24.6 | 32% | -23.5 | -97 |
| short | +22.6% | +23.9 | +17.4 | 63% | -6.3 | -1636 |

- `hold` is negative in every bucket. The case the idea predicts (big leader move, small peer dIV) is still -30.7%
  (IS -27.9 / OOS -34.6).
- Realized peer |move| over the implied move (straddle/0.8): median 0.49 (IS 0.44, OOS 0.53), flat across dIV terciles.
  corr(dIV, |move| − implied) is +0.012.
- Tails on `short`: the mean is -2.0% (IS -5.8, OOS +2.1). The worst 5% of trades sum to -95.6 against a total of -12.5.
  The mean excluding the worst 5% is +14.0%. This is the known earnings-straddle premium with a fat left tail, not a
  spillover edge. It is not a tradable naked short without a cap; a defined-risk version (iron fly) would be a separate
  test of the general earnings premium.

## Caveats
- Quotes are EOD NBBO, not 15:50.
- EODHD report dates are final dates. A few peers may have moved their dates, so dP could be off by a session.
