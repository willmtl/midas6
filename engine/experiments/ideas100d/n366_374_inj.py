# exec'd by n366_374_stack.py inside the live stack's namespace (stack_iter_check legs, after the take-profit grid), 2026-12-27.
# Adds stack rows for ideas 366-370 and 373 (engine/reports/new_ideas_2026-12-27.md). Needs: pA, D0, e, S, sess, t, bt, B6, _dw,
# dcal_ret, add, SPV, FRV. Calendar rows reuse the 3x weekly double calendar (D0, $ P&L per 1x, 1% of equity debit a cycle).
import json as _json
from engine import data as _ED
INF = {}
_sp4 = SPV(fr=FRV, k=4)
_dD0 = D0.diff().fillna(D0.iloc[0])


def cal2(D=0.15, L=30, wd=None, rc=False):
    """Own daily-mark double calendar (mid marks, settle short legs at intrinsic, long legs at the expiry-day mid; $0.65 a
    contract a leg on open and close). wd: only cycles opened on that weekday with a front expiry on the same weekday.
    rc: re-centre when the 15:50 spot is below the put strike or above the call strike (close at bid/ask, reopen 0.15 delta
    each side at the same front and back expiries, natural fills)."""
    ns = dict(B6.__dict__); ns['MISS'] = []
    src = (_dw.replace("            if q is None:\n                break\n",
                       "            if q is None:\n                iv = max(sg * (S1 - K), 0); q = (iv, iv); MISS.append((d, side))\n")
           .replace('legs(t, bt, d, 30, 7)', f'legs(t, bt, d, {L}, 7)'))
    if wd is not None:
        a_ = "        if s7 is None or s30 is None:\n"
        assert a_ in src
        src = src.replace(a_, f"        if s7 is not None and (d.weekday() != {wd} or pd.Timestamp(s7[0].expiration.iloc[0]).weekday() != {wd}):\n"
                              f"            s7 = None\n" + a_, 1)
    exec(src, ns)
    dc2 = ns['dcal_weeks'](bt, D)
    p, nrc, fee = pd.Series(0.0, sess), [], 0.65 / 100
    for d, r in dc2.iterrows():
        s7, sL = B6.legs(t, bt, d, 7), B6.legs(t, bt, d, L, 7)
        X7 = s7[0].expiration.iloc[0]
        XL = [sL[j].loc[r[side + 'K']].expiration for j, side in enumerate('PC')]
        legs4 = [('P', r['PK'], X7, -1), ('C', r['CK'], X7, -1), ('P', r['PK'], XL[0], 1), ('C', r['CK'], XL[1], 1)]
        last = [(s7 if n < 0 else sL)[j].loc[K, ['bid', 'ask']].mean() for (side, K, _, n), j in zip(legs4, (0, 1, 0, 1))]
        deb = sum(r[s_ + 'mid'][0] for s_ in 'PC'); u = 0.01 * e[d] / deb
        prev = sum(n * m for (_, _, _, n), m in zip(legs4, last)) * u
        p[d] -= 4 * fee * u
        for day in sess[(sess > d) & (sess < r.x)]:
            qs = [t.quote(day, side, K, X) for side, K, X, _ in legs4]
            for i, z in enumerate(qs):
                if z and z[1] > 0:
                    last[i] = (z[0] + z[1]) / 2
            v = sum(n * m for (_, _, _, n), m in zip(legs4, last)) * u
            p[day] += v - prev; prev = v
            if not rc or legs4[0][1] * 1.01 <= t.close.get(day, 0) <= legs4[1][1] * 0.99 or not all(z and z[1] > 0 for z in qs):
                continue
            gp, gc = t.surface(day, 'P', bt.rate.get(day, 0)), t.surface(day, 'C', bt.rate.get(day, 0))
            if gp is None or gc is None or not len(gp) or not len(gc):
                continue
            sp = float(gp.spot.iloc[0])
            if legs4[0][1] <= sp <= legs4[1][1]:
                continue
            fp, fc = gp[(gp.expiration == X7) & (gp.bid > 0)], gc[(gc.expiration == X7) & (gc.bid > 0)]
            if not len(fp) or not len(fc):
                continue
            rp, rcl = fp.iloc[(fp.delta.abs() - D).abs().argmin()], fc.iloc[(fc.delta.abs() - D).abs().argmin()]
            lp, lc = t.quote(day, 'P', rp.strike, XL[0]), t.quote(day, 'C', rcl.strike, XL[1])
            if not (lp and lc and lp[1] > 0 and lc[1] > 0) or (rp.strike == legs4[0][1] and rcl.strike == legs4[1][1]):
                continue
            nat_close = sum(n * (z[0] if n > 0 else z[1]) for (_, _, _, n), z in zip(legs4, qs)) * u
            new4 = [('P', rp.strike, X7, -1), ('C', rcl.strike, X7, -1), ('P', rp.strike, XL[0], 1), ('C', rcl.strike, XL[1], 1)]
            nq = [(rp.bid, rp.ask), (rcl.bid, rcl.ask), lp, lc]
            o_nat = sum(n * (q[1] if n > 0 else q[0]) for (_, _, _, n), q in zip(new4, nq)) * u
            o_mid = sum(n * (q[0] + q[1]) / 2 for (_, _, _, n), q in zip(new4, nq)) * u
            cost = (v - nat_close) + (o_nat - o_mid) + 8 * fee * u
            p[day] -= cost
            nrc.append((day, sp, legs4[0][1], legs4[1][1], rp.strike, rcl.strike, cost / e[d]))
            legs4, last, prev = new4, [(q[0] + q[1]) / 2 for q in nq], o_mid
        S1 = t.close[r.x]
        vals = []
        for i, (side, K, X, n) in enumerate(legs4):
            if n < 0:
                vals.append(max((K - S1) if side == 'P' else (S1 - K), 0))
            else:
                z = t.quote(r.x, side, K, X)
                vals.append((z[0] + z[1]) / 2 if z and z[1] > 0 else last[i])
        v = sum(n * m for (_, _, _, n), m in zip(legs4, vals)) * u
        p[r.x] += v - prev - 2 * fee * u
    return p.cumsum(), dc2, nrc


