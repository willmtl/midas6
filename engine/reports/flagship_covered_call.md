# Covered call on the flagship book (2026-12-24)

Question (user, 2026-12-24): sell calls on the flagship's monthly small-cap picks; which strike (delta 0.50 at the money /
0.30 / 0.20) and expiration (about 7 days re-sold weekly, about 14 days, nearest the month end) earns most?

**Verdict: refuted on real quotes.** Bought or sold at the touch, every covered-call variant loses to holding the same picks
without calls: at-the-money -48% to -78% total against +38%. At the mid, no variant beats holding the picks without calls
on total return or Sharpe. The frictionless Black-Scholes upper bound flips sign with the implied-vol assumption, so it
settles nothing. Caveat: only 55 of 245 picks had real option quotes on disk (see below), and real 15:50 quotes were
blocked: every Theta Terminal request failed with "UNAUTHENTICATED: Invalid session ID" (another terminal on the key).

## 1. Frictionless Black-Scholes upper bound (`backend/flagship_covered_call.py`)

All 245 picks, implied vol = 30-session realized vol x IVX, no spread, settled at intrinsic. At IVX 1.0 every variant
loses on total return (no call 509% / CAGR 53.0; best covered call delta 0.50 at 7 days 316% / 39.9, Sharpe 1.25 vs 1.24,
drawdown -23 vs -45). At IVX 1.25 the 7-day at-the-money call wins hugely (2352% / CAGR 112). So the answer depends entirely
on implied vol over realized vol, and only real quotes can settle it.

