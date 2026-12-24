# Stock buys replaced by at-the-money 45-day calls (2026-12-24)

Question (user): whenever the mix buys shares (IBIT etc.), buy an at-the-money call with ~45 days to expiration instead.

Script `engine/experiments/swing_wheel/atm_call_swap.py`. Same entry and exit days as the share trades; call = expiration
nearest 45 DTE (30-60), strike nearest spot, bought at the ask, sold at the bid (also shown at mid). Quotes: 15:50 chains
where cached (`chain_1550`), 16:15 EOD chains otherwise (`chain_eod`); trades on names with no chain are dropped. Returns
are per trade as % of the share notional; "1 call/100sh" = same share count (about half the delta, premium only at risk),
"2 calls/100sh" = about the same delta. shortcut: the cash freed by the calls (90%+) earns nothing here; at 4.5% bills that
adds about +0.3% per 28-day swing trade, not enough to change any verdict.

Stock-buying parts of the mix covered: 4%-day pullback swing sleeve (single stocks), RSI(2) dip-buy (15 ETFs), open-interest
reset BTC sleeve on IBIT (the 14 real-quote episodes of `btc_oi_reset_sleeve_deep.md`). Wheel assignments are not stock buys
by choice and stay as they are.

## Result (sum of per-trade %, without the top 5 trades, worst 5, win rate)

| sleeve | form | all | IS 2020-23 | OOS 2024+ |
|---|---|---|---|---|
| 4% pullback swing (101 trades, median premium 7.6%, hold 28 days) | shares | +1017 / ex5 +888 / worst5 -75 / 84% | +725 | +291 / ex5 +184 / worst5 -25 |
| | 1 call, ask-bid | +345 / +266 / -50 / 63% | +204 | +142 / +78 / -22 |
| | 2 calls, ask-bid | +691 / +531 / -100 / 63% | +408 | +283 / +156 / -43 |
| RSI(2) ETFs (565 trades, premium 3.1%, hold 5 days) | shares | +336 / +313 / -38 / 73% | +164 | +171 |
| | 1 call, ask-bid | -546 / -556 / -55 / 35% | -277 | -270 |
| | 1 call, mid | +40 / +24 / -25 / 61% | +7 | +33 |
| IBIT OI-reset (14 episodes, premium 6.4%, hold 20 days, all OOS) | shares | +47.6 / ex5 -23.8 / worst5 -41.0 / 64% | | |
| | 1 call, ask-bid | +24.5 / -20.5 / -22.0 / 57% | | |
| | 2 calls, ask-bid | +49.0 / -41.0 / -44.0 / 57% | | |

- Swing sleeve: one call keeps 0.39 of the up-trade gains but takes 0.78 of the down-trade losses (bid/ask 0.84% of notional
  per round trip on single-stock options, plus time decay). Two calls trail shares in IS and match them OOS with a worse worst-5.
- RSI(2): 5-day holds can't pay the option spread (0.41% of notional) and decay out of a ~0.6% average move; calls lose even on
  the up trades (capture -0.44). Even at mid they keep only 12% of the share sum.
- IBIT: one call halves both gains and losses (capture 0.52 up / 0.54 down), so it is a smaller position, not a better one;
  two calls = shares with a slightly worse tail.

**Verdict: refuted, keep buying shares.** In no sleeve does the call beat the shares at equal delta, in IS or OOS, and the
calls never improve the tail at equal delta. The only thing the calls do is cap the loss per trade at the premium, which you
get just as well by buying fewer shares. Caveats: 101/162 swing trades had chains (EOD quotes for 83 of them, wider than 15:50);
RSI(2) entry uses the 15:50 quote on the signal day, whose close sets the signal.

## Follow-up: whole mix with the freed capital left in the stack

Script `engine/experiments/swing_wheel/atm_call_mix.py`. Mix = stack + 30% 4% pullback swing sleeve (5 slots) + RSI(2), as
`sleeves_perfect.py`. Swing share buys become 2 at-the-money ~45 DTE calls per 100 shares (ask in, bid out, mid marks);
only the premium is taken from the stack, the rest of the slot keeps earning the stack. Trades with no cached chain keep
their shares: 44 trades as calls, 29 as shares. The calls tied up 20% of the sleeve on invested days vs 42% for shares.

| CAGR / Sharpe / max DD | full 2020-03 on | IS 2020-23 | OOS 2024+ |
|---|---|---|---|
| stack alone | 44.90 / 2.36 / -10.98 | 46.77 / 2.53 / -7.27 | 42.52 / 2.17 / -9.19 |
| mix, swing sleeve in shares | 46.86 / 2.49 / -9.97 | 51.09 / 2.64 / -6.57 | 41.54 / 2.30 / -8.85 |
| mix, swing sleeve in calls | 47.64 / 2.39 / -9.97 | 51.95 / 2.47 / -7.56 | 42.24 / 2.27 / -9.14 |

Calls minus shares, summed monthly: IS +3.0% (without the top 5 months -4.6%), OOS +1.7% (without the top 5 months -0.8%).

