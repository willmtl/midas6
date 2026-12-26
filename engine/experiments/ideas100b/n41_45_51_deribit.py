"""New ideas 41-45 and 51 (crypto, Deribit, engine/reports/new_ideas_2026-12-26.md), 2026-12-26.
Deribit BTC option trades exist only for 08:00-09:00 UTC each day from 2024-11-21 (engine/.cache/deribit/options_trades),
so every trade-based signal is out of sample only: thresholds are trailing ranks (no lookahead) and results are split into
two halves (H1 2024-11-21..2025-11-30, H2 2025-12-01..). A signal from the 08-09 UTC hour of day D is known before the UTC
close of D; forward BTC returns run from that close (btc_fwd), and sleeve gates use pv() (applied from the next US session,
whose BTC leg return starts at the UTC close of D at the earliest), so nothing overlaps.
41 put/call volume ratio (BTC amount, puts / calls), 60-day trailing rank terciles -> BTC next 5 days, sleeve per tercile,
   gate the sleeve off in the top or bottom tercile.
42 aggressor-buy call trades of 50+ BTC in one print -> BTC next 7 days (event study by half, de-clustered).
43 front-week (2-10 days) near-ATM IV above 60-120 day near-ATM IV -> buy BTC for 20 days, per episode; QQQ-session BTC
   overlay in the main strategy.
44 quarterly expiry (last Friday of Mar/Jun/Sep/Dec) drift, Monday before -> Monday after, per expiry 2020-2026 (klines);
   pin: max-traded-amount strike (open interest is not in the data) of the expiring contracts over the 7 days before vs
   the settlement index, per expiry (monthly expiries too for n).
45 volatility risk premium: DVOL (Deribit 30-day implied index, daily from 2021-03; the trade-tape 30-day ATM IV is checked
   against it 2024-11+) minus 7-day realized (crypto1h) -> sleeve Sharpe by tercile (IS cut-offs 2021-04..2023), gate the
   worst IS tercile.
51 far-out-of-the-money call share: call amount at strikes >= 1.5x index / all call amount (open interest not in data), 5-day
   mean rising fast (10-day change in its trailing top tercile) -> trim the sleeve 50%; drawdowns avoided vs gains given up."""
exec(open('engine/experiments/ideas100b/mixh.py').read())
exec(open('engine/experiments/ideas100b/xh.py').read())
w0 = main()
H2 = pd.Timestamp('2025-12-01')

d = pd.concat(pd.read_parquet(f) for f in sorted(_g.glob('engine/.cache/deribit/options_trades/btc_opt_trades_0800_*.parquet')))
d = d.drop_duplicates('trade_id')
p = d.instrument_name.str.split('-', expand=True)
d['exp'] = pd.to_datetime(p[1], format='%d%b%y') + pd.Timedelta(hours=8)
d['K'] = p[2].astype(float); d['rt'] = p[3]
d['t'] = d.time.dt.tz_localize(None); d['day'] = d.t.dt.normalize()
d['dte'] = (d.exp - d.t).dt.total_seconds() / 86400; d['m'] = np.log(d.K / d.index_price)
days = pd.DatetimeIndex(sorted(d.day.unique()))
print(f"\nDeribit trades: {len(d):,} prints, {len(days)} days {days[0].date()}..{days[-1].date()} (08-09 UTC only)")


def halves(lbl, flag, y, nm='BTC'):
    """flag, y on UTC days; on vs off by half: n, median, mean, p10, hit (bp)."""
    z = pd.DataFrame({'f': flag.reindex(days).astype(bool), 'y': y.reindex(days)}).dropna()
    print(f"  {lbl}: {nm} forward, flag on vs off (bp)")
    for hn, m in (('H1', z.index < H2), ('H2', z.index >= H2), ('all', z.index >= z.index[0])):
        print(f"    {hn:3s} " + " | ".join(f"{'on ' if k else 'off'} n {len(g):4d} med {g.y.median() * 1e4:7.1f} mean {g.y.mean() * 1e4:7.1f} "
                                          f"p10 {g.y.quantile(.1) * 1e4:7.1f} hit {(g.y > 0).mean():.0%}" for k, g in z[m].groupby('f')))


