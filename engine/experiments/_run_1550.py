# Like _run_cached.py, but QQQ option chains are the 15:50 ET NBBO (data.chain_at); reports go to X_1550.txt.
# shortcut: only QQQ has 15:50 chains cached (other tickers stay EOD); spot, signals and the IV/delta solve still use the 16:00 close.
import builtins, os, runpy, engine.data as D
_o = builtins.open
builtins.open = lambda f, m='r', *a, **k: _o(str(f).replace('.txt', '_1550.txt') if ('w' in m or 'a' in m) and str(f).startswith('engine/reports/') else f, m, *a, **k)
_r = os.replace   # same rename for tmp-then-replace report writes, or the replace misses the renamed tmp
os.replace = lambda a, b: _r(*(str(x).replace('.txt', '_1550.txt') if str(x).startswith('engine/reports/') else x for x in (a, b)))
_c = D.chain_eod
def chain_eod(tk, year, max_dte=60):
    os.environ["QUOTE"] = "15:50" if tk == "QQQ" else ""
    try: return _c(tk, year, max_dte)
    finally: os.environ.pop("QUOTE")
D.chain_eod = chain_eod
runpy.run_path('engine/experiments/_run_cached.py', run_name='__main__')
