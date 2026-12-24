"""Breakout call spread on trend ETFs: widens the GLD 30-day breakout call spread lead (RESEARCH_LOG.pending.md #2,
wheel_gld_spread.py) to 26 option-liquid ETFs and a parameter grid, to tell a signal from the 2024+ gold boom.
Session after the ETF's close (split-adjusted) makes an N-session high: buy the call nearest spot x (1 + lo) at the ask,
sell the same-expiry call nearest spot x (1 + w) at the bid (expiry nearest `dte` calendar days); close after `hold`
sessions (long at the bid, short at the ask; intrinsic when a leg is unquoted). One open spread per ETF.
Placebo: the same spread bought on every free session (no signal). Shares: the ETF's return over the same window.
Parameters are picked on in-sample (entries <= 2023) pooled over all ETFs; 2024+ is reported untouched.
Quotes: chain_eod (16:15) here; the 15:50 check runs in breakout_call_spread_1550.py.
Run: deck-stack exec backend -- python -m engine.experiments.breakout_call_spread"""
import itertools, glob, os, sys
import numpy as np
import pandas as pd
from engine import data

ETFS = {'metals/energy': ('GLD', 'SLV', 'GDX', 'USO', 'UNG', 'XLE', 'XOP'),
        'rates/credit/fx': ('TLT', 'HYG', 'FXE'),
        'intl equity': ('EEM', 'EFA', 'EWJ', 'EWZ', 'FXI'),
        'us equity': ('SPY', 'QQQ', 'IWM', 'DIA', 'SMH', 'KRE', 'XLF', 'XLI', 'XLK', 'XLP', 'XLV')}
GROUP = {t: g for g, ts in ETFS.items() for t in ts}
IS_END = pd.Timestamp('2023-12-31')
END = '2026-12-18'


def chain(tk):
    fr = [data.chain_eod(tk, y) for y in range(2020, 2026)]
    last = sorted(glob.glob(str(data.ROOT / 'chain_eod' / tk / '2026*.parquet')))   # newest 2026 copy on disk, no refetch
    if last:
        fr.append(pd.read_parquet(last[-1]))
    c = pd.concat(fr)
    c = c[c.right.astype(str).str.upper().str[0] == 'C']
    c = c.astype({'date': 'datetime64[ns]', 'expiration': 'datetime64[ns]', 'strike': float, 'bid': float, 'ask': float})
    return {d: g.set_index(['expiration', 'strike'])[['bid', 'ask']].sort_index() for d, g in c.groupby('date')}


class ETF:
    def __init__(self, tk):
        self.tk = tk
        b = data.bars(tk, '2019-01-01', END)
        self.ch = chain(tk)
        self.sess = b.index[b.index >= '2020-01-02']
        self.S = b.close.reindex(self.sess)                    # raw: strikes are raw
        self.A = b.adj_close
        self._pick = {}

    def high(self, n):
        a = self.A
        if n == 0:                                             # placebo: every free session
            return pd.Series(True, self.sess)
        return (a >= a.rolling(n).max()).reindex(self.sess).fillna(False)

    def pick(self, d, dte, lo, w):
        k = (d, dte, lo, w)
        if k not in self._pick:
            self._pick[k] = self._pick_(d, dte, lo, w)
        return self._pick[k]

    def _pick_(self, d, dte, lo, w):
        g = self.ch.get(d)
        if g is None:
            return None
        S = self.S[d]
        exps = g.index.get_level_values(0).unique()
        days = (exps - d).days
        ok = (days >= dte * .6) & (days <= dte * 1.5)
        if not ok.any():
            return None
        exp = exps[ok][np.argmin(abs(days[ok] - dte))]
        q = g.loc[exp]
        q = q[(q.bid > 0) & (q.ask > q.bid)]
        if len(q) < 2:
            return None
        ks = q.index.values
        k1 = ks[np.argmin(abs(ks - S * (1 + lo)))]
        k2 = ks[np.argmin(abs(ks - S * (1 + w)))]
        if k2 <= k1:
            return None
        debit = q.ask[k1] - q.bid[k2]
        if not 0 < debit < k2 - k1:
            return None
        mid = (q.bid[k1] + q.ask[k1] - q.bid[k2] - q.ask[k2]) / 2
        cost = (q.ask[k1] - q.bid[k1] + q.ask[k2] - q.bid[k2]) / mid if mid > 0 else np.inf   # round-trip spread / mid debit
        return exp, k1, k2, debit, S, cost, mid

    def value(self, d, exp, k1, k2, side):
        """Spread value on d: 'exit' = long bid - short ask, 'mid' = mid - mid; intrinsic when a leg is unquoted."""
        S = self.S[d]
        g = self.ch.get(d)
        intr = lambda k: max(S - k, 0.)
        def leg(k, f):
            try:
                r = g.loc[(exp, k)]
                return f(r) if r.ask > 0 else intr(k)
            except (KeyError, AttributeError, TypeError):
                return intr(k)
        if side == 'exit':
            return leg(k1, lambda r: r.bid) - leg(k2, lambda r: r.ask)
        return leg(k1, lambda r: (r.bid + r.ask) / 2) - leg(k2, lambda r: (r.bid + r.ask) / 2)

    def trades(self, mask, dte, lo, w, hold, marks=False, maxcost=np.inf):
        out, busy, sess = [], -1, self.sess
        for i in range(1, len(sess)):
            if i <= busy or not mask.iloc[i - 1]:              # signal at the prior close, bought at this session's quote
                continue
            d = sess[i]
            p = self.pick(d, dte, lo, w)
            if p is None or p[5] > maxcost:                    # too wide a market for the spread's value: skip
                continue
            exp, k1, k2, debit, S, cost, mid = p
            j = i + hold
            while j < len(sess) and sess[j] >= exp:            # close before expiry
                j -= 1
            if j >= len(sess) or j <= i:
                continue
            x = sess[j]
            v = self.value(x, exp, k1, k2, 'exit')
            row = dict(tk=self.tk, entry=d, exit=x, debit=debit, pnl=v - debit, ret=(v - debit) / debit,
                       ret_mid=self.value(x, exp, k1, k2, 'mid') / mid - 1, cost=cost,
                       shares=self.A[x] / self.A[d] - 1, pct_spot=debit / S)
            if marks:   # daily mid marks, exit day at the real exit value
                m = pd.Series({sess[t]: self.value(sess[t], exp, k1, k2, 'mid') for t in range(i, j)})
                m[x] = v
                m.iloc[0] = debit                               # bought at the ask: the entry mark is the cost
                row['marks'] = m
            out.append(row)
            busy = j
        return pd.DataFrame(out)


