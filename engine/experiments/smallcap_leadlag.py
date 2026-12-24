"""Volume lead-lag (Chordia & Swaminathan 2000; volume_leadlag.py found it gone among the top 500) inside small caps, 2026-12-24:
smallcap_signals.py's universe (flagship point-in-time cap < $2B), dollar-volume floor lowered to $1M so a low-volume tercile
exists. Each day names split by trailing 63-day mean dollar volume, top vs bottom tercile, equal weight; weeks of 5 sessions.
Terciles fixed at each week's first session and held buy-and-hold through the week (a daily-rebalanced equal weight
earned 250%/yr on biotech from bid-ask bounce). Book: hold the low-volume tercile next week only when the high-volume
tercile rose this week, vs always holding it. 25 bp a side on the weekly change of weights. All small / biotech-pharma / non-bio; tails and stack add as smallcap_signals.
  run like smallcap_signals.py"""
SRC = open('engine/experiments/smallcap_signals.py').read()
exec(SRC[:SRC.index('out = [')])
live = small.reindex(c.index, method='ffill', limit=100).fillna(False).astype(bool) & (dv >= 1e6)
out = ['Volume lead-lag inside small caps (smallcap_leadlag.py), weekly buy-and-hold terciles', MASKNOTE]


def tercile(rr, mem, wk):
    """Daily return of a tercile picked on the week's first session and held through the week; weights at week start."""
    mem = mem.groupby(wk).transform('first').astype(bool)
    x = rr.where(mem).fillna(0)
    g = (1 + x).groupby(wk).cumprod()
    gp = g.groupby(wk).shift().fillna(1).where(mem)
    w0 = mem[pd.Series(wk, mem.index).diff().ne(0).values].astype(float)
    w0 = w0.div(w0.sum(1), axis=0)
    turn = w0.diff().abs().sum(1).reindex(rr.index).fillna(0)
    return ((gp * x).sum(1) / gp.sum(1)).fillna(0), turn


for g, cols in {'all small': list(B), 'biotech/pharma small': [t for t in B if sec.get(t) in BIO],
                'non-bio small': [t for t in B if sec.get(t) not in BIO]}.items():
    lv, rr = live[cols]['2016':], r[cols]['2016':]
    rk = dv[cols]['2016':].shift().where(lv & rr.notna()).rank(axis=1, pct=True)
    wk = np.arange(len(rr)) // 5
    hi_, _ = tercile(rr, rk > 2 / 3, wk)
    lo_, turn = tercile(rr, rk < 1 / 3, wk)
    hw = (1 + hi_).groupby(wk).prod() - 1
    lw = (1 + lo_).groupby(wk).prod() - 1
    t = np.polyfit(hw.values[:-1], lw.values[1:], 1)[0]
    pos = pd.Series((hw.shift(1) > 0).astype(float).values[wk], hi_.index)     # this week's high-vol sign -> next week
    W = pos.to_frame('lo')
    p = pos * (lo_ - .0025 * turn) - .0025 * pos.diff().abs().fillna(0)
    held = lw[(hw.shift(1) > 0).values]
    out.append(f"\n== {g}: slope next-week low-vol on high-vol {t:+.3f}, corr {np.corrcoef(hw.values[:-1], lw.values[1:])[0, 1]:+.2f}, "
               f"weekly turnover {turn[turn > 0].mean():.0%}")
    out += report('hold low-vol after high-vol up week', p, W, list(held.values - .005))
    out += report('hold low-vol always', lo_ - .0025 * turn, pd.Series(1.0, lo_.index).to_frame('lo'), list(lw.values))
    out += report('hold high-vol always', hi_, pd.Series(1.0, hi_.index).to_frame('lo'), list(hw.values))
print('\n'.join(out))
