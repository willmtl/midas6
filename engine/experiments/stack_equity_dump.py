"""Dump the live stack's daily equity ("A+3D take 4x, wait" in stack_iter_check.py) for blending/overlay research.
Run: python -m engine.experiments._run_cached engine/experiments/stack_equity_dump.py (EOD chains: no chain_1550 cache). Report append stripped."""
src = open('engine/experiments/stack_iter_check.py').read()
src = src.replace("open('engine/reports/stack_iter_check.txt', 'a').write('\\n'.join(out) + '\\n')", "pass")
g = {"__name__": "__main__"}
exec(compile(src, 'stack_iter_check.py', 'exec'), g)
G = g['G']
print([k for k in G])
k = next(k for k in G if 'take 4x, wait' in k)
G[k].rename('stack').to_csv('engine/reports/stack_equity_eod.csv')
print(k, G[k].index[0], G[k].index[-1], G[k].iloc[-1])
