# Buy when the STH SOPR multiple crosses up through 1. Event study (fixed holds) and a trade rule (sell when it drops back below 1).
exec(open("test_k.py").read().split("\ndef latch(")[0])
px = P.reindex(idx)
def events(m, cool=30):
    up = (m > 1) & (m.shift(1) <= 1); ev, last = [], None
    for t in idx[up.fillna(False).values]:
        if last is None or (t - last).days > cool: ev.append(t)
        last = t
    return ev
def fwd(ev, H):
    out = []
    for t in ev:
        i = idx.get_loc(t) + 1
        if i + H < len(idx): out.append(px.iloc[i + H] / px.iloc[i] - 1)
    return np.array(out)
def trade(m, conf=0):   # buy next day after a cross up; sell when m < 1 - conf
    pos = pd.Series(np.nan, idx); pos[((m > 1) & (m.shift(1) <= 1)).fillna(False)] = 1; pos[(m < 1 - conf).fillna(False)] = 0
    return pos.ffill().fillna(0)
def run(pos):
    p_ = pos.shift(1).fillna(0); return p_ * r - p_.diff().abs().fillna(0) * .001, p_
for name, m, start in (('REAL multiple', mult, '2023-10-18'), ('PROXY multiple (2014+)', pm, '2014-01-01')):
    ev = [t for t in events(m) if t >= pd.Timestamp(start)]
    print(f"\n{name}: {len(ev)} crosses up through 1 (30-day cooldown): " + ', '.join(t.strftime('%Y-%m-%d') for t in ev[-12:]))
    for H in (30, 60, 90, 180):
        f = fwd(ev, H); rnd = px.shift(-H)[start:] / px[start:] - 1
        if len(f): print(f"  hold {H:3d}d: mean {f.mean():+6.1%}  median {np.median(f):+6.1%}  win {np.mean(f > 0):4.0%}  worst {f.min():+5.0%}  (n {len(f)})   any day: mean {rnd.mean():+6.1%} win {(rnd > 0).mean():4.0%}")
    for conf in (0, .02, .05):
        x, p_ = run(trade(m, conf)); x, p_ = x[start:], p_[start:]
        e = (1 + x).cumprod(); trades = int((p_.diff() > 0).sum())
        print(f"  trade: buy the cross, sell below {1 - conf:.2f}: CAGR {100 * (e.iloc[-1] ** (365 / len(x)) - 1):5.1f}%  Sharpe {x.mean() / x.std() * np.sqrt(365):.2f}  max DD {100 * (e / e.cummax() - 1).min():5.1f}%  in mkt {p_.mean():.0%}  trades {trades}")
    xh = r[start:]; eh = (1 + xh).cumprod(); print(f"  buy and hold: CAGR {100 * (eh.iloc[-1] ** (365 / len(xh)) - 1):5.1f}%  Sharpe {xh.mean() / xh.std() * np.sqrt(365):.2f}  max DD {100 * (eh / eh.cummax() - 1).min():5.1f}%")
x, p_ = run(trade(pm)); print('\nproxy trade rule by period (Sharpe 2014-17 / 2018-21 / 2022-23 / 2024+): ' + '  '.join(f"{x[a:b].mean() / x[a:b].std() * np.sqrt(365):.2f}" for a, b in (('2014','2017'),('2018','2021'),('2022','2023'),('2024','2026'))))
print(f"now: real multiple {mult.dropna().iloc[-1]:.3f} (last 5: {', '.join(f'{v:.3f}' for v in mult.dropna().iloc[-5:])})")
