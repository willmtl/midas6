"""Ideas 348-354 (engine/reports/new_ideas_2026-12-27.md), 2026-12-27: shares-leg slots, sizing and name rules inside the main strategy
(sh.py harness: main weights, rerun stack, VIX/VIX3M gate, no leverage, 20 first-come slots; per-trade multipliers scale P&L and capital).
  348 stale-loser swap: when 20 slots are full and a signal arms, close the oldest open trade older than 10 sessions and below entry
  349 slot by the name's expanding median holding time (< 8 sessions 1.25x = 4.5%, > 15 sessions 0.75x = 2.7%)
  350 name hit rate over the past 3 years (>= 8 past trades): >= 60% 1.25x, <= 40% 0.75x; also weights frozen at 2023-12 for OOS
  351 cooldown: no new trade in a name for 126 sessions after three straight losses (control = random 126-session bans)
  352 skip a signal within 10 sessions after a losing exit in the same name (count first)
  353 same-day arms: >= 8 -> 1.25x (4.5%), 1-2 -> 0.833x (3.0%)
  354 cap 25 slots while QQQ (prior close) > its 100-day average, 20 otherwise
Per-name history uses every live signal trade (taken or not) whose exit is before the new entry (no look-ahead).
  deck-stack exec backend -- timeout 3000 env PYTHONPATH=/app python -W ignore engine/experiments/ideas100d/n348_354.py"""
exec(open('engine/experiments/ideas100d/sh.py').read())
pb = PB.copy().sort_values('d_in', kind='stable').reset_index(drop=True)
post = (pb.d_in >= '2020-01-01').to_numpy(); IS_ = post & (pb.d_in < '2024-01-01').to_numpy(); OOS_ = (pb.d_in >= '2024-01-01').to_numpy()
taken = lambda m: int(((m != 1) & post).sum())
SS = pd.DatetimeIndex(sess)
si = lambda d: int(SS.searchsorted(pd.Timestamp(d)))
pb['hold'] = [si(b) - si(a) for a, b in zip(pb.d_in, pb.d_out)]
print(tstats(pb.r[post], "live shares-leg trades 2020+") + f"; median holding {pb.hold.median():.0f} sessions")


def size(lbl, m, ctrl_x=None, pool=None):
    m = np.asarray(m, float)
    print(f"\n {lbl}: resizes {taken(m)} of {post.sum()} trades 2020+ (" + ", ".join(f"x{v:g}: {int(((m == v) & post).sum())}" for v in sorted(set(m))) + ")")
    for v in sorted(set(m)):
        print("   " + tstats(pb.r[IS_ & (m == v)], f"x{v:g} IS") + " | " + tstats(pb.r[OOS_ & (m == v)], "OOS"))
    O_, A_, _, _ = build(pb, m); e, a = sh_eval(lbl, O_, A_, ref=EB0, rl='rebuilt base')
    if ctrl_x:
        rand_ctrl(lbl, pb, None, int(((m == ctrl_x) & post).sum()), ctrl_x, pool=post if pool is None else post & pool)
    return e


def filt(lbl, keep, ctrl=True):
    keep = np.asarray(keep, bool); n = taken(np.where(keep, 1, 0))
    print(f"\n {lbl}: removes {n} of {post.sum()} trades 2020+; " + tstats(pb.r[post & ~keep], "removed") + " | " + tstats(pb.r[post & keep], "kept"))
    O_, A_, _, _ = build(pb, keep.astype(float)); e, a = sh_eval(lbl, O_, A_, ref=EB0, rl='rebuilt base')
    if ctrl and n:
        rand_ctrl(lbl, pb, None, n, 'drop', pool=post)
    return e


