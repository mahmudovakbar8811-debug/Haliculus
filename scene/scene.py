import bpy,sys,math,random
from mathutils import Vector
who,mode,pct,spp=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4])
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene;C=bpy.context.collection
mats={}
def mat(h,emit=0,rough=.75):
    k=(h,emit)
    if k in mats:return mats[k]
    c=[(int(h[i:i+2],16)/255)**2.2 for i in(0,2,4)]+[1]
    m=bpy.data.materials.new(h);m.use_nodes=True
    b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value=c;b.inputs['Roughness'].default_value=rough
    if emit:b.inputs['Emission Color'].default_value=c;b.inputs['Emission Strength'].default_value=emit
    mats[k]=m;return m
char=[];env=[];root=bpy.data.objects.new('root',None);C.objects.link(root)
def blob(loc,sc,col,p=2,sub=2,jit=.03,rot=(0,0,0),emit=0,grp=char,cut=None):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=1);o=bpy.context.object
    rnd=random.Random(str(loc)+col)
    for v in o.data.vertices:
        c=v.co;n=sum(abs(a)**p for a in c)**(1/p);f=(1+rnd.uniform(-jit,jit))/n
        v.co=Vector([c[i]*f*sc[i] for i in range(3)])
        if cut:v.co=Vector(cut(v.co))
    o.location=loc;o.rotation_euler=rot;o.data.materials.append(mat(col,emit))
    if grp is char:o.parent=root
    grp.append(o);return o
def box(loc,sc,col,rot=(0,0,0),emit=0,grp=env):
    bpy.ops.mesh.primitive_cube_add(size=2);o=bpy.context.object;o.scale=sc;o.location=loc;o.rotation_euler=rot
    o.data.materials.append(mat(col,emit))
    if grp is char:o.parent=root
    grp.append(o);return o
def light(loc,to,e,size,col):
    l=bpy.data.lights.new('a','AREA');l.energy=e;l.size=size;l.color=col
    o=bpy.data.objects.new('a',l);C.objects.link(o);o.location=loc
    o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
parts=mode.split('_') # bg | m0_e1_a0
g=lambda k,d:next((int(p[1:]) for p in parts if p[0]==k and p[1:].isdigit()),d)
M,E_,A=g('m',0),g('e',1),g('a',0)
rnd=random.Random(5)
if who=='robot':
    B,D,L='3fc7a4','23806f','f7f2dc'
    blob((0,0,1.0),(1.12,.88,.86),B,p=4.5,sub=3,jit=.022)
    blob((0,-.80,1.05),(.86,.12,.56),'14202b',p=6,sub=3,jit=.0)
    for x in(-.40,.40):
        blob((x,-.94,1.16),(.12,.04,.19 if E_ else .025),L,p=5,sub=2,jit=0,emit=2.2)
    mw,mh=[(.17,.022),(.15,.065),(.17,.125)][M]
    blob((0,-.94,.76),(mw,.04,mh),'ff9d6b',p=4,sub=2,jit=0,emit=1.8)
    for x in(-.62,.62):blob((x,-.05,.12),(.28,.36,.22),D,p=3)
    blob((-1.22,-.1,.8),(.17,.2,.34),D,p=3,rot=(0,.35,0))
    if A:blob((1.34,-.15,1.42),(.17,.2,.38),D,p=3,rot=(0,.6,0));blob((1.56,-.2,1.80),(.19,.19,.19),B)
    else:blob((1.22,-.1,.8),(.17,.2,.34),D,p=3,rot=(0,-.35,0))
    blob((.0,0,2.05),(.045,.045,.28),D,jit=0);blob((0,0,2.40),(.15,.15,.15),'ffb547',sub=1,emit=2)
    root.rotation_euler=(0,0,math.radians(-22));root.location=(.18,0,0)
    # desk + props
    box((0,.6,-.2),(5,1.9,.1),'b97a4d');box((0,-1.27,-.42),(5,.05,.32),'8f5836');box((0,-1.1,-1.9),(5,.05,1.3),'5e3a2c')
    box((-1.75,1.5,1.25),(1.15,.06,.8),'1a2230',rot=(0,0,.3));box((-1.74,1.43,1.25),(1.07,.02,.72),'2c5f86',rot=(0,0,.3),emit=.5)
    box((-1.75,1.55,.2),(.1,.08,.4),'1a2230')
    blob((1.62,.9,.18),(.26,.26,.28),'e8694a',p=4,grp=env)
    for i in range(7):blob((1.62+.2*math.cos(i*.9),.9+.2*math.sin(i*.9),.68+.07*(i%3)),(.09,.09,.32),'4c9a5b',rot=(.5*math.sin(i*.9),-.5*math.cos(i*.9),0),grp=env,sub=1)
    box((-1.15,-.55,-.08),(.5,.33,.03),'ffd98a',rot=(0,0,.2));wall='2b3560'
