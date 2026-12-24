"""Late-week bull take (L) on the best stack A+D+L+H, re-checked with daily marks.
L in wheel_combo_full.py IS the late-week take (QQQ > 200d SMA at prior close, 1-3 sessions left, put in profit, QQQ +0.5%
intraday): there it is booked at the old put's expiry and its re-sold put overlaps the next wheel put. New here:
  - every leg marked to the chain mid each session (A and H already were; D's four calendar legs now too)
  - L filled at the trigger day's close: buy back the wheel put at the ask, sell a new 7d 0.20 put at the bid (slip 0.25, $0.65)
  - L replaces the next wheel put: that put is cancelled (long leg at the wheel's own fill, marked daily, closed when the wheel
    closes it); 'overlap' keeps it (two short puts at once), as modelled
  - margin: peak short-put notional / equity (Reg T cash-secured view) and the worst instant -20% gap loss (intrinsic)
Placebo: same number of late-week days drawn at random (1-3 sessions left, 200d filter, put in profit at the close, no
intraday +0.5% condition), 200 draws. Subsamples: drop 10% of the takes, seeds 0-11.
shortcut: assignment of L's own put or of a cancelled put is cash-settled at intrinsic (no shares, no calls after it);
only the first wheel put after a take is cancelled (a roll of it stays); good enough to rank, not a live fill model.
FILL=5m: L filled at the 5-min trigger bar instead (buyback at the slot ask, new put nearest 0.20 delta at the slot bid, same
expiry as the close pick); placebo days act at 10:30; report wheel_stack_late_5m.txt."""
import os
import numpy as np
import pandas as pd
L_ = open('engine/experiments/wheel_leads_combo.py').read().splitlines()
HB = {}
exec('\n'.join(L_[:23] + L_[93:125]), HB)
overlay_b = HB['overlay_b']
exec(open('engine/experiments/wheel_dcal_fix.py').read().split('miss = sorted')[0])   # e, log, held, W, dc, B6, bt, sess, edge, fs, IS, OOS
from engine import data
from engine.backtest import pick
from engine import vol
from engine.experiments.wheel import stats

t, S = W.t, W.S
FM = os.environ.get('FILL') == '5m'
SL = {}                                    # (day, put index) -> (5-min slot, QQQ there): trigger bar, else 10:30
slip, fee = 0.25, 0.0065
legsA = (('P', 0.10, -1), ('P', 0.02, 1))
wid = {d: (sk - lk) / S[d] for d, _, sk, lk, _ in W.LOG}
kA = lambda d: np.floor(min(2, 0.15 / wid.get(d, np.inf)) * e[d] / S[d] / 100) * 100 * S[d] / e[d]
pA = W.path(W.HN, k=kA, legs=legsA, fee=0.65, slip=0.25)[0] - e; logA = list(W.LOG)
pH = overlay_b(e, otm=0.03, k=1e9)


def q(d, k, x):
    z = t.quote(d, 'P', k, x)
    return z if z is not None and z[1] > 0 else None


def leg(d0, p0, k, x, n, end, ep=None):
    """$ path of n puts (n > 0 long) entered d0 at p0, marked mid daily (never below intrinsic when unquoted), closed at
    `end`: intrinsic if end is the expiry session, else ep (or the mid)."""
    out, last = {}, p0
    xs = sess[min(sess.searchsorted(pd.Timestamp(x)), len(sess) - 1)]
    for day in sess[(sess > d0) & (sess <= end)]:
        intr = max(k - S[day], 0)
        z = q(day, k, x)
        m = intr if day >= xs else (ep if day == end and ep is not None else ((z[0] + z[1]) / 2 if z else max(last, intr)))
        out[day] = n * (m - last); last = m
    return pd.Series(out, dtype=float)


