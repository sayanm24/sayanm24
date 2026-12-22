import bpy,math,random,sys,os
from mathutils import Vector as V, Matrix
import bmesh
mode=sys.argv[1];SPP=int(sys.argv[2]);PCT=int(sys.argv[3]) if len(sys.argv)>3 else 100
R=random.Random(24)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;C=sc.collection
def link(o): C.objects.link(o);return o
def mat(name,**k):
    m=bpy.data.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF']
    for a,v in k.items():
        n=a.replace('_',' ');b.inputs[n].default_value=v
    return m,m.node_tree,b
class N:  # tiny node helper
    def __init__(s,t): s.t=t
    def n(s,ty,**k):
        x=s.t.nodes.new(ty)
        for a,v in k.items(): setattr(x,a,v)
        return x
    def m(s,op,a,b=None,c=None):
        x=s.n('ShaderNodeMath',operation=op)
        for i,v in enumerate((a,b,c)):
            if v is None: continue
            if isinstance(v,(int,float)): x.inputs[i].default_value=v
            else: s.t.links.new(v,x.inputs[i])
        return x.outputs[0]
    def l(s,a,b): s.t.links.new(a,b)
def mesh(name,vs,fs,m=None,smooth=False):
    me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update();o=link(bpy.data.objects.new(name,me))
    if m: me.materials.append(m)
    if smooth:
        for p in me.polygons:p.use_smooth=True
    return o
