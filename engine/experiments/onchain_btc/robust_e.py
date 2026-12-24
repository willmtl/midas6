exec(open('test_e.py').read().split("PER = {")[0])
PER = {'2022': ('2022', '2022'), '2023': ('2023', '2023'), '2024': ('2024', '2024'), '2025': ('2025', '2025'), '2026': ('2026', '2026')}
def strat(sg):
    pos = sg.reindex(idx).fillna(False).astype(float).shift(1).fillna(0); return pos * r - pos.diff().abs().fillna(0) * .001, pos
def cg(x): return ((1 + x).prod() - 1) * 100
def sh(x): return x.mean() / x.std() * np.sqrt(365) if x.std() > 0 else np.nan
def line(n, sg):
    x, pos = strat(sg); return f"{n:46s} Sh 22-23 {sh(x['2022':'2023']):5.2f} 24+ {sh(x['2024':]):5.2f} | yearly %: " + ' '.join(f"{cg(x[a_:b]):5.0f}" for a_, b in PER.values()) + f"  in {pos['2022':].mean():.0%}"
print(' ' * 99 + '2022  2023  2024  2025  2026')
print(line('ADOPTED', ADOPT))
for n in (30, 60, 90, 180):
    print(line(f'adopted AND global L/S < {n}d avg', ADOPT & (gls < gls.rolling(n).mean())))
print(line('adopted AND global L/S < 1y median', ADOPT & (gls < gls.rolling(365, min_periods=120).median())))
print(line('adopted AND top-trader L/S < 90d avg', ADOPT & (tls < tls.rolling(90).mean())))
print(line('adopted AND global L/S falling 7d', ADOPT & (gls.rolling(7).mean() < gls.rolling(7).mean().shift(7))))
print(line('size x1.5 when crowd short (no cut)', ADOPT.astype(float) * np.where(gls < gls.rolling(90).mean(), 1.5, 1)))
print(f"\nnow: global L/S {gls.dropna().iloc[-1]:.2f} vs 90d avg {gls.rolling(90).mean().dropna().iloc[-1]:.2f}")
pd.DataFrame({'and_di': ADOPT, 'crowd': ADOPT & (gls < gls.rolling(90).mean()).reindex(idx).fillna(False), 'btc_ret': r}).to_parquet('crowd_legs.parquet')