else:
    SK,H,Y='f0b592','3a2440','f2b134'
    blob((0,0,1.15),(.80,.76,.92),SK,p=2.7,sub=3,jit=.015)
    blob((0,.20,1.42),(.97,.86,.88),H,p=2.8,jit=.03)
    blob((0,.36,.80),(.98,.66,.90),H,p=3.2,jit=.03)
    for x,r in((-.40,.30),(.12,.12),(.52,-.32)):blob((x,-.60,1.80),(.36,.20,.20),H,p=2.5,rot=(0,r,0))
    for x in(-.31,.31):
        blob((x,-.735,1.20),(.075,.05,.125 if E_ else .016),'1d1622',jit=0)
        blob((x,-.74,1.45+(.05 if A else 0)),(.14,.04,.026),H,p=4,jit=0,rot=(0,(-.18 if x<0 else .18)*(1 if A else .3),0))
        blob((x*1.6,-.63,.93),(.11,.05,.07),'e8876f',jit=0)
    blob((0,-.83,1.02),(.075,.09,.085),'e09a78',sub=1)
    mw,mh=[(.13,.018),(.11,.055),(.13,.105)][M];blob((0,-.735,.70),(mw,.05,mh),'7a2733',p=3,jit=0)
    blob((0,.05,.22),(.30,.28,.40),SK,p=3)
    blob((0,.08,-1.75),(1.12,.70,1.88),Y,p=3.4,sub=3,jit=.02);blob((-1.12,.05,-1.5),(.36,.42,1.35),'d9932a',p=2.6,rot=(0,.10,0));blob((1.12,.05,-1.5),(.36,.42,1.35),'d9932a',p=2.6,rot=(0,-.10,0));blob((0,.10,.03),(.68,.58,.22),'d9932a',p=2.6)
    for x in(-.2,.2):blob((x,-.66,-.35),(.035,.035,.30),"fff4d6",jit=0)
    root.rotation_euler=(0,0,math.radians(20));root.location=(-.1,0,0)
    box((1.75,2.6,-.2),(.9,.35,.06),'8f5836')
    for i,c in enumerate(['e8694a','3fc7a4','ffd98a','6a7de0','f7f2dc']):box((1.2+i*.2,2.6,.25+.03*(i%2)),(.08,.25,.38+.03*(i%2)),c)
    blob((-1.7,2.4,1.9),(.42,.42,.34),'ffd98a',p=3,sub=2,emit=2.5,grp=env);box((-1.7,2.4,.2),(.04,.04,1.6),'1a2230');wall='4a2f5e'
box((0,4.2,2),(7,.1,5),wall)
for i in range(16):box((-4.5+i*.6,4.05,2),(.10,.06,5),'39457a' if who=='robot' else '5d3c74')
if who=='robot':
    box((1.3,4.0,3.0),(1.35,.08,1.3),'0e1530')
    for i in range(26):blob((rnd.uniform(.1,2.5),3.8,rnd.uniform(1.9,4.1)),(.05,.02,.05),rnd.choice(['ffc46b','ff8f5a','8fb4ff']),jit=0,emit=rnd.uniform(3,9),grp=env)
    box((1.3,3.85,3.0),(.05,.05,1.3),'c9b79a')
box((0,0,-3),(8,8,.1),'2a2444')
light((-3.5,-4.5,5),(0,0,1),420,2.2,(1,.88,.74));light((3.6,1.8,3.2),(0,0,1),330,1.4,(.55,.6,1));light((2.5,-6,1),(0,0,1),70,3,(1,.7,.8));light((0,1,5.5),(0,3.5,2),160,3,(.8,.7,1))
w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True
b=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND');b.inputs[0].default_value=(.16,.17,.32,1);b.inputs[1].default_value=.7
if mode=='wire':
    for o in list(char)+env:
        o.data.materials.clear();o.data.materials.append(mat('8a8f99'))
    for o in char:
        d=o.copy();d.data=o.data.copy();C.objects.link(d);d.data.materials.clear();d.data.materials.append(mat('ff9a3d',1.2))
        k=d.modifiers.new('w','WIREFRAME');k.thickness=.022
cam=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',cam);C.objects.link(co);S.camera=co
co.location=(0,-9 if who=='robot' else -8.2,2.1);tgt=Vector((0,0,1.12 if who=='robot' else .85))
co.rotation_euler=(tgt-co.location).to_track_quat('-Z','Y').to_euler()
cam.sensor_fit='VERTICAL';cam.sensor_height=36;cam.lens=50
cam.dof.use_dof=True;cam.dof.focus_distance=8.4;cam.dof.aperture_fstop=.35 if mode=='bg' else 4
R=S.render;R.engine='CYCLES';S.cycles.samples=spp;S.cycles.use_denoising=True;S.cycles.max_bounces=4
R.resolution_x,R.resolution_y=1080,1920;R.resolution_percentage=pct;R.threads_mode='FIXED';R.threads=int(sys.argv[5])
S.view_settings.view_transform='Standard'
R.image_settings.file_format='PNG'
if mode=='bg':
    for o in char:o.visible_camera=False
elif mode not in('all','wire'):
    for o in env:o.visible_camera=False
    R.film_transparent=True;R.image_settings.color_mode='RGBA'
R.filepath=f'{sys.argv[6]}/{who}_{mode}.png';bpy.ops.render.render(write_still=True)
