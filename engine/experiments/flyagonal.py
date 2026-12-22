"""Flyagonal (Steve Guns on Theta Profits, y_7vCLAcc9c): call broken-wing butterfly above the market + put diagonal below.
SPX example at 6360: long 6370 / short 2x 6420 / long 6480 calls 8-10 DTE; short put ~3% below at the same expiry, long
put further out (16-20 DTE). Take at +10% of capital at open, always out 3-4 days before the front expiry, discretionary
rolls not modelled. No SPXW EOD chains cached, so SPY / QQQ / IWM (he says he trades SPX, RUT, QQQ) with strikes scaled as
% of spot. Long put offset below the short not stated: DIAG (default 0.8% of spot, 0 = calendar). One BWB + one diagonal.
Capital = BWB max loss + diagonal debit + strike gap (Reg T). Entry every 5 sessions, daily close marks, fills at
bid/ask (FILL=0) or mid (FILL=0.5). Missing leg on a mark = intrinsic (EOD chains drop deep-ITM legs, never skip)."""
import os
import numpy as np
import pandas as pd
from engine import data

DIAG, FILL, TAKE = float(os.environ.get('DIAG', .008)), float(os.environ.get('FILL', 0)), float(os.environ.get('TAKE', .10))
OUT_DTE = 4

for tk in os.environ.get('TKS', 'SPY,QQQ,IWM').split(','):
    ch = pd.concat([data.chain_eod(tk, y) for y in range(2020, 2027)])
    ch = ch[(ch.bid > 0) & (ch.ask >= ch.bid)]
    q = ch.set_index(['date', 'expiration', 'right', 'strike'])[['bid', 'ask']].sort_index()
    q = q[~q.index.duplicated()]
    days = sorted(ch.date.unique())

    def spot(d):
        x = ch[(ch.date == d)]
        for e in sorted(x.expiration.unique()):  # nearest expiry quoted on both rights
            y = x[x.expiration == e].pivot_table(index='strike', columns='right', values=['bid', 'ask'])
            m = ((y['bid'] + y['ask']) / 2).dropna() if {'C', 'P'} <= set(y['bid'].columns) else pd.DataFrame()
            if len(m):
                k = (m.C - m.P).abs().idxmin()
                return k + m.C[k] - m.P[k]

    def px(d, e, r, k, S, side):
        """Price to trade one leg: side +1 = buy, -1 = sell. Missing quote = intrinsic."""
        try:
            b, a = q.loc[(d, e, r, k)]
        except KeyError:
            return max((S - k) if r == 'C' else (k - S), 0.0)
        mid = (b + a) / 2
        return (a if side > 0 else b) * (1 - FILL) + mid * FILL

    def strike(d, e, r, target):
        ks = q.loc[(d, e, r)].index
        return ks[np.abs(ks - target).argmin()]

    rows = []
    for i in range(0, len(days) - 1, 5):
        d = days[i]
        exps = ch[ch.date == d].expiration.unique()
        dte = (pd.DatetimeIndex(exps) - d).days
        f = [e for e, n in zip(exps, dte) if 8 <= n <= 10]
        if not f:
            continue
        fe = min(f, key=lambda e: abs((e - d).days - 9))
        n = (fe - d).days
        b = [e for e, x in zip(exps, dte) if 2 * n - 3 <= x <= 2 * n + 3]
        if not b:
            continue
        be = min(b, key=lambda e: abs((e - d).days - 2 * n))
        S = spot(d)
        if S is None:
            continue
        k1, k2, k3 = (strike(d, fe, 'C', S * m) for m in (1.0016, 1.0094, 1.0189))
        kp = strike(d, fe, 'P', S * .97)
        kl = strike(d, be, 'P', S * (.97 - DIAG))
        if not (k1 < k2 < k3) or kl > kp:
            continue
        legs = [(fe, 'C', k1, 1), (fe, 'C', k2, -2), (fe, 'C', k3, 1), (fe, 'P', kp, -1), (be, 'P', kl, 1)]
        cost = sum(s * px(d, e, r, k, S, s) for e, r, k, s in legs)  # net debit (negative = credit)
        bwb = sum(s * px(d, e, r, k, S, s) for e, r, k, s in legs[:3])
        cap = max(bwb + max((k3 - k2) - (k2 - k1), 0), bwb, 0) + max(cost - bwb, 0) + (kp - kl)
        if cap <= 0:
            continue
        for d2 in days[i + 1:]:
            S2 = spot(d2)
            if S2 is None:
                continue
            val = sum(s * px(d2, e, r, k, S2, -s) for e, r, k, s in legs)
            pnl = val - cost
            if pnl >= TAKE * cap or (fe - d2).days <= OUT_DTE:
                break
        else:  # data ends before the exit: trade not finished
            continue
        pb = sum(s * px(d2, e, r, k, S2, -s) for e, r, k, s in legs[:3]) - bwb
        rows.append(dict(d=d, bwb=pb / cap, diag=(pnl - pb) / cap, mv=S2 / S - 1, ret=pnl / cap, hit=pnl >= TAKE * cap, days=days.index(d2) - i, cap=cap / S))
    r = pd.DataFrame(rows).set_index('d')
    st = lambda x: (f"n {len(x):3d} mean {x.mean():+.2%} win {(x > 0).mean():.0%} worst {x.min():+.1%} "
                    f"Sharpe {x.mean() / x.std() * np.sqrt(52):5.2f} CAGR {(1 + x).prod() ** (52 / len(x)) - 1:+.1%} "
                    f"DD {((1 + x).cumprod() / (1 + x).cumprod().cummax().clip(lower=1) - 1).min():+.1%}")
    print(f"{tk} flyagonal DIAG {DIAG} FILL {FILL} TAKE {TAKE}: take hit {r.hit.mean():.0%}, mean days {r.days.mean():.1f}, "
          f"capital {r.cap.mean():.1%} of spot")
    if os.environ.get('DIAGN'):
        print(r[['bwb', 'diag', 'mv']].describe().round(3).to_string())
        w = r.loc['2025-06-01':'2025-09-15']; print('Jun-Sep 2025:', st(w.ret)); print(w.round(3).to_string())
    print(f"  all {st(r.ret)}\n  IS  {st(r.ret[r.index <= '2023-12-31'])}\n  OOS {st(r.ret[r.index > '2023-12-31'])}", flush=True)
