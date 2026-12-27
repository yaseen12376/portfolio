"""Small islands of skin in the red knit, or of red in skin: something pokes through. python flecks.py <frames dir> ..."""
import sys,glob,os,cv2,numpy as np
from concurrent.futures import ThreadPoolExecutor
cv2.setNumThreads(1)
def one(p):
    a=cv2.imread(p,-1)
    if a is None or a.shape[2]<4: return None
    m=a[...,3]>200; b=a[...,:3].astype(np.int16); B,G,R=b[...,0],b[...,1],b[...,2]
    red=m&(R>40)&(G*3<R)&(B*2.2<R); skin=m&(R>120)&(G*10>R*5)&(G*10<R*9)&(B<G); out=[]
    n,l,s,c=cv2.connectedComponentsWithStats(skin.astype(np.uint8),8)
    for i in range(1,n):
        x,y,w,h,ar=s[i]
        if 6<=ar<=260:
            y0,y1,x0,x1=max(y-4,0),y+h+4,max(x-4,0),x+w+4; ring=np.ones((y1-y0,x1-x0),bool); ring[4:-4,4:-4]=False; ring=ring[:red[y0:y1,x0:x1].shape[0],:red[y0:y1,x0:x1].shape[1]]
            if red[y0:y1,x0:x1][ring].mean()>0.80: out.append((int(x+w/2),int(y+h/2),int(ar)))
    return os.path.basename(p)[2:6],out
for d in sys.argv[1:]:
    fs=sorted(glob.glob(d+'/*.png'))
    with ThreadPoolExecutor(5) as e: r=[x for x in e.map(one,fs) if x and x[1]]
    print(d[-40:],len(fs),'pictures:',r[:40] or 'nothing')
