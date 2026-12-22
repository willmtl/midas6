# Neighbours and per-year split of the swing_cc_intraday.py survivors: does the 1h pattern matter, or only a rich bid?
# Per call: n / sum / mean / worst (% of entry); per trade: share >= +15% and worst trade after the overlay; P&L by year.
import numpy as np, pandas as pd
from engine.experiments.swing_wheel.swing_cc_intraday import G, FR_build, run, NY
FR = FR_build()
oos = G.d_in[list(FR)] >= '2024-01-01'
base = G.r[list(FR)]
def go(lbl, sig, opt=lambda iv, rv, prem: True):
    r, calls = base.copy(), []
    for i, (f, dc, en) in FR.items():
        c = run(G.loc[i], f, dc, en, sig, opt); calls += c; r[i] += sum(z[1] for z in c)
    if not calls: return print(lbl, 'no calls')
    z = pd.DataFrame(calls, columns=['ts', 'pnl', 'worthless', 'prem', 'otm'])
    z['ts'] = pd.to_datetime(z.ts, utc=True).dt.tz_convert(NY)
    y = z.groupby(z.ts.dt.year).pnl.sum() * 100
    o = z.ts >= pd.Timestamp('2024-01-01', tz=NY)
    h = lambda m, t: f"n {m.sum():3d} sum {z.pnl[m].sum() * 100:+6.1f} mean {z.pnl[m].mean() * 100 if m.any() else 0:+5.2f}% worst {z.pnl[m].min() * 100 if m.any() else 0:5.1f} big {(r[t] >= .15).mean() * 100:3.0f}% wt {r[t].min() * 100:5.1f}"
    print(f"{lbl:40s} IS {h(~o, ~oos)} | OOS {h(o, oos)} | " + ' '.join(f"{a}:{b:+.1f}" for a, b in y.items()), flush=True)
go('no calls', lambda f: f.rsi > 1e9)
anyb = lambda f: f.rsi.notna()
green = lambda n: lambda f: f[[f'g{k}' for k in range(n)]].all(axis=1)
for p in (.005, .006, .007, .008, .01):
    go(f'any 1h bar, bid >= {p:.1%}', anyb, lambda iv, rv, prem, p=p: prem >= p)
    go(f'h1 2 green bars, bid >= {p:.1%}', green(2), lambda iv, rv, prem, p=p: prem >= p)
    go(f'h1 3 green bars, bid >= {p:.1%}', green(3), lambda iv, rv, prem, p=p: prem >= p)
    go(f'h1 RSI>70, bid >= {p:.1%}', lambda f: f.rsi > 70, lambda iv, rv, prem, p=p: prem >= p)
    go(f'h1 RSI<40, bid >= {p:.1%}', lambda f: f.rsi < 40, lambda iv, rv, prem, p=p: prem >= p)
for lv in (75, 78, 80, 82, 85):
    go(f'h1 RSI>{lv}', lambda f, lv=lv: f.rsi > lv)
# final rule: 2 green 1h bars and bid >= 0.7% of spot, or 1h RSI > 78; ex-2020 and the trades it hurts most
import engine.data as D
from engine.experiments.swing_wheel.swing_cc_intraday import CAL
EARN = {t: pd.to_datetime(D.earnings(t).report_date) for t in G.t.unique() if t not in ('FISV_old', 'XYZ', 'RTN')}
def earn_in(t, ts):   # report date between the sale session and 2 sessions later (covers the 1-2 session expiry)
    d = ts.tz_localize(None).normalize(); e = CAL[min(CAL.get_loc(d) + 2, len(CAL) - 1)]
    return t in EARN and ((EARN[t] >= d) & (EARN[t] <= e)).any()
def go2(lbl, years, no_earn=False):
    r, calls = base.copy(), []
    for i, (f, dc, en) in FR.items():
        if G.d_in[i].year not in years: continue
        a = run(G.loc[i], f, dc, en, green(2), lambda iv, rv, prem: prem >= .007)
        b = run(G.loc[i], f, dc, en, lambda f: f.rsi > 78)
        c = sorted(a + b, key=lambda z: z[0]); keep, busy = [], None
        for z in c:   # one call at a time: drop a call sold while the other rule's call is still open (same session or overlap: approx by session)
            if busy is None or z[0].normalize() > busy: keep.append(z); busy = z[0].normalize() + pd.Timedelta(days=2)
        if no_earn: keep = [z for z in keep if not earn_in(G.t[i], z[0])]
        calls += keep; r[i] += sum(z[1] for z in keep)
    m = G.d_in[list(FR)].dt.year.isin(years)
    d = (r - base)[m]
    print(f"{lbl:30s} trades {m.sum()} calls {len(calls)} sum {d.sum() * 100:+6.1f} big {(base[m] >= .15).mean() * 100:.0f}% -> {(r[m] >= .15).mean() * 100:.0f}% worst {base[m].min() * 100:.1f} -> {r[m].min() * 100:.1f} | most hurt: "
          + ' '.join(f"{G.t[i]} {G.d_in[i]:%Y-%m-%d} {base[i] * 100:+.1f}->{r[i] * 100:+.1f}" for i in d.nsmallest(3).index))
go2('combined, IS 2021-23 (ex-2020)', {2021, 2022, 2023})
go2('combined, IS 2020-23', {2020, 2021, 2022, 2023})
go2('combined, OOS 2024+', {2024, 2025, 2026})
print('earnings in window:', sum(earn_in(G.t[i], z[0]) for i, (f, dc, en) in FR.items() for z in run(G.loc[i], f, dc, en, green(2), lambda iv, rv, prem: prem >= .007)), 'of the 2 green + 0.7% calls')
go2('no earnings, IS 2020-23', {2020, 2021, 2022, 2023}, True)
go2('no earnings, IS 2021-23', {2021, 2022, 2023}, True)
go2('no earnings, OOS 2024+', {2024, 2025, 2026}, True)
