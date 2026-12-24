# 0.20-delta covered calls, 1-2 sessions to expiry, sold at a 1h bar close (10:30 .. 15:30) on a 1h/4h signal, on the 4% day
# pullback10 swing trades (2020-03+). Real ThetaData 5m NBBO (swing_cc_fetch.py): sold at the bid, nearest expiry 1-2 sessions
# out, strike with BS delta (IV from mid) nearest 0.20; held to expiry (intrinsic at the expiry's last 5m close) or bought back
# at the ask at 15:55 on the trade's exit day. One short call at a time. P&L per share / entry open added to the trade return.
# shortcut: cash-settled (an ITM call at expiry is booked as intrinsic, the shares stay); early assignment ignored.
import numpy as np, pandas as pd
from functools import lru_cache
import engine.data as D
from engine.vol import implied_vol, bs_delta
from engine.experiments.swing_wheel.swing_cc_fetch import G, CAL, expirations
NY = 'America/New_York'
def macd_h(c): m = c.ewm(span=12).mean() - c.ewm(span=26).mean(); return m - m.ewm(span=9).mean()
def rsi(c, n=14): d = c.diff(); return 100 - 100 / (1 + d.clip(lower=0).ewm(alpha=1 / n).mean() / (-d.clip(upper=0)).ewm(alpha=1 / n).mean())
def ohlc(b, rule, off):
    return b.resample(rule, offset=off).agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last'}).dropna()
def feats(h):
    """Indicators on bars h (index = bar start); 'end' = bar close time."""
    c = h.close; tr = pd.concat([h.high - h.low, (h.high - c.shift()).abs(), (h.low - c.shift()).abs()], axis=1).max(axis=1)
    body = (c - h.open).abs(); m = macd_h(c); r = rsi(c)
    return pd.DataFrame({'c': c, 'rsi': r, 'rsi_prev': r.shift(), 'mh': m, 'mh1': m.shift(), 'mh2': m.shift(2),
                         'ext': (c - c.ewm(span=20).mean()) / tr.ewm(alpha=1 / 14).mean(),
                         'bb': (c - c.rolling(20).mean()) / c.rolling(20).std(),
                         'rv': np.log(c).diff().rolling(35).std() * np.sqrt(252 * 7),   # 1h realized vol, ~5 sessions
                         'green3': ((c > h.open) & (c.shift() > h.open.shift()) & (c.shift(2) > h.open.shift(2))),
                         **{f'g{k}': c.shift(k) > h.open.shift(k) for k in range(4)},
                         'star': ((h.high - np.maximum(c, h.open)) >= 2 * body) & ((h.high - np.maximum(c, h.open)) >= .005 * c)})
def frame(x):
    ss = CAL[(CAL >= CAL[max(CAL.get_loc(x.d_in) - 20, 0)]) & (CAL <= x.d_out)]
    b = pd.concat([D.bars_5m(x.t, str(d.date())) for d in ss]).sort_index()
    h1 = ohlc(b, '60min', '30min'); h4 = ohlc(b, '240min', '90min')
    f1 = feats(h1); f1['end'] = [min(i + pd.Timedelta('60min'), i.normalize() + pd.Timedelta('16h')) for i in f1.index]
    f4 = feats(h4).add_prefix('h4_'); f4['end'] = [min(i + pd.Timedelta('240min'), i.normalize() + pd.Timedelta('16h')) for i in f4.index]
    f1 = pd.merge_asof(f1.reset_index(drop=True).sort_values('end'), f4.reset_index(drop=True).sort_values('end'), on='end')
    day_close = b.close.groupby(b.index.date).last(); day_close.index = pd.to_datetime(day_close.index)
    f1['d'] = f1.end.dt.tz_localize(None).dt.normalize()
    f1['day'] = f1.c / f1.d.map(day_close.shift()) - 1
    entry = b[b.index.normalize().tz_localize(None) == x.d_in].open.iloc[0]
    f1['up'] = f1.c / entry - 1
    return f1[(f1.d >= x.d_in) & (f1.d < x.d_out) & (f1.end.dt.hour < 16)], day_close, entry
ALL = False     # True: run() keeps every signal, even while a call is open (re-sale tests)
OTM = None      # strike nearest spot x (1 + OTM) instead of the delta target
HYB = False     # True with OTM: the higher of the delta strike and the OTM strike
FETCH = False   # True: fetch missing chains from ThetaData (serial jobs only)
@lru_cache(None)
def calls_of(t, d, e):
    if not FETCH and not (D.ROOT / f"chain5m/{t}/{d:%Y%m%d}_{e:%Y%m%d}.parquet").exists(): return None   # cache only (fetch: swing_cc_fetch.py)
    q = D.chain_5m(t, str(d.date()), str(e.date()))
    return None if q is None else q[q.right == 'C']
def q_at(t, d, e, ts):
    q = calls_of(t, d, e)
    if q is None: return None
    q = q[q.timestamp == ts]
    return q if len(q) else None
