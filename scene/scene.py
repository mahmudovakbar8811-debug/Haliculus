"""Детальные персонажи и комнаты. python scene.py robot|human all|bg|wire|m0_e1_a0 ПРОЦЕНТ СЭМПЛЫ ПОТОКИ ПАПКА"""
import bpy,sys,math,random,os
os_env_girl='anime.py'
from mathutils import Vector
who,mode,pct,spp=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4])
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene;C=bpy.context.collection;rad=math.radians
char=[];env=[];root=bpy.data.objects.new('root',None);C.objects.link(root);mats={}
rgb=lambda h:[(int(h[i:i+2],16)/255)**2.2 for i in(0,2,4)]+[1]
def mat(h,emit=0,rough=.5,metal=0,coat=0,sss=0,bump=0,bs=60,wood=False,blush=None):
    key=str((h,emit,rough,metal,coat,sss,bump,bs,wood,blush))
    if key in mats:return mats[key]
    m=bpy.data.materials.new('m');m.use_nodes=True;N=m.node_tree.nodes;L=m.node_tree.links;b=next(n for n in N if n.type=='BSDF_PRINCIPLED');I=b.inputs;c=rgb(h)
    I['Base Color'].default_value=c;I['Roughness'].default_value=rough;I['Metallic'].default_value=metal;I['Coat Weight'].default_value=coat;I['Coat Roughness'].default_value=.12
    if sss:I['Subsurface Weight'].default_value=sss;I['Subsurface Radius'].default_value=(1,.35,.2);I['Subsurface Scale'].default_value=.08
    if emit:I['Emission Color'].default_value=c;I['Emission Strength'].default_value=emit
    if bump or wood:
        tc=N.new('ShaderNodeTexCoord');mp=N.new('ShaderNodeMapping');no=N.new('ShaderNodeTexNoise');L.new(tc.outputs['Object'],mp.inputs[0]);L.new(mp.outputs[0],no.inputs['Vector'])
        no.inputs['Scale'].default_value=bs;no.inputs['Detail'].default_value=4
        if wood:
            mp.inputs['Scale'].default_value=(.5,6,6);no.inputs['Scale'].default_value=2.6;r=N.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.35;r.color_ramp.elements[1].position=.68
            r.color_ramp.elements[0].color=[x*.55 for x in c[:3]]+[1];r.color_ramp.elements[1].color=c;L.new(no.outputs[0],r.inputs[0]);L.new(r.outputs[0],I['Base Color'])
        if bump:bu=N.new('ShaderNodeBump');bu.inputs['Strength'].default_value=bump;bu.inputs['Distance'].default_value=.02;L.new(no.outputs[0],bu.inputs['Height']);L.new(bu.outputs[0],I['Normal'])
    if blush:
        g=N.new('ShaderNodeNewGeometry') if 0 else N.new('ShaderNodeTexCoord');prev=None
        for p in blush:
            d=N.new('ShaderNodeVectorMath');d.operation='DISTANCE';d.inputs[1].default_value=p;L.new(g.outputs['Object'],d.inputs[0]);q=N.new('ShaderNodeMapRange');q.interpolation_type='SMOOTHSTEP'
            q.inputs['From Min'].default_value=.05;q.inputs['From Max'].default_value=.27;q.inputs['To Min'].default_value=.55;q.inputs['To Max'].default_value=0;L.new(d.outputs['Value'],q.inputs['Value'])
            x=N.new('ShaderNodeMix');x.data_type='RGBA';L.new(q.outputs[0],x.inputs[0]);cs=[i for i in x.inputs if i.type=='RGBA'];cs[1].default_value=rgb('e8604c')
            if prev:L.new(prev,cs[0])
            else:cs[0].default_value=c
            prev=next(o for o in x.outputs if o.type=='RGBA')
        L.new(prev,I['Base Color'])
    mats[key]=m;return m
def reg(o,m,grp,smooth=True):
    if hasattr(o.data,'materials'):o.data.materials.append(m)
    if smooth and o.type=='MESH':
        for f in o.data.polygons:f.use_smooth=True
    if grp is char:o.parent=root
    grp.append(o);return o
