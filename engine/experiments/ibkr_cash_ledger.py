# Run the stack's collateral through an IBKR-style cash ledger: cash, SGOV, and a cash reserve + SGOV, daily 2020-03..2026.
# Cash balance C = equity x (1 - need) on share-held days (the wheel's cash is spent on the assigned shares; need from
# ttt_stack_legs.parquet), equity otherwise (short puts are margined, the cash stays and earns).
# shortcut: debits of the calendars / put spreads are left in C (~1-3% of equity), same for every policy.
# IBKR Pro USD (published rules): credit = benchmark (fed funds, DFF) - 0.5%, 0 on the first $10,000, NAV >= $100k so
# no pro-rating; debit = benchmark + 1.5% to $100k, + 1.0% to $1M (blended). Interest accrues per calendar day (/360).
# SGOV = 3-month T-bill (DTB3) - 0.09% expense ratio, per calendar day (/365); trades at 1 bp (half spread + $0.005/share,
# $1 min). Policy r: hold r x equity in cash, the rest of positive C in SGOV, rebalanced when off by > band x equity.
# T+1: a sale's proceeds settle the next session, so the shortfall it covers is a debit for the days until then (the
# assignment itself settles T+1 too: shortcut, charged as a full day anyway, an upper bound on the cost).
# Output: engine/reports/ibkr_cash_ledger.txt
import numpy as np, pandas as pd

rd = lambda s: pd.read_csv(f'engine/.cache/fred/{s}.csv', parse_dates=['observation_date'], index_col=0).iloc[:, 0].apply(pd.to_numeric, errors='coerce')
L = pd.read_parquet('engine/.cache/studies/ttt_stack_legs.parquet')
sess = L.index
e = 208_627 * (1 + L.tot).cumprod()
held = L.held.astype(bool)
C = e * np.where(held, 1 - L.need, 1.0)
BM, TB = (rd(s).reindex(sess, method='ffill') / 100 for s in ('DFF', 'DTB3'))
days = pd.Series(sess, sess).diff().dt.days.shift(-1).fillna(1)   # calendar days the end-of-day balance earns
credit = lambda c, d: np.maximum(c - 10_000, 0) * np.maximum(BM[d] - .005, 0) / 360
debit = lambda c, d: -(np.minimum(c, 0)) * (BM[d] + (.015 if e[d] < 100_000 else .01)) / 360

def run(r, band, sgov=True):
    sg, inc, cost, sales, buys, short_days = 0.0, pd.Series(0.0, sess), 0.0, 0, 0, 0
    for i, d in enumerate(sess):
        c = C[d]
        if sgov:
            want = max(c - r * e[d], 0)
            if abs(want - sg) > band * e[d] or (want < sg and c - sg < 0):   # forced: cash below zero
                tr = want - sg; cst = max(abs(tr) * 1e-4, 1.0); cost += cst; inc[d] -= cst
                if tr < 0:
                    sales += 1
                    gap = c - sg                       # cash before the sale settles
                    if gap < 0: short_days += 1; inc[d] -= debit(gap, d) * days[d]
                else: buys += 1
                sg = want
        cash = c - sg
        inc[d] += (credit(cash, d) - debit(cash, d)) * days[d] + sg * max(TB[d] - .0009, 0) / 365 * days[d]
    return inc, sales, buys, short_days, cost

out = [f"equity ${e.iloc[0]:,.0f} -> ${e.iloc[-1]:,.0f}; share-held days {held.mean():.0%}; C < 0 on {(C < 0).mean():.0%} of days; "
       f"avg positive cash {C.clip(lower=0).mean() / e.mean():.0%} of equity",
       f"\n{'policy':30s} income $/yr (and % of equity/yr): full | IS 2020-23 | OOS 2024+ | extra vs cash, full  | SGOV sales / buys / days short before settle / trade cost $"]
base = None
yrs = lambda s: len(s) / 252
for nm, r, band, sg in (('cash at IBKR', 0, 0, False), ('SGOV, no reserve, band 2%', 0, .02, True), ('SGOV, no reserve, band 5%', 0, .05, True),
                        ('reserve 5% + SGOV, band 5%', .05, .05, True), ('reserve 10% + SGOV, band 5%', .10, .05, True),
                        ('reserve 20% + SGOV, band 5%', .20, .05, True)):
    inc, sa, bu, sd, cost = run(r, band, sg)
    f = lambda s: f"${s.sum() / yrs(s):8,.0f} ({(s / e).sum() / yrs(s) * 100:.2f}%)"
    if base is None: base = inc
    x = inc - base
    out.append(f"{nm:30s} {f(inc)} | {f(inc[:'2023'])} | {f(inc['2024':])} | {f(x)} IS {f(x[:'2023'])} OOS {f(x['2024':])} | {sa} / {bu} / {sd} / ${cost:,.0f}")
z = (BM - .005).clip(lower=0) - (TB - .0009).clip(lower=0)
out.append(f"\nIBKR credit minus SGOV yield (pp), yearly mean: " + ', '.join(f"{y} {v * 100:+.2f}" for y, v in z.groupby(z.index.year).mean().items()))
out.append("Lost option entries: none in a margin account (SGOV is marginable, puts are margined, not cash-secured); "
           "the 'days short' column is the T+1 gap a cash account would have to wait out.")
print('\n'.join(out)); open('engine/reports/ibkr_cash_ledger.txt', 'w').write('\n'.join(out) + '\n')
