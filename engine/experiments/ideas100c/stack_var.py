"""Ideas 67 and 3 (engine/reports/new_ideas_2026-12-26b.md) inside the live stack, 2026-12-26. Same machinery as
ideas100b/n01_02_stack.py (MODE=run): the rule is put on the wheel's own put sales (QQQ 0.20-delta ~7 DTE wheel of the
stack, cap 208,627), rest of the stack unchanged; output engine/.cache/studies/n100c_stack_<VAR>.csv (G columns as n0102).
  d12   idea 67: on sales whose prior close had VIX / VIX3M > 1.05 (FRED VIXCLS / VXVCLS), sell the 0.12-delta put
        (pick() band 0.05-0.20) instead of 0.20; other sales unchanged.
  roll  idea 3: on a put's expiry session, if the 15:50 spot is in the money by < 1% (0.99 K < S < K), buy it back at the
        15:50 ask and sell the same strike in the expiry nearest 7 days out (5-9 DTE) at the bid, if that nets a credit;
        else let it settle (assignment) as before. Patched into wheel() just before the expiry settle.
  Added 2026-12-26 (ideas 2, 5, 7, 9, 13, 14, 16; stack_patch.py holds the put-spread / calendar patches):
  base   no change (re-run of the live stack; also dumps the wheel log / equity and the put spread's take-profit days)
  ehalf  idea 2: in the mega-cap earnings window sell 0.5x notional at 0.12 delta instead of skipping (window at the fill day)
  pull   idea 5: put delta 0.25 when the 15:50 spot is >= 5% under the 20-day closing high, 0.15 within 1% of it, else 0.20
  wide   idea 7: a Friday 0.20-delta put whose 15:50 bid-ask > 4% of mid is not sold; the same-week Friday put is sold on
         Monday 15:50 instead (shortcut: Monday 15:50, not 10:00; booked on the Friday, strike picked on Monday's chain)
  share  idea 9: put delta 0.25 when the main strategy's stack share (1 - overlays' use at the main weights, prior day,
         engine/.cache/studies/n100c_stackshare.csv from n_putleg.py) < 40%, 0.15 when > 80%, else 0.20
  vixrb  idea 13: monthly put spread re-bought when VIX is >= 20% under its 10-day high instead of after a +3% rally
  stg    idea 14: put spread take profit staged: half at 2x debit, the rest at 4x or expiry
  acal   idea 16: weekly double calendar with the put side at 0.15 and the call side at 0.10 |delta|
  badwk  idea 57 (added 2026-12-26): put delta 0.12 (band 0.05-0.20) when the main strategy's last 5 sessions before the sale day
         (baseline main at the main weights, engine/.cache/studies/n100c_mainret.csv from n57_badwk.py MODE=dump) returned < BW
         (env, default -0.03; TAGX names the run), else 0.20
  QUOTE=15:50 TK=QQQ THREADS=1 VAR=<v> python -W ignore engine/experiments/_run_cached.py engine/experiments/ideas100c/stack_var.py"""
import os, json
import numpy as np
import pandas as pd
C = 'engine/.cache/'
OD = C + 'studies/'
VAR = os.environ['VAR']
TH = float(os.environ.get('TH', '1.05'))                      # d12 gate threshold (robustness run: TH=1.00)
TAG = VAR + ('' if TH == 1.05 else f'_th{TH:.2f}') + os.environ.get('TAGX', '')
WTH = float(os.environ.get('WTH', '0.04'))                    # wide: Friday bid-ask threshold (share of mid)
import engine.experiments.wheel as WH
from engine.backtest import pick
DG = dict(sales=0, cut=0, rolls=[], roll_skip=0)

