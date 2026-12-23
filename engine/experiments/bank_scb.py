# Bank stress capital buffer (SCB) changes: does a bank whose SCB falls (less capital required) beat its peers after the
# news, and one whose SCB rises lag? SCB per bank from the Fed's large bank capital requirement tables 2020..2025
# (engine/.cache/fed_scb: 2020 press release and 2021 page as HTML, 2022..2025 PDFs; 2026 kept the 2025 levels).
# Change = this year's SCB minus last year's. Two event days per year: the first session after the stress test results
# and the first session after the banks disclose their own preliminary SCB. US-listed holding companies only.
# Return = bank minus KBE (also XLF) from the close before the event session to the close h sessions later.
# Only 5 releases with a change (2021..2025): one cross-section per year, scored per year.
# Output: engine/reports/bank_scb.txt
import sys, re, glob, html, numpy as np, pandas as pd
sys.path.insert(0, 'engine/.cache/pylib')
import engine.data as D
TK = [('Ally', 'ALLY'), ('American Express', 'AXP'), ('Bank of America', 'BAC'), ('Bank of New York', 'BK'), ('Capital One', 'COF'),
      ('Charles Schwab', 'SCHW'), ('Citigroup', 'C'), ('Citizens', 'CFG'), ('Discover', 'DFS'), ('Fifth Third', 'FITB'),
      ('Goldman', 'GS'), ('Huntington', 'HBAN'), ('JPMorgan', 'JPM'), ('KeyCorp', 'KEY'), ('M&T', 'MTB'), ('Morgan Stanley', 'MS'),
      ('Northern Trust', 'NTRS'), ('PNC', 'PNC'), ('Regions', 'RF'), ('State Street', 'STT'), ('Truist', 'TFC'),
      ('U.S. Bancorp', 'USB'), ('Wells Fargo', 'WFC'), ('Comerica', 'CMA'), ('Zions', 'ZION')]
def tick(name):
    for k, t in TK:
        if k.lower() in name.lower(): return t
def html_rows(f):
    s = open(f, encoding='utf-8', errors='ignore').read()
    for r in re.findall(r'<tr.*?</tr>', s, re.S):
        c = [html.unescape(re.sub(r'<[^>]+>', '', x)).strip() for x in re.findall(r'<t[dh].*?</t[dh]>', r, re.S)]
        if len(c) >= 3 and re.match(r'[\d.]+%?$', c[2]): yield c[0], float(c[2].rstrip('%'))
def pdf_rows(f):
    import pypdf
    t = pypdf.PdfReader(f).pages
    for p in t:
        x = p.extract_text()
        if 'Ally' not in x: continue
        for m in re.finditer(r'^(.+?)[†*]*\s+4\.5\s+(\d+\.\d)\s', x, re.M): yield m.group(1), float(m.group(2))
        break
rows = []
for y, f in [(2020, 'engine/.cache/fed_scb/lbcr20200810.htm'), (2021, 'engine/.cache/fed_scb/lbcr20210805.htm')]:
    rows += [(y, n, v) for n, v in html_rows(f)]
for f in sorted(glob.glob('engine/.cache/fed_scb/lbcr202*.pdf')):
    rows += [(int(re.search(r'(\d{4})\d{4}', f).group(1)), n, v) for n, v in pdf_rows(f)]
S = pd.DataFrame(rows, columns=['y', 'name', 'scb']); S['t'] = S.name.map(tick)
S = S.dropna(subset=['t']).drop_duplicates(['y', 't']).pivot(index='t', columns='y', values='scb')
print(S.to_string())
# first session after: stress test results release (after the close), banks' own SCB disclosure (after the close)
EV = {2021: ('2021-06-25', '2021-06-29'), 2022: ('2022-06-24', '2022-06-28'), 2023: ('2023-06-29', '2023-07-03'),
      2024: ('2024-06-27', '2024-07-02'), 2025: ('2025-06-30', '2025-07-02')}
px = {t: D.bars(t).close for t in list(S.index) + ['KBE', 'XLF']}
def ret(t, d, h):
    c = px[t]; i = c.index.searchsorted(pd.Timestamp(d))
    return c.iloc[min(i + h, len(c) - 1)] / c.iloc[i - 1] - 1 if i > 0 and i < len(c) else np.nan
out = []
for ev, nm in ((0, 'results'), (1, 'bank SCB disclosure')):
    for h in (0, 4, 19):
        out.append(f'\n== event: first session after {nm}, return prior close -> close d+{h} (pt), bank minus KBE')
        yr = []
        for y, dd in EV.items():
            d = dd[ev]; ch = (S[y] - S[y - 1]).dropna()
            ab = pd.Series({t: ret(t, d, h) - ret('KBE', d, h) for t in ch.index}).dropna(); ch = ch[ab.index]
            lo, hi = ab[ch <= ch.quantile(1 / 3)], ab[ch >= ch.quantile(2 / 3)]   # lo = SCB fell most (beneficiaries)
            ls = lo.mean() - hi.mean(); rho = ch.rank().corr(ab.rank())
            yr.append(ls)
            out.append(f'  {y}: n {len(ch)}, dSCB range {ch.min():+.1f}..{ch.max():+.1f}, fell-most {lo.mean() * 100:+.2f} rose-most {hi.mean() * 100:+.2f}'
                       f' long-short {ls * 100:+.2f}  rank corr(dSCB, abn) {rho:+.2f}  (want negative)')
        yr = np.array(yr)
        out.append(f'  years long-short > 0: {(yr > 0).sum()}/5, mean {yr.mean() * 100:+.2f}, t {yr.mean() / yr.std(ddof=1) * np.sqrt(5):+.2f}; IS 2021-23 {yr[:3].mean() * 100:+.2f}, OOS 2024-25 {yr[3:].mean() * 100:+.2f}')
print('\n'.join(out))
open('engine/reports/bank_scb.txt', 'w').write(S.to_string() + '\n' + '\n'.join(out) + '\n')
