import sys; sys.path.insert(0, 'engine/experiments/ideas25')
from _h import *
s = surface()
D = by_day(s); px, adj = close()
w = weekly_puts(D, px, fridays(sorted(D)))
print(w.describe().T.round(4).to_string()); print(stats(w.set_index('date').ret, label='weekly 0.20 put'))
