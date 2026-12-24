# Put pricing after the SEC Rule 201 short-sale price test (intraday low <= 90% of the prior close: the uptick rule
# applies for the rest of that session and the next) vs declines that stopped just short (low 90-93% of the prior close).
# Both groups restricted to the same close-to-close drop (-5% .. -10%) so the trigger, not the size of the fall, differs.
# Universe: the single names with a cached chain_eod (16:15 quotes; ETFs and indexes dropped), 2020-2026.
# On the event close: ATM put (nearest strike) 5-12 DTE, mid / spot / sqrt(DTE) vs the same 5 sessions earlier (IV jump
# proxy); ATM / 5% lower put spread bought at the ask-bid (and at mid), held to expiry, settled on the raw close.
# Output: stdout (saved as engine/reports/rule201_puts.txt)
import glob, numpy as np, pandas as pd

ETF = set('DIA EEM EFA EWJ EWZ FXE FXI GDX GLD HYG IVV IWF IWM JEPI JEPQ JETS KRE MAGS MGK NDX OEF ONEQ QLD QQEW QQQ QQQE QQQI QQQM '
          'SCHG SLV SMH SOXX SPXW SPY SPYG SPYI SQQQ TLT TQQQ UNG USO VGT VIX VOO VUG VXX XLE XLF XLG XLI XLK XLP XLV XND XOP XSP '
          'AMDW AMDY CONY GOOY MSTY NVDW NVDY PLTW PLTY TSLW TSLY'.split())

def load(kind, tk, y):
    fs = sorted(f for f in glob.glob(f'engine/.cache/{kind}/{tk}/{y}*.parquet') if 'dte' not in f)
    return pd.read_parquet(fs[-1]) if fs else None

def bars(tk):
    fs = glob.glob(f'engine/.cache/bars/{tk}_20[01]*.parquet')
    return pd.read_parquet(max(fs, key=lambda f: f.rsplit('_', 1)[1])) if fs else None

rows = []
for tk in sorted(set(x.split('/')[-1] for x in glob.glob('engine/.cache/chain_eod/*')) - ETF):
    b = bars(tk)
    if b is None or len(b) < 300:
        continue
    b = b[b.index >= '2020-01-01']
    split = (b.adj_close / b.close).round(4) != (b.adj_close / b.close).shift(1).round(4)
    low = b.low / b.close.shift(1) - 1
    ret = b.close / b.close.shift(1) - 1
    ev = b.index[(~split) & (ret.between(-0.10, -0.05)) & (low <= -0.07)]
    if not len(ev):
        continue
    ch = {}
    for d in ev:
        i = b.index.get_loc(d)
        if i < 5:
            continue
        for day in (d, b.index[i - 5]):
            if day.year not in ch:
                x = load('chain_eod', tk, day.year)
                ch[day.year] = None if x is None else x[x.right == 'P'].assign(date=lambda z: pd.to_datetime(z.date),
                                                                               expiration=lambda z: pd.to_datetime(z.expiration))
        def atm(day):
            q = ch[day.year]
            if q is None:
                return None
            q = q[(q.date == day) & (q.bid > 0) & (q.ask > q.bid) & ((q.expiration - day).dt.days.between(5, 12))]
            if not len(q):
                return None
            e = q.expiration.min()
            return q[q.expiration == e], e
        now, pre = atm(d), atm(b.index[i - 5])
        if now is None or pre is None:
            continue
        s, s0 = b.close.iloc[i], b.close.iloc[i - 5]
        q, e = now
        k1 = q.strike.iloc[(q.strike - s).abs().argmin()]
        k2 = q.strike.iloc[(q.strike - s * 0.95).abs().argmin()]
        q0, e0 = pre
        k0 = q0.strike.iloc[(q0.strike - s0).abs().argmin()]
        if k2 >= k1:
            continue
        L, S = q[q.strike == k1].iloc[0], q[q.strike == k2].iloc[0]
        P0 = q0[q0.strike == k0].iloc[0]
        iv = (L.bid + L.ask) / 2 / s / np.sqrt((e - d).days)
        iv0 = (P0.bid + P0.ask) / 2 / s0 / np.sqrt((e0 - b.index[i - 5]).days)
        xs = b.close[b.index <= e]
        if xs.index[-1] < e - pd.Timedelta(days=3) or xs.index[-1] <= d:
            continue
        x = xs.iloc[-1]
        pay = max(k1 - x, 0) - max(k2 - x, 0)
        cost_x, cost_m = L.ask - S.bid, (L.ask + L.bid - S.ask - S.bid) / 2
        if cost_m <= 0 or cost_x <= 0:
            continue
        rows.append(dict(tk=tk, d=d, trig=low.iloc[i] <= -0.10, low=low.iloc[i], ret=ret.iloc[i], ivjump=iv / iv0 - 1,
                         cost=cost_m / s * 100, width=(k1 - k2) / s * 100, r_ask=pay / cost_x - 1, r_mid=pay / cost_m - 1,
                         spr=(L.ask - L.bid) / ((L.ask + L.bid) / 2) * 100,
                         fwd=x / s - 1))
R = pd.DataFrame(rows)
out = [f'events {len(R)}: triggered {int(R.trig.sum())}, near misses {int((~R.trig).sum())}, names {R.tk.nunique()}']
for lab, m in (('ALL', R.d.notna()), ('IS <2024', R.d < '2024-01-01'), ('OOS 2024+', R.d >= '2024-01-01')):
    out.append(f'== {lab}')
    for g, t in R[m].groupby('trig'):
        out.append(f'  {"Rule 201 triggered" if g else "near miss (low -7..-10%)"}: n {len(t)} | close ret median {t.ret.median()*100:+.1f}% | '
                   f'ATM put price/sqrt(DTE) vs 5 sessions earlier median {t.ivjump.median()*100:+.0f}% | spread cost/width '
                   f'{(t.cost / t.width).median()*100:.0f}% | put bid-ask {t.spr.median():.0f}% | to expiry stock median {t.fwd.median()*100:+.1f}% '
                   f'| put spread at ask/bid: win {(t.r_ask > 0).mean()*100:.0f}% median {t.r_ask.median()*100:+.0f}% p10 {t.r_ask.quantile(.1)*100:+.0f}% '
                   f'p90 {t.r_ask.quantile(.9)*100:+.0f}% sum/$ {t.r_ask.sum() / len(t)*100:+.0f}% | at mid median {t.r_mid.median()*100:+.0f}%')
T = R[R.trig].sort_values('r_ask')
out.append('top 5 triggered put spread wins: ' + ', '.join(f'{r.tk} {r.d:%Y-%m-%d} {r.r_ask*100:+.0f}%' for r in T.tail(5).itertuples()))
x = R[R.trig].drop(T.tail(5).index)
out.append(f'triggered without the top 5 wins: sum/$ {x.r_ask.sum() / len(x)*100:+.0f}%, median {x.r_ask.median()*100:+.0f}%')
print('\n'.join(out))
