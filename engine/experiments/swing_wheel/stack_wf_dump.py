# Runs one stack lineage script with its report writes sent to /dev/null and saves every variant's daily all-in equity (G)
# to engine/.cache/stack_wf/<script>.csv, for the honest walk-forward over the stack's selection (stack_wf.py).
import builtins, os, sys, pandas as pd
name = sys.argv[-1]
_open = builtins.open
def quiet(f, mode='r', *a, **k):
    if isinstance(f, str) and 'reports/' in f and mode[0] in 'wa':
        f = os.devnull
    return _open(f, mode, *a, **k)
builtins.open = quiet
g = {'__name__': '__main__'}
exec(_open(f'engine/experiments/{name}.py').read(), g)
os.makedirs('engine/.cache/stack_wf', exist_ok=True)
pd.DataFrame(g['G']).to_csv(f'engine/.cache/stack_wf/{name}.csv')
print(name, len(g['G']), 'variants')
