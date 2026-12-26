"""New ideas 24 and 25 (engine/reports/new_ideas_2026-12-26.md), 2026-12-26: Daily Treasury Statement signals.
DTS for day t is published about 16:00 on t+1, so every DTS value is used from t+2 (pv + 1 extra day).
24 Withheld-tax nowcast: daily withheld income and employment taxes (DTS Table IV "Withheld Income and Employment Taxes"
   2018-01..2023-02, spliced to Table II "Taxes - Withheld Individual/FICA" from late 2022, Table II scaled by the overlap
   ratio). Signal: 20-business-day sum vs the same 20 days a year earlier (YoY growth). Weak growth (bottom IS tercile / < 0)
   -> stack 50% / 0%, and -> shares overlay halved (main weights and refit). Screen: stack next 5 days and QQQ next 20.
25 Liquidity-drain days: quarterly corporate tax dates (15th of Mar/Apr/Jun/Sep/Dec, next trading day if a holiday;
   scheduled, so known ahead) and TGA jumps > $50B (ex post, screen only). Event study: QQQ, SOFR change and stack P&L on
   day 0 and day +1 vs all days. Calendar gate: stack -> bills on tax day 0 (and 0..+1), 20 bp per change."""
exec(open('engine/experiments/ideas100b/mixh.py').read())
import json, glob
import puts as P
qq = P.px('QQQ').pct_change().reindex(ix).fillna(0)
w0 = main()
TR = 'engine/.cache/treasury'
lag2 = lambda s: pv(s).shift(1)                                      # known two days after the record date

# ---- 24: withheld taxes
rows = []
for p in sorted(glob.glob(f'{TR}/raw/federal_tax_deposits_p*.json')):
    rows += json.load(open(p))['data']
t4 = pd.DataFrame(rows); t4 = t4[t4.tax_deposit_type == 'Withheld Income and Employment Taxes']
t4 = pd.to_numeric(t4.set_index(pd.to_datetime(t4.record_date)).tax_deposit_today_amt, errors='coerce').groupby(level=0).sum()
d2 = pd.read_parquet(f'{TR}/dts_deposits_withdrawals.parquet')
print("Table II columns:", list(d2.columns))
amt = [c for c in d2.columns if 'today' in c][0]
m = d2.transaction_catg.astype(str).str.contains('Withheld Individual/FICA', case=False) & (d2.transaction_type.astype(str).str.startswith('Dep'))
t2 = pd.to_numeric(d2[m].set_index(pd.to_datetime(d2[m].record_date))[amt], errors='coerce').groupby(level=0).sum()
ov = t4.index.intersection(t2.index)
k = t4[ov].sum() / t2[ov].sum() if len(ov) else 1.
print(f"Table IV {t4.index[0].date()}..{t4.index[-1].date()} ({len(t4)}d), Table II {t2.index[0].date()}..{t2.index[-1].date()} "
      f"({len(t2)}d), overlap {len(ov)}d, scale {k:.3f}, overlap corr of 20d sums {t4[ov].rolling(20).sum().corr(t2[ov].rolling(20).sum()):.3f}")
wh = pd.concat([t4, t2[t2.index > t4.index[-1]] * k]).sort_index()
s20 = wh.rolling(20).sum()
yoy = (s20 / s20.reindex(s20.index - pd.DateOffset(years=1), method='nearest').values - 1).where(s20.index >= wh.index[0] + pd.DateOffset(years=1, days=40))
yoy = yoy.dropna()
print(f"withheld YoY (20d): {yoy.index[0].date()}..{yoy.index[-1].date()}, median {yoy.median():.1%}, p10 {yoy.quantile(.1):.1%}, p90 {yoy.quantile(.9):.1%}")
print("  by year median YoY: " + ", ".join(f"{y} {v:.1%}" for y, v in yoy.groupby(yoy.index.year).median().items()))
sig = lag2(yoy).where(lambda v: v != 0)
t = fwd("withheld YoY vs stack", sig)
fwd("withheld YoY vs QQQ", sig, r=qq, h=20)
neg = (sig < 0).astype(float)
print(f"  YoY < 0 on {neg[ix >= '2020-04'].mean():.0%} of days")
for lvl in (.5, 0.):
    gate(f"24 withheld YoY bottom IS tercile -> stack {lvl:.0%}", pd.Series(np.where(t == 0, lvl, 1.), ix))
