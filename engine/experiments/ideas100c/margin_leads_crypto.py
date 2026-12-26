"""Margin-only leads, part 2: BTC/ETH rotation by the 14-day ETH/BTC ratio change, only while BTC > its 50-day average
(idea 87). Hold ETH when the ratio rose over 14 days, else BTC. Can it add CAGR and Sharpe to the main strategy with
gross <= 100%? Funding sources, size sweep, headroom cap, gate tightening, overlap with the three BTC sleeves (is it
redundant?), the rotation done inside the BTC sleeves instead of as a new leg, robustness, margin reference.
Costs: 15 bp per unit of on/off, 30 bp per BTC<->ETH swap. Harness: margin_leads_h.py. Run in Docker:
deck-stack exec backend -- timeout 1500 env PYTHONPATH=/app python -W ignore engine/experiments/ideas100c/margin_leads_crypto.py"""
exec(open('engine/experiments/ideas100c/margin_leads_h.py').read())
basehdr()

bt = pd.read_parquet('engine/.cache/crypto/kl_spot_BTCUSDT.parquet').c; et = pd.read_parquet('engine/.cache/crypto/kl_spot_ETHUSDT.parquet').c
bt.index, et.index = pd.to_datetime(bt.index), pd.to_datetime(et.index)
br, er = f(bt).pct_change().fillna(0), f(et).pct_change().fillna(0)
rc = (et / bt).pct_change(14)
CL = 1.5e-3; SW = 3e-3


def leg(choose_eth, active):
    """choose_eth, active: 0/1 known the day before (on ix). r = excess per $1 incl. swap cost while active."""
    ch = pd.Series(np.asarray(choose_eth, float), ix); ac = pd.Series(np.asarray(active, float), ix)
    raw = er * ch + br * (1 - ch)
    swap = ch.diff().abs().fillna(0) * (ac > 0)
    return (raw - bill - swap * SW), ac, int(swap.sum())


eth14 = pv(rc > 0); ma50 = pv(bt > bt.rolling(50).mean())
blflat = pd.Series((Av0[:, BLi].sum(1) == 0).astype(float), ix)          # all three BTC sleeves flat (activity is known the day before)
G = {'BTC > 50d (as found)': (eth14, ma50),
     'ratio |14d change| > 5% else BTC': (pv(rc > .05), ma50),
     'BTC > 1.05 x 50d': (eth14, pv(bt > 1.05 * bt.rolling(50).mean())),
     'BTC > 50d, only while BTC sleeves flat': (eth14, ma50 * blflat),
     'BTC > 50d and VIX calm': (eth14, ma50 * pd.Series((~VG).astype(float), ix))}
LEGS = {k: leg(*v) for k, v in G.items()}

print("\n--- leg alone and its overlap with the three BTC sleeves ---")
bta = Av0[:, BLi].sum(1) > 0
for k, (r, a, nsw) in LEGS.items():
    legalone(f"{k} (swaps {nsw})", r, a)
    on = a.to_numpy() > 0
    print(f"      active days shared with any BTC sleeve: {np.mean(bta[on]):.0%} of its {on.sum()} days; "
          f"corr of its daily return with the BTC sleeves' combined excess (both active): "
          f"{np.corrcoef(r.to_numpy()[on & bta], (Ov0[:, BLi] * w0[BLi]).sum(1)[on & bta])[0, 1]:.2f}")
r0, a0, _ = LEGS['BTC > 50d (as found)']
pure_btc = (br - bill)
on = a0.to_numpy() > 0
print(f"  rotation minus plain BTC on the same active days: IS {((r0 - pure_btc * a0)[on & np.asarray(IS)]).mean() * 1e4:+.1f} bp/day, "
      f"OOS {((r0 - pure_btc * a0)[on & ~np.asarray(IS)]).mean() * 1e4:+.1f} bp/day (the ETH switch itself)")

