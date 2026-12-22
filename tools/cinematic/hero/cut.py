import cv2,numpy as np
im=cv2.imread('/tmp/h.png');H,W=im.shape[:2];b=np.load('seg_b.npy')
poly=np.array([(372,512),(392,492),(425,470),(468,442),(488,420),(508,384),(528,362),(556,349),(615,351),(680,344),(716,320),(740,300),(900,300),(960,372),(1040,418),(1062,440),(1090,484),(1100,580),(372,580)],np.int32)
P=np.zeros((H,W),np.uint8);cv2.fillPoly(P,[poly],1)
k=lambda n:cv2.getStructuringElement(2,(n,n))
g=np.full((H,W),2,np.uint8);g[b>.12]=3;g[(P>0)]=3;g[(b>.85)|(cv2.erode(P,k(25))>0)]=1;g[(cv2.dilate(((b>.10)|(P>0)).astype(np.uint8),k(15))==0)]=0
g[:300][b[:300]<.05]=0
m=g.copy();cv2.grabCut(im,m,None,np.zeros((1,65)),np.zeros((1,65)),6,cv2.GC_INIT_WITH_MASK)
M=((m==1)|(m==3)).astype(np.uint8)
hd=np.zeros((H,W),np.uint8);hd[:318]=1
M=np.where(hd>0,(b>.5).astype(np.uint8),M);M[300:484,868:]=(b[300:484,868:]>.5);M=cv2.morphologyEx(M,cv2.MORPH_OPEN,k(5));M=cv2.morphologyEx(M,cv2.MORPH_CLOSE,k(7))
n,l,s,_=cv2.connectedComponentsWithStats(M);M=(l==1+s[1:,4].argmax()).astype(np.float32)
a=cv2.GaussianBlur(cv2.erode(M,k(3)),(0,0),.9);a[:310]=np.minimum(np.maximum(a[:310],0),np.clip(b[:310]*1.25-.12,0,1))
a*=1-np.clip((np.arange(H)-522)/40,0,1)[:,None]
# title / crown / underline / handle: bright or orange strokes plus their black outline
hs=cv2.cvtColor(im,cv2.COLOR_BGR2HSV).astype(int);T=np.zeros((H,W),np.uint8)
wh=((im.min(2)>150)).astype(np.uint8);og=((hs[...,0]>4)&(hs[...,0]<20)&(hs[...,1]>190)&(hs[...,2]>215)).astype(np.uint8)
T[95:292,118:562]=wh[95:292,118:562];T[28:120,396:500]|=og[28:120,396:500];T[284:322,228:508]|=og[284:322,228:508]
n,l,s,_=cv2.connectedComponentsWithStats(T);T=np.isin(l,[i for i in range(1,n) if s[i,4]>25]).astype(np.uint8)
T[306:,:352]=0;T=cv2.morphologyEx(T,cv2.MORPH_CLOSE,k(9));Tb=cv2.dilate(T,k(17));Tb[:122,396:500]=cv2.dilate(T,k(5))[:122,396:500]
def rr(x0,y0,x1,y1,r):
    z=np.zeros((H*4,W*4),np.uint8);x0,y0,x1,y1,r=[int(v*4) for v in(x0,y0,x1,y1,r)];cv2.rectangle(z,(x0+r,y0),(x1-r,y1),255,-1);cv2.rectangle(z,(x0,y0+r),(x1,y1-r),255,-1)
    for c in((x0+r,y0+r),(x1-r,y0+r),(x0+r,y1-r),(x1-r,y1-r)):cv2.circle(z,c,r,255,-1)
    return cv2.resize(z,(W,H),interpolation=cv2.INTER_AREA)/255.
Tb[150:215,:121]=0;Tb[20:100,497:]=0
t=cv2.GaussianBlur(Tb.astype(np.float32),(0,0),.8)
hud=np.maximum(t,rr(125,319,409,374,11))
for r in((49,485,382,545),(410,485,759,545),(786,485,1188,545)): hud=np.maximum(hud,rr(*r,10))
np.save('a_me.npy',a);np.save('a_hud.npy',hud)
A=np.maximum(a,hud)[...,None];bg=np.full_like(im,0);bg[:]=(120,150,120);cv2.imwrite('/tmp/cut.png',im*A+bg*(1-A))
