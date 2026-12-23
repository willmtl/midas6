"""3 down days, hold 5 (three_down.py) as an outside stream on the full mix (stack_gex_all.py's mix(): .7 core + .3 shells + ...),
added at 0.1 / 0.2 / 0.3, margin-charged like the other outside streams (extra = w * r - w * mr), 2026-12-23.
Also the stream's daily correlation with the mix and with the core stack, and the mix's top / bottom 1% days it lands on.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/deep_pullback_mix.py"""
MYDOC = __doc__  # stack_gex_all sets its own DOC from an exec'd docstring
s = open('engine/experiments/stack_gex_all.py').read()
exec(s[:s.index('out = [DOC')])
from engine import data
from engine.experiments.deep_pullback import daily
from engine.experiments.three_down import trades
out = [MYDOC.split('\n')[0], f"full mix: all {fmt(M0[P])}  IS {fmt(M0[IS])}  OOS {fmt(M0[OOS])}   (CAGR/Sharpe/DD)"]
for tk in ('SPY', 'QQQ', 'IWM'):
    b = data.bars(tk, '1999-01-01')
    r = daily(b, trades(b, True)).reindex(sess).fillna(0)
    on = (r != 0) & P
    out.append(f"{tk} 3-down SMA200: in trade {on[P].mean():.0%} of mix days, corr with mix {r[P].corr(M0[P]):+.2f} "
               f"(in-trade days {r[on].corr(M0[on]):+.2f}), with core {r[P].corr(sr[P]):+.2f}; mix top 1% days hit "
               f"{on[M0 >= M0[P].quantile(.99)].mean():.0%}, bottom 1% {on[M0 <= M0[P].quantile(.01)].mean():.0%}")
    for w in (.1, .2, .3):
        m = mix(extra=w * r - w * mr)
        out.append(f"  + {w:.1f}: all {fmt(m[P])}  IS {fmt(m[IS])}  OOS {fmt(m[OOS])}")
print('\n'.join(out))
open('engine/reports/three_down.txt', 'a').write('\n' + '\n'.join(out) + '\n')
