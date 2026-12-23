# RSI(2) dip-buy on a wider ETF universe (`engine/experiments/swing_wheel/rsi2_wide.py`, output engine/.cache/rsi2_wide.txt)

Same rule as live (RSI(2) < 10 above SMA200, exit close > SMA5), 1/15 of capital per name, scaled down past 15 at once.
Ex = excess over bills Sharpe, all | IS to 2023 | OOS 2024+.

| universe | stream ex | corr | stack + 1x ex | stack + 0.5x ex |
|---|---|---|---|---|
| 15 live | 0.92 / 0.76 / 1.12 | 0.16 | 2.43 / 2.59 / 2.24 | 2.32 / 2.52 / 2.09 |
| + 15 countries (30) | 0.76 / 0.65 / 0.88 | 0.21 | 2.31 / 2.56 / 2.08 | - |
| + 15 industries (30) | 0.77 / 0.88 / 0.63 | 0.15 | 2.35 / 2.61 / 2.07 | 2.31 / 2.57 / 2.03 |
| all 45 | 0.65 / 0.71 / 0.59 | 0.20 | 2.22 / 2.54 / 1.92 | 2.25 / 2.54 / 1.95 |
| stack alone | | | 2.18 / 2.41 / 1.91 | |

Countries: EWJ EWG EWU EWC EWA EWZ FXI EWT EWY EWW INDA EWL EWQ EWS EWH. Industries: SMH XBI KRE XHB ITB XRT IBB XOP GDX
XME KBE IYR XLRE XLC IGV. Verdict: REFUTED. Every widening lowers the stream and the blend, in IS and OOS; the live 15 stay best.
