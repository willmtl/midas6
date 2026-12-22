"""Three wheel add-ons from a pasted review. (1) 7d 0.20/0.05 bull put spread on held-no-call days, 1 per 100 shares,
marked daily at mid (path), hold / take50 / stop3 exits, plus 12 random-day subsamples. (2) On each wheel covered call,
buy the same-expiry call nearest 2% (3%) above its strike at the ask + 0.25 spread + $0.65, or sell calls on only 2/3
of the lots (= buy back 1/3 at the bid); booked at expiry, sized as if the shares are the whole equity. (3) +roll as one
combo at the signal close (roll_same) and only when the new 0.20-delta put has a lower strike and its bid beats the old
put's ask by more than 2 x $0.65 per share; blocked rolls keep the old put. Every row vs the final wheel E0."""
import numpy as np
import pandas as pd
from engine.backtest import pick
from engine.experiments.wheel import wheel, rules, earnings_block
from engine.experiments.wheel_gated_put_check import path, quote, bt, sess, t, S, SIT, E0, edge, fs, LOG
from engine.experiments.wheel_held_spread import log

row = lambda n, g: print(f"{n:34s} {fs(g)} edge {edge(g, 'all'):+6.2f} IS {edge(g, 'is'):+6.2f} OOS {edge(g, 'oos'):+6.2f}", flush=True)
row('final wheel', E0)
HN, H = SIT['held no call'], SIT['held no call'] | SIT['call open']
print('(1) bull put spread while holding shares')
for nm, m, k, lg in (('20/5 x1 held no call', HN, 1, (0.20, 0.05)), ('20/5 x1 all held', H, 1, (0.20, 0.05)),
                     ('10/2 x2 all held (ours)', H, 2, (0.10, 0.02))):
    for rl in (None, 'take50', 'stop3'):
        g, _ = path(m, k=k, legs=(('P', lg[0], -1), ('P', lg[1], 1)), fee=0.65, slip=0.25, roll=rl)
        row(f"{nm} {rl or 'hold'}", g)
w = []
for seed in range(12):
    sm = HN & pd.Series(np.random.default_rng(seed).random(len(HN)) > 0.10, sess)
    g, _ = path(sm, k=1, legs=(('P', 0.20, -1), ('P', 0.05, 1)), fee=0.65, slip=0.25)
    w.append((edge(g, 'all'), edge(g, 'is'), edge(g, 'oos')))
w = np.array(w)
print(f"20/5 x1 held no call, 12 subsamples: edge > 0 all {(w[:, 0] > 0).sum()} IS {(w[:, 1] > 0).sum()} OOS {(w[:, 2] > 0).sum()}, mean {w[:, 0].mean():+.2f}, worst {w[:, 0].min():+.2f}")

print('(2) upside buy-back on covered calls')
r0 = E0.pct_change().fillna(0)
calls = [l for l in log if l[1] == 'sold C']
for nm in ('long call +2%', 'long call +3%', 'overwrite 2/3'):
    pnl, n, paid = pd.Series(0.0, sess), 0, []
    for d, _, k, bid, x in calls:
        if pd.Timestamp(x) > sess[-1]:                # expiry past the data: not settled at the last close
            continue
        xs = sess[sess <= pd.Timestamp(x)][-1]
        if nm.startswith('long'):
            s = t.surface(d, 'C', bt.rate.get(d, 0)); s = s[s.expiration == x] if s is not None else None
            if s is None or s.empty:
                continue
            q = s.loc[(s.strike - k * (1.02 if '2' in nm else 1.03)).abs().idxmin()]
            ps = max(S[xs] - q.strike, 0) - (q.ask + 0.25 * (q.ask - q.bid)) - 0.0065
        else:
            ps = (max(S[xs] - k, 0) - bid) / 3
        pnl[xs] += ps / S[d] * E0[d]; n += 1; paid.append(ps)
    g = (E0.iloc[0] * (1 + r0 + pnl / E0.shift(1).fillna(E0.iloc[0])).cumprod()).dropna()   # sess has one day past the cached E0
    row(f"{nm} ({n} calls, mean ${np.mean(paid):+.2f}/sh)", g)

print('(3) roll only for an executable net credit')
base = dict(calls=rules(bt, 'QQQ')['down+intra'], pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=208_627, puts=~pd.Series(earnings_block(bt.sessions), sess))
row('roll as live (next session)', wheel(bt, 'QQQ', roll=True, **base)[0].reindex(sess).ffill())
row('roll combo same close', wheel(bt, 'QQQ', roll=True, roll_same=True, **base)[0].reindex(sess).ffill())
row('no roll', wheel(bt, 'QQQ', roll=False, **base)[0].reindex(sess).ffill())
blocked = set()
for it in range(15):
    e, lg = wheel(bt, 'QQQ', roll=pd.Series([d not in blocked for d in sess], sess), roll_same=True, **base)[:2]
    new, last, nr = set(), None, 0
    for l in lg:
        if l[1] == 'sold P':
            last = l
        elif l[1] == 'rolled' and last is not None:
            d, nr = l[0], nr + 1
            old = quote(d, 'P', last[2], last[4], lambda q: q.ask)
            q = pick(t.surface(d, 'P', bt.rate[d]), 0.20, 7, (0.10, 0.30), bt.cfg.costs)
            if q is None or not np.isfinite(old) or q.strike >= last[2] or q.bid - old <= 0.013:
                new.add(d)
    if not new:
        break
    blocked |= new
print(f"after {it + 1} passes: {nr} rolls kept, {len(blocked)} blocked")
row('roll combo, lower strike + net credit', e.reindex(sess).ffill())
