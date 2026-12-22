# Sharpe 4 without shorts, next idea: QQQ wheel variants (other put delta / DTE) at 15:50 as extra streams beside the stack.
# Each variant: own Sharpe, corr with stack, best stack/variant blend (daily rebalance). Results also written to engine/.cache/qqq_variants.txt.
import engine.data as D
_c = D.chain_eod
def chain_eod(tk, year, max_dte=60):
    df = D.chain_at(tk, year, '15:50', max(max_dte, 60))
    return df[(df.expiration - df.date).dt.days <= max_dte].assign(close=lambda x: (x.bid + x.ask) / 2)
D.chain_eod = chain_eod
src = open('engine/experiments/swing_wheel/etf_wheels.py').read()
exec(src[:src.index("for tk in")])
bt = Backtest(dataclasses.replace(Config(), universe=("QQQ",)), "2020-03-02"); calls = WH.rules(bt, "QQQ")["down+intra"]
out = open('engine/.cache/qqq_variants.txt', 'w')
def pr(s): print(s); out.write(s + "\n"); out.flush()
for pd_ in (0.10, 0.20, 0.35):
    for dte in (3, 14, 30):
        try:
            e = WH.wheel(bt, "QQQ", calls=calls, roll=True, pd_=pd_, dte=dte, exp_same=True, cd=0.5, cap=CAP, marks=True)[0]
        except Exception as x:
            pr(f"pd {pd_} dte {dte} failed {x!r}"); continue
        r = e.pct_change().reindex(sr.index).fillna(0)
        pr(f"pd {pd_} dte {dte:2d}  {st(e)}   corr {sr.corr(r):.2f}")
        for w in (0.2, 0.4):
            b = (1 + (1 - w) * sr + w * r).cumprod()
            pr(f"   stack {1-w:.0%} + var {w:.0%}  {st(b)}")
