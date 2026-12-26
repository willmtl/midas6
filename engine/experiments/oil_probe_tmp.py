src = open('engine/experiments/swing_wheel/goal_round6.py').read()
exec(src[:src.index('for th in')])
print(list(O.columns)); print(ix[0], ix[-1], IS.sum(), (~IS).sum(), Gv.shape, Ov.shape)
