#include "common.h"
// Schwarzschild (M=1) geodesics, layered turbulent disk with doppler beaming + redshift, lensed sky.
#define S 1.6f
#define VW 1024
#define VH 474
#define PW 1600
#define AA 2
#define RIN 4.3f
#define ROUT 20.5f
#define NF 200
#define FPS 25.f
typedef struct{float r,ph,g;int lay;} Hit;
typedef struct{int o,n;V sky;} Ray;
static const float D=70,UPM=12.2f; // svg units per M
static const float LAY[3]={-.028f,0,.028f};
static float inc=9.0f*M_PI/180,roll=-9.f*M_PI/180;
static V camP,cr,cu,cf;
static V sky(V d){float n=fbm(mul(d,3.2f),6,11),m=ridge(mul(d,4.5f),6,31);
  V c=v(.0009f,.0022f,.0046f);float b=ss(.0f,.55f,n+.22f);c=add(c,mul(v(.0022f,.0095f,.020f),b*(.25f+m)));
  float o=ss(.05f,.5f,fbm(mul(d,3.7f),5,71));c=add(c,mul(v(.034f,.012f,.0035f),o*m));
  c=mul(c,1-.75f*ss(.05f,.4f,fbm(mul(d,6.f),5,91)));
  float ax=ss(.004f,.03f,1-dot(d,norm(mul(camP,-1))));return add(c,mul(add(mul(star(d,150,5,.13f),.75f),mul(star(d,260,6,.2f),.5f)),ax));}
static int trace(float ux,float uy,Hit*h,V*skyo){ // ux,uy in svg units from hole centre
  V d=norm(add(cf,add(mul(cr,ux/UPM/D),mul(cu,-uy/UPM/D))));V p=camP,x=cross(p,d);float h2=dot(x,x);int n=0;*skyo=v(0,0,0);
  float dl;for(int it=0;it<4000;it++){float r=len(p);if(r<2.03f)return n;if(r>90&&dot(p,d)>0)break;
    dl=r>30?(r-28)*.25f:cl((r-1.9f)*.045f,.01f,.4f);if(fabsf(p.z)<.08f*r+.3f)dl=fminf(dl,.12f+.004f*r);
    #define ACC(q) mul(q,-3*h2/powf(dot(q,q),2.5f))
    V k1=ACC(p),pm=add(p,mul(d,dl/2)),dm=add(d,mul(k1,dl/2)),k2=ACC(pm);V q=add(p,mul(dm,dl));V nd=add(d,mul(k2,dl));
    float rq=len(q);
    float R0=sqrtf(p.x*p.x+p.y*p.y),R1=sqrtf(q.x*q.x+q.y*q.y);
    if(R0<ROUT+3)for(int l0=0;l0<3;l0++){int l=p.z>q.z?2-l0:l0;float a=p.z-LAY[l]*R0,b=q.z-LAY[l]*R1;if(a*b<0){float t=a/(a-b);V c=add(p,mul(sub(q,p),t));float R=sqrtf(c.x*c.x+c.y*c.y);
      if(R>RIN&&R<ROUT&&n<15){float ph=atan2f(c.y,c.x);V u=norm(d);float be=sqrtf(1/(R-2));if(be>.62f)be=.62f;V vel=v(-sinf(ph)*be,cosf(ph)*be,0);
        float g=sqrtf(1-be*be)/(1+dot(vel,u))*sqrtf(1-2/R);h[n++]=(Hit){R,ph,g,l};}}}
    p=q;d=nd;(void)rq;}
  *skyo=sky(norm(d));return n;}
static float tex(float r,float ph,int lay){float c=cosf(ph),s=sinf(ph);
  float w=ns(v(r*.55f,c*2.2f,s*2.2f),300+lay);
  float a=fbm(v(r*1.25f+w*.9f,c*r*.21f,s*r*.21f),5,200+lay*17);
  float b=ns(v(r*5.5f+w*2.5f,c*3.1f,s*3.1f),260+lay)+.6f*ns(v(r*12+w*3,c*5.f,s*5.f),270+lay);
  float f=ns(v(r*2.9f,c*r*.62f,s*r*.62f),280+lay);
  return cl(.50f+1.25f*a+.17f*b+.12f*f,0,1.5f);}
