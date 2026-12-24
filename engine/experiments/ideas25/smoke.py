import sys; sys.path.insert(0, 'engine/experiments/ideas25')
from _h import *
s = surface(); print(len(s), s.date.min(), s.date.max()); print(s.describe().T.round(3).to_string())
D = by_day(s); px = close()
w = weekly_puts(D, px, fridays(sorted(D)))
print(w.describe().T.round(4).to_string()); print(stats(w.set_index('date').ret, label='weekly 0.20 put'))