# ---------------------------------------------------------------- 348
print("\n=== 348: stale-loser swap when the 20 slots are full ===")
def build_swap(df, cap=20, age=10, thr=1.):
    """First-come slots; when full, the oldest open trade older than `age` sessions whose prior close is below thr x entry is
    closed at the prior close (path truncated) and the new trade takes its slot. Returns O, A, swaps list."""
    d = df.copy(); d['mult'] = 1.
    TTv = pd.concat([d, T3.assign(mult=1.)], ignore_index=True)
    TTv = TTv[TTv.d_in >= '2020-01-01'].sort_values('d_in', kind='stable').reset_index(drop=True)
    paths = [np.r_[1., np.array(p.split(), float)] for p in TTv.path]
    end = [pd.Timestamp(x) for x in TTv.d_out]; keep = np.zeros(len(TTv), bool); cut = {}; open_, swaps, full = [], [], 0
    for i in range(len(TTv)):
        di = TTv.d_in.iloc[i]
        open_ = [j for j in open_ if end[j] > di]
        if len(open_) >= cap:
            full += 1
            k_ = {j: si(di) - si(TTv.d_in.iloc[j]) for j in open_}
            cand = [j for j in open_ if k_[j] > age and paths[j][min(k_[j], len(paths[j])) - 1] < thr]
            if cand:
                j = min(cand, key=lambda j: TTv.d_in.iloc[j]); cut[j] = k_[j]; end[j] = di; open_.remove(j)
                swaps.append((TTv.t.iloc[j], TTv.d_in.iloc[j], di, paths[j][k_[j] - 1] - 1, paths[j][-1] - 1, TTv.t.iloc[i], paths[i][-1] - 1))
        if len(open_) < cap:
            keep[i] = True; open_.append(i)
    M_ = np.zeros((keep.sum(), len(ix)))
    for n_, i in enumerate(np.flatnonzero(keep)):
        p = paths[i][:cut[i]] if i in cut else paths[i]; dd_ = SS[SS >= TTv.d_in.iloc[i]][:len(p)]
        M_[n_] = (.1 * pd.Series(p[:len(dd_)], dd_).diff().fillna(0)).reindex(ix).fillna(0).values
    op = (M_ != 0)
    # capital: a slot is used from entry to (truncated) exit
    A_ = pd.Series(0., ix)
    for i in np.flatnonzero(keep):
        A_[(ix >= TTv.d_in.iloc[i]) & (ix < end[i])] += 1 / 20
    O_ = pd.Series(M_.sum(0), ix) * .5 - A_ * bill
    return O_, A_, swaps, full
O_, A_, sw, full = build_swap(pb)
print(f"  arms with all 20 slots full: {full}; swaps: {len(sw)}")
if sw:
    s_ = pd.DataFrame(sw, columns=['out', 'out_in', 'day', 'out_at_swap', 'out_final', 'new', 'new_final'])
    print(f"  swapped-out trades: at swap {s_.out_at_swap.mean():+.2%} mean, would have ended {s_.out_final.mean():+.2%} mean "
          f"(gain given up {(s_.out_final - s_.out_at_swap).mean():+.2%}); new trades taken {s_.new_final.mean():+.2%} mean")
    print(s_.to_string(max_rows=40))
if len(sw) < 30:
    print("  -> fewer than 30 swaps: the idea's own stop rule applies (shown for information)")
sh_eval("348 stale-loser swap (age > 10, below entry)", O_, A_, ref=EB0, rl='rebuilt base')
O_, A_, sw2, _ = build_swap(pb, age=5)
sh_eval(f"348b stale-loser swap (age > 5), {len(sw2)} swaps", O_, A_, ref=EB0, rl='rebuilt base')
O_c, A_c, _, _ = build_swap(pb, age=10 ** 6)
sh_eval("348 check: swap disabled (should equal rebuilt base)", O_c, A_c, ref=EB0, rl='rebuilt base')

# ---------------------------------------------------------------- name history
def hist(i):
    return pb[(pb.t == pb.t.iloc[i]) & (pb.d_out < pb.d_in.iloc[i])]

print("\n=== 349: slot size by the name's expanding median holding time ===")
mh = np.array([hist(i).hold.median() if len(hist(i)) >= 3 else np.nan for i in range(len(pb))])
print(f"  names with >= 3 past trades: {int((~np.isnan(mh) & post).sum())} of {post.sum()} trades 2020+")
size("349 median hold < 8 -> 1.25x, > 15 -> 0.75x", np.where(mh < 8, 1.25, np.where(mh > 15, .75, 1.)))
size("349b median hold < 8 -> 1.25x only", np.where(mh < 8, 1.25, 1.), 1.25)

print("\n=== 350: name hit rate over the past 3 years (>= 8 past trades) ===")
def hr(i, asof=None):
    h = hist(i); d0 = pb.d_in.iloc[i] if asof is None else pd.Timestamp(asof)
    h = h[(h.d_out < d0) & (h.d_out >= d0 - pd.Timedelta(days=3 * 365))]
    return (h.r > 0).mean() if len(h) >= 8 else np.nan
