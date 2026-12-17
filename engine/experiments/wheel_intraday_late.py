"""Late-week intraday take on an up day, investigated: every session with 1-3 sessions left on a live wheel put in profit.
Take + re-sell at the slot minus hold = take part (old put's expiry payoff - buyback at the slot) + new-put part (credit - payoff
of the new 0.20-delta put). Up days (first bar past +X%) vs placebo days (no +/-0.5% bar before 15:55, act at 10:30): if the
new-put part is as good on placebo days, the gain is an extra short put (more exposure), not the move."""
s = open('engine/experiments/wheel_intraday_move.py').read()
exec(s.split('rows = []')[0])

rows = []
for f, _, k, prem, x in puts:
    f, x = pd.Timestamp(f), pd.Timestamp(x)
    for d in sess[(sess > f) & (sess < x)]:
        left = int(((sess > d) & (sess <= x)).sum())
        if left > 3:
            continue
        try:
            b = data.bars_5m('QQQ', d.date())
        except Exception:
            continue
        if b.empty:
            continue
        px = b.close.copy(); px.index = (px.index + pd.Timedelta(minutes=5)).strftime('%H:%M')
        m = px[px.index < '15:55'] / S[sess[sess.get_loc(d) - 1]] - 1
        for X in (0.005, 0.0075, 0.01):
            hit = m[m >= X]
            if not hit.empty and (m.loc[:hit.index[0]] > -0.005).all():
                kind, slot = f'up {X:.2%}', hit.index[0]
            elif X == 0.01 and (m.abs() < 0.005).all() and '10:30' in m.index:
                kind, slot = 'placebo', '10:30'
            else:
                continue
            try:
                oc = data.chain_5m('QQQ', d.date(), x.date())
            except Exception:
                continue
            oq = oc[(oc.right == 'P') & (oc.strike == k) & (oc.timestamp.dt.strftime('%H:%M') == slot)]
            if oq.empty or oq.ask.iloc[0] >= prem:
                continue
            ni = new_put(d, slot, float(px[slot]))
            if ni is None:
                continue
            rows.append(dict(kind=kind, d=d, f=f, left=left, k=k, tk=pay(k, x) - buy(oq.iloc[0]), new=ni[0] - ni[1], nk=ni[2], x=x))

r = pd.DataFrame(rows).assign(tot=lambda z: z.tk + z.new)
r.to_csv('engine/live/state/wheel_intraday_late_rows.csv', index=False)   # read by wheel_combo_full.py
T = lambda v: v.mean() / v.std() * np.sqrt(len(v)) if len(v) > 2 else np.nan
for (kind, left), z in list(r.groupby(['kind', 'left'])) + [((kn, 'all'), z) for kn, z in r.groupby('kind')]:
    is_, oos = z[z.d <= '2023-12-31'], z[z.d > '2023-12-31']
    print(f"{kind:9s} left {left}: n {len(z):3d} puts {z.f.nunique():3d} | take ${z.tk.mean():+.3f} new ${z.new.mean():+.3f} (t {T(z.new):+.2f}) "
          f"total ${z.tot.mean():+.3f} t {T(z.tot):+.2f} | IS n {len(is_)} ${is_.tot.mean():+.3f} OOS n {len(oos)} ${oos.tot.mean():+.3f}", flush=True)
for kind, z in r.groupby('kind'):
    print(kind, 'by year:', ' '.join(f"{y} {g.tot.mean():+.2f}(n{len(g)})" for y, g in z.groupby(z.d.dt.year)), flush=True)

# bull filters known at the prior close (no hindsight on 2022): does the take work only in up markets?
q = bt.t['QQQ'].ind.adj.reindex(sess).ffill()
F = {'QQQ > 200d SMA': q > q.rolling(200).mean(), '50d > 200d SMA': q.rolling(50).mean() > q.rolling(200).mean(),
     'QQQ > 50d SMA': q > q.rolling(50).mean(), 'DD from 52w high > -10%': q / q.rolling(252).max() > 0.9}
print('\nbull filters (prior close):')
for fn, g in F.items():
    on = g.shift(1).reindex(r.d).fillna(False).values
    print(f"{fn}: share of rows on {on.mean():.0%}")
    for kind, z in r[on].groupby('kind'):
        is_, oos = z[z.d <= '2023-12-31'], z[z.d > '2023-12-31']
        print(f"  {kind:9s} n {len(z):3d} take ${z.tk.mean():+.3f} new ${z.new.mean():+.3f} total ${z.tot.mean():+.3f} t {T(z.tot):+.2f} | "
              f"IS n {len(is_)} ${is_.tot.mean():+.3f} OOS n {len(oos)} ${oos.tot.mean():+.3f} | "
              + ' '.join(f"{y} {v.tot.mean():+.2f}(n{len(v)})" for y, v in z.groupby(z.d.dt.year)), flush=True)

# rows of one put overlap (several days, nested thresholds): t on one row per put (first trigger in the put's week)
print('\none row per put (first trigger):')
for fn in ('QQQ > 200d SMA', '50d > 200d SMA'):
    on = F[fn].shift(1).reindex(r.d).fillna(False).values
    for kind, z in r[on].groupby('kind'):
        z = z.sort_values('d').groupby('f').head(1)
        is_, oos = z[z.d <= '2023-12-31'], z[z.d > '2023-12-31']
        print(f"  {fn:15s} {kind:9s} puts {len(z):3d} total ${z.tot.mean():+.3f} t {T(z.tot):+.2f} win {(z.tot > 0).mean():.0%} worst ${z.tot.min():+.2f} | "
              f"IS n {len(is_)} ${is_.tot.mean():+.3f} t {T(is_.tot):+.2f} OOS n {len(oos)} ${oos.tot.mean():+.3f} t {T(oos.tot):+.2f}", flush=True)
