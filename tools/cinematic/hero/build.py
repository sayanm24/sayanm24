import base64,subprocess,os,sys,cv2
from lxml import etree
A='/home/claude/repo/assets/';X='{http://www.w3.org/1999/xlink}href'
b=lambda p,m:f'data:image/{m};base64,'+base64.b64encode(open(p,'rb').read()).decode()
def avif(s,o,crf):
    subprocess.run(['ffmpeg','-loglevel','error','-y','-i',s,'-c:v','libsvtav1','-preset','4','-crf',str(crf),'-g','2000','-svtav1-params','tune=0','-pix_fmt','yuv420p10le','-color_primaries','bt709','-color_trc','iec61966-2-1','-colorspace','bt709','-loop','0',o],check=True,stderr=subprocess.DEVNULL);print(o,os.path.getsize(o)//1024,'KB')
NS='http://www.w3.org/2000/svg';E=lambda t,**k:etree.Element(f'{{{NS}}}{t}',{a.replace('_','-'):str(v) for a,v in k.items()})
def src(f):
    if not os.path.exists(f'orig_{f}.svg'): subprocess.run(['cp',A+f+'.svg',f'orig_{f}.svg'])
    return etree.parse(f'orig_{f}.svg').getroot()
avif('hero.mkv','hero.avif',sys.argv[1]);avif('neb.mkv','neb.avif',sys.argv[2])
fg=cv2.imread('fg.png',-1);cv2.imwrite('fg.webp',fg,[cv2.IMWRITE_WEBP_QUALITY,95])
r=src('hero');g=r[1];k=list(g);keep=k[7:10]+k[51:60]
for e in k: g.remove(e)
def img(x,y,w,h,p,m): return E('image',x=x,y=y,width=w,height=h,preserveAspectRatio='none',href=b(p,m))
g.append(img(20,10,960,320.7,'hero.avif','avif'))
for e in keep: g.append(e)
g.append(img(20,10,960,320.7,'fg.webp','webp'))
for i in(61,62,63,64): 
    g.append(k[i])
need=etree.tostring(g).decode()
for e in k[10:51]+k[1:5]:
    for d in e.iter():
        i=d.get('id')
        if i and f'#{i})' in need and d not in g.iter(): print('moving def',i);r[0].append(d)
for d in list(r[0]):
    if d.get('id') and f"#{d.get('id')}" not in etree.tostring(g).decode()+etree.tostring(r[2]).decode(): r[0].remove(d)
etree.ElementTree(r).write(A+'hero.svg');
r=src('nebula');g=r[2];k=list(g)
rect=[e for e in k[0].iter() if e.tag.endswith('}g') and e.get('clip-path')=='url(#nbL)'][0]
for i in(0,1,2,3,4,7): g.remove(k[i])
g.insert(0,img(0,0,400,520,'neb.avif','avif'));g.insert(1,rect)
etree.ElementTree(r).write(A+'nebula.svg')
for f in('hero','nebula'): 
    s=open(A+f+'.svg').read();import re;ids=set(re.findall(r'id="([^"]+)"',s));print(f,len(s)//1024,'KB','missing',set(re.findall(r'url\(#([^)]+)\)',s))-ids)
