"""Shared harness for ideas100d (engine/reports/new_ideas_2026-12-27.md), 2026-12-27. exec() this file (not import).
Main strategy frame: ideas100c/bh.py + n41_52_alloc.py header (rerun live stack, main weights w0, VIX/VIX3M overlay gate, no
leverage; EB = baseline 60.3 / 2.66). Shares leg rebuilt from engine/.cache/ideas100d_swing_feat.csv (swing_feat.py) plus the
3%-day trades (swing_entry3.csv) exactly as the harness builds it (combo58_shares_luck.mat, first-come 20 slots, O = 0.5 x sum of
per-trade path diffs - open slots / 20 x bills, A = open slots / 20). Per-trade multipliers scale both P&L and capital.
Helpers:
  build(df, mult=None, cap=20)   -> (O, A, keep, TTv)  df = trade rows (d_in, d_out, path, r ...)
  sh_eval(lbl, O, A, ex=None)    -> (e, stats dict, pass flag) printed vs the baseline, with peak capital use
  quiet(O, A)                    -> stats dict (no print), for random controls
  rand_ctrl(lbl, df, n_aff, how) -> 20-seed control: remove (how='drop') or 1.5x / 1.25x (how=float) n_aff random trades
  bb_eval(lbl, m)                -> buyback column with per-event multiplier m (0 = skip), judged vs the baseline"""
import os, io, json, contextlib
src = open('engine/experiments/ideas100c/n41_52_alloc.py').read()
exec(src[:src.index("# ---------------------------------------------------------------- 41")])
s54 = open('engine/experiments/ideas100c/n54_65_risk.py').read()
exec(s54[s54.index("# ---------------------------------------------------------------- buyback per name"):
         s54.index("# ---------------------------------------------------------------- 54")])
ACT = [k for k in COLS if W[k] > .005]
wsh, wbb = W['shares'], W['buyback']
SB = stats(EB)
F = pd.read_csv('engine/.cache/ideas100d_swing_feat.csv', parse_dates=['sig', 'arm', 'd_in', 'd_out'])
T3 = pd.read_csv('engine/.cache/swing_entry3.csv', parse_dates=['d_in', 'd_out'])
T3 = T3[T3.entry == 'pullback10'].assign(t3=True)
PB = F[(F.entry == 'pb3') & F.base].reset_index(drop=True)            # live shares-leg signals (4% day, pullback10)


def mat2(TT):
    M_ = np.zeros((len(TT), len(ix)))
    for i, r in enumerate(TT.itertuples()):
        p = np.r_[1., np.array(r.path.split(), float)]; d = sess[sess >= r.d_in][:len(p)]
        M_[i] = (.1 * pd.Series(p[:len(d)], d).diff().fillna(0)).reindex(ix).fillna(0).values
    return M_


def capk(TT, cap=20):
    keep, open_ = np.zeros(len(TT), bool), []
    for i in range(len(TT)):
        open_ = [o for o in open_ if o > TT.d_in.iloc[i]]
        c_ = cap(TT.d_in.iloc[i]) if callable(cap) else cap
        if TT.mult.iloc[i] > 0 and len(open_) < c_:
            keep[i] = True; open_.append(TT.d_out.iloc[i])
    return keep


def build(df, mult=None, cap=20):
    d = df.copy(); d['mult'] = 1. if mult is None else np.asarray(mult, float)
    TTv = pd.concat([d, T3.assign(mult=1.)], ignore_index=True)
    TTv = TTv[TTv.d_in >= '2020-01-01'].sort_values('d_in', kind='stable').reset_index(drop=True)
    keep = capk(TTv, cap); Mv = mat2(TTv[keep]); mm = TTv.mult[keep].to_numpy()[:, None]
    op = (Mv != 0) * mm
    return pd.Series((Mv * mm).sum(0), ix) * .5 - pd.Series(op.sum(0), ix) / 20 * bill, pd.Series(op.sum(0), ix) / 20, keep, TTv


