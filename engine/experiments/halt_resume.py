"""News halts vs volatility pauses: after a stock reopens, does the move continue or reverse, compared with ordinary
overnight gaps of the same size? Halts from the Nasdaq Trader trade-halt RSS archive (engine/.cache/halts/MMDDYYYY.xml,
one file per weekday 2016-01..2026-12; covers halts on all US listings). News = T1/T2/T3/T12 (the archive mostly shows
the last code, T3 = news and resumption times); pause = LUDP/M (limit up-limit down / volatility pause), a random 4000.
Same-day halts only: halt >= 09:35 (news_pre: news halt before 09:30, pre-halt price = prior close), resumption trade
09:30..15:00. Polygon 5m bars (raw, 2017+): pre-halt price = close of the bar holding the halt time; reopen = open of the bar holding the resumption time; move m = reopen / pre-halt - 1.
Continuation, signed with m: reopen -> 15:55 bar close (day) and -> next session close (d+1, raw daily closes).
Control: every overnight gap of the same tickers (daily raw bars, all other days): gap = open / prev close - 1,
continuation = open -> close and -> next close, same |move| buckets. Pre-halt price >= $3. IS <= 2023 | OOS 2024+.
  deck-stack exec backend -- timeout 3h env THREADS=1 PYTHONPATH=/app python -W ignore engine/experiments/halt_resume.py"""
import glob, os, re, numpy as np, pandas as pd, xml.etree.ElementTree as ET
from engine import data as D
NS = '{http://www.nasdaqtrader.com/}'
def parse():
    rows = []
    for f in sorted(glob.glob('engine/.cache/halts/*.xml')):
        try: root = ET.parse(f).getroot()
        except ET.ParseError: continue
        for it in root.iter('item'):
            g = lambda k: (it.findtext(NS + k) or '').strip()
            rows.append(dict(hd=g('HaltDate'), ht=g('HaltTime'), tk=g('IssueSymbol'), mkt=g('Mkt'), code=g('ReasonCode'),
                             rd=g('ResumptionDate'), rt=g('ResumptionTradeTime')))
    return pd.DataFrame(rows)
H = D._cached('halts_all', parse)
H = H[(H.hd == H.rd) & H.tk.str.fullmatch(r'[A-Z]{1,5}') & ((H.ht >= '09:35:00') | (H.ht < '09:30:00') & H.code.str.startswith('T')) & (H.rt >= '09:30:00') & (H.rt <= '15:00:00')].copy()
H['d'] = pd.to_datetime(H.hd, format='%m/%d/%Y')
H['kind'] = np.where(H.code.isin(['T1', 'T2', 'T3', 'T12']), np.where(H.ht < '09:30:00', 'news_pre', 'news'), np.where(H.code.isin(['LUDP', 'M']), 'pause', ''))
H = H[H.kind != ''].drop_duplicates(['tk', 'd', 'ht'])
H = pd.concat([H[H.kind.str.startswith('news')], H[H.kind == 'pause'].sample(min(4000, (H.kind == 'pause').sum()), random_state=0)])
H = H.drop_duplicates(['tk', 'd', 'kind'])   # first halt of the day per kind
print('halts', H.kind.value_counts().to_dict(), flush=True)
def build():
    rows, daily = [], {}
    for n, x in enumerate(H.sort_values('d').itertuples()):
        try:
            b = D.bars_5m(x.tk, f'{x.d:%Y-%m-%d}')
            if len(b) >= 10:
                hs = pd.Timestamp(f'{x.d:%Y-%m-%d} {x.ht}').tz_localize('America/New_York')
                rs = pd.Timestamp(f'{x.d:%Y-%m-%d} {x.rt}').tz_localize('America/New_York')
                pre, post = b[b.index <= hs].close, b[b.index > rs - pd.Timedelta('5min')]
                if x.tk not in daily: daily[x.tk] = D.bars(x.tk, '2015-12-01')[['open', 'close', 'adj_close']]
                c = daily[x.tk].close; i = c.index.searchsorted(x.d)
                if x.kind == 'news_pre' and 0 < i < len(c): pre = c.iloc[i - 1:i]   # halted before the open: prior close
                if len(pre) and len(post) >= 2:
                    nxt = c.iloc[i + 1] if i + 1 < len(c) and c.index[i] == x.d else np.nan
                    rows.append(dict(tk=x.tk, d=x.d, kind=x.kind, code=x.code, pre=pre.iloc[-1], re=post.open.iloc[0],
                                     eod=b.close.iloc[-1], nxt=nxt))
        except Exception as e: print('skip', x.tk, x.d.date(), str(e)[:80], flush=True)
        if n % 500 == 0: print(n, x.tk, x.d.date(), flush=True)
    R = pd.DataFrame(rows)
    gaps = []
    for tk, b in daily.items():   # control: all overnight gaps of these tickers, halt days dropped
        a = b.adj_close / b.close   # split-adjust raw open/close so a split is not a gap
        g = pd.DataFrame(dict(d=b.index, pre=(b.close * a).shift().values, re=(b.open * a).values, eod=(b.close * a).values,
                              nxt=(b.close * a).shift(-1).values)).dropna()
        g = g[~g.d.isin(R.d[R.tk == tk])]
        gaps.append(g.assign(tk=tk, kind='gap', code=''))
    return pd.concat([R, *gaps], ignore_index=True)
