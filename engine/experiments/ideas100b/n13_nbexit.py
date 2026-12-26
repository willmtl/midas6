"""New idea 13 (engine/reports/new_ideas_2026-12-26.md): exit assigned wheel shares on the QQQ noise-band sell signal,
2026-12-26. Daily QQQ wheel on chain_1550 (15:50 quotes), 2020-01..2026-11 (1m bars end 2026-11):
- flat: sell the 0.20-delta put, expiry nearest 7 DTE (4-10), size = equity / strike (cash-secured), bid fill.
- put expires in the money: assigned at the strike (16:00 close). Holding shares: sell the 0.30-delta call ~7 DTE at the
  bid; called away at the strike when it expires in the money; then back to puts.
- base (covered-call exit): as above. Variant: while holding shares, on a day the noise-band rule (noise_band.py: sigma =
  14-session mean |close_m/open - 1|, LB = min(open, prev close) * (1 - sigma), checks at :00/:30 10:00-15:30) closes a
  check below LB, sell the shares at that check's 1m close (1 bp cost), buy the call back at the 15:50 ask, and sell a new
  put the next session. Also: shares sold at the 16:00 close instead, and a gated version (exit only if QQQ is below its
  50-day mean on the prior close).
Dividends paid on held shares (from adjusted vs unadjusted closes); idle cash earns nothing in both.
Tail per assignment episode: P&L from the put sale that got assigned to the share exit, in % of equity."""
import sys; sys.path.insert(0, 'engine/experiments/ideas100b')
from _lib import *
from engine.experiments.vwap_fade import bars1

# ---- noise-band down signal per day: price of the first check closing below LB
b = bars1('QQQ')
m = b.index.hour * 60 + b.index.minute - 570
dd = b.index.date
Cm = pd.DataFrame({'d': dd, 'm': m, 'c': b.close.values}).pivot(index='d', columns='m', values='c').ffill(axis=1)
O = b.open.groupby(dd).first().reindex(Cm.index)
Cm = Cm[Cm.columns[Cm.columns < 390]]
full = Cm.notna().all(axis=1) & (Cm.shape[1] == 390)
Cm, O = Cm[full], O[full]
pc = Cm[389].shift(1)
sig = (Cm.div(O, axis=0) - 1).abs().rolling(14).mean().shift(1)
LB = (1 - sig).mul(np.minimum(O, pc), axis=0)
chk = list(range(29, 360, 30))
below = Cm[chk].lt(LB[chk])
first = below.idxmax(axis=1).where(below.any(axis=1))
NB = {}
for day, k in first.dropna().items():
    if day in sig.index[15:] and not np.isnan(pc[day]) and abs(O[day] / pc[day] - 1) < .25:
        NB[pd.Timestamp(day)] = Cm.loc[day, k]
say(f'1m days {len(Cm)} ({Cm.index[0]} .. {Cm.index[-1]}); noise-band down-signal days {len(NB)}')

ch = chain('QQQ', dmax=45, lo=.85, hi=1.15, wd=[0, 1, 2, 3, 4], rights='PC')
ch = ch[ch.dte <= 12]
Q = byday(ch)
cl, _ = close('QQQ')
adj = px('QQQ'); adj.index = pd.to_datetime(adj.index)
DIV = (cl.shift(1) * adj / adj.shift(1) - cl).where(lambda x: x > cl * 1e-4, 0).fillna(0)
ma50 = adj.rolling(50).mean().shift(1); trend_dn = (adj.shift(1) < ma50)
last1m = pd.Timestamp(Cm.index[-1])
days = [d for d in cl.index if d in Q and d >= pd.Timestamp('2020-02-03') and d <= last1m]
say(f'chain days used {len(days)} ({days[0].date()} .. {days[-1].date()})')

