"""List 12 ideas 82/85/88/90: ETF option spreads on shared triggers, 16:15 EOD chains (ask to open, bid to close; intrinsic at expiry).
Spread return = exit value / debit - 1 (equal premium). IS 2020-2022, OOS 2023+. Events = first trigger day, then 10 sessions off.
  90 KRE vs XLF put spreads after SPY 5d <= -3%.
  88 stocks and bonds both fall (QQQ 5d <= -2% and TLT 5d <= -2%): QQQ put spread, GLD call spread, UUP shares (no UUP chain);
     inflation shock when 10y breakeven (T10YIE) rose over the 5d, else liquidity shock.
  82 XOP lags XLE by >= 3% over 5d while WTI (DCOILWTICO) rose >= 3%: XOP call + XLE put spread pair vs long XOP / short XLE shares.
  85 DJIA splits (AAPL 2020-08-31, WMT 2024-02-26): DIA vs SPY ATM straddle price / spot, -5..+5 sessions."""
import numpy as np
import pandas as pd

from engine import data

H = 10   # holding sessions


def px(tk):
    s = data.bars(tk, "2019-06-01").close
    s.index = pd.DatetimeIndex(s.index).tz_localize(None).normalize()
    return s


_CH = {}


def chain(tk):
    if tk not in _CH:
        ch = pd.concat([data.chain_eod(tk, y) for y in range(2020, 2027)])
        _CH[tk] = dict(tuple(ch.groupby("date")))
    return _CH[tk]


def opt(tk, d, k, right, exp, side, s_now):
    """Price of one option on day d: ask if side=buy, bid if sell; intrinsic once expired."""
    if exp <= d:
        return max((s_now - k) if right == "C" else (k - s_now), 0)
    G = chain(tk).get(d)
    if G is None:
        return None
    r = G[(G.right == right) & (G.expiration == exp) & (G.strike == k)]
    if r.empty:
        return None
    v = r.ask.iloc[0] if side == "buy" else r.bid.iloc[0]
    return v if v > 0 or side == "sell" else None


def spread(tk, d0, d1, m1, m2, right, dte=30):
    """Buy m1 x spot, sell m2 x spot, expiry nearest dte (>= H sessions out); return on debit at d1."""
    S = px(tk)
    G = chain(tk).get(d0)
    if G is None:
        return None
    s0, s1 = S.asof(d0), S.asof(d1)
    ex = sorted(e for e in G.expiration.unique() if (e - d0).days >= 16)
    if not ex:
        return None
    exp = min(ex, key=lambda e: abs((e - d0).days - dte))
    g = G[(G.right == right) & (G.expiration == exp) & (G.bid > 0)]
    if len(g) < 2:
        return None
    k1 = g.strike.iloc[(g.strike - m1 * s0).abs().argmin()]
    k2 = g.strike.iloc[(g.strike - m2 * s0).abs().argmin()]
    if k1 == k2:
        return None
    a, b = opt(tk, d0, k1, right, exp, "buy", s0), opt(tk, d0, k2, right, exp, "sell", s0)
    if a is None or b is None or a - b <= 0:
        return None
    c, e = opt(tk, d1, k1, right, exp, "sell", s1), opt(tk, d1, k2, right, exp, "buy", s1)
    if c is None or e is None:
        c, e = max((s1 - k1) if right == "C" else (k1 - s1), 0), max((s1 - k2) if right == "C" else (k2 - s2), 0) if False else None
        return None   # no closing quote: skip the event (intrinsic would ignore time value)
    return (c - e) / (a - b) - 1


def events(mask):
    out, last = [], None
    idx = mask.index
    for i, d in enumerate(idx):
        if mask.iloc[i] and (last is None or i - last >= H) and i + H < len(idx):
            out.append((d, idx[i + H]))
            last = i
    return out


def show(nm, r):
    r = pd.Series(r).dropna()
    for lab, sl in (("IS", slice(None, "2022-12-31")), ("OOS", slice("2023-01-01", None))):
        x = r[sl]
        if x.empty:
            print(f"  {nm:<28} {lab}: none")
            continue
        top = x.nlargest(2)
        print(f"  {nm:<28} {lab}: n {len(x):>2} median {x.median():+.2f} win {(x > 0).mean():.0%} sum {x.sum():+.2f} "
              f"best {top.iloc[0]:+.2f} ({top.index[0].date()}) sum ex-top2 {x.drop(top.index).sum():+.2f}")


sess = px("SPY").loc["2020-01-01":].index
r5 = lambda tk: px(tk).reindex(sess).pct_change(5)

