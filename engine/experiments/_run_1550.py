# Like _run_cached.py with QUOTE=15:50 (data.chain_at: every option chain is the 15:50 ET NBBO); reports go to X_1550.txt.
# shortcut: spot, signals and the IV/delta solve still use the 16:00 close; 5-minute QQQ bars would align them.
import builtins, os, runpy
os.environ["QUOTE"] = "15:50"
_o = builtins.open
builtins.open = lambda f, m='r', *a, **k: _o(str(f).replace('.txt', '_1550.txt') if 'w' in m and str(f).startswith('engine/reports/') else f, m, *a, **k)
runpy.run_path('engine/experiments/_run_cached.py', run_name='__main__')
