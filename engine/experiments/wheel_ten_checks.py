"""Ten checks on the final QQQ wheel (down+intra calls 0.50, +roll, 7d 0.20 puts, earnings skip, $208,627, bid/ask fills):
  parity   CSP vs buy-write at the same strike/expiry on every logged put sale (put bid + T-bill carry vs QQQ at close +1c,
           call bid, dividends in the window, IBKR $0.0035/share stock commission).
  spread   short 3% / long 6% OTM put spread, same expiry, on every covered-call sale, k per 100 shares, marked daily at
           bid/ask (intrinsic at expiry), vs the wheel at constant leverage with the same max DD.
  fly      long 2% / short 2x 5% / long 8% OTM put butterfly bought with every wheel put, same expiry, k per put.
  stress   puts sized so a QQQ -5% & IV +8 pts shock loses budget b of equity (BS reprice of the 0.20-delta 7d put).
  corr     Cboe COR1M/COR3M vs VXN as predictors of the logged puts' hold-to-expiry P&L; then a COR-scaled put size.
  cad      CAD-funded view: monthly 1m CAD call spread (ATM / +3%), Garman-Kohlhagen at 1.1x 21d RV, notional h x equity.
  placebo  +roll vs random rolls of in-profit puts at the same per-bucket (days left x strike distance) frequency.
  replay   one missed fill at a time: block each logged put sale / call sale / roll signal (and the session before)
           and rerun the whole wheel from there.
Usage: python -m engine.experiments.wheel_ten_checks <test>..."""
import os
import dataclasses
import functools
import sys
import numpy as np
import pandas as pd
from engine import data, tv, vol
from engine.backtest import Backtest, pick
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
t = bt.t['QQQ']
S = t.close
sess = pd.DatetimeIndex([d for d in bt.sessions if d in S.index])
CALLS = rules(bt, 'QQQ')['down+intra']
PUTS = ~pd.Series(earnings_block(bt.sessions), pd.DatetimeIndex(bt.sessions))
IS, OOS = slice(None, '2023-12-31'), slice('2024-01-01', None)
OOSE = slice('2023-12-29', None)   # from the 2023 year-end close (equity levels; OOS stays for per-trade means)


def W(**k):
    k = dict(roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=208_627, puts=PUTS) | k
    e, log = wheel(bt, 'QQQ', k.pop('calls', CALLS), **k)[:2]
    return e.reindex(sess).ffill(), log


fs = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
E, LOG = W()
YRS = len(sess) / 252


@functools.cache
def frontier():
    g = {L: stats(W(lev=L)[0]) for L in np.round(np.arange(0.5, 2.51, 0.1), 2)}   # 0.5-2.5x: a 1.0-2.0x grid clamps shallow-DD overlays (stress/corr lev < 1)
    return np.array([-g[L]['max_dd'] for L in g]), np.array([g[L]['cagr'] for L in g]), g


def vs_frontier(name, g, fr, extra=""):
    s = stats(g); L = np.interp(-s['max_dd'], fr[0], fr[1])
    print(f"  {name:28s} {fs(g)} | IS {fs(g[IS])} | OOS {fs(g[OOSE])} | lev same DD {L * 100:6.2f} edge {(s['cagr'] - L) * 100:+.2f}{extra}", flush=True)


def exp_session(x):
    return sess[min(sess.searchsorted(pd.Timestamp(x), side='right') - 1, len(sess) - 1)]


def chain(d, right, exp):
    s = t.surface(d, right, bt.rate.get(d, 0))
    return s[s.expiration == exp] if s is not None else None


def near(d, right, exp, k):
    s = chain(d, right, exp)
    return None if s is None or s.empty else s.strike.iloc[(s.strike - k).abs().argmin()]