def run(mode):
    """mode: None = covered-call exit only; 'sig' = sell at the signal check; 'close' = sell at 16:00 close; 'gate' = sig + downtrend."""
    cash, sh, opt = 1.0, 0.0, None           # opt = [ex, K, right, qty(<0)]
    eq, eps, ep, held = {}, [], None, 0
    for d in days:
        S = cl[d]; g = Q[d]
        cash += sh * DIV.get(d, 0)
        if opt and opt[0] <= d:               # expiry at 16:00 close
            ST = settle('QQQ', opt[0], opt[0]); ex, K, r, q = opt
            if r == 'P' and ST < K:            # assigned
                cash -= -q * K; sh = -q; ep = dict(start=ep['start'], eq0=ep['eq0'], n=0)
            elif r == 'C' and ST > K:          # called away
                cash += sh * K; sh = 0.0
                ep['end'] = d; ep['how'] = 'called'; ep['eq1'] = cash; eps.append(ep); ep = None
            elif r == 'P':
                ep = None
            opt = None
        if mode and sh > 0 and d in NB and (mode != 'gate' or trend_dn.get(d, False)):
            p = NB[d] if mode in ('sig', 'gate') else S
            cash += sh * p * (1 - 1e-4); sh = 0.0
            if opt:
                qq = quote(Q, d, opt[0], opt[1], opt[2])
                cash -= -opt[3] * (qq.ask if qq is not None else max(S - opt[1], 0)); opt = None
            ep['end'] = d; ep['how'] = 'noise-band'; ep['eq1'] = cash; eps.append(ep); ep = None
        elif opt is None:
            E = cash + sh * S
            if sh == 0:
                ex = nearest_exp(g, d, 7, 4, 10)
                x = by_delta(g, ex, 'P', .2, .01) if ex is not None else None
                if x is not None:
                    q = -E / x.name; cash += -q * x.bid; opt = [ex, x.name, 'P', q]; ep = dict(start=d, eq0=E)
            else:
                ex = nearest_exp(g, d, 7, 4, 10)
                x = by_delta(g, ex, 'C', .3, .01) if ex is not None else None
                if x is not None:
                    cash += sh * x.bid; opt = [ex, x.name, 'C', -sh]; ep['n'] += 1
        held += sh > 0
        v = cash + sh * S
        if opt:
            qq = quote(Q, d, opt[0], opt[1], opt[2])
            v += opt[3] * (qq.mid if qq is not None else (max(S - opt[1], 0) if opt[2] == 'C' else max(opt[1] - S, 0)))
        eq[d] = v
    if ep is not None and sh > 0:
        ep['end'] = days[-1]; ep['how'] = 'open'; ep['eq1'] = cash + sh * cl[days[-1]]; eps.append(ep)
    E = pd.Series(eq); wk = E.resample('W-FRI').last().pct_change().dropna()
    X = pd.DataFrame(eps)
    X['ret'] = X.eq1 / X.eq0 - 1; X['days'] = [(e - s).days for s, e in zip(X.start, X.end)]
    say(f'  [{mode}] sessions holding shares {held} of {len(days)}')
    return wk, X, E

def ep_line(nm, X):
    r = X.ret * 100
    say(f"    {nm:40s} episodes {len(X):3d} | ret % median {r.median():6.2f} p10 {r.quantile(.1):6.2f} worst {r.min():7.2f} sum {r.sum():7.2f}"
        f" | days median {X.days.median():4.0f} max {X.days.max():4.0f} | exits: " + ', '.join(f'{k} {v}' for k, v in X.how.value_counts().items()))

R = {}
for nm, mode in [('base: covered-call exit only', None), ('noise-band exit at the signal check', 'sig'),
                 ('noise-band exit at the 16:00 close', 'close'), ('noise-band exit, only in downtrend', 'gate')]:
    wk, X, E = run(mode); R[nm] = (wk, X, E)
    show(nm, wk); ep_line('assignment episodes', X)
    ep_line('  IS 2020-23', X[X.start < '2024']); ep_line('  OOS 2024+', X[X.start >= '2024'])
# paired: the same assignment episodes (matched by the assigned put's sale date)
Xb = R['base: covered-call exit only'][1].set_index('start')
for nm in list(R)[1:]:
    Xv = R[nm][1].set_index('start'); j = Xb.index.intersection(Xv.index)
    dlt = (Xv.ret[j] - Xb.ret[j]) * 100
    nbj = Xv.how[j] == 'noise-band'
    say(f"{nm}: paired episodes {len(j)} (noise-band exits {nbj.sum()}) | variant - base, % of equity: median {dlt.median():+.2f} "
        f"p10 {dlt.quantile(.1):+.2f} p90 {dlt.quantile(.9):+.2f} sum {dlt.sum():+.2f} | base worst 5 {sorted((Xb.ret[j]*100).round(2))[:5]} "
        f"-> variant same episodes {[round(Xv.ret[k]*100, 2) for k in (Xb.ret[j]).nsmallest(5).index]}")
    say(f"    weeks below -3%: base "
        f"{(R['base: covered-call exit only'][0] < -.03).sum()} variant {(R[nm][0] < -.03).sum()}")
save('ideas100b_13_nbexit', 'New idea 13: assigned-shares exit on the noise-band sell signal (2026-12-26)', 'VERDICT')
