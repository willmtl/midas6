"""Dashboard of the brand search study: data coverage, results, every spike event, every brand (mapped or not).
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/brand_dashboard.py
Writes engine/reports/brand_dashboard.html."""
import os
import contextlib
import html
import io
import runpy

import numpy as np
import pandas as pd
import psycopg2

with contextlib.redirect_stdout(io.StringIO()):
    S = runpy.run_path('engine/experiments/brand_trend_earnings.py')
R, B, E, H = S['R'], S['B'], S['E'], S['H']

with psycopg2.connect('postgres://rotation:rotation@db:5432/sentiment') as c:
    cov = pd.read_sql("""select category, count(distinct week) weeks, min(week) oldest, max(week) newest,
        count(*) filter (where list <> 'none') queries from google_trends_weekquery group by 1 order by 1""", c)
    brands = pd.read_sql("""select t.brand, t.owners, count(distinct w.week) filter (where w.list = 'rising') rising_weeks,
        count(distinct w.week) weeks, string_agg(distinct w.query, ' | ') queries
        from google_trends_brandticker t left join google_trends_querybrand q on q.brand = t.brand
        left join google_trends_weekquery w on w.query = q.query group by 1, 2 order by 3 desc, 4 desc""", c)
    unmapped = pd.read_sql("""select count(distinct brand) from google_trends_querybrand
        where brand <> '' and brand not in (select brand from google_trends_brandticker)""", c).iloc[0, 0]
    nobrand = pd.read_sql("""select w.query keyword, count(distinct w.week) weeks,
        count(distinct w.week) filter (where w.list = 'rising') rising_weeks, max(w.value) filter (where w.list = 'rising') max_rise,
        min(w.week) first_week, max(w.week) last_week, case when max(q.query) is null then 'not labeled yet' else 'no brand' end status
        from google_trends_weekquery w left join google_trends_querybrand q on q.query = w.query
        where w.list <> 'none' and coalesce(q.brand, '') = '' group by 1 order by 4 desc nulls last, 2 desc""", c)
    labels = pd.read_sql("""select count(distinct w.query) total, count(distinct q.query) labeled,
        count(distinct q.query) filter (where q.brand <> '') branded from google_trends_weekquery w
        left join google_trends_querybrand q on q.query = w.query where w.list <> 'none'""", c).iloc[0]
cov['category'] = cov['category'].map(lambda k: {0: 'All searches', 3: 'Arts & Entertainment', 5: 'Computers & Electronics',
    7: 'Finance', 8: 'Games', 11: 'Home & Garden', 12: 'Business & Industrial', 13: 'Internet & Telecom', 18: 'Shopping',
    20: 'Sports', 44: 'Beauty & Fitness', 45: 'Health', 47: 'Autos & Vehicles', 66: 'Pets & Animals', 67: 'Travel',
    68: 'Apparel', 71: 'Food & Drink', 78: 'Consumer Electronics', 276: 'Restaurants', 382: 'Mobile & Wireless',
    432: 'Toys'}.get(k, k))
