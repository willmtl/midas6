"""Risk meter (user 2026-12-19): the event_onset cascade as context, not a trade rule. Six non-war families of early (half-size)
triggers (GPR kept in FAM for event_onset only); the meter = families with an onset in the last 20 sessions. Chart: QQQ close, background by meter level,
one lane per family showing its 20-session active window, odds per level on QQQ 1999+, computed by odds().
  deck-stack exec backend -- env PYTHONPATH=.pylib python -W ignore -m engine.experiments.risk_meter
  add --refresh to re-download the inputs (cached parquets are otherwise never updated).
Writes engine/reports/risk_meter.html."""
import os
import html
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import yfinance as yf
from engine import data
from engine.regimes import frame
from engine.themes import first, prices, probs

if "--refresh" in sys.argv:  # drop the meter's cached inputs so they are fetched again
    for f in ("QQQ", "VIX", "DX_Y_NYB", "JPY=X", "tnx", "hyg_ief", "prices", "daily"):
        (data.ROOT / "gpr" / f"{f}.parquet").unlink(missing_ok=True)
df, ev, p = frame()
yc = lambda t, start: data._cached(f"gpr/{t.strip('^=').replace('-', '_').replace('.', '_')}", lambda: yf.download(
    t, start=start, auto_adjust=True, progress=False)[["Close"]].droplevel(1, axis=1))["Close"].dropna()  # same cache as themes
vix, dxy, jpy = yc("^VIX", "1990-01-01"), yc("DX-Y.NYB", "1985-01-01"), yc("JPY=X", "1996-01-01")
tnx = data._cached("gpr/tnx", lambda: None)["Close"].dropna()
hy = data._cached("gpr/hyg_ief", lambda: None)
hy = (hy.HYG / hy.IEF).dropna()
oil = prices()["oil"].dropna()
vj = vix.reindex(jpy.index, method="ffill")
FAM = {"credit HYG/IEF 20d": (hy.pct_change(20) <= -.05, hy.pct_change(20) <= -.025),
       "yen USDJPY 10d + VIX": ((jpy.pct_change(10) <= -.04) & (vj >= 25), (jpy.pct_change(10) <= -.02) & (vj >= 20)),
       "VIX 1d jump": (vix.pct_change() >= .5, vix.pct_change() >= .25),
       "dollar DXY 20d": (dxy.pct_change(20) >= .04, dxy.pct_change(20) >= .02),
       "yield 10y 20d": (tnx.diff(20) >= .5, tnx.diff(20) >= .25),
       "oil 20d": (oil.pct_change(20) >= .25, oil.pct_change(20) >= .125),
       "GPR news z": (df.gpr_z > 2.5, df.gpr_z > 1.5)}
on = {lab: first(e.shift(1)) for lab, (_, e) in FAM.items()}
hit = pd.DataFrame({lab: pd.Series(1, p.index[np.unique(p.index.searchsorted(ds[ds <= p.index[-1]]))]).reindex(p.index, fill_value=0) for lab, ds in on.items()})   # onsets on non-US sessions move to the next one
METER = [c for c in FAM if not c.startswith("GPR")]  # user: war news is one-of-a-kind; the meter tracks the non-war families


def odds(px, W=20):
    """Per level on onset days 1997+ (as event_onset part C): n, full event within 30d %, 40d P up %, 40d P dip 5% %."""
    m = hit[METER]
    k = m.rolling(W).max().sum(axis=1)["1997":]
    new = m.loc[k.index].sum(axis=1) > 0
    fu = pd.DatetimeIndex(sorted({d for c in METER for d in first(FAM[c][0].shift(1)) if d >= k.index[0]}))
    fu = fu[np.r_[True, np.diff(fu.values) > np.timedelta64(30, "D")]]
    row = lambda ds: probs(px["1997":].to_frame("x"), ds).set_index("h").loc[40, ["P up %", "P dip 5% %"]].round(1).tolist()
    out = {0: ("base", "-", *row(None))}
    for L in (1, 2, 3):
        ds = k.index[new & (k == L if L < 3 else k >= 3)]
        out[L] = (len(ds), round(np.mean([((fu > d) & (fu <= d + pd.Timedelta(days=30))).any() for d in ds]) * 100), *row(ds))
    return out