def summ(t, col='ret'):
    if t.empty:
        return dict(n=0)
    r = t[col].sort_values()
    top5 = r.iloc[:-5] if len(r) > 5 else r.iloc[:0]
    top10 = r.iloc[:-max(1, len(r) // 10)]
    return dict(n=len(r), mean=r.mean(), median=r.median(), win=(r > 0).mean(), t=r.mean() / r.std() * len(r) ** .5 if len(r) > 1 else np.nan,
                ex_top5=top5.mean(), ex_top10pct=top10.mean(), worst5=r.iloc[:5].mean())


def split(t, col='ret'):
    if t.empty:
        return {}
    a, b = t[t.entry <= IS_END], t[t.entry > IS_END]
    out = {}
    for name, x in (('IS', a), ('OOS', b)):
        for k, v in summ(x, col).items():
            out[f'{name} {k}'] = v
    return out


def sleeve(t, k, slots):
    """Daily return of a sleeve that spends k x equity on each spread's debit (at most `slots` open), marked at mid daily."""
    pnl, open_ = {}, []
    for _, x in t.sort_values('entry').iterrows():
        open_ = [e for e in open_ if e > x.entry]
        if len(open_) >= slots:
            continue
        open_.append(x.exit)
        m = x.marks / x.debit * k
        for d, v in m.diff().dropna().items():
            pnl[d] = pnl.get(d, 0.) + v
    return pd.Series(pnl).sort_index()


def stats(r):
    e = (1 + r).cumprod()
    return dict(cagr=e.iloc[-1] ** (252 / len(r)) - 1, sharpe=r.mean() / r.std() * 252 ** .5, max_dd=(e / e.cummax() - 1).min())


def sleeve_report(etfs, n, dte, lo, w, hold, maxcost):
    stack = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait'].pct_change().dropna()
    periods = (('all', slice(None)), ('IS', slice(None, '2023-12-31')), ('OOS', slice('2024-01-01', None)))
    res = {('stack', lab): stats(stack[sl]) for lab, sl in periods}
    for sig, nn in (('breakout', n), ('placebo', 0)):
        t = pd.concat([e.trades(e.high(nn), dte, lo, w, hold, marks=True, maxcost=maxcost) for e in etfs.values()], ignore_index=True)
        print(f'\n{sig} n{nn} dte{dte} lo{lo} w{w} hold{hold} maxcost{maxcost}: {len(t)} trades, ETFs used {t.tk.nunique()}')
        print(pd.DataFrame({'all ETFs': split(t), 'at mid': split(t, 'ret_mid'), 'no gold/silver/miners': split(t[~t.tk.isin(('GLD', 'SLV', 'GDX'))]),
                            'no QQQ/SPY/DIA/XLK/SMH': split(t[~t.tk.isin(('QQQ', 'SPY', 'DIA', 'XLK', 'SMH'))]),
                            'shares': split(t, 'shares')}).T.round(3).to_string())
        if sig == 'breakout':
            print('per ETF, sum of return on debit IS | OOS:')
            print(t.groupby(['tk', t.entry > IS_END]).ret.sum().unstack().round(2).to_string())
            print('per year, sum of return on debit:', t.groupby(t.entry.dt.year).ret.sum().round(2).to_dict())
        for uni, tt in (('all', t), ('no gold', t[~t.tk.isin(('GLD', 'SLV', 'GDX'))])):
            for k, slots in ((.01, 5), (.02, 5), (.02, 10), (.03, 5)):
                s = sleeve(tt, k, slots).reindex(stack.index).fillna(0)
                for lab, sl in periods:
                    res[(f'{sig} {uni} k{k} slots{slots}', lab)] = stats((stack + s)[sl])
                res[(f'{sig} {uni} k{k} slots{slots}', 'corr')] = dict(cagr=s.corr(stack))
    print(pd.DataFrame(res).T.round(3).to_string())


if __name__ == '__main__' and len(sys.argv) > 1:   # python -m ... n dte lo w hold maxcost [tickers]: sleeve on the stack for one rule
    n, dte, lo, w, hold, mc = map(float, sys.argv[1:7])
    tks = sys.argv[7].split(',') if len(sys.argv) > 7 else list(GROUP)
    sleeve_report({tk: ETF(tk) for tk in tks}, int(n), int(dte), lo, w, int(hold), mc)
elif __name__ == '__main__':
    etfs = {}
    for tk in GROUP:
        try:
            etfs[tk] = ETF(tk)
        except Exception as x:
            print(f'{tk}: skipped ({x})', file=sys.stderr)
    print('loaded', list(etfs))
    # n=0 is the placebo (enter every free session); edge = breakout minus placebo with the same contract rule
    grid = dict(n=(0, 20, 30, 55, 100, 250), dte=(35, 50), lo=(0., .02), w=(.03, .05, .08), hold=(10, 20), maxcost=(.15, .3, np.inf))
    rows = []
    for n, dte, lo, w, hold, mc in itertools.product(*grid.values()):
        if hold >= dte * .8:
            continue
        t = pd.concat([e.trades(e.high(n), dte, lo, w, hold, maxcost=mc) for e in etfs.values()], ignore_index=True)
        if not t.empty:
            rows.append(dict(n=n, dte=dte, lo=lo, w=w, hold=hold, maxcost=mc, etfs=t.tk.nunique()) | split(t)
                        | {'mid ' + k: v for k, v in split(t, 'ret_mid').items()})
    g = pd.DataFrame(rows)
    key = ['dte', 'lo', 'w', 'hold', 'maxcost']
    p = g[g.n == 0].set_index(key)
    b = g[g.n > 0].copy()
    for c in ('IS median', 'OOS median', 'IS mean', 'OOS mean'):
        b['edge ' + c] = b[c].values - p.loc[pd.MultiIndex.from_frame(b[key]), c].values
    b.to_csv(os.environ.get('OUT', 'engine/reports') + '/breakout_call_spread_grid.csv', index=False)
    print(f'{len(b)} breakout variants + {len(p)} placebos')
    pd.set_option('display.width', 300)
    cols = key + ['n', 'etfs', 'IS n', 'IS mean', 'IS median', 'IS win', 'IS ex_top10pct', 'edge IS median', 'OOS n', 'OOS mean',
                  'OOS median', 'OOS ex_top10pct', 'edge OOS median', 'mid IS median', 'mid OOS median']
    for c in ('IS median', 'IS ex_top10pct', 'edge IS median'):
        print(f'top 12 by {c}:')
        print(b.sort_values(c, ascending=False)[cols].head(12).round(3).to_string(index=False))
    for mc in grid['maxcost']:
        x = b[b.maxcost == mc]
        print(f'maxcost {mc}: share IS median > 0 {(x["IS median"] > 0).mean():.2f}, OOS {(x["OOS median"] > 0).mean():.2f}; '
              f'share IS edge > 0 {(x["edge IS median"] > 0).mean():.2f}, OOS {(x["edge OOS median"] > 0).mean():.2f}')
    print('median by n (IS median, edge IS, edge OOS):')
    print(b.groupby('n')[['IS median', 'edge IS median', 'OOS median', 'edge OOS median']].median().round(3).to_string())