def terc(lbl, s, y, nm='BTC'):
    z = pd.DataFrame({'s': s, 'y': y.reindex(s.index)}).dropna()
    z['t'] = np.where(z.s <= 1 / 3, 1, np.where(z.s <= 2 / 3, 2, 3))
    print(f"  {lbl}: {nm} forward by trailing-rank tercile (bp)")
    for hn, m in (('H1', z.index < H2), ('H2', z.index >= H2)):
        print(f"    {hn} " + " | ".join(f"T{k} n {len(g):3d} med {g.y.median() * 1e4:7.1f} mean {g.y.mean() * 1e4:7.1f} p10 {g.y.quantile(.1) * 1e4:7.1f} "
                                       f"hit {(g.y > 0).mean():.0%}" for k, g in z[m].groupby('t')))
    return z.t


SL = B['btc sleeve']; SP = B['pos btc sleeve']


def sleeve_by(lbl, t_ix, cuts=(('IS', IS), ('OOS', ~IS))):
    """the saved BTC sleeve leg (return per $1 of overlay) on the sessions it is held, by group of a lagged label on ix."""
    print(f"  {lbl}: BTC sleeve leg on held sessions, by group (daily bp, Sharpe)")
    for nm, m in cuts:
        z = pd.DataFrame({'t': t_ix[m], 'r': (SL / SP.where(SP > 0))[m]}).dropna()
        print(f"    {nm:3s} " + " | ".join(f"{k} n {len(g):4d} mean {g.r.mean() * 1e4:6.1f} med {g.r.median() * 1e4:6.1f} "
                                          f"Sharpe {g.r.mean() / g.r.std() * 252 ** .5:5.2f}" for k, g in z.groupby('t')))


OH = [('OOS H1', (ix >= '2024-11-22') & (ix < H2)), ('OOS H2', ix >= H2)]

# ---------------------------------------------------------------- 41
print("\n=== 41: Deribit put/call volume ratio (08-09 UTC, BTC amount) ===")
pc = d[d.rt == 'P'].groupby('day').amount.sum() / d[d.rt == 'C'].groupby('day').amount.sum()
pc = pc.reindex(days)
print(f"  P/C ratio median {pc.median():.2f}, p10 {pc.quantile(.1):.2f}, p90 {pc.quantile(.9):.2f}")
rk = pc.rolling(60, min_periods=30).rank(pct=True)
for h in (5, 20): terc(f"P/C 60d rank", rk, btc_fwd(h), f"BTC next {h}d")
tix = pv(pd.Series(np.where(rk <= 1 / 3, 1, np.where(rk <= 2 / 3, 2, 3)), rk.index).where(rk.notna()).dropna())
sleeve_by("P/C tercile (T1 = calls heavy)", tix.where(ix >= '2024-11-22').replace(0, np.nan), OH)
btcgate("41 sleeve off when P/C in its top tercile (put-heavy)", pv((rk > 2 / 3).astype(float)).rsub(1))
btcgate("41 sleeve off when P/C in its bottom tercile (call-heavy)", pv((rk <= 1 / 3).astype(float)).rsub(1))

# ---------------------------------------------------------------- 42
print("\n=== 42: aggressor-buy call prints of 50+ BTC ===")
blk = d[(d.rt == 'C') & (d.direction == 'buy') & (d.amount >= 50)]
ev42 = blk.groupby('day').amount.sum().reindex(days).fillna(0) > 0
print(f"  {len(blk)} prints on {int(ev42.sum())} of {len(days)} days; total {blk.amount.sum():,.0f} BTC; "
      f"median strike / index {np.exp(blk.m).median():.2f}, median days to expiry {blk.dte.median():.0f}")
