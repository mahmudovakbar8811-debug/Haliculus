# Аниме-героиня из VRM-модели (CC0). Выполняется внутри scene.py. Файл модели: переменная GIRL.
import os,tempfile,shutil,addon_utils,json,struct
from mathutils import Quaternion
GP=os.environ.get('GIRL') or os.path.join(os.path.dirname(os.path.abspath(__file__)),'vrm','girl.vrm')
addon_utils.enable('io_scene_gltf2');_b=open(GP,'rb').read();VJ=json.loads(_b[20:20+struct.unpack('<I',_b[12:16])[0]]);VX=VJ['extensions']['VRM'];VC={p['name']:p for p in VX['materialProperties']};tmp=tempfile.mkdtemp();shutil.copy(GP,tmp+'/g.glb');old=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=tmp+'/g.glb');new=[o for o in bpy.data.objects if o not in old]
arm=next(o for o in new if o.type=='ARMATURE');MS=[o for o in new if o.type=='MESH' and any(m.type=='ARMATURE' for m in o.modifiers)]
for o in new:
    if o.type=='MESH' and o not in MS:bpy.data.objects.remove(o)
pb=arm.pose.bones;fb=lambda *k:next(b for b in pb if all(x.lower() in b.name.lower() for x in k))
def turn(b,ax,deg): # поворот кости вокруг мировой оси
    bpy.context.view_layer.update();m=arm.matrix_world@b.matrix;q=Quaternion(ax,rad(deg));p=m.to_translation();from mathutils import Matrix
    b.matrix=arm.matrix_world.inverted()@(Matrix.Translation(p)@q.to_matrix().to_4x4()@Matrix.Translation(-p)@m);bpy.context.view_layer.update()
L_,R_=fb('_L_','UpperArm'),fb('_R_','UpperArm');W_=lambda b:arm.matrix_world@b.head
sx=1 if W_(L_).x>0 else -1
turn(L_,(0,1,0),sx*70);turn(R_,(0,1,0),-sx*70);turn(fb('_L_','LowerArm'),(1,0,0),14);turn(fb('_R_','LowerArm'),(1,0,0),14)
turn(fb('Head'),(1,0,0),5);turn(fb('Head'),(0,1,0),-3)
# мимика
KEY={g['presetName']:g['binds'] for g in VX['blendShapeMaster']['blendShapeGroups']}
mix_={'fun':.65} if M==0 else ({'a':.36,'fun':.45} if M==1 else {'a':.78,'fun':.40})
if not E:mix_['blink']=1.
for o in MS:
    if o.data.shape_keys:
        for k in o.data.shape_keys.key_blocks:k.value=0
        for n,v in mix_.items():
            for q in KEY[n]:o.data.shape_keys.key_blocks[f"target_{q['index']}"].value=min(1,o.data.shape_keys.key_blocks[f"target_{q['index']}"].value+v*q['weight']/100)
# материалы: мягкая аниме-светотень
for m in {s.material for o in MS for s in o.material_slots if s.material}:
    N=m.node_tree.nodes;K=m.node_tree.links;ti=[n for n in N if n.type=='TEX_IMAGE' and n.image];bs=next((n for n in N if n.type=='BSDF_PRINCIPLED'),None);t=None
    if bs and bs.inputs['Base Color'].is_linked:
        n=bs.inputs['Base Color'].links[0].from_node
        while n and n.type!='TEX_IMAGE':n=next((l.from_node for i in n.inputs for l in i.links),None)
        t=n
    t=t or next((n for n in ti if 'normal' not in n.image.name.lower()),None)
    out=next(n for n in N if n.type=='OUTPUT_MATERIAL');nm=m.name.lower();flat=any(x in nm for x in('eye','brow','lash','iris','mouth','line'));print('MAT',m.name,t and t.image.name,t and tuple(t.image.size))
    d=N.new('ShaderNodeBsdfPrincipled');d.inputs['Roughness'].default_value=.38 if 'hair' in nm else .7;d.inputs['Specular IOR Level'].default_value=.45 if 'hair' in nm else .15
    if t:
        t.interpolation='Cubic';co_=t.outputs[0];vc=next((p for n_,p in VC.items() if n_==m.name or n_.split(' (')[0]==m.name),None);tint=(vc or {}).get('vectorProperties',{}).get('_Color',[1,1,1,1])
        if min(tint[:3])<.99:
            mu=N.new('ShaderNodeVectorMath');mu.operation='MULTIPLY';K.new(co_,mu.inputs[0]);mu.inputs[1].default_value=[x**2.2 for x in tint[:3]];co_=mu.outputs[0]
        K.new(co_,d.inputs['Base Color']);K.new(co_,d.inputs['Emission Color'])
    d.inputs['Emission Strength'].default_value=.62 if flat else (.16 if 'hair' in nm else .24)
    if 'skin' in nm or 'face' in nm or 'body' in nm:d.inputs['Subsurface Weight'].default_value=.12;d.inputs['Subsurface Scale'].default_value=.05;d.inputs['Subsurface Radius'].default_value=(1,.4,.3)
    if t:
        tr=N.new('ShaderNodeBsdfTransparent');mx=N.new('ShaderNodeMixShader');K.new(t.outputs[1],mx.inputs[0]);K.new(tr.outputs[0],mx.inputs[1]);K.new(d.outputs[0],mx.inputs[2]);K.new(mx.outputs[0],out.inputs[0])
    else:K.new(d.outputs[0],out.inputs[0])
