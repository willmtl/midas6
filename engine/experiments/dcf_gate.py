"""Discounted cash flow as a gate on the main strategy's stock legs (user 2026-12-26: "try discounted cash flow as a gate/technique on
top of all our other working techniques"). The main mix (reports/mix_sweep.md, IS Sharpe >= 3.1 weights) has two stock-picking legs:
the shares leg (pullback10 swing entries, 3.6% per trade, cap 20) and the buyback day trade. The stack (QQQ options), BTC legs and
the rest are not single stocks, so a per-company DCF has nothing to gate there.
DCF, fixed before looking (no fitting): TTM free cash flow (operating cash flow - capex, SEC companyfacts, only quarters filed before
the decision day), 10 years growing at TTM revenue YoY clipped to 0..15% fading linearly to 3%, terminal 3%, discount 10% (8% / 12%
read too), + cash - debt; value / market cap = VP. Market cap = previous close x latest reported shares (split-corrected).
Gates: VP >= 1 (cheap), VP >= 0.5, FCF > 0, and the complements. Per trade tails, IS 2020-23 / OOS 2024+, then the main mix re-run
with the gated legs (weights fixed; the stack absorbs the freed capital as in mix_sweep).
Usage: python -m engine.experiments.dcf_gate > engine/reports/dcf_gate.txt"""
import time
import urllib.error
import numpy as np
import pandas as pd
from engine import data
from fetch_financial_history import _cik_map, _get, _extract_reports

src = open('engine/experiments/swing_wheel/mix_sweep.py').read()
exec(src[:src.index('W = [')])
T0 = V['pullback10'].query("d_in >= '2020-01-01'").reset_index(drop=True)
E = pd.read_csv('engine/reports/buyback_authsize_rows.csv', parse_dates=['filed'])
E = E[(E.sz >= .05) & (E.mcap >= 1e9)].dropna(subset=['oc'])
spy = data.bars('SPY'); spy.index = pd.to_datetime(spy.index).normalize()
E['td'] = sess[np.minimum(sess.searchsorted(E.filed) + 1, len(sess) - 1)]
E['raw'] = E.oc + (spy.close / spy.open - 1).reindex(E.td).values
E = E[E.td >= ix[0]].reset_index(drop=True)

CIK = _cik_map()