halves("block call buy day", ev42, btc_fwd(7), 'BTC next 7d')
first = ev42 & ~(ev42.shift(1).rolling(7, min_periods=1).max().fillna(0) > 0)
halves("block call buy, first in 7 days", first, btc_fwd(7), 'BTC next 7d')
big = blk.groupby('day').amount.sum().reindex(days).fillna(0) >= 200
halves("block call buys >= 200 BTC in the hour", big, btc_fwd(7), 'BTC next 7d')
print(f"  sell-side control: aggressor-sell call prints of 50+ BTC")
sblk = d[(d.rt == 'C') & (d.direction == 'sell') & (d.amount >= 50)].groupby('day').amount.sum().reindex(days).fillna(0) > 0
halves("block call sell day", sblk, btc_fwd(7), 'BTC next 7d')

# ---------------------------------------------------------------- 43
print("\n=== 43: front-week IV above 3-month IV (term-structure inversion) ===")
def wiv(q):
    return (q.iv * q.amount).groupby(q.day).sum() / q.amount.groupby(q.day).sum()
fr = wiv(d[(d.dte >= 2) & (d.dte <= 10) & (d.m.abs() < .05)]); bk = wiv(d[(d.dte >= 60) & (d.dte <= 120) & (d.m.abs() < .10)])
ts = (fr - bk).reindex(days)
print(f"  front-week minus 3-month IV, vol points: median {ts.median():+.1f}, p10 {ts.quantile(.1):+.1f}, p90 {ts.quantile(.9):+.1f}; "
      f"both legs present {ts.notna().mean():.0%} of days")
inv = (ts > 0).fillna(False)
st43 = inv & ~(inv.shift(1).rolling(20, min_periods=1).max().fillna(0) > 0)
y20 = btc_fwd(20)
print(f"  inverted on {int(inv.sum())} days; episodes (first inverted day after 20 non-inverted days): {int(st43.sum())}")
for dd in days[st43.to_numpy()]:
    print(f"    {dd.date()} front-back {ts[dd]:+5.1f} | BTC next 20d {y20.get(dd, np.nan) * 100:+6.1f}% | next 5d {btc_fwd(5).get(dd, np.nan) * 100:+6.1f}%")
halves("inverted day", inv, y20, 'BTC next 20d')
halves("inversion > 5 vol points", (ts > 5).fillna(False), y20, 'BTC next 20d')
print(f"  unconditional BTC next 20d over the same days: median {y20.reindex(days).median() * 100:+.1f}%, hit {(y20.reindex(days) > 0).mean():.0%}")
br = btc.reindex(btc.index.union(ix)).ffill().reindex(ix).pct_change().fillna(0)   # BTC from the UTC close of the prior session date
a43 = hold(pv(st43.astype(float)), 20)
br43 = br - a43.diff().abs().fillna(0) * 3e-3
print(f"  overlay active {int(a43.sum())} sessions; overlap with btc capitulation leg: {int(((a43 > 0) & (B['pos btc capitulation'] > 0)).sum())}")
overlay("MAIN + BTC 20 sessions after term-structure inversion", {'btc inversion': (br43, a43)})

# ---------------------------------------------------------------- 44
print("\n=== 44: quarterly expiry drift (Monday before -> Monday after) ===")
def lastfri(y, m):
    e = pd.Timestamp(y, m, 1) + pd.offsets.MonthEnd(0)
    return e - pd.Timedelta(days=(e.weekday() - 4) % 7)
qx = [lastfri(y, m) for y in range(2020, 2027) for m in (3, 6, 9, 12) if lastfri(y, m) <= btc.index[-1] - pd.Timedelta(days=3)]
w7 = btc.shift(-7) / btc - 1                                                # 7-day return from each UTC close
mon = w7[w7.index.weekday == 0].dropna()
print(f"  all Monday->Monday weeks 2020+: n {len(mon['2020':])} median {mon['2020':].median() * 100:+.2f}% hit {(mon['2020':] > 0).mean():.0%}")
rows = []
for e in qx:
    m0 = e - pd.Timedelta(days=4); r = w7.get(m0, np.nan)
    pct = (mon['2020':] < r).mean()
    rows.append((e, r)); print(f"    expiry {e.date()}: BTC Mon {m0.date()} -> Mon {(m0 + pd.Timedelta(days=7)).date()} {r * 100:+6.1f}% "
                                f"(percentile among all Monday weeks {pct:.0%})")