# тонкий контур, как в аниме
ol=bpy.data.materials.new('outline');ol.use_nodes=True;N=ol.node_tree.nodes;K=ol.node_tree.links;b=next(n for n in N if n.type=='BSDF_PRINCIPLED');N.remove(b);em=N.new('ShaderNodeEmission');em.inputs[0].default_value=rgb('2a1626');em.inputs[1].default_value=.6;tr=N.new('ShaderNodeBsdfTransparent');mx=N.new('ShaderNodeMixShader');ge=N.new('ShaderNodeNewGeometry');lp=N.new('ShaderNodeLightPath')
sb=N.new('ShaderNodeMath');sb.operation='SUBTRACT';sb.inputs[0].default_value=1;K.new(ge.outputs['Backfacing'],sb.inputs[1]);an=N.new('ShaderNodeMath');an.operation='MULTIPLY';K.new(sb.outputs[0],an.inputs[0]);K.new(lp.outputs['Is Camera Ray'],an.inputs[1]);K.new(an.outputs[0],mx.inputs[0]);K.new(tr.outputs[0],mx.inputs[1]);K.new(em.outputs[0],mx.inputs[2]);K.new(mx.outputs[0],next(n for n in N if n.type=='OUTPUT_MATERIAL').inputs[0])
S_=float(os.environ.get('GS','6.6'))
for o in MS:
    for f in o.data.polygons:f.use_smooth=True
    if 'face' not in o.name.lower():
        n=len(o.data.materials)
        for _ in range(n):o.data.materials.append(ol)
        k=o.modifiers.new('ol','SOLIDIFY');k.thickness=-.0016;k.offset=-1;k.use_flip_normals=True;k.material_offset=n;k.use_rim=False
    char.append(o)
hz=W_(fb('Head')).copy();hold=bpy.data.objects.new('hold',None);C.objects.link(hold);hold.parent=root;arm.parent=hold;hold.scale=(S_,)*3;hold.location=(-hz.x*S_,-hz.y*S_,.27-hz.z*S_)
root.rotation_euler=(0,0,rad(float(os.environ.get('GR','192'))));root.location=(-.05,0,0)

# ---- кошачьи ушки
FUR=mat('f6eccb',rough=.6,emit=.12);INN=mat('f7a9b8',rough=.6,emit=.18);FL=mat('fffaf0',rough=.7,emit=.2)
def ear(x):
    def surf(w,h,bul,dy,m,name,line):
        vs=[];fs=[];nu,nv=18,16
        for j in range(nv+1):
            v=j/nv;wd=w*(1-v)**.80*(1+.22*math.sin(v*math.pi))
            for i in range(nu+1):
                u=i/nu*2-1;vs.append((u*wd+x*.10*v*v,dy+bul*(1-u*u)*(1-v)**.6-.03*v,h*v-.05*(1-v)*(1-u*u)))
        for j in range(nv):
            for i in range(nu):a=j*(nu+1)+i;fs.append((a,a+1,a+nu+2,a+nu+1))
        e=bpy.data.meshes.new(name);e.from_pydata(vs,[],fs);o=bpy.data.objects.new(name,e);C.objects.link(o);reg(o,m,char);k=o.modifiers.new('s','SOLIDIFY');k.thickness=.035;k.offset=0;k=o.modifiers.new('b','SUBSURF');k.levels=k.render_levels=2
        if line:o.data.materials.append(ol);k=o.modifiers.new('ol','SOLIDIFY');k.thickness=-.010;k.offset=-1;k.use_flip_normals=True;k.material_offset=1;k.use_rim=False
        return o
    g_=bpy.data.objects.new('ear',None);C.objects.link(g_);g_.parent=root;g_.location=(-x*.50,-.02,1.58);g_.rotation_euler=(rad(-6),-x*rad(20),-x*rad(14))
    parts_=[surf(.29,.60,-.13,0,FUR,'eo',True),surf(.205,.45,-.05,.055,INN,'ei',False)]
    R=random.Random(3)
    for i in range(16):
        b=(i/15*2-1)*.17;P_=[(b,.07,-.02),(b*.85+R.uniform(-.02,.02),.11,.10),(b*.45+R.uniform(-.03,.03),.11,.17+R.uniform(0,.10)*(1-abs(b)*3))];parts_.append(cur(P_,.017,FL,radii=[1,.9,.1]))
    for o in parts_:o.parent=g_