# D daily: four legs at mid, rescaled so each week ends at its booked P&L (fees, missing-leg fix)
rD, pDd = dcal_ret(dc, 0.0), pd.Series(0.0, sess)
for d, r in dc.iterrows():
    s7, s30 = B6.legs(t, bt, d, 7), B6.legs(t, bt, d, 30, 7)
    X7 = s7[0].expiration.iloc[0]
    L4 = [(side, r[side + 'K'], X7, -1) for side in 'PC'] + [(side, r[side + 'K'], s30[j].loc[r[side + 'K']].expiration, 1) for j, side in enumerate('PC')]
    deb = sum(r[s + 'mid'][0] for s in 'PC'); u = 0.01 * e[d] / deb
    last = [(s7 if n < 0 else s30)[j].loc[K, ['bid', 'ask']].mean() for (side, K, _, n), j in zip(L4, (0, 1, 0, 1))]
    cum = 0.0
    for day in sess[(sess > d) & (sess < r.x)]:
        for i, (side, K, X, n) in enumerate(L4):
            z = t.quote(day, side, K, X)
            last[i] = (z[0] + z[1]) / 2 if z and z[1] > 0 else last[i]
        v = sum(n * m for (_, _, _, n), m in zip(L4, last)) * u
        pDd[day] += v - deb * u - cum; cum = v - deb * u
    pDd[r.x] += 0.01 * e[d] * rD[d] - cum
pD = pDd.cumsum()

# wheel puts: (sale, strike, wheel fill, expiry, closed by the wheel on, shares)
CL = ('rolled', 'took', 'stopped P', 'assigned')
WP = []
for i, l in enumerate(log):
    if l[1] == 'sold P' and pd.Timestamp(l[4]) <= sess[-1]:
        f, x = pd.Timestamp(l[0]), pd.Timestamp(l[4])
        xs = sess[min(sess.searchsorted(x), len(sess) - 1)]
        c = next((pd.Timestamp(m[0]) for m in log[i + 1:] if m[1] in CL and pd.Timestamp(m[0]) > f), xs)
        WP.append((f, l[2], l[3], x, min(c, xs), np.floor(e[f] / l[2] / 100) * 100))
q200 = bt.t['QQQ'].ind.adj.reindex(sess).ffill()
bull = (q200 > q200.rolling(200).mean()).shift(1, fill_value=False)
cand = []                                  # (day, put index, intraday +0.5% first)
for j, (f, k, prem, x, c, n) in enumerate(WP):
    for d in sess[(sess > f) & (sess < c)]:
        if int(((sess > d) & (sess <= x)).sum()) > 3 or not bull[d]:
            continue
        z = q(d, k, x)
        if z is None or z[1] + slip * (z[1] - z[0]) + fee >= prem:
            continue
        try:
            b = data.bars_5m('QQQ', d.date())
        except Exception:
            b = pd.DataFrame()
        up = False
        if not b.empty:
            px = b.close.copy(); px.index = (px.index + pd.Timedelta(minutes=5)).strftime('%H:%M')
            m = px[px.index < '15:55'] / S[sess[sess.get_loc(d) - 1]] - 1
            hit = m[m >= 0.005]
            up = not hit.empty and bool((m.loc[:hit.index[0]] > -0.005).all())
            sl = hit.index[0] if up else ('10:30' if '10:30' in px.index else None)
            if sl:
                SL[(d, j)] = (sl, float(px[sl]))
        cand.append((d, j, up))
print(f"wheel puts {len(WP)}, late-week candidates {len(cand)}, with +0.5% trigger {sum(u for *_, u in cand)}", flush=True)

PC = {}


def fill5(d, j, k, x, row):
    """(buyback at the slot ask, new-put row at the slot) or None when the slot has no quote."""
    if (d, j) not in SL:
        return None
    sl, sp = SL[(d, j)]
    hm = lambda z: z[(z.right == 'P') & (z.bid > 0) & (z.ask >= z.bid) & (z.timestamp.dt.strftime('%H:%M') == sl)]
    try:
        o, z = hm(data.chain_5m('QQQ', d.date(), pd.Timestamp(x).date())), hm(data.chain_5m('QQQ', d.date(), pd.Timestamp(row.expiration).date()))
    except Exception:
        return None
    o = o[o.strike == k]
    if o.empty or z.empty:
        return None
    T = ((pd.Timestamp(row.expiration).tz_localize('America/New_York') + pd.Timedelta(hours=16) - z.timestamp).dt.total_seconds() / vol.YEAR_SECONDS).to_numpy()
    r = bt.rate.get(d, 0)
    z = z.assign(ad=np.abs(vol.bs_delta(sp, z.strike, T, vol.implied_vol((z.bid + z.ask) / 2, sp, z.strike, T, 'P', r), 'P', r))).dropna(subset=['ad'])
    if z.empty:
        return None
    a = z.loc[(z.ad - 0.20).abs().idxmin()].copy(); a['expiration'] = row.expiration
    return o.ask.iloc[0] + slip * (o.ask.iloc[0] - o.bid.iloc[0]) + fee, a