```
IVX 1.0  flagship picks 245, months 51, 2022-08-31..2026-10-31, median IV 50%
             no call  total      509%  CAGR   53.0  Sharpe  1.24  DD  -45.0  best3 mo   90.2  worst3 mo  -52.5
       delta 0.50 7d  total      316%  CAGR   39.9  Sharpe  1.25  DD  -23.0  best3 mo   71.8  worst3 mo  -51.0
      delta 0.50 14d  total      222%  CAGR   31.7  Sharpe  1.20  DD  -24.6  best3 mo   52.4  worst3 mo  -46.5
  delta 0.50 monthly  total      195%  CAGR   29.0  Sharpe  1.26  DD  -28.2  best3 mo   44.0  worst3 mo  -40.0
       delta 0.30 7d  total      219%  CAGR   31.3  Sharpe  1.05  DD  -29.9  best3 mo   65.7  worst3 mo  -48.3
      delta 0.30 14d  total      219%  CAGR   31.4  Sharpe  1.10  DD  -33.4  best3 mo   58.2  worst3 mo  -43.1
  delta 0.30 monthly  total      262%  CAGR   35.3  Sharpe  1.19  DD  -37.3  best3 mo   61.1  worst3 mo  -45.4
       delta 0.20 7d  total      163%  CAGR   25.6  Sharpe  0.89  DD  -37.1  best3 mo   61.7  worst3 mo  -50.2
      delta 0.20 14d  total      225%  CAGR   31.9  Sharpe  1.07  DD  -37.9  best3 mo   60.5  worst3 mo  -46.5
  delta 0.20 monthly  total      285%  CAGR   37.3  Sharpe  1.13  DD  -41.1  best3 mo   70.5  worst3 mo  -48.3

per-pick return %: median, win %, share of the summed return from the best 5% of picks
             no call  median   1.43  win   56  top-5% share     88%
       delta 0.50 7d  median   3.82  win   66  top-5% share     62%
      delta 0.50 14d  median   3.18  win   65  top-5% share     66%
  delta 0.50 monthly  median   3.80  win   74  top-5% share     60%
       delta 0.30 7d  median   2.39  win   61  top-5% share     77%
      delta 0.30 14d  median   2.85  win   61  top-5% share     75%
  delta 0.30 monthly  median   3.79  win   65  top-5% share     69%
       delta 0.20 7d  median   2.26  win   56  top-5% share     91%
      delta 0.20 14d  median   2.64  win   59  top-5% share     82%
  delta 0.20 monthly  median   3.20  win   62  top-5% share     75%

CAGR % by half: 2022-09..2024-08, 2024-09 on
             no call     -0.3    130.7
       delta 0.50 7d     17.7     65.1
      delta 0.50 14d      8.8     58.1
  delta 0.50 monthly      1.8     61.9
       delta 0.30 7d      7.9     58.6
      delta 0.30 14d      0.2     70.5
  delta 0.30 monthly     -0.2     81.3
       delta 0.20 7d      2.9     52.1
      delta 0.20 14d     -3.1     77.5
  delta 0.20 monthly     -2.1     90.2
IVX 1.25  flagship picks 245, months 51, 2022-08-31..2026-10-31, median IV 63%
             no call  total      509%  CAGR   53.0  Sharpe  1.24  DD  -45.0  best3 mo   90.2  worst3 mo  -52.5
       delta 0.50 7d  total     2352%  CAGR  112.3  Sharpe  2.35  DD  -18.8  best3 mo   96.6  worst3 mo  -40.4
      delta 0.50 14d  total     1186%  CAGR   82.4  Sharpe  2.15  DD  -17.2  best3 mo   76.7  worst3 mo  -38.4
  delta 0.50 monthly  total      592%  CAGR   57.6  Sharpe  1.96  DD  -20.6  best3 mo   59.7  worst3 mo  -36.6
       delta 0.30 7d  total     1177%  CAGR   82.1  Sharpe  1.99  DD  -21.3  best3 mo   81.9  worst3 mo  -42.4
      delta 0.30 14d  total      864%  CAGR   70.4  Sharpe  1.89  DD  -25.0  best3 mo   73.3  worst3 mo  -39.9
  delta 0.30 monthly  total      623%  CAGR   59.3  Sharpe  1.62  DD  -33.2  best3 mo   74.0  worst3 mo  -43.9
       delta 0.20 7d  total      712%  CAGR   63.7  Sharpe  1.64  DD  -29.1  best3 mo   75.8  worst3 mo  -45.2
      delta 0.20 14d  total      685%  CAGR   62.4  Sharpe  1.65  DD  -32.2  best3 mo   71.1  worst3 mo  -44.9
  delta 0.20 monthly  total      570%  CAGR   56.4  Sharpe  1.44  DD  -38.0  best3 mo   82.5  worst3 mo  -47.4

per-pick return %: median, win %, share of the summed return from the best 5% of picks
             no call  median   1.43  win   56  top-5% share     88%
       delta 0.50 7d  median   6.17  win   72  top-5% share     39%
      delta 0.50 14d  median   5.24  win   73  top-5% share     43%
  delta 0.50 monthly  median   4.77  win   76  top-5% share     43%
       delta 0.30 7d  median   4.80  win   69  top-5% share     46%
      delta 0.30 14d  median   4.34  win   69  top-5% share     49%
  delta 0.30 monthly  median   4.33  win   65  top-5% share     54%
       delta 0.20 7d  median   3.55  win   63  top-5% share     56%
      delta 0.20 14d  median   3.47  win   63  top-5% share     58%
  delta 0.20 monthly  median   3.35  win   63  top-5% share     62%

CAGR % by half: 2022-09..2024-08, 2024-09 on
             no call     -0.3    130.7
       delta 0.50 7d     66.3    168.5
      delta 0.50 14d     40.8    133.9
  delta 0.50 monthly     20.1    104.7
       delta 0.30 7d     41.6    131.9
      delta 0.30 14d     22.4    134.3
  delta 0.30 monthly     12.9    121.8
       delta 0.20 7d     26.2    110.1
      delta 0.20 14d     13.6    129.1
  delta 0.20 monthly      8.2    123.0
IVX 1.5  flagship picks 245, months 51, 2022-08-31..2026-10-31, median IV 75%
             no call  total      509%  CAGR   53.0  Sharpe  1.24  DD  -45.0  best3 mo   90.2  worst3 mo  -52.5
       delta 0.50 7d  total    13342%  CAGR  216.8  Sharpe  3.13  DD  -15.4  best3 mo  122.3  worst3 mo  -29.7
      delta 0.50 14d  total     4476%  CAGR  145.9  Sharpe  2.93  DD  -14.5  best3 mo   93.1  worst3 mo  -30.2
  delta 0.50 monthly  total     1409%  CAGR   89.4  Sharpe  2.56  DD  -18.5  best3 mo   70.2  worst3 mo  -33.2
       delta 0.30 7d  total     4317%  CAGR  143.8  Sharpe  2.71  DD  -18.7  best3 mo   97.0  worst3 mo  -36.7
      delta 0.30 14d  total     2495%  CAGR  115.2  Sharpe  2.49  DD  -20.3  best3 mo   85.2  worst3 mo  -37.2
  delta 0.30 monthly  total     1211%  CAGR   83.2  Sharpe  1.95  DD  -28.9  best3 mo   84.2  worst3 mo  -42.3
       delta 0.20 7d  total     2017%  CAGR  105.1  Sharpe  2.17  DD  -24.1  best3 mo   89.3  worst3 mo  -41.9
      delta 0.20 14d  total     1466%  CAGR   91.0  Sharpe  2.02  DD  -28.6  best3 mo   81.1  worst3 mo  -43.4
  delta 0.20 monthly  total      932%  CAGR   73.2  Sharpe  1.67  DD  -35.0  best3 mo   90.7  worst3 mo  -46.5

per-pick return %: median, win %, share of the summed return from the best 5% of picks
             no call  median   1.43  win   56  top-5% share     88%
       delta 0.50 7d  median   9.31  win   80  top-5% share     32%
      delta 0.50 14d  median   7.15  win   80  top-5% share     34%
  delta 0.50 monthly  median   5.86  win   78  top-5% share     35%
       delta 0.30 7d  median   7.09  win   72  top-5% share     37%
      delta 0.30 14d  median   5.88  win   73  top-5% share     39%
  delta 0.30 monthly  median   4.92  win   68  top-5% share     47%
       delta 0.20 7d  median   4.97  win   68  top-5% share     45%
      delta 0.20 14d  median   4.47  win   67  top-5% share     49%
  delta 0.20 monthly  median   3.61  win   64  top-5% share     56%

CAGR % by half: 2022-09..2024-08, 2024-09 on
             no call     -0.3    130.7
       delta 0.50 7d    132.0    327.6
      delta 0.50 14d     80.9    230.3
  delta 0.50 monthly     40.2    152.8
       delta 0.30 7d     80.2    226.1
      delta 0.30 14d     47.1    210.1
  delta 0.30 monthly     26.0    162.6
       delta 0.20 7d     48.4    179.9
      delta 0.20 14d     28.6    179.6
  delta 0.20 monthly     17.2    152.0
```

