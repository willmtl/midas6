# Collateral priority (docs/things_to_try.md:85): one cash account runs the live stack 'A+3D take 4x, wait' (wheel QQQ
# puts in whole contracts) and the pullback10 4% day swing sleeve (5 slots x 6% of equity, whole slots). Benchmark =
# stack_sleeve_shells.py's fractional blend (1 - .3N) sr + .3R. Contested moment = a swing entry while free collateral
# < one slot, or a put sale while open slots leave fewer contracts than the full count. Policies:
#   wheel-first : skip the swing entry; at a put sale close the newest slots (cost each way) to sell the full count
#   swing-first : buy back put contracts at the ask (+$0.65) to fund the slot; at a put sale sell what is left
#   priority    : the side with the higher IS (2020-23) return per dollar-day wins every contest (constant)
#   priority-q  : swing wins when its IS return per dollar-day > the put's quoted mid / strike / sessions left
# Stack P&L scales with contracts held / full count (A, D, H scale too). Collateral allowance L = the stack's own
# strike notional / equity at each sale. Held shares: swing-first sells 100-share lots
# (0.1% each way). shortcut: their covered calls bought back at an assumed $0.05 half-spread + $0.65 (no call quotes). Needs stack_orders_dump.py (engine/.cache/studies/stack_ns.pkl,
# written by our own dump, not external data). Output: engine/reports/stack_collateral_priority.txt
import pickle
src = open('engine/experiments/swing_wheel/swing_sleeve.py').read()
exec(src[:src.index('print(')])
Z = pickle.load(open('engine/.cache/studies/stack_ns.pkl', 'rb'))
S_, e_, held, Q = Z['S'], Z['e'], Z['held'].reindex(sess).fillna(False).astype(bool), Z['Q']
E = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait']
sr = E.pct_change().fillna(0).reindex(sess).fillna(0)
g = T[T.entry == 'pullback10'].copy()
R, N = sleeve(g, 5); bench = (1 - .3 * N) * sr + .3 * R
WP = sorted(Z['WP'], key=lambda w: w[0]); sale = {}
for f, k, prem, x, c, n in WP: sale[pd.Timestamp(f)] = (k, prem, pd.Timestamp(x), pd.Timestamp(c), n)
g['hold'] = g.path.str.split().str.len()
IS = g[g.d_in < '2024']
mu_s = IS.r.sum() / IS.hold.sum()                                    # swing return per slot-dollar per session
Lm = np.mean([n * k / e_[f] for f, k, p, x, c, n in WP if pd.Timestamp(f) < pd.Timestamp('2024')])
mu_w = sr[:'2023'].mean() / Lm                                    # stack return per collateral dollar per session
PRI = 'swing' if mu_s > mu_w else 'wheel'
paths = {}
for j, x in g.iterrows():
    p = np.array(x.path.split(), float); p[-1] = 1 + x.r
    v = np.r_[1.0, p * (1 - COST)]; v[-1] *= 1 - COST; paths[j] = v
byday = {d: list(h.index) for d, h in g.groupby('d_in')}