def take(d, j):
    """(old-put buyback path, new put path, next wheel put cancel path, index of the cancelled put, new put (k, x, n))"""
    if (d, j) in PC:
        return PC[(d, j)]
    f, k, prem, x, c, n = WP[j]
    z = q(d, k, x)
    bo = z[1] + slip * (z[1] - z[0]) + fee
    row = pick(t.surface(d, 'P', bt.rate.get(d, 0)), 0.20, 7, (0.10, 0.30), bt.cfg.costs)
    if FM and row is not None:
        fill = fill5(d, j, k, x, row)
        if fill is None:
            PC[(d, j)] = None; return None
        bo, row = fill
    old = leg(d, bo, k, x, n, c, None if c >= sess[sess.searchsorted(x)] else
              (lambda w: w[1] if w else None)(q(c, k, x)))
    if row is None or pd.Timestamp(row.expiration) > sess[-1]:
        PC[(d, j)] = None; return None
    nx = pd.Timestamp(row.expiration); nxs = sess[min(sess.searchsorted(nx), len(sess) - 1)]
    nn = np.floor(e[d] / row.strike / 100) * 100
    new = leg(d, row.bid - slip * (row.ask - row.bid) - fee, row.strike, nx, -nn, nxs)
    nxt = next((i for i in range(j + 1, len(WP)) if d < WP[i][0] < nxs), None)
    can = pd.Series(dtype=float)
    if nxt is not None:
        f2, k2, p2, x2, c2, n2 = WP[nxt]
        can = leg(f2, p2, k2, x2, n2, c2, None if c2 >= sess[sess.searchsorted(x2)] else (lambda w: w[1] if w else None)(q(c2, k2, x2)))
    PC[(d, j)] = (old, new, can, nxt, (row.strike, nxs, nn, d))
    return PC[(d, j)]


def book(rows, replace=True):
    """Cumulative $ path of the takes in rows (one per put, date order; a put already cancelled by an earlier take is skipped)."""
    p, gone, used = pd.Series(0.0, sess), set(), []
    for d, j in sorted(rows):
        if j in gone:
            continue
        tk = take(d, j)
        if tk is None:
            continue
        old, new, can, nxt, info = tk
        for s in (old, new) + ((can,) if replace else ()):
            p = p.add(s, fill_value=0)
        if replace and nxt is not None:
            gone.add(nxt)
        used.append((d, j))
    return p.reindex(sess, fill_value=0).cumsum(), used


trig = sorted({j: (d, j) for d, j, u in sorted(cand, reverse=True) if u}.values())     # first trigger per put
pLr, usedR = book(trig, True)
pLo, usedO = book(trig, False)
lr = pd.read_csv('engine/live/state/wheel_intraday_late_rows.csv', parse_dates=['d', 'f', 'x'])
lr = lr[(lr.kind == 'up 0.50%') & bull.reindex(lr.d).values].sort_values('d').groupby('f').head(1)
pLm = pd.Series((lr.tot * lr.f.map(lambda f: e[f]) / lr.k).values, lr.x.values).groupby(level=0).sum().reindex(sess, fill_value=0).cumsum()
print(f"takes: modelled {len(lr)}, daily replace {len(usedR)}, overlap {len(usedO)}", flush=True)

pDm = overlay(e, dc, rD, 0.01) - e
V = {'wheel alone': 0 * e, 'A+D+L+H as modelled (D, L booked)': pA + pDm + pLm + pH, 'A+D+H daily (no late take)': pA + pD + pH,
     'A+D+H + L overlap daily': pA + pD + pH + pLo, 'A+D+H + L replace daily': pA + pD + pH + pLr}


def gap20(withA, withL, replace):
    """Worst instant -20% gap loss, % of equity: shares + every open short/long put at intrinsic."""
    bk = [(f, c, k, n, -1) for f, k, _, _, c, n in WP]
    if withA:
        bk += [(a, b, sk, n, -1) for a, b, sk, lk, n in logA] + [(a, b, lk, n, 1) for a, b, sk, lk, n in logA if lk is not None]
    if withL:
        for d, j in (usedR if replace else usedO):
            old, new, can, nxt, (k, nxs, nn, _) = take(d, j)
            f, k0, _, x0, c0, n0 = WP[j]
            bk += [(d, c0, k0, n0, 1), (d, nxs, k, nn, -1)]
            if replace and nxt is not None:
                f2, k2, _, _, c2, n2 = WP[nxt]; bk.append((f2, c2, k2, n2, 1))
    worst, notion = 0.0, 0.0
    for d in sess:
        S1 = S[d] * 0.8
        loss = 0.2 * e[d] if held[d] else 0.0
        no = 0.0
        for a, b, k, n, sg in bk:
            if a <= d < b:
                loss -= sg * n * max(k - S1, 0); no -= sg * n * k
        worst, notion = max(worst, loss / e[d]), max(notion, no / e[d])
    return worst, notion


