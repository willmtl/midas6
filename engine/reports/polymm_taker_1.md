# polymm taker mode and fibre-speed maker, first test (2026-12-25)

> Superseded: this report used a wrong fee curve. Correct fee 0.05 x p(1-p); see `polymm_possibilities_1.md`.

Data: same 18.5 h holiday snapshot as polymm_sweep_1.md (1,544 windows, BTC/ETH/SOL/XRP 5m and 15m).
Taker mode (`--take_edge`): when the book is this far past our fair value after the fee, send a fill-and-kill
order at that price. It lands after `lat_ms` + Polymarket's 50 ms taker delay and fills only against the book
left at that moment. Fee 0.78c/share at p=0.5, scaled by (4p(1-p))^2 (from blog notes, not verified).
One take per market per second. "Fibre" = 10 ms orders from Dublin/Amsterdam plus a 50 or 100 ms Binance head start.

| run | total | median window | without best 5% | 1st half median | 2nd half median | 30 s markout/sh |
|---|---|---|---|---|---|---|
| taker, home, edge 2c | -$24.9k | -$9.56 | -$52.8k | -$37.76 | +$12.91 | -1.0c |
| taker, home, edge 4c | -$15.6k | -$4.75 | -$43.0k | -$13.90 | $0.00 | |
| taker, fibre 50 ms, edge 2c | -$18.1k | -$3.29 | -$47.8k | -$33.87 | +$19.49 | -0.5c |
| taker, fibre 100 ms, edge 2c | -$11.5k | -$1.81 | -$41.4k | -$22.69 | +$16.91 | -0.5c |
| taker, fibre 50 ms, edge 2c, no fee | -$8.7k | $0.00 | -$39.1k | -$28.17 | +$24.23 | -0.5c |
| taker, fibre 50 ms, edge 4c | -$12.2k | -$1.86 | -$40.2k | -$14.93 | +$4.88 | -0.5c |
| maker, fibre 50 ms (pull 5 bp, 3c, stop 60 s) | -$2.9k | -$4.21 | -$20.3k | -$4.82 | -$3.16 | -0.65c |
| maker, fibre 100 ms (same) | -$1.6k | -$2.83 | -$19.2k | -$2.89 | -$2.68 | -0.65c |

## Findings
- No setup is profitable. Every one is negative without the best 5% of windows; the median window is negative or zero in all.
- Taker: the halves disagree (first half deeply negative, second half positive in every run, home included). The second-half gain shows up at home speed too, so it is the direction of held inventory at resolution, not speed.
- Taker fills are marked out against us (-0.5c/share at 30 s with fibre): the stale quotes still there when our order lands are mostly the ones our fair value has wrong. Faster bots take the real stale quotes first.
- Speed helps (home -> fibre 100 ms: -$24.9k -> -$11.5k) and the fee costs about $9k, but even with no fee the taker loses.
- Maker at fibre speed is the least bad (-$1.6k), still negative in both halves.

## Caveats
- 18.5 h of quiet holiday data. Fair value uses Binance spot TWAP as a stand-in for Chainlink.
- The one-second cooldown may miss repeat takes. No maker rebate modelled.
- Perpetual futures feed (`bf`) not yet in this snapshot; it may lead spot and change the taker result.
