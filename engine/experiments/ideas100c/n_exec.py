"""Ideas 4, 6, 8, 11 (engine/reports/new_ideas_2026-12-26b.md), 2026-12-26: execution measurements on the live stack's QQQ wheel
(trades from the rerun live stack, stack_var.py VAR=base: engine/.cache/studies/n100c_diag_base.json 'wlog', wheel equity in
n100c_wheel_base.csv). Data: chain1m/QQQ 1525_<sale>_<expiry> minute quotes 15:25-16:00 on 160 put-sale days, chain_1550/QQQ
days, bars1m_m/QQQ (Polygon 1m incl. extended hours), dividends/QQQ.
  4  limit ladder: post the put at the 15:40 mid, one cent toward the bid each minute, cross at the 15:50 bid.
     fill rules (quotes only, no prints): conservative = filled when a later minute's bid >= our limit;
     touch = filled when our limit <= that minute's mid (half the queue). gain = fill - 15:50 bid, bp of strike.
  6  put-call parity switch: when the sold put's 15:50 bid-ask (% of mid) > 1.5x the same-strike call's, sell the call and buy
     100 shares instead. synthetic put credit = call bid + K e^(-rT) - S ask + dividends paid in the life; minus $0.005/share
     a side and one extra stock round trip (half-spread 1 cent) when the call expires out of the money. gain vs put bid.
  8  expiry pin: the wheel's put still open at expiry, QQQ within 0.3% of the strike at 14:00. Close at the 15:50 ask vs
     hold: after-hours risk = put out of the money at 16:00 but in the money at some minute to 17:30 (exercise cut-off).
  11 ex-dividend: wheel calls open over a QQQ ex-date, in the money the session before with extrinsic (mid - intrinsic) <
     the dividend -> early assignment likely; dividend lost = dividend x shares; bp of the wheel's equity a year."""
import json, glob
import numpy as np
import pandas as pd
C = 'engine/.cache/'
D = json.load(open(C + 'studies/n100c_diag_base.json'))
L = pd.DataFrame([(pd.Timestamp(r[0]), r[1], *(r[2:] + [None] * 3)[:3]) for r in D['wlog']], columns=['d', 'ev', 'K', 'bid', 'exp'])
L['K'] = pd.to_numeric(L.K, errors='coerce'); L['bid'] = pd.to_numeric(L.bid, errors='coerce'); L['exp'] = pd.to_datetime(L.exp, errors='coerce')
W = pd.read_csv(C + 'studies/n100c_wheel_base.csv', index_col=0, parse_dates=True)
SP = L[L.ev == 'sold P'].reset_index(drop=True); SC = L[L.ev == 'sold C'].reset_index(drop=True)
print(f"wheel (rerun live stack): {len(SP)} puts sold, {len(SC)} calls sold, {(L.ev == 'assigned').sum()} assignments, "
      f"{(L.ev == 'rolled').sum()} early closes ('rolled')")
_m = {}


def m1(d):                                                   # QQQ 1m bars (extended hours) for that day
    k = f"{d:%Y-%m}"
    if k not in _m:
        f = C + f'bars1m_m/QQQ/{k}.parquet'
        _m[k] = pd.read_parquet(f) if glob.os.path.exists(f) else None
    x = _m[k]
    return None if x is None else x[x.index.date == d.date()]


_c = {}


def c1550(d):
    if d not in _c:
        f = C + f'chain_1550/QQQ/days/{d:%Y%m%d}.parquet'
        _c[d] = pd.read_parquet(f) if glob.os.path.exists(f) else None
        if _c[d] is not None:
            _c[d]['expiration'] = pd.to_datetime(_c[d].expiration)
    return _c[d]


def q(d, right, K, x):
    c = c1550(d)
    if c is None:
        return None
    r = c[(c.right == right) & (c.strike == K) & (c.expiration == x)]
    return (float(r.bid.iloc[0]), float(r.ask.iloc[0])) if len(r) else None


def spot(d, hm):
    b = m1(d)
    if b is None or not len(b):
        return np.nan
    b = b.between_time('09:30', hm)
    return float(b.close.iloc[-1]) if len(b) else np.nan


