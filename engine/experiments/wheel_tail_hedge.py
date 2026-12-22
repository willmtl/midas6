"""Tail hedge on the final wheel. (a) wing: every put sold also buys the same-expiry put frac below its strike (a put
spread, wheel(wing=)). (b) overlay: on each month's first session buy QQQ puts `otm` below spot with about `dte` days
left, n = hedge ratio x wheel equity / (100 x spot) contracts (at least 1), paid at the ask, marked daily at the bid,
sold at the bid on the next month's first session (or paid out at intrinsic at expiry). The overlay's P&L is added to
the wheel's equity (the wheel itself is not resized). IS <= 2023, OOS 2024+; 2020-03 and 2022 are the real crashes."""
import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
t, S = bt.t['QQQ'], bt.t['QQQ'].close
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
base = dict(calls=rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP,
            puts=~pd.Series(earnings_block(bt.sessions), sess))
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
dd = lambda e, a, b: f"{(e[a:b] / e[:b].cummax()[a:b] - 1).min() * 100:6.2f}"
show = lambda name, e: print(f"  {name:34s} {f(e)} | {f(e[IS])} | {f(e[OOS])} | {dd(e, '2020-03-02', '2020-04-30')} {dd(e, '2022-01-01', '2022-12-31')}")
e0 = wheel(bt, 'QQQ', **base)[0].reindex(sess).ffill().fillna(CAP)


def overlay(otm, dte, ratio):
    """Daily P&L of the monthly put overlay (cash flows + change in the bid mark)."""
    pnl, pos, prev = pd.Series(0.0, sess), None, 0.0
    first = set(pd.Series(sess, sess).groupby(sess.to_period('M')).first())
    for d in sess:
        s = t.surface(d, 'P', bt.rate.get(d, 0))
        mark = 0.0
        if pos is not None:
            if d >= pos['exp']:                                      # expired: intrinsic
                pnl[d] += max(pos['k'] - S[d], 0) * 100 * pos['n'] - prev; pos = None; prev = 0.0
            else:
                m = s[(s.strike == pos['k']) & (s.expiration == pos['exp'])] if s is not None else []
                mark = m.iloc[0].bid * 100 * pos['n'] if len(m) else prev
                if d in first:                                       # monthly: sell the old one at the bid
                    pnl[d] += mark - prev; pos = None; prev = mark = 0.0
        if d in first and pos is None and s is not None:
            c = s[(s.dte - dte).abs() == (s.dte - dte).abs().min()]
            c = c.iloc[(c.strike - (1 - otm) * S[d]).abs().argmin()]
            n = max(1, round(ratio * e0[d] / (100 * S[d])))
            pos = dict(k=c.strike, exp=c.expiration, n=n); pnl[d] -= c.ask * 100 * n
            mark = c.bid * 100 * n
        if pos is not None:
            pnl[d] += mark - prev; prev = mark
    return pnl.cumsum()


print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd | DD 2020-03..04, DD 2022')
show('final (no hedge)', e0)
for frac in (0.05, 0.10, 0.15):
    show(f'wing {frac:.0%} below the strike', wheel(bt, 'QQQ', **base, wing=(frac, pd.Series(True, sess)))[0].reindex(sess).ffill())
for otm, dte in ((0.05, 30), (0.10, 30), (0.10, 90), (0.20, 90)):
    for ratio in (0.5, 1.0):
        h = overlay(otm, dte, ratio)
        show(f'overlay {otm:.0%} OTM {dte}d x{ratio}', e0 + h)
        print(f"      hedge P&L total ${h.iloc[-1]:,.0f}, 2020-03..04 ${h['2020-04-30'] - h[:'2020-03-02'].iloc[-1]:,.0f}, 2022 ${h['2022-12-30'] - h['2021-12-31']:,.0f}")
