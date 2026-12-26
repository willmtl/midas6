"""Global idea 403 (engine/reports/new_ideas_2026-12-27.md), 2026-12-27: shares-leg pullback swing trades (4% up day 2nd-dip rules,
entry after a 3% pullback within 10 sessions at the next open, +20% / 21 sessions) also on names added to the Nasdaq-100 in the past
12 months (not removed since), merged into the shares leg under its 20-slot cap. Membership: Wikipedia 'Historical components of the
Nasdaq-100' wikitext (engine/.cache/ndx_hist/, fetched by n403_fetch_ndx.py). Bars: split-adjusted cached daily bars (the live leg
uses dividend-adjusted core candles; trade returns differ by the dividend, < 0.1% over 21 sessions).
Usage: deck-stack exec backend -- timeout 3000 env PYTHONPATH=/app python -W ignore engine/experiments/ideas100d/n403_ndx.py"""
import os, sys, glob, re
exec(open('engine/experiments/ideas100d/dh.py').read())
sys.path.insert(0, 'backend')
from swing_scanner import scan  # noqa: E402
from exits import days as xdays  # noqa: E402

# ---------------------------------------------------------------- membership changes
txt = open(sorted(glob.glob('engine/.cache/ndx_hist/historical_components_wikitext_*.txt'))[-1]).read()
rows = []
for blk in txt.split('\n|-'):
    cells = [c[1:].strip() for c in blk.strip().split('\n') if c.startswith('|')]
    if len(cells) < 5: continue
    try: d = pd.Timestamp(cells[0])
    except Exception: continue
    rows.append((d, re.sub(r'[^A-Z.]', '', cells[1].upper()), re.sub(r'[^A-Z.]', '', cells[3].upper())))
CH = pd.DataFrame(rows, columns=['d', 'add', 'rem'])
CH = CH[CH.d >= '2018-01-01'].sort_values('d')
print(f"membership changes parsed since 2018: {len(CH)} rows, {CH['add'].ne('').sum()} additions; by year "
      f"{CH[CH['add'] != ''].groupby(CH.d.dt.year).size().to_dict()}")
ADD = CH[CH['add'] != ''][['d', 'add']].rename(columns={'add': 't'})
REM = CH[CH['rem'] != ''][['d', 'rem']].rename(columns={'rem': 't'})


def is_new(t, d):
    a = ADD[(ADD.t == t) & (ADD.d <= d) & (ADD.d > d - pd.Timedelta(days=365))]
    if not len(a): return False
    r = REM[(REM.t == t) & (REM.d > a.d.max()) & (REM.d <= d)]
    return not len(r)


def cbars(t):
    fs = glob.glob(f'engine/.cache/bars/{t}_*_*.parquet')
    if not fs: return None
    df = pd.read_parquet(max(fs, key=lambda f: (f.rsplit('_', 1)[1], -len(f))))
    df.index = pd.to_datetime(df.index).normalize()
    return df[~df.index.duplicated()].sort_index()


# ---------------------------------------------------------------- trades on new members
have = set(zip(TT.t, pd.to_datetime(TT.d_in)))
new, miss, dup = [], [], 0
for t in sorted(ADD.t.unique()):
    b = cbars(t)
    if b is None or len(b) < 300: miss.append(t); continue
    C = b.adj_close.astype(float); o, h, l, c = (b[x].astype(float).values for x in ('adj_open', 'adj_high', 'adj_low', 'adj_close'))
    for d, _, rule, *_ in scan(t, C, len(C)):
        if '4%' not in rule: continue
        s = C.index.get_loc(pd.Timestamp(d))
        if s < 252 or not is_new(t, pd.Timestamp(d)): continue
        i = next((j for j in range(s + 1, s + 11) if j + 22 <= len(c) and c[j] <= .97 * c[s]), None)
        if i is None or i + 1 >= len(c): continue
        n = xdays(o, h, l, i, 21, .2, -9); din = C.index[i + 1]
        if din < ix[0]: continue
        if (t, din) in have: dup += 1; continue
        path = c[i + 1:i + n + 1] / o[i + 1]
        new.append(dict(t=t, d_in=din, d_out=C.index[i + n], r=path[-1] - 1, path=" ".join(f"{x:.5f}" for x in path)))
N = pd.DataFrame(new)
print(f"added names {ADD.t.nunique()}, no bars {len(miss)} ({', '.join(miss[:15])}); signals already in the shares leg {dup}; "
      f"new trades {len(N)}" + (f" (IS {(N.d_in < '2024').sum()}, OOS {(N.d_in >= '2024').sum()}), names {N.t.nunique()}, "
      f"mean {N.r.mean():+.2%}, median {N.r.median():+.2%}, win {(N.r > 0).mean():.0%}" if len(N) else ''))
if len(N):
    print(N.sort_values('d_in')[['t', 'd_in', 'd_out', 'r']].to_string(index=False))


# ---------------------------------------------------------------- merged shares leg under the 20-slot cap
def cap20(T):
    keep, open_ = np.zeros(len(T), bool), []
    for i in T.sort_values('d_in', kind='stable').index:
        open_ = [x for x in open_ if x > T.d_in[i]]
        if len(open_) < 20: keep[i] = True; open_.append(T.d_out[i])
    return keep


def leg(T):
    TTm, Mm = mat(T); km = cap20(TTm.assign(d_in=pd.to_datetime(TTm.d_in), d_out=pd.to_datetime(TTm.d_out)))
    Mk = Mm[km]; nop = (Mk != 0).sum(0)
    return pd.Series(.5 * Mk.sum(0) - nop / 20 * bill.to_numpy(), ix), pd.Series(nop / 20, ix), TTm, km


O_b, A_b, _, _ = leg(TT)
print(f"rebuilt shares leg vs harness: O max abs diff {(O_b - O0['shares']).abs().max():.1e}, A {(A_b - A0['shares']).abs().max():.1e}")
if len(N):
    T2 = pd.concat([TT.assign(d_in=pd.to_datetime(TT.d_in), d_out=pd.to_datetime(TT.d_out)), N], ignore_index=True)
    O_n, A_n, TTm, km = leg(T2)
    isn = TTm.set_index(['t', 'd_in']).index.isin(N.set_index(['t', 'd_in']).index)
    print(f"merged: taken {km.sum()} (new taken {int((km & isn).sum())}, old trades bumped {int((~km & ~isn).sum()) - int((~cap20(TT.assign(d_in=pd.to_datetime(TT.d_in), d_out=pd.to_datetime(TT.d_out)))).sum())})")
    use = A0.to_numpy() @ w0 + W['shares'] * (A_n - A_b).to_numpy()
    print(f"max use {use.max():.0%}")
    e = run("403 shares leg + new Nasdaq-100 members", Om2={'shares': O0['shares'] + O_n - O_b}, Am2={'shares': A0['shares'] + A_n - A_b})
