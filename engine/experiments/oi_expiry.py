"""Big expiries move the market? For every weekly expiry E (last session of its week) on 37 optionable names, OI is read
at the close of the prior week's last session d (OCC count, known by d's close): share = OI expiring at E / all OI,
near = OI expiring at E with strike within +/-3% of spot / all OI, pcr = put / call OI expiring at E.
Signal = percentile of share (or near) vs the ticker's prior 52 expiries (no look-ahead): high >= 0.8, low <= 0.2.
Outcomes: pre = d -> E (expiry week), post = E -> 5 sessions later; |move| in units of 20d RV * sqrt(sessions), and the
signed log return in %. Splits inside a window are skipped. Columns all | IS <= 2023 | OOS 2024+.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/oi_expiry.py"""
import os
import numpy as np, pandas as pd
from engine import data


def cached(kind, tk):
    """Every cached year of open_interest, read from disk (copied from pinning.py, which runs on import)."""
    out = []
    for y in range(2020, 2027):
        fs = sorted((data.ROOT / kind / tk).glob(f"{y}_*.parquet")) or sorted((data.ROOT / kind / tk).glob(f"{y}.parquet"))
        if fs:
            out.append(pd.read_parquet(fs[-1]))
    df = pd.concat(out, ignore_index=True)
    return df.astype({"date": "datetime64[ns]", "expiration": "datetime64[ns]", "strike": float})


def stats(x):
    x = pd.Series(x, dtype=float).dropna()
    return f"{len(x):5d} {x.mean():+.3f} t {x.mean() / x.std() * np.sqrt(len(x)):+.1f} win {(x > 0).mean() * 100:3.0f}%"

IDX = ('SPY', 'QQQ', 'IWM')
TICKERS = sorted(p.name for p in (data.ROOT / 'open_interest').iterdir())

rows = []
for tk in TICKERS:
    oi = cached('open_interest', tk)
    S = data.bars(tk)['close']
    sp = data.splits(tk); splits = pd.to_datetime(sp['execution_date']) if len(sp) else pd.Series([], dtype='datetime64[ns]')
    lr = np.log(data.bars(tk)['adj_close']).diff()   # adjusted: a split in the 20-day window would inflate rv
    rv = lr.rolling(20).std()
    sess = S.index
    week = pd.Series(sess, index=sess).dt.to_period('W')
    last = sess[~week.duplicated(keep='last').values]  # last session of each week
    tot = oi.groupby('date').open_interest.sum()
    byd = dict(tuple(oi[oi.expiration.isin(last)].groupby('date')))
    for i in range(1, len(last)):
        d, E = last[i - 1], last[i]
        j = sess.get_loc(E)
        if d not in byd or d not in tot.index or j + 5 >= len(sess):
            continue
        F = sess[j + 5]
        if ((splits > d) & (splits <= F)).any():
            continue
        g = byd[d]; g = g[g.expiration == E]
        if g.empty:
            continue
        s0 = S[d]
        near = g[(g.strike / s0 - 1).abs() <= 0.03].open_interest.sum()
        c, p = g[g.right == 'C'].open_interest.sum(), g[g.right == 'P'].open_interest.sum()
        n_pre = j - sess.get_loc(d)
        pre, post = np.log(S[E] / s0), np.log(S[F] / S[E])
        rows.append(dict(tk=tk, E=E, idx=tk in IDX, monthly=15 <= E.day <= 21, share=g.open_interest.sum() / tot[d],
                         near=near / tot[d], pcr=p / max(c, 1), pre=pre * 100, post=post * 100,
                         apre=abs(pre) / (rv[d] * np.sqrt(n_pre)), apost=abs(post) / (rv[E] * np.sqrt(5))))

r = pd.DataFrame(rows).sort_values(['tk', 'E'])
for col in ('share', 'near', 'pcr'):
    r[f'{col}_p'] = r.groupby('tk')[col].transform(
        lambda x: x.rolling(53, min_periods=27).apply(lambda w: (w[:-1] < w[-1]).mean(), raw=True))