def run(pol):
    V, slots, cur, phi = CAP, [], None, 1.0
    cnt = dict(sig=0, sig_contest=0, sig_held=0, sale=0, sale_contest=0, buyback=0, closed=0, lots_sold=0, cost=0.0, swing_pnl=0.0, phi_avg=0.0)
    out = pd.Series(0.0, sess)
    for d in sess:
        V0 = V; W = sum(s['amt'] * paths[s['j']][s['k']] for s in slots)
        # swing entries at the open, judged on the prior close
        for j in byday.get(d, []):
            if len(slots) >= 5: continue
            cnt['sig'] += 1; slot = .06 * V0
            col = 0 if cur is None else cur['n'] * 100 * (S_.asof(d) if held[d] else cur['k'])
            free = (cur['L'] if cur else 1.0) * V0 - W - col
            if free < slot:
                cnt['sig_contest'] += 1
                if cur is None: continue
                if held[d]:   # sell 100-share lots (cost each way) and buy back their calls ($0.05 half-spread + $0.65)
                    cnt['sig_held'] += 1
                    if not (pol == 'swing' or (pol in ('pri', 'priq') and PRI == 'swing')): continue
                    px = S_.asof(d); m = int(np.ceil((slot - free) / (100 * px)))
                    if m > cur['n']: continue
                    c = m * (100 * px * COST + 100 * 0.05 + 0.65); V0 -= c; cnt['cost'] += c; cnt['lots_sold'] += m
                    cur['n'] -= m; phi = cur['n'] / cur['nmax']; slots.append(dict(j=j, k=0, amt=slot)); W += slot; continue
                q = Q.get((d, 'P', cur['k'], cur['x']), (np.nan, np.nan))
                left = max(1, len(sess[(sess > d) & (sess <= cur['x'])]))
                swing = pol == 'swing' or (pol == 'pri' and PRI == 'swing') or \
                        (pol == 'priq' and np.isfinite(q[1]) and mu_s > (q[0] + q[1]) / 2 / cur['k'] / left)
                if not swing or not np.isfinite(q[1]): continue
                m = int(np.ceil((slot - free) / (100 * cur['k'])))
                if m > cur['n']: continue
                c = m * (100 * (q[1] - q[0]) / 2 + 0.65); V0 -= c; cnt['cost'] += c; cnt['buyback'] += m
                cur['n'] -= m; phi = cur['n'] / cur['nmax']
            slots.append(dict(j=j, k=0, amt=slot)); W += slot
        # day P&L: stack scaled by contracts held, slots on their own path
        pnl = phi * sr[d] * V0
        for s in slots:
            v = paths[s['j']]; pnl += s['amt'] * (v[s['k'] + 1] - v[s['k']]); s['k'] += 1
        cnt['swing_pnl'] += pnl - phi * sr[d] * V0; cnt['phi_avg'] += phi / len(sess)
        V = V0 + pnl
        slots = [s for s in slots if s['k'] < len(paths[s['j']]) - 1]
        # put sale at the close
        if d in sale:
            k, prem, x, c, n = sale[d]; cnt['sale'] += 1
            L = n * k / e_[d]; nmax = int(np.floor(L * V / (100 * k))); W = sum(s['amt'] * paths[s['j']][s['k']] for s in slots)
            nav = int(np.floor((L * V - W) / (100 * k)))
            if nav < nmax:
                cnt['sale_contest'] += 1
                y = prem / k / max(1, len(sess[(sess > d) & (sess <= x)]))
                wheel = pol == 'wheel' or (pol == 'pri' and PRI == 'wheel') or (pol == 'priq' and mu_s <= y)
                while wheel and nav < nmax and slots:
                    s = slots.pop(); val = s['amt'] * paths[s['j']][s['k']]; c = val * COST; V -= c; cnt['cost'] += c; cnt['closed'] += 1
                    W -= val; nav = int(np.floor((L * V - W) / (100 * k)))
                n_ = min(nmax, max(nav, 0))
            else: n_ = nmax
            cur = dict(k=k, x=x, n=n_, nmax=max(nmax, 1), L=L); phi = n_ / max(nmax, 1)
        out[d] = V
    return out, cnt

def tails(a, b):
    dr = a.pct_change().fillna(0) - b.pct_change().fillna(0); top = dr.abs().nlargest(max(1, len(dr) // 100))
    return (f"daily diff vs bench sum {dr.sum() * 100:+.2f}pt IS {dr[:'2023'].sum() * 100:+.2f} OOS {dr['2024':].sum() * 100:+.2f} | "
            f"top1% |days| ({top.index.size}) carry {dr[top.index].sum() * 100:+.2f}pt, rest {dr.drop(top.index).sum() * 100:+.2f}pt | "
            f"worst day {dr.min() * 100:+.2f} best {dr.max() * 100:+.2f}")
B = CAP * (1 + bench).cumprod()
out = [f"mu swing {mu_s * 1e4:.2f}bp/slot-dollar/session vs stack {mu_w * 1e4:.2f}bp/collateral-dollar/session (IS 2020-23, L {Lm:.2f}) -> priority = {PRI}-first",
       f"{'':22s} CAGR / Sharpe / maxDD  full 2020-03..  | IS 2020-23            | OOS 2024+",
       f"{'bench (fractional)':22s} {st(B)}", f"{'stack alone':22s} {st(CAP * (1 + sr).cumprod())}"]
for pol, nm in (('wheel', 'wheel-first'), ('swing', 'swing-first'), ('pri', 'priority (IS const)'), ('priq', 'priority (quote)')):
    v, c = run(pol)
    out += [f"{nm:22s} {st(v)}", f"{'':22s} {c}", f"{'':22s} {tails(v, B)}"]
print('\n'.join(out)); open('engine/reports/stack_collateral_priority.txt', 'w').write('\n'.join(out) + '\n')
