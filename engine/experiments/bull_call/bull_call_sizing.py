"""Bull call sleeve sizing (goal "use bull call to make a sharpe of 3", 2026-12-24). Every earlier test held the option sleeve at the
shares' IS risk and blended it at w10%; here the sleeve size is a free knob: blend = base + m x sleeve (m 0.5-4 x the shares' IS risk
at w10%), m picked on IS blend Sharpe, OOS read once. Same grid for shares (a fair bar: shares get the same knob), and a 50/50 mix of
shares and the spread. Sleeves: the best delta spreads (30d long d0.85 short d0.2 to expiry; 30d long d0.7 short d0.2 take profit 50%).
Cached chains only (no fetch). Usage: QUOTE=15:50 TK=QQQ THREADS=1 python -u -m engine.experiments.bull_call.bull_call_sizing"""
import pandas as pd
from engine.experiments.bull_call.bull_call_swing2 import T, run, b, IS, sh, sess
from engine.experiments.bull_call.bull_call_ivr import shares, book

isx = sess < pd.Timestamp('2024-01-01')
V = {'30d long d0.85 short d0.2 expiry': (30, .85, .2, 'expiry', True), '30d long d0.7 short d0.2 tp50': (30, .7, .2, 'tp50', True)}
res = run(T, V)
Psh = book({i: shares(r) for i, r in zip(T.index, T.itertuples())}, list(T.index))[1]
sd = Psh[isx].std()
S = {'shares': Psh} | {k: P * sd / P[isx].std() for k, (_, P) in res.items()}
S |= {f'50/50 shares + {k}': (Psh + S[k]) / 2 * sd / ((Psh + S[k]) / 2)[isx].std() for k in V}
rows = []
for k, P in S.items():
    for m in (.5, 1, 1.5, 2, 3, 4):
        x = .9 * b + .1 * m * P   # base keeps its 90%; the sleeve's size scales
        rows.append((k, m, sh(x), sh(x[IS]), sh(x[~IS])))
R = pd.DataFrame(rows, columns=['sleeve', 'm', 'blend', 'b_IS', 'b_OOS'])
print(f"base alone {sh(b):.2f} (IS {sh(b[IS]):.2f} OOS {sh(b[~IS]):.2f})")
print(R.round(3).to_string(index=False))
print("\npicked m on IS per sleeve:"); print(R.loc[R.groupby('sleeve').b_IS.idxmax()].round(3).to_string(index=False))
