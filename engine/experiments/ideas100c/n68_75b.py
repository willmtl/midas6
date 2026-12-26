"""Follow-up to n68_75.py (2026-12-26): idea 70 rerun with the right DVOL column (n68_75 read column 't', so the exit never fired),
idea 74 gated further (VITL-only sleeve, VITL+CALM with the exit-before-ex-dividend rule of 69, robustness without best days).
  deck-stack exec backend -- timeout 3000 env PYTHONPATH=/app python -u -W ignore engine/experiments/ideas100c/n68_75b.py"""
src = open('engine/experiments/ideas100c/n68_75.py').read()
exec(src[:src.index('# ---------------------------------------------------------------- 70')])

print("\n=== 70 (fixed DVOL column): capitulation exit on DVOL < 90-day median ===")
dvf = sorted(glob.glob('engine/.cache/deribit/dvol_btc_1d_*.parquet'))[-1]
DV = pd.read_parquet(dvf); dvc = DV['c'].astype(float)
dvc.index = pd.to_datetime(dvc.index); dvc.index = dvc.index.tz_localize(None) if dvc.index.tz is not None else dvc.index
dvc = dvc.sort_index(); print(f"  DVOL {dvc.index.min():%Y-%m-%d} .. {dvc.index.max():%Y-%m-%d}, last {dvc.iloc[-1]:.1f}")
lowv = pv(dvc < dvc.rolling(90).median()) > 0
pcap = B['pos btc capitulation'] > 0; stc = pcap & ~pcap.shift(1, fill_value=False)
for lag in (0, 20):
    g70 = pd.Series(1., ix); cut = False; k = 0
    for d in ix:
        if stc[d]: cut = False; k = 0
        k += 1
        if pcap[d] and k > lag and lowv[d] and d > dvc.index.min() + pd.Timedelta(days=90): cut = True
        if not pcap[d]: cut = False
        g70[d] = 0. if cut else 1.
    for a in ix[stc]:
        ep = pcap[a:]; b = ep.index[(~ep).to_numpy().argmax() - 1] if (~ep).any() else ix[-1]
        full = B['btc capitulation'][a:b].sum(); short = (B['btc capitulation'] * g70)[a:b].sum()
        first = g70[a:b][g70[a:b] == 0].index.min()
        print(f"  min hold {lag}d, episode {a:%Y-%m-%d}..{b:%Y-%m-%d}: live (NUPL latch) {full:+.1%} per $1, DVOL exit {short:+.1%} (exit {first})")
    run(f"70 capitulation exit on DVOL < 90d median, min hold {lag}d", {'btc capitulation': g70})

print("\n=== 74 gated further ===")
vx = xr('VITL'); vfirst = pd.Timestamp(P.px('VITL').index.min()); vv = vx.where(ix > vfirst, xr('CALM'))
on_ = ga > 0
c74, s74 = sleeve(ga, {'CALM': xr('CALM'), 'VITL': vv})
e74 = run("74 CALM 6% + VITL 6% (capped)", cols={'calm': (c74, s74)}, wx=[1.])
D74 = (e74 - EB); top = D74.nlargest(3).index
print(f"  74 diff vs baseline: all {D74.sum():+.2%}, without its 3 best diff days {D74.drop(top).sum():+.2%} ({', '.join(f'{t:%Y-%m-%d}' for t in top)})")
for a, b in ((pd.Timestamp('2020-01-01'), pd.Timestamp('2023-12-31')), (pd.Timestamp('2024-01-01'), ix[-1])):
    print(f"  {a:%Y}-{b:%Y}: diff {D74[a:b].sum():+.2%}")
G74 = on_.astype(bool); st = G74 & ~G74.shift(1, fill_value=False); en = G74 & ~G74.shift(-1, fill_value=False)
cmc, cmv = (1 + xr('CALM')).cumprod(), (1 + vv).cumprod()
for a, b in zip(ix[st], ix[en]):
    p0 = ix[ix.get_loc(a) - 1]
    print(f"  episode {a:%Y-%m-%d}..{b:%Y-%m-%d}: CALM excess {cmc[b] / cmc[p0] - 1:+.1%}, VITL excess {cmv[b] / cmv[p0] - 1:+.1%}")
cv, sv = sleeve(ga, {'VITL': vv})
E74b = run("74b VITL 12% (CALM before VITL listed, capped)", cols={'calm': (cv, sv)}, wx=[1.]); judge("74 CALM+VITL", E74b, e74)
x69v = (.5 * x69 + .5 * vv)
c7469 = x69v * s74 - s74.diff().abs().fillna(0) * 1e-3 - pd.Series([(.001 * s74[t] if t in ex_set else 0.) for t in ix], ix)
e7469 = run("74c CALM 6% (out over its ex-div) + VITL 6%", cols={'calm': (c7469, s74)}, wx=[1.]); judge('74 CALM+VITL', e7469, e74)
for cap in (.08, .16):
    c, s = sleeve(ga, {'CALM': xr('CALM'), 'VITL': vv}, cap=cap)
    run(f"74d CALM + VITL halves, sleeve {cap:.0%} (capped)", cols={'calm': (c, s)}, wx=[1.])
print("done")
