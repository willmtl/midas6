# Sharpe 3 on 2024+: (1) guard the stack on stress days known at the prior close; (2) per-trade split of the shell shorts.
# shortcut: guard cuts stack weight at close with no option exit cost; real cost would lower these numbers.
src = open('engine/experiments/swing_wheel/stack_sleeve_shells.py').read()
exec(src[:src.index('eq = lambda')])
eq = lambda r: CAP * (1 + r).cumprod()
s = A.book(clean, 2015, fee=0.20)[0].pct_change().reindex(sess).fillna(0)
qr = q.pct_change().reindex(sess).fillna(0); vol5 = qr.rolling(5).std() * 252 ** .5
for lbl, bad in (('none', qr < -9), ('QQQ day<-2%', qr < -.02), ('QQQ day<-3%', qr < -.03), ('QQQ 5d vol>35%', vol5 > .35),
                 ('QQQ 5d vol>50%', vol5 > .5), ('QQQ 5d<-5%', q.pct_change(5).reindex(sess) < -.05)):
    for cut in (.5, 0.):
        for w in (.3, .4):
            g = np.where(bad.shift(1).fillna(False), cut, 1.); x = (1 - w) * g * b + w * s
            print(f"{lbl:16s} cut->{cut:.1f} shells {w:.0%} days {int(bad.sum()):4d} {st(eq(x))}")
c = clean.assign(y=clean.filed.str[:4], r=clean.excess_126.fillna(clean.excess_63))
print('shells per trade (excess_126 is already short-side P&L vs SPY, 126d, 63d if short):', len(c), 'mean', round(c.r.mean(), 3), 'median', round(c.r.median(), 3))
print(c.groupby('y').r.describe()[['count', 'mean', '50%', 'min', 'max']].round(3).to_string())
top = c.r.sort_values(ascending=False); print('share of total from top 10 / 20 trades', round(top[:10].sum() / c.r.sum(), 2), round(top[:20].sum() / c.r.sum(), 2))
print('spac split', c.groupby('spac').r.agg(['count', 'mean', 'median']).round(3).to_string())
# robustness: neighbour vol thresholds, 40% shells, cut to 50%, with a cost of 0.2% of the moved stack weight per switch
for th in (.25, .30, .35, .40, .45):
    for c in (0., .002):
        g = pd.Series(np.where((vol5 > th).shift(1).fillna(False), .5, 1.), sess); x = .6 * g * b + .4 * s - .6 * c * g.diff().abs().fillna(0)
        print(f"ROB vol>{th:.0%} cost {c:.1%} switches {int(g.diff().fillna(0).ne(0).sum())} {st(eq(x))}")
