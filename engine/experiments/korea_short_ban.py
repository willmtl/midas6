# List 12 #77: equity options after a country lifts a short-sale ban. Korea's two lifts: 2021-05-03 (partial,
# KOSPI200 / KOSDAQ150 names) and 2025-03-31 (full). Controls: EWT (Taiwan) and EWJ (Japan), other Asian ETFs.
# Skew = 30-DTE implied vol at the ~0.95 S put minus the ATM vol (avg of call and put at the strike nearest S), from
# ThetaData EOD option quotes (mid), Black-Scholes, r = 4% flat (skew difference barely depends on it).
# Measured: skew 5 sessions before the lift vs +5 / +21 sessions after, EWY minus controls; EWY minus control returns
# over 5 / 21 / 63 sessions from the lift-day open. Two events only: descriptive. Prints only.
import datetime as dt, math, numpy as np, pandas as pd
import engine.data as data

LIFTS = [pd.Timestamp('2021-05-03'), pd.Timestamp('2025-03-31')]
TICKERS = ['EWY', 'EWT', 'EWJ']

def bs(S, K, T, sig, put):
    d1 = (math.log(S / K) + (0.04 + sig * sig / 2) * T) / (sig * math.sqrt(T)); d2 = d1 - sig * math.sqrt(T)
    N = lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2)))
    c = S * N(d1) - K * math.exp(-0.04 * T) * N(d2)
    return c - S + K * math.exp(-0.04 * T) if put else c

def iv(px, S, K, T, put):
    lo, hi = 0.01, 3.0
    if not (bs(S, K, T, lo, put) < px < bs(S, K, T, hi, put)): return np.nan
    for _ in range(60):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if bs(S, K, T, m, put) < px else (lo, m)
    return (lo + hi) / 2

def chain(tk, a, b):
    df = data._theta_call(lambda c: data._chain_frame(c.option_history_eod(symbol=tk, expiration='*', max_dte=60,
                          start_date=a, end_date=b)), f'{tk} {a}')
    df['date'] = pd.to_datetime(df['created' if 'created' in df else 'timestamp']).dt.tz_localize(None).dt.normalize()
    return df

rows, rets = [], []
for L in LIFTS:
    for tk in TICKERS:
        b = data.bars(tk, start='2020-01-01'); b.index = pd.to_datetime(b.index).tz_localize(None).normalize()
        i = b.index.searchsorted(L)
        rets.append({'lift': L.date(), 'tk': tk, **{f'r{h}': (b.close.iloc[i + h - 1] / b.open.iloc[i] - 1) * 100 for h in (5, 21, 63)}})
        days = {k: b.index[i + k] for k in (-5, 5, 21)}
        ch = chain(tk, days[-5].date(), days[21].date())
        for k, d in days.items():
            g = ch[ch.date == d]
            S = b.raw_close[d] if 'raw_close' in b else b.close[d]
            g = g.assign(dte=(g.expiration - d).dt.days)
            g = g[(g.dte >= 20) & (g.dte <= 50) & (g.bid > 0)]
            if not len(g): continue
            e = g.loc[(g.dte - 30).abs().idxmin(), 'expiration']; g = g[g.expiration == e]; T = (e - d).days / 365
            mid = (g.bid + g.ask) / 2
            k_atm = g.strike.iloc[(g.strike - S).abs().argmin()]; k_p = g.strike.iloc[(g.strike - 0.95 * S).abs().argmin()]
            ivs = lambda K, r: [iv(m, S, K, T, r == 'P') for m in mid[(g.strike == K) & (g.right == r)]]
            atm = np.nanmean(ivs(k_atm, 'C') + ivs(k_atm, 'P')); put = np.nanmean(ivs(k_p, 'P'))
            rows.append({'lift': L.date(), 'tk': tk, 'k': k, 'atm_iv': atm * 100, 'skew': (put - atm) * 100})
R = pd.DataFrame(rets).set_index(['lift', 'tk']).round(2)
S = pd.DataFrame(rows).pivot_table(index=['lift', 'tk'], columns='k', values=['atm_iv', 'skew']).round(2)
print('returns from the lift-day open, %:'); print(R.to_string())
print('\n30-DTE ATM IV and skew (IV 0.95 put - ATM, vol pts) at sessions -5 / +5 / +21 around the lift:'); print(S.to_string())
