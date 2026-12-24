# List 12 #31-40 company events: EDGAR full-text filings -> stock reaction -> forward 5/21/63 sessions vs SPY,
# against matched-move controls: the same ticker's other sessions whose day return is within 2pp of the event's and
# whose prior-21-session return is within 10pp (controls for the gap and any run-up before it), away from events.
# Event day d0 = first session on/after the filing date; entry = next session's open (first executable after the news).
# IS < 2024, OOS 2024+. px >= 3 and 20d median dollar volume >= $5M (names that can carry listed options).
# Usage: python -m engine.experiments.list12.company_events <set>... (no args: all). Output: stdout, saved as engine/reports/l12_company_events.txt
import sys, json, time, urllib.parse, urllib.request
import numpy as np, pandas as pd
from engine import data
from engine.experiments.auditor_scan import UA
from engine.experiments.list9.ev import bars, fwd, tails, dedupe

QS = [p for y in range(2016, 2027) for p in pd.period_range(f'{y}-01', f'{y}-12', freq='Q') if p >= pd.Period('2016Q4')]

def window(q, forms, p, body=True):
    def build():
        out, k = [], 0
        while True:
            time.sleep(0.15)
            url = 'https://efts.sec.gov/LATEST/search-index?' + urllib.parse.urlencode(dict(
                q=q, forms=forms, dateRange='custom', startdt=str(p.start_time.date()), enddt=str(p.end_time.date()), **{'from': k}))
            for t in range(10):   # efts throws transient 500s, sometimes for minutes
                try: h = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60))['hits']; break
                except Exception as e: err = e; time.sleep(10 * (t + 1))
            else: raise err
            out += [(n, x['_source']['file_date']) for x in h['hits'] for n in x['_source']['display_names']
                    if not body or x['_source'].get('file_type', '').startswith(('8-K', 'EX-99', '10-K', '10-Q', 'SC TO'))]
            k += 100
            if k >= min(h['total']['value'], 10000) or not h['hits']:
                return pd.DataFrame(out, columns=['name', 'filed'])
    return data._cached(f"edgar/efts_l12/{forms.replace(',', '_')}/{q.replace(chr(34), '').replace(' ', '_')}/{p}", build)

def filings(qs, forms='8-K'):
    f = pd.concat([window(q, forms, p) for q in qs for p in QS])
    f['ticker'] = f.name.str.extract(r'\(([A-Z]{1,5})[,)]')[0]
    return f.dropna().assign(filed=lambda x: pd.to_datetime(x.filed)).drop_duplicates(['ticker', 'filed']).sort_values('filed')

def minus(a, b, days=5):   # filings in a with no b filing for the same ticker within +-days
    m = a.merge(b[['ticker', 'filed']], on='ticker', how='left', suffixes=('', '_b'))
    hit = (m.filed_b - m.filed).abs().dt.days <= days
    bad = set(m[hit].set_index(['ticker', 'filed']).index)
    return a[[(t, d) not in bad for t, d in zip(a.ticker, a.filed)]]

def study(F, label):
    if 'ticker' not in F or F.empty: return [f'== {label}: no filings found'], pd.DataFrame()   # dedupe(empty) keeps no columns
    rows = []
    for tk, g in F.groupby('ticker'):
        b = bars(tk)
        if b is None: continue
        c = b.close; r = c.pct_change(); p21 = c.shift(1) / c.shift(22) - 1
        dv = (c * b.volume).rolling(20).median()
        idx = [b.index.searchsorted(d) for d in g.filed]
        near = set(j for i in idx for j in range(i - 60, i + 64))
        pool = [j for j in range(23, len(b) - 64) if j not in near and np.isfinite(r.iloc[j]) and np.isfinite(p21.iloc[j])]
        if not pool: continue
        pool = np.array(pool); pr, pp = r.values[pool], p21.values[pool]
        for i in idx:
            if i < 23 or i + 64 >= len(b) or c.iloc[i - 1] < 3 or dv.iloc[i - 1] < 5e6: continue
            m = pool[(np.abs(pr - r.iloc[i]) <= .02) & (np.abs(pp - p21.iloc[i]) <= .10)]
            row = dict(t=tk, d=b.index[i], day=r.iloc[i], pre=p21.iloc[i], nctl=len(m))
            for h in (5, 21, 63):
                row[f'f{h}'] = fwd(b, i + 1, h)
                cv = [fwd(b, j + 1, h) for j in m[:200]]
                row[f'x{h}'] = row[f'f{h}'] - np.nanmedian(cv) if len(m) >= 5 else np.nan
            rows.append(row)
    R = pd.DataFrame(rows)
    if R.empty: return [f'== {label}: no events with bars'], R
    out = [f'== {label}: {len(R)} events ({R.t.nunique()} tickers); IS {(R.d < "2024").sum()} OOS {(R.d >= "2024").sum()}',
           '  ' + tails(R.day, 'event-day move'), '  ' + tails(R.pre, 'prior 21d')]
    for h in (5, 21, 63):
        out.append('  ' + tails(R[R.d < '2024'][f'f{h}'], f'{h:2d}d raw IS ') + ' || ' + tails(R[R.d >= '2024'][f'f{h}'], 'OOS'))
        out.append('  ' + tails(R[R.d < '2024'][f'x{h}'], f'{h:2d}d vs matched IS ') + ' || ' + tails(R[R.d >= '2024'][f'x{h}'], 'OOS'))
    return out, R

