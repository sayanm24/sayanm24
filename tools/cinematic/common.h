#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <omp.h>
typedef struct{float x,y,z;} V;
static inline V v(float x,float y,float z){V a={x,y,z};return a;}
static inline V add(V a,V b){return v(a.x+b.x,a.y+b.y,a.z+b.z);}
static inline V sub(V a,V b){return v(a.x-b.x,a.y-b.y,a.z-b.z);}
static inline V mul(V a,float s){return v(a.x*s,a.y*s,a.z*s);}
static inline V had(V a,V b){return v(a.x*b.x,a.y*b.y,a.z*b.z);}
static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline V cross(V a,V b){return v(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);}
static inline float len(V a){return sqrtf(dot(a,a));}
static inline V norm(V a){return mul(a,1.f/(len(a)+1e-12f));}
static inline V mix(V a,V b,float t){return add(mul(a,1-t),mul(b,t));}
static inline float cl(float x,float a,float b){return x<a?a:x>b?b:x;}
static inline float ss(float a,float b,float x){x=cl((x-a)/(b-a),0,1);return x*x*(3-2*x);}
static inline float lerp(float a,float b,float t){return a+(b-a)*t;}
static inline uint32_t H(uint32_t x){x^=x>>16;x*=0x7feb352dU;x^=x>>15;x*=0x846ca68bU;x^=x>>16;return x;}
static inline uint32_t H4(int a,int b,int c,int d){return H((uint32_t)a*73856093U^H((uint32_t)b*19349663U^H((uint32_t)c*83492791U^(uint32_t)d*2654435761U)));}
static inline float rnd(int a,int b,int c){return H4(a,b,c,77)*(1.f/4294967296.f);}
static inline float g3(uint32_t h,float x,float y,float z){h&=15;float u=h<8?x:y,w=h<4?y:(h==12||h==14)?x:z;return((h&1)?-u:u)+((h&2)?-w:w);}
#define FD(t) ((t)*(t)*(t)*((t)*((t)*6-15)+10))
static inline float ns(V p,int s){ // gradient noise ~[-1,1]
  float fx=floorf(p.x),fy=floorf(p.y),fz=floorf(p.z);int X=fx,Y=fy,Z=fz;float x=p.x-fx,y=p.y-fy,z=p.z-fz,a=FD(x),b=FD(y),c=FD(z);
#define Q(i,j,k) g3(H4(X+i,Y+j,Z+k,s),x-i,y-j,z-k)
  return lerp(lerp(lerp(Q(0,0,0),Q(1,0,0),a),lerp(Q(0,1,0),Q(1,1,0),a),b),lerp(lerp(Q(0,0,1),Q(1,0,1),a),lerp(Q(0,1,1),Q(1,1,1),a),b),c);
#undef Q
}
static inline float fbm(V p,int o,int s){float a=.5f,r=0;for(int i=0;i<o;i++){r+=a*ns(p,s+i);p=v(p.y*2.03f+1.7f,p.z*2.03f-3.1f,p.x*2.03f+5.3f);a*=.5f;}return r;}
static inline float ridge(V p,int o,int s){float a=.5f,r=0,w=1;for(int i=0;i<o;i++){float n=1-fabsf(ns(p,s+i))*1.6f;n=cl(n,0,1);n*=n;r+=a*n*w;w=cl(n*1.6f,0,1);p=v(p.y*2.05f+1.7f,p.z*2.05f-3.1f,p.x*2.05f+5.3f);a*=.5f;}return r;}
// time-looping noise: w wraps at integer period P
static inline float nsw(V p,float w,int P,int s){float f=floorf(w);int k=((int)f%P+P)%P;float t=w-f;t=t*t*(3-2*t);
  return ns(p,s+1000*k)*sqrtf(1-t)+ns(p,s+1000*((k+1)%P))*sqrtf(t);}
static inline float fbmw(V p,float w,int P,int o,int s){float a=.5f,r=0;for(int i=0;i<o;i++){r+=a*nsw(p,w,P,s+i);p=v(p.y*2.03f+1.7f,p.z*2.03f-3.1f,p.x*2.03f+5.3f);a*=.5f;}return r;}
static inline V ramp(float t){ // ember -> orange -> gold -> white, HDR
  t=cl(t,0,2.2f);return v(1.55f*powf(t,1.05f),.62f*powf(t,1.75f),.20f*powf(t,2.9f));}