SIG = {
    'always 10:30': lambda f: f.end.dt.hour == 10,
    'always 15:30': lambda f: f.end.dt.hour == 15,
    'h1 RSI>70': lambda f: f.rsi > 70, 'h1 RSI>75': lambda f: f.rsi > 75, 'h1 RSI>80': lambda f: f.rsi > 80,
    'h1 RSI crosses down 70': lambda f: (f.rsi_prev > 70) & (f.rsi <= 70),
    'h1 MACD hist >0 falling 2 bars': lambda f: (f.mh > 0) & (f.mh < f.mh1) & (f.mh1 < f.mh2),
    'h1 close > EMA20 + 2 ATR': lambda f: f.ext > 2, 'h1 close > EMA20 + 3 ATR': lambda f: f.ext > 3,
    'h1 close > BB upper': lambda f: f.bb > 2,
    'h1 3 green bars': lambda f: f.green3, 'h1 shooting star': lambda f: f.star,
    'h4 RSI>70': lambda f: f.h4_rsi > 70, 'h4 RSI>75': lambda f: f.h4_rsi > 75,
    'h4 RSI crosses down 70': lambda f: (f.h4_rsi_prev > 70) & (f.h4_rsi <= 70),
    'h4 MACD hist >0 falling': lambda f: (f.h4_mh > 0) & (f.h4_mh < f.h4_mh1),
    'h4 close > EMA20 + 2 ATR': lambda f: f.h4_ext > 2, 'h4 shooting star': lambda f: f.h4_star,
    'day >= +3%': lambda f: f.day >= .03, 'day >= +5%': lambda f: f.day >= .05,
    'trade up >= 10%': lambda f: f.up >= .10, 'trade up >= 15%': lambda f: f.up >= .15,
    'trade below entry': lambda f: f.up < 0, 'h1 RSI<40': lambda f: f.rsi < 40,
    'h1 RSI>75 & day >= +3%': lambda f: (f.rsi > 75) & (f.day >= .03),
    'h1 RSI>70 & h4 RSI>70': lambda f: (f.rsi > 70) & (f.h4_rsi > 70),
    'h1 MACD falling & h4 RSI>70': lambda f: (f.mh > 0) & (f.mh < f.mh1) & (f.mh1 < f.mh2) & (f.h4_rsi > 70),
    'h1 RSI crosses down 70 & h4 RSI>70': lambda f: (f.rsi_prev > 70) & (f.rsi <= 70) & (f.h4_rsi > 70),
    'h4 star or h1 star, day >= +3%': lambda f: (f.star | f.h4_star) & (f.day >= .03),
}
def run(x, f, day_close, entry, sig, opt=lambda iv, rv, prem: True, dt=.20, far=False, ses=2):
    """Calls sold on trade x when sig fires and opt(iv, 1h rv, bid / spot) holds on the chosen call;
    [(sale time, pnl per share / entry, expired worthless, bid / spot, strike / spot - 1, expiry, strike, bid)]."""
    ex = pd.to_datetime(expirations(x.t).expiration).drop_duplicates().sort_values()
    out, busy = [], pd.Timestamp.min
    for _, r in f[sig(f).fillna(False)].iterrows():
        if not ALL and r.d <= busy: continue
        k = CAL.get_loc(r.d); e = ex[(ex > r.d) & (ex <= CAL[min(k + ses, len(CAL) - 1)])]   # ses: latest expiry, sessions ahead
        e = e.iloc[-1 if far else 0] if len(e) else None   # far: the 2-session expiry when both are listed
        if e is None or (q := q_at(x.t, r.d, e, r.end)) is None: continue
        q = q[(q.bid >= .05) & (q.ask > q.bid)]
        if not len(q): continue
        T = (e + pd.Timedelta('16h') - r.end.tz_localize(None)).total_seconds() / 31_536_000
        dl = bs_delta(r.c, q.strike, T, implied_vol((q.bid + q.ask) / 2, r.c, q.strike, T, 'C'), 'C')
        q = q.assign(dl=dl, iv=implied_vol((q.bid + q.ask) / 2, r.c, q.strike, T, 'C')).dropna(subset=['dl'])
        if not len(q): continue
        o = q.loc[(q.dl - dt).abs().idxmin()]
        if OTM is not None and (o2 := q.loc[(q.strike / r.c - 1 - OTM).abs().idxmin()]).strike > (o.strike if HYB else 0): o = o2
        if not opt(o.iv, r.rv, o.bid / r.c): continue
        if e <= x.d_out:
            cost = max(0, day_close.asof(e) - o.strike)                  # asof: no 5m bar that day (RTN delisted 2020-04-02)
        else:                                                                  # trade exits first: buy back at 15:55
            b = q_at(x.t, x.d_out, e, pd.Timestamp(x.d_out).tz_localize(NY) + pd.Timedelta('15h55min'))
            b = None if b is None else b[b.strike == o.strike]
            cost = b.ask.iloc[0] if b is not None and len(b) and b.ask.iloc[0] > 0 else max(0, day_close.asof(x.d_out) - o.strike)
        out.append((r.end, (o.bid - cost) / entry, cost == 0, o.bid / r.c, o.strike / r.c - 1, e, o.strike, o.bid))
        busy = min(e, x.d_out)
    return out
