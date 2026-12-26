"""Shared bull-call-family simulator for new ideas 7, 8, 9 (engine/reports/new_ideas_2026-12-26.md), 2026-12-26.
Daily loop over QQQ chain_1550 days (15:50 calls), one position at a time, Book fills (buy ask / sell bid), expiry at
intrinsic on the 16:00 close, marked at the mid; equity sampled on the last session of each week.
Trend gate: QQQ adjusted close above its 50-day mean at the previous close (no look-ahead).
Base bull call: on a Friday with the gate on and no position, buy the 0.50-delta call and sell the 0.25-delta call in the
expiry nearest 30 DTE (21-40), debit = 5% of equity; held to expiry."""
from _lib import *
QC = byday(chain('QQQ', dmax=50, lo=.85, hi=1.25, rights='C'))
DAYS = sorted(QC)
_a = px('QQQ'); _a.index = pd.to_datetime(_a.index)
GATE = (_a > _a.rolling(50).mean()).shift(1).fillna(False)

def gate_on(d): return bool(GATE.asof(d))

def open_spread(B, d, e, dl, ds, budget):
    g = QC[d]; L = by_delta(g, e, 'C', dl, .01); Sx = by_delta(g, e, 'C', ds, .01)
    if L is None or Sx is None or Sx.name <= L.name: return None
    deb = L.ask - Sx.bid
    if deb <= 0: return None
    q = budget / deb
    B.trade(d, e, L.name, 'C', q, L); B.trade(d, e, Sx.name, 'C', -q, Sx)
    return dict(e=e, KL=L.name, KS=Sx.name, q=q, deb=deb)

def run(entry, daily=None, gated=True):
    """entry(B, d, eq) -> position dict or None (called on Fridays with no position and the gate on);
    daily(B, d, pos) -> pos (optional management on every chain day)."""
    B = Book('QQQ', QC, 1.0); eq = {}; pos = None; n = 0
    for d in DAYS:
        B.expire(d)
        if pos is not None and pos['e'] <= d and not B.legs: pos = None
        if pos is not None and daily is not None: pos = daily(B, d, pos)
        if pos is None and d.weekday() == 4 and (gate_on(d) or not gated):
            pos = entry(B, d, B.mark(d))
            if pos is not None: n += 1
        eq[d] = B.mark(d)
    e = pd.Series(eq)
    w = e.groupby(e.index.to_period('W-FRI')).last(); w.index = w.index.to_timestamp(how='end').normalize()
    return w.pct_change().dropna(), n, B.miss

def bull(dl=.50, ds=.25, frac=.05):
    def f(B, d, eq):
        e = nearest_exp(QC[d], d, 30, 21, 40)
        return None if e is None else open_spread(B, d, e, dl, ds, frac * eq)
    return f

def gapups(wk, nm):
    """weeks QQQ rose >3%: strategy weekly return median and sum."""
    c, _ = close('QQQ'); qw = c.reindex(c.index.union(wk.index)).ffill().reindex(wk.index).pct_change()
    m = qw > .03; u = qw < -.03
    say(f'  {nm:40s} QQQ up >3% weeks n {m.sum()}: median {wk[m].median()*100:5.2f}% sum {wk[m].sum()*100:6.1f}% | '
        f'QQQ down >3% weeks n {u.sum()}: median {wk[u].median()*100:5.2f}% sum {wk[u].sum()*100:6.1f}%')
