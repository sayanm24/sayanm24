import cv2,numpy as np,OpenEXR,sys,subprocess
W,H=1920,642;NF=192;T=8.
def L(m): 
    a=OpenEXR.File(f'out_{m}.exr').channels()['RGBA'].pixels[...,[2,1,0,3]].astype(np.float32);return a if a.shape[1]==W else cv2.resize(a,(W,H))
pl,pr,pL,he=L('plate'),L('palmR'),L('palmL'),L('heli');ca_=L('car');wx=np.clip((np.arange(W)-1230)/25,0,1)[None,:,None]*np.clip((np.arange(H)-258)/8,0,1)[:,None,None];pl=(pl*(1-wx)+ca_*wx).astype(np.float32)
sky=np.fromfile('sky_cam.raw','<f4').reshape(H,W,3)[...,::-1].astype(np.float32)
yy,xx=np.mgrid[0:H,0:W].astype(np.float32);TAU=2*np.pi
stars=np.maximum(sky-cv2.GaussianBlur(sky,(0,0),4),0);smooth=sky-stars
rng=np.random.default_rng(4);ph=cv2.resize(rng.random((H//5,W//5)).astype(np.float32),(W,H),interpolation=cv2.INTER_NEAREST)*TAU;kk=cv2.resize(rng.integers(2,7,(H//5,W//5)).astype(np.float32),(W,H),interpolation=cv2.INTER_NEAREST)
# looping shimmer: sum of integer-frequency travelling waves over warped noise
def nz(sx,sy,seed):
    r=np.random.default_rng(seed).normal(size=(int(H/sy)+3,int(W/sx)+3)).astype(np.float32);return cv2.resize(r,(W,H),interpolation=cv2.INTER_CUBIC)
N=[(nz(16,2.2,i),nz(16,2.2,i+50),k) for i,k in((1,3),(2,5),(3,8))]
wm=(np.clip((yy-367)/3,0,1)*np.clip((447-yy)/2,0,1)*np.clip((1300-xx)/12,0,1)).astype(np.float32)
px2=lambda x:x/1736*W
nm=np.exp(-(((xx-px2(1092))/130)**2+((yy-368)/46)**2)**2);fl=np.exp(-(((xx-px2(1092))/190)**2+((yy-545)/95)**2)**2);ng=np.clip(nm+fl*.8,0,1)[...,None].astype(np.float32)
cs=pl[...,:3];red=((cs[...,2]>.35)&(cs[...,2]>5*cs[...,1])&(xx>1290)&(yy>250)&(yy<420)).astype(np.float32);red=np.clip(cv2.GaussianBlur(cv2.dilate(red,np.ones((5,5))),(0,0),3),0,1)[...,None]
bc=((cs[...,2]>.6)&(cs[...,2]>5*cs[...,1])&(yy<330)&(xx<1750)&(yy<300)).astype(np.float32);bc[:, :]*=(yy<285);bc=np.clip(cv2.GaussianBlur(cv2.dilate(bc,np.ones((5,5))),(0,0),1.5)*1.3,0,1)[...,None]
bx=((xx//46).astype(int)*37%11/11.*TAU).astype(np.float32)[...,None]
def sway(a,cx,cy,R,amp,p,t):
    d=np.sqrt((xx-cx)**2+(yy-cy)**2);k=np.clip(d/R,0,1.4)**1.6*np.clip((cy+R*1.05-yy)/(R*.5),0,1)
    dx=amp*k*(np.sin(TAU*t/T+p)+.35*np.sin(TAU*3*t/T+p*2+d*.03));dy=amp*.45*k*np.sin(TAU*2*t/T+p+xx*.012)
    return cv2.remap(a,xx-dx.astype(np.float32),yy-dy.astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
ys,xs=np.where(he[...,3]>.3);hx0,hx1,hy0,hy1=xs.min()-6,xs.max()+7,ys.min()-6,ys.max()+7;HC=he[hy0:hy1,hx0:hx1]
hubx=hx0+(hx1-hx0)*.62;huby=hy0+5
def over(b,a): return a[...,:3]+b*(1-a[...,3:])
TH=lambda cx,cy:np.arctan2(yy-cy,xx-cx)
def fronds(a,cx,cy,R,p,t):  # every frond swings on its own phase, tips flutter, gusts roll through
    X=xx-cx;Y=yy-cy;d=np.sqrt(X*X+Y*Y)+1e-3;th=np.arctan2(Y,X);u=TAU*t/T
    k=np.clip(d/R,0,1.25)**1.7*np.clip((cy+R*.98-yy)/(R*.35),0,1)*np.clip((R*1.55-d)/(R*.3),0,1)
    gust=.65+.35*np.sin(u+p)
    s=gust*(9*np.sin(2*u+p+1.7*np.sin(3*th+p))+4.5*np.sin(5*u+4*th+p*3)+2.*np.sin(11*u+9*th+d*.09));lean=7*np.sin(u+p-.6)
    dx=k*(-Y/d*s+lean);dy=k*(X/d*s+2.5*np.sin(2*u+th*2))
    return cv2.remap(a,(xx-dx).astype(np.float32),(yy-dy).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
sn1,sn2=nz(70,40,90)*2.2,nz(26,20,91)*1.8
def shrubs(a,t):
    u=TAU*t/T;k=np.clip((492-yy)/95,0,1)*np.clip((yy-345)/30,0,1)*np.clip((470-xx)/30,0,1)
    dx=k*(5*np.sin(2*u+sn1-xx*.02)+2.6*np.sin(7*u+sn2*2));dy=k*1.6*np.sin(5*u+sn2*2)
    return cv2.remap(a,(xx-dx).astype(np.float32),(yy-dy).astype(np.float32),cv2.INTER_LINEAR)
hz=np.clip((330-yy)/150,0,1)[...,None].astype(np.float32);cl1,cl2=nz(230,90,95),nz(150,70,96)
bst=np.random.default_rng(12);BS=[(bst.uniform(20,1900),bst.uniform(8,190),bst.uniform(.5,1.6),bst.integers(1,5),bst.uniform(0,TAU),bst.random()<.4) for _ in range(34)]
def skyf(t):
    u=TAU*t/T;out=0
    for ph0 in(0,.5):  # clouds of the milky way drift and cross-fade so the loop is seamless
        f=(t/T+ph0)%1.;w=1-abs(2*f-1);d=(f-.5)*46
        out=out+w*cv2.remap(smooth,(xx-d+4*np.sin(u+yy*.02)*0).astype(np.float32),(yy+d*.27).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    c=smooth*(1-hz)+out*hz;g=.5*(cl1*np.sin(u)+cl2*np.cos(2*u));c=c*(1+np.clip(g,-.6,.8)[...,None]*.42*hz)
    c=c+stars*np.clip(1+1.15*np.sin(kk*u+ph),.02,3)[...,None]
    for x,y,m,k,p,warm in BS:
        a=(.5+.5*np.sin(k*u+p))**2.2*m;x0,x1,y0,y1=int(max(x-16,0)),int(min(x+17,W)),int(max(y-16,0)),int(min(y+17,H));X=xx[y0:y1,x0:x1]-x;Y=yy[y0:y1,x0:x1]-y
        s=2.6*np.exp(-(X*X+Y*Y)/1.7)+.55*np.exp(-Y*Y/.5)*np.exp(-abs(X)/4.2)+.55*np.exp(-X*X/.5)*np.exp(-abs(Y)/4.2)
        c[y0:y1,x0:x1]+=(s*a)[...,None].astype(np.float32)*(np.array([.55,.8,1.],np.float32) if warm else np.array([1.,.85,.68],np.float32))
    return c.astype(np.float32)
EX=[(float(a),float(b)) for a,b in(l.split()[1:3] for l in open('exh.txt'))] if __import__('os').path.exists('exh.txt') else []
def smoke(c,t):
    a=np.zeros((H,W),np.float32)
    for j,(x,y) in enumerate(EX):
        for n in range(9):
            f=(t/T*4+n/9+j*.31)%1.;X=x+30*f+7*np.sin(n*2.1+f*4);Y=y+13*f-34*f*f;s=4+25*f;a+=(.17*np.sin(np.pi*min(1,f*3+.05)/2)*(1-f)**1.5*np.exp(-((xx-X)**2+((yy-Y)*1.35)**2)/(s*s))).astype(np.float32)
    a=np.clip(a*(1+.35*cl2*np.sin(TAU*t/T)),0,.5)[...,None];return c*(1-a)+a*np.array([.17,.13,.15],np.float32)
def frame(i):
    t=i/NF*T;u=TAU*t/T
    c=skyf(t)
    p=pl.copy();sh=sum(a*np.cos(k*u)+b*np.sin(k*u) for a,b,k in N)/3.;p[...,:3]*=np.exp(np.clip(sh*.75,-1.1,1.1)*wm)[...,None]
    fk=1+.05*np.sin(u*13)+.03*np.sin(u*29);d=abs(t-5.1);fk*=1-.55*(d<.05)-.45*(abs(t-5.28)<.035)
    p[...,:3]*=1+(fk-1)*ng;p[...,:3]*=1+red*(.10*np.sin(u*2));p[...,:3]*=1+bc*(-.45+.55*np.sin(u*3+bx))
    # drifting ground mist picks up the tail-lights
    # helicopter: slow figure-eight, blurred rotor, strobe, sweeping searchlight
    ox,oy=15*np.sin(u),5*np.sin(2*u)+1.5*np.sin(5*u);ang=1.6*np.cos(u)
    c=over(c,p)
    M=cv2.getRotationMatrix2D(((hx1-hx0)/2,(hy1-hy0)/2),ang,1);M[0,2]+=hx0+ox;M[1,2]+=hy0+oy;hl=cv2.warpAffine(HC,M,(W,H),flags=cv2.INTER_CUBIC).clip(0,None)
    bx_,by_=hx0+(hx1-hx0)*.66+ox,hy1-14+oy;a=np.radians(-5+11*np.sin(u+.6));X=xx-bx_;Y=yy-by_;al=X*np.sin(a)+Y*np.cos(a);pe=X*np.cos(a)-Y*np.sin(a);wd=2.2+al*.105
    beam=np.where(al>0,np.exp(-(pe/wd)**2)*np.exp(-al/210)*(3.2/(wd+3)),0)*np.clip((452-yy)/18,0,1);c=c+beam[...,None].astype(np.float32)*np.array([.78,.66,.52],np.float32)*.62
    sx=by_+ (430-by_);gx=bx_+np.tan(a)*(430-by_);c=c+(np.exp(-((xx-gx)/46)**2-((yy-430)/9)**2)*.16)[...,None].astype(np.float32)*np.array([.9,.8,.62],np.float32)
    c=over(c,hl)
    rx,ry=hubx+ox,huby+oy;ca,sa=np.cos(np.radians(5-ang)),np.sin(np.radians(5-ang));X=(xx-rx)*ca+(yy-ry)*sa;Y=-(xx-rx)*sa+(yy-ry)*ca;q=(X/92)**2+(Y/6.5)**2
    disc=np.clip((1-q)*3,0,1)*(.20+.22*np.cos(2*np.arctan2(Y*14,X)-u*48)**8)*np.clip(1.25-abs(X)/92*.5,0,1);c=c*(1-disc[...,None].astype(np.float32)*.85)+disc[...,None].astype(np.float32)*np.array([.012,.009,.008],np.float32)
    s=max(0,np.sin(u*8))**14;c=c+(np.exp(-((xx-(hx0+10+ox))**2+(yy-(hy0+20+oy))**2)/7.)*s*5)[...,None].astype(np.float32)*np.array([.15,.12,1],np.float32)
    c=smoke(c,t);c=over(c,fronds(pr,1540,40,118,.4,t))
    q_=shrubs(pL,t);q_=fronds(q_,395,128,80,3.3,t);q_=fronds(q_,80,60,125,2.1,t);c=over(c,q_)
    m=np.maximum(np.minimum(c[...,2],c[...,0])-c[...,1],0);c[...,2]-=.50*m;c[...,1]+=.22*m
    b=np.minimum(np.maximum(c-.75,0),7);qs=cv2.resize(b,(W//4,H//4),interpolation=cv2.INTER_AREA);g=cv2.GaussianBlur(qs,(0,0),1.3)*.20+cv2.GaussianBlur(qs,(0,0),6)*.13+cv2.GaussianBlur(qs,(0,0),20)*.09
    c=c+cv2.resize(g,(W,H),interpolation=cv2.INTER_LINEAR)
    c=c*(1-.55*np.clip((yy-560)/82,0,1)[...,None]);c*=1.12
    c=c*(2.51*c+.03)/(c*(2.43*c+.59)+.14);return (np.clip(c,0,1)**(1/2.2)*65535).astype(np.uint16)
if __name__=='__main__':
    if len(sys.argv)>1: cv2.imwrite('/tmp/fr.png',(frame(int(sys.argv[1]))>>8).astype(np.uint8))
    else:
        from multiprocessing import Pool
        cv2.setNumThreads(1);f=subprocess.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt bgr48le -s 1920x642 -r 24 -i - -vf scale=out_color_matrix=bt709:out_range=tv,format=yuv420p10le -c:v libx264 -preset veryfast -crf 6 hero.mkv'.split(),stdin=subprocess.PIPE)
        with Pool(2) as P:
            for x in P.imap(frame,range(NF)): f.stdin.write(x.tobytes())
        f.stdin.close();f.wait()