def leg_book(entries):
    """entries: (day, exp, [(right, strike, qty)], scale). Daily P&L as a share of wheel equity: legs bought at the ask,
    sold at the bid, marked at liquidation value (longs bid, shorts ask, last mark if no quote), intrinsic at expiry;
    scale = the legs' share count, so P&L x scale / equity is a return. Also per entry (day, cash flow, expiry payoff)."""
    r, per = pd.Series(0.0, sess), []
    for d, exp, legs, scale in entries:
        xs = exp_session(exp)
        if xs <= d:
            continue
        c = chain(d, legs[0][0], exp)
        q0 = [c[c.strike == k] for _, k, _ in legs]
        if any(m.empty for m in q0):
            continue
        cf = -sum(q * (m.ask.iloc[0] if q > 0 else m.bid.iloc[0]) for (_, _, q), m in zip(legs, q0))
        prev, marks = 0.0, {}
        for day in sess[(sess >= d) & (sess <= xs)]:
            if day == xs and pd.Timestamp(exp) <= sess[-1]:   # expiry past the data end: last mark, not intrinsic
                v = sum(q * max((k - S[day]) if right == 'P' else (S[day] - k), 0) for right, k, q in legs)
            else:
                v, c = 0.0, chain(day, legs[0][0], exp)
                for right, k, q in legs:
                    m = c[c.strike == k] if c is not None else []
                    marks[k] = (m.bid.iloc[0] if q > 0 else m.ask.iloc[0]) if len(m) else marks.get(k, 0.0)
                    v += q * marks[k]
            r[day] += scale * (cf + v - prev) / E[day]; prev = cf + v
        per.append((d, cf, v))
    return r, per


def with_overlay(r, e=None):
    e = E if e is None else e
    return e.iloc[0] * (1 + e.pct_change().fillna(0) + r).cumprod()


