"""New ideas 18, 19, 20, 22 (engine/reports/new_ideas_2026-12-26.md), 2026-12-26: weekly macro gates on the stack inside the
main strategy (mix_sweep, unlevered; harness mixh.py). FRED series re-dated to their release (obs date + lag) and used the
next trading day (pv). Caveat: FRED is the latest vintage, not point-in-time (claims revisions small; H.8 revised more).
18 Initial claims (ICSA, +5d): 4-week mean >= 1.15 x its 26-week low -> stack 0% / 50% (rest in bills). Also 1.10 / 1.20.
19 Weekly Economic Index (WEI, +5d): 13-week change < 0 -> stack 50% / 0%.
20 Retail money-fund assets (WRMFNS, +10d): 4-week growth in the top IS decile ("surge") -> QQQ shares in weeks 5-8 after
   the surge (cash coming back to risk). Screen: QQQ next 20/60 days after a surge. Overlay (refit) and stack->QQQ swap.
22 Bank credit: 13-week annualised growth of C&I + credit-card loans (TOTCI + CCLACBW027SBOG, +9d), also total loans
   (TOTLL) < 0 -> stack 50% / 0%.
Gate cost 20 bp per unit change of the stack (2 bp check)."""
exec(open('engine/experiments/ideas100b/mixh.py').read())
import puts as P
qq = P.px('QQQ').pct_change().reindex(ix).fillna(0)
w0 = main()


def onoff(lbl, flag, r=None, h=5):                                   # next-h-day stream P&L when the flag is on vs off
    r = G0 if r is None else r; y = r[::-1].rolling(h, min_periods=h).sum()[::-1]
    print(f"  {lbl}: next-{h}d P&L, flag on vs off (bp)")
    for nm, m in (('IS', IS), ('OOS', ~IS)):
        z = pd.DataFrame({'t': flag[m].astype(bool), 'y': y[m]}).dropna()
        print(f"    {nm:3s} " + " | ".join(f"{'on ' if k else 'off'} n {len(g):4d} med {g.y.median() * 1e4:7.1f} mean {g.y.mean() * 1e4:7.1f} "
                                          f"p5 {g.y.quantile(.05) * 1e4:7.1f} hit {(g.y > 0).mean():.0%}" for k, g in z.groupby('t')))


def episodes(flag):
    on = flag.astype(bool); st = ix[(on & ~on.shift(1, fill_value=False)).to_numpy()]
    en = ix[(on & ~on.shift(-1, fill_value=False)).to_numpy()]
    return [f"{a.date()}..{b.date()}" for a, b in zip(st, en)]


print("\n=== 18: initial claims rise vs 26-week low ===")
ic = fredc('ICSA', 5); m4 = ic.rolling(4).mean(); lo26 = ic.rolling(26).min()
for k in (1.10, 1.15, 1.20):
    fl = pv(m4 >= k * lo26)
    ep = episodes(fl[ix >= '2020-01']); print(f"  ratio {k:.2f}: {fl[ix >= '2020-04'].mean():.0%} of days on, {len(ep)} episodes: {', '.join(ep[:12])}")
    onoff(f"claims >= {k:.2f} x 26w low", fl)
    for lvl in ((0., .5) if k == 1.15 else (0.,)):
        gate(f"18 claims 4w mean >= {k:.2f} x 26w low -> stack {lvl:.0%}", pd.Series(np.where(fl > 0, lvl, 1.), ix))

print("\n=== 19: Weekly Economic Index 13-week change < 0 ===")
we = fredc('WEI', 5); fl = pv(we.diff(13) < 0)
print(f"  on {fl[ix >= '2020-04'].mean():.0%} of days; episodes: {', '.join(episodes(fl[ix >= '2020-01'])[:15])}")
onoff("WEI 13w change < 0", fl)
for lvl in (.5, 0.):
    gate(f"19 WEI 13w change < 0 -> stack {lvl:.0%}", pd.Series(np.where(fl > 0, lvl, 1.), ix))

print("\n=== 20: retail money-fund surge -> QQQ shares weeks 5-8 later ===")
mm = fredc('WRMFNS', 10); g4 = mm.pct_change(4)
thr = g4[(g4.index >= '2020-01') & (g4.index < '2024-01')].quantile(.9)
sd = g4.index[(g4 >= thr) & (g4.index >= '2019-06')]
print(f"  4w growth top IS decile >= {thr:.2%}; surge weeks: {len(sd)}: {', '.join(str(d.date()) for d in sd)}")
dd = ix.to_numpy()[:, None] - sd.to_numpy()[None, :] if len(sd) else np.zeros((len(ix), 0))
lagd = dd / np.timedelta64(1, 'D')
act = pd.Series(((lagd >= 29) & (lagd < 57)).any(1).astype(float), ix)  # weeks 5-8 after the surge became known (+1 day)
print(f"  active {act[ix >= '2020-04'].mean():.0%} of days")
for h in (20, 60):
    y = qq[::-1].rolling(h).sum()[::-1]; post = pd.Series(((lagd >= 1) & (lagd < 8)).any(1), ix)  # first week after each surge release
    for nm, m in (('IS', IS), ('OOS', ~IS)):
        print(f"    QQQ next {h}d from surge release, {nm}: n {int((post & m).sum())} med {y[post & m].median():.2%} | "
              f"all days med {y[m].median():.2%}")
onoff("surge weeks 5-8 active vs QQQ", act, r=qq, h=20)
onoff("surge weeks 5-8 active vs stack", act)
overlay("MAIN + QQQ shares weeks 5-8 after money-fund surge", {'qqq mmf surge': (qq, act)})
for k in (.5, 1.):
    gate(f"20 weeks 5-8 after surge: {k:.0%} of stack -> QQQ shares", 1 - k * act, alt=qq - bill)

print("\n=== 22: bank credit growth < 0 ===")
ci = (fredc('TOTCI', 9) + fredc('CCLACBW027SBOG', 9)).dropna(); tl = fredc('TOTLL', 9)
for nm, s in (('C&I + card loans', ci), ('total loans', tl)):
    gr = (s / s.shift(13)) ** 4 - 1; fl = pv(gr < 0)
    print(f"  {nm}: 13w annualised growth < 0 on {fl[ix >= '2020-04'].mean():.0%} of days; episodes: "
          f"{', '.join(episodes(fl[ix >= '2020-01'])[:10])}")
    onoff(f"{nm} growth < 0", fl)
    for lvl in (.5, 0.):
        gate(f"22 {nm} 13w growth < 0 -> stack {lvl:.0%}", pd.Series(np.where(fl > 0, lvl, 1.), ix))