mo = lambda g: g.resample('ME').last().pct_change().fillna(g.resample('ME').last().iloc[0] / g.iloc[0] - 1)
out = [f"Task: stack the late-week up-0.5% take + re-sell (QQQ > 200d) on A+D+L+H, daily marks, margin, {'5-min trigger-bar' if FM else 'close'} fills, overlap check.",
       f"Overlap: L in A+D+L+H already IS this late-week take (wheel_combo_full.py); new = daily marks of all legs, {'trigger-bar' if FM else 'close'} fills,",
       "L replacing the next wheel put instead of overlapping it, gap/notional check.",
       f"takes: as modelled (5-min fills) {len(lr)}, daily {'5-min' if FM else 'close'} fills {len(usedR)} (replace) / {len(usedO)} (overlap)", "",
       f"{'variant':38s} {'all CAGR/Shp/DD':22s} {'H1 <=2023':22s} {'H2 2024+':22s} edge all/H1/H2       worst mo  gap-20% notional"]
G = {}
for nm, p in V.items():
    g = e + p; G[nm] = g
    wm = mo(g)
    gp = gap20(nm != 'wheel alone', ' L' in nm or 'L+H' in nm, 'replace' in nm)
    out.append(f"{nm:38s} {fs(g):22s} {fs(g[IS]):22s} {fs(g[OOS]):22s} {edge(g, 'all'):+6.2f} {edge(g[IS], 'is'):+6.2f} {edge(g[OOS], 'oos'):+6.2f}"
               f"  {wm.min() * 100:+5.1f}% {wm.idxmin():%Y-%m}  {gp[0] * 100:5.1f}%  {gp[1]:.2f}x")
    print(out[-1], flush=True)

base = G['A+D+H daily (no late take)']; sb = stats(base)['sharpe']; eb = edge(base, 'all')
for tag, rows, rep in (('replace', usedR, True), ('overlap', usedO, False)):
    g0 = G[f'A+D+H + L {tag} daily']; s0 = stats(g0)['sharpe']
    w = []
    for seed in range(12):
        rng = np.random.default_rng(seed)
        keep = [r for r in rows if rng.random() >= 0.10]
        g = e + pA + pD + pH + book(keep, rep)[0]
        w.append((stats(g)['sharpe'] > sb, edge(g, 'all') > eb))
    rng, ps = np.random.default_rng(42), []
    bypu = pd.DataFrame(cand, columns=['d', 'j', 'u']).groupby('j').d.apply(list)
    for _ in range(200):
        pj = rng.choice(bypu.index, len(rows), replace=False)
        g = e + pA + pD + pH + book([(bypu[j][rng.integers(len(bypu[j]))], j) for j in pj], rep)[0]
        ps.append((stats(g)['sharpe'], edge(g, 'all')))
    ps = np.array(ps)
    out.append(f"L {tag}: subsample wins vs stack (drop 10% takes, 12 seeds) Sharpe {sum(a for a, _ in w)}/12 edge {sum(b for _, b in w)}/12 | "
               f"placebo 200 random late-week days: Sharpe mean {ps[:, 0].mean():.2f} p {(ps[:, 0] >= s0).mean():.3f}, "
               f"edge mean {ps[:, 1].mean():+.2f} p {(ps[:, 1] >= edge(g0, 'all')).mean():.3f}")
    print(out[-1], flush=True)
out.append("edge = CAGR pts vs the plain wheel at the constant leverage with the same max DD. notional = peak short-put strike notional / equity.")
out.append("shortcut: L/cancelled puts cash-settled at intrinsic; only the first wheel put after a take cancelled; no margin interest.")
_dst = f"engine/reports/wheel_stack_late{'_5m' if FM else ''}.txt"
_tmp = str(_dst) + ".tmp"
open(_tmp, 'w').write('\n'.join(out) + '\n')
os.replace(_tmp, _dst)
