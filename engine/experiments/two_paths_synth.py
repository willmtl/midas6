"""List 12 #100 deep dive: same QQQ end price, different path. Follows engine/reports/two_paths_qqq.md (3-11 windows per group).
Part 1, synthetic: stack_synth_bear.stack() replayed on engineered QQQ paths, 20 warm-up sessions (+0.05%/day), a 30-session
window ending -8%, then 30 sessions at +0.05%/day. Paths: slow (straight line to -8%), V-12 / V-20 / V-30 (straight drop to
the low by session 8, straight rebound to -8%), late (flat 22 sessions, then the whole -8% in the last 8). Brownian-bridge
noise (1.2%/day, pinned at the window ends), 200 seeds per path. Two vol regimes: flat 30%, and 30% + 1.0 x drawdown from
the peak (VXN-like spike). Each leg's share = stack minus stack without that leg, same path.
Part 2, real: live stack equity (stack_iter_check "A+3D take 4x, wait", 2020-03+) on every rolling 30-session window where
QQQ ends -2..-10%, bucketed by path depth (low under the end, as % of start); slope of stack return on depth with QQQ's end
return held fixed, fitted on non-overlapping windows for each of the 30 start offsets (range shown, not one pooled t-stat).
shortcut: synthetic stack has no swing sleeve, flat vol across strikes (no skew); real windows overlap heavily (few episodes).
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/two_paths_synth.py"""
import os
import numpy as np
import pandas as pd
import engine.experiments.stack_synth_bear as sb
from engine.experiments.wheel_synth_crash import S as QQQ        # real QQQ; synth() swaps sb.S for its paths

W, PRE, POST, END = 30, 20, 30, -0.08
idx = pd.bdate_range('2021-01-04', periods=PRE + W + POST + 1)


def shape(kind):                                                 # log-price path over the window, 0 at start, END at W
    t = np.arange(W + 1); e = np.log(1 + END)
    if kind == 'slow': return e * t / W
    if kind == 'late': return np.where(t < 22, 0, e * (t - 22) / 8)
    lo = np.log(1 + float(kind[2:]) / -100)
    return np.where(t <= 8, lo * t / 8, lo + (e - lo) * (t - 8) / (W - 8))


def path(kind, seed):
    g = np.random.default_rng(seed); z = np.cumsum(g.normal(0, 0.012, W + 1)); z -= z[0]
    win = shape(kind) + z - np.arange(W + 1) / W * z[-1]         # bridge: noise pinned to 0 at both window ends
    pre = 0.0005 * np.arange(-PRE, 0); post = win[-1] + 0.0005 * np.arange(1, POST + 1)
    return pd.Series(100 * np.exp(np.r_[pre, win, post]), idx)


def run(kind, seed, vol):
    s = path(kind, seed); dd = 1 - s / s.cummax()
    sb.S, sb.iv, sb.r = s, pd.Series(0.30, idx) + (dd if vol == 'spike' else 0), pd.Series(0.04, idx)
    e = {lg: sb.stack(1.0, idx[0], legs=lg) for lg in ('A3DH', '3DH', 'AH', 'A3D', '')}
    a, b, c = idx[PRE], idx[PRE + W], idx[-1]
    ret = lambda x, u, v: x[v] / x[u] - 1
    full = e['A3DH']; w = full[a:b]
    return dict(win=ret(full, a, b), dd=(w / w.cummax() - 1).min(), nxt=ret(full, b, c), wheel=ret(e[''], a, b),
                A=ret(full, a, b) - ret(e['3DH'], a, b), D=ret(full, a, b) - ret(e['AH'], a, b), H=ret(full, a, b) - ret(e['A3D'], a, b))


def synth():
    out = ["| vol | path | stack window median (p10 / worst) | in-window DD median (p10) | next 30 median | wheel alone median | A leg | double calendar | H leg |",
           "|---" * 9 + "|"]
    for vol in ('flat', 'spike'):
        for kind in ('slow', 'late', 'V-12', 'V-20', 'V-30'):
            R = pd.DataFrame([run(kind, sd, vol) for sd in range(200)]) * 100
            out.append(f"| {vol} | {kind} | {R.win.median():+.1f} ({R.win.quantile(.1):+.1f} / {R.win.min():+.1f}) | {R.dd.median():+.1f} ({R.dd.quantile(.1):+.1f}) | "
                       f"{R.nxt.median():+.1f} | {R.wheel.median():+.1f} | {R.A.median():+.1f} | {R.D.median():+.1f} | {R.H.median():+.1f} |")
            print(out[-1], flush=True)
    return out


def real():
    E = pd.read_csv('engine/.cache/stack_wf/stack_iter_check.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait']
    q = QQQ.reindex(E.index).ffill()
    rows = []
    for i in range(len(E) - 2 * W):
        qs = q.iloc[i:i + W + 1]; es = E.iloc[i:i + W + 1]
        end = qs.iloc[-1] / qs.iloc[0] - 1
        if -0.10 <= end <= -0.02:
            rows.append(dict(i=i, start=E.index[i], qqq=end, depth=(qs.iloc[-1] - qs.min()) / qs.iloc[0], stk=es.iloc[-1] / es.iloc[0] - 1,
                             dd=(es / es.cummax() - 1).min(), nxt=E.iloc[i + 2 * W] / E.iloc[i + W] - 1))
    R = pd.DataFrame(rows)
    out = ["| period | depth bucket | windows (episodes) | QQQ end median | stack window median (p10) | in-window DD median | next 30 median (p10) |", "|---" * 7 + "|"]
    for lab, P in (('IS 2020-23', R[R.start < '2024']), ('OOS 2024+', R[R.start >= '2024'])):
        for b, g in P.groupby(pd.cut(P.depth, [-1, .015, .04, .07, 1], labels=['<1.5%', '1.5-4%', '4-7%', '>7%']), observed=True):
            ep = (g.i.diff() > W).sum() + 1                       # runs of overlapping windows = distinct episodes
            out.append(f"| {lab} | {b} | {len(g)} ({ep}) | {100 * g.qqq.median():+.1f} | {100 * g.stk.median():+.1f} ({100 * g.stk.quantile(.1):+.1f}) | "
                       f"{100 * g.dd.median():+.1f} | {100 * g.nxt.median():+.1f} ({100 * g.nxt.quantile(.1):+.1f}) |")
        sl = []
        for off in range(W):                                     # non-overlapping windows per start offset
            g = P[(P.i % W) == off]
            if len(g) > 3:                                       # 3 coefficients need 4+ windows
                X = np.c_[np.ones(len(g)), g.qqq, g.depth]
                sl.append(np.linalg.lstsq(X, g.stk, rcond=None)[0][2])
        if sl: out.append(f"  {lab}: stack return per 1 pt of depth (QQQ end fixed), over {len(sl)} offsets: median {np.median(sl):+.2f}, range {min(sl):+.2f}..{max(sl):+.2f}")
        print("\n".join(out[-6:]), flush=True)
    return out


if __name__ == '__main__':
    out = ["Part 1, synthetic (window ends -8% in every path; % of equity)"] + synth() + ["", "Part 2, real stack 2020-03+"] + real()
    _tmp = 'engine/reports/two_paths_deep.md.tmp'
    open(_tmp, 'w').write(__doc__ + "\n```\n" + "\n".join(out) + "\n```\n")
    os.replace(_tmp, 'engine/reports/two_paths_deep.md')
