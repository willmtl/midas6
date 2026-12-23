# Intraday-stream screen for OOS Sharpe 3 (stop hook 2026-12-22: "fetch intraday data"). Polygon 5-min regular-hours bars,
# QQQ/SPY 2019-06..2026-12 (engine/.cache/bars5m). Flat every night, 1 bp per side. Each stream scaled to 10% vol on IS,
# weight k picked on IS on the OOS-2.60 mix (stack_new_streams.py); no margin charge (no overnight position).
# Bar: lift (S2 - 2.6c)|S2 - 2.6c| / (1 - c^2) >= 2.24.
src = open('engine/experiments/swing_wheel/stack_new_streams.py').read()
exec(src[:src.index('yf = ns')])
fee = 1e-4
X = {}
for tk in ('QQQ', 'SPY'):
    rows = {}
    for f in sorted((D_.ROOT / 'bars5m' / tk).glob('*.parquet')):
        b = pd.read_parquet(f)
        if len(b) < 70: continue   # half days / gaps
        t = b.index.strftime('%H:%M'); c = pd.Series(b.close.values, t); o = pd.Series(b.open.values, t)
        if not {'09:55', '15:25', '15:55', '10:25'} <= set(t): continue
        rows[pd.Timestamp(f.stem)] = dict(o=o['09:30'], c1000=c['09:55'], c1030=c['10:25'], c1530=c['15:25'], cl=c['15:55'],
                                          hi=b.high.values[:6].max(), lo=b.low.values[:6].min(), path=c[c.index >= '10:00'].values)
    B = pd.DataFrame(rows).T.sort_index(); P_ = B.pop('path'); B = B.astype(float); B['path'] = P_; pc = B.cl.shift()
    r_first = B.c1000 / pc - 1; r_last = B.cl / B.c1530 - 1; r_day = B.c1530 / B.o - 1
    X[f'{tk} intraday momentum (prev close->10:00 sign, hold 15:30-16:00)'] = np.sign(r_first) * r_last - 2 * fee
    X[f'{tk} end-of-day momentum (open->15:30 sign, hold last 30m)'] = np.sign(r_day) * r_last - 2 * fee
    X[f'{tk} end-of-day reversal'] = -np.sign(r_day) * r_last - 2 * fee
    gap = B.o / pc - 1
    X[f'{tk} gap fade |gap|>0.5% open->10:30'] = (-np.sign(gap) * (B.c1030 / B.o - 1) - 2 * fee).where(gap.abs() > .005, 0)
    X[f'{tk} gap go |gap|>0.5% open->close'] = (np.sign(gap) * (B.cl / B.o - 1) - 2 * fee).where(gap.abs() > .005, 0)
    orb = []
    for d, x in B.iterrows():   # 30-min opening range breakout: first 5m close beyond the range after 10:00, hold to close
        p = x.path; up_ = np.argmax(p > x.hi) if (p > x.hi).any() else None; dn_ = np.argmax(p < x.lo) if (p < x.lo).any() else None
        if up_ is None and dn_ is None: orb.append(0.); continue
        if dn_ is None or (up_ is not None and up_ < dn_): orb.append(x.cl / p[up_] - 1 - 2 * fee)
        else: orb.append(p[dn_] / x.cl - 1 - 2 * fee)
    X[f'{tk} ORB 30m to close'] = pd.Series(orb, B.index)
    X[f'{tk} ORB 30m to close, calm (VIX<16)'] = X[f'{tk} ORB 30m to close'].where(D_.fred('VIXCLS').reindex(B.index, method='ffill').shift(1) < 16, 0)
    print(tk, 'days', len(B), B.index.min().date(), B.index.max().date())
rows = []; m2 = sh(mix[OOS])
for n, s in X.items():
    s = s.astype(float).reindex(sess).fillna(0); v = s[IS].std() * 252 ** .5
    if v == 0: continue
    s = s * .10 / v; c = s[OOS].corr(mix[OOS]); S2 = sh(s[OOS]); d_ = S2 - c * m2; need = d_ * abs(d_) / (1 - c * c)
    k = max((0, .1, .25, .5, 1), key=lambda k: sh((mix + k * s)[IS]))
    o = mix + k * s
    rows.append((n, round(sh(s[IS]), 2), round(S2, 2), round(c, 2), round(need, 2), k, round(sh(o[P]), 2), round(sh(o[OOS]), 2), round(sh(o[sess.year == 2024]), 2)))
R = pd.DataFrame(rows, columns="stream IS OOS corr_OOS lift(>=2.24) k_IS mix_all mix_OOS mix_2024".split()).sort_values("lift(>=2.24)", ascending=False)
print(f"mix: all {fmt(mix[P])}  OOS {fmt(mix[OOS])}"); print(R.to_string(index=False))
