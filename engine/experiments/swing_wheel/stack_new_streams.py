# New-stream screen for OOS Sharpe 3 (stop hook 2026-12-22). Mix = stack c3 half-spread + sleeve 12%/3% + shells .3 + flagship .1
# + BTC .1 (OOS 2.60). Bar for a new stream s with OOS Sharpe S2, corr c to the mix: tangency lift needs
# (S2 - c*2.6)^2 / (1 - c^2) >= 3^2 - 2.6^2 = 2.24, i.e. S2 >= 1.5 at c = 0. Weight k picked on IS, overlay margin-charged.
src = open('engine/experiments/swing_wheel/stack_mix_mr_btc.py').read()
exec(src[:src.index('print(f"MR K5')])
dn = (q / q.rolling(200).mean() < 1).reindex(sess, method='ffill').shift(1).fillna(False).values.astype(bool); S5 = np.where(dn, .03, .12) * 5
FL = pd.read_csv('engine/.cache/flagship_daily.csv', index_col=0, parse_dates=True).iloc[:, 0].reindex(sess).fillna(0)
sr = G['A+3D c3 a1.0 m1 vix>13 fill 0.50'].pct_change().fillna(0).reindex(sess).fillna(0)
mix = .7 * ((1 - S5 * Ns) * sr + S5 * Rs) + .3 * SH + .2 * -mr + .1 * FL + .1 * BTC
yf = ns['yf']
T_ = "ETH-USD SOL-USD SPY QQQ IWM TQQQ SQQQ UPRO SPXU XLK XLF XLE XLV XLY XLP XLI XLU XLB XLRE XLC EFA EEM EWJ EWZ FXI INDA GLD TLT USMV MTUM QUAL SPLV".split()
px = yf.download(T_, start="2017-01-01", progress=False, auto_adjust=True)["Close"]
dret = lambda s: (1 + s.fillna(0)).cumprod().reindex(sess, method="ffill").pct_change().fillna(0)
trend = lambda p, n: p.pct_change().where((p > p.rolling(n).mean()).shift(fill_value=False), 0)
X = {}
for c in ("ETH-USD", "SOL-USD"):
    X[f"{c[:3]} 20d trend"] = dret(trend(px[c].dropna(), 20))
r = px.reindex(sess, method="ffill").pct_change().fillna(0)
X["short TQQQ+SQQQ decay (daily rebal)"] = -.5 * (r.TQQQ + r.SQQQ)
X["short UPRO+SPXU decay (daily rebal)"] = -.5 * (r.UPRO + r.SPXU)
sec = "XLK XLF XLE XLV XLY XLP XLI XLU XLB".split(); m = px[sec].reindex(sess, method="ffill")
mom = m.pct_change(126).shift(1); top = mom.rank(1, ascending=False) <= 3; mo = top.resample('ME').last().reindex(sess, method='ffill').shift(1).fillna(False)
X["sector mom top3 6m monthly"] = (r[sec] * mo).sum(1) / 3
X["sector mom top3 minus SPY"] = X["sector mom top3 6m monthly"] - r.SPY
cty = "EFA EEM EWJ EWZ FXI INDA".split(); mc = px[cty].reindex(sess, method="ffill").pct_change(126).shift(1)
X["country mom top2 6m, >0 only"] = (r[cty] * ((mc.rank(1, ascending=False) <= 2) & (mc > 0))).sum(1) / 2
X["USMV - SPY (low vol L/S)"] = r.USMV - r.SPY
X["MTUM - SPY"] = r.MTUM - r.SPY
X["QQQ 200d trend x2 when VIX<15"] = 2 * r.QQQ.where(((px.QQQ.dropna() > px.QQQ.dropna().rolling(200).mean()).reindex(sess, method='ffill').shift(1).fillna(False)) & (D_.fred('VIXCLS').squeeze().reindex(sess).ffill().shift(1) < 15), 0)
for k, v in pd.read_csv('_eq_factor.csv', index_col=0, parse_dates=True).items(): X[f"PIT {k} L/S"] = v.reindex(sess).fillna(0)
for k, v in pd.read_csv('_eq_factor2.csv', index_col=0, parse_dates=True).items(): X[f"PIT {k} L/S"] = v.reindex(sess).fillna(0)
print(f"mix: all {fmt(mix[P])}  IS {fmt(mix[IS])}  OOS {fmt(mix[OOS])}")
rows = []
for n, s in X.items():
    c = s[OOS].corr(mix[OOS]); S2 = sh(s[OOS]); need = (S2 - c * sh(mix[OOS])) ** 2 / (1 - c * c) * np.sign(S2 - c * sh(mix[OOS]))
    k = max((0, .05, .1, .2, .3, .5), key=lambda k: sh((mix + k * (s - mr))[IS]))
    o = mix + k * (s - mr)
    rows.append((n, round(sh(s[IS]), 2), round(S2, 2), round(c, 2), round(need, 2), k, round(sh(o[P]), 2), round(sh(o[OOS]), 2), round(sh(o[sess.year == 2024]), 2)))
R = pd.DataFrame(rows, columns="stream IS OOS corr_OOS lift(>=2.24) k_IS mix_all mix_OOS mix_2024".split()).sort_values("lift(>=2.24)", ascending=False)
print(R.to_string(index=False))
