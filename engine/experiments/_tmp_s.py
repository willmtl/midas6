import sys; sys.path.insert(0,'engine/experiments/ideas100'); from puts import *
Q = cycles('QQQ'); D = sorted(Q.date.unique()); b20 = pick(Q)
oi = pd.concat(pd.read_parquet(f) for f in sorted(glob.glob(f'{C}open_interest/QQQ/20*.parquet')))
oi = oi[oi.right == 'P']; oi['date'] = pd.to_datetime(oi.date); oi['expiration'] = pd.to_datetime(oi.expiration)
Q1 = Q.merge(oi[['date', 'expiration', 'strike', 'open_interest']], on=['date', 'expiration', 'strike'], how='left')
w = Q1[(Q1.delta.abs() >= .15) & (Q1.delta.abs() <= .25)].dropna(subset=['open_interest'])
wall = w.loc[w.groupby('date').open_interest.idxmax()][['date', 'strike']]
bl = Q1.merge(wall, on='date', suffixes=('', '_w')); bl = bl[bl.strike < bl.strike_w]
bl = bl.loc[bl.groupby('date').strike.idxmax()].set_index('date')
print('median |delta| below-wall', bl.delta.abs().median(), 'wall', w.loc[w.groupby('date').open_interest.idxmax()].delta.abs().median())
print('OI date coverage', oi.date.min(), oi.date.max(), 'weeks with wall', len(wall))
wk('just below wall', bl)
for d in (.14,.15,.16,.17,.18,.20): wk(f'fixed {d}', pick(Q, d))
# random-strike placebo: pick a random strike within 0.15-0.25 then one below
rng=np.random.default_rng(0); sh=[]
w2 = Q[(Q.delta.abs() >= .15) & (Q.delta.abs() <= .25)]
for i in range(200):
    rp = w2.groupby('date').sample(1, random_state=i)[['date','strike']]
    b = Q.merge(rp, on='date', suffixes=('', '_w')); b = b[b.strike < b.strike_w]; b = b.loc[b.groupby('date').strike.idxmax()]
    sh.append(b.ret.mean()/b.ret.std()*52**.5)
print('placebo random-wall Sharpe pct: 50%', np.percentile(sh,50).round(2), '90%', np.percentile(sh,90).round(2), '99%', np.percentile(sh,99).round(2))
for t,s in (('SMH','chain_eod'),): wk('SMH fixed', pick(cycles(t,s)))