gate("24 withheld YoY < 0 -> stack 50%", pd.Series(np.where(neg > 0, .5, 1.), ix))
# shares overlay halved when withheld growth is in the bottom tercile
gs = pd.Series(np.where(t == 0, .5, 1.), ix)
O, A = O0.copy(), A0.copy(); O['shares'] *= gs; A['shares'] *= gs; Ov, Av = O.to_numpy(), A.to_numpy(); setG(G0)
row("24 shares overlay x0.5 in bottom tercile, main weights", pd.Series(ev(w0), ix))
w, nt = fitw([w0]); row("24 same, refit" + nt, pd.Series(ev(w), ix))
print("    overlays: " + ", ".join(f"{c} {v:.0%}" for c, v in zip(O.columns, w) if v > .005))
O, A = O0.copy(), A0.copy(); Ov, Av = O.to_numpy(), A.to_numpy()

# ---- 25: liquidity-drain days
print("\n=== 25: liquidity-drain days ===")
rows = json.load(open(f'{TR}/raw/operating_cash_balance_p1.json'))['data']
cb = pd.DataFrame(rows); cb['d'] = pd.to_datetime(cb.record_date, errors='coerce')
num = lambda c: pd.to_numeric(cb[c], errors='coerce')
a = cb.assign(v=num('open_today_bal'))[cb.account_type == 'Treasury General Account (TGA) Closing Balance'].set_index('d').v
b = cb.assign(v=num('close_today_bal'))[cb.account_type.isin(['Federal Reserve Account', 'Treasury General Account (TGA)'])].set_index('d').v
tga = pd.concat([b[~b.index.isin(a.index)], a]).groupby(level=0).last().dropna().sort_index() / 1e3   # $B
dt = tga.diff()
print(f"TGA {tga.index[0].date()}..{tga.index[-1].date()}, {len(tga)}d, level {tga.iloc[-1]:.0f}B; daily change p99 {dt.quantile(.99):.0f}B")
sofr = fredc('SOFR', 0); dsofr = (sofr.diff() * 100).reindex(ix)            # bp, same-day change (event study, not a signal)
taxd = []
for y in range(2018, 2027):
    for mo in (3, 4, 6, 9, 12):
        d = pd.Timestamp(y, mo, 15); i = ix.searchsorted(d)
        if i < len(ix): taxd.append(ix[i])
taxd = pd.DatetimeIndex(sorted(set(taxd)))
jump = pd.DatetimeIndex([d for d in dt.index[dt > 50] if d in ix])
print(f"tax dates {len(taxd)}, TGA jump > 50B days {len(jump)} ({len(jump.intersection(taxd))} coincide with tax dates)")
ser = {'QQQ %': qq * 100, 'SOFR chg bp': dsofr, 'stack %': G0 * 100}
for nm, ev_ in (('corporate tax dates', taxd), ('TGA jump > 50B (ex post)', jump)):
    pos = ix.get_indexer(ev_[ev_.isin(ix)])
    for off in (0, 1):
        p = pos + off; p = p[(p >= 0) & (p < len(ix))]
        for per, msk in (('IS', IS), ('OOS', ~IS)):
            pp = p[msk[p]]
            print(f"  {nm:26s} day +{off} {per:3s} n {len(pp):3d} | " + " | ".join(
                f"{k} med {v.iloc[pp].median():+.2f} mean {v.iloc[pp].mean():+.2f} (all days med {v[msk].median():+.2f})" for k, v in ser.items()))
for offs in ((0,), (0, 1), (1,)):
    g = pd.Series(1., ix)
    for o in offs: g.iloc[np.clip(ix.get_indexer(taxd) + o, 0, len(ix) - 1)] = 0.
    gate(f"25 stack -> bills on tax days {offs}", g)
