"""Idea 365 gating follow-up (sector-driven gap skip passed the three splits but gave back its gain without its own 10 best
days), 2026-12-27: thresholds 30 / 50 / 70 / 100% of the stock's gap explained by the sector ETF, gap-sign variants, combination
with 355 (5-session run-up >= 8% skip), per-year difference and the rule's 10 best difference days.
Run: deck-stack exec backend -- timeout 3500 env PYTHONPATH=/app python -u -W ignore engine/experiments/ideas100d/n365x.py"""
_SRC = open('engine/experiments/ideas100d/n355_365.py').read()
_HDS = _SRC[:_SRC.index("# ---------------------------------------------------------------- 355")]
_EGS = _SRC[_SRC.index("S['etf'] = S.ticker.map(sec_etf)"):_SRC.index("S['mkt'] = ")]
exec(_HDS)
exec(_EGS)
def mk(th, sign=None):
    f = ((np.sign(S.eg) == np.sign(S.gap)) & (S.eg.abs() >= th * S.gap.abs()))
    if sign == 'up':
        f &= S.gap > 0
    if sign == 'down':
        f &= S.gap < 0
    return f.where(S.eg.notna() & S.gap.notna())
def evx(lbl, m, ctrl=False):
    m = np.asarray(m, float)
    main(lbl, m, ctrl)
    ob, ab = bbmod(m); e = quiet(None, None, ob, ab); x = e - EB
    print("     diff by year: " + ", ".join(f"{y} {100 * v:+.1f}%" for y, v in x.groupby(x.index.year).sum().items()))
    return x
print("\n=== 365 thresholds ===")
for th in (.3, .5, .7, 1.0):
    S['mkt'] = mk(th)
    split(f"sector gap >= {th:.0%}", S.mkt)
    v = to_main('mkt')
    x = evx(f"365 skip sector gap >= {th:.0%}", np.where(v == True, 0., 1.))
    if th == .5:
        x5 = x
for sg in ('up', 'down'):
    S['mkt'] = mk(.5, sg)
    split(f"sector gap >= 50% {sg}", S.mkt)
    v = to_main('mkt')
    evx(f"365 skip sector gap >= 50%, stock gap {sg}", np.where(v == True, 0., 1.))
print("  365 (50%) 10 best difference days: " + ", ".join(f"{d:%Y-%m-%d} {100 * v:+.2f}%" for d, v in x5.nlargest(10).items()))
print("  365 (50%) 10 worst difference days: " + ", ".join(f"{d:%Y-%m-%d} {100 * v:+.2f}%" for d, v in x5.nsmallest(10).items()))
print(f"  365 (50%) days with a difference: {(x5.abs() > 1e-9).sum()}, positive {(x5 > 1e-9).sum()}")
S['mkt'] = mk(.5)
vm, vr = to_main('mkt'), to_main('ru5')
evx("365 + 355 (skip sector gap >= 50% or run-up >= 8%)", np.where((vm == True) | (vr >= .08), 0., 1.), ctrl=True)
