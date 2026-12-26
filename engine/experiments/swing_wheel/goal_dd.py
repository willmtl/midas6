"""Drawdown goal, round 1: where the main model's drawdowns come from, then cheap cuts. Main model = overlays x0.5 after VIX / VIX3M
> 1.05 (goal_round6), weights [.86 .24 0 .04 0 0 .20 .20 .44], no margin. Goal: lower max DD (full and OOS) at CAGR >= main.
Part 1: the 6 deepest drawdowns, peak -> trough log loss split by sleeve (stack, each overlay). Part 2, fixed weights: (a) portfolio
throttle, whole book x m (rest in bills) while the prior-close drawdown from the 60-session high > d; (b) GLD sleeve x of equity,
taken pro rata from everything; (c) BTC legs x m while BTC is below its 50d average (prior close).
Usage: python -W ignore engine/experiments/swing_wheel/goal_dd.py > engine/reports/goal_dd.txt"""
src = open('engine/experiments/swing_wheel/goal_round6.py').read()
exec(src[:src.index('for th in')])
GM = np.where(ratio > 1.05, .5, 1.)[:, None]
W1 = np.array([.86, .24, 0, .04, 0, 0, .20, .20, .44])
NM = ['shares leg', 'buyback', 'noise long', 'bull call', 'rsi2', 'cef cheap', 'BTC sleeve gated', 'BTC sleeve', 'capitulation']


def parts(w, G, mult):
    Wt = w[None, :] * mult; u = (Av * Wt).sum(1); kk = np.minimum(1, 1 / np.maximum(u, 1e-9)); s = np.clip(1 - u, 0, 1)
    return np.column_stack([s * G, kk[:, None] * Ov * Wt])


def dds(x, n=6):
    """deepest n drawdowns of excess returns x (+ bills): (peak, trough, recovery, depth)"""
    c = np.cumprod(1 + x + bv); out, i = [], 0
    pk = np.maximum.accumulate(c); d = c / pk - 1
    while i < len(c):
        if d[i] < 0:
            j = i
            while j < len(c) and d[j] < 0: j += 1
            t = i + np.argmin(d[i:j]); out.append((i - 1, t, j, d[t])); i = j
        else: i += 1
    return sorted(out, key=lambda r: r[3])[:n]


def stats(x):
    c = np.cumprod(1 + x + bv); dd = c / np.maximum.accumulate(c) - 1
    sub = lambda m: (np.prod(1 + x[m] + bv[m]) ** (252 / m.sum()) - 1, (np.cumprod(1 + x[m] + bv[m]) / np.maximum.accumulate(np.cumprod(1 + x[m] + bv[m])) - 1).min())
    a, i, o = sub(np.ones(len(x), bool)), sub(IS), sub(~IS)
    top = np.mean([r[3] for r in dds(x, 5)])
    return a[0], sha(x), a[1], i[0], i[1], o[0], o[1], top


def row(lbl, x):
    s = stats(x); ok = s[0] >= m0[0] - 1e-9 and s[2] > m0[2] and s[5] >= m0[5] - 1e-9 and s[6] >= m0[6]
    print(f"{lbl:44s}| {s[0]:6.1%} {s[1]:4.2f} {s[2]:6.1%} | {s[3]:6.1%} {s[4]:6.1%} | {s[5]:6.1%} {s[6]:6.1%} | {s[7]:6.1%} | {'YES' if ok else 'no'}")


P = parts(W1, Gv, GM); e1 = P.sum(1) - np.abs(np.diff(np.clip(1 - (Av * W1[None, :] * GM).sum(1), 0, 1), prepend=0)) * 2e-4
m0 = stats(e1)
print("== part 1: deepest drawdowns of the main model, log loss peak -> trough by sleeve")
for p, t, r, d in dds(e1):
    lp = np.log1p(P[p + 1:t + 1]).sum(0)
    print(f"{ix[p + 1].date()} .. {ix[t].date()} (recovered {ix[r].date() if r < len(ix) else 'not yet'}): {d:6.1%}  "
          + ", ".join(f"{n} {v:+.3f}" for n, v in zip(['stack'] + NM, lp) if abs(v) >= .002))
