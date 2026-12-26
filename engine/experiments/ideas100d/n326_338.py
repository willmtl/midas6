"""Ideas 326-338 (engine/reports/new_ideas_2026-12-27.md), 2026-12-27: better 4% day signals for the shares leg, inside the main strategy
(sh.py harness: main weights, rerun stack, VIX/VIX3M gate, no leverage, 20 first-come slots re-filled after any filter).
Signals / features from engine/.cache/ideas100d_swing_feat.csv (swing_feat.py). Filters drop trades before slotting; sizing rules scale a
trade's P&L and capital (peak use printed). Controls: 20 seeds of random removal / sizing of the same count, or the plain rule.
  deck-stack exec backend -- timeout 3000 env PYTHONPATH=/app python -W ignore engine/experiments/ideas100d/n326_338.py"""
import glob
exec(open('engine/experiments/ideas100d/sh.py').read())
P3 = F[F.entry == 'pb3'].reset_index(drop=True)                    # all pullback10 trades incl. 2.5-4% days
pb = PB.copy(); post = (pb.d_in >= '2020-01-01').to_numpy()
taken = lambda m: int(((m != 1) & post).sum())
print(tstats(pb.r[post], "live shares-leg trades 2020+"))


def filt(lbl, keep, ctrl=True):
    keep = np.asarray(keep, bool); n = taken(np.where(keep, 1, 0))
    print(f"\n {lbl}: removes {n} of {post.sum()} trades 2020+; " + tstats(pb.r[post & ~keep], "removed") + " | " + tstats(pb.r[post & keep], "kept"))
    O_, A_, _, _ = build(pb, keep.astype(float)); e, a = sh_eval(lbl, O_, A_, ref=EB0, rl='rebuilt base')
    if ctrl and n:
        rand_ctrl(lbl, pb, None, n, 'drop', pool=post)
    return e


def size(lbl, m, ctrl_x=None):
    m = np.asarray(m, float)
    print(f"\n {lbl}: resizes {taken(m)} of {post.sum()} trades 2020+ (" + ", ".join(f"x{v:g}: {int(((m == v) & post).sum())}" for v in sorted(set(m))) + ")")
    for v in sorted(set(m)):
        print("   " + tstats(pb.r[post & (m == v)], f"x{v:g}"))
    O_, A_, _, _ = build(pb, m); e, a = sh_eval(lbl, O_, A_, ref=EB0, rl='rebuilt base')
    if ctrl_x:
        rand_ctrl(lbl, pb, None, int(((m == ctrl_x) & post).sum()), ctrl_x, pool=post)
    return e


# ---------------------------------------------------------------- 326
print("\n=== 326: sigma trigger (ret >= 2.0 x 60-day sd and >= 2.5%) vs flat 4% ===")
p = P3.copy(); pp = (p.d_in >= '2020-01-01')
sg = (p.ret >= np.maximum(.025, 2 * p.sd60)).to_numpy()
print(f"  sigma set: {sg.sum()} trades ({(sg & pp).sum()} 2020+), of which {(sg & ~p.base).sum()} are 2.5-4% days; live set {p.base.sum()} ({(p.base & pp).sum()} 2020+)")
print("  " + tstats(p.r[sg & ~p.base & pp], "new (2.5-4% sigma days) 2020+") + " | " + tstats(p.r[p.base & ~sg & pp], "dropped live trades 2020+"))
for lbl, mk in (("326 sigma 2.0 sd & 2.5%", sg), ("326 sigma 1.75 sd & 2.5%", (p.ret >= np.maximum(.025, 1.75 * p.sd60)).to_numpy()),
                ("326 sigma 2.25 sd & 2.5%", (p.ret >= np.maximum(.025, 2.25 * p.sd60)).to_numpy())):
    O_, A_, _, _ = build(p[mk]); sh_eval(lbl, O_, A_, ref=EB0, rl='rebuilt base')
n_sg = int(sg.sum()); thr = np.sort(p.ret.to_numpy())[::-1][n_sg - 1]
fl = (p.ret >= thr).to_numpy()
O_, A_, _, _ = build(p[fl]); sh_eval(f"CONTROL flat {thr:.2%} same count ({fl.sum()})", O_, A_, ref=EB0, rl='rebuilt base')

