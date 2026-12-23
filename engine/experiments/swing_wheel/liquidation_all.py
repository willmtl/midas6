# Liquidation risk of every stream and combo we have daily returns for (2026-12-23). Reuses best_mix_regime.py.
# shortcut: Reg-T style maintenance = rate x gross notional, notionals fixed through the shock, no house-margin increases,
# gross per unit weight read off each stream's construction (L/S books normalised to 1 long + 1 short = 2).
# etf trend gross from liquidation_model.py: mean 4.0x, max 8.4x per unit (vol-targeted bonds); the max is used, split 4.2 / 4.2.
import contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    exec(open('engine/experiments/swing_wheel/best_mix_regime.py').read())
q = qc.pct_change().reindex(Z.index)
# stream: (long gross, short gross, long rate, short rate, gap loss override or None)
S = {'rsi2': (1, 0, .25, 0, None), 'short QQQ': (0, 1, 0, .30, None), 'etf resid L10': (.5, .5, .25, .30, None),
     'fx carry': (.5, .5, .25, .30, None), 'cef L/S quintile': (1, 1, .30, .50, None), 'cef long cheap q': (1, 0, .30, 0, None),
     'cef L/S z<-1 vs ': (1, 1, .30, .50, None), 'etf trend 252': (4.2, 4.2, .25, .30, None), 'etf trend 126': (4.2, 4.2, .25, .30, None),
     'etf trend 63': (4.2, 4.2, .25, .30, None), 'vix short filt': (0, 1, 0, 1.0, 1.0),   # VXX +100% overnight (Feb 2018 type)
     'btc 20d trend': (1, 0, .50, 0, None), 'shells 20%': (0, 1, 0, 1.0, None)}
for c in Z.columns:
    if c.startswith('atm short'): S[c] = (0, 1, 0, 1.0, None)
def row(name, ex, gross, req, gap):
    liq = 1 - req; cov = (1 - gap) / req if req else float('inf')
    lvl = 'none (cash)' if req == 0 else 'HIGH' if cov < 1.5 else 'medium' if cov < 2.5 else 'low'
    print(f"{name:34s}|{gross:4.2f}x|{req*100:4.0f}%|{liq*100:5.0f}%|{ex.min()*100:5.1f}|{ex.rolling(5).sum().min()*100:5.1f}"
          f"|{ex.rolling(21).sum().min()*100:5.1f}|{gap*100:5.1f}%|{cov:5.2f}x|{lvl}")
hdr = "name|gross|req %NAV|liq loss|worst 1d|5d|21d|-20% QQQ gap loss|cover after gap|risk"
print("Streams alone at 1 unit, on their own cash (excess return; unit = the weight the mixes use)\n" + hdr)
for c, (gl, gs, rl, rs, ov) in S.items():
    b = Z[c].cov(q) / q.var(); gap = ov if ov is not None else max(0, -b * -.20)
    row(c, Z[c], gl + gs, gl * rl + gs * rs, gap)
print("\nNo-margin pieces and combos (total return less bills)\n" + hdr)
for k, v in mix.items():
    if 'shells' in k: row(k, (v - bil).reindex(Z.index), 1.20 + .3, .25 * 1.20 + .3 * 1.0, .25)
    else: row(k, (v - bil).reindex(Z.index), 1.20, .25 * 1.20, .25)
print("\nMargin combos (best_mix_regime.py)\n" + hdr)
for name, (ex, w) in RES.items():
    if name == 'stack alone': continue
    ws = [pd.Series(dtype=float)] if w is None else [w] if not isinstance(w, tuple) else list(w[1].values())
    g = max(1.20 + v.sum() for v in ws)
    rq = max(.25 * 1.20 + sum(v[k] * (S[k][0] * S[k][2] + S[k][1] * S[k][3]) for k in v.index) for v in ws)
    gp = max(.25 + sum(v[k] * (S[k][4] if S[k][4] is not None else -(Z[k].cov(q) / q.var()) * -.20) for k in v.index) for v in ws)
    row(name, ex, g, rq, gp)