X = D._cached('halt_resume_rows', build)
X = X[(X.pre >= 3) & (X.re > 0)].copy()
X['m'] = X.re / X.pre - 1; s = np.sign(X.m)
X['day'] = s * (X.eod / X.re - 1); X['d1'] = s * (X.nxt / X.re - 1)
X['oos'] = X.d >= '2024-01-01'
X['bk'] = pd.cut(X.m.abs(), [.02, .05, .10, .20, .50, 5], labels=['2-5%', '5-10%', '10-20%', '20-50%', '>50%'])
X = X.dropna(subset=['bk'])
def st(r):
    r = r.dropna().clip(-1, 3)
    if len(r) < 10: return f'n {len(r):5d}'
    lo, hi = r.quantile(.05), r.quantile(.95)
    return (f'n {len(r):5d} mean {r.mean() * 100:+6.2f} med {r.median() * 100:+6.2f} trim5 {r[(r >= lo) & (r <= hi)].mean() * 100:+6.2f} '
            f'cont {(r > 0).mean():.0%}')
out = [f'rows: {X.kind.value_counts().to_dict()}; halts {X[X.kind != "gap"].d.min():%Y-%m-%d}..{X[X.kind != "gap"].d.max():%Y-%m-%d}',
       'continuation in pt, signed with the reopening move (+ = continues, - = reverses), from the reopen / open price.',
       'columns: all | IS <=2023 | OOS 2024+']
for h in ('day', 'd1'):
    for side in ('up', 'down'):
        out.append(f'\n== {h}: reopen -> {"15:55 close" if h == "day" else "next session close"}, move {side}')
        for bk in X.bk.cat.categories:
            for k in ('news', 'news_pre', 'pause', 'gap'):
                x = X[(X.kind == k) & (X.bk == bk) & ((X.m > 0) == (side == 'up'))]
                out.append(f'  {bk:6s} {k:5s} {st(x[h])} | {st(x[h][~x.oos])} | {st(x[h][x.oos])}')
out.append('\n== pooled |move| 5-50%, columns: all | IS | OOS')
for h in ('day', 'd1'):
    for side in ('up', 'down'):
        for k in ('news', 'news_pre', 'pause', 'gap'):
            x = X[(X.kind == k) & X.m.abs().between(.05, .5) & ((X.m > 0) == (side == 'up'))]
            out.append(f'  {h:3s} {side:4s} {k:8s} {st(x[h])} | {st(x[h][~x.oos])} | {st(x[h][x.oos])}')
print('\n'.join(out))
open('engine/reports/halt_resume.txt', 'w').write('\n'.join(out) + '\n')
