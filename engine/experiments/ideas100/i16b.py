# 16b: CPPI with leverage cap; excess-of-T-bill Sharpe too, since cash-heavy variants get a free Sharpe lift from
# st() having no risk-free. Control: constant leverage at the CPPI's average exposure.
def xs(r): r = r - TB; return round(r.mean() / r.std() * 252 ** .5, 2)
def cppi(m, fl, cap):
    eq, hw, x, out, xx = 1.0, 1.0, 1.0, [], []
    for d in IDX:
        r = x * RS[d] + (1 - x) * TB[d] - max(x - 1, 0) * .015 / 252
        eq *= 1 + r; hw = max(hw, eq)
        nx = min(cap, max(0.0, m * (eq - fl * hw) / eq)); out.append(r - abs(nx - x) * .002); xx.append(x); x = nx
    return pd.Series(out, IDX), np.mean(xx)
head('16b CPPI with leverage cap; xsShrp = Sharpe of return minus T-bill')
r = RS; OUT.append(f'  stack xsShrp {xs(r)} IS {xs(r[:"2023"])} OOS {xs(r["2024":])}')
for fl, m, cap in ((.85, 3, 1), (.85, 6, 1.5), (.85, 8, 2), (.9, 10, 1.5), (.9, 15, 2), (.8, 4, 1.5), (.8, 6, 2), (.85, 10, 2)):
    r, ax = cppi(m, fl, cap); row(f'16b CPPI fl{fl} m{m} cap{cap} (avg x {ax:.2f})', r)
    OUT.append(f'    xsShrp {xs(r)} IS {xs(r[:"2023"])} OOS {xs(r["2024":])}')
    c = ax * RS + (1 - ax) * TB - max(ax - 1, 0) * .015 / 252; lev(ax); OUT.append(f'    control xsShrp {xs(c)} IS {xs(c[:"2023"])} OOS {xs(c["2024":])}')
