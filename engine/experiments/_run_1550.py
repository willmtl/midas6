# Like _run_cached.py, but every option chain is the 15:50 ET NBBO (user: options priced no later than 15:50, not EOD).
# shortcut: spot, signals and the IV/delta solve still use the 16:00 close; 5-minute QQQ bars would align them.
import runpy, engine.data as D
_c = D.chain_eod
D.chain_eod = lambda tk, year, max_dte=60: _c(tk, year, max_dte, tod="15:50")
runpy.run_path('engine/experiments/_run_cached.py', run_name='__main__')
