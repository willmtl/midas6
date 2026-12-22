# live stack daily equity (stack_iter_check.py variants, all-in) to stdout as CSV after a '#CSV' line, for blending with the swing sleeve
import sys, pandas as pd
s = open('engine/experiments/stack_iter_check.py').read()
s = s.replace("open('engine/reports/stack_iter_check.txt', 'a').write('\\n'.join(out) + '\\n')\n", "")
s = s.replace('"reports/stack_realism.txt", "reports/stack_iter_check.txt"', '"engine/reports/stack_realism.txt", "/dev/null"')  # don't overwrite stack_iter_check's report
exec(s)
print('#CSV'); pd.DataFrame({k: v for k, v in G.items()}).to_csv(sys.stdout)
