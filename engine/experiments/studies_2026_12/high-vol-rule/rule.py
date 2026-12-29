import os,numpy as np,pandas as pd
up = lambda x, L: (x > L) & (np.r_[np.nan, x[:-1]] <= L)
within = lambda x, k: pd.Series(x).rolling(k, min_periods=1).max().values > 0


def rsi(C, n=14):
    d = C.diff()
    return (100 - 100 / (1 + d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean() / (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean())).values


def div2(c, rs, L, a=5, b=30):
    """2nd dip below L: an earlier dip a-b sessions ago, lower close now, RSI not lower"""
    s = lambda x: pd.Series(np.where(rs <= L, x, np.nan)).shift(a).rolling(b - a, min_periods=1)
    return (rs <= L) & (c < s(c).min().values) & (rs >= s(rs).min().values)


def scan(t, C, back, day=.04, day30=None, L35=35, L30=30, a=5, b=30, w=10, volk=1.5):
    """day30, L35, L30, a/b (earlier dip a-b sessions back), w (4% day within w sessions): research knobs (swing_pit.py env); labels stay the playbook's"""
    c, rs = C.values, rsi(C)
    dd = c / C.rolling(252, min_periods=1).max().values - 1
    ret = c / np.r_[np.nan, c[:-1]] - 1
    vol = float(os.environ.get("VOLK", volk)) * pd.Series(ret).rolling(60).std().shift().values   # up-day must also beat volk x the 60d daily std
    day, day30 = np.fmax(day, vol), np.fmax(day30 or day, vol)
    if t in ("SPY", "QQQ"):
        e = pd.Series(np.where(rs <= 30, 1., np.nan)).shift(5).rolling(25, min_periods=1).count().values > 0   # earlier dip 5-30 sessions ago
        rules = {"BUY 2nd dip < 30": (dd <= -.3) & e & (rs < 30) & (np.r_[np.nan, rs[:-1]] >= 30)}
        watch = np.zeros(len(c), bool)
    else:
        d35, d30 = div2(c, rs, L35, a, b), div2(c, rs, L30, a, b)
        rules = {"BUY 2nd dip < 35 + 4% day": (dd <= -.2) & (dd > -.4) & within(d35, w) & up(rs, L35) & (ret >= day),
                 "BUY 2nd dip < 30 + 4% day": (dd <= -.4) & (dd > -.5) & within(d30, w) & up(rs, L30) & (ret >= day30),
                 "BUY RSI first < 25": (dd <= -.5) & (rs < 25) & (np.r_[np.nan, rs[:-1]] >= 25)}
        watch = (dd <= -.2) & np.where(dd > -.4, within(d35, 10) & (rs <= 35), within(d30, 10) & (rs <= 30))
    if os.environ.get("NEW"):   # research: an extra rule as a numpy expression on c/rs/dd/ret/C
        rules["BUY new"] = eval(os.environ["NEW"], dict(np=np, pd=pd, c=c, rs=rs, dd=dd, ret=ret, C=C))
    out = [(C.index[i].date(), t, k, dd[i], rs[i], ret[i]) for k, m in rules.items() for i in np.flatnonzero(m[-back:]) + len(c) - back]
    if watch[-1]:
        out.append((C.index[-1].date(), t, "WATCH 2nd dip, waiting for 4% day", dd[-1], rs[-1], ret[-1]))
    return out


