# exec'd by stack_var.py inside the stack's namespace (stack_iter_check legs, right after F3 = restrike(0.03)), 2026-12-26.
# Defines FRV (re-buy days of the monthly put spread) and SPV (the put spread used for the live 'take 4x, wait' row) per VAR,
# and patches the double calendar for VAR=acal. SPV is spread() of _stack_iter_helpers.py plus: a log of take-profit days
# (SPX) and an optional staged take profit (half at k1 x debit, the rest at k x debit or expiry).
import os as _os
_V = _os.environ['VAR']
FRV = F3
if _V == 'vixrb':                                   # idea 13: re-buy when VIX (prior close) is >= 20% under its 10-day high
    import glob as _gl
    _v = pd.read_parquet(sorted(_gl.glob('engine/.cache/fred/VIXCLS_*.parquet'))[-1])
    _v = (_v.set_index(pd.to_datetime(_v['date']))['value'] if 'date' in _v else _v.iloc[:, 0]).astype(float).dropna()
    _v = _v.reindex(pd.DatetimeIndex(sess).union(_v.index)).ffill().reindex(sess)
    _crush = (_v <= 0.8 * _v.rolling(10).max()).shift(1).fillna(False).astype(bool)   # known at the prior close
    _first = _crush & ~_crush.shift(1).fillna(False).astype(bool)                        # first day of each crush
    FRV = set(HB['first']) | set(_first[_first].index)
    print('vixrb: re-buy days', len(FRV), 'vs +3% rule', len(F3), flush=True)
if _V == 'acal':                                    # idea 16: double calendar put side 0.15, call side 0.10 |delta|
    _old = '(sh7.delta.abs() - D).abs().argmin()'
    assert _old in _dw
    _dw = _dw.replace(_old, '(sh7.delta.abs() - (D if side == "P" else '+_os.environ.get('ACD', '0.10')+')).abs().argmin()')
SPX = []


def SPV(lo=0.02, so=0.08, ratio=1.0, k=None, roll=False, phi=0.0, fr=None, dte=30, k1=(2.0 if _V == 'stg' else None)):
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
                if k1 is not None and not pos.get('half') and pos['m'] >= k1 * pos['deb'] and pos['n'] >= 2:
                    h = pos['n'] // 2                     # staged: sell half at k1 x debit, keep the rest
                    pnl[d] -= 2 * 0.65 * h; pos['n'] -= h; prev = pos['m'] * 100 * pos['n']; pos['half'] = True
                    SPX.append((str(d.date()), 'half', h * 100 * pos['m'], float(e[d])))
                took = k is not None and pos['m'] >= k * pos['deb']
                if took or d in fr:
                    if took:
                        SPX.append((str(d.date()), 'take', pos['n'] * 100 * pos['m'], float(e[d])))
                    pnl[d] -= 2 * 0.65 * pos['n']; LOG[-1][1] = d; pos, prev = None, 0.0
        s_ = t.surface(d, 'P', bt.rate.get(d, 0)) if pos is None and (d in fr or (roll and took)) else None
        if s_ is not None and len(s_):
            c = s_[(s_.dte - dte).abs() == (s_.dte - dte).abs().min()]
            c = c[(c.expiration == c.expiration.min()) & (c.ask > 0)]
            l, h = (c.iloc[(c.strike - (1 - o) * S[d]).abs().argmin()] for o in (lo, so))
            if l.strike > h.strike:
                n = max(1, round(ratio * e[d] / (100 * S[d])))
                deb = (l.bid + l.ask) / 2 + phi * (l.ask - l.bid) / 2 - (h.bid + h.ask) / 2 + phi * (h.ask - h.bid) / 2
                pos = dict(k1=l.strike, k2=h.strike, x=l.expiration, n=n, deb=deb, m=deb)
                pnl[d] -= 2 * 0.65 * n; prev = deb * 100 * n
                LOG.append([d, l.expiration, l.strike, h.strike, n])
    return pnl.cumsum(), LOG
