#include "common.h"
// Ray-traced skills solar system. Loop 36 s @20fps.
#define S 1.5f
#define W 1200
#define HH 780
#define NF 720
#define SX 400.f
#define SY 264.f
#define RS 47.f
static const float EL=29*M_PI/180,RO=-7*M_PI/180,CD=950;
static uint8_t ic[14][256][256];static float icb[14][256][256];
typedef struct{int ring;float R;int rev;float a0;float rad;int type;V a,b,glow;float tilt;int spin;int rings;} Pl;
#define C(r,g,b) {r,g,b}
static Pl P[14]={
 {0,101,3,0.3,17,0,C(.95,.72,.10),C(.42,.22,.02),C(1,.86,.12),.3,5,0},   // JS
 {0,101,3,1.9,17,2,C(.10,.30,.62),C(.75,.62,.18),C(.35,.65,1),.2,4,1},   // Python
 {0,101,3,3.4,16,1,C(.55,.50,.46),C(.20,.17,.16),C(.92,.95,1),.1,3,0},   // Java
 {0,101,3,5.0,17,3,C(.08,.27,.60),C(.02,.08,.22),C(.40,.70,1),.4,5,0},   // C++
 {1,163,2,0.2,18.5,3,C(.10,.55,.72),C(.02,.14,.28),C(.38,.86,1),.5,4,0},  // React
 {1,163,2,1.45,17.5,1,C(.34,.35,.38),C(.10,.11,.13),C(.95,.97,1),.1,3,0},// Next
 {1,163,2,2.75,18,0,C(.10,.62,.70),C(.02,.20,.30),C(.15,.85,1),.5,5,0},  // Tailwind
 {1,163,2,3.95,18,1,C(.62,.60,.58),C(.26,.25,.27),C(1,1,1),.2,3,0},      // Three
 {1,163,2,5.2,18.5,0,C(.42,.16,.85),C(.95,.55,.18),C(.72,.45,1),.3,5,0}, // Vite
 {2,229,1,0.35,20.5,2,C(.10,.40,.12),C(.08,.18,.34),C(.45,.92,.38),.3,6,0},// Node
 {2,229,1,1.62,18.5,1,C(.50,.47,.44),C(.18,.16,.17),C(.95,.97,1),.1,5,0},// Express
 {2,229,1,2.85,20,0,C(.13,.42,.17),C(.42,.50,.20),C(.38,.90,.42),.4,6,0},// Mongo
 {2,229,1,4.10,20,4,C(.16,.05,.03),C(1,.32,.05),C(1,.46,.16),.2,4,0},    // Firebase
 {2,229,1,5.35,21.5,0,C(.90,.45,.10),C(.45,.16,.04),C(1,.60,.18),.45,6,2}};// Blender
static V proj(V w,float*sc){ // world(x right,y up,z toward cam before tilt) -> screen units, z=depth to camera
  float y=w.y*cosf(EL)-w.z*sinf(EL),z=w.y*sinf(EL)+w.z*cosf(EL),x=w.x;
  float X=x*cosf(RO)-y*sinf(RO),Y=x*sinf(RO)+y*cosf(RO);*sc=CD/(CD-z);return v(SX+X**sc,SY-Y**sc,z);}
// here roll sign: right side up
static V view(V w){float y=w.y*cosf(EL)-w.z*sinf(EL),z=w.y*sinf(EL)+w.z*cosf(EL);return v(w.x*cosf(RO)+y*sinf(-RO),w.x*-sinf(RO)+y*cosf(RO),z);}
static V scr(V q,float*sc){*sc=CD/(CD-q.z);return v(SX+q.x**sc,SY-q.y**sc,q.z);}
static V rx(V p,float a){float c=cosf(a),s=sinf(a);return v(p.x,p.y*c-p.z*s,p.y*s+p.z*c);}
static V rz(V p,float a){float c=cosf(a),s=sinf(a);return v(p.x*c-p.y*s,p.x*s+p.y*c,p.z);}
static V ry(V p,float a){float c=cosf(a),s=sinf(a);return v(p.x*c+p.z*s,p.y,-p.x*s+p.z*c);}
static float bil(float*m,float u,float w){u=u*256-.5f;w=w*256-.5f;if(u<0||w<0||u>=255||w>=255)return 0;int X=u,Y=w;u-=X;w-=Y;float*q=m+Y*256+X;return lerp(lerp(q[0],q[1],u),lerp(q[256],q[257],u),w);}
static float icf[14][256][256];
static float height(int t,V o,int s){
  if(t==1){float h=fbm(mul(o,2.6f),5,s)*.9f;for(int k=0;k<2;k++){float sc=k?5.5f:2.7f;V p=mul(o,sc);int X=floorf(p.x),Y=floorf(p.y),Z=floorf(p.z);
      for(int a=-1;a<=1;a++)for(int b=-1;b<=1;b++)for(int c=-1;c<=1;c++){int u=X+a,w=Y+b,z=Z+c;if(rnd(H4(u,w,z,s),9,k)>.45f)continue;V q=v(u+rnd(u,w,z*7+s),w+rnd(w,z,u*7+s),z+rnd(z,u,w*7+s));float r=.18f+.3f*rnd(H4(u,w,z,s),3,k),d=len(sub(p,q))/r;
        if(d<1.3f)h+=(d<1?-.55f*(1-d*d)+.25f*ss(.7f,1,d):.25f*(1-ss(1,1.3f,d)))*r*(k?1.1f:2.f);}}return h;}
  if(t==2)return fmaxf(fbm(mul(o,2.0f),6,s),.02f);
  if(t==4)return -ridge(mul(o,2.2f),5,s)*.8f;
  if(t==3)return ridge(mul(o,2.0f),5,s)*.25f;
  return 0;}