# ---------- camera
cd=bpy.data.cameras.new('cam');cam=link(bpy.data.objects.new('cam',cd));cam.location=(0,0,.95);cam.rotation_euler=(math.pi/2,0,0);cd.lens=2058/1920*36;cd.shift_y=(365-321)/1920;cd.clip_end=20000;sc.camera=cam
px=lambda x:(x/1736*1920-960)/2058   # banner px -> tan(azimuth)
# ---------- world
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;t=N(w.node_tree);env=t.n('ShaderNodeTexEnvironment');env.image=bpy.data.images.load(os.path.abspath('sky_env.hdr'))
mp=t.n('ShaderNodeMapping');mp.inputs['Rotation'].default_value=(0,0,math.radians(-90));tc=t.n('ShaderNodeTexCoord');t.l(tc.outputs['Generated'],mp.inputs[0]);t.l(mp.outputs[0],env.inputs[0]);bgn=w.node_tree.nodes['Background'];t.l(env.outputs[0],bgn.inputs[0]);bgn.inputs[1].default_value=1.0
city=mode in('plate',)
if mode=='plate':
    # ---------- buildings
    def facade(name,warm,lit):
        m,nt,b=mat(name,Base_Color=(.05,.075,.11,1),Roughness=.2,Metallic=.6);q=N(nt)
        g=q.n('ShaderNodeNewGeometry');s=q.n('ShaderNodeSeparateXYZ');q.l(g.outputs['Position'],s.inputs[0]);sn=q.n('ShaderNodeSeparateXYZ');q.l(g.outputs['True Normal'],sn.inputs[0]);oi=q.n('ShaderNodeObjectInfo')
        side=q.m('GREATER_THAN',q.m('ABSOLUTE',sn.outputs[0]),.5);u=q.m('ADD',q.m('MULTIPLY',s.outputs[1],side),q.m('MULTIPLY',s.outputs[0],q.m('SUBTRACT',1,side)))
        wx=q.m('ADD',2.3,q.m('MULTIPLY',oi.outputs['Random'],2.2));U=q.m('DIVIDE',u,wx);Z=q.m('DIVIDE',s.outputs[2],3.7)
        fu,fz=q.m('FRACT',U),q.m('FRACT',Z);iu,iz=q.m('FLOOR',U),q.m('FLOOR',Z)
        def wn(a,b_,c):
            cb=q.n('ShaderNodeCombineXYZ');
            for i,v in enumerate((a,b_,c)):
                if isinstance(v,(int,float)): cb.inputs[i].default_value=v
                else:q.l(v,cb.inputs[i])
            z=q.n('ShaderNodeTexWhiteNoise');q.l(cb.outputs[0],z.inputs[0]);return z.outputs[0]
        rr=q.m('MULTIPLY',oi.outputs['Random'],977);r1=wn(iu,iz,rr);r2=wn(iu,iz,q.m('ADD',rr,31));r3=wn(q.m('FLOOR',q.m('DIVIDE',iu,4)),iz,q.m('ADD',rr,57))
        on=q.m('GREATER_THAN',q.m('ADD',q.m('MULTIPLY',r1,.62),q.m('MULTIPLY',r3,.38)),q.m('ADD',lit,q.m('MULTIPLY',q.m('SUBTRACT',oi.outputs['Random'],.5),.16)))
        win=q.m('MULTIPLY',q.m('MULTIPLY',q.m('GREATER_THAN',fu,.12),q.m('LESS_THAN',fu,.88)),q.m('MULTIPLY',q.m('GREATER_THAN',fz,.22),q.m('LESS_THAN',fz,.86)))
        win=q.m('MULTIPLY',win,q.m('LESS_THAN',q.m('ABSOLUTE',sn.outputs[2]),.5))
        cr=q.n('ShaderNodeValToRGB');q.l(r2,cr.inputs[0]);e=cr.color_ramp;e.elements[0].color=(1,.36,.09,1);e.elements[1].position=1;e.elements[1].color=(.75,.88,1,1)
        for p,c in((.45,(1,.50,.17,1)),(.80,(1,.70,.38,1)),(.93,(1,.86,.68,1))): x=e.elements.new(p);x.color=c
        st=q.m('MULTIPLY',q.m('MULTIPLY',on,win),q.m('MULTIPLY',q.m('ADD',.25,q.m('POWER',r2,2)),warm))
        q.l(cr.outputs[0],b.inputs['Emission Color']);
        # aerial haze toward the afterglow
        em=q.n('ShaderNodeEmission');hz=q.n('ShaderNodeMix',data_type='RGBA');hf=q.m('MINIMUM',q.m('DIVIDE',s.outputs[2],150),1);q.l(hf,hz.inputs[0]);hz.inputs[6].default_value=(.135,.050,.020,1);hz.inputs[7].default_value=(.014,.028,.050,1);q.l(hz.outputs[2],em.inputs[0])
        mx=q.n('ShaderNodeMixShader');ds=q.m('SUBTRACT',1,q.m('EXPONENT',q.m('DIVIDE',s.outputs[1],-5200)));q.l(ds,mx.inputs[0]);q.l(st,b.inputs['Emission Strength']);q.l(b.outputs[0],mx.inputs[1]);q.l(em.outputs[0],mx.inputs[2]);q.l(mx.outputs[0],nt.nodes['Material Output'].inputs[0]);return m
    F=[facade('f0',1.9,.665),facade('f1',1.4,.72),facade('f2',2.4,.62)]
    beacon,_,bb=mat('beacon',Emission_Color=(1,.05,.02,1),Emission_Strength=28.);crown,_,_b=mat('crown',Emission_Color=(1,.50,.16,1),Emission_Strength=3.2);cool,_,_b=mat('cool',Emission_Color=(.25,.6,1,1),Emission_Strength=3.)
    cube=[(-.5,-.5,0),(.5,-.5,0),(.5,.5,0),(-.5,.5,0),(-.5,-.5,1),(.5,-.5,1),(.5,.5,1),(-.5,.5,1)];cf=[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]
    def box(x,y,z,sx,sy,sz,m,rot=0):
        o=mesh('b',cube,cf,m);o.location=(x,y,z);o.scale=(sx,sy,sz);o.rotation_euler=(0,0,0);return o
    def tower(x,y,wd,h):
        m=R.choice(F);d=wd*R.uniform(.7,1.2);k=R.random()
        if h>95 and k<.55:
            a=R.uniform(.55,.8);box(x,y,0,wd,d,h*a,m);box(x,y,h*a,wd*.78,d*.78,h*(1-a)*.75,m);box(x,y,h*a+h*(1-a)*.75,wd*.5,d*.5,h*(1-a)*.25,m);tw=.5
        else: box(x,y,0,wd,d,h,m);box(x+wd*R.uniform(-.2,.2),y,h,wd*.4,d*.4,R.uniform(3,7),F[1]);tw=1
        if h>95:
            if R.random()<.55: box(x,y,h,1.1,1.1,h*R.uniform(.10,.2),F[1]);box(x,y,h*1.0+h*.15,1.7,1.7,1.7,beacon)
            if R.random()<.5: box(x,y,h-2.2,wd*tw+.6,d*tw+.6,1.5,R.choice([crown,crown,cool]))
    prof=lambda p: 30+185*math.exp(-((p-1160)/125)**2)+95*math.exp(-((p-1330)/90)**2)+58*math.exp(-((p-1000)/90)**2)+62*math.exp(-((p-640)/70)**2)+44*math.exp(-((p-180)/130)**2)+36*math.exp(-((p-420)/70)**2)+22*math.exp(-((p-1560)/160)**2)
    for i in range(430):
        p=R.uniform(-60,1800);y=R.uniform(1420,2500);x=px(p)*y;h=prof(p)*R.uniform(.28,.95)*y/1900;tower(x,y,R.uniform(20,40),max(10,h))
    for p,h in((1115,205),(1243,218),(1027,150),(1183,120),(1311,140),(1376,112),(962,112),(645,86),(138,62),(1078,140),(1282,96)): tower(px(p)*1500,1500,R.uniform(36,48),h*.93)
    # shoreline: tree line and street lamps
    dark,_,_b=mat('dark',Base_Color=(.004,.007,.006,1),Roughness=.95);vs=[];fs=[]
    y=1330;n=1600;xs=[-900+1800*i/n for i in range(n+1)]
    for i,x in enumerate(xs): vs+= [(x,y,-2),(x,y,3.2+3.4*abs(math.sin(i*1.7)+math.sin(i*.61+1))*R.uniform(.4,1))]
    fs=[(2*i,2*i+2,2*i+3,2*i+1) for i in range(n)];mesh('shore',vs,fs,dark)
    mesh('land',[(-4000,1331,.4),(4000,1331,.4),(4000,9000,.4),(-4000,9000,.4)],[(0,1,2,3)],dark)
    lamp,_,_b=mat('lamp',Emission_Color=(1,.47,.12,1),Emission_Strength=24.);lampw,_,_b=mat('lampw',Emission_Color=(1,.80,.55,1),Emission_Strength=20.)
    for i in range(120): x=-780+1560*i/120+R.uniform(-9,9);box(x,1322,R.uniform(4.5,6),1.15,1.15,1.15,R.choice([lamp,lamp,lampw]))
    # ---------- water
    m,nt,b=mat('water',Base_Color=(.0015,.004,.007,1),Roughness=.055,IOR=1.333);q=N(nt);g=q.n('ShaderNodeNewGeometry');mpn=q.n('ShaderNodeMapping');mpn.inputs['Scale'].default_value=(.55,1,1);q.l(g.outputs['Position'],mpn.inputs[0])
    hh=None
    for s,a in((.22,.55),(.9,.20),(3.4,.055)):
        no=q.n('ShaderNodeTexNoise');no.inputs['Scale'].default_value=s;no.inputs['Detail'].default_value=4;q.l(mpn.outputs[0],no.inputs['Vector']);z=q.m('MULTIPLY',no.outputs[0],a);hh=z if hh is None else q.m('ADD',hh,z)
    bp=q.n('ShaderNodeBump');bp.inputs['Strength'].default_value=1;bp.inputs['Distance'].default_value=.34;q.l(hh,bp.inputs['Height']);q.l(bp.outputs[0],b.inputs['Normal'])
    mesh('water',[(-3000,8,-.9),(3000,8,-.9),(3000,1332,-.9),(-3000,1332,-.9)],[(0,1,2,3)],m)
