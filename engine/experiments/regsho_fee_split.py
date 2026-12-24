# Reg SHO joiners: 20-session short split by IBKR entry borrow fee (reads regsho_lead_deep_rows.csv). deck-stack exec backend -- python -W ignore engine/experiments/regsho_fee_split.py
import pandas as pd
R=pd.read_csv('engine/reports/regsho_lead_deep_rows.csv',parse_dates=['d']); R=R[R.av0>0]
def st(r):
    r=r.dropna(); top=max(1,len(r)//20)
    return f'n {len(r):3d} med {r.median()*100:+5.1f} win {(r>0).mean():3.0%} ex-top5% {r.sort_values().iloc[:-top].mean()*100:+5.1f} worst {r.min()*100:+4.0f}'
for name,S in [('>=$10 breakout',R[(R.px>=10)&R.bo]),('>=$10 all joiners',R[R.px>=10]),('>=$5 all joiners',R[R.px>=5]),('>=$2 all joiners',R)]:
    for fc in [10,25,50,100]:
        H=S[S.fee0>=fc]
        for c in ['p20','hedged20']:
            print(f'{name:18s} fee>={fc:3d}% {c:8s} all {st(H[c])} | IS {st(H[c][~H.oos])} | OOS {st(H[c][H.oos])}')
    H=S[S.fee0>=50]; print('   by year fee>=50 p20:', H.groupby(H.d.dt.year).p20.agg(lambda x: f'{len(x)}:{x.median()*100:+.1f}').to_dict())