GC = ['"substantial doubt" "has been alleviated"', '"substantial doubt" "no longer exists"', '"alleviated the substantial doubt"']
SETS = {   # name: [(label, frame builder)]
    'convert_call': lambda: [('convertible called for redemption', dedupe(filings(
        ['"convertible senior notes" "notice of redemption"', '"convertible notes" "called for redemption"',
         '"convertible senior notes" "called for redemption"', '"redemption of" "convertible senior notes" "conversion rate"']), 180))],
    'tender_proration': lambda: [('final tender proration', dedupe(filings(
        ['"final proration factor"', '"tender offer" "proration factor of"', '"final results" "tender offer" "proration"']), 180)),   # efts returns 0 hits for a multi-form list
        ('ordinary buyback announcement', dedupe(filings(['"new share repurchase program"']), 180))],
    'rights_end': lambda: [('rights offering expired', dedupe(filings(
        ['"rights offering" "expired" "subscription price"', '"expiration of the rights offering"']), 180))],
    'going_concern_removed': lambda: [('going-concern doubt alleviated', dedupe(
        pd.concat([filings(GC, f) for f in ('10-K', '10-Q')]).sort_values('filed'), 365))],
    'recall_reserve': lambda: (lambda A, B: [('recall with quantified charge/reserve', dedupe(A, 180)),
                                            ('recall headline, no charge/reserve', dedupe(minus(B, A), 180))])(
        filings(['"recall-related" "charge"', '"recall" "reserve of"', '"recall" "charge of approximately"']),   # "pre-tax charge" always times out (500) on efts
        filings(['"voluntary recall"', '"product recall"'])),
    'damages_award': lambda: (lambda A, B: [('jury verdict / damages award', dedupe(A, 180)),
                                           ('  ... with appeal mentioned', dedupe(B, 180)),
                                           ('  ... no appeal mentioned', dedupe(minus(A, B), 180))])(
        filings(['"jury verdict"', '"jury awarded"', '"awarded damages"']),
        filings(['"jury verdict" "appeal"', '"jury awarded" "appeal"'])),
    'customer_loss': lambda: [('loss of a major customer', dedupe(filings(
        ['"largest customer" "notified"', '"loss of" "largest customer"', '"significant customer" "terminate"',
         '"major customer" "notified us"']), 180)),
        ('guidance cut', dedupe(filings(['"lowering its" "guidance"', '"reduces" "full-year guidance"', '"lowers" "full year outlook"']), 180))],
    'asset_sale': lambda: (lambda A, B: [('asset sale closed, proceeds to repay debt', dedupe(minus(A, B), 180)),
                                        ('asset sale closed, proceeds to buybacks / other', dedupe(minus(B, A), 180))])(
        filings(['"completed the sale" "proceeds" "repay"', '"completion of the sale" "proceeds" "reduce debt"', '"completed the divestiture" "repay"']),
        filings(['"completed the sale" "proceeds" "share repurchase"', '"completed the divestiture" "share repurchase"'])),
    'ceo_permanent': lambda: (lambda A, B: [('interim CEO made permanent (internal)', dedupe(A, 365)),
                                           ('external CEO after an interim', dedupe(minus(B, A), 365))])(
        filings(['"removed the interim"', '"interim" "permanent chief executive officer" "has served as interim"',
                 '"interim" "permanent chief executive officer" "serving as interim"']),
        filings(['"succeeds" "interim chief executive officer"', '"succeed" "who has served as interim chief executive"'])),
    'backlog_cancel': lambda: (lambda A, B: [('backlog cancellations/delays disclosed', dedupe(A, 180)),
                                            ('backlog growth only', dedupe(minus(B, A), 180))])(
        filings(['"backlog" "cancellations"', '"backlog" "order cancellations"', '"backlog" "push-outs"']),
        filings(['"record backlog"'])),
}

if __name__ == '__main__':
    for name in sys.argv[1:] or SETS:
        out = []
        for label, F in SETS[name]():
            o, R = study(F, label); out += o + ['']
        print(f'##### {name}\n' + '\n'.join(out), flush=True)   # run via exec on the main checkout: stdout is the output