ear(1);ear(-1)

# ---- длинные волосы: пряди до пояса, кремовые с розовыми концами
hm=bpy.data.materials.new('longhair');hm.use_nodes=True;N=hm.node_tree.nodes;K=hm.node_tree.links;b=next(n for n in N if n.type=='BSDF_PRINCIPLED');ge=N.new('ShaderNodeNewGeometry');sp_=N.new('ShaderNodeSeparateXYZ');K.new(ge.outputs['Position'],sp_.inputs[0]);mr=N.new('ShaderNodeMapRange');mr.inputs['From Min'].default_value=-1.9;mr.inputs['From Max'].default_value=.75;K.new(sp_.outputs[2],mr.inputs['Value']);rp=N.new('ShaderNodeValToRGB');e=rp.color_ramp.elements
e[0].position=0;e[0].color=rgb('f08fb4');e[1].position=1;e[1].color=rgb('f3dcc6');x_=e.new(.55);x_.color=rgb('f2b3c4');K.new(mr.outputs[0],rp.inputs[0]);K.new(rp.outputs[0],b.inputs['Base Color']);K.new(rp.outputs[0],b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=.16;b.inputs['Roughness'].default_value=.36
bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();R=random.Random(21);HL=[]
def front(x,z,y0,k):
    ok,p,*_=S.ray_cast(dg,Vector((x,-5,z)),Vector((0,1,0)),distance=5+y0);return (p.y if ok else y0)-k
def lock(pts,w,flat=.45):
    o=cur(pts,w,hm,grp=HL,radii=[.35,.85,1.1,1.2,1.15,1.05,.85,.5,.06]);bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o;bpy.ops.object.convert(target='MESH');o=bpy.context.object
    for f in o.data.polygons:f.use_smooth=True
    o.data.materials.append(ol);q=o.modifiers.new('ol','SOLIDIFY');q.thickness=-.009;q.offset=-1;q.use_flip_normals=True;q.material_offset=1;q.use_rim=False;char.append(o)
cx=root.location.x
for sd in(-1,1):
    for i in range(7):                                   # спереди, поверх плеч
        x0=cx+sd*(.36+.030*i);x1=cx+sd*(.50+.075*i)+R.uniform(-.03,.03);zb=-1.55-R.uniform(0,.55)+.04*i;ph=R.uniform(0,6);pts=[]
        for t in(0,.12,.25,.38,.52,.66,.80,.92,1):
            z=1.0+(zb-1.0)*t;x=x0+(x1-x0)*min(1,max(0,t-.1)*2.2)+.045*math.sin(ph+t*7)*t;y=front(x,z,.15,.05+.012*(i%3)) if t>.25 else (.05 if t<.1 else -.02 if t<.2 else -.14);pts.append((x,min(y,.1),z))
        for j in range(2,8):pts[j]=(pts[j][0],(pts[j-1][1]+pts[j][1]*2+pts[j+1][1])/4,pts[j][2])
        lock(pts,.062)
for i in range(30):                                      # сзади, веером
    u=i/29*2-1;zb=-2.0-R.uniform(0,.5);ph=R.uniform(0,6);lock([(cx+u*(.62+.75*t**.8)+.05*math.sin(ph+t*6)*t,.34+.18*(1-u*u)+.10*t,.75+(zb-.75)*t) for t in(0,.12,.25,.38,.52,.66,.80,.92,1)],.085)
