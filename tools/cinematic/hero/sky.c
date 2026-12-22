#include "common.h"
// d: x right, y forward, z up
static V skyc(V d,int stars){
  float el=asinf(cl(d.z,-1,1)),az=atan2f(d.x,d.y);float e=fmaxf(el,0);
  V c=mix(v(.0045f,.0165f,.036f),v(.0009f,.0032f,.0085f),powf(ss(0,.55f,e),.6f));
  float az0=az-.02f;float side=.45f+.55f*expf(-az0*az0/.35f);
  c=add(c,mul(v(1.15f,.30f,.030f),.42f*expf(-e/.024f)*side));c=add(c,mul(v(.55f,.155f,.055f),.060f*expf(-e/.062f)*side));c=add(c,mul(v(.03f,.075f,.13f),.16f*expf(-e/.17f)*side));
  // thin cirrus catching the last light
  V q=v(az*2.2f,el*17,3);float ci=ss(.05f,.6f,fbm(add(q,mul(v(ns(mul(q,1.4f),1),ns(mul(q,1.4f),2),0),.6f)),6,20))*expf(-powf((e-.075f)/.05f,2));c=add(c,mul(mix(v(.62f,.17f,.05f),v(.10f,.09f,.13f),ss(.04f,.12f,e)),ci*.075f*side));
  // milky way band
  float u=az-.044f,w=el-.054f;float ca=.957f,sa=.290f;float t=u*ca+w*sa,s=-u*sa+w*ca;
  V p=v(t*9,s*9,5);float wob=.018f*ns(v(t*7,0,1),7);s+=wob;float along=ss(-.02f,.22f,t)*(1-.35f*ss(.45f,.75f,t));
  float band=expf(-s*s/(2*.052f*.052f)),core=expf(-s*s/(2*.024f*.024f));
  float n=fbm(v(t*13,s*22,2),7,40),du=fbm(v(t*10+.35f*n,s*26+.4f*n,9),7,60);float dust=ss(-.02f,.30f,du+.16f*expf(-powf((s+.006f)/.013f,2)))*ss(.0f,.03f,band);
  float g=(.40f*band+.75f*core)*(1+1.5f*n)*along*ss(.05f,.13f,e);g=fmaxf(g,0);
  V mw=mix(v(.075f,.125f,.205f),v(.30f,.22f,.165f),core*.8f*ss(-.2f,.3f,n));c=add(c,mul(mw,g*(1-.88f*dust)*1.0f));
  if(stars){float ex=ss(.045f,.16f,e);float dn=.16f+.5f*band*along*(1-.7f*dust);
    V s1=star(d,250,5,.075f),s2=star(d,480,6,dn*.45f),s3=star(d,800,8,dn*.75f);
    c=add(c,mul(add(add(mul(s1,.42f),mul(s2,.55f)),mul(s3,.42f)),ex));}
  return c;}
int main(){int W=1920,HH=642;Img a=im(W,HH);float F=2058;
  #pragma omp parallel for schedule(dynamic,4)
  for(int y=0;y<HH;y++)for(int x=0;x<W;x++){V s=v(0,0,0);for(int k=0;k<9;k++){V d=norm(v((x+(k%3+.5f)/3-960)/F,1,(365-(y+(k/3+.5f)/3))/F));s=add(s,skyc(d,1));}a.p[y*W+x]=mul(s,1/9.f);}
  FILE*f=fopen("sky_cam.raw","wb");fwrite(a.p,12,W*HH,f);fclose(f);
  int w=2048,h=1024;Img e=im(w,h);
  #pragma omp parallel for schedule(dynamic,4)
  for(int y=0;y<h;y++)for(int x=0;x<w;x++){float el=(.5f-(y+.5f)/h)*M_PI,az=((x+.5f)/w-.5f)*2*M_PI;e.p[y*w+x]=skyc(v(cosf(el)*sinf(az),cosf(el)*cosf(az),sinf(el)),0);}
  f=fopen("sky_env.raw","wb");fwrite(e.p,12,w*h,f);fclose(f);}
