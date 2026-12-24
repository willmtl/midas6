# T+2 vs T+1 stock settlement in a cash account, replayed on the live QQQ wheel (15:50 chains, the _cmp_1550_wheel.py
# call). Shares called away at expiry d: the sale proceeds settle d+2 sessions under T+2 (before 2024-05-28), d+1 under
# T+1, and a cash-secured put needs settled cash. The wheel sells the next put on the session after a call-away, so
# under T+2 that sale waits one session. For each call-away followed by a put sale on d+1: the put actually sold
# (strike/spot, days to expiry) vs the same moneyness and tenor sold one session later at the 15:50 bid; both held to
# expiry on the close. Assignments (buying shares) and option trades (T+1 since 2021) never block an entry.
# Output: stdout (saved as engine/reports/t1_settlement.txt)
import dataclasses, glob, os, numpy as np, pandas as pd, engine.data as D
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, earnings_block
_c = D.chain_eod
def ce(tk, year, max_dte=60):
    os.environ["QUOTE"] = "15:50" if tk == "QQQ" else ""
    try: return _c(tk, year, max_dte)
    finally: os.environ.pop("QUOTE")
D.chain_eod = ce
bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
eq, log = wheel(bt, "QQQ", calls=rules(bt, "QQQ")["down+intra"], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=422_594, puts=~earnings_block(bt.sessions))
sess = pd.DatetimeIndex(bt.sessions)
S = D.bars("QQQ")["close"]
sold = [(pd.Timestamp(r[0]), r) for r in log if str(r[1]).startswith("sold P")]
away = [pd.Timestamp(r[0]) for r in log if r[1] == "called away"]
Q = {}
def chain(d):
    if d.year not in Q:
        fs = sorted(f for f in glob.glob(f'engine/.cache/chain_1550/QQQ/{d.year}*.parquet') if 'dte' not in f)
        x = pd.read_parquet(fs[-1])
        Q[d.year] = x[x.right == 'P'].assign(date=lambda z: pd.to_datetime(z.date), expiration=lambda z: pd.to_datetime(z.expiration))
    q = Q[d.year]
    return q[(q.date == d) & (q.bid > 0)]
rows = []
for d in away:
    i = sess.get_loc(d)
    if i + 2 >= len(sess):
        continue
    d1, d2 = sess[i + 1], sess[i + 2]
    s = [r for t, r in sold if t == d1]
    if not s:
        rows.append(dict(d=d, next_sale=next((t for t, _ in sold if t > d), None), blocked=False)); continue
    r = s[0]
    q1 = chain(d1)
    k, prem = float(r[2]), float(r[3])
    m = q1[q1.strike == k]
    e1 = m.expiration.iloc[0] if len(m) else q1[(q1.expiration - d1).dt.days.between(5, 9)].expiration.min()
    q2 = chain(d2)
    tgt = d2 + (e1 - d1)
    e2 = q2.expiration.iloc[(q2.expiration - tgt).abs().argmin()]
    a = q2[q2.expiration == e2]
    k2 = a.strike.iloc[(a.strike - S[d2] * k / S[d1]).abs().argmin()]
    b2 = a[a.strike == k2].bid.iloc[0]
    x1, x2 = S[S.index <= e1].iloc[-1], S[S.index <= e2].iloc[-1]
    rows.append(dict(d=d, next_sale=d1, blocked=True, k=k, prem=prem, pnl1=(prem - max(k - x1, 0)) / k * 100,
                     pnl2=(b2 - max(k2 - x2, 0)) / k2 * 100, prem1=prem / k * 100, prem2=b2 / k2 * 100))
R = pd.DataFrame(rows)
B = R[R.blocked].copy()
B['gain'] = B.pnl1 - B.pnl2        # what selling a session earlier (T+1) is worth, % of strike
yrs = (sess[-1] - sess[0]).days / 365.25
out = [f'wheel 2020-03..{sess[-1]:%Y-%m}: called away {len(R)} times ({len(R)/yrs:.1f}/yr), next put sold the next session '
       f'{len(B)} ({len(B)/yrs:.1f}/yr) = entries T+1 makes possible a session earlier; others waited for a signal anyway']
for lab, m in (('IS <2024', B.d < '2024-01-01'), ('OOS 2024+', B.d >= '2024-01-01'), ('ALL', B.d.notna())):
    t = B[m]
    out.append(f'{lab}: n {len(t)} | one session earlier: premium {t.prem1.median():.3f}% vs {t.prem2.median():.3f}% of strike | '
               f'P&L gain median {t.gain.median():+.3f}% win {(t.gain > 0).mean()*100:.0f}% p10 {t.gain.quantile(.1):+.3f}% '
               f'p90 {t.gain.quantile(.9):+.3f}% sum {t.gain.sum():+.2f}% of strike')
out.append('largest gaps: ' + ', '.join(f'{r.d:%Y-%m-%d} {r.gain:+.2f}%' for r in B.reindex(B.gain.abs().nlargest(5).index).itertuples()))
x = B.drop(B.gain.abs().nlargest(3).index)
out.append(f'without the 3 largest |gaps|: sum {x.gain.sum():+.2f}% of strike, median {x.gain.median():+.3f}%')
print('\n'.join(out))
