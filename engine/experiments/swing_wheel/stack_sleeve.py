# live stack (stack_equity_dump.py -> engine/.cache/stack_equity.csv) + pullback swing sleeve funded from the stack while a trade is open.
# shortcut: daily rebalance; stack legs from close-based _run_cached, sleeve from 15:50 swing paths.
src = open('engine/experiments/swing_wheel/swing_sleeve.py').read()
exec(src[:src.index('print(')])
E = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)
for col in [c for c in E if 'take 4x, wait' in c or 'base (mid)' in c]:
    x = E[col].dropna(); sr = x.pct_change().fillna(0).reindex(sess).fillna(0)
    print(f"{col:40s} {st(x.reindex(sess).dropna())}")
    for e, m in (('pullback10', T.r.notna()), ('k0', T.r.notna())):
        for w, S in ((.2, 5), (.3, 5), (.5, 10)):
            R, N = sleeve(T[(T.entry == e) & m], S)
            print(f"{'  + '+e+f' w{w:.0%} S{S} funded':40s} {st(CAP * (1 + (1 - w * N) * sr + w * R).cumprod())}")
