import re,base64,subprocess,io,sys,os
import numpy as np
from PIL import Image
from scipy import ndimage as nd
R='/home/claude/repo/'
b=lambda p:base64.b64encode(open(p,'rb').read()).decode()
def avif(src,out,crf,vf='null'):
    subprocess.run(['ffmpeg','-loglevel','error','-y','-i',src,'-vf',vf,'-c:v','libsvtav1','-preset','4','-crf',str(crf),'-g','2000','-svtav1-params','tune=0:enable-overlays=0','-pix_fmt','yuv420p10le','-color_primaries','bt709','-color_trc','iec61966-2-1','-colorspace','bt709','-loop','0',out],check=True,stderr=subprocess.DEVNULL)
    print(out,os.path.getsize(out)//1024,'KB')
what=sys.argv[1:]
if 'skills' in what:
    avif('skills.mkv','skills.avif',int(os.environ.get('CRF','34')))
    t=open(R+'assets/tech-stack.svg').read() if not os.path.exists('ts_orig.svg') else open('ts_orig.svg').read()
    open('ts_orig.svg','w').write(t)
    d0=t.index('<defs>');d1=t.index('</defs>');defs=re.sub(r'<g id="pl0">.*','',t[d0:d1],flags=re.S)
    for i in('blr','gran'): defs=re.sub(rf'<filter id="{i}".*?</filter>','',defs)
    for i in('sunC','limb','cor','cor2','ray','term'): defs=re.sub(rf'<(radial|linear)Gradient id="{i}".*?</\1Gradient>','',defs)
    k=t.index('SKILLS ARSENAL</text>');k=t.rindex('<text',0,k);k=t.rindex('<text',0,k);tail=t[k:]
    # machined-metal title, lit from the star behind it
    from playwright.sync_api import sync_playwright
    st=re.search(r'<style>.*?</style>',t,re.S).group(0);Z=6
    with sync_playwright() as p:
        br=p.chromium.launch();g=br.new_page(viewport={'width':140*Z,'height':40*Z})
        g.set_content(f'<body style="margin:0;background:#000"><svg width="{140*Z}" height="{40*Z}" viewBox="0 0 140 40">{st}<text x="70.6" y="26.4" text-anchor="middle" class="d" font-weight="900" font-size="18.5" letter-spacing="1.2" fill="#fff">SKILLS</text></svg>');g.wait_for_timeout(400)
        m=np.array(Image.open(io.BytesIO(g.screenshot())).convert('L'))/255.;br.close()
    dt=nd.distance_transform_edt(m>.5);h=np.minimum(dt,7.)
    h=nd.gaussian_filter(h,1.1);gy,gx=np.gradient(h);n=np.dstack([-gx,-gy,np.full_like(h,.75)]);n/=np.linalg.norm(n,axis=2,keepdims=True)
    H_,W_=m.shape;yy,xx=np.mgrid[0:H_,0:W_];env=np.clip(.5-.5*n[...,1],0,1)
    brush=nd.gaussian_filter1d(np.random.default_rng(3).normal(size=m.shape),14,axis=1);brush/=abs(brush).max()
    base=np.array([.006,.005,.006])*(1+.5*brush[...,None])+np.array([.022,.018,.018])*(np.clip(1-(yy/H_-.36)*3.2,0,1)**2)[...,None]*(n[...,2:]>.98)
    rim=np.clip(-n[...,1],0,1)[...,None]**2.2*np.array([1.,.86,.62])*1.3+np.clip(n[...,1],0,1)[...,None]**1.4*np.array([1.,.42,.10])*.30+np.clip(abs(n[...,0]),0,1)[...,None]**2*np.array([1.,.55,.18])*.22
    col=np.clip(base+rim,0,1)**(1/1.9)
    ext=np.zeros_like(m)
    for i in range(1,11): ext=np.maximum(ext,nd.shift(m,(i,0),order=1))
    sh=nd.gaussian_filter(nd.shift(np.maximum(m,ext),(6,0),order=1),9)*.85
    a=np.maximum(m,ext);out=np.where(m[...,None]>.5,col,np.array([.17,.04,.01])*(1-.35*brush[...,None]))
    A=a+(1-a)*sh;rgb=(out*a[...,None])/np.maximum(A[...,None],1e-4)
    Image.fromarray((np.dstack([np.clip(rgb,0,1),A])*255).astype(np.uint8)).save('title.webp',quality=90)
    tw=''.join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#fff"><animate attributeName="opacity" values="0;.95;0" dur="{d}s" begin="-{d/3:.1f}s" repeatCount="indefinite"/></circle>' for x,y,r,d in((166,250,1.1,4.1),(455,113,1.,5.3),(313,124,.9,3.7),(626,422,.9,4.6),(272,476,1.,6.1),(691,26,.9,5.0),(126,67,.8,3.3),(560,92,.7,4.4)))
    s=t[:d0]+defs+'</defs><g clip-path="url(#tsC)"><rect width="800" height="520" fill="#05090f"/>'+f'<image width="800" height="520" preserveAspectRatio="none" href="data:image/avif;base64,{b("skills.avif")}"/>'+f'<image x="330" y="244" width="140" height="40" href="data:image/webp;base64,{b("title.webp")}"/>'+tw+tail
    print('g balance',s.count('<g')-s.count('<g/>')-s.count('</g>'),'tail starts',re.sub(r'd="[^"]*"','',tail)[:90])
    open(R+'assets/tech-stack.svg','w').write(s);print('tech-stack.svg',len(s)//1024,'KB')
if 'name' in what:
    os.environ.get('SKIP') or avif('name.mkv','name.avif',int(os.environ.get('CRF','34')))
    t=open('sy_orig.svg').read() if os.path.exists('sy_orig.svg') else open(R+'assets/sayan.svg').read();open('sy_orig.svg','w').write(t)
    head=t[:t.index('<defs>')];bd=re.search(r'<linearGradient id="bd".*?</linearGradient>',t,re.S).group(0)
    tx=re.findall(r'<text .*?</text>',t,re.S);tx=[x for x in tx if 'class="t"' in x or 'class="m"' in x]
    tx=[x.replace('#5f84a6','#9dbcd8').replace('#7fa3c4','#a9c6e0').replace('class="m"','class="m" stroke="#05090f" stroke-width="2.6" stroke-opacity=".75" stroke-linejoin="round" paint-order="stroke"') for x in tx]
    s=head+f'<defs>{bd}<clipPath id="pc"><rect x="20" y="10" width="960" height="216" rx="14"/></clipPath></defs><g clip-path="url(#pc)"><rect x="20" y="10" width="960" height="216" fill="#05090f"/><image x="20" y="10" width="960" height="216" preserveAspectRatio="none" href="data:image/avif;base64,{b("name.avif")}"/></g><rect x="20.5" y="10.5" width="959" height="215" rx="14" fill="none" stroke="url(#bd)" stroke-width="1.4" opacity=".9"/>'+''.join(tx)+'<circle cx="852" cy="22" r=".8" fill="#fff"><animate attributeName="opacity" values="0;1;0" dur="4s" repeatCount="indefinite"/></circle></svg>'
    open(R+'assets/sayan.svg','w').write(s);print('sayan.svg',len(s)//1024,'KB',len(tx),'texts')
if 'bh' in what:
    os.environ.get('SKIP') or avif('bh.mkv','bh.avif',int(os.environ.get('CRF','34')))
    A=R+'tools/commits/assets/'
    sky=np.fromfile('bh_sky.raw','<f4').reshape(474,1600,3);x=sky*(2.51*sky+.03)/(sky*(2.43*sky+.59)+.14);x=np.clip(x,0,1)**(1/2.2)
    y0,y1=round(50*1.6),round(266*1.6);Image.fromarray((x[y0:y1,32:1568]*255).astype(np.uint8)).save(A+'bh_sky.webp',quality=88)
    raw=subprocess.run(['ffmpeg','-loglevel','error','-i','bh.mkv','-vf',"select='not(mod(n,5))',format=gray",'-vsync','0','-f','rawvideo','-'],capture_output=True,check=True).stdout
    F=np.frombuffer(raw,np.uint8).reshape(-1,474,1024);mx=nd.gaussian_filter(F.max(0)/255.,2.2);e=np.clip((mx-.13)/.24,0,1);e=e*e*(3-2*e);lab,_=nd.label(e>.02);e*=lab==lab[237,300] if lab[237,300] else 1
    yy,xx=np.mgrid[0:474,0:1024];Y=34+(yy+.5)/1.6;X=180+(xx+.5)/1.6;ins=(Y>85.2)&(Y<298.8)
    fe=np.clip((X-180)/60,0,1)*np.clip((820-X)/60,0,1);fe=fe*fe*(3-2*fe);M=np.where(ins,fe,e*fe)
    Image.fromarray((M*255).astype(np.uint8)).convert('RGB').save(A+'bh_mask.webp',quality=92)
    subprocess.run(['cp','bh.avif','bh_map.txt',A],check=True)
    for f in('bh.webp','bh_front.webp'):
        if os.path.exists(A+f): os.remove(A+f)
    G=R+'tools/commits/gen_commits.py';s=open(G).read()
    if 'bh.avif' not in s:
        def sub(a,c):
            global s
            assert a in s,a[:60]; s=s.replace(a,c)
        sub('CX, CY, ROLL = 500.0, 190.0, -7.0','CX, CY, ROLL = 500.0, 182.0, 0.0   # sprite centre; roll is baked into the render')
        sub('SPR_W, SPR_H = 550.0, 300.0    # sprite display size (sprite px * 0.5)','SPR_W, SPR_H = 640.0, 296.25   # footage display size (px / 1.6)')
        i=s.index('    st = []\n    for i in range(150)');j=s.index("    P.append('</g>')\n    # header")
        s=s[:i]+'''    asset = lambda f: b64(os.path.join(ROOT, "assets", f))
    P.append(f'<image x="{px}" y="{py}" width="{pw}" height="{ph}" preserveAspectRatio="none" xlink:href="data:image/webp;base64,{asset("bh_sky.webp")}"/>')
'''+s[j:]
        # move the hole behind the HUD text: footage first, then labels
        i=s.index('    # black hole: back layer');j=s.index('    # orbiting hot spots');k=s.index('    # contribution squares')
        s=s[:i]+s[k:]
        h=s.index('    # header / footer text')
        s=s[:h]+'''    # ray-traced footage (tools rendered offline): opaque inside the frame, disk spills over the border through the mask
    P.append(f'<rect x="{px+.5}" y="{py+.5}" width="{pw-1}" height="{ph-1}" rx="14" fill="none" stroke="url(#bd)" stroke-width="1.4" opacity=".9"/>')
    box = f'x="{CX-SPR_W/2}" y="{CY-148}" width="{SPR_W}" height="{SPR_H}" preserveAspectRatio="none"'
    P.append(f'<mask id="bm" maskUnits="userSpaceOnUse" x="{CX-SPR_W/2}" y="{CY-148}" width="{SPR_W}" height="{SPR_H}"><image {box} xlink:href="data:image/webp;base64,{asset("bh_mask.webp")}"/></mask>')
    P.append(f'<g mask="url(#bm)"><image {box} xlink:href="data:image/avif;base64,{asset("bh.avif")}"/></g>')
'''+s[h:]
        sub('#5f84a6','#9dbcd8');sub('#7fa3c4','#a9c6e0')
        # little lit cubes instead of flat squares
        sub('''    P.append('</defs>')

    # panel''','''    c2 = 7.8 / 2
    P.append(f'<linearGradient id="cf" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".42"/><stop offset=".45" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".38"/></linearGradient>'
             f'<g id="cb"><path d="M{-c2},{-c2}l1.7,-1.7h{2*c2}l-1.7,1.7z" fill="#fff" fill-opacity=".34"/><path d="M{c2},{-c2}l1.7,-1.7v{2*c2}l-1.7,1.7z" fill="#000" fill-opacity=".45"/><rect x="{-c2}" y="{-c2}" width="{2*c2}" height="{2*c2}" rx=".8" fill="url(#cf)"/></g>')
    P.append('</defs>')

    # panel''')
        a=s.index("f'<rect x=\"{-cell/2}\"");z=s.index("P.append('<g style=\"mix-blend-mode:screen\">' + \"\".join(sq)")
        blk=s[a:z]
        blk=blk.replace('''f'<rect x="{-cell/2}" y="{-cell/2}" width="{cell}" height="{cell}" rx="1.4" fill="{base}">\'''','''f'<g><path d="M-3.9,-3.9l1.7,-1.7h7.8v7.8l-1.7,1.7h-7.8z" fill="{base}">\'''')
        blk=blk.replace('''{k(tr+0.45)};1"/>'
                f'<animate attributeName="opacity"''','''{k(tr+0.45)};1"/></path><use xlink:href="#cb"/>'
                f'<animate attributeName="opacity"''').replace('</rect></g></g>','</g></g></g>')
        s=s[:a]+blk+s[z:]
        sub("P.append('<g style=\"mix-blend-mode:screen\">' + \"\".join(sq) + '</g>')","P.append('<g>' + \"\".join(sq) + '</g>')")
        open(G,'w').write(s)