# ---------------------------------------------------------------- 327
print("\n=== 327: ATR-scaled pullback (close <= signal close - k x ATR14) vs fixed 3% ===")
for k in ('atr0.75', 'atr1.0', 'atr1.25'):
    q = F[(F.entry == k) & F.base].reset_index(drop=True)
    qq = q.d_in >= '2020-01-01'
    print("  " + tstats(q.r[qq], f"{k} 2020+") + f"; median arm speed {q.speed.median():.0f} vs pb3 {pb.speed.median():.0f}")
    O_, A_, _, _ = build(q); sh_eval(f"327 {k}", O_, A_, ref=EB0, rl='rebuilt base')

# ---------------------------------------------------------------- 328-330
print("\n=== 328: volume >= 1.5 x 50-day average on the signal day ===")
filt("328 volume-confirmed", (pb.vr >= 1.5).to_numpy())
filt("328b volume >= 1.25x", (pb.vr >= 1.25).to_numpy(), ctrl=False)
filt("328c volume >= 2.0x", (pb.vr >= 2.0).to_numpy(), ctrl=False)
print("\n=== 329: close location >= 0.75 on the signal day ===")
filt("329 close location >= 0.75", (pb.cl >= .75).to_numpy())
filt("329b close location >= 0.6", (pb.cl >= .6).to_numpy(), ctrl=False)
print("\n=== 330: QQQ-relative signal (ret - beta60 x QQQ ret >= 4%) ===")
p = P3.copy(); idio = (p.ret - p.beta * p.qret)
mk = (idio >= .04).to_numpy()
print(f"  idiosyncratic set {mk.sum()} trades ({(mk & (p.d_in >= '2020-01-01')).sum()} 2020+), overlap with live {int((mk & p.base).sum())}")
O_, A_, _, _ = build(p[mk]); sh_eval("330 idiosyncratic >= 4%", O_, A_, ref=EB0, rl='rebuilt base')
thr = np.sort(p.ret.to_numpy())[::-1][mk.sum() - 1]
O_, A_, _, _ = build(p[(p.ret >= thr).to_numpy()]); sh_eval(f"CONTROL raw >= {thr:.2%} same count", O_, A_, ref=EB0, rl='rebuilt base')
filt("330b live set, idiosyncratic part >= 4%", (pb.ret - pb.beta * pb.qret >= .04).to_numpy())

# ---------------------------------------------------------------- 331
print("\n=== 331: QQQ red on the signal day -> 1.5x slot ===")
size("331 red-QQQ 1.5x", np.where(pb.qret < 0, 1.5, 1.), 1.5)

# ---------------------------------------------------------------- 332
print("\n=== 332: gap-built (gap share >= 70%) vs intraday-built (<= 30%) ===")
gb, ib = (pb.gap >= .7).to_numpy(), (pb.gap <= .3).to_numpy()
isx = (pb.d_in < '2024-01-01').to_numpy()
for lbl, mk in (("gap-built", gb), ("intraday-built", ib), ("mixed", ~gb & ~ib)):
    print("   " + tstats(pb.r[post & isx & mk], f"{lbl} IS") + " | " + tstats(pb.r[~isx & mk], f"{lbl} OOS"))
filt("332a drop gap-built", ~gb, ctrl=False)
filt("332b drop intraday-built", ~ib, ctrl=False)
size("332c gap-built 1.25x", np.where(gb, 1.25, 1.))
size("332d intraday-built 1.25x", np.where(ib, 1.25, 1.))

# ---------------------------------------------------------------- 333
print("\n=== 333: earnings within 1 session of the signal day: 1.25x, news-free 0.75x ===")
def edates(t):
    fs = sorted(glob.glob(f'engine/.cache/earnings/{t}_eps_*.parquet'))
    if not fs:
        return None
    e = pd.read_parquet(fs[-1]).dropna(subset=['report_date'])
    d = pd.to_datetime(e.report_date)
    # event session: before market -> that day, after market / unknown -> next session
    pos = ix.searchsorted(d) + np.where(e['when'].fillna('').str.startswith('Before'), 0, 1)
    pos = pos[(pos >= 0) & (pos < len(ix))]
    return ix[pos]
