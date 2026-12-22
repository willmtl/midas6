"""Sharpe-3 push with every passing bull call variant (grid: IS, OOS, trimmed, excess > 0, n >= 20; 163 rows) as a
sleeve (f 10% of sleeve equity per trade) on a re-tuned Guarded Stack + Shells base: shell weight x QQQ 5d-vol guard.
Long-only max-Sharpe weights over base + sleeves are fit on IS (2020-23) only and scored on OOS 2024+; the full-sample fit
(hindsight, inflated by picking among 163 series) is printed as an upper bound. Sleeve size f only rescales a sleeve, so
the weight fit covers any f. Usage: QUOTE=15:50 python -m engine.experiments.bull_call.bull_call_tune"""
import os
from engine.experiments import auditor_scan as A
from engine.experiments.bull_call.bull_call_sleeve import *
from engine.experiments.bull_call.bull_call_all import TKS

df = pd.read_csv('engine/.cache/shell_shorts.csv', dtype={'filed': str}); clean = df[(df.entry_px >= 5) & df.short_5.notna()]
s = A.book(clean, 2015, fee=0.20)[0].pct_change().reindex(sess).fillna(0)
qr = q.pct_change().reindex(sess).fillna(0); vol5 = qr.rolling(5).std() * 252 ** .5
grid = pd.read_csv(f"{CACHE}/grid.csv"); big = grid[grid.n >= 20]
SEL = os.environ.get('SEL', 'pass')                 # pass: grid filter (uses OOS > 0); IS: top IS mean only; all: ungated rows, no selection
ok = {'pass': lambda: big[(big.IS > 0) & (big.OOS > 0) & (big.trim > 0) & (big.exc > 0)].nlargest(int(os.environ.get('TOP', 10 ** 6)), 't'),
      'IS': lambda: big[big.IS > 0].nlargest(int(os.environ.get('TOP', 10 ** 6)), 'IS'), 'all': lambda: big[big.gate == 'all']}[SEL]()
MS, GS = {tk: marks(bt.t[tk]) for tk in TKS}, {tk: gates(tk) for tk in TKS}
SL = pd.DataFrame({f"{r.tk} {r.pair} {r.dte}d {r.exit} | {r.gate}": sleeve_returns(
    r.tk, *map(float, r.pair.split('/')), int(r.dte), r.exit, r.gate, .1, MS[r.tk], GS[r.tk]) for r in ok.itertuples()})
IS = sess < pd.Timestamp('2024-01-01')
sh = lambda x: x.mean() / x.std() * 252 ** .5


def tangency(Y):
    """Long-only max-Sharpe weights: unconstrained tangency, dropping the most negative weight until none is left."""
    keep = list(range(Y.shape[1]))
    while True:
        w = np.linalg.solve(np.cov(Y[:, keep].T) + 1e-12 * np.eye(len(keep)), Y[:, keep].mean(0))
        if (w >= 0).all():
            out = np.zeros(Y.shape[1]); out[keep] = w / w.sum(); return out
        keep.pop(int(np.argmin(w)))


print(f"{TKS} {SEL} {len(SL.columns)} sleeves; sleeve Sharpe median {SL.apply(sh).median():.2f}, max {SL.apply(sh).max():.2f}")
for ws in (.3, .4, .5, .6)[:int(os.environ.get('NWS', 4))]:
    for th in (.35, .4, .5, 9)[:int(os.environ.get('NTH', 4))]:
        g = np.where((vol5 > th).shift(1).fillna(False), .5, 1.); b = (1 - ws) * g * base + ws * s
        Y = np.column_stack([b.values, SL.values])
        wi, wf = tangency(Y[IS]), tangency(Y)
        mi, mf = pd.Series(Y @ wi, sess), pd.Series(Y @ wf, sess)
        print(f"shells {ws:.0%} guard vol>{th:.0%}: base {sh(b):.2f} (IS {sh(b[IS]):.2f} OOS {sh(b[~IS]):.2f}) | IS-fit mix: IS {sh(mi[IS]):.2f} "
              f"OOS {sh(mi[~IS]):.2f}, base wt {wi[0]:.0%}, {(wi[1:] > 0).sum()} sleeves | hindsight full-fit {sh(mf):.2f} "
              f"(base wt {wf[0]:.0%}, {(wf[1:] > 0).sum()} sleeves) | {st(eq(mi))}", flush=True)
        for w in (.1, .2, .3):                              # no fitting: equal-weight portfolio of every sleeve
            m = (1 - w) * b + w * SL.mean(axis=1)
            print(f"  equal-weight sleeves w{w:.0%}: {sh(m):.2f} (IS {sh(m[IS]):.2f} OOS {sh(m[~IS]):.2f})", flush=True)
