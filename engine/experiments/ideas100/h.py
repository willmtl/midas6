"""Shared harness for the 100-ideas batch (engine/reports/new_ideas_2026-12-25.md), 2026-12-25.
Baseline = live stack daily equity 'A+3D take 4x, wait' (engine/.cache/stack_equity.csv from stack_equity_dump.py,
44.90 CAGR / 2.36 Sharpe / -10.98 DD, 2020-03-02..2026-12-18). Ideas are scored three ways:
  gate(): stack exposure cut to w on days a signal (known at the previous close) says off; the rest in T-bills;
  sleeve(): a long-only stream funded from the stack while active (as stack_sleeve.py);
  alone(): the stream by itself vs QQQ buy-and-hold.
Each prints full / IS (2020-23) / OOS (2024+) CAGR, Sharpe, max DD, plus Sharpe after dropping the 10 best days.
shortcut: stack scaled daily (options legs can't be resized daily); 0.2% cost on each change of exposure, as the vol-guard study.
Sharpe has no risk-free, like st() elsewhere."""
import glob, re, numpy as np, pandas as pd
C = 'engine/.cache/'
_E = pd.read_csv(C + 'stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait']
RS = _E.pct_change().dropna()                       # stack daily return
IDX = RS.index
OUT = []

def px(tk, col='adj_close'):
    """Daily cached bars, no network: the file with the latest end, then earliest start."""
    fs = [(m.group(2), m.group(1), f) for f in glob.glob(f'{C}bars/{tk}_*.parquet')
          if (m := re.search(rf'/{re.escape(tk)}_(\d{{4}}-\d\d-\d\d)_(\d{{4}}-\d\d-\d\d)\.parquet$', f))]
    if not fs:
        return None
    f = max(fs, key=lambda x: (x[0][:7], -pd.Timestamp(x[1]).value))[2]
    d = pd.read_parquet(f)
    return d if col is None else d[col].astype(float)

def fred(s):
    import os, engine.data as D
    if os.path.exists(f'{C}fred/{s}.csv'):                  # curl'd fredgraph csv (container FRED API times out)
        f = pd.read_csv(f'{C}fred/{s}.csv', index_col=0).iloc[:, 0]
        f.index = pd.to_datetime(f.index)
        return pd.to_numeric(f, errors='coerce').dropna().sort_index()
    try:
        f = D.fred(s)
    except Exception:
        fs = sorted(glob.glob(f'{C}fred/{s}_*.parquet'))
        f = pd.read_parquet(fs[-1])
    if isinstance(f, pd.DataFrame):
        f = f.set_index(pd.to_datetime(f['date']))['value']
    f.index = pd.to_datetime(f.index)
    return pd.to_numeric(f, errors='coerce').dropna().sort_index()

TB = (fred('DTB3').reindex(IDX, method='ffill').fillna(0) / 100 / 252)

def st(r):
    r = r.dropna()
    if len(r) < 20 or r.std() == 0:
        return (np.nan, np.nan, np.nan)
    e = (1 + r).cumprod()
    return (round((e.iloc[-1] ** (252 / len(r)) - 1) * 100, 2), round(r.mean() / r.std() * 252 ** .5, 2), round((e / e.cummax() - 1).min() * 100, 2))

def drop_top(r, n=10):
    return round(r.drop(r.nlargest(n).index).pipe(lambda x: x.mean() / x.std() * 252 ** .5), 2)

def row(nm, r):
    r = r.reindex(IDX).fillna(0)
    a, i, o = st(r), st(r[:'2023']), st(r['2024':])
    s = f"{nm:44s} {a[0]:7.2f} {a[1]:5.2f} {a[2]:7.2f} | IS {i[0]:6.2f} {i[1]:5.2f} | OOS {o[0]:6.2f} {o[1]:5.2f} {o[2]:7.2f} | -top10 {drop_top(r):5.2f}"
    OUT.append(s); print(s, flush=True)
    return a, i, o

def head(t):
    OUT.append(''); OUT.append(t); print('\n' + t, flush=True)
    s = f"{'variant':44s} {'CAGR':>7s} {'Shrp':>5s} {'MaxDD':>7s} | IS CAGR Shrp | OOS CAGR Shrp  MaxDD | drop top 10 days Sharpe"
    OUT.append(s); print(s)

BASE = None
def base():
    global BASE
    BASE = row('stack (baseline)', RS)

def lag(sig):
    """signal at close t -> usable on t+1 (stack session index)."""
    return sig.reindex(IDX.union(sig.index)).ffill().shift(1).reindex(IDX)

def gate(nm, on, w=0.0, cost=0.002, hi=1.0):
    """on: bool series known at the close (lagged here). Off days: stack weight w, rest in T-bills; on days weight hi
    (hi > 1 borrows at T-bill + 1.5%)."""
    on = lag(on.astype(float)).fillna(1)
    x = on * hi + (1 - on) * w
    r = x * RS + (1 - x) * TB - (x - 1).clip(lower=0) * 0.015 / 252 - x.diff().abs().fillna(0) * cost
    return row(f'{nm} (off->{w:g}' + (f', on->{hi:g})' if hi != 1 else ')'), r)

def lev(k):
    """constant-leverage control for a gate with the same average exposure."""
    return row(f'  control: stack x{k:.2f} constant', k * RS + (1 - k) * TB - max(k - 1, 0) * 0.015 / 252)

def gates(nm, on):
    """standard battery: cut to 0.5 when off; boost to 1.5 when on (else 1); matched constant-leverage controls."""
    o = lag(on.astype(float)).fillna(1)
    a = gate(nm, on, .5); lev(float((o + (1 - o) * .5).mean()))
    b = gate(nm, on, 1.0, hi=1.5); lev(float((o * 1.5 + (1 - o)).mean()))
    c = gate(nm + ' inverted', ~on.astype(bool), 1.0, hi=1.5)
    return a, b, c

def sleeve(nm, R, act, w):
    """R: sleeve daily return on its active days; act: share of the sleeve invested (0..1), both lagged by caller."""
    R, act = R.reindex(IDX).fillna(0), act.reindex(IDX).fillna(0)
    return row(f'{nm} w{w:g}', (1 - w * act) * RS + w * act * R)

def tails(nm, sig, fwd=5):
    """Next-fwd-day stack return by signal tercile, both halves: median, p10, p90 (no mean-only verdicts)."""
    s = lag(sig).dropna()
    f = (1 + RS).rolling(fwd).apply(np.prod, raw=True).shift(-fwd + 1).reindex(s.index) - 1
    q = pd.qcut(s.rank(method='first'), 3, labels=['low', 'mid', 'high'])
    for half, sl in (('IS', slice(None, '2023')), ('OOS', slice('2024', None))):
        g = f[sl].groupby(q[sl], observed=True)
        t = '  '.join(f"{k}: med {v.median()*100:5.2f} p10 {v.quantile(.1)*100:6.2f} p90 {v.quantile(.9)*100:5.2f}" for k, v in g)
        OUT.append(f'  {nm} {half} next {fwd}d stack: {t}'); print(OUT[-1])

def save(name, title, verdict):
    open(f'engine/reports/{name}.md', 'w').write(f"# {title}\n\n{verdict}\n\n```\n" + '\n'.join(OUT) + "\n```\n")
