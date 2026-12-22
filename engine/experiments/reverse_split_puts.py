"""Can the reverse-split drift (reverse_split.py) be captured without borrow? (1) Long puts: auditor_scan.put_trade buys
the ~180 DTE (min 60) put nearest the money at the ask on the first quote after the execution date and holds it to
expiry, on every 2020+ event with ThetaData quotes. (2) Borrow: today's IBKR short-stock fee and availability for the
names that reverse split in the last 180 days."""
import os
import pandas as pd
from engine.experiments.auditor_scan import put_quotes, put_trade, prices, ibkr_borrow

ev = pd.read_parquet('engine/.cache/reverse_split.parquet')
rows = []
for e in ev[ev.d >= '2020-01-01'].itertuples():
    try:
        rows.append({'tk': e.tk, 'd': e.d, 'pre': e.pre, **put_trade(put_quotes(e.tk, str(e.d.date())), prices(e.tk, 2016))})
    except Exception:
        pass
df = pd.DataFrame(rows)
_tmp = str('engine/.cache/reverse_split_puts.parquet') + ".tmp"
df.to_parquet(_tmp)
os.replace(_tmp, 'engine/.cache/reverse_split_puts.parquet')
t = df[df.put_ret.notna()] if 'put_ret' in df else df.iloc[:0]
print(f"{(ev.d >= '2020-01-01').sum()} reverse splits 2020+, {len(t)} with a put bought and expired")
for label, sub in (('all', t), ('IS <=2021', t[t.d.dt.year <= 2021]), ('OOS 2022+', t[t.d.dt.year >= 2022])):
    r = sub.put_ret
    if len(r):
        print(f"  {label:10} n={len(r):4}  put mean {r.mean():+.0%}  median {r.median():+.0%}  win {(r > 0).mean():.0%}"
              f"  t {r.mean() / r.std() * len(r) ** .5:+.1f}  | short same window mean {sub.short_ret.mean():+.0%}", flush=True)
if len(t):
    print(f"median DTE {t.dte.median():.0f}, median ask/spot {(t.ask / t.spot).median():.1%}")
b = ev[ev.d >= ev.d.max() - pd.Timedelta(days=180)].merge(ibkr_borrow(), left_on='tk', right_on='ticker', how='left')
print(f"\nIBKR borrow today, {len(b)} names split in the last 180 days: listed {b.fee.notna().mean():.0%}, "
      f"fee median {b.fee.median():.1f}%, p75 {b.fee.quantile(.75):.1f}%, >50% {(b.fee > 50).mean():.0%} of listed, "
      f"available >= 10k shares {(b.available >= 1e4).mean():.0%}")