RULE = {  # family: (early trigger that counts, full event, value at the last close)
    "credit HYG/IEF 20d": ("HYG/IEF falls 2.5%+ in 20 sessions", "5%+", lambda: f"{hy.pct_change(20).iloc[-1]:+.1%}"),
    "yen USDJPY 10d + VIX": ("USDJPY falls 2%+ in 10 sessions with VIX 20+", "4%+ with VIX 25+",
                             lambda: f"{jpy.pct_change(10).iloc[-1]:+.1%}, VIX {vix.iloc[-1]:.1f}"),
    "VIX 1d jump": ("VIX up 25%+ in one day", "50%+", lambda: f"{vix.pct_change().iloc[-1]:+.1%} (VIX {vix.iloc[-1]:.1f})"),
    "dollar DXY 20d": ("DXY up 2%+ in 20 sessions", "4%+", lambda: f"{dxy.pct_change(20).iloc[-1]:+.1%}"),
    "yield 10y 20d": ("10y yield up 0.25+ pt in 20 sessions", "0.5+ pt", lambda: f"{tnx.diff(20).iloc[-1]:+.2f} pt"),
    "oil 20d": ("oil up 12.5%+ in 20 sessions", "25%+", lambda: f"{oil.pct_change(20).iloc[-1]:+.1%}"),
    "GPR news z": ("war news index z 1.5+ vs past year (not counted)", "z 2.5+", lambda: f"z {df.gpr_z.dropna().iloc[-1]:+.2f}")}
LVL = {0: ("#ffffff", "0 calm"), 1: ("#fff3c4", "1 watch"), 2: ("#ffd8a8", "2 elevated"), 3: ("#ffb3b3", "3+ high")}
COL = ["#d62728", "#9467bd", "#ff7f0e", "#2ca02c", "#1f77b4", "#8c564b", "#e377c2"]


