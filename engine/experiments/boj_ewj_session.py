# EWJ in the US session after a Bank of Japan decision (announced during the Tokyo session, so the US session of the same
# date trades after the Tokyo close). Gap = prior US close -> US open (carries Tokyo's reaction and the yen); session =
# open -> close; next = close -> next close. DXJ (yen-hedged) splits Japanese equities from the yen: EWJ - DXJ ~ yen.
# Question: does the US session continue or reverse the gap on BOJ days, and is that different from ordinary gaps?
# Dates: BOJ "Statements on Monetary Policy" pages https://www.boj.or.jp/en/mopo/mpmdeci/state_YYYY/index.htm (cached).
# Output: engine/reports/boj_ewj_session.txt
import re, urllib.request, numpy as np, pandas as pd
import engine.data as D
def boj_dates():
    def build():
        out = []
        for y in range(2016, D._today().year + 1):
            req = urllib.request.Request(f'https://www.boj.or.jp/en/mopo/mpmdeci/state_{y}/index.htm', headers={'User-Agent': 'Mozilla/5.0'})
            t = urllib.request.urlopen(req, timeout=60).read().decode('utf-8', 'ignore').replace('&nbsp;', ' ')
            for d, title in re.findall(r'<td>([A-Z][a-z]{2,4}\.? ?\d{1,2}, \d{4})</td>\s*<td><a[^>]*>([^<]*)</a>', t):
                if title.strip().startswith('Statement on Monetary Policy'): out.append(pd.to_datetime(d.replace('.', '').replace('Sept', 'Sep')))
        return pd.DataFrame({'d': sorted(set(out))})
    return pd.DatetimeIndex(D._cached(f'boj/statements_{D._today():%Y%m}', build).d)
def frame(tk):
    b = D.bars(tk, '2016-01-01'); f = b.adj_close / b.close   # split factor
    o, c = b.open * f, b.adj_close
    dv = D.dividends(tk); dv = dv.groupby(pd.to_datetime(dv.ex_dividend_date)).cash_amount.sum().reindex(b.index).fillna(0) * f
    return pd.DataFrame({'gap': (o + dv) / c.shift() - 1, 'sess': c / o - 1, 'nxt': (c.shift(-1) + dv.shift(-1)) / c - 1})
E, J = frame('EWJ'), frame('DXJ')
BD = boj_dates(); BD = BD[BD.isin(E.index)]
X = pd.concat({'E': E, 'J': J}, axis=1).dropna(); X['boj'] = X.index.isin(BD); X['oos'] = X.index >= '2024-01-01'
X['yen_gap'] = X.E.gap - X.J.gap; X['yen_sess'] = X.E.sess - X.J.sess
bp = lambda v: v * 1e4
def line(name, v, oos):
    v = bp(v.dropna()); oos = oos.loc[v.index]
    if len(v) < 5: return f'{name:48s} n {len(v)}'
    t = v.mean() / v.std() * np.sqrt(len(v)); top = v.abs().nlargest(max(1, len(v) // 10)).index; vx = v.drop(top)
    return (f'{name:48s} n {len(v):4d} mean {v.mean():+6.1f}bp med {v.median():+6.1f} t {t:+5.2f} hit {(v > 0).mean():.0%} | '
            f'IS {v[~oos].mean():+6.1f} (n{(~oos).sum()}) OOS {v[oos].mean():+6.1f} (n{oos.sum()}) | ex-top10%|x| {vx.mean():+6.1f}')
B, N = X[X.boj], X[~X.boj]
q = N.E.gap.abs().quantile(.75)
out = [f'BOJ statement days on the EWJ calendar: {len(B)} ({B.index.min().date()}..{B.index.max().date()}); other sessions {len(N)}',
       f'median |gap| EWJ: BOJ {bp(B.E.gap.abs().median()):.0f}bp vs other {bp(N.E.gap.abs().median()):.0f}bp; yen part |EWJ-DXJ gap| BOJ {bp(B.yen_gap.abs().median()):.0f} vs {bp(N.yen_gap.abs().median()):.0f}', '',
       '== US session x sign(gap): >0 = continuation']
for nm, col in (('EWJ', 'E'), ('DXJ', 'J')):
    out += [line(f'{nm} BOJ days session x sign(gap)', B[col].sess * np.sign(B[col].gap), B.oos),
            line(f'{nm} BOJ days next close x sign(gap)', B[col].nxt * np.sign(B[col].gap), B.oos),
            line(f'{nm} BOJ big gap (>= other-day p75) session', (B[col].sess * np.sign(B[col].gap))[B.E.gap.abs() >= q], B.oos),
            line(f'{nm} other days big gap session (placebo)', (N[col].sess * np.sign(N[col].gap))[N.E.gap.abs() >= q], N.oos),
            line(f'{nm} other days all session (placebo)', N[col].sess * np.sign(N[col].gap), N.oos)]
out += ['', '== yen leg (EWJ - DXJ)',
        line('BOJ yen session x sign(yen gap)', B.yen_sess * np.sign(B.yen_gap), B.oos),
        line('other days yen session x sign(yen gap)', N.yen_sess * np.sign(N.yen_gap), N.oos),
        '', '== unconditional BOJ-day EWJ', line('EWJ BOJ session (long)', B.E.sess, B.oos), line('EWJ BOJ next close (long)', B.E.nxt, B.oos),
        '', 'BOJ days, largest |EWJ gap|:'] + [f'  {d.date()} gap {bp(r.E.gap):+6.0f} sess {bp(r.E.sess):+6.0f} DXJ gap {bp(r.J.gap):+6.0f} sess {bp(r.J.sess):+6.0f}'
                                              for d, r in B.reindex(B.E.gap.abs().sort_values(ascending=False).index[:8]).iterrows()]
print('\n'.join(out)); open('engine/reports/boj_ewj_session.txt', 'w').write('\n'.join(out) + '\n')
