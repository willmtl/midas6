# real switch (restart cost included) on 4% day signals that ended positive (hindsight ceiling)
src = open('engine/experiments/wheel_swing_switch.py').read()
exec(src[:src.index('out = [DOC')])
g = T[T.rule.str.contains('4%') & (T.r > 0)]
x, n = switch(g)
print(f"winners only, real switch: {st(x)}   switches {n}, signals {len(g)}")