def quiet(O_, A_, Ob=None, Ab=None):
    om, am = {'shares': O_} if O_ is not None else {}, {'shares': A_} if A_ is not None else {}
    if Ob is not None:
        om['buyback'], am['buyback'] = Ob, Ab
    with contextlib.redirect_stdout(io.StringIO()):
        e, _ = ext('q', {}, [], refit=False, Omod=om, Amod=am)
    return e


def fmt(a, z=SB):
    return (f"IS {100 * (a['ci'] - z['ci']):+.1f}/{a['si'] - z['si']:+.2f}, OOS {100 * (a['co'] - z['co']):+.1f}/{a['so'] - z['so']:+.2f}, "
            f"ex-top10 {100 * (a['ct'] - z['ct']):+.1f}/{a['st'] - z['st']:+.2f}")


def passes(a, z=SB):
    return a['ci'] > z['ci'] and a['si'] > z['si'] and a['co'] > z['co'] and a['so'] > z['so'] and a['ct'] > z['ct'] and a['st'] > z['st']


def sh_eval(lbl, O_, A_, Ob=None, Ab=None, ref=None, rl='baseline'):
    e = quiet(O_, A_, Ob, Ab); a = stats(e); x = e - EB
    use = USE0 - (0 if A_ is None else wsh * (A0['shares'] - A_)) - (0 if Ab is None else wbb * (A0['buyback'] - Ab))
    print(f"  {lbl:58s} {100 * a['c']:5.1f} / {a['s']:.2f} / {100 * a['dd']:5.1f} | vs base {fmt(a)} | diff w/o its 10 best days "
          f"{x.drop(x.nlargest(10).index).sum() * 100:+.1f}% | peak use {use.max():.0%} | {'PASS' if passes(a) else 'fail'}")
    if ref is not None:
        print(f"  {'':58s} vs {rl}: {fmt(a, stats(ref))}")
    return e, a


def rand_ctrl(lbl, df, base_keep_mask, n_aff, how='drop', seeds=20, pool=None):
    """n_aff random trades of df (from pool mask if given) dropped (how='drop') or sized x how; returns list of stats."""
    out = []
    idx = np.flatnonzero(pool if pool is not None else np.ones(len(df), bool))
    for sd_ in range(seeds):
        rng = np.random.default_rng(sd_); pick = rng.choice(idx, min(n_aff, len(idx)), replace=False)
        m = np.ones(len(df)); m[pick] = 0. if how == 'drop' else how
        O_, A_, _, _ = build(df, m); out.append(stats(quiet(O_, A_)))
    k = ['ci', 'si', 'co', 'so', 'ct', 'st']
    med = {kk: float(np.median([o[kk] for o in out])) for kk in k}
    npass = sum(passes(o) for o in out)
    print(f"  {'CONTROL ' + lbl:58s} 20-seed median vs base {fmt(med)} | seeds passing {npass}/20")
    return med


def tstats(r, lbl):
    r = pd.Series(r)
    if len(r) == 0:
        return f"{lbl}: 0 trades"
    return (f"{lbl}: n {len(r)}, mean {r.mean():+.2%}, median {r.median():+.2%}, hit {(r > 0).mean():.0%}, mean w/o best 10 "
            f"{r.drop(r.nlargest(min(10, len(r) - 1)).index).mean() if len(r) > 10 else float('nan'):+.2%}")


O_b, A_b, K_b, TT_b = build(PB)
print(f"\nshares rebuild from swing_feat vs harness column: max abs diff O {(O_b - O0['shares']).abs().max():.2e}, "
      f"corr {np.corrcoef(O_b, O0['shares'])[0, 1]:.4f}; {K_b.sum()} of {len(TT_b)} trades taken (2020+)")
EB0, SB0 = None, None
_e = quiet(O_b, A_b); SB0 = stats(_e); EB0 = _e
print(f"  rebuilt-base main: {100 * SB0['c']:.1f} / {SB0['s']:.2f} | vs harness base {fmt(SB0)}")


def bb_eval(lbl, m, ref=None):
    ob, ab = bbmod(np.asarray(m, float))
    return sh_eval(lbl, None, None, ob, ab, ref)