# ---- hold control (own code) vs the live D0
Dh, dcF, _ = cal2()
INF['own_hold_vs_D0_max_abs_$'] = float((Dh - D0).abs().max()); INF['own_hold_end_$'] = float(Dh.iloc[-1]); INF['D0_end_$'] = float(D0.iloc[-1])
INF['fri_cycles'] = len(dcF)
print('[inj] own hold calendar vs D0: max |diff| $', INF['own_hold_vs_D0_max_abs_$'], 'end', INF['own_hold_end_$'], INF['D0_end_$'])

# ---- 366 drop the 2/8% monthly put spread; 367 drop the held-shares put spread
add('366 no monthly put spread', (0 * _sp4[0], []))
add('367 no held-shares put spread', _sp4, a=0.0)

# ---- 368 re-centre (difference own re-centre - own hold, added to D0)
Drc, _, NRC = cal2(rc=True)
INF['368_recentres'] = len(NRC); INF['368_by_year'] = pd.Series([z[0].year for z in NRC]).value_counts().sort_index().to_dict() if NRC else {}
INF['368_cost_median_pct_eq'] = float(np.median([z[6] for z in NRC])) if NRC else None
add('368 calendar re-centre', _sp4, D=D0 + (Drc - Dh))
print('[inj] 368 re-centres', len(NRC), INF['368_by_year'])

# ---- 369 Wednesday cycle: 1.5x Friday + 1.5x Wednesday from the first year with >= 45 Wednesday cycles
Dw, dcW, _ = cal2(wd=2)
wy = pd.Series(dcW.index.year).value_counts().sort_index()
INF['369_wed_cycles_by_year'] = {int(k): int(v) for k, v in wy.items()}
y0 = int(min([y for y, n in wy.items() if n >= 45] or [2100]))
INF['369_from_year'] = y0
dW = Dw.diff().fillna(Dw.iloc[0])
on = pd.Series(np.asarray(D0.index >= pd.Timestamp(f'{y0}-01-01')), D0.index)
add('369 half Wednesday cycle', _sp4, D=pd.Series(np.where(on, 0.5 * _dD0 + 0.5 * dW, _dD0), D0.index).cumsum())
print('[inj] 369 Wednesday cycles by year', INF['369_wed_cycles_by_year'], 'from', y0)

# ---- 370 calendar 3x -> 2x after NL losing weeks in a row, back to 3x after a winning week (week = cycle ending Friday)
wk = _dD0.groupby(_dD0.index.to_period('W-FRI')).sum()
for NL in (1, 2, 3):
    st, c, mw = 3, 0, {}
    for w, v in wk.items():
        mw[w] = st
        c = c + 1 if v < 0 else 0
        st = 2 if c >= NL else 3
    m = pd.Series(_dD0.index.to_period('W-FRI').map(mw), _dD0.index).astype(float) / 3
    INF[f'370_NL{NL}_weeks_at_2x'] = int(sum(1 for v in mw.values() if v == 2)); INF[f'370_NL{NL}_weeks'] = len(mw)
    add(f'370 calendar 2x after {NL} losing weeks', _sp4, D=(_dD0 * m).cumsum())

# ---- 373 calendar 1.5x (and 1.25x / 2x) on cycles opened while VIX/VIX3M > 1.05 (prior close)
rt = (_ED.fred('VIXCLS') / _ED.fred('VXVCLS')).dropna()
gate = (rt > 1.05).shift(1)
gate.index = pd.to_datetime(gate.index)
gm = pd.Series(1.0, D0.index); ng = 0
for d, r in dcF.iterrows():
    g_ = gate.asof(pd.Timestamp(d))
    if g_ is True or g_ == 1.0:
        ng += 1
        gm.loc[(gm.index > d) & (gm.index <= r.x)] = -1.0
INF['373_gate_cycles'] = ng
for k_ in (1.25, 1.5, 2.0):
    mk_ = pd.Series(np.where(gm == -1.0, k_, 1.0), D0.index)
    add(f'373 calendar {k_}x on gate cycles', _sp4, D=(_dD0 * mk_).cumsum())
print('[inj] 373 gate cycles', ng)
INF['368_events'] = [(str(z[0].date()), float(z[1]), float(z[2]), float(z[3]), float(z[4]), float(z[5]), float(z[6])) for z in NRC]
_json.dump(INF, open('engine/.cache/studies/n100d_stack_inj_info.json', 'w'), indent=1, default=str)
