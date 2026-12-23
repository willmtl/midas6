"""VXX put spread after a VIX spike (video 1uiPBgKS2ZY, QuantConnect 2019-02..2026-11: 14 trades, 12 winners, +27.9% total,
maxDD 7.2%, avg trade +43%; an outright put about the same). Rules from the video: enter when VIX closes > 26 (FRED close,
not 15:00) unless VIX / VIX3M > 1.15; buy the ~6-month ATM VXX put, sell the put at half the spot, same expiry; add one
equal second spread if VIX rises 20% above the first entry's VIX while it is open; each spread risks 5% of the account;
exit at +100% (checked on weekly marks, shortcut: the video checks daily) or 21 days before expiry. Fills at 15:50
ThetaData NBBO, halfway between mid and the far side. Also the outright ATM put on the same dates. Spot = strike where
the call and put mids cross. Chains fetched per needed day only (every 5th session while open), cached under
chain_1550/VXX/days/<day>_all. After a reverse split the contract is looked up under the VXX1/VXX2 roots too."""
import numpy as np
import pandas as pd
from engine import data

DAYKEY = 'chain_1550/VXX/days/{:%Y%m%d}_all'


def chain(d):
    def fetch():
        out = []
        for root in ('VXX', 'VXX1', 'VXX2'):
            df = data._theta_call(lambda c: data._chain_frame(c.option_history_quote(
                symbol=root, expiration='*', date=d.date(), interval='1m', start_time='15:50:00', end_time='15:50:00')),
                f'vxx {root} {d:%Y-%m-%d}')
            if df is not None and len(df):
                out.append(df.assign(root=root))
        return pd.concat(out) if out else pd.DataFrame(columns=['expiration', 'strike', 'right', 'bid', 'ask', 'root'])
    c = data._cached(DAYKEY.format(d), fetch)
    c['expiration'] = pd.to_datetime(c.expiration)
    return c[(c.bid >= 0) & (c.ask > 0)]


def px(c, exp, k, right='P'):
    q = c[(c.expiration == exp) & (np.isclose(c.strike, k)) & (c.right == right)]
    if not len(q):
        return None
    q = q.iloc[0]
    return q.bid, q.ask


v = pd.concat({'v': data.fred('VIXCLS'), 'v3': data.fred('VXVCLS')}, axis=1).ffill()['2019-02':].dropna()
sess = data.bars('VXX', '2019-01-01').index
v = v.reindex(sess).ffill().dropna()
trades, i, days = [], 0, list(v.index)
open_until = None
while i < len(days):
    d = days[i]
    if (open_until is None or d > open_until) and v.v[d] > 26 and v.v[d] / v.v3[d] <= 1.15:
        legs = [d]
        j = i + 1
        while j < len(days) and days[j] < d + pd.Timedelta(days=150):
            if v.v[days[j]] >= 1.2 * v.v[d]:
                legs.append(days[j]); break
            j += 1
        for e in legs:
            trades.append(e)
        open_until = None   # set after pricing (exit known then); next episode must wait for all legs
        res_end = []
        for e in legs:
            c = chain(e)
            if not len(c):
                print('no chain', e.date()); continue
            c = c[c.root == 'VXX']
            dte = (c.expiration - e).dt.days
            exp = c.expiration[(dte >= 150) & (dte <= 240)]
            if not len(exp):
                print('no 6m expiry', e.date()); continue
            exp = exp.iloc[(( (exp - e).dt.days - 182).abs()).argmin()]
            ce = c[c.expiration == exp]
            m = ce.assign(mid=(ce.bid + ce.ask) / 2).pivot_table(index='strike', columns='right', values='mid')
            spot = (m.C - m.P).abs().idxmin()
            kl = m.index[np.abs(m.index - spot).argmin()]
            ks = m.index[np.abs(m.index - spot / 2).argmin()]
            (lb, la), (sb, sa) = px(ce, exp, kl), px(ce, exp, ks)
            cost_s = (lb + la) / 2 / 2 + la / 2 - ((sb + sa) / 2 / 2 + sb / 2)
            cost_p = (lb + la) / 2 / 2 + la / 2
            last = exp - pd.Timedelta(days=21)
            marks = [x for x in days if e < x <= last][4::5]
            if marks and marks[-1] != max(x for x in days if x <= last):
                marks.append(max(x for x in days if x <= last))
            res = {'entry': e.date(), 'vix': round(v.v[e], 1), 'exp': exp.date(), 'kl': kl, 'ks': ks, 'spot': spot,
                   'cost_s': cost_s, 'cost_p': cost_p, 'worst_s': 0.0}
            done_s = done_p = False
            for x in marks:
                cx = chain(x)
                got = None
                for root in ('VXX', 'VXX1', 'VXX2'):
                    cr = cx[cx.root == root]
                    a, b = px(cr, exp, kl), px(cr, exp, ks)
                    if a and b:
                        got = a, b; break
                if not got:
                    continue
                (lb, la), (sb, sa) = got
                val_s = (lb + la) / 2 / 2 + lb / 2 - ((sb + sa) / 2 / 2 + sa / 2)
                val_p = (lb + la) / 2 / 2 + lb / 2
                res['worst_s'] = min(res['worst_s'], val_s / cost_s - 1)
                if not done_s and (val_s >= 2 * cost_s or x == marks[-1]):
                    res['ret_s'], res['exit_s'], done_s = val_s / cost_s - 1, x.date(), True
                if not done_p and (val_p >= 2 * cost_p or x == marks[-1]):
                    res['ret_p'], res['exit_p'], done_p = val_p / cost_p - 1, x.date(), True
                if done_s and done_p:
                    break
            res_end.append(pd.Timestamp(res.get('exit_s', last)))
            trades[-len(legs) + legs.index(e)] = res
            print({k: (round(x, 3) if isinstance(x, float) else x) for k, x in res.items()}, flush=True)
        open_until = max(res_end) if res_end else d
    i += 1
T = pd.DataFrame([t for t in trades if isinstance(t, dict)])
out = [__doc__.split('\n')[0], T.round(3).to_string()]
for k in ('s', 'p'):
    r = T[f'ret_{k}'].dropna()
    acct = (0.05 * r).sum()
    out.append(f"{'spread' if k == 's' else 'put   '}: n {len(r)} win {(r > 0).mean()*100:.0f}% mean {r.mean()*100:+.0f}% median "
               f"{r.median()*100:+.0f}% worst {r.min()*100:+.0f}% | account (5% each, simple sum) {acct*100:+.1f}%, "
               f"without the best trade {(acct - 0.05 * r.max())*100:+.1f}%")
txt = '\n'.join(out)
print(txt)
open('engine/reports/vxx_spike_putspread.txt', 'w').write(txt + '\n')
