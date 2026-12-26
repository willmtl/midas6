# Box-spread financing (saved 2026-12-26, for later: leverage is off for now)

Cheapest way to borrow if we ever add leverage. Measured rate: `engine/reports/box_rate.md`.

## What it is
Four options, same expiry, two strikes K1 < K2: bull call spread (long K1 call, short K2 call) + bear put spread (long K2 put,
short K1 put). At expiry it is worth exactly (K2 - K1) x 100 whatever the index does, so today's price is that amount discounted
at the market rate.

## Borrowing = selling the box (short box)
Sell K1 call, buy K2 call, buy K1 put, sell K2 put. Cash in now, pay back the width at expiry.

Example: SPX 5000/6000, 1 year. Pays back $100,000; you receive ~ $95,500 today; implied rate ~ 4.7%.

## How to do it
1. European, cash-settled index options only: SPX, or XSP (1/10 size) for small accounts. Never SPY/QQQ (American: early
   assignment breaks the box).
2. Long expiry, wide strikes: fewer contracts per dollar, spread paid once over the whole life.
3. One 4-leg combo, limit order. Price = width / (1 + r)^T; start near the T-bill rate, walk down slowly. Never cross the
   spread (see rates below). boxtrades.com shows rates people get.
4. Margin account needed; portfolio margin treats the box as near riskless, Reg-T holds about the width as margin (check buying
   power in IBKR).
5. US tax: SPX/XSP are Section 1256 (60/40); the interest shows up as a capital loss.
6. Roll the legs before expiry.

## How cheap (XSP, cached quotes 2026-12-11, 20-56 DTE)
- At mid: 4.3-4.5%/yr.
- Crossing the spread on all 4 legs: 28%+/yr on 1-2 month boxes.
- Spread cost per year ~ four half-spreads / width / years: a 1-year wide box turns it into ~0.1-0.3%/yr, so all-in ~4.4-4.8%.
- IBKR margin (published tiers): benchmark +1.5% under $100k, +1% to $1M, +0.5% to $50M, i.e. ~5-6%. Box saves ~1-1.5%/yr on
  the borrowed amount, less as the account grows.
- Not measured: boxes > 60 DTE (not in cache), real combo fills.

## Risks
- Combo fills at a worse rate than mid.
- It is still leverage: if the account drops, the broker can liquidate the other positions.

## Alternatives
Futures (Micro Nasdaq-100, Micro Bitcoin) carry the financing inside the price, about the same rate; not tested yet.