if VAR == 'roll':
    import inspect, linecache
    src = inspect.getsource(WH.wheel)
    anchor = '        if short and d >= short["exp_s"]:                          # expiry: settle on this close\n'
    patch = '''        if short and d >= short["exp_s"] and short["right"] == "P" and i + 1 < len(sess) and sess[i + 1] not in t.splits and short["n"] == int(short["n"]):
            _g = t.surface(d, "P", bt.rate[d])
            _sp = float(_g.spot.iloc[0]) if _g is not None and len(_g) else S[d]
            if _g is not None and len(_g) and 0.99 * short["strike"] < _sp < short["strike"]:
                _q = t.quote(d, "P", short["strike"], short["expiration"])
                _ask = _q[1] if _q else short["strike"] - _sp
                _n = _g[(_g.strike == short["strike"]) & (_g.dte >= 5) & (_g.dte <= 9)]
                _n = _n.iloc[[(_n.dte - 7).abs().argmin()]] if len(_n) else _n
                if len(_n) and _n.bid.iloc[0] > _ask:
                    _r = _n.iloc[0]; n = short["n"]
                    cash += (_r.bid - _ask) * 100 * n
                    k = np.searchsorted(sess, _r.expiration, side="right") - 1; xe = pd.Timestamp(_r.expiration)
                    ROLLS.append((f"{d:%Y-%m-%d}", float(short["strike"]), float(_sp), float(_ask), float(_r.bid), int(n), f"{xe:%Y-%m-%d}"))
                    short = dict(right="P", strike=_r.strike, expiration=_r.expiration, n=n, exp_s=xe if xe > sess[-1] else sess[min(max(k, i + 1), len(sess) - 1)],
                                 bid=_r.bid, spot=_sp, iv=_r.iv, day=d)
                    log.append((d, "rolled out", _r.strike, _r.bid, _r.expiration))
                else:
                    ROLLS.append((f"{d:%Y-%m-%d}", float(short["strike"]), float(_sp), float(_ask), float(_n.bid.iloc[0]) if len(_n) else -1., 0, "skip"))
'''
    assert anchor in src
    src = src.replace(anchor, patch + anchor, 1)
    fn = '/tmp/wheel_roll_patched.py'
    open(fn, 'w').write(src); linecache.checkcache(fn)
    WH.ROLLS = DG['rolls']
    exec(compile(src, fn, 'exec'), WH.__dict__)            # WH.wheel is now the patched function (getsource works via fn)

_wheel = WH.wheel
if VAR == 'd12':
    def _fred(sid):
        import glob
        v = pd.read_parquet(sorted(glob.glob(f'{C}fred/{sid}_*.parquet'))[-1])
        return v.set_index(pd.to_datetime(v['date']))['value'] if 'date' in v else v.iloc[:, 0]
    ratio = (_fred('VIXCLS') / _fred('VXVCLS')).dropna()


if VAR == 'badwk':
    BW = float(os.environ.get('BW', '-0.03'))
    MR = pd.read_csv(f'{OD}n100c_mainret.csv', index_col=0, parse_dates=True).iloc[:, 0]


if VAR == 'share':
    SSH = pd.read_csv(f'{OD}n100c_stackshare.csv', index_col=0, parse_dates=True).iloc[:, 0]


if VAR == 'tbill':                                              # idea 93: 3-month bill (FRED DTB3, %, known the day before)
    import glob as _g
    _v = pd.read_parquet(sorted(_g.glob(f'{C}fred/DTB3_*.parquet'))[-1])
    DTB3 = (_v.set_index(pd.to_datetime(_v['date']))['value'] if 'date' in _v else _v.iloc[:, 0]).astype(float).dropna()
    DTB3.index = pd.to_datetime(DTB3.index)
    TBK = float(os.environ.get('TBK', '0.5'))                   # fire when bill >= TBK x the put's annualised credit


if VAR == 'oiwall':                                             # idea 99: QQQ call open interest by day (ThetaData, on disk)
    import glob as _g
    _fs = {}
    for _p in sorted(_g.glob(f'{C}open_interest/QQQ/*.parquet')):
        _fs[os.path.basename(_p)[:4]] = _p                      # newest file per year
    _oi = pd.concat([pd.read_parquet(p) for p in _fs.values()], ignore_index=True)
    _oi = _oi[_oi['right'].astype(str).str[0].str.upper() == 'C']
    for _c in ('date', 'expiration'):
        _x = _oi[_c]
        _oi[_c] = pd.to_datetime(_x.astype(str), format='%Y%m%d') if np.issubdtype(_x.dtype, np.number) else pd.to_datetime(_x)
    _oi = _oi.drop_duplicates(['date', 'expiration', 'strike'], keep='last')
    OIC = {d: g.set_index(['expiration', 'strike'])['open_interest'] for d, g in _oi.groupby('date')}
    OID = pd.DatetimeIndex(sorted(OIC))
    WALLK = float(os.environ.get('WALLK', '2.0'))
    WB = float(os.environ.get('WB', '0'))                         # >0: wall search band = call delta +- WB (else 0.10-0.30)
    print('oiwall: OI days', len(OID), OID[0], OID[-1], flush=True)