print("== 90 KRE vs XLF put spreads, SPY 5d <= -3%")
E = events(r5("SPY") <= -0.03)
for tk in ("KRE", "XLF"):
    for m1, m2 in ((1.0, 0.92), (0.97, 0.90)):
        show(f"{tk} {m1}/{m2}", {d0: spread(tk, d0, d1, m1, m2, "P") for d0, d1 in E})
    show(f"{tk} shares (short)", {d0: -(px(tk).asof(d1) / px(tk).asof(d0) - 1) for d0, d1 in E})

print("== 88 stocks and bonds both fall: QQQ 5d <= -2% and TLT 5d <= -2%")
E = events((r5("QQQ") <= -0.02) & (r5("TLT") <= -0.02))
be = data.fred("T10YIE").squeeze()
be.index = pd.DatetimeIndex(be.index).tz_localize(None)
be = pd.to_numeric(be, errors="coerce").ffill()
infl = {d0: be.asof(d0) - be.asof(d0 - pd.Timedelta(days=7)) > 0 for d0, _ in E}
R = {"QQQ put 1.0/0.92": {d0: spread("QQQ", d0, d1, 1.0, 0.92, "P") for d0, d1 in E},
     "GLD call 1.0/1.06": {d0: spread("GLD", d0, d1, 1.0, 1.06, "C") for d0, d1 in E},
     "UUP shares x10": {d0: 10 * (px("UUP").asof(d1) / px("UUP").asof(d0) - 1) for d0, d1 in E}}
for nm, r in R.items():
    show(nm, r)
    s = pd.Series(r).dropna()
    for lab, want in (("inflation", True), ("liquidity", False)):
        x = s[[infl[d] == want for d in s.index]]
        print(f"    {lab:<10} n {len(x):>2} median {x.median():+.2f} win {(x > 0).mean():.0%}" if len(x) else f"    {lab} none")

print("== 82 XOP lags XLE >= 3% while WTI 5d >= +3%")
wti = px("USO")   # shortcut: USO stands in for WTI spot (FRED DCOILWTICO timed out); roll drift is small over 5d
wti.index = pd.DatetimeIndex(wti.index).tz_localize(None)
wti = wti.ffill().reindex(sess, method="ffill")
E = events(((r5("XOP") - r5("XLE")) <= -0.03) & (wti.pct_change(5) >= 0.03))
xc = {d0: spread("XOP", d0, d1, 1.0, 1.08, "C") for d0, d1 in E}
lp = {d0: spread("XLE", d0, d1, 1.0, 0.94, "P") for d0, d1 in E}
show("XOP call 1.0/1.08", xc)
show("XLE put 1.0/0.94", lp)
show("pair (half each)", {d: (xc[d] + lp[d]) / 2 for d in xc if xc[d] is not None and lp[d] is not None})
show("shares XOP-XLE", {d0: px("XOP").asof(d1) / px("XOP").asof(d0) - px("XLE").asof(d1) / px("XLE").asof(d0) for d0, d1 in E})
ctl = events(((r5("XOP") - r5("XLE")) <= -0.03))
show("control: lag, any oil", {d0: px("XOP").asof(d1) / px("XOP").asof(d0) - px("XLE").asof(d1) / px("XLE").asof(d0) for d0, d1 in ctl})


def straddle(tk, d):
    G, s = chain(tk).get(d), px(tk).asof(d)
    if G is None:
        return np.nan
    ex = sorted(e for e in G.expiration.unique() if (e - d).days >= 20)
    exp = min(ex, key=lambda e: abs((e - d).days - 30))
    g = G[G.expiration == exp]
    k = g.strike.iloc[(g.strike - s).abs().argmin()]
    m = g[g.strike == k]
    return ((m.bid + m.ask) / 2).sum() / s * np.sqrt(30 / (exp - d).days)


print("== 85 DJIA splits: 30d ATM straddle / spot (DIA minus SPY), sessions -5 / -1 / +1 / +5")
for tk_ev, day in (("AAPL 4:1", "2020-08-31"), ("WMT 3:1", "2024-02-26")):
    i = sess.get_indexer([pd.Timestamp(day)], method="bfill")[0]
    row = []
    for off in (-5, -1, 1, 5):
        d = sess[i + off]
        row.append(straddle("DIA", d) - straddle("SPY", d))
    print(f"  {tk_ev} {day}: " + " ".join(f"{v * 100:+.2f}" for v in row) + " (pct of spot)")
base = [straddle("DIA", d) - straddle("SPY", d) for d in sess[::21]]
print(f"  all months: median {np.nanmedian(base) * 100:+.2f}, sd of 10-session change "
      f"{np.nanstd(np.diff([straddle('DIA', d) - straddle('SPY', d) for d in sess[::10]])) * 100:.2f}")
