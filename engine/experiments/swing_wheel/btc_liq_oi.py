# BTC after a liquidation flush, bought when open interest is back at its pre-flush level (the user's idea, 2026-12-23).
# Flush = OI (BTC coins, Bybit BTCUSDT perp) falls >= X% in 3 days while price falls >= Y%. Entry: first day OI >= its
# 3-day-pre-flush max (within 60 days), at that day's close; hold H days. Cash otherwise. Compared with buying right after
# the flush and with BTC 20d trend; then as an overlay on the base. IS 2020-23 / OOS 2024+.
# shortcut: Bybit OI only (no Binance/CME, no true liquidation feed: OI drop + price drop is the proxy); daily UTC closes.
import os, json, time, urllib.request, contextlib, io, itertools
import numpy as np, pandas as pd
P = 'engine/.cache/bybit_btc_oi.parquet'
def get(u):
    return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'x'}), timeout=20).read())['result']
if not os.path.exists(P):
    oi, k, end = {}, {}, int(time.time() * 1000)
    while True:   # OI, 200 days a page, back to the start
        r = get(f"https://api.bybit.com/v5/market/open-interest?category=linear&symbol=BTCUSDT&intervalTime=1d&limit=200&endTime={end}")['list']
        if not r: break
        oi.update({int(x['timestamp']): float(x['openInterest']) for x in r}); end = min(oi) - 1
    end = int(time.time() * 1000)
    while True:
        r = get(f"https://api.bybit.com/v5/market/kline?category=linear&symbol=BTCUSDT&interval=D&limit=1000&end={end}")['list']
        if not r: break
        k.update({int(x[0]): float(x[4]) for x in r}); end = min(k) - 1
        if len(r) < 1000: break
    D = pd.DataFrame({'oi': pd.Series(oi), 'px': pd.Series(k)}); D.index = pd.to_datetime(D.index, unit='ms').normalize()
    D.sort_index().dropna().to_parquet(P)
D = pd.read_parquet(P); D = D[~D.index.duplicated()]
print(f"Bybit BTCUSDT daily OI + close: {D.index[0].date()} to {D.index[-1].date()}, {len(D)} days")
ret = D.px.pct_change().fillna(0)
def events(X, Y):
    flush = (D.oi / D.oi.shift(3) - 1 <= -X) & (D.px / D.px.shift(3) - 1 <= -Y)
    pre = D.oi.shift(3).rolling(3).max()
    ev = []
    for t in np.flatnonzero(flush.values):
        if ev and t <= ev[-1][0] + 5: continue          # one event per cluster
        lvl = pre.iloc[t]; back = np.flatnonzero(D.oi.values[t + 1:t + 61] >= lvl)
        ev.append((t, t + 1 + back[0] if len(back) else None))
    return ev
def stream(ev, H, wait=True):
    pos = np.zeros(len(D))
    for t, e in ev:
        s = e if wait else t
        if s is not None: pos[s + 1:s + 1 + H] = 1     # bought at the close of day s
    return ret * pos, pos
def st(r):
    e = (1 + r).cumprod(); y = len(r) / 365
    sh = r.mean() / r.std() * 365 ** .5 if r.std() else 0
    return f"{(e.iloc[-1] ** (1 / y) - 1) * 100:6.1f}/{sh:5.2f}/{(e / e.cummax() - 1).min() * 100:6.1f}"
IS, OOS = D.index < '2024-01-01', D.index >= '2024-01-01'
row = lambda n, r, p, ne: print(f"{n:34s}| n {ne:3d} in mkt {p.mean()*100:4.0f}% | all {st(r)} | IS {st(r[IS])} | OOS {st(r[OOS])}")
row('BTC buy and hold', ret, np.ones(len(D)), 0)
tr = (D.px > D.px.shift(20)).shift(fill_value=False).astype(float); row('BTC 20d trend', ret * tr, tr, 0)
print("CAGR/Sharpe/maxDD on calendar days; n = flushes, entries = those whose OI got back within 60 days")
for X, Y, H in itertools.product((.10, .15, .20), (.05, .10), (10, 20, 40)):
    ev = events(X, Y); n_in = sum(e is not None for _, e in ev)
    r, p = stream(ev, H); row(f"flush OI-{X:.0%} px-{Y:.0%} H{H} OI back ({n_in})", r, p, len(ev))
    r, p = stream(ev, H, wait=False); row(f"   same, buy right after flush", r, p, len(ev))
# The user's version: the flush takes OI back down to a previous level (OI <= OI L days ago, and >= X% under its
# 30-day max), then OI stabilises (range of the last S days within 5%), then buy at the close; hold H days.
def reset(X, L, S, H):
    oi = D.oi.values; mx = D.oi.rolling(30).max().values; pos = np.zeros(len(D)); n = 0; armed = -1
    for t in range(max(L, 30), len(D)):
        if oi[t] <= oi[t - L] and oi[t] <= (1 - X) * mx[t]: armed = t     # leverage reset seen
        w = oi[t - S + 1:t + 1]
        if armed >= 0 and t - armed <= 30 and w.max() / w.min() - 1 <= .05 and pos[t] == 0:
            pos[t + 1:t + 1 + H] = 1; n += 1; armed = -1
    return ret * pos, pos, n
print("\nReset then stable (the user's rule): OI <= OI L days ago and X% under its 30d max, then S days within 5%")
for X, L, S, H in itertools.product((.10, .20), (30, 90), (3, 7), (20, 40)):
    r, p, n = reset(X, L, S, H); row(f"reset X{X:.0%} L{L} S{S} H{H}", r, p, n)
# overlay on the base (no shorts), like the BTC 20d trend test in liquidation_safe_mix.py
D0, ret0 = D, ret
with contextlib.redirect_stdout(io.StringIO()):
    exec(open('engine/experiments/swing_wheel/best_mix_regime.py').read())
D, ret = D0, ret0   # the exec'd script reuses these names
def ovl(r):
    return (1 + r).cumprod().reindex(sess, method='ffill').pct_change().fillna(0).reindex(Z.index) - bil.reindex(Z.index)
print("\nOverlay on the base (excess, 1.5%/yr margin spread on the weight)")
show('base (no margin)', Z['base'])
show('base + btc 20d trend 0.05', Z['base'] + .05 * Z['btc 20d trend'] - SP * .05)
for X, Y, H in ((.10, .05, 20), (.15, .05, 20), (.10, .10, 20), (.15, .10, 40)):
    r, _ = stream(events(X, Y), H); o = ovl(r)
    for w in (.05, .10):
        show(f"base + flush {X:.0%}/{Y:.0%} H{H} {w:.2f}", Z['base'] + w * o - SP * w)
for X, L, S, H in ((.10, 30, 3, 20), (.10, 90, 7, 40), (.20, 30, 3, 20), (.20, 90, 7, 40)):
    o = ovl(reset(X, L, S, H)[0])
    for w in (.05, .10): show(f"base + reset X{X:.0%} L{L} S{S} H{H} {w:.2f}", Z['base'] + w * o - SP * w)
# best standalone OOS cell (picked after seeing OOS: snooped), alone and with btc 20d trend
o = ovl(reset(.10, 30, 7, 20)[0])
for w in (.05, .10): show(f"base + reset X10% L30 S7 H20 {w:.2f}", Z['base'] + w * o - SP * w)
show("base + btc trend 0.05 + reset 0.05", Z['base'] + .05 * Z['btc 20d trend'] + .05 * o - SP * .10)
print(f"corr reset vs btc 20d trend (daily, sessions): {o.corr(Z['btc 20d trend']):.2f}")