int main(int ac,char**av){
  camP=v(0,-D*cosf(inc),D*sinf(inc));cf=norm(mul(camP,-1));V r0=v(1,0,0),u0=cross(r0,cf);
  cr=add(mul(r0,cosf(roll)),mul(u0,sinf(roll)));cu=add(mul(u0,cosf(roll)),mul(r0,-sinf(roll)));
  // roll sign: negative tips the left side down like the old sprite
  int mode=atoi(av[1]);
  #define UX(px) ((px)/S-500.f)
  #define UY(py) (34+(py)/S-190.f)
  if(mode==0){ // plate + disk-point map
    Img a=im(PW,VH);
    #pragma omp parallel for schedule(dynamic,4)
    for(int y=0;y<VH;y++)for(int x=0;x<PW;x++){V c=v(0,0,0);for(int k=0;k<9;k++){Hit h[16];V s;trace(UX(x+(k%3+.5f)/3),UY(y+(k/3+.5f)/3),h,&s);c=add(c,s);}a.p[y*PW+x]=mul(c,1/9.f);}
    FILE*f=fopen("bh_sky.raw","wb");fwrite(a.p,sizeof(V),PW*VH,f);fclose(f);
    enum{NR=28,NP=180};static float ac_[NR][NP][4];
    for(int y=0;y<VH;y++)for(int x=0;x<VW;x++){Hit h[16];V s;int n=trace(UX(x+288+.5f),UY(y+.5f),h,&s);int first=-1;for(int i=0;i<n;i++)if(h[i].lay==1){first=i;break;}
      if(first<0)continue;Hit q=h[first];int a_=(q.r-RIN)/(ROUT-RIN)*NR,b=(q.ph+M_PI)/(2*M_PI)*NP;if(a_>=NR)a_=NR-1;if(b>=NP)b=NP-1;
      // primary image only: keep the hit whose straight-line projection is nearest
      float*m=ac_[a_][b];float ex=UX(x+288),ey=UY(y);V w=v(q.r*cosf(q.ph),q.r*sinf(q.ph),0);float sx=dot(w,cr)*UPM,sy=-dot(w,cu)*UPM;float e=1/(30+(ex-sx)*(ex-sx)+(ey-sy)*(ey-sy));e*=e*e;m[0]+=e*x;m[1]+=e*y;m[2]+=e*q.g;m[3]+=e;}
    f=fopen("bh_map.txt","w");fprintf(f,"%d %d %g %g %d %d",NR,NP,RIN,ROUT,VW,VH);for(int i=0;i<NR;i++)for(int j=0;j<NP;j++)if(ac_[i][j][3]>0){float*m=ac_[i][j];fprintf(f,"\n%d %d %.1f %.1f %.2f",i,j,m[0]/m[3],m[1]/m[3],m[2]/m[3]);}fclose(f);return 0;}
  int f0=atoi(av[2]),f1=atoi(av[3]),st=atoi(av[4]);
  int N=VW*VH*AA*AA;Ray*R=malloc(sizeof(Ray)*N);Hit*HH=malloc(sizeof(Hit)*(size_t)N*4);int hn=0;
  #pragma omp parallel for schedule(dynamic,4)
  for(int y=0;y<VH;y++)for(int x=0;x<VW;x++)for(int k=0;k<AA*AA;k++){Hit h[16];V s;int n=trace(UX(x+288+(k%AA+.5f)/AA),UY(y+(k/AA+.5f)/AA),h,&s);int o;
    #pragma omp atomic capture
    {o=hn;hn+=n;}
    memcpy(HH+o,h,n*sizeof(Hit));R[(y*VW+x)*AA*AA+k]=(Ray){o,n,s};}
  // sky for the video comes from the smoother plate so both layers match
  Img sk=im(PW,VH);FILE*sf=fopen("bh_sky.raw","rb");fread(sk.p,sizeof(V),PW*VH,sf);fclose(sf);
  Img c=im(VW,VH);
  for(int f=f0;f<f1;f+=st){float T=NF/FPS,t=f/FPS;
    #pragma omp parallel for schedule(dynamic,8)
    for(int y=0;y<VH;y++)for(int x=0;x<VW;x++){V sum=v(0,0,0);float tr=0;for(int k=0;k<AA*AA;k++){Ray q=R[(y*VW+x)*AA*AA+k];V o=v(0,0,0);float al=1;
        for(int i=0;i<q.n&&al>.01f;i++){Hit h=HH[q.o+i];float om=5.2f*powf(h.r,-1.5f)*1.9f;float d=0;
          for(int p=0;p<2;p++){float u=fmodf(t/T+p*.5f,1.f),w=1-fabsf(2*u-1);w=sinf(w*M_PI/2);w*=w;d+=w*tex(h.r,h.ph-om*(u-.5f)*T+p*2.1f,h.lay);}
          float e=ss(RIN,RIN+.9f,h.r)*(1-ss(12.5f,ROUT,h.r+2.2f*(d-.5f)));float dn=ss(.18f,1.0f,d)*e;
          float Tm=1.12f*powf(RIN/h.r,.62f);float I=Tm*(.42f+.85f*d)*powf(h.g,1.15f)*1.28f;
          float a=cl(dn*(h.lay==1?.80f:.42f),0,1);V em=mul(ramp(I),.22f+2.0f*powf(h.g,2.9f)*powf(RIN/h.r,.55f));
          o=add(o,mul(em,al*a));al*=1-a;}
        sum=add(sum,o);tr+=al*(q.sky.x+q.sky.y+q.sky.z>0?1:0);}
      float k=1.f/(AA*AA);c.p[y*VW+x]=add(mul(sum,k),mul(sk.p[y*PW+x+288],tr*k*0+1*(tr*k)));}
    bloom(c,.7f,.10f,.09f,.045f);
    #pragma omp parallel for
    for(int i=0;i<VW*VH;i++)c.p[i]=tonemap(c.p[i]);
    put(stdout,c);}
}
