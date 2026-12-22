#include "common.h"
// SAYAN.EXE: 3D pulsar + ray-traced glowing cubes. 16 s loop @25fps, 10 spins.
#define S 1.6f
#define W 1536
#define HH 346
#define NF 400
#define OX 20.f
#define OY 10.f
#define PX 868.f
#define PY 116.f
#define CUBE 6.6f
#define DEP 11.f
static const char*G[5][7]={{".####","#....","#....",".###.","....#","....#","####."},{".###.","#...#","#...#","#####","#...#","#...#","#...#"},{"#...#","#...#",".#.#.","..#..","..#..","..#..","..#.."},{".###.","#...#","#...#","#####","#...#","#...#","#...#"},{"#...#","##..#","##..#","#.#.#","#..##","#..##","#...#"}};
typedef struct{V p;int l,i;} Cu;static Cu Q[120];static int nq;
typedef struct{V p,ax,ay,az;float s,heat,on;} St;
static V rot(V a,V k,float t){float c=cosf(t),s=sinf(t);return add(add(mul(a,c),mul(cross(k,a),s)),mul(k,dot(k,a)*(1-c)));}
static float box(V o,V d,V h,V*n,V*q){float t0=-1e9,t1=1e9;int ax=0;float O[3]={o.x,o.y,o.z},D[3]={d.x,d.y,d.z},Hh[3]={h.x,h.y,h.z};
  for(int i=0;i<3;i++){float iv=1/(fabsf(D[i])<1e-6f?1e-6f:D[i]);float a=(-Hh[i]-O[i])*iv,b=(Hh[i]-O[i])*iv;if(a>b){float t=a;a=b;b=t;}if(a>t0){t0=a;ax=i;}if(b<t1)t1=b;}
  if(t0>t1||t1<0)return -1;*q=add(o,mul(d,t0));float qv[3]={q->x,q->y,q->z},nv[3]={0,0,0};nv[ax]=qv[ax]>0?1:-1;
  for(int i=0;i<3;i++)if(i!=ax){float e=(fabsf(qv[i])-(Hh[i]-1.9f))/1.9f;if(e>0)nv[i]=(qv[i]>0?1:-1)*e*e*.95f;}*n=norm(v(nv[0],nv[1],nv[2]));return t0;}
