# exec'd inside stack_realism's namespace (t, bt, S, sess, e, B6, dcal_ret, HB): monthly put spread with take profit, calendar rebuild.
import inspect
def spread(lo=0.02, so=0.08, ratio=1.0, k=None, roll=False, phi=0.0, fr=None, dte=30):
    """Cumulative $ P&L of a long lo / short so OTM put spread bought on fr days; fills phi of the way from mid to bid/ask,
    $0.65 a contract a leg; closed at the next fr day, at expiry (intrinsic) or when its value >= k x debit (then re-bought
    the same day at new strikes if roll). Returns (path, log of [buy, end, long K, short K, n])."""
    pnl, pos, prev, LOG = pd.Series(0.0, sess), None, 0.0, []
    for d in sess:
        took = False
        if pos is not None:
            if d >= pos['x']:
                pnl[d] += (max(pos['k1'] - S[d], 0) - max(pos['k2'] - S[d], 0)) * 100 * pos['n'] - prev
                LOG[-1][1] = d; pos, prev = None, 0.0
            else:
                q1, q2 = t.quote(d, 'P', pos['k1'], pos['x']), t.quote(d, 'P', pos['k2'], pos['x'])
                if q1 and q2 and q1[1] > 0 and q2[1] > 0:
                    pos['m'] = (q1[0] + q1[1]) / 2 - phi * (q1[1] - q1[0]) / 2 - (q2[0] + q2[1]) / 2 - phi * (q2[1] - q2[0]) / 2
                pnl[d] += pos['m'] * 100 * pos['n'] - prev; prev = pos['m'] * 100 * pos['n']
                took = k is not None and pos['m'] >= k * pos['deb']
                if took or d in fr:
                    pnl[d] -= 2 * 0.65 * pos['n']; LOG[-1][1] = d; pos, prev = None, 0.0
        s = t.surface(d, 'P', bt.rate.get(d, 0)) if pos is None and (d in fr or (roll and took)) else None
        if s is not None and len(s):
            c = s[(s.dte - dte).abs() == (s.dte - dte).abs().min()]
            c = c[(c.expiration == c.expiration.min()) & (c.ask > 0)]
            l, h = (c.iloc[(c.strike - (1 - o) * S[d]).abs().argmin()] for o in (lo, so))
            if l.strike > h.strike:
                n = max(1, round(ratio * e[d] / (100 * S[d])))
                deb = (l.bid + l.ask) / 2 + phi * (l.ask - l.bid) / 2 - (h.bid + h.ask) / 2 + phi * (h.ask - h.bid) / 2
                pos = dict(k1=l.strike, k2=h.strike, x=l.expiration, n=n, deb=deb, m=deb)
                pnl[d] -= 2 * 0.65 * n; prev = deb * 100 * n
                LOG.append([d, l.expiration, l.strike, h.strike, n])
    return pnl.cumsum(), LOG

_b6 = open(inspect.getsourcefile(B6)).read()
_dw = _b6[_b6.index('def dcal_weeks'):_b6.index('def dcal_ret')]
def calendar(D=0.15, L=30, on=None):
    """Weekly double calendar at short |delta| D, long leg ~L DTE, 1% debit, daily mid marks (wheel_stack_late's pD);
    only opened on days in on (None = every week)."""
    ns = dict(B6.__dict__); ns['MISS'] = []
    exec(_dw.replace("            if q is None:\n                break\n",
                     "            if q is None:\n                iv = max(sg * (S1 - K), 0); q = (iv, iv); MISS.append((d, side))\n")
            .replace('legs(t, bt, d, 30, 7)', f'legs(t, bt, d, {L}, 7)'), ns)
    dc2 = ns['dcal_weeks'](bt, D)
    rD, p = dcal_ret(dc2, 0.0), pd.Series(0.0, sess)
    for d, r in dc2.iterrows():
        if on is not None and d not in on:
            continue
        s7, s30 = B6.legs(t, bt, d, 7), B6.legs(t, bt, d, L, 7)
        X7 = s7[0].expiration.iloc[0]
        L4 = [(side, r[side + 'K'], X7, -1) for side in 'PC'] + [(side, r[side + 'K'], s30[j].loc[r[side + 'K']].expiration, 1) for j, side in enumerate('PC')]
        deb = sum(r[s_ + 'mid'][0] for s_ in 'PC'); u = 0.01 * e[d] / deb
        last = [(s7 if n < 0 else s30)[j].loc[K, ['bid', 'ask']].mean() for (side, K, _, n), j in zip(L4, (0, 1, 0, 1))]
        cum = 0.0
        for day in sess[(sess > d) & (sess < r.x)]:
            for i, (side, K, X, n) in enumerate(L4):
                z = t.quote(day, side, K, X)
                last[i] = (z[0] + z[1]) / 2 if z and z[1] > 0 else last[i]
            v = sum(n * m for (_, _, _, n), m in zip(L4, last)) * u
            p[day] += v - deb * u - cum; cum = v - deb * u
        p[r.x] += 0.01 * e[d] * rD[d] - cum
    return p.cumsum()