r['oos'] = r.E.dt.year >= 2024
_dst = data.ROOT / 'oi_expiry.csv'
_tmp = str(_dst) + ".tmp"
r.to_csv(_tmp, index=False)
os.replace(_tmp, _dst)


def diff(a, b):
    """high - low mean with Welch t."""
    a, b = a.dropna(), b.dropna()
    if len(a) < 5 or len(b) < 5:
        return '   n/a'
    se = np.sqrt(a.var() / len(a) + b.var() / len(b))
    return f'{a.mean() - b.mean():+.3f} t {(a.mean() - b.mean()) / se:+.1f} (n {len(a)}/{len(b)})'


print(f'{len(r)} expiries, {r.tk.nunique()} tickers, {r.E.min():%Y-%m} .. {r.E.max():%Y-%m}')
for sig in ('share_p', 'near_p', 'pcr_p'):
    for label, m in (('index', r.idx), ('single+sector', ~r.idx), ('index monthly', r.idx & r.monthly),
                     ('single monthly', ~r.idx & r.monthly)):
        print(f'\n== {sig} high (>=0.8) - low (<=0.2), {label}')
        for out in ('apre', 'apost', 'pre', 'post'):
            cells = []
            for part in (m, m & ~r.oos, m & r.oos):
                s = r[part]
                cells.append(diff(s[s[sig] >= 0.8][out], s[s[sig] <= 0.2][out]))
            print(f'  {out:6s} all {cells[0]} | IS {cells[1]} | OOS {cells[2]}')

# Calendar control: the monthly (3rd-Friday) week is the big-OI week, and OPEX week down / week after up is known
# (opex_week.py). Rank share within monthly and within non-monthly expiries separately, and remove the date's
# cross-sectional mean (date fixed effect), so the test asks: more OI than usual for this ticker on this kind of week.
r['share_q'] = r.groupby(['tk', 'monthly']).share.transform(
    lambda x: x.rolling(25, min_periods=13).apply(lambda w: (w[:-1] < w[-1]).mean(), raw=True))
for out in ('pre', 'post'):
    r[out + '_x'] = r[out] - r.groupby('E')[out].transform('mean')
for mon in (True, False):
    for label, m in (('index', r.idx), ('single+sector', ~r.idx)):
        m = m & (r.monthly == mon)
        print(f'\n== share_q (ranked within {"monthly" if mon else "non-monthly"}) high - low, {label}')
        for out in ('pre', 'post', 'pre_x', 'post_x', 'apre', 'apost'):
            cells = []
            for part in (m, m & ~r.oos, m & r.oos):
                s = r[part]
                cells.append(diff(s[s.share_q >= 0.8][out], s[s.share_q <= 0.2][out]))
            print(f'  {out:6s} all {cells[0]} | IS {cells[1]} | OOS {cells[2]}')
# Date-clustered market timing: per expiry date, mean signed move of all names vs mean share_p across names
dts = r.groupby('E').agg(sp=('share_p', 'mean'), mq=('share_q', 'mean'), pre=('pre', 'mean'), post=('post', 'mean'),
                         monthly=('monthly', 'first'), oos=('oos', 'first')).dropna()
for sig in ('sp', 'mq'):
    hi, lo = dts[sig] >= dts[sig].quantile(0.8), dts[sig] <= dts[sig].quantile(0.2)
    for out in ('pre', 'post'):
        cells = [diff(dts[hi & k][out], dts[lo & k][out]) for k in (dts.oos | True, ~dts.oos, dts.oos)]
        print(f'dates {sig} {out}: all {cells[0]} | IS {cells[1]} | OOS {cells[2]}')
print('dates monthly - other pre:', diff(dts[dts.monthly].pre, dts[~dts.monthly].pre), 'post:', diff(dts[dts.monthly].post, dts[~dts.monthly].post))
print('\nbaseline |move| / sigma:', 'pre', stats(r.apre), '| post', stats(r.apost))