h3 = np.array([hr(i) for i in range(len(pb))])
hf = np.array([hr(i, '2023-12-31') if OOS_[i] else h3[i] for i in range(len(pb))])
print(f"  trades with >= 8 past trades in 3 years: {int((~np.isnan(h3) & post).sum())} (frozen at 2023-12 for OOS: {int((~np.isnan(hf) & post).sum())})")
size("350 hit >= 60% 1.25x, <= 40% 0.75x", np.where(h3 >= .6, 1.25, np.where(h3 <= .4, .75, 1.)))
size("350b same, OOS weights frozen at 2023-12", np.where(hf >= .6, 1.25, np.where(hf <= .4, .75, 1.)))
def hr5(i, n=5):
    h = hist(i); d0 = pb.d_in.iloc[i]; h = h[h.d_out >= d0 - pd.Timedelta(days=3 * 365)]
    return (h.r > 0).mean() if len(h) >= n else np.nan
h5 = np.array([hr5(i) for i in range(len(pb))])
size("350c (gate wider) >= 5 past trades", np.where(h5 >= .6, 1.25, np.where(h5 <= .4, .75, 1.)))

print("\n=== 351: 126-session name cooldown after three straight losses ===")
ban = np.zeros(len(pb), bool); bans = []
for i in range(len(pb)):
    h = hist(i).sort_values('d_out')
    if len(h) < 3:
        continue
    # last time three consecutive losses completed
    lz = (h.r <= 0).astype(int).to_numpy(); ends = h.d_out.to_numpy()
    for k in range(2, len(h)):
        if lz[k] and lz[k - 1] and lz[k - 2] and si(pb.d_in.iloc[i]) - si(ends[k]) <= 126:
            ban[i] = True; bans.append((pb.t.iloc[i], pd.Timestamp(ends[k]).date())); break
print(f"  banned trades: {int(ban.sum())} ({int((ban & post).sum())} 2020+); ban episodes {len(set(bans))}")
filt("351 three-loss cooldown 126 sessions", ~ban)

print("\n=== 352: skip within 10 sessions after a losing exit in the same name ===")
rl = np.array([bool(((hist(i).r <= 0) & (np.array([si(d) for d in hist(i).d_out], dtype=int) >= si(pb.d_in.iloc[i]) - 10)).any()) for i in range(len(pb))])
print(f"  re-entries within 10 sessions of a losing exit: {int(rl.sum())} ({int((rl & post).sum())} 2020+)")
if (rl & post).sum() < 30:
    print("  -> fewer than 30 skips: the idea's own stop rule applies (shown for information)")
filt("352 no re-entry after a loss", ~rl, ctrl=False)

print("\n=== 353: slot size by same-day arm count ===")
na = pb.groupby('d_in').t.transform('size').to_numpy()
print(f"  same-day entries: median {np.median(na[post]):.0f}; >= 8: {int(((na >= 8) & post).sum())}, 1-2: {int(((na <= 2) & post).sum())}")
m353 = np.where(na >= 8, 1.25, np.where(na <= 2, 1 / 1.2, 1.))
size("353 >= 8 arms 1.25x, 1-2 arms 0.833x", m353)
size("353b >= 8 arms 1.25x only", np.where(na >= 8, 1.25, 1.), 1.25)
size("353c >= 5 arms 1.25x, 1-2 arms 0.833x", np.where(na >= 5, 1.25, np.where(na <= 2, 1 / 1.2, 1.)))

print("\n=== 354: 25 slots while QQQ > 100-day average (prior close), 20 otherwise ===")
q = data.bars('QQQ'); q.index = pd.to_datetime(q.index).normalize(); qc = q.close
up = (qc > qc.rolling(100).mean()).shift(1).fillna(False)
capf = lambda d: 25 if bool(up.asof(pd.Timestamp(d))) else 20
for lbl, cf in (("354 cap 25 in uptrend", capf), ("354b cap 25 always", 25), ("354c cap 22 in uptrend", lambda d: 22 if bool(up.asof(pd.Timestamp(d))) else 20),
                ("354d cap 30 in uptrend", lambda d: 30 if bool(up.asof(pd.Timestamp(d))) else 20)):
    O_, A_, kp, TTv = build(pb, None, cf)
    print(f"  {lbl}: trades taken {kp.sum()} vs {K_b.sum()} base; peak slots {A_.max() * 20:.0f}")
    sh_eval(lbl, O_, A_, ref=EB0, rl='rebuilt base')