green = lambda n: lambda f: f[[f'g{k}' for k in range(n)]].all(axis=1)
@lru_cache(None)
def earn_dates(t):
    try: return pd.to_datetime(D.earnings(t).report_date)
    except Exception: return pd.Series(dtype='datetime64[ns]')   # no EODHD history (FISV_old, XYZ, RTN)
def earn_in(t, ts):   # report date between the sale session and 2 sessions later (covers the 1-2 session expiry)
    d = ts.tz_localize(None).normalize(); e = CAL[min(CAL.get_loc(d) + 2, len(CAL) - 1)]
    return ((earn_dates(t) >= d) & (earn_dates(t) <= e)).any()
def combined(x, f, dc, en, prem=.007, rsi=78, no_earn=True, n=2, dt=.20, dt2=None, legs=(), far=False, max_up=None, prem_down=None, rsi_prem=0, ivrv=0, ses=2):
    """The rule: n (2) green 1h bars and bid >= prem of spot, or 1h RSI > rsi; one call at a time; earnings windows skipped."""
    up = f.set_index('end').up   # trade return at the sale bar; prem_down: bid floor while the trade is below entry
    # rsi_prem: bid floor on the RSI leg; ivrv: green leg needs IV >= ivrv x 1h RV
    c = sorted(run(x, f, dc, en, green(n), lambda iv, rv, p: p >= prem and iv >= ivrv * rv, dt, far, ses)
               + (run(x, f, dc, en, lambda f: green(n)(f) & (f.up < 0), lambda iv, rv, p: p >= prem_down, dt, far) if prem_down else []) + run(x, f, dc, en, lambda f: f.rsi > rsi, lambda iv, rv, p: p >= rsi_prem, dt2 or dt, far, ses)
               + [z for sg, pr in legs for z in run(x, f, dc, en, sg, lambda iv, rv, p, pr=pr: p >= pr, dt)], key=lambda z: z[0])
    if max_up is not None: c = [z for z in c if up[z[0]] < max_up]
    if ALL: return [z for z in c if not earn_in(x.t, z[0])]   # every candidate; caller schedules
    keep, busy = [], None
    for z in c:   # one call at a time across the two legs (approx: a sale blocks 2 calendar days)
        if busy is None or z[0].normalize() > busy: keep.append(z); busy = max(z[0].normalize() + pd.Timedelta(days=2), z[5].tz_localize(NY) if ses > 2 else z[0])
    return [z for z in keep if not earn_in(x.t, z[0])] if no_earn else keep
def FR_build():
    FR = {}
    for i, x in G.iterrows():
        try: FR[i] = frame(x)
        except Exception as e: print('skip', x.t, x.d_in.date(), e)   # FISV_old / XYZ: no 5m bars under that symbol; RTN delisted
    return FR
if __name__ == '__main__':
    FR = FR_build()
    base = G.r[list(FR)]
    oos = G.d_in[list(FR)] >= '2024-01-01'
    def line(r, lbl, calls=()):
        s = lambda m: f"{(r[m] - base[m]).sum() * 100:+7.1f} {(r[m] >= .15).mean() * 100:3.0f}% {r[m].min() * 100:6.1f}"
        def c(o):
            z = [k for k in calls if (k[0] >= pd.Timestamp('2024-01-01', tz=NY)) == o]
            return f"{len(z):4d} {np.mean([k[1] for k in z]) * 100 if z else 0:+5.2f}% {min([k[1] for k in z], default=0) * 100:6.1f}"
        print(f"{lbl:44s} IS {s(~oos)} {c(False)} | OOS {s(oos)} {c(True)}" + (f" | worthless {np.mean([k[2] for k in calls]) * 100:3.0f}% prem {np.mean([k[3] for k in calls]) * 100:4.2f}% OTM {np.mean([k[4] for k in calls]) * 100:4.1f}%" if calls else ''), flush=True)
    print(f"trades {len(G)}, with 5m bars {len(FR)} (IS {(~oos).sum()} / OOS {oos.sum()}). Per half: change in summed trade return (pt), share of trades >= +15%, worst trade %, calls, mean pnl per call (% of entry), worst call")
    line(base, 'no calls')
    OPT = {'': lambda iv, rv, prem: True, ', IV > 1.3 x 1h RV': lambda iv, rv, prem: iv > 1.3 * rv,
           ', IV < 1h RV': lambda iv, rv, prem: iv < rv, ', bid >= 0.6% of spot': lambda iv, rv, prem: prem >= .006}
    for lbl, sig in SIG.items():
        for ol, opt in OPT.items():
            r, calls = base.copy(), []
            for i, (f, dc, en) in FR.items():
                c = run(G.loc[i], f, dc, en, sig, opt); calls += c; r[i] += sum(z[1] for z in c)
            line(r, lbl + ol, calls)
