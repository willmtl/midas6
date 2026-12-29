import sys,pickle;sys.argv=['x','opt/qqq','data/ndx.csv','data/vxn.csv','data/tb.csv','out'];sys.path.insert(0,'w')
import iterate as t
if __name__=='__main__': G=t.load();pickle.dump(G,open('out/chains.pkl','wb'),4);print(G['ix'][0],G['ix'][-1])
