# Merger arb, phrase "per share in cash" (long target, as merger_arb.py). EDGAR answered HTTP 500 there on 2026-12-23:
# retry each request 10x with 10-60 s backoff; a page still failing after that ends the month with what was fetched.
# shortcut: a month cut short by a persistent 500 is cached partial; delete engine/.cache/edgar/efts/per_share_in_cash to refetch.
import time, urllib.error, urllib.request
_open = urllib.request.urlopen
def urlopen(*a, **k):
    for i in range(10):
        try:
            return _open(*a, **k)
        except urllib.error.HTTPError as e:
            if e.code != 500: raise
            time.sleep(min(10 * (i + 1), 60))
    raise StopIteration
urllib.request.urlopen = urlopen
from engine.experiments import buyback_8k
_month = buyback_8k.month
s = open('engine/experiments/swing_wheel/merger_arb.py').read()
s = s.replace("""(('"definitive agreement to be acquired"', 1), ('"at-the-market offering"', -1))""", """(('"per share in cash"', 1),)""")
exec(s)