def blob(loc,sc,m,p=2,sub=5,rot=(0,0,0),grp=char,f=None):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=1);o=bpy.context.object
    for v in o.data.vertices:
        c=v.co;n=sum(abs(a)**p for a in c)**(1/p);q=[c[i]/n for i in range(3)]
        if f:q=f(q)
        v.co=[q[i]*sc[i] for i in range(3)]
    o.location=loc;o.rotation_euler=rot;return reg(o,m,grp)
def box(loc,sc,m,rot=(0,0,0),grp=env,bev=.02):
    bpy.ops.mesh.primitive_cube_add(size=2);o=bpy.context.object
    for v in o.data.vertices:v.co=[v.co[i]*sc[i] for i in range(3)]
    o.location=loc;o.rotation_euler=rot;k=o.modifiers.new('b','BEVEL');k.width=min(bev,min(sc)*.6);k.segments=4;return reg(o,m,grp,False)
def cyl(loc,r,h,m,rot=(0,0,0),grp=env,r2=None,bev=.015):
    bpy.ops.mesh.primitive_cone_add(vertices=64,radius1=r,radius2=r if r2 is None else r2,depth=h);o=bpy.context.object;o.location=loc;o.rotation_euler=rot
    k=o.modifiers.new('b','BEVEL');k.width=bev;k.segments=4;k.limit_method='ANGLE';reg(o,m,grp);
    for f in o.data.polygons:f.use_smooth=len(f.vertices)<5
    return o
def tor(loc,R,r,m,rot=(0,0,0),grp=env,sc=(1,1,1)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R,minor_radius=r,major_segments=96,minor_segments=24);o=bpy.context.object;o.location=loc;o.rotation_euler=rot;o.scale=sc;return reg(o,m,grp)
def cur(pts,w,m,grp=char,radii=None):
    d=bpy.data.curves.new('c','CURVE');d.dimensions='3D';d.bevel_depth=w;d.bevel_resolution=6;d.use_fill_caps=True;s=d.splines.new('NURBS');s.points.add(len(pts)-1);s.use_endpoint_u=True;s.order_u=4;s.resolution_u=10
    for i,p in enumerate(pts):s.points[i].co=(*p,1);s.points[i].radius=radii[i] if radii else 1
    o=bpy.data.objects.new('c',d);C.objects.link(o);return reg(o,m,grp)
def leaf(base,ang,ln,h,m,grp=env):
    a=Vector((math.cos(ang),math.sin(ang),0));vs=[];fs=[];n=10
    for i in range(n+1):
        t=i/n;p=Vector(base)+a*ln*t+Vector((0,0,h*math.sin(t*2.2)));w=.13*ln*2*math.sin(math.pi*min(1,t*.93+.05))**.8;s=Vector((-a.y,a.x,0))*w
        vs+=[p-s+Vector((0,0,w*.35)),p,p+s+Vector((0,0,w*.35))]
    for i in range(n):
        for j in(0,1):fs.append((i*3+j,i*3+j+1,i*3+j+4,i*3+j+3))
    e=bpy.data.meshes.new('l');e.from_pydata([tuple(v) for v in vs],[],fs);o=bpy.data.objects.new('l',e);C.objects.link(o);k=o.modifiers.new('s','SOLIDIFY');k.thickness=.012;k=o.modifiers.new('u','SUBSURF');k.levels=k.render_levels=2;return reg(o,m,grp)
def plant(x,y,z,s,seed,pot):
    R=random.Random(seed);cyl((x,y,z+.2*s),.2*s,.4*s,mat(pot,rough=.35,coat=.4),r2=.27*s);tor((x,y,z+.4*s),.265*s,.025*s,mat(pot,rough=.35,coat=.4));cyl((x,y,z+.385*s),.245*s,.02*s,mat('3a2618',rough=1))
    for i in range(15):leaf((x,y,z+.38*s),i*2.4+R.uniform(-.2,.2),R.uniform(.4,.72)*s,R.uniform(.35,.85)*s,mat(R.choice(['3f9a57','2f7d49','5bb56b']),rough=.4,coat=.2))
def light(loc,to,e,size,col):
    l=bpy.data.lights.new('a','AREA');l.energy=e;l.size=size;l.color=col;o=bpy.data.objects.new('a',l);C.objects.link(o);o.location=loc;o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