ED = {t: edates(t) for t in pb.t.unique()}
nocov = [t for t, v in ED.items() if v is None or len(v) == 0]
def near(r):
    v = ED.get(r.t)
    if v is None or len(v) == 0:
        return np.nan
    s = ix.searchsorted(r.sig)
    return float(any(abs(ix.searchsorted(x) - s) <= 1 for x in v))
pb['earn'] = [near(r) for r in pb.itertuples()]
print(f"  names without earnings history: {len(nocov)} ({', '.join(nocov[:15])}); earnings-day signals {int((pb.earn == 1).sum())} of {pb.earn.notna().sum()} covered "
      f"({int(((pb.earn == 1) & post).sum())} 2020+)")
print("   " + tstats(pb.r[post & (pb.earn == 1)], "earnings") + " | " + tstats(pb.r[post & (pb.earn == 0)], "news-free"))
size("333 earnings 1.25x / news-free 0.75x", np.where(pb.earn == 1, 1.25, np.where(pb.earn == 0, .75, 1.)))
size("333b earnings 1.25x only", np.where(pb.earn == 1, 1.25, 1.), 1.25)

# ---------------------------------------------------------------- 334
print("\n=== 334: 252-day range position: top third vs bottom third ===")
for lbl, mk in (("top third", pb.rpos >= 2 / 3), ("middle", (pb.rpos < 2 / 3) & (pb.rpos > 1 / 3)), ("bottom third", pb.rpos <= 1 / 3)):
    print("   " + tstats(pb.r[post & isx & mk], f"{lbl} IS") + " | " + tstats(pb.r[~isx & mk], f"{lbl} OOS"))
filt("334a drop bottom third", ~(pb.rpos <= 1 / 3).to_numpy())
filt("334b drop top third", ~(pb.rpos >= 2 / 3).to_numpy())

# ---------------------------------------------------------------- 335
print("\n=== 335: breadth of the day: lone (<= 2 same-day signals) vs thrust (>= 10) ===")
allsig = F[F.base].drop_duplicates(['t', 'sig']).groupby('sig').size()
pb['nsig'] = allsig.reindex(pb.sig).fillna(1).values
print(f"  same-day live signals per trade: median {pb.nsig.median():.0f}, max {pb.nsig.max():.0f}; lone {int(((pb.nsig <= 2) & post).sum())}, "
      f">= 10 {int(((pb.nsig >= 10) & post).sum())}, >= 5 {int(((pb.nsig >= 5) & post).sum())} (2020+)")
for lbl, mk in (("lone <= 2", pb.nsig <= 2), ("3-9", (pb.nsig > 2) & (pb.nsig < 10)), ("thrust >= 10", pb.nsig >= 10), ("thrust >= 5", pb.nsig >= 5)):
    print("   " + tstats(pb.r[post & isx & mk], f"{lbl} IS") + " | " + tstats(pb.r[~isx & mk], f"{lbl} OOS"))
size("335a lone 1.25x", np.where(pb.nsig <= 2, 1.25, 1.), 1.25)
size("335b thrust (>= 5) 1.25x", np.where(pb.nsig >= 5, 1.25, 1.), 1.25)

# ---------------------------------------------------------------- 336-338
print("\n=== 336: day+1 close >= signal-day midpoint before arming ===")
filt("336 second-day hold", pb.hold1.to_numpy())
print("\n=== 337: quiet pullback (mean pullback volume < 0.7 x signal-day volume) ===")
filt("337 quiet pullback < 0.7x", (pb.pbv < .7).to_numpy())
filt("337b quiet pullback < 0.5x", (pb.pbv < .5).to_numpy(), ctrl=False)
print("\n=== 338: pullback speed: fast (<= 2 sessions) 0.5x, slow (>= 5) 1.25x ===")
for lbl, mk in (("fast <= 2", pb.speed <= 2), ("3-4", (pb.speed > 2) & (pb.speed < 5)), ("slow >= 5", pb.speed >= 5)):
    print("   " + tstats(pb.r[post & isx & mk], f"{lbl} IS") + " | " + tstats(pb.r[~isx & mk], f"{lbl} OOS"))
size("338 speed sizing", np.where(pb.speed <= 2, .5, np.where(pb.speed >= 5, 1.25, 1.)))
size("338b fast 0.5x only", np.where(pb.speed <= 2, .5, 1.), .5)