q = pd.Series(dict(rows))
for nm, m in (('IS 2020-23', q.index < '2024'), ('OOS 2024+', q.index >= '2024')):
    print(f"  {nm}: n {m.sum()} up {(q[m] > 0).sum()}, median {q[m].median() * 100:+.1f}%, list " + " ".join(f"{v * 100:+.0f}" for v in q[m]))
print("  pin check, monthly and quarterly expiries 2024-12+: max-traded strike of the expiring contracts (08-09 UTC prints,"
      " 7 days before the Monday before) vs settlement (index at 08:00 on expiry)")
mx = [lastfri(y, m) for y in (2024, 2025, 2026) for m in range(1, 13)]
mx = [e for e in mx if days[0] + pd.Timedelta(days=12) <= e <= days[-1]]
pr = []
for e in mx:
    m0 = e - pd.Timedelta(days=4); w = d[(d.exp.dt.normalize() == e) & (d.day > m0 - pd.Timedelta(days=7)) & (d.day <= m0)]
    if w.empty: continue
    pin = w.groupby('K').amount.sum().idxmax()
    s0 = d[d.day == m0].index_price.median(); se = d[(d.day == e) & (d.t <= e + pd.Timedelta(hours=8, minutes=5))].index_price
    se = se.iloc[0] if len(se) else np.nan
    pr.append((e, pin, s0, se)); q4 = e.month in (3, 6, 9, 12)
    print(f"    {e.date()}{' Q' if q4 else '  '} pin {pin:8.0f} | index Mon before {s0:8.0f} ({(s0 / pin - 1) * 100:+5.1f}% from pin) | "
          f"settle {se:8.0f} ({(se / pin - 1) * 100:+5.1f}%) | moved toward pin: {abs(se / pin - 1) < abs(s0 / pin - 1)}")
pr = pd.DataFrame(pr, columns=['e', 'pin', 's0', 'se']).set_index('e')
tw = (pr.se / pr.pin - 1).abs() < (pr.s0 / pr.pin - 1).abs()
print(f"  moved toward the max-traded strike: {int(tw.sum())} of {len(tw)} (median |gap| before {((pr.s0 / pr.pin - 1).abs().median() * 100):.1f}% "
      f"-> at settle {((pr.se / pr.pin - 1).abs().median() * 100):.1f}%)")

# ---------------------------------------------------------------- 45
print("\n=== 45: BTC volatility risk premium (DVOL minus 7-day realized) ===")
dv = pd.read_parquet(sorted(_g.glob('engine/.cache/deribit/dvol_btc_1d_*.parquet'))[-1]).c; dv.index = pd.to_datetime(dv.index).rename(None)
h1 = pd.read_parquet(sorted(_g.glob('engine/.cache/crypto1h/BTC-USD.CC_*.parquet'))[-1])
_t = pd.to_datetime(h1.dt); _t = _t.dt.tz_convert(None) if _t.dt.tz is not None else _t
h1 = pd.Series(h1.close.astype(float).to_numpy(), _t.to_numpy()).sort_index(); h1 = h1[~h1.index.duplicated()]
hr = np.log(h1).diff()
rv7 = (hr.rolling(168, min_periods=150).std() * np.sqrt(24 * 365) * 100)
rv7d = rv7[rv7.index.hour == 23]; rv7d.index = rv7d.index.normalize()            # through the 23:00 bar = UTC close
vrp = (dv - rv7d).dropna()                                                       # DVOL daily bar at 00:00 D = close of D
atm = wiv(d[(d.dte >= 20) & (d.dte <= 40) & (d.m.abs() < .05)])
cmp = pd.concat([atm, dv.reindex(atm.index)], axis=1).dropna()
print(f"  trade-tape 30-day ATM IV vs DVOL 2024-11+: corr {cmp.corr().iloc[0, 1]:.2f}, median gap {(cmp.iloc[:, 0] - cmp.iloc[:, 1]).median():+.1f} vol points")
isv = vrp['2021-04':'2023']
lo, hi = isv.quantile(1 / 3), isv.quantile(2 / 3)
print(f"  VRP {vrp.index[0].date()}..: median {vrp.median():+.1f}, IS tercile cut-offs {lo:+.1f} / {hi:+.1f}")
t45 = pd.Series(np.where(vrp <= lo, 1, np.where(vrp <= hi, 2, 3)), vrp.index)
for h in (5, 20):
    z = pd.DataFrame({'t': t45, 'y': btc_fwd(h).reindex(t45.index)}).dropna()
    print(f"  BTC next {h}d by VRP tercile (T1 = realized above implied)")
    for nm, m in (('IS', z.index < '2024'), ('OOS', z.index >= '2024')):
        print(f"    {nm:3s} " + " | ".join(f"T{k} n {len(g):4d} med {g.y.median() * 1e4:7.1f} p10 {g.y.quantile(.1) * 1e4:7.1f} hit {(g.y > 0).mean():.0%}"
                                          for k, g in z[m].groupby('t')))