static V planet(int i,V n,float ang,V L,float*spec,V*em){ // n in view space
  Pl*p=P+i;V o=ry(rz(n,p->tilt),ang);V a=p->a,b=p->b,c;*em=v(0,0,0);*spec=0;
  if(p->type==0){float w=fbm(v(o.x*2.2f,o.y*4,o.z*2.2f),4,40+i);float la=o.y+w*.11f;float t=.5f+.5f*sinf(la*15+2.4f*ns(v(0,la*4,3),50+i));t=lerp(t,.5f+.9f*fbm(v(o.x*2,la*22,o.z*2),4,60+i),.5f);
    c=mix(b,a,ss(.1f,.9f,t));c=mix(c,v(1,.93f,.82f),.35f*ss(.62f,1.f,t));}
  else{float h=height(p->type,o,70+i*9);
    if(p->type==2){c=h>.021f?mix(a,mix(b,v(.55f,.45f,.3f),.5f),ss(.05f,.4f,h)):mix(v(.01f,.06f,.18f),b,.12f);*spec=h>.021f?0:.9f;float cd=ss(.05f,.38f,fbm(add(mul(o,2.6f),v(9,2,4)),6,90+i));c=mix(c,v(.95f,.97f,1),cd*.85f);*spec*=1-cd;}
    else if(p->type==3){c=mix(b,a,ss(.1f,.9f,h*3.2f));c=mix(c,v(.8f,.93f,1),ss(.62f,1.2f,h*3.2f)*.7f);*spec=.45f;}
    else if(p->type==4){float r=-h/.8f;c=mix(v(.05f,.03f,.03f),a,r);*em=mul(b,2.6f*powf(ss(.55f,.95f,r),2));}
    else c=mix(b,a,ss(-.35f,.4f,h));}
  return c;}
