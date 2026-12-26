"""Goal round 9 (user 2026-12-26: Sharpe 3+ without leverage or margin, and "we cant lower return, we going to need a new way").
Round 8 got Sharpe 3.17 only by giving up 13 points of CAGR. Here: a new stream, the QQQ noise-band intraday sleeve
(noise_band.md: lifted an older mix 3.02 -> 3.18), added as a 10th overlay column of the main + VIX gate mix. Short side done
buy-only by holding PSQ (1x inverse QQQ) intraday (user does not short); PSQ ~ -QQQ intraday, its wider spread covered by the cost grid.
No margin: the sleeve's activity = 1 on every traded day (its intraday cash cannot also back the stack), cut pro rata with the
other overlays above equity. Two refits: main objective (max IS CAGR s.t. IS Sharpe >= 3.1) and "keep return" (max IS Sharpe
s.t. IS log-growth >= main's). Pass = full CAGR >= 69.2% AND full Sharpe >= 3.0, then OOS, ex best 10 days, by year.
Usage: python -W ignore engine/experiments/swing_wheel/goal_round9.py > engine/reports/goal_round9.txt"""
src = open('engine/experiments/swing_wheel/goal_rotation_shares.py').read()
exec(src[:src.index('run("all trades, cap')])
from engine import data
from engine.experiments.noise_band_perfect import frame, run as nb_run
from engine.experiments.vwap_fade import bars1

e0 = evp(np.array([.86, .24, 0, .04, 0, 0, .20, .20, .44]), Gv, vixm); s0 = st(e0); g0 = ocg(e0[IS])
dd = lambda x: (np.cumprod(1 + x + bv) / np.maximum.accumulate(np.cumprod(1 + x + bv)) - 1).min()
pr_ = lambda s: f"full {s[0]:6.1%} {s[1]:4.2f} | IS {s[2]:6.1%} {s[3]:4.2f} | OOS {s[4]:6.1%} {s[5]:4.2f} | ex10 {s[6]:4.2f}"
print(f"baseline main + VIX gate: {pr_(s0)} DD {dd(e0):.1%}")
F = frame(bars1('QQQ'))
c = data.bars('QQQ').close; c.index = pd.to_datetime(c.index).normalize()
z = (np.log(c).diff().abs() / np.log(c).diff().rolling(60).std()).shift().reindex(ix)
big = (z > z[ix < '2024'].quantile(.8)).to_numpy()
obj_main = objp
obj_keep = lambda e: sha(e) if ocg(e) >= g0 else -1e9 + ocg(e)
for side in ('both', 'long'):
    for cost in (.3e-4, 1e-4, 2e-4):
        r = nb_run(F, freq=60, side=side, cost=cost); r.index = pd.to_datetime(r.index)
        r = r.reindex(ix).fillna(0).to_numpy()
        for skip in (False, True):
            x = np.where(big, 0, r) if skip else r
            Ov, Av = np.c_[O0, x], np.c_[A0, (x != 0).astype(float)]
            lbl = f"{side} {cost * 1e4:.1f}bp{' skip-big' if skip else ''}"
            print(f"\n== noise band {lbl}: stand-alone Sharpe {sha(x):.2f} (IS {sha(x[IS]):.2f} OOS {sha(x[~IS]):.2f}), traded {np.mean(x != 0):.0%}")
            for nm, ob in (('main objective', obj_main), ('keep return', obj_keep)):
                objp = ob
                w, _ = fitw(Gv, vixm, w=np.r_[.86, .24, 0, .04, 0, 0, .20, .20, .44, 0]); e = evp(w, Gv, vixm); s = st(e)
                ok = s[0] >= s0[0] - 1e-9 and s[1] >= 3.0
                print(f"  {nm:15s} {pr_(s)} DD {dd(e):6.1%} | {'PASS' if ok else 'no  '} | " + " ".join(f"{v:.2f}" for v in w))
                if ok:
                    print("    by year CAGR / Sharpe: " + " ".join(f"{y}: {cg(e[ix.year == y], bv[ix.year == y]):.0%} {sha(e[ix.year == y]):.2f}" for y in sorted(set(ix.year))))
                    srt = np.argsort(x); top = x != 0
                    xt = x.copy(); xt[srt[-20:]] = 0; Ov[:, -1] = xt; e2 = evp(w, Gv, vixm)
                    print(f"    sleeve without its best 20 days (same weights): {pr_(st(e2))}"); Ov[:, -1] = x