def chart(q, hit=hit, W=20, ODDS=None, w=1100, top=380, lane=16, pad=55):
    act = hit.rolling(W, min_periods=1).max().reindex(q.index).fillna(0)
    lvl = act[[c for c in act if c in METER or c not in FAM]].sum(axis=1).clip(upper=3).astype(int)  # GPR drawn, not counted
    n, lo, hi = len(q), q.min() * .97, q.max() * 1.02
    X = lambda i: pad + i * (w - 2 * pad) / (n - 1)
    Y = lambda v: 15 + (hi - v) / (hi - lo) * (top - 30)
    h = top + 20 + lane * hit.shape[1] + 30
    out = []
    for i in range(n):  # meter background, one column per session
        if lvl.iloc[i]: out.append(f'<rect x="{X(i - .5):.1f}" y="15" width="{X(1) - X(0) + .3:.1f}" height="{top - 30}" fill="{LVL[lvl.iloc[i]][0]}"/>')
    for v in range(int(lo // 50 + 1) * 50, int(hi), 50):
        out.append(f'<line x1="{pad}" x2="{w - pad}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#eee"/><text x="4" y="{Y(v) + 4:.1f}" font-size="11" fill="#666">{v}</text>')
    tick = (lambda d: d.month) if n < 800 else (lambda d: d.year)  # month labels up to ~3 years, then years
    for i, d in enumerate(q.index):
        if i == 0 or tick(d) != tick(q.index[i - 1]):
            out.append(f'<line x1="{X(i):.1f}" x2="{X(i):.1f}" y1="15" y2="{h - 25}" stroke="#eee"/><text x="{X(i) + 2:.1f}" y="{h - 12}" font-size="10" fill="#666">{d.strftime('%b %y' if n < 800 else '%Y')}</text>')
    out.append('<polyline fill="none" stroke="#222" stroke-width="1.4" points="' + ' '.join(f'{X(i):.1f},{Y(v):.1f}' for i, v in enumerate(q.values)) + '"/>')
    last = pd.DataFrame({c: pd.Series(hit.index.where(hit[c] > 0), hit.index).ffill() for c in hit}).reindex(q.index, method="ffill")
    dd = q / q.rolling(250, min_periods=1).max() - 1
    nxt = q[::-1].rolling(40, min_periods=1).min()[::-1].shift(-1) / q - 1  # hindsight: worst close in the next 40 sessions
    for i, d in enumerate(q.index):  # hover column per session: the meter as it stood at that close
        on_ = "; ".join(f"{c.split()[0]} since {last[c].iloc[i]:%Y-%m-%d}" + ("" if c in METER else " (not counted)") for c in hit if act[c].iloc[i]) or "none"
        t = (f"{d:%Y-%m-%d}  QQQ {q.iloc[i]:.2f}  ({dd.iloc[i]:+.1%} vs 1y high)\nlevel {LVL[lvl.iloc[i]][1]}"
             f" | 40d P dip 5% {ODDS[lvl.iloc[i]][3]}%\nactive: {on_}" + (f"\nhindsight, worst next 40d: {nxt.iloc[i]:+.1%}" if pd.notna(nxt.iloc[i]) else ""))
        out.append(f'<rect x="{X(i - .5):.1f}" y="15" width="{X(1) - X(0) + .3:.1f}" height="{h - 40}" fill="transparent"><title>{html.escape(t)}</title></rect>')
    for j, lab in enumerate(hit):
        ds = hit.index[hit[lab] > 0]
        y0 = top + 20 + lane * j
        out.append(f'<text x="{w - pad + 4}" y="{y0 + 11}" font-size="10" fill="{COL[j]}">{html.escape(lab.split()[0] + ('' if lab in METER else ' (not counted)'))}</text>')
        a = act[lab].values
        for i in range(n):
            if a[i]: out.append(f'<rect x="{X(i - .5):.1f}" y="{y0}" width="{X(1) - X(0) + .3:.1f}" height="{lane - 4}" fill="{COL[j]}" opacity=".35"/>')
        for d in ds:
            if q.index[0] <= d <= q.index[-1]:
                i = q.index.searchsorted(d)
                t = html.escape(f"{lab} onset {d:%Y-%m-%d}, QQQ {q.iloc[i]:.2f} ({dd.iloc[i]:+.1%} vs 1y high), active until ~{q.index[min(i + W - 1, n - 1)]:%Y-%m-%d}")
                out.append(f'<circle cx="{X(i):.1f}" cy="{Y(q.iloc[i]):.1f}" r="5" fill="{COL[j]}" stroke="#fff"><title>{t}</title></circle>'
                           f'<line x1="{X(i):.1f}" x2="{X(i):.1f}" y1="{Y(q.iloc[i]):.1f}" y2="{y0}" stroke="{COL[j]}" stroke-dasharray="2,3" opacity=".5"/>')
    return f'<svg viewBox="0 0 {w} {h}" width="100%" font-family="sans-serif">{"".join(out)}</svg>', lvl, act


if __name__ == "__main__":
    q = yc("QQQ", "1999-01-01")
    ODDS = odds(q)
    q = q[q.index >= q.index[-1] - pd.DateOffset(years=2)]
    svg, lvl, act = chart(q, ODDS=ODDS)
    k = int(act[METER].iloc[-1].sum())
    now = [lab for lab in METER if act[lab].iloc[-1]]
    row = ODDS[min(k, 3)]
    legend = " ".join(f'<span style="background:{c};padding:2px 8px;border:1px solid #ccc">{t}</span>' for c, t in LVL.values())
    tbl = "".join(f"<tr><td>{LVL[i][1]}</td>" + "".join(f"<td>{v}</td>" for v in r) + "</tr>" for i, r in ODDS.items())
    end = lambda d: d + pd.offsets.BDay(19)  # 20th session, holidays ignored
    fam = "".join(f"<tr><td style='text-align:left'>{html.escape(c)}</td><td style='text-align:left'>{html.escape(r)}</td><td>{f}</td><td>{v()}</td>"
                  f"<td>{on[c][-1]:%Y-%m-%d}</td><td>{'<b>now: ' if act[c].iloc[-1] else ''}~{e:%Y-%m-%d}</td></tr>"
                  for c, (r, f, v) in RULE.items() for e in [end(on[c][-1])])
    out = Path(__file__).parents[1] / "reports" / "risk_meter.html"
    _tmp = out.with_name(out.name + ".tmp")
    _tmp.write_text(f"""<html><head><meta charset="utf-8"><title>Risk meter</title><style>body{{font-family:sans-serif;margin:20px}}
table{{border-collapse:collapse}}td,th{{border:1px solid #ccc;padding:3px 10px;text-align:right}}</style></head><body>
<h2>Risk meter on QQQ: {k} families active ({LVL[min(k, 3)][1].split()[1]}) at {q.index[-1]:%Y-%m-%d}</h2>
<p>Active: {html.escape(', '.join(now) or 'none')}. 40d P dip 5% {row[3]}% vs {ODDS[0][3]}% base; P up {row[2]}% vs {ODDS[0][2]}%. War news (GPR) drawn as a lane but not counted: one-of-a-kind.
Context only: every trade rule on the meter was refuted (cash, puts, dip-buy, VIX-peak switch).</p>
<p>{legend} &nbsp; dots = early onset (GPR = war news, shown only) (hover for date), lanes = each family's 20-session active window</p>{svg}
<h3>How the meter works</h3>
<ol><li>Each family has an early trigger (half the size of its full event). The first trigger day, at least 30 calendar days
after that family's previous one, is an <b>onset</b>, dated the next session (no look-ahead).</li>
<li>An onset keeps its family <b>active for 20 sessions</b>; a new trigger inside the 30 days does not restart it.</li>
<li><b>Level = number of active families</b> (war news drawn, not counted): 0 calm, 1 watch, 2 elevated, 3+ high.
Background colour = level. Level drops when a family's 20 sessions run out.</li></ol>
<table><tr><th>family</th><th>early trigger (counts)</th><th>full event</th><th>last close</th><th>last onset</th><th>active until</th></tr>{fam}</table>
<h3>Odds by level (QQQ 1999+, from the onset day)</h3><table><tr><th>level</th><th>n</th><th>full event in 30d %</th>
<th>40d P up %</th><th>40d P dip 5% %</th></tr>{tbl}</table></body></html>""")
    os.replace(_tmp, out)
    print(f"{k} active {now} -> {out}")
