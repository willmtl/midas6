from account_backtests import *
if __name__=='__main__':
    with Pool(4) as pool:
        for un,k in(('top 100',200),('all matched',120)):
            R=U[un];v=R.v20.values
            for rn in('skip any vote','skip if vote hurts'):
                s=st(account(R,RULES[rn](v))[0]);q=np.array(pool.map(plac,[(un,rn,20,i) for i in range(k)]));print(un,rn,'tagged',(v!=0).sum(),(v<0).sum(),np.round(s,3),'median random',np.round(np.median(q,0),3),'beats',round(100*(s[1]>q[:,1]).mean(),1),flush=True)
    R=U['top 100'];print(R[R.v20!=0][['t','e','v5','v10','v20']].assign(e=lambda x:ix[x.e]).to_string())
