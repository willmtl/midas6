# Crypto funding carry (Sharpe-4 goal, 2026-12-23): long spot + short USDT perp on Binance, delta-neutral; earns the 8h funding.
# Daily P&L per $1 spot = funding paid that day + (spot ret - perp ret) (basis change), on capital 1.3 (spot + 30% perp margin).
# Variants: always on; only when the trailing 7d funding > 0 (prior day), 0.2% round trip per switch. Free public API, cached.
import json, urllib.request, pathlib
src = open('engine/experiments/swing_wheel/stack_new_streams.py').read()
exec(src[:src.index('yf = ns')])
cdir = pathlib.Path('engine/.cache/crypto'); cdir.mkdir(exist_ok=True)
def get(url):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'x'}), timeout=30))
def funding(sym):
    f = cdir / f'funding_{sym}.parquet'
    if f.exists(): return pd.read_parquet(f).iloc[:, 0]
    out, t = [], 1546300800000
    while True:
        x = get(f'https://fapi.binance.com/fapi/v1/fundingRate?symbol={sym}&startTime={t}&limit=1000')
        if not x: break
        out += x; t = x[-1]['fundingTime'] + 1
        if len(x) < 1000: break
    s = pd.Series([float(r['fundingRate']) for r in out], pd.to_datetime([r['fundingTime'] for r in out], unit='ms'))
    s = s.groupby(s.index.normalize()).sum(); s.to_frame('f').to_parquet(f); return s
def kl(sym, fut):
    f = cdir / f'kl_{"perp" if fut else "spot"}_{sym}.parquet'
    if f.exists(): return pd.read_parquet(f).iloc[:, 0]
    base = 'https://fapi.binance.com/fapi/v1/klines' if fut else 'https://api.binance.com/api/v3/klines'
    out, t = [], 1546300800000
    while True:
        x = get(f'{base}?symbol={sym}&interval=1d&startTime={t}&limit=1000')
        if not x: break
        out += x; t = x[-1][0] + 86400000
        if len(x) < 1000: break
    s = pd.Series([float(r[4]) for r in out], pd.to_datetime([r[0] for r in out], unit='ms')); s.to_frame('c').to_parquet(f); return s
X = {}
for sym in ('BTCUSDT', 'ETHUSDT', 'SOLUSDT'):
    fr, sp, pp = funding(sym), kl(sym, False), kl(sym, True)
    d = pd.concat({'f': fr, 's': sp.pct_change(), 'p': pp.pct_change()}, axis=1).dropna()
    raw = (d.f + d.s - d.p) / 1.3
    on = (d.f.rolling(7).mean().shift() > 0).astype(float)
    gated = raw * on - on.diff().abs().fillna(0) * .002 / 1.3
    for nm, r in (('always', raw), ('7d funding > 0', gated)):
        X[f'{sym[:-4]} carry {nm}'] = (1 + r).groupby(r.index.normalize()).prod().cumprod().reindex(sess, method='ffill').pct_change().fillna(0)
X['BTC+ETH+SOL carry 7d>0 equal'] = sum(X[f'{c} carry 7d funding > 0'] for c in ('BTC', 'ETH', 'SOL')) / 3
for n, s in X.items():
    s = s[P]; print(f"{n:32s} all {fmt(s)}  IS {fmt(s[IS[P]])}  OOS {fmt(s[OOS[P]])}  corr mix {s.corr(mix[P]):.2f}  by yr " + ' '.join(f"{v:.1f}" for v in s.groupby(s.index.year).apply(sh)))
c = X['BTC+ETH+SOL carry 7d>0 equal']
print("\nmix + k x carry basket (k = capital share, IS pick shown first)")
for k in sorted((.1, .2, .3, .5, .75, 1.0), key=lambda k: -sh((mix + k * c - k * mr)[IS])):
    o = mix + k * c - k * mr   # carry capital financed on margin
    x = o[P]; print(f"  k {k}: all {fmt(x)}  IS {fmt(o[IS])}  OOS {fmt(o[OOS])}  w/o best 10 {sh(x.drop(x.nlargest(10).index)):.2f}  by yr " + ' '.join(f"{v:.1f}" for v in x.groupby(x.index.year).apply(sh)))
# Cash artefact check (like BIL in sharpe3.py round 10b): carry is near-riskless, so its raw Sharpe is mostly the cash yield.
rf = mr - .015 / 252
for n in ('BTC carry always', 'ETH carry always'):
    s = (X[n] - rf)[P]; print(f"{n} minus T-bill: all {fmt(s)}  IS {fmt(s[IS[P]])}  OOS {fmt(s[OOS[P]])}")
b = (X['BTC carry always'] + X['ETH carry always']) / 2
for k in (.25, .5, .75):
    o = ((1 - k) * mix + k * b)[P]; print(f"  (1-{k}) mix + {k} BTC/ETH carry (funded, not on margin): all {fmt(o)}  OOS {fmt(o[OOS[P]])}  excess-of-T-bill Sharpe all {sh(o - rf[P]):.2f} OOS {sh((o - rf[P])[OOS[P]]):.2f}")
print(f"  mix alone excess-of-T-bill Sharpe all {sh((mix - rf)[P]):.2f} OOS {sh((mix - rf)[OOS]):.2f}")
