import sys,os,glob,pandas as pd,concurrent.futures as cf,px
f=[x for x in glob.glob('sp/r/*.csv') if 'Historical Components' in x];print(f)
H=pd.read_csv(sorted(f)[-1],parse_dates=['date']).set_index('date').tickers.str.split(',')
T=sorted({t.replace('.','-') for s in H[H.index>='2009-01-01'] for t in s})
os.makedirs('ax',exist_ok=True)
def g(t):
    if os.path.exists(f'ax/{t}.pkl'): return
    try: d=px.get(t)
    except Exception: d=None
    if d is None or len(d)<300: return t
    d.to_pickle(f'ax/{t}.pkl')
with cf.ThreadPoolExecutor(10) as p: m=[x for x in p.map(g,T) if x]
print(len(T),'names, missing',len(m),m)
