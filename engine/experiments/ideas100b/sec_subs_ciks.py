"""Write engine/.cache/sec_xbrl/subs_ciks.txt = CIKs ever in the top-1000 universe since 2012 (input for sec_fetch_extra.py subs)."""
import sys; sys.path.insert(0, 'engine/experiments/ideas100b')
import pandas as pd, sec_lib as L
P = L.panel(); U = L.univ(P, 1000)
U = U[U.index >= pd.Period('2012-01', 'M')]
c = sorted(U.columns[U.any()].tolist())
open(L.X + 'subs_ciks.txt', 'w').write('\n'.join(str(x) for x in c))
print('ciks', len(c))