int main(int ac,char**av){
  for(int l=0;l<5;l++)for(int r=0;r<7;r++)for(int c=0;c<5;c++)if(G[l][r][c]=='#'){Q[nq]=(Cu){v(92+l*121+c*15.4f+6,59+r*15.4f+7,0),l,nq};nq++;}
  // plate: synchrotron nebula, filaments, stars
  Img bg=im(W,HH);FILE*pf=atoi(av[4])?fopen("plate.raw","rb"):0;if(pf){fread(bg.p,sizeof(V),W*HH,pf);fclose(pf);}else{
  #pragma omp parallel for schedule(dynamic,4)
  for(int y=0;y<HH;y++)for(int x=0;x<W;x++){float X=(x+.5f)/S+OX,Y=(y+.5f)/S+OY;float dx=(X-PX)/150,dy=(Y-PY)/150;V acc=v(.0008f,.0020f,.0042f);float T=1,j=rnd(x,y,3);
    for(int k=0;k<150;k++){float z=((k+j)/150-.5f)*3.4f;V p=v(dx,dy,z);float r=sqrtf(dx*dx*.52f+dy*dy+z*z);V q=mul(p,1.35f);V w=v(ns(q,1),ns(q,2),ns(q,3));q=add(q,mul(w,.8f));
      float f=ridge(mul(q,1.5f),6,20);f=ss(.52f,1.02f,f);float sh=ss(.18f,.75f,r)*(1-ss(.8f,2.1f,r));float n=ss(-.15f,.45f,fbm(mul(q,1.6f),5,40));
      float a=.024f*sh*f*2.4f;acc=add(acc,mul(mix(v(1.f,.30f,.06f),v(.10f,.40f,.85f),ss(.0f,.35f,ns(mul(q,.8f),60)+.12f)),T*a*.40f*(.35f+.65f*expf(-r*r*1.1f))));T*=1-a*.5f;
      acc=add(acc,mul(v(.05f,.20f,.46f),.0075f*n*expf(-r*r*2.2f)*T));
      float far=.0045f*n*n*ss(.9f,2.2f,r)*expf(-z*z);acc=add(acc,mul(mix(v(.03f,.14f,.32f),v(.30f,.09f,.02f),ss(-.1f,.3f,ns(mul(q,.45f),61))),far));}
    float dim=(1-.35f*(1-ss(640,760,X)))*(1-.45f*ss(.55f,1,fabsf(Y-118)/108));acc=mul(acc,dim);V s=v(0,0,0);for(int k=0;k<4;k++){V e=norm(v(((x+(k&1)*.5f)/S-480)/520,((y+(k>>1)*.5f)/S-108)/520,1));s=add(s,add(mul(star(e,105,5,.13f),1.1f),mul(star(e,210,6,.22f),.6f)));}
    bg.p[y*W+x]=add(acc,mul(s,.25f*T));}
  pf=fopen("plate.raw","wb");fwrite(bg.p,sizeof(V),W*HH,pf);fclose(pf);}
  // spin geometry: beam reaches screen-left once per turn
  float tilt=45.5f*M_PI/180,inc=48*M_PI/180;V axis=norm(v(-sinf(tilt)*.98f,-cosf(tilt),.30f));V e1=norm(cross(axis,v(0,0,1))),e2=cross(axis,e1);
  // phase where the beam lies closest to screen-left
  float best=-9,ph0=0;for(int i=0;i<3600;i++){float a=i*2*M_PI/3600;V b=add(mul(axis,cosf(inc)),mul(add(mul(e1,cosf(a)),mul(e2,sinf(a))),sinf(inc)));if(-b.x>best){best=-b.x;ph0=a;}}
  int f0=atoi(av[1]),f1=atoi(av[2]),st=atoi(av[3]);Img c=im(W,HH);V cam=v(560,40,640);
  float*zb=malloc(sizeof(float)*W*HH);
  for(int fr=f0;fr<f1;fr+=st){float s=fr/40.f; // time in spins; integer s = beam on the name
    float a=ph0+s*2*M_PI;V bd=add(mul(axis,cosf(inc)),mul(add(mul(e1,cosf(a)),mul(e2,sinf(a))),sinf(inc)));float hit=expf(-powf((s-roundf(s))/.085f,2));
    float toCam=powf(fmaxf(0,fmaxf(bd.z,-bd.z)),6);
    #pragma omp parallel for schedule(dynamic,4)
    for(int y=0;y<HH;y++)for(int x=0;x<W;x++){float X=(x+.5f)/S+OX-PX,Y=(y+.5f)/S+OY-PY,r=sqrtf(X*X+Y*Y);V o=bg.p[y*W+x];
      // dipole field lines, lit tubes, rotating with the beam
      V m=bd;for(int k=0;k<0;k++);
      float g=0;for(int sg=-1;sg<=1;sg+=2){V b=mul(bd,sg);float bl=sqrtf(b.x*b.x+b.y*b.y);float al=(X*b.x+Y*b.y)/(bl+1e-4f),pe=fabsf(-X*b.y+Y*b.x)/(bl+1e-4f);if(al<-6)continue;
        float dl=al/(bl+.12f);float w=2.2f+dl*.045f;float core=expf(-pe*pe/(w*w*.30f)),hal=expf(-pe/(w*2.2f));float n=.78f+.34f*nsw(v(dl*.03f,pe/w*1.1f,sg*3),s*4,40,900)*ss(15,80,al);
        // noise phase shifts by whole cells per loop, so the loop closes
        float fo=1/(bl*.8f+.2f);float fall=expf(-dl/620)*ss(-6,6,al);g+=(core*1.05f+hal*.20f)*n*fall*fo*(b.z>0?1.15f:.75f)*(6/(w+3.5f));}
      o=add(o,mul(v(.50f,.78f,1.15f),g*1.25f));
      float gl=1.f+.9f*toCam;o=add(o,mul(v(.35f,.65f,1.2f),gl*(.55f*expf(-r/11)+.14f*expf(-r/42))));
      float an=expf(-fabsf(Y)*1.1f)*expf(-fabsf(X)/75)*.55f*gl+expf(-fabsf(X)*1.4f)*expf(-fabsf(Y)/26)*.3f*gl;o=add(o,mul(v(.45f,.75f,1.25f),an));
      float cv=cl((5.2f-r)*S+.5f,0,1);if(cv>0){V n=v(X/5.2f,Y/5.2f,sqrtf(fmaxf(0,1-r*r/27)));float cap=ss(.80f,.97f,fabsf(dot(n,bd)));o=mix(o,add(mul(v(1.5f,2.2f,3.2f),.55f+.6f*n.z),mul(v(5,5.5f,6),cap)),cv);}
      c.p[y*W+x]=o;zb[y*W+x]=1e9;}
    // magnetosphere: splatted 3D dipole lines
    for(int sh=0;sh<3;sh++)for(int k=0;k<10;k++){float az=k*2*M_PI/10+sh*.31f,Lm=(22+sh*17);V u=norm(cross(bd,axis)),w=cross(bd,u);V rd=add(mul(u,cosf(az)),mul(w,sinf(az)));int N=420;
      for(int i=4;i<N-4;i++){float th=M_PI*i/N;float rr=Lm*sinf(th)*sinf(th);if(rr<5)continue;V p=add(mul(bd,rr*cosf(th)),mul(rd,rr*sinf(th)));float X=(PX-OX+p.x)*S-.5f,Y=(PY-OY+p.y)*S-.5f;int xi=floorf(X),yi=floorf(Y);X-=xi;Y-=yi;if(xi<0||yi<0||xi>=W-1||yi>=HH-1)continue;
        float I=(.50f+.42f*p.z/Lm)*(.10f+.22f*expf(-rr/16))*(1.15f-sh*.28f)*rr*M_PI/N*9.f;I*=1+.9f*sinf(th*9-s*2*M_PI*2+k);if(I<0)I=0;V col=mul(v(.38f,.75f,1.35f),I);
        for(int jj=0;jj<2;jj++)for(int ii=0;ii<2;ii++){V*o=&c.p[(yi+jj)*W+xi+ii];*o=add(*o,mul(col,(ii?X:1-X)*(jj?Y:1-Y)));}}}
    // cubes: hold 0..4.4, break 4.4..5.4, letters land on hits 5.. (6,7,8,9) + S at 5.6
    static St q[120];
    for(int i=0;i<nq;i++){V p=Q[i].p;float jx=rnd(i,1,9),jy=rnd(i,2,9),jz=rnd(i,3,9);float land=5.75f+Q[i].l*.82f+.16f*jx;float br=4.35f+.30f*(4-Q[i].l)*.35f+.28f*jy;
      V k=norm(v(jx-.5f,jy-.5f,jz-.5f));float ang=0,sc=1,heat=0,on=1;V o=p;V pul=v(PX,PY,0);
      float since=s>=land?s-land:s+10-land;
      if(s<br||s>=land){heat=expf(-since*1.5f);float bump=expf(-since*9)*sinf(since*22);o.z=bump*12;ang=bump*.22f;}
      else if(s<br+.95f){float u=(s-br)/.95f;float e=u*u*u;V mid=add(p,v(40+60*jx,(jy-.5f)*150,60+90*jz));V A=mix(p,mid,u),B=mix(mid,pul,u);o=mix(A,B,u);(void)e;ang=u*u*7;sc=1-.88f*ss(.55f,1,u);heat=.2f+u*1.3f;on=1-ss(.93f,1,u);}
      else if(s<land-.52f)on=0;
      else{float u=(s-land+.52f)/.52f;float e=1-powf(1-u,2.2f);V mid=add(mix(pul,p,.45f),v(0,(jy-.5f)*70-14,50+70*jz));V A=mix(pul,mid,e),B=mix(mid,p,e);o=mix(A,B,e);ang=(1-e)*8;sc=.18f+.82f*ss(0,.7f,u);heat=1.5f-.5f*u;on=ss(0,.08f,u);}
      q[i]=(St){o,rot(v(1,0,0),k,ang),rot(v(0,1,0),k,ang),rot(v(0,0,1),k,ang),sc,heat,on};}
    // soft light the cubes throw on the dust behind them
    #pragma omp parallel for schedule(dynamic,4)
    for(int y=0;y<HH;y++)for(int x=0;x<W;x++){float g=0;float X=(x+.5f)/S+OX,Y=(y+.5f)/S+OY;for(int i=0;i<nq;i++)if(q[i].on>0){float dx=X-q[i].p.x,dy=Y-q[i].p.y,d2=dx*dx+dy*dy;if(d2<3600)g+=q[i].on*q[i].s*(1+q[i].heat*1.4f)*expf(-d2/420);}c.p[y*W+x]=add(c.p[y*W+x],mul(v(1.f,.36f,.07f),g*.016f));}
    #pragma omp parallel for schedule(dynamic,2)
    for(int y=0;y<HH;y++){for(int x=0;x<W;x++){V sum=v(0,0,0);float cov=0;float X0=(x+.5f)/S+OX,Y0=(y+.5f)/S+OY;int cand[24],nc=0;
        for(int i=0;i<nq&&nc<24;i++)if(q[i].on>0){float pz=640/(640-q[i].p.z);float sx=cam.x+(q[i].p.x-cam.x)*pz,sy=cam.y+(q[i].p.y-cam.y)*pz;float R=19*q[i].s*pz+2;if(fabsf(X0-sx)<R&&fabsf(Y0-sy)<R)cand[nc++]=i;}
        if(!nc)continue;
        for(int k=0;k<9;k++){V px=v((x+(k%3+.5f)/3)/S+OX,(y+(k/3+.5f)/3)/S+OY,0);V d=norm(sub(px,cam));float bt=1e9;int bi=-1;V bn,bq;
          for(int u=0;u<nc;u++){St*t=q+cand[u];V o=sub(cam,add(t->p,v(0,0,-DEP*t->s)));V lo=v(dot(o,t->ax),dot(o,t->ay),dot(o,t->az)),ld=v(dot(d,t->ax),dot(d,t->ay),dot(d,t->az));V n,h;float r=box(lo,ld,v(CUBE*t->s,CUBE*t->s,DEP*t->s),&n,&h);if(r>0&&r<bt){bt=r;bi=cand[u];bn=n;bq=mul(h,1/t->s);}}
          if(bi<0)continue;cov+=q[bi].on;St*t=q+bi;V N=add(add(mul(t->ax,bn.x),mul(t->ay,bn.y)),mul(t->az,bn.z));V P_=add(cam,mul(d,bt));
          V L=norm(sub(v(PX,PY,60),P_));float dist=PX-P_.x;float att=320/(dist+200);V vv=mul(d,-1),hv=norm(add(L,vv));
          float grain=.86f+.30f*fbm(add(mul(bq,.38f),v(bi*7.3f,0,0)),3,950);
          V alb=mul(v(.80f,.235f,.030f),grain);
          float lp=(.62f+2.1f*hit)*att;V o=mul(had(alb,v(.75f,.95f,1.25f)),fmaxf(0,dot(N,L))*lp*1.1f);
          o=add(o,mul(v(.70f,.90f,1.25f),(powf(fmaxf(0,dot(N,hv)),34)*1.4f+.09f*fmaxf(0,dot(N,L)))*lp));
          V kl=norm(v(-.35f,-.75f,.75f));o=add(o,mul(alb,fmaxf(0,dot(N,kl))*.55f));o=add(o,mul(v(1,.85f,.7f),powf(fmaxf(0,dot(N,norm(add(kl,vv)))),46)*.42f));
          float ff=ss(.80f,.98f,fabsf(bn.z))*(bq.z>0);float rr=fmaxf(fabsf(bq.x),fabsf(bq.y))/CUBE;
          float core=expf(-(bq.x*bq.x+bq.y*bq.y)/26.f);V em=mul(v(1.30f,.31f,.030f),(ff*(.16f+.85f*core)+(1-ff)*.05f)*grain);
          float dz=(DEP-bq.z)/(2*DEP);if(!ff)em=add(em,mul(v(1.1f,.24f,.02f),.20f*(1-dz)*(1-dz)));(void)rr;
          V hot=mul(v(2.1f,.85f,.22f),t->heat*(.18f+.82f*core));
          // travelling glint as the beam rakes the face
          o=mul(o,1-.80f*(!ff)*dz);o=add(o,add(em,hot));float fz=powf(1-fmaxf(0,dot(N,vv)),4);o=add(o,mul(v(.25f,.5f,.95f),fz*.35f));
          sum=add(sum,mul(o,q[bi].on));}
        if(cov>0)c.p[y*W+x]=add(mul(c.p[y*W+x],1-cov/9),mul(sum,1/9.f));}}
    bloom(c,.85f,.12f,.14f,.10f);
    #pragma omp parallel for
    for(int i=0;i<W*HH;i++){float Y=(i/W)/(float)HH;c.p[i]=tonemap(mul(c.p[i],1-.25f*powf(fabsf(Y-.5f)*2,3)));}
    put(stdout,c);}
}
