import pandas as pd, subprocess, re, json, collections
c=collections.defaultdict(collections.Counter)
fs=subprocess.run("git ls-files | grep -E '\\.csv$'",shell=True,capture_output=True,text=True).stdout.split()
for f in fs:
    try: h=pd.read_csv(f,nrows=0).columns
    except Exception: continue
    tc=[x for x in ('ticker','t','tk','symbol','Ticker') if x in h]
    if 'cik' in h and tc:
        d=pd.read_csv(f,usecols=['cik',tc[0]]).dropna().drop_duplicates(); print(f,len(d))
        for a,b in zip(d.cik,d[tc[0]]):
            try: c[str(b)][int(a)]+=1
            except Exception: pass
p=pd.read_csv('engine/reports/swing_borrow_split_rows.csv'); A=sorted(p[p.entry=='pullback10'].t.unique())
E=pd.read_csv('engine/reports/buyback_authsize_rows.csv'); B=sorted(E[(E.sz>=.05)&(E.mcap>=1e9)].dropna(subset=['oc']).ticker.unique())
json.dump({t:list(c[t]) for t in set(A)|set(B) if t in c},open('engine/experiments/buyback_verify/cik_git.json','w'))
print('A missing',[t for t in A if t not in c]); print('B missing',len([t for t in B if t not in c]),' '.join(t for t in B if t not in c)); print('multi',{t:list(c[t]) for t in set(A)|set(B) if len(c.get(t,[]))>1})
