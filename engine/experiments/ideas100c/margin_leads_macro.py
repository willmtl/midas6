"""Margin-only leads, part 1: ITB while the lumber PPI (WPU081) 3-month change < 0 (idea 28) and CALM while the BLS egg
price (APU0000708111) 3-month change > +20% (idea 84). Both macro series re-dated to month end + 45 days (publication lag).
Can either add CAGR and Sharpe to the main strategy with gross <= 100%? Funding sources, size sweep, headroom cap, gate
tightening, robustness, margin reference. Harness: margin_leads_h.py. Run in Docker:
deck-stack exec backend -- timeout 1500 env PYTHONPATH=/app python -W ignore engine/experiments/ideas100c/margin_leads_macro.py"""
exec(open('engine/experiments/ideas100c/margin_leads_h.py').read())
basehdr()


def mon(s):
    s = s.copy(); s.index = s.index + pd.offsets.MonthEnd(0) + pd.Timedelta(days=45); return s


px_ = lambda t: P.px(t).reindex(ix).ffill()
calmvix = pd.Series(~VG, ix).astype(float)                         # VIX/VIX3M <= 1.05 at the prior close


def study(name, tk, gates, c_leg=1e-3):
    r = r_(tk) - bill
    print(f"\n################ {name} ################")
    for g, a in gates.items():
        legalone(f"{name} | {g}", r, a)
    a0 = list(gates.values())[0]; g0 = list(gates)[0]
    cands = grid(f"{name} [{g0}]", (r, a0), c_leg)
    for nm in BASES:
        if nm != 'MAIN':
            cands_w = grid(f"{name} [{g0}] on {nm}", (r, a0), c_leg, funds=(('stack', True), ('idle', False), ('btc', False)), ctl=False, base=nm)
    print(f"\n--- {name}: gate tightening (stack capped / idle / BTC-funded / overlays-funded) ---")
    for g, a in list(gates.items())[1:]:
        cands += grid(f"{name} [{g}]", (r, a), c_leg, funds=(('stack', True), ('idle', False), ('btc', False), ('overlays', False)), ctl=False)
    cands += colfund(f"{name} [{g0}]", (r, a0), c_leg)
    best = ispick(cands)
    final(name, best, trades=len(episodes(best[2]['L'])) if best else None)
    passes(cands)
    margin_ref(name, (r, a0), c_leg)
    for g, a in list(gates.items())[1:3]:
        margin_ref(f"{name} [{g}]", (r, a), c_leg, xs=(.10, .20))
    return best


lum = P.fred('WPU081').pct_change(3)
itb = px_('ITB')
ITB = {'lumber 3m < 0': pv(mon(lum < 0)),
       'lumber 3m < -5%': pv(mon(lum < -.05)),
       'lumber 3m < -10%': pv(mon(lum < -.10)),
       'lumber < 0 and ITB > 200d': pv(mon(lum < 0)) * pv(itb > itb.rolling(200).mean()),
       'lumber < 0 and VIX calm': pv(mon(lum < 0)) * calmvix}
egg = P.fred('APU0000708111').pct_change(3)
calm = px_('CALM')
CALM = {'egg 3m > +20%': pv(mon(egg > .2)),
        'egg 3m > +40%': pv(mon(egg > .4)),
        'egg 3m > +60%': pv(mon(egg > .6)),
        'egg > +20% and CALM > 50d': pv(mon(egg > .2)) * pv(calm > calm.rolling(50).mean()),
        'egg > +20% and VIX calm': pv(mon(egg > .2)) * calmvix}
study('ITB lumber', 'ITB', ITB)
study('CALM eggs', 'CALM', CALM)