need = int((pd.Timestamp.today() - pd.Timestamp('2004-01-05')).days // 7)
cov['done %'] = (cov['weeks'] / need * 100).round(1)


def status(o):
    if not o:
        return 'unknown'
    return 'listed now' if o[-1]['ticker'] else ('listed before' if any(x['ticker'] for x in o) else 'private / not listed')


brands['status'] = brands['owners'].map(status)
brands['owner history'] = brands['owners'].map(
    lambda o: ' → '.join(f"{x['from']} {x['ticker'] or '—'} ({x['company']})" for x in o) or 'model did not know')
brands = brands.drop(columns='owners')


def summary(name, d):
    row = {'group': name, 'n': len(d), 'EPS beat %': d['beat'].mean() * 100, 'EPS up y/y %': d['yoy'].mean() * 100}
    for h in H:
        x = d[f'ex{h}'].dropna()
        row[f'{h}d med %'] = x.median() * 100
        row[f'{h}d > SPY %'] = (x > 0).mean() * 100
    row['best high 60d med %'] = d['max60'].median() * 100
    for k in ('+10%', '+20%', '+30%'):
        row[f'{k} before -20%'] = d[k].mean() * 100
    return row


res = pd.DataFrame([summary('baseline: same stocks, every 4th Monday', B.assign(beat=E['beat'].mean(), yoy=E['yoy'].mean())),
                    summary('all spikes', R), summary('breakout (≥2500%)', R[R['growth'] >= 2500]),
                    summary('growth < 2500%', R[R['growth'] < 2500]), summary('all-searches list', R[R['category'] == 0]),
                    summary('category lists', R[R['category'] != 0])]).round(1)
ev = R.drop(columns='category').assign(**{f'ex{h}': (R[f'ex{h}'] * 100).round(1) for h in H},
                                       max60=(R['max60'] * 100).round(1)).rename(
    columns={**{f'ex{h}': f'{h}d vs SPY %' for h in H}, 'max60': 'best high 60d %', 'growth': 'rising %'})

win = ev[ev['60d vs SPY %'] >= 20].sort_values('60d vs SPY %', ascending=False)   # success: beat SPY by 20%+ over 60 days
loss = ev[ev['60d vs SPY %'] <= -20].sort_values('60d vs SPY %')                    # failure: trailed SPY by 20%+


def table(df, tid):
    return df.to_html(index=False, table_id=tid, na_rep='', escape=True, classes='t', float_format=lambda v: f'{v:g}')


counts = brands['status'].value_counts()
page = f"""<!doctype html><meta charset=utf-8><title>Brand search spikes</title>
<style>body{{font:13px system-ui;margin:20px;background:#fafafa}} h2{{margin-top:28px}} .t{{border-collapse:collapse;background:#fff}}
.t td,.t th{{border:1px solid #ddd;padding:3px 6px;text-align:left;vertical-align:top}} .t th{{background:#eee;cursor:pointer;position:sticky;top:0}}
.cards span{{display:inline-block;background:#fff;border:1px solid #ddd;padding:8px 12px;margin:4px}} input{{padding:4px;width:300px}}
nav button{{padding:6px 12px;margin-right:4px;cursor:pointer}} .wrap{{max-height:600px;overflow:auto}} td:last-child{{max-width:600px}}</style>
<h1>Brand search spikes → next earnings and 5–60 day returns</h1>
<p>Generated {pd.Timestamp.now():%Y-%m-%d %H:%M}. Event = a brand in a Google Trends weekly <i>rising</i> list; stock = brand owner
<b>as of that week</b> (owner history from Claude Opus, not verified line by line). Entry = first close after the spike week.
Same ticker within 90 days = one event. Returns split-adjusted, not dividend-adjusted. Best high is hindsight; targets are tradable.</p>
<div class=cards><span>{len(R)} events / {R['ticker'].nunique()} tickers</span><span>{labels['total']} queries,
{labels['labeled']} labeled, {labels['branded']} with a brand</span><span>{len(brands)} brands:
{', '.join(f'{v} {k}' for k, v in counts.items())}</span><span>{unmapped} brands not yet sent for owners</span></div>
<nav>{''.join(f'<button onclick="tab({i})">{n}</button>' for i, n in enumerate(['Results', 'Download', 'Spike events', f'Successes ({len(win)})', f'Failures ({len(loss)})', 'Brands', f'Keywords without a brand ({len(nobrand)})']))}</nav>
<section><h2>Results</h2>{table(res, 'res')}</section>
<section><h2>Google Trends download (weeks since 2004-01-05: {need})</h2>{table(cov, 'cov')}</section>
<section><h2>Spike events</h2><input placeholder=filter oninput="f('ev',this.value)"><div class=wrap>{table(ev, 'ev')}</div></section>
<section><h2>Successes: 60d vs SPY ≥ +20% (bought next Monday), best first</h2><input placeholder=filter oninput="f('win',this.value)"><div class=wrap>{table(win, 'win')}</div></section>
<section><h2>Failures: 60d vs SPY ≤ −20%, worst first</h2><input placeholder=filter oninput="f('loss',this.value)"><div class=wrap>{table(loss, 'loss')}</div></section>
<section><h2>All brands (with and without a stock)</h2><input placeholder=filter oninput="f('br',this.value)"><div class=wrap>{table(brands, 'br')}</div></section>
<section><h2>Keywords not associated with a brand</h2><input placeholder=filter oninput="f('nb',this.value)"><div class=wrap>{table(nobrand, 'nb')}</div></section>
<script>
function tab(n){{document.querySelectorAll('section').forEach((s,i)=>s.style.display=i==n?'':'none')}} tab(0)
function f(id,q){{q=q.toLowerCase();for(const r of document.querySelectorAll('#'+id+' tbody tr'))r.style.display=r.textContent.toLowerCase().includes(q)?'':'none'}}
for(const th of document.querySelectorAll('th'))th.onclick=()=>{{const tb=th.closest('table').tBodies[0],i=th.cellIndex,d=th.dataset.d=-(th.dataset.d||-1);
const v=r=>{{const t=r.cells[i].textContent;return t===''||isNaN(t)?t:+t}};  // not parseFloat: it reads 2020-12-21 as 2020; blanks sort last
[...tb.rows].sort((a,b)=>{{const x=v(a),y=v(b);return x===''?1:y===''?-1:(x>y?1:x<y?-1:0)*d}}).forEach(r=>tb.appendChild(r))}}
</script>"""
_tmp = str('engine/reports/brand_dashboard.html') + ".tmp"
open(_tmp, 'w').write(page)
os.replace(_tmp, 'engine/reports/brand_dashboard.html')
print('engine/reports/brand_dashboard.html', len(R), 'events', len(brands), 'brands')