def facts(tk):
    def build():
        for wait in (1, 60, 300, 600):                                    # SEC answers 429 for ~10 min after a burst
            time.sleep(wait)
            try: return pd.DataFrame(_extract_reports(_get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{CIK[tk]:010d}.json")))
            except urllib.error.HTTPError as e:
                if e.code != 429: raise
        raise RuntimeError('SEC 429')
    try:
        r = data._cached(f"edgar/cfacts/{tk}", build).dropna(subset=['avail_date'])
    except Exception as e:                                               # no CIK / no XBRL (ETFs, foreign filers)
        print(f"  no facts {tk}: {type(e).__name__}"); return None
    return r.assign(period_end=pd.to_datetime(r.period_end), avail_date=pd.to_datetime(r.avail_date)).sort_values('period_end')


def dcf(fcf, g, r, gt=.03, n=10):
    v, f = 0., fcf
    for t in range(1, n + 1):
        f *= 1 + g + (gt - g) * (t - 1) / (n - 1); v += f / (1 + r) ** t
    return v + f * (1 + gt) / (r - gt) / (1 + r) ** n


BARS = {}


def vp(tk, day, rates=(.08, .10, .12)):
    """value / market cap per discount rate, and TTM FCF sign, from filings before `day`; None if data short."""
    F = FA.get(tk)
    if F is None: return None
    q = F[F.avail_date < day].drop_duplicates('period_end', keep='last').tail(8)
    q4 = q.tail(4)
    if len(q4) < 4 or q4.free_cash_flow.isna().any() or (q4.period_end.iloc[-1] - q4.period_end.iloc[0]).days > 300: return None
    sh = q.dropna(subset=['shares_outstanding']).tail(1)
    if sh.empty: return None
    if tk not in BARS:
        b = data.bars(tk); b.index = pd.to_datetime(b.index).normalize(); BARS[tk] = b
    b = BARS[tk]; prev = b[b.index < day]
    if prev.empty: return None
    f0 = b[b.index <= sh.period_end.iloc[0]]
    k = (f0.close / f0.adj_close).iloc[-1] if len(f0) else 1.   # later splits as of the share count date
    mcap = prev.adj_close.iloc[-1] * sh.shares_outstanding.iloc[0] * k
    fcf = q4.free_cash_flow.sum()
    g = np.clip(q4.revenue.sum() / q.head(4).revenue.sum() - 1, 0, .15) if len(q) == 8 and q.revenue.notna().all() else .03
    net = (q4.cash_and_equivalents.iloc[-1] if 'cash_and_equivalents' in q4 and pd.notna(q4.cash_and_equivalents.iloc[-1]) else 0) \
        - (q4.total_debt.iloc[-1] if pd.notna(q4.total_debt.iloc[-1]) else 0)
    return {f'vp{int(r * 100)}': (dcf(fcf, g, r) + net) / mcap for r in rates} | {'fcf_pos': fcf > 0, 'g': g, 'mcap': mcap}


FA = {tk: facts(tk) for tk in sorted(set(T0.t) | set(E.ticker)) if tk in CIK}
print(f"facts for {sum(v is not None for v in FA.values())} of {len(set(T0.t) | set(E.ticker))} tickers")
T0 = T0.join(pd.DataFrame([vp(r.t, pd.Timestamp(r.d_in)) or {} for r in T0.itertuples()], index=T0.index))
E = E.join(pd.DataFrame([vp(r.ticker, r.td) or {} for r in E.itertuples()], index=E.index), rsuffix="_dcf")
print(f"check: our market cap / buyback panel's, median {(E.mcap_dcf / E.mcap).median():.2f}, p10 {(E.mcap_dcf / E.mcap).quantile(.1):.2f} p90 {(E.mcap_dcf / E.mcap).quantile(.9):.2f}")

GATES = {'all': lambda d: d.index == d.index, 'VP >= 1': lambda d: d.vp10 >= 1, 'VP < 1': lambda d: d.vp10 < 1,
         'VP >= 0.5': lambda d: d.vp10 >= .5, 'VP < 0.5': lambda d: d.vp10 < .5, 'FCF > 0': lambda d: d.fcf_pos == True,
         'FCF <= 0': lambda d: d.fcf_pos == False, 'no DCF data': lambda d: d.vp10.isna(),
         'VP >= 1 at 8%': lambda d: d.vp8 >= 1, 'VP >= 1 at 12%': lambda d: d.vp12 >= 1}


def tails(r, dates):
    o = dates >= pd.Timestamp('2024-01-01'); s = r.sort_values()
    top = r.nlargest(max(1, len(r) // 10)).sum() / r.sum() if r.sum() > 0 else np.nan
    return (f"n {len(r):4d} | median {r.median():+.2%} | win {(r > 0).mean():4.0%} | p10 {r.quantile(.1):+.2%} p90 {r.quantile(.9):+.2%} | "
            f"sum {r.sum():+.2f}, top 10% of trades = {top:4.0%} of it, sum ex top 10% {s.iloc[:len(s) - len(s) // 10].sum():+.2f} | "
            f"IS median {r[~o].median():+.2%} n {(~o).sum()} | OOS median {r[o].median():+.2%} n {o.sum()}")


for name, d, rcol, dcol in (('shares leg (pullback10, trade return)', T0, 'r', 'd_in'), ('buyback day trade (open to close)', E, 'raw', 'td')):
    print(f"\n{name}: VP (discount 10%) quantiles {d.vp10.quantile([.1, .25, .5, .75, .9]).round(2).tolist()}, missing {d.vp10.isna().mean():.0%}")
    for g, f in GATES.items():
        m = f(d).fillna(False).astype(bool) if hasattr(f(d), 'fillna') else f(d)
        if m.sum(): print(f"  {g:14s} {tails(d[rcol][m], pd.to_datetime(d[dcol][m]))}")

# main mix re-run: swap the shares / buyback columns for the gated legs, weights fixed at the IS Sharpe >= 3.1 pick
WN = {'shares': .72, 'buyback': .22, 'bull call': .04, 'btc sleeve gated': .18, 'btc sleeve': .20, 'btc capitulation': .44}
w = np.array([WN.get(c, 0.) for c in O.columns])
x20 = ix.year != 2020


def mixrow(lbl, ts, es):
    global TT, Ov, Av
    TT, M_ = mat(ts); keep = capped(20); Mg = M_[keep]; no = pd.Series((Mg != 0).sum(0), ix)
    bbg = (es.raw - .001).groupby(es.td).mean().reindex(ix).fillna(0)
    Og, Ag = O.copy(), A.copy()
    Og['shares'] = pd.Series(Mg.sum(0), ix) * .5 - no / 20 * bill; Ag['shares'] = (no / 20).clip(upper=1)
    Og['buyback'] = bbg; Ag['buyback'] = (bbg != 0).astype(float)
    Ov, Av = Og.to_numpy(), Ag.to_numpy()
    e = pd.Series(ev(w), ix); x = e + bill
    yrs = " ".join(f"{cagr(x[ix.year == y]):+.0%}" for y in sorted(set(ix.year)))
    eb = e.drop(e.nlargest(10).index)
    print(f"  {lbl:44s} {keep.sum():3d} sh / {len(es):3d} bb | {cagr(x):6.1%} {sh(e):4.2f} {mdd(x):6.1%} | IS {cagr(x[IS]):6.1%} {sh(e[IS]):4.2f} | "
          f"OOS {cagr(x[~IS]):6.1%} {sh(e[~IS]):4.2f} | ex-2020 {cagr(x[x20]):6.1%} {sh(e[x20]):4.2f} | ex best 10 days {cagr(eb + bill.reindex(eb.index)):6.1%} | {yrs}")


def gm(d, g): m = GATES[g](d); return (m.fillna(False).astype(bool) if hasattr(m, 'fillna') else m) | d.vp10.isna()


print("\nmain mix (fixed weights; no-data trades kept in every gate) | full CAGR / Sharpe / DD | IS | OOS | ex-2020 | ex best 10 days | CAGR by year")
mixrow('main mix as is', T0, E)
for g in ('VP >= 1', 'VP >= 0.5', 'FCF > 0', 'VP >= 1 at 8%', 'VP < 1'):
    mixrow(f'shares gated {g}', T0[gm(T0, g)], E)
    mixrow(f'buyback gated {g}', T0, E[gm(E, g)])
    mixrow(f'both gated {g}', T0[gm(T0, g)], E[gm(E, g)])