cands = grid('crypto rotation [BTC > 50d]', (r0, a0), CL)
grid('crypto rotation [BTC > 50d] on W0', (r0, a0), CL, funds=(('stack', True), ('idle', False), ('btc', False)), ctl=False, base='W0')
print("\n--- crypto rotation: gate tightening (stack capped / idle / BTC-funded / overlays-funded) ---")
for k in list(LEGS)[1:]:
    r, a, _ = LEGS[k]
    cands += grid(f"crypto rotation [{k}]", (r, a), CL, funds=(('stack', True), ('idle', False), ('btc', False), ('overlays', False)), ctl=False)
cands += colfund('crypto rotation [BTC > 50d]', (r0, a0), CL)

# the rotation done inside the existing BTC sleeves: on days the ETH/BTC ratio rose over 14 days the sleeves hold ETH.
# The sleeves' excess per $1 of weight is regressed on activity x BTC return to find their BTC exposure.
print("\n--- ETH switch inside the three BTC sleeves (no new leg, no new capital) ---")
Ovx = Ov0.copy(); ch = eth14.to_numpy()
for j in BLi:
    m = Av0[:, j] > 0; xr = (Av0[:, j] * br.to_numpy())[m]; beta = float(np.dot(xr, Ov0[m, j]) / np.dot(xr, xr))
    sw = np.abs(np.diff(ch, prepend=ch[0])) * Av0[:, j]
    Ovx[:, j] = Ov0[:, j] + beta * Av0[:, j] * ch * (er - br).to_numpy() - sw * SW
    print(f"  {COLS[j]}: BTC beta per unit activity {beta:.2f}, active {m.mean():.0%} of days")
for gate_nm, gate in (('ETH when ratio up', None), ('ETH when ratio up and BTC > 50d', ma50.to_numpy())):
    Ox = Ovx.copy()
    if gate is not None:
        for j in BLi:
            Ox[:, j] = np.where(gate > 0, Ovx[:, j], Ov0[:, j])
    for nm in BASES:
        e, i = mixe(nm, Ovx=Ox); dline(f"BTC sleeves switch [{gate_nm}] {nm}", e, i, nm)
        if nm == 'MAIN':
            rob(f"BTC sleeves switch [{gate_nm}] vs MAIN", e, EB_['MAIN'], dict(i, L=pd.Series(np.asarray(gate if gate is not None else np.ones(len(ix))) * ch * (Av0[:, BLi].sum(1) > 0), ix)))
            cands.append((f"BTC sleeves switch [{gate_nm}]", e, i, dict(Ovx=Ox)))

best = ispick(cands)
final('crypto rotation', best, trades=len(episodes(best[2]['L'])) if best and 'leg' in best[3] else None)
passes(cands)
margin_ref('crypto rotation [BTC > 50d]', (r0, a0), CL)
r, a, _ = LEGS['BTC > 50d, only while BTC sleeves flat']
margin_ref('crypto rotation [only while BTC sleeves flat]', (r, a), CL, xs=(.10, .20))

print("\n--- is it the ETH/BTC rotation or just more crypto? same gate (BTC > 50d), same funding: rotation vs plain BTC vs plain ETH ---")
legs_cmp = {'rotation': (r0, a0), 'plain BTC': leg(np.zeros(len(ix)), ma50)[:2], 'plain ETH': leg(np.ones(len(ix)), ma50)[:2]}
for fnm, x, cap in (('stack', .05, True), ('overlays', .05, False), ('overlays', .08, False), ('margin', .10, False)):
    for k, lg in legs_cmp.items():
        e, i = mixe('MAIN', lg, x, fnm, cap, c_leg=CL); dline(f"{k:10s} {FN(fnm, cap)} {x:.0%}", e, i)
e, i = mixe('MAIN', (r0, a0), .05, 'overlays', c_leg=CL)
print("\n=== best balanced no-margin rotation variant: overlays-funded 5% (passes IS, OOS, ex-top10) ===")
rob("crypto rotation [BTC > 50d] | overlays 5% vs MAIN", e, EB_['MAIN'], i, trades=len(episodes(i['L'])))
e2, i2 = mixe('W0', (r0, a0), .05, 'overlays', c_leg=CL); rob("same rule on W0 vs W0", e2, EB_['W0'], i2, show_years=False)
print(f"    bootstrap (stationary blocks, mean 20 days, 1000 paths): better CAGR and Sharpe on {bootstrap(e, EB_['MAIN']):.0%}")