**Verdict: not adopted.** The freed capital adds about +0.8%/yr CAGR, but Sharpe falls in both halves (IS 2.64 to 2.47,
OOS 2.30 to 2.27) and drawdown gets slightly worse. The whole gain comes from the 5 best months; without them the calls
lose in both halves. Caveats: only 44 swing trades had chains (most priced from EOD quotes, wider than 15:50); the shares
mix here (46.86 / 2.49) is a little below `sleeves_perfect.py`'s 47.67 / 2.52 (stack session calendar instead of a
rerun wheel), the same for both rows.

## Follow-up 2: searching for a call setup that beats shares on both CAGR and Sharpe

Script `engine/experiments/swing_wheel/atm_call_grid.py`: strike at the money / 5% / 10% in the money x expiration 45 / 60
days x calls always or only when the entry bid/ask < 5% of mid (shares otherwise) x sleeve weight 30 / 45 / 60% (the freed
capital lets the sleeve grow); delta-matched size; shares at the same weights as the fair comparison. Pick rule on IS
2020-23 only: both CAGR and Sharpe above the 30% share mix (52.56% / 2.68).

**No variant passes (0 of 36).** At every sleeve weight the calls have a lower Sharpe than shares at that weight, in IS and OOS:

| sleeve weight | shares CAGR / Sharpe IS, OOS | best call variant (Sharpe) IS, OOS |
|---|---|---|
| 30% | 52.56 / 2.68, 41.54 / 2.30 | 10% ITM 45d liq: 52.74 / 2.65, 41.46 / 2.29 |
| 45% | 54.48 / 2.63, 42.27 / 2.32 | 10% ITM 45d liq: 54.76 / 2.59, 42.16 / 2.31 |
| 60% | 56.24 / 2.53, 43.00 / 2.32 | 10% ITM 45d liq: 56.61 / 2.49, 42.88 / 2.31 |

- More CAGR comes only with less Sharpe: calls always at 60% reach 57.8% IS CAGR but Sharpe 2.33 and drawdown -11.3%. The
  same CAGR is available with less risk by growing the share sleeve (60% shares: 56.24 / 2.53).
- Deeper in the money and the liquidity filter both move the calls toward shares (fewer trades as calls, 16-24 of 73), never past.
- Why: a 28-day hold pays the option spread plus a month of time decay, and the capital the calls free is small (the sleeve is
  invested about 42% of the time at 30% weight, so about 6% of the account), at the stack's return.

**Verdict: refuted.** No strike, expiry, liquidity filter or sleeve size makes calls beat shares in the swing sleeve on both
CAGR and Sharpe. For more CAGR at a small Sharpe cost, grow the share sleeve instead (45%: 49.04 / 2.50 full period).

## Follow-up 3: 60 and 90 day calls (holds are ~28 days, so less decay per day held)

Script `engine/experiments/swing_wheel/atm_call_dte.py`: end-of-day chains up to 130 DTE fetched over each swing trade's hold
(`D.chain_win`, `fetch_chain_win.py`, cache `chain_win/`), expiration nearest 45 / 60 / 90 days (30-130 window), strike at the
money or 10% in the money, liquid entries only (bid/ask < 5% of mid, shares otherwise), sleeve weight 30 / 45 / 60%,
delta-matched, ask in, bid out. Whole mix, CAGR % / Sharpe, IS 2020-23 then OOS 2024+:

| sleeve | form | trades as calls | IS | OOS |
|---|---|---|---|---|
| 30% | shares | 0 | 52.55 / 2.68 | 41.58 / 2.30 |
| 30% | ATM 45d | 21 | 52.55 / 2.66 | 41.74 / 2.28 |
| 30% | ATM 60d | 39 | 52.33 / 2.63 | 42.39 / 2.29 |
| 30% | ATM 90d | 48 | 52.91 / 2.62 | 42.80 / 2.31 |
| 30% | 10% ITM 90d | 45 | 52.25 / 2.61 | 42.35 / 2.31 |
| 45% | shares | 0 | 54.47 / 2.63 | 42.31 / 2.32 |
| 45% | ATM 90d | 48 | 55.08 / 2.54 | 44.16 / 2.34 |
| 60% | shares | 0 | 56.22 / 2.53 | 43.04 / 2.32 |
| 60% | ATM 90d | 48 | 57.15 / 2.45 | 45.50 / 2.34 |

- 0 of 18 call variants pass the IS rule. Longer expiries do not fix the IS Sharpe: at every sleeve weight and strike, 60 and
  90 days have lower IS Sharpe than shares at the same weight (2.61-2.63 vs 2.68 at 30%), as 45 days did.
- Longer expiries buy more CAGR: ATM 90d adds ~0.4-0.9 pt IS and ~1.2-2.5 pt OOS over shares at the same weight; more
  trades pass the liquidity filter (48 of 101 vs 21 at 45 days), because further-out ATM spreads are narrower in % of mid.
- OOS is the only place 90 day calls beat shares on both measures (e.g. 45%: 44.16 / 2.34 vs 42.31 / 2.32); picked on OOS
  that would be fitting the test set, so not adopted. Candidate for a paper trade only if a future IS-clean reason appears.
- Check: the 30% share mix here reproduces Follow-up 2 within 0.04 pt (52.55 vs 52.56 IS); Follow-up 2's table rerun matched.
- Verdict: refuted on IS. Calls at 45, 60 or 90 days do not beat the share swing sleeve on both CAGR and Sharpe.