# ---------- wet quay
if mode in('plate','palmR'):
    m,nt,b=mat('asphalt',Base_Color=(.02,.021,.023,1),Roughness=.5,IOR=1.45);q=N(nt);g=q.n('ShaderNodeNewGeometry')
    def noise(s,d=6,sc3=(1,1,1)):
        mm=q.n('ShaderNodeMapping');mm.inputs['Scale'].default_value=sc3;q.l(g.outputs['Position'],mm.inputs[0]);no=q.n('ShaderNodeTexNoise');no.inputs['Scale'].default_value=s;no.inputs['Detail'].default_value=d;q.l(mm.outputs[0],no.inputs['Vector']);return no.outputs[0]
    pud=q.n('ShaderNodeMapRange');q.l(noise(.42,5,(.8,1.5,1)),pud.inputs[0]);pud.inputs[1].default_value=.44;pud.inputs[2].default_value=.56
    grit=noise(90,3);rg=q.m('ADD',.055,q.m('MULTIPLY',q.m('SUBTRACT',1,pud.outputs[0]),q.m('ADD',.20,q.m('MULTIPLY',grit,.22))));q.l(rg,b.inputs['Roughness'])
    bp=q.n('ShaderNodeBump');bp.inputs['Distance'].default_value=.006;q.l(q.m('MULTIPLY',grit,q.m('SUBTRACT',1.03,pud.outputs[0])),bp.inputs['Height']);q.l(bp.outputs[0],b.inputs['Normal'])
    cr=q.n('ShaderNodeValToRGB');q.l(noise(1.3),cr.inputs[0]);cr.color_ramp.elements[0].color=(.008,.009,.011,1);cr.color_ramp.elements[1].color=(.040,.041,.043,1);q.l(cr.outputs[0],b.inputs['Base Color'])
    ED=20.5
    mesh('quay',[(-60,1,0),(60,1,0),(60,ED,0),(-60,ED,0)],[(0,1,2,3)],m)
    con,_,_b=mat('concrete',Base_Color=(.075,.074,.072,1),Roughness=.42)
    o=mesh('kerb',[(-60,ED,-.95),(60,ED,-.95),(60,ED+.45,-.95),(-60,ED+.45,-.95),(-60,ED,.13),(60,ED,.13),(60,ED+.45,.13),(-60,ED+.45,.13)],[(0,1,5,4),(4,5,6,7),(2,3,7,6)],con)
    metal,_,_b=mat('steel',Base_Color=(.20,.21,.23,1),Metallic=1.,Roughness=.28)
    def cyl(a,b_,r,mm,seg=12):
        d=V(b_)-V(a);bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=d.length,vertices=seg,location=(V(a)+V(b_))/2);o=bpy.context.object;o.rotation_euler=d.to_track_quat('Z','Y').to_euler();o.data.materials.append(mm);bpy.ops.object.shade_smooth();return o
    for z in(.52,.88): cyl((-60,ED+.22,z),(60,ED+.22,z),.018,metal)
    for i in range(-20,22): cyl((i*2.2,ED+.22,.1),(i*2.2,ED+.22,.9),.025,metal)
    # neon sign on the railing
    fnt=bpy.data.fonts.load(os.path.abspath('script.ttf'));tc_=bpy.data.curves.new('neon','FONT');tc_.body='Vice City';tc_.font=fnt;tc_.size=1.0;tc_.fill_mode='NONE';tc_.bevel_depth=.0145;tc_.bevel_resolution=3;tc_.space_character=1.02
    nm,_,_b=mat('neon',Base_Color=(1,.4,.1,1),Emission_Color=(1,.235,.025,1),Emission_Strength=13.);tc_.materials.append(nm)
    o=link(bpy.data.objects.new('neon',tc_));ny=19.2;o.location=(px(1005)*ny,ny,.52);o.rotation_euler=(math.radians(90),math.radians(-9),0);bpy.context.view_layer.update();k=(px(1178)-px(1005))*ny/o.dimensions.x;o.scale=(k,k,k)
    bk,_,_b=mat('bk',Base_Color=(.01,.01,.012,1),Roughness=.35,Metallic=.5)
    x0=px(1005)*ny;x1=px(1178)*ny
    for xx in(x0+.35,x1-.45): cyl((xx,ny+.05,0),(xx,ny+.05,.78),.022,bk)
    cyl((x0+.1,ny+.05,.66),(x1-.15,ny+.05,.88),.016,bk)
    # car
    pre=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath='dl/CarConcept.glb');new=[o for o in bpy.data.objects if o not in pre]
    root=link(bpy.data.objects.new('car',None))
    for o in new:
        if o.parent is None:o.parent=root
    K=1.13;root.scale=(K*1.09,K,K*.97);cy=14.0;root.location=(px(1452)*cy,cy,.1593*K);root.rotation_euler=(0,0,math.radians(180+11))
    bpy.context.view_layer.update()
    lo=min((o.matrix_world@v_.co).z for o in new if o.type=='MESH' and ('tire' in o.name.lower() or 'tyre' in o.name.lower() or 'wheel' in o.name.lower()) and 'Steering' not in o.name for v_ in o.data.vertices)
    print('TYRE LOW',lo);root.location.z-=lo+.004
    for mm in bpy.data.materials:
        if not mm.use_nodes: continue
        bs=[n for n in mm.node_tree.nodes if n.type=='BSDF_PRINCIPLED']
        if not bs: continue
        b=bs[0]
        def seti(k_,v_):
            for l in list(b.inputs[k_].links): mm.node_tree.links.remove(l)
            b.inputs[k_].default_value=v_
        if mm.name.startswith('Paint 1'): seti('Base Color',(.055,.095,.15,1));seti('Metallic',.75);seti('Roughness',.30);seti('Coat Weight',1.);seti('Coat Roughness',.02)
        if mm.name.startswith('Paint 2'): seti('Base Color',(.006,.007,.009,1));seti('Metallic',.2);seti('Roughness',.25);seti('Coat Weight',1.);seti('Coat Roughness',.03)
        if mm.name.startswith('Brakelight'): seti('Emission Color',(1,.018,.012,1));seti('Emission Strength',30.)
        if mm.name.startswith('Signallight'): seti('Emission Color',(1,.03,.012,1));seti('Emission Strength',14.)
        if mm.name.startswith('Headlight'): seti('Emission Strength',20.)
    # ---- original wide-body aero kit: swan-neck wing, diffuser, twin exhausts
    bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();Mi=root.matrix_world.inverted()
    def ray(p,d):
        P=root.matrix_world@V(p);Q=(root.matrix_world.to_3x3()@V(d)).normalized();h=sc.ray_cast(dg,P,Q);return Mi@h[1] if h[0] else None
    carb,_,_b=mat('carbon',Base_Color=(.012,.013,.015,1),Roughness=.26,Metallic=.3,Coat_Weight=1.);ti,_,_b=mat('ti',Base_Color=(.42,.36,.33,1),Metallic=1.,Roughness=.22);hot,_,_b=mat('hot',Base_Color=(.01,.01,.01,1),Emission_Color=(1,.20,.03,1),Emission_Strength=1.6)
    def loc(name,vs,fs,m,sm=False):
        o=mesh(name,vs,fs,m,sm);o.parent=root;return o
    wy,wz,hw=1.70,1.13,.86;prof=[(-.17,.0),(-.13,.030),(-.03,.046),(.08,.040),(.17,.062),(.16,.040),(.05,.010),(-.08,-.004)];n=len(prof);S=24;vs=[];fs=[]
    for i in range(S+1):
        x=-hw+2*hw*i/S;c=.030*(1-(x/hw)**2);vs+=[(x,wy+a,wz+b_+c) for a,b_ in prof]
    for i in range(S):
        for a in range(n):b_=(a+1)%n;fs.append((i*n+a,i*n+b_,(i+1)*n+b_,(i+1)*n+a))
    fs+=[tuple(range(n)),tuple(range(S*n+n-1,S*n-1,-1))];w_=loc('wing',vs,fs,carb)
    def plate_yz(x,pts,t,m):
        n=len(pts);vs=[(x-t,y,z) for y,z in pts]+[(x+t,y,z) for y,z in pts];loc('pl',vs,[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],m)
    for sx in(-1,1):
        plate_yz(sx*(hw+.008),[(wy-.20,wz-.075),(wy+.17,wz-.055),(wy+.20,wz+.085),(wy-.10,wz+.055)],.007,carb)
        d=ray((sx*.46,1.42,1.6),(0,0,-1));dz=d.z if d else .85
        plate_yz(sx*.46,[(1.32,dz-.05),(1.50,dz-.05),(1.60,wz-.02),(wy+.02,wz+.03),(wy-.09,wz+.035),(1.50,wz-.10)],.010,carb)
    for sx in(-1,1):
        z=.215;p=ray((sx*.52,3.2,z),(0,-1,0));y=p.y if p else 1.85
        for rr,m,a,b_ in((.066,ti,-.10,.055),(.052,hot,-.05,.012)):
            seg=40;vs=[];fs=[]
            for yy_,ra in(((y+a),rr),((y+b_),rr),((y+b_),rr*.86),((y+b_-.10),rr*.84)) if m is ti else ((y+b_-.03,.0005),(y+b_-.03,rr)): vs+=[(sx*.52+ra*math.cos(2*math.pi*k_/seg),yy_,z+ra*math.sin(2*math.pi*k_/seg)) for k_ in range(seg)]
            for q_ in range(len(vs)//seg-1):
                for k_ in range(seg):fs.append((q_*seg+k_,q_*seg+(k_+1)%seg,(q_+1)*seg+(k_+1)%seg,(q_+1)*seg+k_))
            loc('exh',vs,fs,m,True)
        P=root.matrix_world@V((sx*.52,y+.06,z));print('EXH',960+P.x/P.y*2058,365+(.95-P.z)/P.y*2058)
    for i in range(7):
        x=-.36+.12*i;p=ray((x,3.2,.16),(0,-1,0));y=p.y if p else 1.8
        plate_yz(x,[(y-.25,.10),(y+.07,.115),(y+.05,.185),(y-.25,.20)],.006,carb)
    lp=[o for o in new if o.name.startswith('License Plate')][0]
    wp,_,_b=mat('plate',Base_Color=(.62,.63,.62,1),Roughness=.35,Emission_Color=(1,.92,.8,1),Emission_Strength=.10);ink,_,_b=mat('ink',Base_Color=(.01,.012,.02,1),Roughness=.4)
    bpy.context.view_layer.update();cs=[lp.matrix_world@V(c) for c in lp.bound_box];ce=sum(cs,V())/8
    fw=(root.matrix_world.to_quaternion()@V((0,1,0))).normalized();fw=(root.matrix_world.to_3x3()@V((0,1,0))).normalized();rt=V((0,0,1)).cross(fw).normalized();up=V((0,0,1))
    ce=ce+fw*.055;pw,ph=.285,.07
    mesh('lpl',[tuple(ce-rt*pw-up*ph),tuple(ce+rt*pw-up*ph),tuple(ce+rt*pw+up*ph),tuple(ce-rt*pw+up*ph)],[(0,1,2,3)],wp)
    tx=bpy.data.curves.new('lt','FONT');tx.body='SAYANM24';tx.align_x='CENTER';tx.align_y='CENTER';tx.size=.092;tx.offset=.0028;tx.materials.append(ink);o=link(bpy.data.objects.new('lt',tx));M=Matrix((rt,up,fw)).transposed().to_4x4();M.translation=ce+fw*.004;o.matrix_world=M
    # lighting: tail glow spill, cool rim, warm street lamp off-camera
    def area(loc,to,sz,e,col):
        L=bpy.data.lights.new('a','AREA');L.size=sz;L.energy=e;L.color=col;o=link(bpy.data.objects.new('a',L));o.location=loc;o.rotation_euler=(V(to)-V(loc)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False;o.visible_glossy=(sz<3.1);return o
    cc=(px(1452)*cy,cy,.6)
    area((cc[0]-5.5,cy-1.5,3.4),cc,3.2,230,(1,.52,.20));area((cc[0]+3.5,cy-5,4.4),cc,6.5,260,(.42,.68,1));area((cc[0]-1,cy+5,3.8),cc,3,200,(1,.45,.15))
if mode=='plate' and len(sys.argv)>4:
    q=lambda d:cc[0]+d
    o=area((q(1.6),cy-7.5,2.6),(q(.6),cy-2,.75),1.,210,(.42,.66,1));o.data.shape='RECTANGLE';o.data.size=16;o.data.size_y=.55;o.visible_glossy=True
    o=area((q(-2.6),cy-7,1.9),(q(.2),cy-2,.6),1.8,60,(1,.55,.25));o.visible_glossy=False
    for dx in(-.35,1.05):
        o=area((q(dx)+.35,cy-2.75,.80),(q(dx)+.35,cy-4.6,0),.5,34,(1,.03,.02));o.visible_glossy=False
# ---------- palms
bark,nt,b=mat('bark',Base_Color=(.035,.026,.02,1),Roughness=.9);leaf,_,_b=mat('leaf',Base_Color=(.018,.035,.014,1),Roughness=.5)
def palm(x,y,h,lean,seed,L=2.7,nf=26,trunk=True):
    r=random.Random(seed);vs=[];fs=[];top=V((x+lean,y,h))
    if trunk:
        S=60
        for i in range(S+1):
            t_=i/S;c=V((x+lean*t_**1.8,y,h*t_));ra=(.20-.085*t_)*(1+.10*(i%2))+.12*math.exp(-t_*14)
            vs+=[tuple(c+V((ra*math.cos(a*math.pi/6),ra*math.sin(a*math.pi/6),0))) for a in range(12)]
        for i in range(S):
            for a in range(12):b_=(a+1)%12;fs.append((i*12+a,i*12+b_,i*12+12+b_,i*12+12+a))
        mesh('trunk',vs,fs,bark)
    vs=[];fs=[]
    for f in range(nf):
        az=f*2.399+r.uniform(-.2,.2);el=r.uniform(-.55,1.15) if f>5 else 1.2;l=L*r.uniform(.8,1.1);d=V((math.cos(az),math.sin(az),0));p=top.copy();e=el;prev=p.copy();n=46
        side=V((-d.y,d.x,0))
        for i in range(n):
            t_=i/n;e-=(.050+.032*t_)*(1.0 if el>0 else .55);p=p+(d*math.cos(e)+V((0,0,math.sin(e))))*(l/n);tan=(p-prev).normalized();up=side.cross(tan).normalized()
            k=len(vs);wr=.018*(1-t_)+.004;vs+=[tuple(prev-side*wr),tuple(prev+side*wr),tuple(p+side*wr),tuple(p-side*wr)];fs.append((k,k+1,k+2,k+3))
            if i>4:
                ll=.62*math.sin(math.pi*min(1,.12+t_*.93))**.6*r.uniform(.85,1.1)*L/2.7
                for s in(-1,1):
                    q=(side*s*.80+tan*.62-V((0,0,1))*r.uniform(.22,.62)).normalized();a=p;b1=a+q*ll*.55-V((0,0,.03));c=a+q*ll-V((0,0,.16*ll/.6));w_=tan*.021;k=len(vs);vs+=[tuple(a-w_*.6),tuple(a+w_*.6),tuple(b1+w_),tuple(b1-w_),tuple(c)];fs+=[(k,k+1,k+2,k+3),(k+3,k+2,k+4)]
            prev=p.copy()
    mesh('fronds',vs,fs,leaf)
PY=34
if mode=='palmR':
    for o in sc.objects:
        if o.type in('MESH','FONT'):o.is_holdout=True
        if o.type=='LIGHT':o.data.energy=0
    palm(px(1424)*PY,PY,6.05,-.55,5,2.75,30)
if mode=='palmL':
    for p,y,h,le,s in((92,30,5.35,-.5,3),(8,24,3.9,.35,8),(330,46,6.3,.5,12)): palm(px(p)*y,y,h,le,s,2.7,28)
    # shrubs
    vs=[];fs=[];r=random.Random(3)
    for i in range(26000):
        p=r.uniform(-30,400);y=r.uniform(20,30);hm=(.85+.35*math.sin(p*.045)+.25*math.sin(p*.11+1))*max(0,1-(p/420)**4);c=V((px(p)*y,y,r.random()**.7*hm*1.05-.3));a=r.uniform(0,6.28);u=V((math.cos(a),math.sin(a),r.uniform(-.6,.9))).normalized()*r.uniform(.07,.19);w_=V((-u.y,u.x,0)).normalized()*.022;k=len(vs);vs+=[tuple(c-w_*.3),tuple(c+u*.5+w_),tuple(c+u),tuple(c+u*.5-w_)];fs.append((k,k+1,k+2,k+3))
    mesh('shrub',vs,fs,leaf)
if mode in('palmR','palmL'):
    L=bpy.data.lights.new('s','SUN');L.energy=.16;L.color=(1,.42,.12);o=link(bpy.data.objects.new('s',L));o.rotation_euler=(math.radians(97),0,math.radians(-14))
if mode=='heli':
    body,_,_b=mat('hb',Base_Color=(.012,.018,.027,1),Metallic=.4,Roughness=.28,Coat_Weight=1.);gl,_,_b=mat('hg',Base_Color=(.004,.007,.011,1),Roughness=.03,Coat_Weight=1.);st,_,_b=mat('hs',Base_Color=(.05,.055,.06,1),Metallic=1.,Roughness=.35)
    D=62;ox,oz=px(1088)*D,.95+(330-66)/1861*D;root=link(bpy.data.objects.new('H',None));parts=[]
    def loft(sec,m,seg=28,name='l'):
        vs=[];fs=[]
        for x,zc,hw,hu,hd,ex in sec:
            for a in range(seg):
                t_=2*math.pi*a/seg;c,s=math.cos(t_),math.sin(t_);vs.append((x,hw*math.copysign(abs(c)**ex,c),zc+(hu if s>0 else hd)*math.copysign(abs(s)**ex,s)))
        n=len(sec)
        for i in range(n-1):
            for a in range(seg):b_=(a+1)%seg;fs.append((i*seg+a,i*seg+b_,(i+1)*seg+b_,(i+1)*seg+a))
        fs+= [tuple(range(seg))[::-1],tuple((n-1)*seg+a for a in range(seg))];o=mesh(name,vs,fs,m,True);sb=o.modifiers.new('s','SUBSURF');sb.levels=sb.render_levels=2;o.parent=root;return o
    # nose at +x
    loft([(3.05,-.18,.05,.05,.05,1),(2.9,-.15,.42,.26,.25,.9),(2.45,-.05,.74,.55,.50,.85),(1.7,.08,.93,.86,.68,.8),(.8,.12,.98,.97,.74,.75),(-.6,.12,.97,.97,.74,.75),(-1.6,.20,.80,.85,.60,.8),(-2.4,.36,.46,.55,.38,.9),(-3.2,.46,.26,.30,.24,1),(-6.6,.66,.12,.13,.13,1),(-7.0,.70,.06,.07,.07,1)],body)
    loft([(1.25,1.02,.10,.06,.1,1),(.9,1.12,.42,.22,.2,.85),(0,1.18,.50,.32,.3,.8),(-1.2,1.08,.42,.28,.3,.8),(-2.1,.80,.16,.14,.2,1)],body)
    loft([(2.86,-.02,.30,.16,.10,1),(2.45,.12,.70,.42,.12,.85),(1.7,.30,.915,.66,.16,.8),(1.15,.38,.965,.68,.18,.78)],gl)
    for xx in(.15,-.75):
        o=mesh('win',[(xx-.36,-.995,.10),(xx+.36,-.995,.10),(xx+.33,-.93,.72),(xx-.33,-.93,.72)],[(0,1,2,3)],gl);o.parent=root
    def fin(pts,m,y=.05):
        n=len(pts);vs=[(x,-y,z) for x,z in pts]+[(x,y,z) for x,z in pts];fs=[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)];o=mesh('fin',vs,fs,m);o.parent=root
    fin([(-6.2,.62),(-7.0,.62),(-7.75,2.0),(-7.25,2.0)],body);fin([(-6.5,.6),(-7.0,.6),(-7.25,-.12),(-6.95,-.12)],body)
    o=mesh('stab',[(-5.6,-1.15,.62),(-5.05,-1.15,.62),(-5.05,1.15,.62),(-5.6,1.15,.62)],[(0,1,2,3)],body);o.parent=root
    def rod(a,b_,r_):
        d=V(b_)-V(a);bpy.ops.mesh.primitive_cylinder_add(radius=r_,depth=d.length,vertices=14,location=(V(a)+V(b_))/2);o=bpy.context.object;o.rotation_euler=d.to_track_quat('Z','Y').to_euler();o.data.materials.append(st);o.parent=root
    for s in(-1,1):
        rod((2.0,s*1.15,-1.28),(-1.7,s*1.15,-1.28),.055);rod((2.0,s*1.15,-1.28),(2.45,s*1.15,-1.08),.05)
        for xx in(1.05,-.95): rod((xx,s*.6,-.5),(xx,s*1.15,-1.28),.045)
    rod((.1,0,1.3),(.1,0,1.85),.09)
    root.location=(ox,D,oz);root.scale=(.62,)*3;root.rotation_euler=(math.radians(0),math.radians(5),math.radians(-16))
    for loc,e,col in(((ox-5,D+9,oz-4),1500,(1,.42,.12)),((ox+4,D-9,oz+7),420,(.35,.62,1)),((ox+7,D-4,oz-3),260,(1,.55,.25))):
        L=bpy.data.lights.new('a','AREA');L.size=5;L.energy=e;L.color=col;o=link(bpy.data.objects.new('a',L));o.location=loc;o.rotation_euler=(root.location-V(loc)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False
r=sc.render;r.engine='CYCLES';cy_=sc.cycles;cy_.samples=SPP;cy_.use_adaptive_sampling=False;cy_.use_denoising=True;cy_.denoiser='OPENIMAGEDENOISE';cy_.max_bounces=6;cy_.sample_clamp_indirect=6;cy_.caustics_reflective=False;cy_.caustics_refractive=False
r.resolution_x=1920;r.resolution_y=642;r.resolution_percentage=PCT;r.film_transparent=True;r.image_settings.file_format='OPEN_EXR';r.image_settings.color_mode='RGBA';r.image_settings.color_depth='16'

if len(sys.argv)>4: r.use_border=True;r.use_crop_to_border=False;r.border_min_x=1225/1920;r.border_max_x=1;r.border_min_y=0;r.border_max_y=1-255/642;mode='car'
r.filepath=os.path.abspath(f'out_{mode}.exr');bpy.ops.render.render(write_still=True)