## 2. Real quotes (`backend/flagship_covered_call_quotes.py`, CHAIN=eod)

Fetching 15:50 quotes (engine.data.chain_day, new: the per-day fetch factored out of chain_at, same cache path) was blocked:
the Theta Terminal answered every request with "UNAUTHENTICATED: Invalid session ID". So this section uses the 16:15
end-of-day chains already cached (`engine/.cache/chain_eod`, no fetch). The 16:15 spread is wider than the 15:50 one, so
touch fills here are pessimistic; mid fills are the fair bound.

Coverage: 245 picks; 180 have no cached chain (never fetched, or the ticker lists no options); 2 no put-call parity;
7 no buy-back quote on exit day. **55 usable picks (27 tickers) in 32 of 51 months**; months without one sit in cash.
That subset is not representative: held without calls it returned 38% total / CAGR 8.0 (the full book: 509% / 53.0).
Median at-the-money spread: 20% of mid. 7-day and 14-day results nearly match because most of these names list only
monthly expirations, so both targets pick the same contract.

Method: spot from put-call parity on the formation day, moved by the Candle close ratio afterwards; strike by Black-Scholes
delta from the quote's mid implied vol (engine/vol.py); sell at the bid / buy back at the ask (touch), or both at the mid;
a call expiring before month end is settled at intrinsic on its expiry close (7-day and 14-day re-sold that day); one still
open at month end is bought back at that day's quote.

