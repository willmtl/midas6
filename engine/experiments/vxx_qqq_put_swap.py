# Swap part of a new QQQ wheel put for the VXX put spread after a VIX spike. Events: VXX spike entries (VIX > 26,
# VIX/VIX3M <= 1.15, incl. the 1.2x add-on; per-trade returns from engine/reports/vxx_spike_putspread.txt). For each
# event, the stack's wheel put sales (stack_ns.pkl WP: fill, strike, premium, expiry, close, shares) filled within 5
# sessions after the entry: cut a share s of those contracts (their P&L: premium at the bid minus the 15:50 ask at the
# close day, or intrinsic at expiry) and put s x 5% of equity into the VXX spread (the study's sizing).
# Change in % of equity per event = -s x put P&L / equity + s x 5% x spread return. "Vol keeps rising" = VIX 5 sessions
# after the entry above entry VIX. Output engine/reports/vxx_qqq_put_swap.txt
import re, pickle, numpy as np, pandas as pd
from engine import data
z = pickle.load(open('engine/.cache/studies/stack_ns.pkl', 'rb'))   # our own dump (swing_wheel/stack_orders_dump.py)
S, e, sess, Q = z['S'], z['e'], z['sess'], z['Q']
rows = [l.split() for l in open('engine/reports/vxx_spike_putspread.txt') if re.match(r'^\d+\s+\d{4}-', l)]
V = pd.DataFrame([dict(entry=pd.Timestamp(r[1]), vix=float(r[2]), ret=float(r[10]), exit=pd.Timestamp(r[11])) for r in rows])
vix = data.fred('VIXCLS').reindex(sess).ffill()
def put_pnl(f, k, prem, x, c, n):
    c = min(c, x)
    q = Q.get((c, 'P', k, x))
    cost = q[1] if c < x and q is not None and np.isfinite(q[1]) else max(k - S.asof(c), 0)
    return (prem - cost) * n
out, R = [], []
for _, v in V.iterrows():
    if v.entry < sess[0]: continue
    i = sess.searchsorted(v.entry); win = sess[i:i + 6]
    sales = [w for w in z['WP'] if win[0] <= pd.Timestamp(w[0]) <= win[-1]]
    eq = e.asof(v.entry)
    pp = sum(put_pnl(*w) for w in sales) / eq
    up = vix.iloc[min(i + 5, len(sess) - 1)] > v.vix
    R.append(dict(entry=v.entry.date(), vix=v.vix, sales=len(sales), put=pp, vxx=0.05 * v.ret, opp=0.05 * (e.asof(v.exit) / eq - 1), rising=up))
R = pd.DataFrame(R); R['oos'] = pd.to_datetime(R.entry) >= '2024-01-01'
out.append(R.round(4).to_string())
for s in (0.25, 0.5, 1.0):
    R['chg'] = s * (R.vxx - R.put - R.opp) * (R.sales > 0)   # no wheel sale that week -> nothing to swap; opp = the stack's return on the tied-up 5% over the VXX hold
    m = R[R.sales > 0]
    out.append(f's {s:.2f}: events with a wheel sale {len(m)}/{len(R)} | change sum {m.chg.sum()*100:+.2f} pt of equity '
               f'(IS {m[~m.oos].chg.sum()*100:+.2f}, OOS {m[m.oos].chg.sum()*100:+.2f}) median {m.chg.median()*100:+.2f} win {(m.chg > 0).mean():.0%} '
               f'worst {m.chg.min()*100:+.2f} best {m.chg.max()*100:+.2f} ex-best {(m.chg.sum()-m.chg.max())*100:+.2f} | '
               f'vol rising n{m.rising.sum()} sum {m[m.rising].chg.sum()*100:+.2f}, not rising n{(~m.rising).sum()} sum {m[~m.rising].chg.sum()*100:+.2f}')
out.append('put = wheel put P&L of the matched sales, % of equity (cut s of it); vxx = 5% x spread return; opp = 5% x stack return entry..VXX exit (the collateral the spread ties up). VXX legs run ~5 months, the put ~1 week.')
print('\n'.join(out)); open('engine/reports/vxx_qqq_put_swap.txt', 'w').write('\n'.join(out) + '\n')
