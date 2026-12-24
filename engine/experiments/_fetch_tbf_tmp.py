import engine.data as D
for y in range(2020, 2027):
    for f in (D.chain_eod, D.open_interest):
        try:
            df = f('TBF', y); print(f.__name__, y, len(df), flush=True)
        except Exception as x: print(f.__name__, y, 'ERR', str(x)[:120], flush=True)
