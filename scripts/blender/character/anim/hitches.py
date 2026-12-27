# Where his hands stop halfway through a movement (fast, slow, fast) and where they are kicked: python hitches.py <act.npz>
# Good: no hitch above about 8 px on both sides except where he takes or leaves something; no kick above 5 px a picture.
import sys,numpy as np; sys.path.insert(0,'.')
from rig import IX
d=np.load(sys.argv[1]); size=445
for s in 'LR':
    p=d['joints'][:,IX['hand.'+s]]*size; v=np.linalg.norm(np.diff(p,axis=0),axis=1); a=np.linalg.norm(np.diff(p,2,axis=0),axis=1); out=[]
    for i in range(2,len(v)-2):
        if v[i]<=v[i-1] and v[i]<v[i+1]:
            l=v[max(0,i-9):i].max(); r=v[i+1:i+10].max()
            if min(l,r)>5 and v[i]<0.45*min(l,r): out.append('%.2fs %.0f-%.0f-%.0f'%(i/30,l,v[i],r))
    print('hand',s,'hitches (fast-slow-fast, px a picture):',out,'| hardest kicks:',[('%.2f'%((k+1)/30),round(float(a[k]),1)) for k in np.argsort(-a)[:7]])