def t_parity():
    D = pd.Series(t.divs, dtype=float).sort_index()   # ind.adj is split-only adjusted, so it carries no dividend gap
    rows = []
    for f, kind, k, pbid, exp in [l for l in LOG if l[1] == 'sold P']:
        c = chain(f, 'C', exp); m = c[c.strike == k] if c is not None else []
        if not len(m):
            continue
        T = (pd.Timestamp(exp) - f).days / 365; r = bt.rate.get(f, 0)
        div = D[(D.index > f) & (D.index <= pd.Timestamp(exp))].sum()
        csp = k / (1 + r * T) - pbid
        bw = S[f] + 0.01 + 0.0035 - m.bid.iloc[0] - div
        mid_csp = k / (1 + r * T) - (chain(f, 'P', exp).query('strike == @k').pipe(lambda x: (x.bid + x.ask).iloc[0] / 2))
        mid_bw = S[f] - (m.bid.iloc[0] + m.ask.iloc[0]) / 2 - div
        n = int(E[f] // (k * 100))
        ex = D[(D.index > f) & (D.index <= pd.Timestamp(exp)) & (D > 0)].index
        early = False
        if len(ex):
            pv = sess[sess.searchsorted(ex[0]) - 1]; cq = chain(pv, 'C', exp); cm = cq[cq.strike == k] if cq is not None else []
            early = S[pv] > k and len(cm) and cm.ask.iloc[0] - (S[pv] - k) < D[ex[0]]
        rows.append(dict(day=f, adv=bw - csp, bps=(bw - csp) / k * 1e4, early=bool(early), adv_mid=mid_bw - mid_csp, div=div, ret=max(bw - csp, 0) * 100 * n / E[f],
                         ret_bw=max(csp - bw, 0) * 100 * n / E[f]))
    x = pd.DataFrame(rows).set_index('day')
    print(f"parity: {len(x)} put sales with a same-strike call quote; adv = buy-write cost - CSP cost per share (>0: CSP cheaper)")
    print(f"  executable: mean {x.adv.mean():+.4f}$  median {x.adv.median():+.4f}$  ({x.bps.mean():+.2f} bp of strike)  CSP cheaper {np.mean(x.adv > 0) * 100:.0f}%; "
          f"early-exercise risk (call ITM before ex-div, time value < div): {x.early.sum()}")
    print(f"  mid: mean {x.adv_mid.mean():+.4f}  median {x.adv_mid.median():+.4f}; windows with an ex-dividend: {(x['div'] > 0).sum()}")
    print(f"  pick the cheaper package every time: +{x.ret_bw.sum() / YRS * 100:.3f} pt/yr from buy-writes where cheaper "
          f"({(x.adv < 0).sum()} trades), CSP already captures +{x.ret.sum() / YRS * 100:.3f} pt/yr vs always buy-write")
    print("  by year mean adv:", x.adv.groupby(x.index.year).mean().round(4).to_dict())


def t_spread():
    fr = frontier()
    print("leverage frontier:", "  ".join(f"{L} {fr[2][L]['cagr'] * 100:.2f}/{fr[2][L]['max_dd'] * 100:.2f}" for L in fr[2]))
    vs_frontier("wheel", E, fr)
    calls = [l for l in LOG if l[1] == 'sold C']
    for hi, lo in ((0.03, 0.06), (0.02, 0.05), (0.05, 0.08)):
        ent = []
        for f, _, _, _, exp in calls:
            a, b = near(f, 'P', exp, S[f] * (1 - hi)), near(f, 'P', exp, S[f] * (1 - lo))
            if a is not None and b is not None and b < a:
                ent.append((f, exp, [('P', a, -1), ('P', b, 1)], E[f] / S[f]))
        for k in (1, 2):
            r, per = leg_book([(d, x, l, s * k) for d, x, l, s in ent])
            p = pd.DataFrame(per, columns=['d', 'cf', 'pnl'])
            worst = r.min() * 100
            vs_frontier(f"call days {hi:.0%}/{lo:.0%} x{k}", with_overlay(r), fr,
                        f" | n {len(p)} credit {p.cf.mean():+.3f} net {(p.cf + p.pnl).mean():+.3f} expiry liability {(p.pnl < 0).sum()} losers {(p.cf + p.pnl < 0).sum()} worst day {worst:+.2f}%")


def t_spread2():
    """#2 explored: same put spread on the call-sale days (21) vs every call-signal day (held or not), signal days while
    not holding, and every day (unconditional); back to back, ~dte-day expiry. Per-trade net % of spot and overlay edge."""
    fr = frontier()
    held = pd.Series(False, sess)
    for l in LOG:
        if l[1] == 'assigned':
            held[l[0]:] = True
        elif l[1] == 'called away':
            held[pd.Timestamp(l[0]) + pd.Timedelta(days=1):] = False
    sig = CALLS.reindex(sess).fillna(False)
    sale = {f: pd.Timestamp(exp) for f, _, _, _, exp in [l for l in LOG if l[1] == 'sold C']}
    sets = {"call sales": pd.Series(sess.isin(list(sale)), sess), "signal days": sig, "signal, not held": sig & ~held,
            "every day": pd.Series(True, sess)}
    for dte in (7, 14):
        for hi, lo in ((0.03, 0.06), (0.05, 0.08)):
            for nm, m in sets.items():
                ent, busy = [], sess[0] - pd.Timedelta(days=1)
                for d in sess[m.values]:
                    if d <= busy:
                        continue
                    s = t.surface(d, 'P', bt.rate.get(d, 0))
                    if s is None or s.empty:
                        continue
                    exp = sale[d] if nm == "call sales" and dte == 7 else s.expiration.iloc[(s.dte - dte).abs().argmin()]
                    a, b = near(d, 'P', exp, S[d] * (1 - hi)), near(d, 'P', exp, S[d] * (1 - lo))
                    if a is not None and b is not None and b < a and exp_session(exp) > d:
                        ent.append((d, exp, [('P', a, -1), ('P', b, 1)], E[d] / S[d])); busy = exp_session(exp)
                r, per = leg_book(ent)
                p = pd.DataFrame(per, columns=['d', 'cf', 'pnl']).set_index('d')
                net = (p.cf + p.pnl) / S.reindex(p.index) * 100
                yr = net.groupby(net.index.year).agg(['count', 'sum']).round(2)
                print(f" {dte:2d}d {hi:.0%}/{lo:.0%} {nm:17s} n {len(net):3d} net/trade {net.mean():+.3f}% t {net.mean() / net.std() * len(net) ** .5:+.2f} "
                      f"win {np.mean(net > 0) * 100:.0f}% worst {net.min():+.2f}% drop-best mean {net.drop(net.idxmax()).mean():+.3f}% | IS {net[IS].mean():+.3f} OOS {net[OOS].mean():+.3f}")
                print("     by year n/sum%:", {y: (int(c), s_) for y, (c, s_) in yr.iterrows()})
                for k in (1, 2):
                    vs_frontier(f"   x{k}", with_overlay(r * k), fr)


def t_fly():
    fr = frontier(); vs_frontier("wheel", E, fr)
    ent = []
    for f, _, k, _, exp in [l for l in LOG if l[1] == 'sold P']:
        s = [near(f, 'P', exp, S[f] * (1 - x)) for x in (0.02, 0.05, 0.08)]
        if None not in s and s[0] > s[1] > s[2]:
            ent.append((f, exp, [('P', s[0], 1), ('P', s[1], -2), ('P', s[2], 1)], E[f] / k))
    for q in (0.5, 1, 2):
        r, per = leg_book([(d, x, l, s * q) for d, x, l, s in ent])
        p = pd.DataFrame(per, columns=['d', 'cf', 'pnl'])
        if q == 1:
            spot = np.array([S[d] for d in p.d])
            print(f"  fly: n {len(p)}  paid on {(p.pnl > 0).sum()}  payoff mean {(p.pnl / spot).mean() * 100:.3f}% spot  "
                  f"cost mean {(-p.cf / spot).mean() * 100:.3f}% spot  net/trade {((p.pnl + p.cf) / spot).mean() * 100:+.3f}%")
        vs_frontier(f"butterfly x{q}", with_overlay(r), fr)


def t_stress():
    fr = frontier(); vs_frontier("wheel", E, fr)
    shock = {}
    for d in sess:
        s = t.surface(d, 'P', bt.rate.get(d, 0))
        row = pick(s, 0.20, 7, (0.10, 0.30), bt.cfg.costs) if s is not None else None
        if row is not None:
            p1 = vol.bs_price(S[d] * 0.95, row.strike, max(row['T'] - 1 / 365, 1 / 365), row.iv + 0.08, 'P', bt.rate.get(d, 0))
            shock[d] = (p1 - row.bid) / row.strike           # stress loss per $ of cash securing the put
    sh = pd.Series(shock)
    print(f"  stress loss per $ secured: median {sh.median() * 100:.2f}%  p10 {sh.quantile(.1) * 100:.2f}%  p90 {sh.quantile(.9) * 100:.2f}%")
    for b in (0.02, 0.03, 0.04, 0.05):
        lev = (b / sh).clip(0.25, 2.0)
        vs_frontier(f"budget {b:.0%} (mean lev {lev.mean():.2f})", W(lev=lev)[0], fr)


def t_corr():
    c1, c3, vx = (tv.bars(f"CBOE:{x}", "D").close.rename(x) for x in ("COR1M", "COR3M", "VXN"))
    rows = []
    for f, _, k, b, exp in [l for l in LOG if l[1] == 'sold P']:
        xs = exp_session(exp); prev = sess[max(sess.searchsorted(f) - 1, 0)]
        if pd.Timestamp(exp) > sess[-1]:     # still open at the data end: no hold-to-expiry P&L
            continue
        rows.append(dict(day=f, pnl=(b - max(k - S[xs], 0)) / k, lost=S[xs] < k, cor1=c1.asof(prev), cor3=c3.asof(prev), vxn=vx.asof(prev)))
    x = pd.DataFrame(rows).dropna()
    print(f"corr: {len(x)} puts, hold-to-expiry P&L % strike: mean {x.pnl.mean() * 100:+.3f}  loss rate {x.lost.mean() * 100:.1f}%")
    for cols in (["vxn"], ["cor1"], ["cor3"], ["vxn", "cor1"], ["vxn", "cor3"]):
        A = np.column_stack([np.ones(len(x))] + [(x[c] - x[c].mean()) / x[c].std() for c in cols])
        beta, res, *_ = np.linalg.lstsq(A, x.pnl.to_numpy(), rcond=None)
        e = x.pnl.to_numpy() - A @ beta; se = np.sqrt(np.diag(np.linalg.inv(A.T @ A)) * (e @ e) / (len(x) - A.shape[1]))
        r2 = 1 - (e @ e) / ((x.pnl - x.pnl.mean()) ** 2).sum()
        print(f"  pnl ~ {'+'.join(cols):9s} R2 {r2:.3f}  " + "  ".join(f"{c} b {bb * 100:+.3f} t {bb / ss:+.2f}" for c, bb, ss in zip(cols, beta[1:], se[1:])))
    for c in ("vxn", "cor1"):
        q = pd.qcut(x[c], 5, labels=False)
        print(f"  {c} quintile loss rate %:", (x.lost.groupby(q).mean() * 100).round(1).tolist(), " mean pnl %:", (x.pnl.groupby(q).mean() * 100).round(3).tolist())
    fr = frontier(); vs_frontier("wheel", E, fr)
    z = (c1 - c1.rolling(252, min_periods=60).mean()) / c1.rolling(252, min_periods=60).std()
    z.index = pd.DatetimeIndex(z.index).tz_localize(None).normalize()     # TV bars carry a time of day
    print(f"  COR1M z on {z.shift(1).reindex(sess).notna().sum()} of {len(sess)} sessions")
    for a in (0.25, 0.5):
        for sgn, nm in ((-1, "less when COR high"), (1, "more when COR high")):
            lev = (1 + sgn * a * z.shift(1)).clip(0.5, 1.5).reindex(sess).fillna(1.0)
            vs_frontier(f"{nm} a{a}", W(lev=lev)[0], fr)


def t_cad():
    fx = data.fred("DEXCAUS").reindex(sess, method="ffill")       # CAD per USD
    cu = 1 / fx                                                   # USD per CAD: the CME future's direction
    rv = np.log(cu).diff().rolling(21).std() * np.sqrt(252) * 1.1
    base = E * fx
    print(f"cad: corr(wheel USD daily, USDCAD daily) {E.pct_change().corr(fx.pct_change()):+.3f}")
    print(f"  wheel in CAD {fs(base)} | IS {fs(base[IS])} | OOS {fs(base[OOSE])}")
    months = sess.to_series().groupby(sess.to_period('M')).first()
    for h in (0.25, 0.5, 1.0):
        for up in (0.02, 0.03):
            pnl = pd.Series(0.0, sess)
            for a, b in zip(months.iloc[:-1], months.iloc[1:]):
                s0, v, T = cu[a], rv[a], (b - a).days / 365
                if not np.isfinite(v):
                    continue
                k1, k2 = s0, s0 * (1 + up)
                prem = vol.bs_price(s0, k1, T, v, 'C') - vol.bs_price(s0, k2, T, v, 'C') + 0.0002   # + spread
                units = h * E[a] * fx[a]                         # CAD notional = h x wheel equity
                pay = min(max(cu[b] - k1, 0), k2 - k1)
                pnl[b] += units * (pay - prem) * fx[b]          # USD per CAD x CAD units, back to CAD
            g = base + pnl.cumsum()
            print(f"  h {h:.2f} ATM/+{up:.0%} {fs(g)} | IS {fs(g[IS])} | OOS {fs(g[OOSE])}")


def t_placebo(n=100):
    puts = []
    for i, l in enumerate(LOG):
        if l[1] != 'sold P':
            continue
        f, k, b, exp = l[0], l[2], l[3], l[4]
        end = exp_session(exp)
        nxt = next((m[0] for m in LOG[i + 1:] if m[1] in ('rolled', 'assigned') or m[1].startswith('sold')), None)
        puts.append((pd.Timestamp(f), min(end, pd.Timestamp(nxt)) if nxt is not None else end, k, b, exp))
    rolled = {pd.Timestamp(l[0]) for l in LOG if l[1] == 'rolled'}
    st = []
    for f, end, k, b, exp in puts:
        for d in sess[(sess >= f) & (sess <= end)]:
            c = chain(d, 'P', exp); m = c[c.strike == k] if c is not None else []
            if len(m) and m.ask.iloc[0] < b and d < exp_session(exp):
                st.append(dict(day=d, left=(pd.Timestamp(exp) - d).days, dist=S[d] / k - 1, roll=d in rolled))
    x = pd.DataFrame(st).set_index('day')
    x['b'] = pd.cut(x.left, [-1, 2, 4, 99]).astype(str) + pd.qcut(x.dist, 3, labels=False).astype(str)
    p = x.groupby('b').roll.mean(); x['p'] = x.b.map(p)
    print(f"placebo: in-profit put days {len(x)}, actual rolls {x.roll.sum()} (log {len(rolled)}); p by bucket:", p.round(3).to_dict())
    pall = x.roll.mean()
    pday = x.p.reindex(sess).fillna(pall)
    base, noroll = stats(E), stats(W(roll=False)[0])
    print(f"  +roll {fs(E)}   no roll {fs(W(roll=False)[0])}")
    rng = np.random.default_rng(7); res = []
    for _ in range(n):
        sig = pd.Series(rng.random(len(sess)) < pday.to_numpy(), sess)
        e, lg = W(roll=False, roll_sig=sig)
        s = stats(e); res.append((s['cagr'], s['sharpe'], s['max_dd'], sum(l[1] == 'rolled' for l in lg)))
    r = pd.DataFrame(res, columns=['cagr', 'sharpe', 'dd', 'rolls'])
    print(f"  random rolls x{n}: cagr {r.cagr.mean() * 100:.2f} (p5 {r.cagr.quantile(.05) * 100:.2f} p95 {r.cagr.quantile(.95) * 100:.2f}) "
          f"sharpe {r.sharpe.mean():.2f} (p95 {r.sharpe.quantile(.95):.2f}) dd {r.dd.mean() * 100:.2f} rolls {r.rolls.mean():.0f}")
    print(f"  +roll beats placebo: cagr p {np.mean(r.cagr >= base['cagr']):.3f}  sharpe p {np.mean(r.sharpe >= base['sharpe']):.3f}  dd p {np.mean(r.dd >= base['max_dd']):.3f}")


def t_replay():
    base = stats(E)['cagr']; out = []
    for j, l in enumerate(LOG):
        if l[1] not in ('sold P', 'sold C', 'rolled'):
            continue
        d = pd.Timestamp(l[0]); i = sess.searchsorted(d); block = sess[max(i - 1, 0):i + 1]
        if l[1] == 'rolled':
            e = W(roll=pd.Series(~sess.isin([d]), sess))[0]
        elif l[1] == 'sold P':
            e = W(puts=PUTS & ~PUTS.index.isin(block))[0]
        else:
            e = W(calls=CALLS & ~CALLS.index.isin(block))[0]
        out.append(dict(day=d, kind=l[1], d_cagr=(stats(e)['cagr'] - base) * 100, d_end=e.iloc[-1] / E.iloc[-1] - 1))
    x = pd.DataFrame(out)
    _tmp = str('engine/.cache/wheel_replay.csv') + ".tmp"
    x.to_csv(_tmp, index=False)
    os.replace(_tmp, 'engine/.cache/wheel_replay.csv')
    print(f"replay: {len(x)} orders; base cagr {base * 100:.2f}")
    print("  d_cagr pts by kind:", x.groupby('kind').d_cagr.describe()[['mean', 'min', '50%', 'max']].round(2).to_string().replace('\n', '\n    '))
    print(f"  |d_cagr| > 1 pt: {(x.d_cagr.abs() > 1).sum()}, > 0.5: {(x.d_cagr.abs() > 0.5).sum()}, > 0.1: {(x.d_cagr.abs() > 0.1).sum()}")
    print("  worst 8:\n   ", x.nsmallest(8, 'd_cagr').round(2).to_string(index=False).replace('\n', '\n    '))
    print("  best 8:\n   ", x.nlargest(8, 'd_cagr').round(2).to_string(index=False).replace('\n', '\n    '))


if __name__ == "__main__":
    print(f"final wheel {fs(E)} | IS {fs(E[IS])} | OOS {fs(E[OOSE])}; {sum(l[1] == 'sold P' for l in LOG)} puts, "
          f"{sum(l[1] == 'sold C' for l in LOG)} calls, {sum(l[1] == 'rolled' for l in LOG)} rolls", flush=True)
    for a in sys.argv[1:]:
        globals()[f"t_{a}"]()
