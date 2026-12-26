# 100-ideas leads re-judged against the main strategy (2026-12-26)

Script: `engine/experiments/ideas100/rejudge.py`. Raw output: `ideas100_rejudge.txt`.
Stricter than `ideas100_mix_new.md`:
- Main weights stay as adopted. Only the lead's weight is picked, on IS 2020-23 only, 0-30% in 2% steps: max IS CAGR without lowering IS Sharpe (3.10).
- No margin on any day, full period included. When overlays plus the lead want more than equity, all overlays are cut pro rata.
- Pass needs OOS CAGR and Sharpe above the main, survival with the lead's 10 best days removed, and a paired block bootstrap win.
- Egg price series fetched from the BLS API (FRED timed out), saved as `engine/.cache/fred/APU0000708111.csv`.

Main strategy: 67.3 / 2.97 / -12.5, OOS 55.3 / 2.80.

| Lead | IS-picked weight | Result | Verdict |
|---|---|---|---|
| Crypto rotation (BTC/ETH while BTC > 50d) | 2% | 69.0 / 2.97, OOS 55.8 / 2.79. Lead's 10 best days removed: 68.3 / 2.95. Positive in 19 of 56 episodes; best episode = 49% of the gain. 2022 and 2026 negative. Bootstrap: better CAGR and Sharpe on 42% of paths | rejected: OOS Sharpe not higher, one episode carries it, main already holds three BTC sleeves |
| SMH 0.20-delta weekly put | 0% | every weight lifts IS Sharpe slightly (3.11-3.13) but lowers IS CAGR (77.1% down to 74.1%) | rejected: needs margin to add return |
| CALM while egg price 3m > +20% | 0% | every weight lowers IS Sharpe (3.09 at 2%, 3.02 at 26%) | rejected: its gain in mix_new came from refitting every weight plus 116% peak use (margin) |
| ITB while lumber PPI 3m < 0 | 0% | IS Sharpe falls from 3.10 to 2.91; CAGR flat | rejected |

No lead survives. Main strategy unchanged. The NDX/XND tax point (60/40 treatment) is not a backtest signal and still stands.
