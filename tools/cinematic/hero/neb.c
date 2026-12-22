#include "common.h"
#define W 800
#define HH 1040
#define NF 192
static float *in;static float*n1,*n2;
static inline float smp(float*t,float x,float y){x=fmodf(x+4096,1024);y=fmodf(y+4096,1024);int X=x,Y=y;x-=X;y-=Y;int a=(X+1)&1023,b=(Y+1)&1023;X&=1023;Y&=1023;return lerp(lerp(t[Y*1024+X],t[Y*1024+a],x),lerp(t[b*1024+X],t[b*1024+a],x),y);}
int main(int ac,char**av){in=malloc(W*HH*28);FILE*f=fopen("neb_in.raw","rb");fread(in,28,W*HH,f);fclose(f);
  n1=malloc(4<<20);n2=malloc(4<<20);
  #pragma omp parallel for
  for(int y=0;y<1024;y++)for(int x=0;x<1024;x++){n1[y*1024+x]=ns(v(x*.42f,y*.42f,1),3)*1.4f;n2[y*1024+x]=ns(v(x*.14f,y*.14f,2),4)*1.4f;}
  Img c=im(W,HH);float*L1=malloc(4*W*HH);
  // static star field with 6-point diffraction spikes
  Img sg_[6];for(int k=0;k<6;k++)sg_[k]=im(W,HH);for(int i=0;i<900;i++){float x=rnd(i*7+3,11,5)*W,y=rnd(i*13+1,23,9)*HH;if(x>150&&x<510&&y>205&&y<560)continue;float*p=in+7*((int)y*W+(int)x);float g=p[6];if(g>.5f&&rnd(i,3,2)<.80f)continue;float m=powf(rnd(i,4,2),30);float A=.10f+5.f*m;V col=rnd(i,5,2)<.45f?v(1,.70f,.42f):v(.70f,.85f,1);float sg=.62f+.5f*m;int R=3+55*m;
    for(int yy=y-R;yy<=y+R;yy++)for(int xx=x-R;xx<=x+R;xx++){if(xx<0||yy<0||xx>=W||yy>=HH)continue;float dx=xx-x,dy=yy-y,r2=dx*dx+dy*dy,r=sqrtf(r2);float I=expf(-r2/(2*sg*sg));if(m>.2f){for(int k=0;k<4;k++){float a=k<3?k*M_PI/3+M_PI/6:0;float u=dx*cosf(a)+dy*sinf(a),q=-dx*sinf(a)+dy*cosf(a);I+=(k<3?.34f:.14f)*expf(-q*q/.55f)*expf(-fabsf(u)/(R*(k<3?.21f:.10f)));}I+=.05f*expf(-r/(R*.16f));}
      V*o=sg_[i%6].p+yy*W+xx;*o=add(*o,mul(col,I*A));}}
  for(int fr=atoi(av[1]);fr<atoi(av[2]);fr+=atoi(av[3])){float u=fr/(float)NF,sw=u*4;
    #pragma omp parallel for schedule(dynamic,8)
    for(int y=0;y<HH;y++)for(int x=0;x<W;x++){float a=0,b=0,wa=0,wb=0;
      for(int s=-1;s<=1;s+=2){float X=x,Y=y,px=0,py=0;for(int i=0;i<26;i++){int xi=cl(X,0,W-1),yi=cl(Y,0,HH-1);float*p=in+7*(yi*W+xi);float tx=p[3],ty=p[4];if(i==0){px=tx*s;py=ty*s;}else if(tx*px+ty*py<0){tx=-tx;ty=-ty;}if(i==0){tx=px;ty=py;}px=tx;py=ty;
          float t=s*(i+.5f);// canonical orientation so the phase runs one way along each streamline
          float dir=(in[7*(y*W+x)+3]>=0?1:-1);float ph=t*dir/26*2*M_PI*1.f-u*4*M_PI;float w=.5f+.5f*cosf(t/26*M_PI),k=w*(1+1.0f*cosf(ph));
          a+=k*smp(n1,X,Y);wa+=w;b+=k*smp(n2,X,Y);wb+=w;X+=tx;Y+=ty;}}
      L1[y*W+x]=a/wa*3.1f+b/wb*1.9f;}
    #pragma omp parallel for schedule(dynamic,8)
    for(int y=0;y<HH;y++)for(int x=0;x<W;x++){
      float dx=5.2f*nsw(v(x*.011f,y*.011f,1),sw,4,20),dy=5.2f*nsw(v(x*.011f,y*.011f,7),sw,4,21);float X=cl(x+dx,0,W-1.01f),Y=cl(y+dy,0,HH-1.01f);int xi=X,yi=Y;float fx=X-xi,fy=Y-yi;float q[7];for(int k=0;k<7;k++){float*p=in+7*(yi*W+xi)+k;q[k]=lerp(lerp(p[0],p[7],fx),lerp(p[7*W],p[7*W+7],fx),fy);}
      float g=q[6],coh=q[5];float lic=L1[yi*W+xi];V p=v(x*.012f,y*.012f,0);V w=v(ns(mul(p,1.6f),50),ns(mul(p,1.6f),51),0);V pp=add(p,mul(w,.55f));
      float rd=0,bl=0;{float tx=q[3],ty=q[4];/* flow map: two phases drift along the gas and cross-fade */for(int k=0;k<2;k++){float f=fmodf(u*2+k*.5f,1.f),wt=1-fabsf(2*f-1);float A=(f-.5f)*46*.012f;V z=add(pp,v(-tx*A,-ty*A,k*3.7f));rd+=wt*ridge(mul(z,2.6f),6,60);bl+=wt*fbm(mul(z,3.4f),6,80);}}
      float dt=(.20f*lic*(.35f+.65f*coh)+.85f*(rd-.40f)+.55f*bl)*g;
      V c0=v(q[0],q[1],q[2]);float Lm=.3f*q[0]+.6f*q[1]+.1f*q[2];
      {float hx=x-W*.62f,hy=y-HH*.66f,hd=sqrtf(hx*hx+hy*hy);dt+=g*(.20f*sinf(u*4*M_PI-hd*.0125f)+.42f*(nsw(v(x*.006f,y*.006f,5),sw*2,8,160)));}float e=expf(cl(dt*1.18f,-1.3f,1.25f));V o=mul(c0,e*.86f);
      // ionised rims: thin hot edges where the gas is bright and folded
      float rim=ss(.62f,1.05f,rd)*ss(.03f,.22f,Lm)*g;o=add(o,mul(mix(v(1.f,.46f,.18f),v(1.f,.84f,.66f),ss(.08f,.3f,Lm)),rim*.10f));
      // faint Prussian-blue veil in the empty sky, so the subject sits in depth
      float ve=ss(-.05f,.5f,fbm(mul(pp,.9f),6,120));o=add(o,mul(v(.0045f,.015f,.032f),ve*(1-.7f*g)));
      for(int k=0;k<6;k++){V z=sg_[k].p[y*W+x];if(z.x+z.y+z.z<1e-5f)continue;float tw=.5f+.5f*sinf(u*2*M_PI*(3+k%4)+k*1.9f);tw=.18f+1.35f*powf(tw,1.6f);o=add(o,mul(z,tw));}
      c.p[y*W+x]=o;}
    bloom(c,.30f,.05f,.08f,.09f);
    #pragma omp parallel for
    for(int i=0;i<W*HH;i++){float X=(i%W)/(float)W-.45f,Y=(i/W)/(float)HH-.42f;c.p[i]=tonemap(mul(c.p[i],1-.55f*ss(.35f,.85f,sqrtf(X*X+Y*Y))));}
    put(stdout,c);}}