parts=mode.split('_');g=lambda k,d:next((int(p[1:]) for p in parts if p[0]==k and p[1:].isdigit()),d)
M,E,A=g('m',0),g('e',1),g('a',0);rnd=random.Random(5);W=lambda h,**k:mat(h,wood=True,rough=.42,**k)
if who=='robot':
    B=mat('35c9a5',rough=.28,coat=.7);D=mat('1f7f70',rough=.35,coat=.5);ME=mat('b9c4cf',rough=.22,metal=1);G=mat('0b131c',rough=.08,coat=1);RU=mat('23303a',rough=.7)
    LI=mat('eafff6',emit=3.2);MO=mat('ffa86a',emit=2.6);BL=mat('ff7f8a',emit=.9)
    blob((0,0,1.0),(1.12,.88,.86),B,p=3.6,sub=6)
    blob((0,-.72,1.04),(.95,.17,.66),D,p=4.5,sub=6);blob((0,-.80,1.04),(.87,.14,.58),G,p=5,sub=6)
    for x in(-.40,.40):
        if E:blob((x,-.925,1.15),(.125,.035,.20),LI,p=3.2);
        else:cur([(x-.12,-.945,1.13),(x,-.955,1.09),(x+.12,-.945,1.13)],.022,LI)
        blob((x*1.55,-.925,.90),(.085,.02,.045),BL,p=2.2)
    if M==0:cur([(-.15,-.945,.80),(-.08,-.955,.755),(.08,-.955,.755),(.15,-.945,.80)],.024,MO)
    else:
        h=.065 if M==1 else .12;blob((0,-.92,.76),(.155,.035,h),MO,p=2.6);blob((0,-.945,.76-h*.35),(.09,.02,h*.42),mat('ff5f5f',emit=1.2),p=2.2)
    for x in(-1,1):
        cyl((x*1.10,.02,1.08),.27,.16,D,rot=(0,rad(90),0),grp=char,bev=.04);cyl((x*1.19,.02,1.08),.17,.07,ME,rot=(0,rad(90),0),grp=char,bev=.02);cyl((x*1.23,.02,1.08),.07,.04,MO,rot=(0,rad(90),0),grp=char)
        blob((x*.50,-.06,.13),(.27,.34,.18),D,p=3);blob((x*.50,-.07,-.02),(.29,.37,.075),RU,p=4)
        for z in(.50,1.58):cyl((x*.80,-.80 if z<1 else -.79,z),.035,.03,ME,rot=(rad(90),0,0),grp=char,bev=.008)
        up=A and x==1;sh=(x*1.16,-.14,.66);el=(x*1.42,-.26,.50) if not up else (1.44,-.22,.95);ha=(x*1.34,-.44,.27) if not up else (1.52,-.30,1.42)
        blob(sh,(.13,.13,.13),ME);cur([sh,tuple((a+b)/2 for a,b in zip(sh,el)),el,tuple((a+b)/2 for a,b in zip(el,ha)),ha],.075,RU);blob(ha,(.155,.15,.155),B)
        for k in(-1,0,1):
            v=(k*.085,-.05,.15) if up else (k*.075,-.07,-.12);blob(tuple(a+b for a,b in zip(ha,v)),(.05,.05,.085),D)
    for k in range(3):cur([(.62+.0*k,-.79,.40-.0*k+.045*k),(.80,-.765,.40+.045*k)],.012,RU)
    for k,c in enumerate(('ff6b5e','ffc34d','5fe08a')):blob((-.72+.1*k,-.80,.43),(.03,.02,.03),mat(c,emit=1.8),sub=3)
    cyl((0,0,1.87),.15,.08,D,grp=char,bev=.03);cyl((0,0,2.08),.028,.42,ME,grp=char)
    for k in range(5):tor((0,0,1.95+.045*k),.055,.014,ME,grp=char)
    blob((0,0,2.36),(.135,.135,.135),mat('ffc14d',emit=2.4));tor((0,0,2.27),.07,.02,ME,grp=char)
    root.rotation_euler=(0,0,rad(-22));root.location=(.10,0,.09)
    box((0,.6,-.2),(5,1.9,.1),W('b0713f'),bev=.04);box((0,-1.1,-1.8),(5,.05,1.5),W('7a4a2b'));
    for x in(-1.2,1.3):box((x,-1.17,-.95),(1.12,.03,.42),W('8d5733'));cur([(x-.22,-1.21,-.80),(x-.2,-1.29,-.80),(x+.2,-1.29,-.80),(x+.22,-1.21,-.80)],.022,ME,grp=env)
    r=(0,0,.3);box((-1.75,1.5,1.32),(1.15,.05,.78),mat('141b26',rough=.3,coat=.5),rot=r,bev=.05);box((-1.735,1.44,1.33),(1.07,.01,.70),mat('17314a',emit=.5),rot=r)
    for i in range(9):
        w=rnd.uniform(.15,.42);ix=(.12 if i%3 else 0)-.9;q=ix+w;box((-1.735+math.cos(.3)*q+.01,1.42+math.sin(.3)*q,1.86-.13*i),(w,.006,.022),mat(rnd.choice(['56e0b8','ffb25e','8fb4ff','e8eefc']),emit=1.6),rot=r,bev=.004)
    cyl((-1.75,1.55,.2),.07,.6,ME);cyl((-1.75,1.5,-.07),.42,.04,ME,bev=.015)
    KB=mat('e9ecf2',rough=.5);box((-1.02,-.62,-.075),(.62,.23,.03),mat('2a3242',rough=.5),rot=(0,0,.16),bev=.02)
    for i in range(12):
        for j in range(4):
            a,b=-.54+i*.098,-.155+j*.103;box((-1.02+a*math.cos(.16)-b*math.sin(.16),-.62+a*math.sin(.16)+b*math.cos(.16),-.03),(.041,.043,.02),mat('ffa86a',rough=.5) if (i,j) in((0,3),(11,1)) else KB,rot=(0,0,.16),bev=.012)
    plant(1.62,.75,-.1,1.05,3,'e2674a')
    MU=mat('f4efe4',rough=.25,coat=.8);cyl((1.42,-.72,.07),.17,.33,MU,bev=.03);cyl((1.42,-.72,.215),.145,.05,mat('4a2a18',rough=.15));tor((1.60,-.72,.08),.095,.026,MU,rot=(rad(90),0,0));tor((1.42,-.72,.235),.158,.014,MU)
    wall=mat('2f3b6d',rough=.8);slat=mat('3d4b86',rough=.6)
