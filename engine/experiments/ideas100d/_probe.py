import pandas as pd, glob, os
for f in [sorted(glob.glob('engine/.cache/chain_eod/AMD/*'))[:3], sorted(glob.glob('engine/.cache/open_interest/AMD/*'))[:3], sorted(glob.glob('engine/.cache/gdelt/gkg/*'))[:2], sorted(glob.glob('engine/.cache/gdelt/day/*'))[:2], sorted(glob.glob('engine/.cache/iv_eod/*'))[:3]]:
    print(f)
for f in [sorted(glob.glob('engine/.cache/chain_eod/AMD/*'))[2], sorted(glob.glob('engine/.cache/open_interest/AMD/*'))[0], sorted(glob.glob('engine/.cache/gdelt/gkg/*'))[0], sorted(glob.glob('engine/.cache/gdelt/day/*'))[0]]:
    d = pd.read_parquet(f); print('==', f, d.shape); print(d.head(3).T.to_string()[:1200])
print(len(os.listdir('engine/.cache/gdelt/gkg')), len(os.listdir('engine/.cache/gdelt/day')))
print({t: len(os.listdir('engine/.cache/chain_eod/' + t)) for t in ['AMD', 'NVDA', 'AAPL', 'TSLA', 'META', 'BA']})
