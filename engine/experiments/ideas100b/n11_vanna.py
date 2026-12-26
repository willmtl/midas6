"""New idea 11 (engine/reports/new_ideas_2026-12-26.md): opex-week vanna drift with shares, 2026-12-26.
Monthly expiry = third Friday (Thursday if a holiday). In the expiry week hold QQQ shares from the first session's close
(normally Monday) to Wednesday's close, buy-only. Conditions known at that first session:
- put open interest heavy below spot: for the monthly expiry, put OI at strikes 85-100% of spot / call OI at strikes
  100-115% of spot (open_interest/QQQ, the row dated that session = prior-day OI), above its expanding median of past
  expiry weeks;
- implied volatility falling: 30-day ATM put IV (0.50-delta, expiry nearest 30 DTE, chain_1550 15:50) on the entry day
  below its level 5 sessions earlier.
Compared with all expiry weeks and with non-expiry weeks (same Monday-to-Wednesday window); per trade and per year;
then as a 100% / 20% shares sleeve inside the stack on those two days (h.sleeve)."""
import sys; sys.path.insert(0, 'engine/experiments/ideas100b')
from _lib import *
a = px('QQQ'); a.index = pd.to_datetime(a.index); a = a['2020':]
c, _ = close('QQQ')
sess = a.index
# ATM 30-day IV per day
ch = chain('QQQ', dmax=45, lo=.93, hi=1.07, rights='P')
ch = ch[(ch.dte >= 21) & (ch.dte <= 40) & ch.delta.notna()]
ch['k'] = (ch.dte - 30).abs() * 10 + (ch.delta.abs() - .5).abs()
ATM = ch.loc[ch.groupby('date').k.idxmin()].set_index('date').iv
# open interest
OI = pd.concat(pd.read_parquet(f) for f in [sorted(glob.glob(f'{C}open_interest/QQQ/{y}*.parquet'))[-1] for y in range(2020, 2027)])
OI['date'] = pd.to_datetime(OI.date).dt.normalize(); OI['expiration'] = pd.to_datetime(OI.expiration).dt.normalize()
OI['right'] = OI.right.astype(str).str[0].str.upper()
say(f'sessions {sess[0].date()} .. {sess[-1].date()}; ATM IV days {len(ATM)}; OI days {OI.date.nunique()}')

weeks = pd.Series(sess, sess).groupby(sess.to_period('W-FRI'))
rows = []
for wkp, ds in weeks:
    ds = list(ds)
    wed = [d for d in ds if d.weekday() <= 2]
    if len(wed) < 2: continue
    d0, d1 = wed[0], wed[-1]
    if d1.weekday() != 2: continue                      # need the Wednesday close
    fri = wkp.end_time.normalize()
    third = pd.Timestamp(fri.year, fri.month, 1); third = third + pd.Timedelta(days=(4 - third.weekday()) % 7 + 14)
    opex = fri == third
    r = dict(d=d0, opex=opex, ret=a[d1] / a[d0] - 1)
    # conditions
    iv0 = ATM.get(d0, np.nan); i5 = sess.get_loc(d0)
    ivp = ATM.get(sess[i5 - 5], np.nan) if i5 >= 5 else np.nan
    r['ivfall'] = iv0 < ivp if not (np.isnan(iv0) or np.isnan(ivp)) else np.nan
    o = OI[(OI.date == d0)]
    if opex and len(o):
        ex = o.expiration[(o.expiration >= fri - pd.Timedelta(days=1)) & (o.expiration <= fri)]
        if len(ex):
            o = o[o.expiration == ex.max()]; S = c.get(d0, np.nan)
            po = o[(o.right == 'P') & (o.strike >= .85 * S) & (o.strike < S)].open_interest.sum()
            co = o[(o.right == 'C') & (o.strike > S) & (o.strike <= 1.15 * S)].open_interest.sum()
            r['oir'] = po / co if co > 0 else np.nan
    rows.append(r)
X = pd.DataFrame(rows).set_index('d')
X['oimed'] = X.oir.where(X.opex).expanding().median().shift(1).ffill() if 'oir' in X else np.nan
X['heavy'] = X.oir > X.oimed
say(f'weeks with Mon-Wed window: {len(X)}; expiry weeks {X.opex.sum()}, with OI ratio {X.oir.notna().sum()}, '
    f'OI ratio (puts 85-100% / calls 100-115%) median {X.oir.median():.2f}')

def stats(nm, m):
    s = X.ret[m] * 1e4
    if not len(s): return
    say(f"  {nm:46s} n {len(s):3d} | med {s.median():6.1f} bp p10 {s.quantile(.1):7.1f} p90 {s.quantile(.9):6.1f} worst {s.min():7.1f} "
        f"| up {(s > 0).mean()*100:3.0f}% | IS med {s[:'2023'].median():6.1f} (n {len(s[:'2023'])}) OOS med {s['2024':].median():6.1f} (n {len(s['2024':])})")
say('== QQQ Monday close -> Wednesday close, bp')
stats('all weeks', X.ret.notna())
stats('non-expiry weeks', ~X.opex)
stats('expiry weeks', X.opex)
stats('expiry weeks, put OI heavy', X.opex & (X.heavy == True))
stats('expiry weeks, IV falling', X.opex & (X.ivfall == True))
stats('expiry weeks, put OI heavy AND IV falling (rule)', X.opex & (X.heavy == True) & (X.ivfall == True))
stats('expiry weeks, rule not met', X.opex & ~((X.heavy == True) & (X.ivfall == True)))
stats('non-expiry weeks, IV falling (control)', ~X.opex & (X.ivfall == True))
rule = X.opex & (X.heavy == True) & (X.ivfall == True)
yy = X[rule].ret.groupby(X[rule].index.year)
say('  rule by year: ' + ' '.join(f"{y}: n {len(g)} sum {g.sum()*100:5.2f}% med {g.median()*1e4:5.0f}" for y, g in yy))
yy = X[X.opex].ret.groupby(X[X.opex].index.year)
say('  all expiry weeks by year: ' + ' '.join(f"{y}: n {len(g)} sum {g.sum()*100:5.2f}%" for y, g in yy))
# weekly streams (0 when flat) for show(): rule vs all expiry weeks vs Mon-Wed every week
for nm, m in (('rule: expiry week, OI heavy, IV falling', rule), ('all expiry weeks', X.opex), ('every week Mon->Wed', X.ret.notna())):
    s = X.ret.where(m, 0.0).fillna(0); s.index = s.index + pd.to_timedelta((4 - s.index.weekday) % 7, 'D')
    show(nm, s)
# sleeve in the stack: daily QQQ returns on the held days (Tue, Wed after a Monday entry)
dr = a.pct_change()
act = pd.Series(0.0, sess)
for d0 in X[rule].index:
    i = sess.get_loc(d0); j = i + 1
    while j < len(sess) and sess[j].weekday() <= 2 and sess[j].isocalendar()[1] == d0.isocalendar()[1]:
        act[sess[j]] = 1.0; j += 1
base()
for w in (.5, .2):
    sleeve('shares sleeve, rule days', dr, act, w)
save('ideas100b_11_vanna', 'New idea 11: opex-week vanna drift with QQQ shares (2026-12-26)', 'VERDICT')