else:
    exec(compile(open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),os_env_girl)).read(),os_env_girl,'exec'))
    W=lambda h,**k:mat(h,wood=True,rough=.42,**k)
    wall=mat('4b3266',rough=.8);slat=mat('5f4180',rough=.6)
    for z,seed in((-.2,1),(1.85,4)):
        R=random.Random(seed);box((1.85,2.7,z),(1.05,.36,.05),W('8d5733'));x=.92
        while x<2.35:
            w=R.uniform(.05,.10);h=R.uniform(.34,.52);t=R.choice([0,0,0,.08]);c=R.choice(['e8694a','35a98c','ffd07a','6a7de0','f3ecdb','c75b86','4f8fd0']);box((x+w,2.62,z+.05+h),(w,.25,h),mat(c,rough=.55),rot=(0,t,0),bev=.012);box((x+w,2.365,z+.05+h*1.45),(w*.72,.004,.03),mat('fff1c9',rough=.4),rot=(0,t,0),bev=.002);x+=2*w+.015+t*.5
    plant(2.45,2.4,-.15,.75,9,'f3ecdb')
    GL=mat('ffd79a',emit=2.6);blob((-1.72,2.4,1.95),(.42,.42,.42),GL,grp=env);cyl((-1.72,2.4,.2),.03,2.9,mat('c9a25e',rough=.25,metal=1));cyl((-1.72,2.4,1.55),.16,.08,mat('c9a25e',rough=.25,metal=1))
    for x,z,c in((-.55,3.1,'ff9d6b'),(.55,3.25,'35c9a5')):box((x,3.95,z),(.42,.03,.54),mat('f3ecdb',rough=.4));box((x,3.91,z),(.35,.01,.47),mat('2a2444',rough=.6));blob((x,3.89,z+.05),(.20,.01,.20),mat(c,rough=.5),grp=env)
