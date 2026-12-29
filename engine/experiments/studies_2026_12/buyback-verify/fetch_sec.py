"""data.sec.gov only (www / efts refused this client and are not used). One request at a time, >= 0.55 s apart, everything cached.
Any 403 / 429 stops all SEC requests. CIKs: tracked git files, else the hand list below; each is checked against the submissions record."""
import json, time, requests, pathlib, sys, pandas as pd
D = pathlib.Path('engine/experiments/buyback_verify/cache/sec'); D.mkdir(parents=True, exist_ok=True)
git = json.load(open('engine/experiments/buyback_verify/cik_git.json'))
HAND = dict(AAL=6201, AGN=1578845, ASML=937966, BA=12927, CHK=895126, FB_old=1326801, FCX=831259, FI=798354, FISV=798354, FISV_old=798354, GOOGL=1652044,
  GOOG=1652044, GS=886982, INTU=896878, JD=1549802, LMT=936468, PDD=1737806, QCOM=804328, RAD=84129, SPOT=1639920, T=732717, TMO=97745, TSLA=1318605, TSM=1046179,
  UNP=100885, WYNN=1174922, XPEV=1810997, AA=1675149, AIR=1750, AIZ=1267238, APTV=1521332, BHF=1685040, BIG=768835, CC=1627223, CCC=1818201, CE=1306830, CHX=1723089,
  CIVI=1509589, CL=21665, CPB=16732, DENN=852772, DFS=1393612, DVAX=1029142, ESNT=1448893, FL=850209, GES=912463, HI=1417398, HMN=850141, HUBB=48898, HUM=49071,
  IBP=1580905, IOSP=1054905, IVT=1307748, JNPR=1043604, LNW=750004, MBI=814585, MGNI=1595974, MLNK=1834494, MSFT=789019, NWL=814453, NXST=1142417, ODFL=878927,
  ODP=800240, PDCO=891024, PFG=1126328, PM=1413329, PPBI=1028918, REVG=1687221, RWT=930236, SHYF=743238, SNV=18349, ST=1477294, TBI=768899, TGNA=39899, THRM=903129,
  THS=1320695, TILE=715787, TRMB=864749, TRN=99780, VRNT=1166388, WCC=929008, WOW=1701051, ZBRA=877212, BNY=1390777)
p = pd.read_csv('engine/reports/swing_borrow_split_rows.csv'); A = sorted(p[p.entry == 'pullback10'].t.unique())
E = pd.read_csv('engine/reports/buyback_authsize_rows.csv'); B = sorted(E[(E.sz >= .05) & (E.mcap >= 1e9)].dropna(subset=['oc']).ticker.unique())
M = {t: (HAND.get(t) or git[t][0]) for t in set(A) | set(B) if t in HAND or t in git}
json.dump(M, open('engine/experiments/buyback_verify/cik_map.json', 'w'))
S = requests.Session(); S.headers.update({'User-Agent': 'rotation-engine/1.0', 'Accept-Encoding': 'gzip'})
last = 0; n = 0
def get(path, dst):
    global last, n
    if dst.exists(): return
    time.sleep(max(0, .55 - (time.time() - last))); last = time.time()
    r = S.get('https://data.sec.gov' + path, timeout=60); n += 1
    if r.status_code in (403, 429): print('STOP', r.status_code, path, 'after', n, flush=True); sys.exit(3)
    if r.status_code != 200: print('miss', r.status_code, path, flush=True); return
    j = r.json()
    if 'submissions' in path: j = {k: j.get(k) for k in ('cik', 'name', 'tickers', 'exchanges', 'sic', 'sicDescription', 'formerNames')}
    tmp = dst.with_suffix('.tmp'); json.dump(j, open(tmp, 'w')); tmp.rename(dst)
for c in sorted({M[t] for t in A if t in M}): get(f'/api/xbrl/companyfacts/CIK{c:010d}.json', D / f'facts_{c}.json')
print('companyfacts done', n, flush=True)
for c in sorted(set(M.values())): get(f'/submissions/CIK{c:010d}.json', D / f'sub_{c}.json')
print('submissions done', n, 'no CIK:', [t for t in set(A) | set(B) if t not in M], flush=True)
