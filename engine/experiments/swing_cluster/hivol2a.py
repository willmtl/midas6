import pandas as pd, numpy as np
T = pd.read_pickle("hivol2.pkl"); T["era"] = np.where(T.d.dt.year >= 2021, "21+", "pre")
def s(g): return f"n {len(g):3d} avg {g.res.mean():+5.1f} med {g.res.median():+5.1f} win {100*(g.res>0).mean():3.0f}% lose15 {100*(g.res<=-15).mean():3.0f}%"
def rep(name, B):
    print(f"\n### {name}: all {s(B)}")
    F = {"up>=8%": B.up >= .08, "up>=6%": B.up >= .06, "vol>=2x": B.vr >= 2, "vol>=3x": B.vr >= 3, "close top 20% of range": B.clpos >= .8,
         "close top 10%": B.clpos >= .9, "close>prior high": B.prevhi, "QQQ>200d": B.q200 > 0, "QQQ<200d": B.q200 < 0, "QQQ<20d": B.q20 < 0,
         "QQQ up that day": B.qr > 0, "QQQ up >1.5% that day": B.qr > .015, "beat QQQ by 5%+": B.rel > .05, "VIX>=25": B.vix >= 25, "VIX<20": B.vix < 20,
         "dd -20..-40": B.dd > -40, "dd<=-60": B.dd <= -60, "stock>50d": B.s50 > 0, "RSI>=50": B.rsi >= 50, "off 63d low >=20%": B.lo63 >= .2,
         "off 63d low <10%": B.lo63 < .1, "listed>=2y": B.age >= 2, "1y vol<60%": B.vol < .6, "1y vol>=60%": B.vol >= .6, "gap up next open": B.gap > 0,
         "gap down next open": B.gap < 0, "5d stock>=+10%": B.r5 >= .1, "QQQ 5d>=+3%": B.q5 >= .03}
    out = []
    for k, m in F.items():
        m = m.fillna(False); g = B[m]
        if len(g) < 12: continue
        w = lambda x: 100*(x.res > 0).mean() if len(x) >= 5 else np.nan
        out.append((k, len(g), g.res.mean(), 100*(g.res>0).mean(), w(g[g.era=="pre"]), (g.era=="pre").sum(), w(g[g.era=="21+"]), (g.era=="21+").sum(), 100*(g.res<=-15).mean()))
    print(pd.DataFrame(out, columns=["filter","n","avg","win","win_pre","n_pre","win_21+","n_21","lose15"]).sort_values("win", ascending=False).round(1).to_string(index=False))
up = T[(T.rule=="up") & (T.vr >= 1.3)]; rep("2nd-dip + up day >=4% + vol>=1.3x", up)
rs = T[(T.rule=="RSI25") & (T.vr >= 1.3)]; rep("RSI25 deep crash + vol>=1.3x", rs)
