# Dump the live stack's namespace (wheel equity e, leg $ P&L series, G variant equities, trade logs) to a pickle for ideas25 tests.
import pickle, pandas as pd
s = open('engine/experiments/stack_iter_check.py').read()
s = s.replace("open('engine/reports/stack_iter_check.txt', 'a').write('\\n'.join(out) + '\\n')\n", "")
s = s.replace('"reports/stack_realism.txt", "reports/stack_iter_check.txt"', '"engine/reports/stack_realism.txt", "/tmp/ideas25_scratch.txt"')
exec(s)
keep = {k: v for k, v in list(globals().items()) if isinstance(v, (pd.Series, pd.DataFrame)) and not k.startswith('_')}
keep['G'] = G; keep['WP'] = WP; keep['logA'] = logA; keep['V'] = V; keep['AS'] = AS
pickle.dump(keep, open('engine/.cache/ideas25_legs.pkl', 'wb'))
print('saved', sorted(k for k in keep))