tix45 = pv(t45).where(ix >= '2021-04-01').replace(0, np.nan)
sleeve_by("VRP tercile (T1 = realized above implied)", tix45)
isr = pd.DataFrame({'t': tix45[IS], 'r': (SL / SP.where(SP > 0))[IS]}).dropna().groupby('t').r.agg(lambda r: r.mean() / r.std())
worst = int(isr.idxmin()); print(f"  worst IS tercile for the sleeve: T{worst} (IS daily Sharpe by tercile {isr.round(3).to_dict()})")
btcgate(f"45 sleeve off in VRP tercile T{worst} (picked in IS)", 1 - pv((t45 == worst).astype(float)))
btcgate(f"45 sleeve sized 0.5 / 1 / 1 by VRP tercile (T1 = 0.5)", 1 - .5 * pv((t45 == 1).astype(float)))

# ---------------------------------------------------------------- 51
print("\n=== 51: far-out-of-the-money call share (proxy for far call open interest) ===")
calls = d[d.rt == 'C']
far = calls[calls.K >= 1.5 * calls.index_price].groupby('day').amount.sum().reindex(days).fillna(0) / calls.groupby('day').amount.sum().reindex(days)
f5 = far.rolling(5, min_periods=3).mean(); ch10 = f5 - f5.shift(10)
rk51 = ch10.rolling(60, min_periods=30).rank(pct=True)
print(f"  share of call amount at strikes >= 1.5x index: median {far.median():.1%}, p90 {far.quantile(.9):.1%}")
fl51 = (rk51 > 2 / 3).fillna(False)
for h in (5, 20): halves("far-call share rising fast (top tercile of 10-day change)", fl51, btc_fwd(h), f"BTC next {h}d")
mn20 = pd.Series([btc.iloc[i + 1:i + 21].min() / btc.iloc[i] - 1 if i + 21 <= len(btc) else np.nan for i in range(len(btc))], btc.index)
halves("far-call share rising fast", fl51, mn20, 'BTC worst close next 20d')
g51 = 1 - .5 * pv(fl51.astype(float))
btcgate("51 sleeve 50% while the far-call share is rising fast", g51)
cut = (pv(fl51.astype(float)) > 0) & (SP > 0)
rr = (SL / SP.where(SP > 0))[cut]
print(f"  sleeve sessions cut: {int(cut.sum())}; sleeve return on them per $1: losses avoided {rr[rr < 0].sum() * 100:+.1f}% "
      f"(n {int((rr < 0).sum())}), gains given up {rr[rr > 0].sum() * 100:+.1f}% (n {int((rr > 0).sum())}); by half: "
      + ", ".join(f"{nm} {rr[m[cut.to_numpy()]].sum() * 100:+.1f}%" for nm, m in OH))
btcgate("51 sleeve 0% while the far-call share is rising fast", 1 - pv(fl51.astype(float)))