```

counts {'picks': 245, 'no_chain': 180, 'no_parity': 2, 'no_buyback': 7, 'no_strike_legs': 50, 'legs': 821, 'called': np.int64(216)}; usable picks 55 in 32 of 51 months (27 tickers); median at-the-money spread 20% of mid
                   no call  total      38%  CAGR    8.0  Sharpe  0.38  DD  -58.8  best3 mo  109.9  worst3 mo  -80.7
       delta 0.50 7d touch  total     -78%  CAGR  -29.8  Sharpe -1.28  DD  -77.9  best3 mo   16.2  worst3 mo  -71.9
         delta 0.50 7d mid  total       5%  CAGR    1.1  Sharpe  0.16  DD  -23.1  best3 mo   32.0  worst3 mo  -49.8
      delta 0.50 14d touch  total     -78%  CAGR  -29.9  Sharpe -1.33  DD  -78.0  best3 mo   14.3  worst3 mo  -69.7
        delta 0.50 14d mid  total      -0%  CAGR   -0.1  Sharpe  0.10  DD  -24.4  best3 mo   32.0  worst3 mo  -49.6
  delta 0.50 monthly touch  total     -48%  CAGR  -14.3  Sharpe -0.35  DD  -55.6  best3 mo   54.7  worst3 mo  -67.6
    delta 0.50 monthly mid  total      -9%  CAGR   -2.1  Sharpe  0.07  DD  -43.6  best3 mo   63.4  worst3 mo  -55.8
       delta 0.30 7d touch  total     -33%  CAGR   -9.0  Sharpe -0.11  DD  -57.7  best3 mo   66.4  worst3 mo  -77.4
         delta 0.30 7d mid  total       6%  CAGR    1.4  Sharpe  0.22  DD  -51.8  best3 mo   77.9  worst3 mo  -76.4
      delta 0.30 14d touch  total     -33%  CAGR   -8.9  Sharpe -0.11  DD  -57.7  best3 mo   66.4  worst3 mo  -76.4
        delta 0.30 14d mid  total      14%  CAGR    3.1  Sharpe  0.26  DD  -51.3  best3 mo   77.9  worst3 mo  -71.7
  delta 0.30 monthly touch  total     -16%  CAGR   -3.9  Sharpe  0.09  DD  -58.3  best3 mo   86.7  worst3 mo  -78.7
    delta 0.30 monthly mid  total       1%  CAGR    0.1  Sharpe  0.19  DD  -55.3  best3 mo   89.4  worst3 mo  -77.7
       delta 0.20 7d touch  total     -22%  CAGR   -5.6  Sharpe  0.03  DD  -59.6  best3 mo   76.9  worst3 mo  -78.5
         delta 0.20 7d mid  total      21%  CAGR    4.5  Sharpe  0.31  DD  -52.9  best3 mo   86.1  worst3 mo  -77.8
      delta 0.20 14d touch  total     -20%  CAGR   -5.1  Sharpe  0.04  DD  -59.0  best3 mo   76.9  worst3 mo  -77.5
        delta 0.20 14d mid  total      31%  CAGR    6.6  Sharpe  0.35  DD  -51.4  best3 mo   86.1  worst3 mo  -73.1
  delta 0.20 monthly touch  total       6%  CAGR    1.4  Sharpe  0.23  DD  -56.9  best3 mo   90.4  worst3 mo  -78.7
    delta 0.20 monthly mid  total      26%  CAGR    5.6  Sharpe  0.33  DD  -53.0  best3 mo   93.1  worst3 mo  -77.7

per-pick return %: median, win %, share of the summed return from the best 5% of picks, call P&L median (pts of the pick)
                   no call  median   0.54  win   53  top-5% share     98%
       delta 0.50 7d touch  median  -1.13  win   38  top-5% share     -7%  call P&L median  -2.78
         delta 0.50 7d mid  median   1.64  win   58  top-5% share     60%  call P&L median   1.02
      delta 0.50 14d touch  median  -1.13  win   38  top-5% share     -7%  call P&L median  -3.07
        delta 0.50 14d mid  median   1.64  win   58  top-5% share     74%  call P&L median   1.02
  delta 0.50 monthly touch  median  -0.75  win   44  top-5% share   -240%  call P&L median   0.79
    delta 0.50 monthly mid  median   0.21  win   53  top-5% share    161%  call P&L median   1.54
       delta 0.30 7d touch  median  -0.54  win   45  top-5% share   1055%  call P&L median   0.00
         delta 0.30 7d mid  median   0.21  win   53  top-5% share    111%  call P&L median   0.49
      delta 0.30 14d touch  median  -0.54  win   45  top-5% share   1130%  call P&L median   0.00
        delta 0.30 14d mid  median   0.21  win   53  top-5% share    105%  call P&L median   0.65
  delta 0.30 monthly touch  median  -0.60  win   47  top-5% share    205%  call P&L median   0.50
    delta 0.30 monthly mid  median   0.02  win   51  top-5% share    134%  call P&L median   1.06
       delta 0.20 7d touch  median   0.26  win   51  top-5% share    282%  call P&L median   0.00
         delta 0.20 7d mid  median   2.43  win   58  top-5% share    101%  call P&L median   0.45
      delta 0.20 14d touch  median   0.26  win   51  top-5% share    272%  call P&L median   0.00
        delta 0.20 14d mid  median   2.43  win   58  top-5% share     94%  call P&L median   0.50
  delta 0.20 monthly touch  median   1.33  win   55  top-5% share    129%  call P&L median   0.40
    delta 0.20 monthly mid  median   1.33  win   58  top-5% share     98%  call P&L median   0.75

CAGR % by half: 2022-09..2024-08, 2024-09 on; then the call P&L sum (pts) on picks whose shares rose vs fell
                   no call    -30.7     65.2
       delta 0.50 7d touch    -28.9    -30.6   rose  -431.7  fell    71.4
         delta 0.50 7d mid     -1.9      4.0   rose  -275.9  fell   192.3
      delta 0.50 14d touch    -30.3    -29.5   rose  -432.5  fell    67.2
        delta 0.50 14d mid     -3.9      3.7   rose  -276.8  fell   183.2
  delta 0.50 monthly touch    -27.0     -0.0   rose  -276.4  fell    98.2
    delta 0.50 monthly mid    -18.9     17.2   rose  -212.5  fell   133.6
       delta 0.30 7d touch    -27.3     12.9   rose  -169.2  fell    37.7
         delta 0.30 7d mid    -21.9     30.3   rose  -106.6  fell    55.3
      delta 0.30 14d touch    -28.1     14.5   rose  -170.1  fell    38.0
        delta 0.30 14d mid    -23.0     36.5   rose  -107.5  fell    61.0
  delta 0.30 monthly touch    -28.5     27.7   rose  -111.9  fell    32.4
    delta 0.30 monthly mid    -27.1     35.9   rose   -88.7  fell    43.2
       delta 0.20 7d touch    -29.7     25.3   rose  -122.2  fell    19.6
         delta 0.20 7d mid    -23.2     40.5   rose   -67.0  fell    39.1
      delta 0.20 14d touch    -29.8     26.7   rose  -122.5  fell    21.3
        delta 0.20 14d mid    -23.5     46.8   rose   -67.3  fell    47.1
  delta 0.20 monthly touch    -27.8     40.6   rose   -67.6  fell    23.4
    delta 0.20 monthly mid    -25.7     48.2   rose   -46.1  fell    35.2
```

Reading (tails, not means):
- Touch: every at-the-money variant loses on most picks (median pick -1.13% vs +0.54%, win 38% vs 53%). Calls give up
  -432 pts of summed return on the picks that rose and win back only +71 on the ones that fell.
- Mid: the best rows (delta 0.20, 14 days and monthly) give 26-31% total / Sharpe 0.33-0.35, against 38% / 0.38 without
  calls, with the same drawdown (-51 to -53 vs -59). The call capped the rising picks (-46 to -67 pts) for less than it
  won on the falling ones (+35 to +47).
- Halves: the first half (2022-09..2024-08) loses with or without calls (no call -30.7%/yr; at-the-money mid at 7 days
  -1.9%/yr: the call cushioned the drawdown). The second half (2024-09 on) is +65.2%/yr without calls and every covered
  call gives up part of it (best: delta 0.20 monthly mid 48.2%).
- The flagship earns from a few big winners (best 5% of picks = 98% of the summed return). Calls cap exactly those.

Open: rerun with CHAIN=1550 (default) once the Theta Terminal session is fixed: it fetches only the needed days per pick
(formation day, roll days, exit day), about 245 x 3-6 sessions. Per-pick data: `engine/reports/data/flagship_covered_call_quotes_eod.csv`.
