import sys,zipfile,glob,re,csv
import xml.etree.ElementTree as ET
from concurrent.futures import ProcessPoolExecutor
def tx(e,p): 
    x=e.find(p); return re.sub(r'\s+',' ',re.sub('<[^>]+>',' ',x.text)).strip() if x is not None and x.text else ''
def one(z):
    o={}
    zf=zipfile.ZipFile(z)
    for n in zf.namelist():
        if not n.endswith('.xml'): continue
        raw=zf.read(n)
        if b'<amendment>' not in raw or b'recordedVote' not in raw: continue
        r=ET.fromstring(raw);b=r.find('bill')
        k=f"{(tx(b,'type') or tx(b,'billType'))}{tx(b,'number') or tx(b,'billNumber')}-{tx(b,'congress')}"
        for a in b.iterfind('.//amendments/amendment'):
            d=tx(a,'purpose') or tx(a,'description')
            for ac in a.iter('item'):
                rv=ac.find('.//recordedVotes/recordedVote')
                if rv is None: continue
                t=tx(ac,'text')
                key=(tx(rv,'chamber'),tx(rv,'congress'),tx(rv,'sessionNumber'),tx(rv,'rollNumber'))
                if key not in o or (not o[key][2] and d): o[key]=[k,tx(rv,'date'),d,t,tx(a,'type')+tx(a,'number')]
    return o
if __name__=='__main__':
    D={}
    with ProcessPoolExecutor() as ex:
        for o in ex.map(one,sorted(glob.glob(sys.argv[1]+'/*.zip'))): D.update(o)
    w=csv.writer(open(sys.argv[2],'w'));w.writerow('chamber congress sess roll bill ts desc text amd'.split())
    for k,v in sorted(D.items()): w.writerow([*k,*v])
    from collections import Counter
    print(len(D),Counter((k[0],k[1]) for k in D)); print('nodesc',sum(not v[2] for v in D.values()))
