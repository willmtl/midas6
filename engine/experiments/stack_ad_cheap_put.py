"""A+D + a cheap QQQ put bought every week or every day as crash cover, stack realism all-in, 2026-12-19
(user: A+D too risky; "buy cheap 0 day put every day to compensate or weekly").
A 0DTE put bought at the open expires at that close, so it never covers the overnight gap that hurts A+D;
the daily variant buys the nearest expiry (~1 day) at the close, sold at the next close. ratio = put shares / wheel shares-equity.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/stack_ad_cheap_put.py"""
src = open('engine/experiments/stack_realism.py').read()
legs = """HB['first'] = set(pd.Series(sess, sess).groupby(sess.to_period('W')).first())
pW3, pW5 = overlay_b(e, otm=0.03, dte=7, ratio=1.0, k=1e9), overlay_b(e, otm=0.05, dte=7, ratio=1.0, k=1e9)
HB['first'] = set(sess)
pN2, pN4 = overlay_b(e, otm=0.02, dte=1, ratio=1.0, k=1e9), overlay_b(e, otm=0.04, dte=1, ratio=1.0, k=1e9)
V = {'wheel alone': 0 * e, 'D daily': pD, 'A+D daily': pA + pD, 'A+D+H daily': pA + pD + pH,
     'A+D + weekly 3% put': pA + pD + pW3, 'A+D + weekly 5% put': pA + pD + pW5,
     'A+D + daily 2% put': pA + pD + pN2, 'A+D + daily 4% put': pA + pD + pN4}
O = t.bars.open"""
exec(src[src.index('import numpy'):].replace("O = t.bars.open", legs, 1).replace("reports/stack_realism.txt", "reports/stack_ad_cheap_put.txt"))