int main(int ac,char**av){
  FILE*f=fopen("icons.raw","rb");fread(ic,1,sizeof(ic),f);fclose(f);
  for(int i=0;i<14;i++){Img t=im(256,256);for(int k=0;k<65536;k++){float q=ic[i][k/256][k%256]/255.f;icf[i][k/256][k%256]=q;t.p[k]=v(q,q,q);}blur(t,5);for(int k=0;k<65536;k++)icb[i][k/256][k%256]=t.p[k].x;free(t.p);}
  // ---- static volumetric nebula plate
  Img bg=im(W,HH);
  #pragma omp parallel for schedule(dynamic,8)
  for(int y=0;y<HH;y++)for(int x=0;x<W;x++){float ux=(x+.5f)/S-SX,uy=(y+.5f)/S-SY;V d=norm(v(ux/520,-uy/520,1));V c=v(.0006f,.0016f,.0034f);float T=1;
      V acc=v(0,0,0);float jit=rnd(x,y,5);
      for(int k=0;k<120&&T>.02f;k++){float z=.5f+(k+jit)*.0233f;V p=mul(d,z);V q=add(mul(p,2.3f),v(3.1f,.4f,1.7f));V wv=v(ns(q,1),ns(q,2),ns(q,3));q=add(q,mul(wv,.75f));
        float n=fbm(mul(q,1.25f),7,10)+.02f;float rd=ridge(mul(q,1.7f),6,30);float de=ss(.0f,.42f,n)*(.10f+1.9f*rd*rd)*1.7f;if(de<.004f)continue;
        float hot=ss(-.12f,.32f,ns(mul(q,.42f),55)+.30f*(-ux/330)*(.7f+.3f*uy/260)+.16f*uy/200-.10f);
        V col=mix(v(.030f,.135f,.300f),v(.62f,.17f,.035f),hot);col=mix(col,v(1.f,.55f,.24f),hot*ss(.55f,1,rd)*.5f);
        V sun=v(0,0,1.35f);float dd=len(sub(p,sun));float sh=fbm(mul(add(q,mul(norm(sub(sun,p)),.22f)),1.25f),4,10)+.02f;float lit=expf(-5.5f*fmaxf(sh,0))*(.35f+1.0f/(1+5*dd*dd));
        float a=1-expf(-de*.29f);acc=add(acc,mul(col,T*a*lit*.62f));T*=1-a*.85f;}
      V s=v(0,0,0);for(int k=0;k<4;k++){V e=norm(v(((x+(k&1)*.5f+.25f)/S-SX)/520,-((y+(k>>1)*.5f+.25f)/S-SY)/520,1));s=add(s,add(mul(star(e,60,5,.16f),1.2f),mul(star(e,150,6,.24f),.55f)));}
      c=add(add(c,acc),mul(s,.25f*(.15f+.85f*T)));
      float X=(x+.5f)/S,Y=(y+.5f)/S;float vg=1-.70f*ss(.45f,1.05f,sqrtf(ux*ux/160000+uy*uy/75000));
      float pl=(1-ss(105,190,X))+(ss(610,690,X));pl*=ss(40,70,Y);vg*=1-.45f*cl(pl,0,1);vg*=.6f+.4f*ss(20,110,Y);vg*=1-.4f*ss(440,500,Y);bg.p[y*W+x]=mul(c,vg);}
  int f0=atoi(av[1]),f1=atoi(av[2]),st=atoi(av[3]);
  // asteroid belt
  enum{NB=2600};static struct{float R,a,y,s,b;int rev;}B[NB];for(int i=0;i<NB;i++){float g=(rnd(i,1,0)+rnd(i,2,0)+rnd(i,3,0))/3-.5f;B[i].R=196+g*34;B[i].a=rnd(i,4,0)*2*M_PI;B[i].y=(rnd(i,5,0)-.5f)*7;B[i].s=.22f+.75f*powf(rnd(i,6,0),7);B[i].b=.35f+.65f*rnd(i,7,0);B[i].rev=rnd(i,8,0)<.5f?1:2;B[i].rev=1;}
  Img c=im(W,HH),cor=im(W,HH);
  for(int fr=f0;fr<f1;fr+=st){float u=fr/(float)NF;float sw=fmodf(u*3,1)*10; // sun evolves on a 12 s loop
    memcpy(c.p,bg.p,sizeof(V)*W*HH);
    // orbit lines + belt, by half
    for(int half=0;half<2;half++){
      if(half==1){ // ---- sun: corona, prominences, surface
        #pragma omp parallel for schedule(dynamic,8)
        for(int y=0;y<HH;y++)for(int x=0;x<W;x++){float X=(x+.5f)/S-SX,Y=SY-(y+.5f)/S,r=sqrtf(X*X+Y*Y)/RS;if(r>4.6f)continue;V*o=c.p+y*W+x;
          float ca=X/(r*RS+1e-4f),sa=Y/(r*RS+1e-4f);
          if(r>.985f){float n=fbmw(v(ca*2.6f,sa*2.6f,r*.55f),sw,10,4,400),n2=nsw(v(ca*9,sa*9,r*.8f),sw,10,440);float ray=cl(.55f+1.15f*n+.22f*n2,0,2);
            float g=.62f*expf(-(r-1)*8.f)*(.6f+.5f*ray)+.13f*expf(-(r-1)*1.7f)*ray;float fade=1-ss(2.6f,4.6f,r);*o=add(*o,mul(v(1.5f,.52f,.13f),g*fade));
            // prominences: ridged plasma hugging the limb
            if(r<1.55f){V q=v(ca*3.1f,sa*3.1f,r*1.9f);V w=v(nsw(q,sw,10,500),nsw(q,sw,10,510),0);float pr=1-fabsf(fbmw(v(ca*7+w.x*1.1f,sa*7+w.y*1.1f,(r-1)*9),sw,10,4,520))*4.2f;float ma=ss(.08f,.5f,ns(v(ca*2.3f,sa*2.3f,4),530)+.05f);
              float h=(r-1)/.24f;pr=ss(.35f,1,pr)*ma*(1-ss(.35f,1.25f,h));*o=add(*o,mul(v(2.4f,.50f,.07f),pr*.8f));}}
          float cov=cl((1-r)*RS*S+.5f,0,1);
          if(cov>0){float z=sqrtf(fmaxf(0,1-r*r));V n=ry(v(X/RS,Y/RS,z),u*2*M_PI);V wv=v(nsw(mul(n,3),sw,10,600),nsw(mul(n,3),sw,10,610),nsw(mul(n,3),sw,10,620));V q=add(n,mul(wv,.16f));
            float gr=fbmw(mul(q,15),sw,10,3,630);float big=fbm(mul(q,2.1f),4,660);float fil=1-fabsf(fbmw(mul(q,6.5f),sw,10,4,680))*3;fil=ss(.45f,1,fil);
            float t=.74f+.62f*gr+.34f*big+.26f*fil;float spot=ss(.44f,.52f,ns(mul(n,4.3f),690));t*=1-.55f*spot;
            float mu=powf(z,.55f);t*=.50f+.62f*mu;V sc=mul(ramp(t*.98f),.75f+.75f*mu);sc=had(sc,v(1.05f,.76f,.50f));sc=add(sc,mul(v(1.6f,.42f,.07f),powf(1-z,3)*.7f));*o=mix(*o,sc,cov);}}
      }
      for(int ri=0;ri<3;ri++){float R[3]={101,163,229};int N=5200;for(int k=0;k<N;k++){float a=2*M_PI*k/N;V q=view(v(R[ri]*cosf(a),0,R[ri]*sinf(a)));if((q.z>0)!=half)continue;float sc;V s=scr(q,&sc);float X=s.x*S-.5f,Y=s.y*S-.5f;int xi=floorf(X),yi=floorf(Y);X-=xi;Y-=yi;
          float ph=(a-0);float b=0;for(int i=0;i<14;i++)if(P[i].ring==ri){float d=fmodf(P[i].a0+P[i].rev*u*2*M_PI-ph+40*M_PI,2*M_PI);b+=expf(-d*3.2f);} // comet-like wake behind each planet
          float I=(.055f+.55f*b)*(half?1.15f:.7f)*(ri==0?.55f:ri==1?.8f:1);V col=mul(ri==1?v(.32f,.62f,1.f):v(1.f,.50f,.16f),I);
          for(int j=0;j<2;j++)for(int i=0;i<2;i++){int xx=xi+i,yy=yi+j;if(xx<0||yy<0||xx>=W||yy>=HH)continue;c.p[yy*W+xx]=add(c.p[yy*W+xx],mul(col,(i?X:1-X)*(j?Y:1-Y)));}}}
      for(int k=0;k<NB;k++){float a=B[k].a+u*2*M_PI*B[k].rev;V w=v(B[k].R*cosf(a),B[k].y,B[k].R*sinf(a));V q=view(w);if((q.z>0)!=half)continue;float sc;V s=scr(q,&sc);float r=B[k].s*sc*S;V L=norm(mul(q,-1));float lit=.10f+.9f*(.5f+.5f*L.z);
        float X=s.x*S,Y=s.y*S;for(int yy=Y-r-1;yy<=Y+r+1;yy++)for(int xx=X-r-1;xx<=X+r+1;xx++){if(xx<0||yy<0||xx>=W||yy>=HH)continue;float d=hypotf(xx+.5f-X,yy+.5f-Y);float cv=cl(r-d+.5f,0,1)*fminf(1,r*1.6f);V n=v((xx+.5f-X)/r,-(yy+.5f-Y)/r,.6f);float l=.25f+.75f*fmaxf(0,dot(norm(n),L));c.p[yy*W+xx]=mix(c.p[yy*W+xx],mul(v(1.f,.62f,.34f),B[k].b*lit*l*1.15f),cv);}}
      // planets of this half, far to near
      int ord[14],m=0;V pv[14];for(int i=0;i<14;i++){float a=P[i].a0+P[i].rev*u*2*M_PI;pv[i]=view(v(P[i].R*cosf(a),0,P[i].R*sinf(a)));if((pv[i].z>0)==half)ord[m++]=i;}
      for(int i=0;i<m;i++)for(int j=i+1;j<m;j++)if(pv[ord[j]].z<pv[ord[i]].z){int t=ord[i];ord[i]=ord[j];ord[j]=t;}
      for(int oi=0;oi<m;oi++){int i=ord[oi];Pl*p=P+i;float sc;V s=scr(pv[i],&sc);float r=p->rad*1.17f*sc,ext=p->rings?2.35f:1.35f;V L=norm(mul(pv[i],-1));V key=norm(v(-.45f,.55f,.70f));
        V rn=norm(rz(rx(v(0,1,0),.38f),i==13?-.32f:.42f));
        int y0=(s.y-r*ext)*S,y1=(s.y+r*ext)*S,x0=(s.x-r*ext)*S,x1=(s.x+r*ext)*S;if(y0<0)y0=0;if(x0<0)x0=0;if(y1>=HH)y1=HH-1;if(x1>=W)x1=W-1;float ang=2*M_PI*p->spin*u+i;
        #pragma omp parallel for schedule(dynamic,2)
        for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){V*o=c.p+y*W+x;float X=((x+.5f)/S-s.x)/r,Y=-((y+.5f)/S-s.y)/r,q=sqrtf(X*X+Y*Y);
          float ra=0;V rc=v(0,0,0);float rzv=0;
          if(p->rings){rzv=-(rn.x*X+rn.y*Y)/rn.z;V h=v(X,Y,rzv);float R=len(h);if(R>1.32f&&R<2.3f){float n=.55f+.5f*ns(v(R*(p->rings==2?13:8),2,i),800)+.35f*ns(v(R*31,5,i),801);ra=cl(n,0.05f,1)*ss(1.32f,1.42f,R)*(1-ss(2.12f,2.3f,R))*(p->rings==2?.85f:.5f);if(fabsf(R-1.86f)<.035f)ra*=.12f;
              float t=dot(h,L);V per=sub(h,mul(L,t));float sh=(t<0)?ss(.9f,1.06f,len(per)):1;rc=mul(mix(p->a,v(1,.86f,.68f),.45f),(.10f+.95f*sh)*(p->rings==2?.95f:.7f));}}
          if(ra>0&&rzv<0&&q>1)*o=mix(*o,rc,ra);
          if(q<1.35f&&q>.97f){float lm=.25f+.75f*ss(-.5f,.9f,(X*L.x+Y*L.y)/q+L.z*.3f);*o=add(*o,mul(p->glow,.42f*expf(-(q-.97f)*13)*lm));} // atmosphere
          float cov=cl((1-q)*r*S+.5f,0,1);
          if(cov>0){float z=sqrtf(fmaxf(0,1-q*q));V n=v(X,Y,z);float sp;V em;V al=planet(i,n,ang,L,&sp,&em);V bn=n;
            if(p->type==1||p->type==2||p->type==4||p->type==3){V ob=rz(n,p->tilt);ob=ry(ob,ang);float e=.02f,h0=height(p->type,ob,70+i*9);V g=v((height(p->type,add(ob,v(e,0,0)),70+i*9)-h0)/e,(height(p->type,add(ob,v(0,e,0)),70+i*9)-h0)/e,(height(p->type,add(ob,v(0,0,e)),70+i*9)-h0)/e);g=rz(ry(g,-ang),-p->tilt);bn=norm(sub(n,mul(sub(g,mul(n,dot(g,n))),p->type==2?.10f:.20f)));}
            float dl=fmaxf(0,(dot(bn,L)+.10f)/1.10f),dk=fmaxf(0,dot(bn,key));V lt=add(mul(v(1.f,.80f,.58f),dl*2.5f),add(mul(v(.62f,.80f,1.f),dk*.72f),v(.022f,.035f,.055f)));
            float iu=.5f+X/1.30f*1.0f,iv=.5f-Y/1.30f;float ma=bil(&icf[i][0][0],iu,iv),mb=bil(&icb[i][0][0],iu,iv);
            al=mul(al,(p->type==1?.62f:1)*(1-.88f*cl(mb*2.4f,0,1)));em=mul(em,1-.85f*cl(mb*2,0,1));
            V cc=had(al,lt);V hv=norm(add(L,v(0,0,1)));cc=add(cc,mul(v(1,.85f,.65f),sp*powf(fmaxf(0,dot(bn,hv)),38)*1.5f));hv=norm(add(key,v(0,0,1)));cc=add(cc,mul(v(.8f,.9f,1),(sp+.10f)*powf(fmaxf(0,dot(n,hv)),50)*.55f));
            float fr_=powf(1-z,3.0f);cc=add(cc,mul(p->glow,fr_*(.16f+1.1f*fmaxf(0,dot(n,L)+.25f))));cc=add(cc,em);
            cc=mix(cc,add(mul(p->glow,2.1f),v(.12f,.12f,.12f)),ma);
            *o=mix(*o,cc,cov);}
          if(ra>0&&(rzv>=0||q>1)&&!(rzv<0&&q>1))*o=mix(*o,rc,ra);}}
    }
    bloom(c,.85f,.10f,.10f,.07f);
    #pragma omp parallel for
    for(int i=0;i<W*HH;i++)c.p[i]=tonemap(c.p[i]);
    put(stdout,c);}
}