def dsale(f, dl, surf, cash, costs, tag):
    r = pick(surf, dl, 7, (dl - .1, dl + .1), costs)
    if r is None:
        return None
    DG.setdefault(tag, {}); DG[tag][f'{dl:.2f}'] = DG[tag].get(f'{dl:.2f}', 0) + 1
    return r, int(cash // (r.strike * 100))


def make_choose2(bt, t):
    costs = bt.cfg.costs; sess = list(t.close.index); EB = WH.earnings_block(bt.sessions)

    def ch(f, right, surf, sh, cash):
        if VAR == 'oiwall' and right == 'C' and surf is not None and not surf.empty:
            DG['calls'] = DG.get('calls', 0) + 1
            r0 = pick(surf, CD, CDTE, (CD - .1, CD + .1), costs)
            if r0 is None:
                return None
            k = OID.searchsorted(pd.Timestamp(f), side='left') - 1      # prior day's OI only
            if k < 0:
                return None
            g = surf[(surf.expiration == r0.expiration) & surf.delta.abs().between(*((CD - WB, CD + WB) if WB else (.10, .30))) & (surf.bid > 0)
                     & ((surf.ask - surf.bid) <= costs.max_spread_pct * (surf.ask + surf.bid) / 2 + .05)]
            oi = OIC[OID[k]]
            o = pd.Series([oi.get((pd.Timestamp(r0.expiration), float(s)), np.nan) for s in g.strike], g.index).dropna()
            if len(o) < 3:
                DG['nooi'] = DG.get('nooi', 0) + 1
                return None
            j = o.idxmax()
            if o[j] < WALLK * o.median() or g.loc[j].strike == r0.strike:
                return None
            DG['wall'] = DG.get('wall', 0) + 1
            DG.setdefault('walls', []).append((str(f.date()), float(r0.strike), float(g.loc[j].strike), float(r0.delta), float(g.loc[j].delta)))
            return g.loc[j], sh // 100
        if right != 'P' or surf is None or surf.empty:
            return None
        DG['sales'] += 1
        if VAR == 'tbill':
            r0 = pick(surf, .20, 7, (.10, .30), costs)
            if r0 is None:
                return None
            p = DTB3[DTB3.index < f]
            if not len(p):
                return None
            cr = float(r0.bid) / float(r0.strike) * 365 / max(float(r0.dte), 1)
            DG.setdefault('tb', []).append((str(f.date()), round(cr, 4), float(p.iloc[-1]) / 100))
            if float(p.iloc[-1]) / 100 >= TBK * cr:
                return dsale(f, .15, surf, cash, costs, 'deltas')
            return None
        if VAR == 'ehalf':
            i = sess.index(f) if f in sess else 0
            if PUTS0.get(sess[max(i - 1, 0)], True):          # not in the window (as the live rule saw it on the signal day)
                return None
            r = pick(surf, .12, 7, (.05, .20), costs)
            if r is None:
                return None, 0                                  # no sale (as live)
            DG['cut'] += 1; DG.setdefault('half', []).append(str(f.date()))
            return r, int(.5 * cash // (r.strike * 100))
        if VAR == 'pull':
            hi = t.close[t.close.index < f].iloc[-20:].max(); sp = float(surf.spot.iloc[0]); dp = sp / hi - 1
            return dsale(f, .25 if dp <= -.05 else (.15 if dp >= -.01 else .20), surf, cash, costs, 'deltas')
        if VAR == 'share':
            p = SSH[SSH.index < f]; s_ = p.iloc[-1] if len(p) else .6
            return dsale(f, .25 if s_ < .40 else (.15 if s_ > .80 else .20), surf, cash, costs, 'deltas')
        if VAR == 'badwk':
            p = MR[MR.index < f].iloc[-5:]
            return dsale(f, .12 if len(p) == 5 and (1 + p).prod() - 1 < BW else .20, surf, cash, costs, 'deltas')
        if VAR == 'wide' and f.weekday() == 4:
            r = pick(surf, .20, 7, (.10, .30), costs)
            if r is None or (r.ask - r.bid) <= WTH * (r.ask + r.bid) / 2:
                return None
            i = sess.index(f) if f in sess else -1
            if i < 0 or i + 1 >= len(sess):
                return None
            m = sess[i + 1]; sm = t.surface(m, 'P', bt.rate[m])
            r2 = pick(sm, .20, (r.expiration - m).days, (.10, .30), costs) if sm is not None and len(sm) else None
            DG.setdefault('wide', []).append((str(f.date()), float(r.strike), float(r.bid), float(r.ask), str(m.date()),
                                               float(r2.strike) if r2 is not None else None, float(r2.bid) if r2 is not None else None,
                                               str(r2.expiration.date()) if r2 is not None else None, float(r.spot), float(r2.spot) if r2 is not None else None))
            if r2 is None or r2.expiration != r.expiration:
                return None
            return r2, int(cash // (r2.strike * 100))
        return None
    return ch


def make_choose(bt):
    costs = bt.cfg.costs

    def ch(f, right, surf, sh, cash):
        if right != 'P' or surf is None or surf.empty:
            return None
        DG['sales'] += 1
        prev = ratio[ratio.index < f]
        if not len(prev) or prev.iloc[-1] <= TH:
            return None
        r = pick(surf, .12, 7, (.05, .20), costs)
        if r is None:
            return None
        n = int(cash // (r.strike * 100))
        DG['cut'] += bool(n)
        return (r, n) if n else None
    return ch


def wrap(bt, tk, *a, **k):
    if not (tk == 'QQQ' and k.get('cap') == 208_627 and k.get('dte') == 7 and k.get('exp_same')):
        return _wheel(bt, tk, *a, **k)
    global PUTS0, CD, CDTE
    CD, CDTE = (k.get('cd', .20) if not isinstance(k.get('cd', .20), pd.Series) else .20), (k.get('cdte') or k.get('dte'))
    if VAR == 'd12':
        k['choose'] = make_choose(bt)
    if VAR in ('ehalf', 'pull', 'share', 'wide', 'badwk', 'tbill', 'oiwall'):
        PUTS0 = k.get('puts')
        if VAR == 'ehalf':
            k['puts'] = None
        k['choose'] = make_choose2(bt, bt.t[tk])
    eq, log = _wheel(bt, tk, *a, **k)
    DG['n_puts'] = sum(1 for l in log if l[1] == 'sold P'); DG['assigned'] = sum(1 for l in log if l[1] == 'assigned')
    WLOG.append(([[str(x) for x in l] for l in log], eq))
    return eq, log


wrap.__wrapped__ = _wheel
WH.wheel = wrap
s = open('engine/experiments/stack_iter_check.py').read()
s = s[:s.index('W20 = []')]
s = s.replace('"reports/stack_realism.txt", "reports/stack_iter_check.txt"', '"engine/reports/stack_realism.txt", "/tmp/n100c_realism.txt"')
s = s.replace("for k in (3, 4, 5, 6):", "for k in (4,):").replace("for a_ in (0.5, 1.5):", "for a_ in ():")
assert '/tmp/n100c_realism.txt' in s and 'for k in (4,):' in s
_a1, _a2 = "F3 = restrike(0.03)\n", "add(f'take {k}x, wait', spread(fr=F3, k=k))"
assert _a1 in s and _a2 in s
s = s.replace(_a1, "F3 = restrike(0.03); exec(open('engine/experiments/ideas100c/stack_patch.py').read())\n", 1)
s = s.replace(_a2, "add(f'take {k}x, wait', SPV(fr=FRV, k=k))", 1)
WLOG = []
exec(s)
pd.DataFrame({k: v for k, v in G.items()}).to_csv(f'{OD}n100c_stack_{TAG}.csv')
DG['spx'] = SPX
if WLOG:
    DG['wlog'] = WLOG[-1][0]
    pd.DataFrame({'wheel_eq': WLOG[-1][1], 'held': pd.Series(held).astype(float) if 'held' in globals() else np.nan}).to_csv(f'{OD}n100c_wheel_{TAG}.csv')
json.dump(DG, open(f'{OD}n100c_diag_{TAG}.json', 'w'), indent=1, default=str)
print('saved', TAG, {k: (v if k != 'rolls' else len(v)) for k, v in DG.items()})