print(f"\n{'candidate':44s}| full CAGR Sharpe DD | IS CAGR DD | OOS CAGR DD | top-5 DD avg | goal")
row("main model", e1)
for d in (.04, .06, .08, .10):
    for m in (0, .5):
        x = e1.copy(); c = np.cumprod(1 + e1 + bv); eq = [1.]; out = np.empty(len(x))
        for i in range(len(x)):                        # path dependent: the throttled book's own drawdown, prior close
            h = max(eq[max(0, i - 60):i + 1]); k = m if eq[-1] / h - 1 < -d else 1.
            out[i] = k * e1[i]; eq.append(eq[-1] * (1 + out[i] + bv[i]))
        row(f"throttle x{m} while DD from 60d high > {d:.0%}", out)
gl = D_.bars('GLD').close.astype(float); gl.index = pd.to_datetime(gl.index).normalize()
gx = gl.pct_change().reindex(ix).fillna(0).to_numpy() - bv
for x in (.05, .10, .15, .20): row(f"GLD sleeve {x:.0%} pro rata", (1 - x) * e1 + x * gx)
bt = pd.read_parquet('engine/.cache/btc_legs.parquet')
print("btc_legs columns:", list(bt.columns)[:12])


def throttle(e, d=.10, m=0.):
    eq, out = [1.], np.empty(len(e))
    for i in range(len(e)):
        k = m if eq[-1] / max(eq[max(0, i - 60):i + 1]) - 1 < -d else 1.
        out[i] = k * e[i]; eq.append(eq[-1] * (1 + out[i] + bv[i]))
    return out


print("\n== part 3: buyback day trades capped per name (main weight 24% split equally; one filing = 24% in one name)")
E = pd.read_csv('engine/reports/buyback_authsize_rows.csv', parse_dates=['filed'])
E = E[(E.sz >= .05) & (E.mcap >= 1e9)].dropna(subset=['oc'])
E['td'] = ix[np.minimum(ix.searchsorted(E.filed) + 1, len(ix) - 1)]
nb = E.groupby('td').size().reindex(ix).fillna(0).to_numpy()
print(f"buyback trade days {(nb > 0).sum()}, of them one name {(nb == 1).sum()}, median names {np.median(nb[nb > 0]):.0f}")
lp = np.log1p(P[:, 2]); print("buyback sleeve worst 5 days: " + ", ".join(f"{ix[i].date()} {P[i, 2]:+.2%} (n {nb[i]:.0f})" for i in np.argsort(lp)[:5]))
for cap in (.04, .06, .08, .12):
    M = GM * np.ones((1, 9)); M[:, 1] *= np.where(nb > 0, np.minimum(1, nb * cap / W1[1]), 1)
    x = parts(W1, Gv, M).sum(1) - np.abs(np.diff(np.clip(1 - (Av * W1[None, :] * M).sum(1), 0, 1), prepend=0)) * 2e-4
    row(f"buyback cap {cap:.0%} per name", x)
    w, _ = fitw(Gv, M); xr = evp(w, Gv, M); row(f"  same, weights refit", xr); print("   weights", " ".join(f"{v:.2f}" for v in w))
    row(f"  same refit + throttle x0 at 10% DD", throttle(xr))
row("main + throttle x0 at 10% DD", throttle(e1))

print("\n== part 4: drawdown at equal CAGR: scale each candidate x k (borrowed part pays bills + 1.5%/yr) until full CAGR = main")
SP = .015 / 252
M12 = GM * np.ones((1, 9)); M12[:, 1] *= np.where(nb > 0, np.minimum(1, nb * .12 / W1[1]), 1)
c12 = parts(W1, Gv, M12).sum(1) - np.abs(np.diff(np.clip(1 - (Av * W1[None, :] * M12).sum(1), 0, 1), prepend=0)) * 2e-4
for lbl, x in (("buyback cap 12%", c12), ("GLD 5%", .95 * e1 + .05 * gx), ("GLD 10%", .9 * e1 + .1 * gx),
               ("buyback cap 12% + GLD 5%", .95 * c12 + .05 * gx), ("buyback cap 12% + GLD 10%", .9 * c12 + .1 * gx)):
    lo, hi = 1., 1.5
    for _ in range(40):
        k = (lo + hi) / 2; s = stats(k * x - max(k - 1, 0) * SP)
        lo, hi = (k, hi) if s[0] < m0[0] else (lo, k)
    row(f"{lbl} x{hi:.3f}", hi * x - max(hi - 1, 0) * SP)