typedef struct{int w,h;V*p;} Img;
static Img im(int w,int h){Img i={w,h,calloc((size_t)w*h,sizeof(V))};return i;}
static void blur1(V*a,int n,int st,int r,V*t){V s=v(0,0,0);float k=1.f/(2*r+1);for(int i=-r;i<=r;i++)s=add(s,a[(i<0?0:i>=n?n-1:i)*st]);
  for(int i=0;i<n;i++){t[i]=mul(s,k);int o=i-r,q=i+r+1;s=add(s,sub(a[(q>=n?n-1:q)*st],a[(o<0?0:o)*st]));}for(int i=0;i<n;i++)a[i*st]=t[i];}
static void blur(Img a,int r){
  #pragma omp parallel
  {V*t=malloc(sizeof(V)*(a.w+a.h));for(int k=0;k<3;k++){
    #pragma omp for
    for(int y=0;y<a.h;y++)blur1(a.p+y*a.w,a.w,1,r,t);
    #pragma omp for
    for(int x=0;x<a.w;x++)blur1(a.p+x,a.h,a.w,r,t);}free(t);}}
static void bloom(Img a,float thr,float k1,float k2,float k3){ // quarter-res, three radii
  int w=a.w/4,h=a.h/4;Img b[3];for(int i=0;i<3;i++)b[i]=im(w,h);
  #pragma omp parallel for
  for(int y=0;y<h;y++)for(int x=0;x<w;x++){V s=v(0,0,0);for(int j=0;j<4;j++)for(int i=0;i<4;i++){V c=a.p[(y*4+j)*a.w+x*4+i];float l=fmaxf(c.x,fmaxf(c.y,c.z));if(l>thr)s=add(s,mul(c,fminf((l-thr)/l,9.f/l)));}b[0].p[y*w+x]=mul(s,1/16.f);}
  memcpy(b[1].p,b[0].p,sizeof(V)*w*h);memcpy(b[2].p,b[0].p,sizeof(V)*w*h);blur(b[0],1);blur(b[1],5);blur(b[2],16);
  #pragma omp parallel for
  for(int y=0;y<a.h;y++)for(int x=0;x<a.w;x++){float fx=cl((x-1.5f)/4,0,w-1.001f),fy=cl((y-1.5f)/4,0,h-1.001f);int X=fx,Y=fy;fx-=X;fy-=Y;V o=v(0,0,0);float k[3]={k1,k2,k3};
    for(int i=0;i<3;i++){V*q=b[i].p+Y*w+X;o=add(o,mul(mix(mix(q[0],q[1],fx),mix(q[w],q[w+1],fx),fy),k[i]));}a.p[y*a.w+x]=add(a.p[y*a.w+x],o);}
  for(int i=0;i<3;i++)free(b[i].p);}
static inline float tm1(float x){x=x<0?0:x;x=(x*(2.51f*x+.03f))/(x*(2.43f*x+.59f)+.14f);return x>1?1:x;}
static inline V tonemap(V c){V a=v(tm1(c.x),tm1(c.y),tm1(c.z));return v(powf(a.x,1/2.2f),powf(a.y,1/2.2f),powf(a.z,1/2.2f));}
static void put(FILE*f,Img a){static uint16_t*o=0;if(!o)o=malloc((size_t)a.w*a.h*6);
  #pragma omp parallel for
  for(int i=0;i<a.w*a.h;i++){V c=a.p[i];o[i*3]=cl(c.x,0,1)*65535;o[i*3+1]=cl(c.y,0,1)*65535;o[i*3+2]=cl(c.z,0,1)*65535;}
  fwrite(o,6,(size_t)a.w*a.h,f);}
static V star(V d,float sc,int seed,float dens){ // procedural stars on a direction sphere
  V p=mul(d,sc);int X=floorf(p.x),Y=floorf(p.y),Z=floorf(p.z);V o=v(0,0,0);
  for(int k=-1;k<=1;k++)for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){uint32_t h=H4(X+i,Y+j,Z+k,seed);float r=h/4294967296.f;if(r>dens)continue;
    V c=v(X+i+rnd(h,1,0),Y+j+rnd(h,2,0),Z+k+rnd(h,3,0));V q=sub(p,c);float m=rnd(h,4,0);m=.12f+2.6f*powf(m,9);float e=expf(-dot(q,q)*90.f/(1+.6f*m));
    float t=rnd(h,5,0);o=add(o,mul(t<.25f?v(1,.72f,.45f):t<.6f?v(1,.95f,.9f):v(.62f,.8f,1),m*e));}
  return o;}
