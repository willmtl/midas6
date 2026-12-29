from study import *
import pickle
for W in(3,4):
  for thr in(-.03,-.05):
    D=build(W,thr);pd.to_pickle(D,f'data/D{W}_{int(-thr*100)}.pkl');F=first(D)
    norm=F.cap.between(.5,1.5);sh=F.cap<=.5
    print(f'\n== W{W} QQQ<={thr}: days {D.d.nunique()} episodes {F.d.nunique()} rows {len(F)} shielded share {sh.mean():.2f}')
    for n,m in dict(shield=sh,shield_z1=F.z>=1,pos=F.sr>0,overfall=F.cap>=1.5).items():
      print(n,m.sum(),spread(F,m,norm))
