"""bull_put_reddit robustness: every entry day (overlapping trades, not one back-to-back path) per pair/DTE/exit, share of
trades losing >= 50% of max risk, and back-to-back paths started on each of the first 30 sessions (all-in on risk, so one
-100% trade ends a path). Reads bull_put_reddit's pickles. Usage: python -m engine.experiments.bull_call.bull_put_paths"""
import pickle, numpy as np, pandas as pd
C = 'engine/live/state/bull_call_cache1550'
for tk in ('QQQ', 'SPY'):
    for p in ('0.1-0.05', '0.1-0.03', '0.16-0.08', '0.2-0.1'):
        for dte in (30, 45):
            tr = pickle.load(open(f"{C}/put {tk} {p} {dte}.pkl", 'rb'))
            for ex in ('hold', 'tp50', 'tp50+21dte'):
                d = pd.Series({k: v[ex][1] for k, v in tr.items()}); x = pd.Series({k: v[ex][0] for k, v in tr.items()})
                seq = []                                   # back-to-back paths from each of the first 30 start days
                for s in range(30):
                    busy, r = None, []
                    for k in d.index[s:]:
                        if busy is None or k > busy: r.append(d[k]); busy = x[k]
                    seq.append(np.prod(1 + np.array(r)) ** (252 / max(1, (d.index[-1] - d.index[s]).days * 252 / 365)) - 1)
                print(f"{tk} {p:9s} {dte} {ex:11s} all-days n{len(d)} mean {d.mean():+.3f} win {(d>0).mean():.2f} <=-50% {(d<=-.5).mean():.3f} "
                      f"worst {d.min():+.2f} IS {d[d.index<'2024'].mean():+.3f} OOS {d[d.index>='2024'].mean():+.3f} | 30 start-offset paths CAGR(on risk) "
                      f"min {min(seq):+.1%} med {np.median(seq):+.1%} max {max(seq):+.1%}")
