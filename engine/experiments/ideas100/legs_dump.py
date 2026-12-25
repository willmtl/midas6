# live stack legs ($ on the wheel-alone path, from stack_parts.py) + stack equity -> engine/.cache/studies/ideas100_legs.parquet
import pandas as pd
src = open('engine/experiments/stack_parts.py').read().replace("open('engine/reports/stack_parts.txt', 'w')", "open('/dev/null', 'w')")
exec(src)
pd.DataFrame({**{k: v for k, v in parts.items()}, 'wheel_eq': e, 'stack_eq': G['A+3D take 4x, wait']}).to_parquet('engine/.cache/studies/ideas100_legs.parquet')
print('saved')