# ------------------------------------------------------------------ 4 and 6
F = sorted(glob.glob(C + 'chain1m/QQQ/1525_*.parquet'))
R4, R6 = [], []
dv = pd.read_parquet(sorted(glob.glob(C + 'dividends/QQQ_*.parquet'))[-1]); dv['ex'] = pd.to_datetime(dv.ex_dividend_date)
tb = pd.read_parquet(sorted(glob.glob(C + 'fred/DTB3_*.parquet'))[-1]); tb = (tb.set_index(pd.to_datetime(tb['date']))['value'] if 'date' in tb else tb.iloc[:, 0]).astype(float) / 100
for f in F:
    a, x = f.split('_')[-2], f.split('_')[-1][:8]; d0, xe = pd.Timestamp(a), pd.Timestamp(x)
    s = SP[(SP.d == d0) & (SP.exp == xe)]
    if not len(s):
        continue
    K = float(s.K.iloc[0]); m = pd.read_parquet(f); m['hm'] = m.timestamp.dt.strftime('%H:%M')
    p = m[(m.right == 'P') & (m.strike == K)].set_index('hm'); c = m[(m.right == 'C') & (m.strike == K)].set_index('hm')
    if '15:50' not in p.index or '15:40' not in p.index:
        continue
    b50, a50 = p.loc['15:50', 'bid'], p.loc['15:50', 'ask']
    L0 = round((p.loc['15:40', 'bid'] + p.loc['15:40', 'ask']) / 2, 2)
    fc = ft = None
    for i, hm in enumerate([f'15:{mm}' for mm in range(41, 50)]):
        lim = max(L0 - .01 * (i + 1), b50 if hm == '15:49' else 0)
        if hm not in p.index:
            continue
        if fc is None and p.loc[hm, 'bid'] >= lim:
            fc = lim
        if ft is None and lim <= (p.loc[hm, 'bid'] + p.loc[hm, 'ask']) / 2:
            ft = lim
    fc, ft = fc if fc is not None else b50, ft if ft is not None else b50
    R4.append((d0, K, b50, a50, L0, fc, ft, (fc - b50) / K * 1e4, (ft - b50) / K * 1e4))
    if '15:50' in c.index:
        S = spot(d0, '15:50'); T = (xe - d0).days / 365; r = tb.asof(d0)
        divs = dv[(dv.ex > d0) & (dv.ex <= xe)].cash_amount.sum()
        syn = c.loc['15:50', 'bid'] + K * np.exp(-r * T) - (S + .005) + divs
        ST = spot(xe, '16:00')
        extra = (.005 + .01 if ST < K else .005) / 1  # commission+half-spread to sell shares if call expires OTM
        pp, cc = (a50 - b50) / ((a50 + b50) / 2), (c.loc['15:50', 'ask'] - c.loc['15:50', 'bid']) / ((c.loc['15:50', 'ask'] + c.loc['15:50', 'bid']) / 2)
        R6.append((d0, K, pp, cc, b50, syn - .005 - extra, (syn - .005 - extra - b50) / K * 1e4))
R4 = pd.DataFrame(R4, columns=['d', 'K', 'bid', 'ask', 'mid40', 'fill_cons', 'fill_touch', 'gain_cons', 'gain_touch'])
print(f"\n=== 4: limit ladder 15:40-15:50 on {len(R4)} wheel put sales with minute quotes ({R4.d.min():%Y-%m-%d}..{R4.d.max():%Y-%m-%d}) ===")
for k in ('cons', 'touch'):
    g = R4['gain_' + k]; IS = R4.d.dt.year <= 2023
    print(f"  {k:5s}: gain vs 15:50 bid median {g.median():+.2f} bp of strike, mean {g.mean():+.2f}, > 0 on {(g > 0).mean():.0%}, "
          f"< 0 on {(g < 0).mean():.0%}; IS median {g[IS].median():+.2f}, OOS {g[~IS].median():+.2f}; worst {g.min():+.2f}")
print(f"  15:50 put bid-ask median {((R4.ask - R4.bid) / ((R4.ask + R4.bid) / 2)).median():.1%} of mid; half-spread "
      f"{((R4.ask - R4.bid) / 2 / R4.K * 1e4).median():.2f} bp of strike")
