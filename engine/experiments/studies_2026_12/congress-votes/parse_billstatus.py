import zipfile,sys,json,re,glob,os
import xml.etree.ElementTree as ET
from multiprocessing import Pool
def g(e,p): 
    x=e.find(p); return (x.text or '').strip() if x is not None else ''
KEY=re.compile(r'passed|agreed to|failed|rejected|not invoked|invoked|veto|became public law|signed by president|ordered to be reported|presented to president|laid on the table',re.I)
def job(f):
    out=[]; z=zipfile.ZipFile(f)
    for n in z.namelist():
        r=ET.fromstring(z.read(n)); b=r.find('bill')
        acts=[]; has=False
        for a in b.findall('actions/item'):
            t=g(a,'text'); rv=[{k:g(v,k) for k in('chamber','rollNumber','sessionNumber','date','url')} for v in a.findall('recordedVotes/recordedVote')]
            if rv or KEY.search(t): acts.append(dict(d=g(a,'actionDate'),tm=g(a,'actionTime'),ty=g(a,'type'),c=g(a,'actionCode'),t=t[:500],rv=rv))
            if rv or re.search(r'passed (house|senate)|passed/agreed|became public law|veto',t,re.I): has=True
        if not has: continue
        S=b.findall('summaries/summary'); s=max(S,key=lambda q:g(q,'actionDate')) if S else None
        out.append(dict(c=g(b,'congress'),type=g(b,'type'),n=g(b,'number'),title=g(b,'title'),area=g(b,'policyArea/name'),
          subj=[g(i,'name') for i in b.findall('subjects/legislativeSubjects/item')],titles=[g(i,'title') for i in b.findall('titles/item')][:12],
          intro=g(b,'introducedDate'),laws=[g(l,'number') for l in b.findall('laws/item')],
          sum=re.sub(r'<[^>]+>',' ',g(s,'text')) if s is not None else '',acts=acts))
    return out
if __name__=='__main__':
    with Pool(4) as p: R=[b for o in p.imap_unordered(job,sorted(glob.glob('/home/user/cg/bs/*.zip'))) for b in o]
    json.dump(R,open('/home/user/cg/bills.json','w'))
    rv={(v['chamber'],v['url'],v['rollNumber'],v['date'][:4]) for b in R for a in b['acts'] for v in a['rv']}
    print(len(R),'bills w floor action;',len(rv),'roll calls;',sum(bool(b['laws']) for b in R),'laws')
