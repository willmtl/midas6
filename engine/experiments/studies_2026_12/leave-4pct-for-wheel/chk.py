import pandas as pd,numpy as np
from sim import wheel,C,cal,pos,q
import an
R=an.R;P=an.P
print('\n######## CHECKS')
an.tab(P[P.d.dt.year!=2020],'wh','vxn',[0,20,25,30,35,45,200],'pullback10 excluding 2020 (fresh)')
an.tab(P[P.d.dt.year!=2020],'wb','vxn',[0,20,25,30,35,45,200],'pullback10 excluding 2020 (logged)')
# one observation per trade per bucket (first day in it)
F=P[P.k>0].sort_values('k');F=F.assign(b=pd.cut(F.vxn,[0,20,25,30,35,45,200],right=False)).drop_duplicates(['t','din','b'])
an.tab(F,'wh','vxn',[0,20,25,30,35,45,200],'first day per trade in each bucket (fresh)')
an.tab(P[P.left<=5],'wh','vxn',[0,25,35,200],'5 or fewer sessions left')
# fresh wheel sanity: average 21-session result over all days
z=[wheel(i,i+21)-1 for i in range(pos[pd.Timestamp('2020-03-02')],pos[pd.Timestamp('2025-11-10')],3)]
print('fresh wheel avg 21 sessions %',np.mean(z)*100,'annual',((1+np.mean(z))**12-1)*100)
d=pd.Timestamp('2025-04-21');c=C.loc[d];print(c.to_dict(),wheel(pos[d],pos[d]+10))
x=P[(P.d==d)].head(3);print(x.to_string())