R6 = pd.DataFrame(R6, columns=['d', 'K', 'put_spr', 'call_spr', 'put_bid', 'syn', 'gain'])
sw = R6[R6.put_spr > 1.5 * R6.call_spr]
print(f"\n=== 6: put-call parity switch on {len(R6)} sales ===")
print(f"  put bid-ask median {R6.put_spr.median():.1%} of mid vs same-strike call {R6.call_spr.median():.1%}; switch condition met on {len(sw)}")
print(f"  synthetic (buy-write) minus put bid, all sales: median {R6.gain.median():+.2f} bp of strike; switch days: median "
      f"{sw.gain.median() if len(sw) else np.nan:+.2f} bp, sum {sw.gain.sum() if len(sw) else 0:+.1f} bp over {len(sw)} weeks "
      f"= {sw.gain.sum() / max(len(R6), 1):+.2f} bp a sale week")

# ------------------------------------------------------------------ 8
print("\n=== 8: expiry pin (put still open at expiry, QQQ within 0.3% of the strike at 14:00) ===")
R8 = []
for _, s in SP.iterrows():
    nxt = L[(L.d > s.d) & (L.d <= s.exp)]
    if (nxt.ev == 'rolled').any() or s.exp not in W.index:
        continue
    S14, S50, S16 = spot(s.exp, '14:00'), spot(s.exp, '15:50'), spot(s.exp, '16:00')
    if not abs(S14 / s.K - 1) < .003:
        continue
    b = m1(s.exp); ah = b.between_time('16:01', '17:30').low.min() if b is not None and len(b) else np.nan
    qq = q(s.exp, 'P', s.K, s.exp); ask = qq[1] if qq else np.nan
    close_cost = ask - max(s.K - S50, 0)                       # extrinsic paid to close at 15:50
    flip = S16 >= s.K and ah < s.K                             # out of the money at the close, in the money after hours
    R8.append((s.exp, s.K, S14, S16, ah, ask, close_cost / s.K * 1e4, flip, (s.K - ah) / s.K * 1e4 if flip else 0.))
R8 = pd.DataFrame(R8, columns=['exp', 'K', 'S14', 'S16', 'ah_low', 'ask', 'cost_bp', 'flip', 'flip_bp'])
yrs = (SP.exp.max() - SP.d.min()).days / 365.25
print(f"  cases {len(R8)} in {yrs:.1f} years ({len(R8) / yrs:.1f} a year); close cost (ask - intrinsic at 15:50) median "
      f"{R8.cost_bp.median():.2f} bp of strike, sum {R8.cost_bp.sum():.1f} bp")
print(f"  after-hours flips (OTM at 16:00, ITM by 17:30): {int(R8.flip.sum())}; depth sum {R8.flip_bp.sum():.1f} bp of strike; "
      f"settled ITM at 16:00 anyway: {(R8.S16 < R8.K).sum()}")
if len(R8):
    print(R8.round(3).to_string())

# ------------------------------------------------------------------ 11
print("\n=== 11: ex-dividend early assignment on the wheel's calls ===")
R11 = []
for _, s in SC.iterrows():
    for _, v in dv[(dv.ex > s.d) & (dv.ex <= s.exp)].iterrows():
        pd_ = W.index[W.index < v.ex]
        if not len(pd_):
            continue
        p0 = pd_[-1]; qq = q(p0, 'C', s.K, s.exp); S = spot(p0, '15:50')
        if qq is None or not S == S:
            continue
        intr = max(S - s.K, 0); ext_ = (qq[0] + qq[1]) / 2 - intr
        n = int(W.wheel_eq.asof(s.d) // (s.K * 100))
        risk = intr > 0 and ext_ < v.cash_amount
        R11.append((v.ex, s.d, s.K, S, intr, ext_, v.cash_amount, risk, v.cash_amount * 100 * n / W.wheel_eq.asof(p0) * 1e4 if risk else 0.))
R11 = pd.DataFrame(R11, columns=['ex', 'sold', 'K', 'S', 'intr', 'extr', 'div', 'risk', 'lost_bp'])
print(f"  calls open over an ex-date: {len(R11)}; ITM with extrinsic < dividend: {int(R11.risk.sum()) if len(R11) else 0}; "
      f"dividend at stake {R11.lost_bp.sum() if len(R11) else 0:.1f} bp of wheel equity in {yrs:.1f} years = "
      f"{(R11.lost_bp.sum() if len(R11) else 0) / yrs:.2f} bp a year")
if len(R11):
    print(R11.round(3).to_string())