box((0,4.2,2),(7,.1,5),wall)
for i in range(20):box((-4.7+i*.48,4.05,2),(.085,.06,5),slat,bev=.03)
if who=='robot':
    box((1.35,3.98,3.0),(1.45,.05,1.4),mat('0d1533',emit=.6),bev=.01);R=random.Random(8)
    for i in range(9):
        w=R.uniform(.12,.2);h=R.uniform(.5,1.25);x=.1+i*.31;box((x,3.90,1.6+h),(w,.02,h),mat(R.choice(['18214a','1d2856','141c40']),emit=.35),bev=.005)
        for a in range(3):
            for b in range(int(h/.09)):
                if R.random()<.55:box((x-w*.6+a*w*.6,3.87,1.72+b*.17),(w*.17,.005,.045),mat(R.choice(['ffc46b','ffdc9a','ff9f6a','9fc0ff']),emit=R.choice([3,5])),bev=.002)
    blob((2.15,3.89,3.95),(.17,.02,.17),mat('fff3cf',emit=3),grp=env);FR=mat('e6d9c0',rough=.4)
    for x in(-.07,1.35,2.77):box((x,3.8,3.0),(.05,.07,1.42),FR)
    for z in(1.6,3.05,4.4):box((1.35,3.8,z),(1.45,.07,.05),FR)
    P=[(-2.4+i*.45,3.6,3.55-.28*math.sin((i%4)/4*math.pi)) for i in range(6)];cur(P,.01,mat('20263f'),grp=env)
    for p in P:blob((p[0],3.57,p[2]-.06),(.055,.055,.075),mat('ffcf7a',emit=6),grp=env,sub=3)
box((0,0,-3),(8,8,.1),mat('2a2444',rough=.6))
light((-3.5,-4.5,5),(0,0,1),400,2.4,(1,.89,.77));light((3.6,1.8,3.4),(0,0,1.1),420,1.4,(.58,.64,1));light((2.6,-6,1),(0,0,1),85,3,(1,.76,.84));light((0,1,5.5),(0,3.5,2),190,3,(.84,.76,1));light((-3.2,2.4,2.2),(0,0,1.2),160,1.2,(1,.72,.45))
w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;b=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND');b.inputs[0].default_value=(.16,.17,.32,1);b.inputs[1].default_value=.75
if mode=='wire':
    wm=mat('ff9a3d',emit=1.2);gm=mat('8a8f99',rough=.7)
    for o in char+env:o.data.materials.clear();o.data.materials.append(gm)
    dg=bpy.context.evaluated_depsgraph_get()
    for o in list(char):
        if o.type!='MESH' or max(o.dimensions)<.3:continue
        bpy.context.view_layer.update();me=o.data.copy();d=bpy.data.objects.new('w',me);C.objects.link(d);d.parent=root;d.location=o.location;d.rotation_euler=o.rotation_euler;d.scale=o.scale;me.materials.clear();me.materials.append(wm);k=d.modifiers.new('d','DECIMATE');k.ratio=min(1,1400/len(me.polygons));k=d.modifiers.new('w','WIREFRAME');k.thickness=.013
cam=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',cam);C.objects.link(co);S.camera=co;co.location=(0,-9 if who=='robot' else -8.2,2.1);tgt=Vector((0,0,1.12 if who=='robot' else .85));co.rotation_euler=(tgt-co.location).to_track_quat('-Z','Y').to_euler()
cam.sensor_fit='VERTICAL';cam.sensor_height=36;cam.lens=50;cam.dof.use_dof=True;cam.dof.focus_distance=8.4 if who=='robot' else 7.6;cam.dof.aperture_fstop=.55 if mode in('bg','all') else 4
R=S.render;R.engine='CYCLES';S.cycles.samples=spp;S.cycles.use_denoising=True;S.cycles.max_bounces=5;R.use_persistent_data=True
R.resolution_x,R.resolution_y=1440,2560;R.resolution_percentage=pct;R.threads_mode='FIXED';R.threads=int(sys.argv[5]);S.view_settings.view_transform='Standard';R.image_settings.file_format='PNG'
if mode=='bg':
    for o in char:o.visible_camera=False
elif mode not in('all','wire'):
    for o in env:o.visible_camera=False
    R.film_transparent=True;R.image_settings.color_mode='RGBA'
R.filepath=f'{sys.argv[6]}/{who}_{mode}.png';bpy.ops.render.render(write_still=True)
