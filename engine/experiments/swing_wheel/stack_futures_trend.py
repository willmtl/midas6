# Free futures (yfinance continuous front contracts) on the OOS-2.60 mix (Sharpe-4 goal, 2026-12-23).
# TSMOM: each market long/short by sign of its 63d / 252d return (prior day), vol-scaled to 10%/yr per market (60d vol), equal
# weight; 2 bp per unit turnover. Front-contract rolls show up as price jumps (shortcut: no roll adjustment, yfinance only).
# FX carry: long the 3 highest / short the 3 lowest-yield G10 vs USD needs rate data, so proxied by DBV (sharpe3 round 10).
src = open('engine/experiments/swing_wheel/stack_new_streams.py').read()
exec(src[:src.index('yf = ns')])
yf = ns['yf']
F = "ES=F NQ=F YM=F RTY=F ZN=F ZB=F ZF=F GC=F SI=F HG=F CL=F NG=F RB=F ZC=F ZS=F ZW=F KC=F SB=F CT=F LE=F 6E=F 6J=F 6B=F 6A=F 6C=F 6S=F".split()
px = yf.download(F, start="2015-01-01", progress=False, auto_adjust=True)["Close"].ffill()
r = px.pct_change().clip(-.2, .2)   # roll gaps / bad prints
vs = .10 / (r.rolling(60).std() * 252 ** .5)
X = {}
for n in (63, 126, 252):
    pos = (np.sign(px / px.shift(n) - 1) * vs).shift().clip(-3, 3)
    pnl = (pos * r).mean(1) - pos.diff().abs().mean(1) * 2e-4
    X[f'TSMOM {n}d'] = pnl
X['TSMOM blend 63/126/252'] = (X['TSMOM 63d'] + X['TSMOM 126d'] + X['TSMOM 252d']) / 3
xs = (px / px.shift(252) - 1).rank(1, pct=True)   # cross-sectional momentum: top third long, bottom third short
pos = (((xs > 2 / 3).astype(float) - (xs < 1 / 3)) * vs).shift().clip(-3, 3)
X['XS momentum 252d'] = (pos * r).mean(1) - pos.diff().abs().mean(1) * 2e-4
rows = []; m2 = sh(mix[OOS])
for nm, s in X.items():
    s = s.reindex(sess).fillna(0); v = s[IS].std() * 252 ** .5; s = s * .10 / v
    c = s[OOS].corr(mix[OOS]); S2 = sh(s[OOS]); d_ = S2 - c * m2
    k = max((0, .25, .5, 1, 2), key=lambda k: sh((mix + k * s)[IS])); o = mix + k * s   # futures: margin is T-bills, no financing charge
    rows.append((nm, round(sh(s[IS]), 2), round(S2, 2), round(c, 2), round(d_ * abs(d_) / (1 - c * c), 2), k, round(sh(o[P]), 2), round(sh(o[OOS]), 2), ' '.join(f"{v:.1f}" for v in s[P].groupby(s[P].index.year).apply(sh))))
print(f"mix: all {fmt(mix[P])}  OOS {fmt(mix[OOS])}")
print(pd.DataFrame(rows, columns="stream IS OOS corr_OOS lift(>=2.24) k_IS mix_all mix_OOS by_yr".split()).to_string(index=False))
