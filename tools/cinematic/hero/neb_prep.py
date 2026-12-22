import cv2,numpy as np
g=cv2.imread('/tmp/n.png').astype(np.float32)/255
W,H=800,1040
b=cv2.resize(g,(W,H),interpolation=cv2.INTER_LANCZOS4).clip(0,1)**2.2
Y=(b@np.array([.1,.6,.3],np.float32))
# colour: melt the hard-edged teal/pink patches into gas-like gradients, keep luminance (and so the likeness) as is
c=b/(Y[...,None]+.004)
cs=np.dstack([cv2.ximgproc.guidedFilter(cv2.GaussianBlur(Y,(0,0),3)**.45,c[...,i],14,4e-3) if hasattr(cv2,'ximgproc') else cv2.GaussianBlur(c[...,i],(0,0),8) for i in range(3)])
cs=.75*cs+.25*cv2.GaussianBlur(c,(0,0),18);cs=cs/(cs@np.array([.1,.6,.3],np.float32))[...,None]
m=cs.mean(2,keepdims=True);cs=cs*np.array([1.08,1.0,.93],np.float32);cs=m+(cs-m)*1.16
Y2=cv2.bilateralFilter((Y**.45).astype(np.float32),7,.05,3)**(1/.45)
small=.5*cv2.GaussianBlur(Y2,(0,0),1.3)+.5*cv2.GaussianBlur(Y,(0,0),.7)
J=cv2.GaussianBlur(Y2**.45,(0,0),2.2);gx=cv2.Sobel(J,cv2.CV_32F,1,0,ksize=5);gy=cv2.Sobel(J,cv2.CV_32F,0,1,ksize=5)
s=5.5;a,d,o=[cv2.GaussianBlur(v,(0,0),s) for v in(gx*gx,gy*gy,gx*gy)]
th=.5*np.arctan2(2*o,a-d)+np.pi/2
coh=np.sqrt((a-d)**2+4*o*o)/(a+d+1e-7)
gas=np.clip((cv2.GaussianBlur(Y,(0,0),9)-.006)/.03,0,1)
np.dstack([(small[...,None]*cs)[...,::-1],np.cos(th),np.sin(th),coh,gas]).astype(np.float32).tofile('neb_in.raw')
