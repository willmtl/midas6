s = open('engine/experiments/noise_band_perfect.py').read(); exec(s[:s.index("if __name__")])
F = frame(bars1('QQQ'))
stack = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait'].pct_change().dropna()
for g, lab in (((10, 1.5, 30, 'vwap', 'both'), 'PICK'), ((14, 1., 30, 'paper', 'both'), 'paper'), ((14, 1.5, 60, 'hold', 'both'), 'wide 60m hold')):
    for cost in (1e-4, 2e-4):
        x = run(F, *g, cost=cost)
        out = f"{lab} {cost*1e4:.0f}bp alone {st(x[IS])} | {st(x[OOS])}"
        for sz, xx in (('1x', x), ('vt4', vt(x, F, 4))):
            xx = xx.reindex(stack.index).fillna(0)
            for w in (.3, .5):
                m = stack + w * xx
                out += f" || {sz} +{w}: {st(m[IS])} | {st(m[OOS])}"
        print(out, flush=True)
