"""Набор для городка в Blender: материалы, герои, дома, фонари. Используется film.py"""
import bpy,sys,os,math,time,random
import numpy as np
from math import sin,cos,pi
from mathutils import Vector as V,Matrix
H=os.path.dirname(os.path.abspath(__file__));KK=os.environ.get('KAYKIT',H+'/../build/kaykit')+'/KayKit-%s/addons/%s/Assets/gltf/%s.gltf'
A=dict(a.split('=') for a in sys.argv[1:] if '=' in a);TEX=os.environ.get('TEX',H+'/../build/tex');TRK=[];random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;col=sc.collection
T0=time.time()
NIGHT='night' in A;FOG=(.022,.024,.085) if NIGHT else (.115,.085,.27);FK=float(A.get('fog',.011));FD=float(A.get('fd',13))
def lin(h):
    if not isinstance(h,str):return tuple(h)
    c=[int(h[i:i+2],16)/255 for i in(1,3,5)];return tuple(x/12.92 if x<.04045 else((x+.055)/1.055)**2.4 for x in c)
# ---------- noise-free fog: every surface is mixed towards a glowing haze by camera distance and height
def fogGroup():
    g=bpy.data.node_groups.new('Fog','ShaderNodeTree');g.interface.new_socket('S',in_out='INPUT',socket_type='NodeSocketShader');g.interface.new_socket('S',in_out='OUTPUT',socket_type='NodeSocketShader')
    n=g.nodes;l=g.links;i=n.new('NodeGroupInput');o=n.new('NodeGroupOutput');c=n.new('ShaderNodeCameraData');p=n.new('ShaderNodeLightPath');geo=n.new('ShaderNodeNewGeometry');sp=n.new('ShaderNodeSeparateXYZ');l.new(geo.outputs['Position'],sp.inputs[0])
    def m(op,a,b=None):
        q=n.new('ShaderNodeMath');q.operation=op
        for k,x in enumerate((a,b)):
            if x is None:continue
            if hasattr(x,'links'):l.new(x,q.inputs[k])
            else:q.inputs[k].default_value=x
        return q.outputs[0]
    d=m('MAXIMUM',m('SUBTRACT',c.outputs['View Distance'],FD),0);h=m('ADD',m('MULTIPLY',m('EXPONENT',m('MULTIPLY',sp.outputs[2],-.28)),1.5),.55)
    f=m('SUBTRACT',1,m('EXPONENT',m('MULTIPLY',m('MULTIPLY',d,h),-FK)));f=m('MULTIPLY',f,p.outputs['Is Camera Ray'])
    e=n.new('ShaderNodeEmission');mx=n.new('ShaderNodeMix');mx.data_type='RGBA';l.new(m('MINIMUM',m('MULTIPLY',sp.outputs[2],.09),1),mx.inputs[0]);mx.inputs[6].default_value=(.055,.045,.13,1) if NIGHT else (.36,.15,.22,1);mx.inputs[7].default_value=(*FOG,1);l.new(mx.outputs[2],e.inputs[0]);e.inputs[1].default_value=1
    x=n.new('ShaderNodeMixShader');l.new(f,x.inputs[0]);l.new(i.outputs[0],x.inputs[1]);l.new(e.outputs[0],x.inputs[2]);l.new(x.outputs[0],o.inputs[0]);return g
FG=fogGroup();MC={}
def fogOut(m,sh):
    n=m.node_tree.nodes;l=m.node_tree.links;g=n.new('ShaderNodeGroup');g.node_tree=FG;l.new(sh,g.inputs[0]);o=next(q for q in n if q.type=='OUTPUT_MATERIAL');l.new(g.outputs[0],o.inputs[0])
def mat(c='#ffffff',r=.6,img=None,key=None,emit=0,coat=0,sss=0,sheen=0,metal=0,spec=.4,bump=None,alphaimg=False,aniso=0,vcol=None):
    k=key or (c,r,img,emit,coat,sss,sheen,metal,spec,str(bump),alphaimg,aniso,str(vcol))
    if k in MC:return MC[k]
    m=bpy.data.materials.new('m');m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;b=next(q for q in n if q.type=='BSDF_PRINCIPLED');I=b.inputs
    I['Base Color'].default_value=(*lin(c),1);I['Roughness'].default_value=r;I['Coat Weight'].default_value=coat;I['Coat Roughness'].default_value=.25;I['Sheen Weight'].default_value=sheen;I['Metallic'].default_value=metal;I['Specular IOR Level'].default_value=spec;I['Anisotropic'].default_value=aniso
    if sss and 'nosss' not in A:I['Subsurface Weight'].default_value=sss;I['Subsurface Radius'].default_value=(.16,.06,.04);I['Subsurface Scale'].default_value=.6
    if emit:I['Emission Color'].default_value=(*lin(c),1);I['Emission Strength'].default_value=emit;m.cycles.emission_sampling='NONE'
    if img:
        t=n.new('ShaderNodeTexImage');t.image=bpy.data.images.load(f'{TEX}/{img}.png',check_existing=True);t.extension='EXTEND'
        if alphaimg:
            x=n.new('ShaderNodeMix');x.data_type='RGBA';l.new(t.outputs[1],x.inputs[0]);x.inputs[6].default_value=(*lin(c),1);l.new(t.outputs[0],x.inputs[7]);l.new(x.outputs[2],I['Base Color'])
        else:
            l.new(t.outputs[0],I['Base Color'])
            if emit:l.new(t.outputs[0],I['Emission Color'])
    if vcol:                                                       # gradient along V of the UV map
        u=n.new('ShaderNodeUVMap');s=n.new('ShaderNodeSeparateXYZ');l.new(u.outputs[0],s.inputs[0]);q=n.new('ShaderNodeValToRGB');l.new(s.outputs[1],q.inputs[0]);e=q.color_ramp.elements
        while len(e)<len(vcol):e.new(.5)
        for i,(p,c2) in enumerate(vcol):e[i].position=p;e[i].color=(*lin(c2),1)
        nz=n.new('ShaderNodeTexNoise');mp=n.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(26,1.2,1);l.new(u.outputs[0],mp.inputs[0]);l.new(mp.outputs[0],nz.inputs[0]);nz.inputs['Detail'].default_value=2
        x=n.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs[0].default_value=.55;l.new(q.outputs[0],x.inputs[6]);rr=n.new('ShaderNodeValToRGB');rr.color_ramp.elements[0].position=.32;rr.color_ramp.elements[1].position=.62;rr.color_ramp.elements[0].color=(.55,.42,.42,1);l.new(nz.outputs[0],rr.inputs[0]);l.new(rr.outputs[0],x.inputs[7]);l.new(x.outputs[2],I['Base Color'])
        bp=n.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.5;bp.inputs['Distance'].default_value=.03;l.new(nz.outputs[0],bp.inputs['Height']);l.new(bp.outputs[0],I['Normal'])
    if bump:                                                       # (scale,strength,distance)
        tc=n.new('ShaderNodeTexCoord');z=n.new('ShaderNodeTexNoise');z.inputs['Scale'].default_value=bump[0];l.new(tc.outputs['Object'],z.inputs[0]);bp=n.new('ShaderNodeBump');bp.inputs['Strength'].default_value=bump[1];bp.inputs['Distance'].default_value=bump[2];l.new(z.outputs[0],bp.inputs['Height']);l.new(bp.outputs[0],I['Normal'])
    fogOut(m,b.outputs[0]);MC[k]=m;return m
def brick(c1,c2,mortar,sx=1,row=.34,w=.8,key='b',rough=.8,bump=.6,offset=.5):
    k=(c1,c2,mortar,row,w,key)
    if k in MC:return MC[k]
    m=mat('#ffffff',rough,key=k);n=m.node_tree.nodes;l=m.node_tree.links;b=next(q for q in n if q.type=='BSDF_PRINCIPLED');u=n.new('ShaderNodeUVMap');t=n.new('ShaderNodeTexBrick');l.new(u.outputs[0],t.inputs[0]);t.offset=offset
    for a,v in(('Color1',c1),('Color2',c2),('Mortar',mortar)):t.inputs[a].default_value=(*lin(v),1)
    t.inputs['Scale'].default_value=sx;t.inputs['Brick Width'].default_value=w;t.inputs['Row Height'].default_value=row;t.inputs['Mortar Size'].default_value=.022;t.inputs['Mortar Smooth'].default_value=.6
    nz=n.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=2.2;l.new(u.outputs[0],nz.inputs[0]);x=n.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='SOFT_LIGHT';x.inputs[0].default_value=.8;l.new(t.outputs[0],x.inputs[6]);l.new(nz.outputs[0],x.inputs[7]);l.new(x.outputs[2],b.inputs['Base Color'])
    bp=n.new('ShaderNodeBump');bp.invert=True;bp.inputs['Strength'].default_value=bump;bp.inputs['Distance'].default_value=.05;l.new(t.outputs[1],bp.inputs['Height']);l.new(bp.outputs[0],b.inputs['Normal']);return m
# ---------- geometry helpers
def obj(name,vs,fs,uv=None,m=None,par=None,smooth=True,loc=None,rot=None,scale=None):
    me=bpy.data.meshes.new(name);me.from_pydata([tuple(map(float,v)) for v in vs],[],fs);me.update()
    if smooth:me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    if uv is not None:
        L=me.uv_layers.new(name='UVMap');vi=np.empty(len(me.loops),int);me.loops.foreach_get('vertex_index',vi);L.data.foreach_set('uv',np.asarray(uv,float)[vi].ravel())
    if m:me.materials.append(m)
    o=bpy.data.objects.new(name,me);TRK.append(o);col.objects.link(o);place(o,par,loc,rot,scale);return o
def place(o,par=None,loc=None,rot=None,scale=None):
    if par:o.parent=par
    if loc is not None:o.location=loc
    if rot is not None:o.rotation_euler=rot
    if scale is not None:o.scale=scale if hasattr(scale,'__len__') else(scale,)*3
def empty(par=None,loc=(0,0,0),rot=(0,0,0),scale=1):o=bpy.data.objects.new('e',None);TRK.append(o);col.objects.link(o);place(o,par,loc,rot,scale);return o
def cr(P,t):                                                       # Catmull-Rom through points
    P=np.asarray(P,float);n=len(P)-1;x=np.clip(np.asarray(t)*n,0,n-1e-6);i=x.astype(int);f=(x-i)[:,None];g=lambda k:P[np.clip(i+k,0,n)] if 0 else np.where(((i+k)<0)[:,None],2*P[0]-P[1],np.where(((i+k)>n)[:,None],2*P[n]-P[n-1],P[np.clip(i+k,0,n)]))
    a,b,c,d=g(-1),g(0),g(1),g(2);return .5*((2*b)+(-a+c)*f+(2*a-5*b+4*c-d)*f*f+(-a+3*b-3*c+d)*f**3)
def loft(pts,sizes,m,par=None,n=2.6,side=(1,0,0),K=36,N=44,cap=.0,wr=None,smoothSizes=True,**k):
    """smooth tube along pts; sizes [(halfwidth,halfdepth)]; superellipse section; rounded ends; one mesh, so elbows and knees bend without gaps"""
    e=np.linspace(0,1,10);t=np.unique(np.r_[np.linspace(0,1,N),(1-np.cos(e*pi/2))*.12,1-(1-np.cos(e*pi/2))*.12]);P=cr(pts,t)
    W=cr(sizes,t) if smoothSizes else np.stack([np.interp(t*(len(sizes)-1),range(len(sizes)),[s[q] for s in sizes]) for q in(0,1)],1)
    T=np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]+1e-9;L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    R=np.broadcast_to(np.asarray(side(P) if callable(side) else side,float),P.shape);S=R-(R*T).sum(1)[:,None]*T;S/=np.linalg.norm(S,axis=1)[:,None]+1e-9;F=np.cross(T,S)
    if cap:q=np.minimum(L,L[-1]-L);W=W*np.sqrt(np.clip(1-((cap-np.minimum(q,cap))/cap)**2,.0004,1))[:,None]
    a=np.linspace(0,2*pi,K+1);ex=2/n;cx=np.sign(np.cos(a))*np.abs(np.cos(a))**ex;cy=np.sign(np.sin(a))*np.abs(np.sin(a))**ex
    r=np.ones((len(t),K+1)) if wr is None else 1+wr(L[:,None],a[None,:]);X=P[:,None]+S[:,None]*(W[:,0,None]*cx*r)[...,None]+F[:,None]*(W[:,1,None]*cy*r)[...,None]
    q=K+1;f=[(i*q+j,i*q+j+1,(i+1)*q+j+1,(i+1)*q+j) for i in range(len(t)-1) for j in range(K)]+[tuple(range(K-1,-1,-1)),tuple((len(t)-1)*q+j for j in range(K))]
    uv=np.stack(np.broadcast_arrays(a[None]/(2*pi),t[:,None]),-1);return obj('loft',X.reshape(-1,3),f,uv.reshape(-1,2),m,par,**k)
def se(d,a,n):d=np.asarray(d,float);return d*((np.abs(d/np.asarray(a))**n).sum(-1)**(-1/n))[...,None]
def blob(a,m,par=None,n=2.7,U=48,Vn=32,uv=None,f=None,**k):
    th=np.linspace(0,2*pi,U+1);ph=np.linspace(-pi/2,pi/2,Vn+1);T,P=np.meshgrid(th,ph);D=np.stack([np.sin(T)*np.cos(P),-np.cos(T)*np.cos(P),np.sin(P)],-1);X=se(D,a,n)
    if f:X=f(X)
    q=U+1;fs=[(i*q+j,i*q+j+1,(i+1)*q+j+1,(i+1)*q+j) for i in range(Vn) for j in range(U)];Y=X.reshape(-1,3);return obj('blob',Y,fs,uv(Y) if uv else np.stack([T/(2*pi),P/pi+.5],-1).reshape(-1,2),m,par,**k)
def box(w,d,h,m,par=None,b=.04,seg=2,loc=(0,0,0),rot=None,uvs=1):
    v=[(x*w/2,y*d/2,z*h/2) for z in(-1,1) for y in(-1,1) for x in(-1,1)];f=[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)];o=obj('box',v,f,None,m,par,False,loc,rot);L=o.data.uv_layers.new(name='UVMap')
    for p in o.data.polygons:
        n=p.normal;i=max(range(3),key=lambda q:abs(n[q]))
        for li in p.loop_indices:
            c=o.data.vertices[o.data.loops[li].vertex_index].co;L.data[li].uv=((c.y if i==0 else c.x)*uvs+50,(c.y if i==2 else c.z)*uvs+50)
    if b:q=o.modifiers.new('b','BEVEL');q.width=min(b,min(w,d,h)*.45);q.segments=seg
    return o
def cyl(r0,r1,h,m,par=None,loc=(0,0,0),rot=None,K=20):return loft([(0,0,0),(0,0,h/2),(0,0,h)],[(r0,r0),((r0+r1)/2,)*2,(r1,r1)],m,par,n=2,K=K,N=4,loc=loc,rot=rot)
def light(kind,loc,e,c,size=.3,par=None,rot=None,spot=None):
    d=bpy.data.lights.new('l',kind);d.energy=e;d.color=lin(c)
    if kind=='AREA':d.size=size
    elif kind=='SUN':d.angle=.12
    else:d.shadow_soft_size=size
    if spot:d.spot_size=spot;d.spot_blend=.8
    o=bpy.data.objects.new('l',d);TRK.append(o);col.objects.link(o);place(o,par,loc,rot);return o
def halo(loc,r,c,s,cam):                                           # soft light bloom in the fog: a card facing the camera
    if 'nohalo' in A:return
    k=('halo',c,s)
    if k not in MC:
        m=bpy.data.materials.new('halo');m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;n.remove(next(q for q in n if q.type=='BSDF_PRINCIPLED'));u=n.new('ShaderNodeUVMap');g=n.new('ShaderNodeVectorMath');g.operation='DISTANCE';g.inputs[1].default_value=(.5,.5,0);l.new(u.outputs[0],g.inputs[0]);q=n.new('ShaderNodeValToRGB');l.new(g.outputs['Value'],q.inputs[0]);e=q.color_ramp.elements;e[0].color=(1,1,1,1);e[1].position=.5;e[1].color=(0,0,0,1);e.new(.07).color=(.34,)*3+(1,);e.new(.2).color=(.085,)*3+(1,);em=n.new('ShaderNodeEmission');em.inputs[0].default_value=(*lin(c),1);mu=n.new('ShaderNodeMath');mu.operation='MULTIPLY';mu.inputs[1].default_value=s;l.new(q.outputs[0],mu.inputs[0]);l.new(mu.outputs[0],em.inputs[1]);t=n.new('ShaderNodeBsdfTransparent');ad=n.new('ShaderNodeAddShader');l.new(em.outputs[0],ad.inputs[0]);l.new(t.outputs[0],ad.inputs[1]);l.new(ad.outputs[0],n['Material Output'].inputs[0]);m.cycles.emission_sampling='NONE';m.surface_render_method='BLENDED';MC[k]=m
    o=obj('halo',[(-r,-r,0),(r,-r,0),(r,r,0),(-r,r,0)],[(0,1,2,3)],[(0,0),(1,0),(1,1),(0,1)],MC[k],loc=loc);d=(V(cam)-V(loc));o.rotation_euler=d.to_track_quat('Z','Y').to_euler()
    for a in('visible_diffuse','visible_glossy','visible_shadow','visible_transmission'):setattr(o,a,False)
    return o
# ---------- lantern
def lantern(par,loc,s=1,e=0,glow=9):
    g=empty(par,loc,scale=s);dk=mat('#3a3148',.35,metal=.7);gl=mat('#ff9430',.4,emit=glow,key='lglass%g'%glow)
    cyl(.36,.42,.10,dk,g,(0,0,-.55));o=loft([(0,0,-.46),(0,0,-.1),(0,0,.34)],[(.24,)*2,(.31,)*2,(.30,)*2],gl,g,n=5,K=32,N=8);o.visible_shadow=False
    for i in range(4):
        a=i*pi/2+pi/4;loft([(cos(a)*.31,sin(a)*.31,-.5),(cos(a)*.39,sin(a)*.39,-.05),(cos(a)*.37,sin(a)*.37,.4)],[(.028,)*2]*3,dk,g,n=2,K=10,N=8)
    cyl(.47,.12,.26,dk,g,(0,0,.36));cyl(.50,.48,.06,dk,g,(0,0,.32));cyl(.09,.05,.12,dk,g,(0,0,.60))
    t=[(sin(a)*.13,0,.82-cos(a)*.13) for a in np.linspace(0,2*pi,17)];loft(t,[(.026,)*2]*17,dk,g,n=2,K=8,side=(0,1,0))
    if e:light('POINT',(0,0,0),e,'#ffb25e',.22,g)
    return g
# ---------- avatar (our own design, block-style proportions with soft bends)
SK='#ffd9c0'
def avatar(loc,ry=0,hair=('#e8a13a','#ffcf6a','#ffe7a6'),eyeimg='face',jk='jacket',jc='#b08afa',sk='skirt',skc='#5c38c4',sock='#fbf6ff',shoe='#6a45c8',acc='#ff8fc4',armR=None,armL=None,lamp=0,det=1,scale=1,step=.0,tilt=0,turn=0,cat=1,short=0):
    g=empty(None,loc,(0,0,ry),scale);skin=mat(SK,.5,sss=.22,coat=.12);cl=mat(jc,.85,sheen=.35,bump=(26,.16,.02));wh=mat('#fff7fb',.95,sheen=.6,bump=(38,.5,.05));hm=mat(hair[1],.34,key=('hair',)+hair,coat=.18,spec=.5,aniso=.6,vcol=[(0,hair[0]),(.35,hair[1]),(1,hair[2])]);hm2=mat(hair[0],.45,key=('hair2',)+hair,vcol=[(0,hair[0]),(1,hair[1])]);so=mat(sock,.9,sheen=.4,bump=(60,.15,.01));am=mat(acc,.45,coat=.3,sheen=.2)
    K=36 if det else 18
    fold=lambda s=1:(lambda L,a:s*(.030*np.sin(L*13+2.2*np.sin(a))+.018*np.sin(L*23+3*np.cos(a)+1)))
    def legs(step,sit=0):
        for k in(-1,1):                                                # legs, socks, shoes
            f=k*step;hip=(k*.30,0,2.05);kn=(k*.31,-.05-f*.25,1.12);an=(k*.31,.03+f*.30,.22+max(0,f)*.25);P=[hip,kn,an]
            if sit:P=[hip,(k*.40,-.62,1.98),(k*.52,-1.22,1.86)];an=P[2]
            loft(P,[(.27,.27),(.225,.235),(.20,.21)],skin,g,n=3,K=K);Q=cr(P,[.50,.75,1]);loft(Q,[(.245,.255),(.25,.26),(.225,.235)],so,g,n=3,K=K,wr=lambda L,a:.012*np.sin(L*17+2*np.sin(a)))
            c=Q[0];loft([c+[0,0,.09],c,c-[0,0,.09]],[(.275,.285)]*3,am,g,n=3,cap=.06,K=K)
            sg=empty(g,(k*.32,an[1]-.10,an[2]-.22),(max(0,f)*.5,0,k*.10)) if not sit else empty(g,(an[0],an[1]-.02,an[2]-.10),(-1.35,0,k*.25))
            blob((.30,.50,.27),mat(shoe,.4,coat=.35),sg,n=2.9,loc=(0,-.02,.25),f=lambda X:X*np.stack([np.ones(X.shape[:2]),np.ones(X.shape[:2]),np.where(X[...,1]<0,1+X[...,1]*.55,1)],-1));blob((.335,.545,.10),mat('#ffffff',.6),sg,n=4,loc=(0,-.02,.09));blob((.20,.13,.10),mat('#ffffff',.6),sg,n=2.6,loc=(0,-.43,.18))
            for j in range(3):loft([(-.13,-.19-j*.09,.47-j*.055),(0,-.22-j*.09,.505-j*.055),(.13,-.19-j*.09,.47-j*.055)],[(.022,.022)]*3,mat('#ffffff',.7),sg,n=2,K=8,N=8,side=(0,1,0),cap=.02)
    # pleated skirt with depth
    N,M=16*14,18;a=np.linspace(0,2*pi,N+1);t=np.linspace(0,1,M)[:,None];pl=np.arcsin(np.sin(a*16)*.96)/1.3;rx=.50+.64*t**.85+.075*t*pl+.05*t*np.sin(a*3+1);z=2.58-1.02*t+.035*t*np.sin(a*3)+.02*t*pl;X=np.stack([rx*np.sin(a),-rx*np.cos(a)*.88,z+0*rx],-1);q=N+1
    if short:loft([(0,0,1.95),(0,0,2.2),(0,0,2.5)],[(.56,.40),(.57,.41),(.53,.39)],mat(skc,.8,sheen=.3,bump=(40,.2,.01)),g,n=3.2,K=48,cap=.10);
    else:o=obj('skirt',X.reshape(-1,3),[(i*q+j,i*q+j+1,(i+1)*q+j+1,(i+1)*q+j) for i in range(M-1) for j in range(N)],np.stack(np.broadcast_arrays(a[None]*0+.5,1-t),-1).reshape(-1,2),mat('#ffffff',.8,img=sk,sheen=.3),g);s=o.modifiers.new('s','SOLIDIFY');s.thickness=.03
    # torso: one lofted body
    def tuv(Y):return np.stack([Y[:,0]/1.24+.5,np.clip((Y[:,2]-2.42)/1.10,.0,1)],1)
    body=loft([(0,.0,2.42),(0,0,2.75),(0,-.01,3.1),(0,0,3.38),(0,0,3.54)],[(.50,.36),(.475,.335),(.56,.375),(.60,.36),(.46,.28)],mat('#ffffff',.85,img=jk,sheen=.3,bump=(26,.16,.02)),g,n=3.2,K=64,N=50,cap=.08,wr=lambda L,a:.010*np.sin(L*16+2*np.sin(a*2)))
    vs=np.array([v.co[:] for v in body.data.vertices]);uv=tuv(vs);uv[vs[:,1]>.02]=(.04,.02);vi=[l.vertex_index for l in body.data.loops];body.data.uv_layers[0].data.foreach_set('uv',uv[vi].ravel())
    loft([(0,0,2.40),(0,0,2.52),(0,0,2.63)],[(.555,.415),(.55,.41),(.535,.40)],mat(acc,.6),g,n=3.2,K=48,cap=.05)
    cyl(.17,.17,.35,skin,g,(0,0,3.45))
    if det:                                                       # bow, collar
        for k in(-1,1):
            loft([(k*.02,-.44,3.17),(k*.17,-.50,3.22),(k*.37,-.46,3.24)],[(.055,.06),(.13,.085),(.17,.07)],am,g,n=2.3,side=(0,0,1),cap=.07,K=24,N=20);loft([(k*.03,-.43,3.12),(k*.10,-.46,2.95),(k*.17,-.43,2.76)],[(.05,.03),(.075,.03),(.09,.025)],am,g,n=3,K=16,N=14,cap=.02)
        blob((.085,.075,.095),mat('#ff5c9f',.4,coat=.4),g,n=2.4,loc=(0,-.51,3.17))
        loft([(.36*sin(a),.06+.30*-cos(a)*1.0,3.50+.05*cos(a)) for a in np.linspace(.55,2*pi-.55,15)],[(.055,.10)]*15,cl,g,n=2.4,side=(0,0,1),cap=.08)
    def arms(armR,armL,lamp=lamp):
        # arms: puffed sleeve, fluffy cuff, mitt hand
        for k,arm in((1,armR or[(.62,0,3.28),(.80,.03,2.72),(.80,-.10,2.15)]),(-1,armL or[(-.62,0,3.28),(-.80,.03,2.72),(-.80,-.10,2.15)])):
            A3=[np.array(q,float) for q in arm];sh,el,wr=A3;P=[sh+np.array([-k*.10,0,.02]),sh*.45+el*.55+np.array([k*.03,0,.02]),el,el*.45+wr*.55,wr];sd=(0,1,0)
            loft(P,[(.21,.20),(.225,.225),(.195,.20),(.215,.22),(.185,.19)],cl,g,n=2.6,side=sd,K=K,cap=.16,wr=fold(1 if det else .5));blob((.255,.25,.24),cl,g,n=2.4,loc=sh+np.array([k*.0,0,-.04]))
            d=(wr-A3[1]);d/=np.linalg.norm(d);loft([wr-d*.10,wr,wr+d*.10],[(.215,.215)]*3,wh,g,n=2.5,side=sd,cap=.09,K=K,wr=lambda L,a:.03*np.sin(a*9+L*30))
            c=wr+d*.24;q=V(d).to_track_quat('Z','Y').to_euler();hd=empty(g,c,q);blob((.155,.125,.175),skin,hd,n=2.6)
            if lamp and k==1:                                          # fist round the lantern ring
                for j in range(4):blob((.043,.10,.05),skin,hd,n=2.4,U=20,Vn=14,loc=(-.115+.076*j,-.10,.04))
            else:
                for j in range(4):x=-.111+.074*j;loft([(x,0,.06),(x*1.06,-.01,.20),(x*1.12,-.03,.33-.035*abs(j-1.4))],[(.047,.055)]*3,skin,hd,n=2.2,K=14,N=12,cap=.04)
            loft([(-k*.12,-.02,-.02),(-k*.20,-.05,.07),(-k*.23,-.07,.15)],[(.045,.05)]*3,skin,hd,n=2.2,K=14,N=12,cap=.045)
            if lamp and k==1:lantern(g,c+np.array([0,-.07,-.54]),.58,lamp,3.2)
    # head, face, hair, ears
    h=empty(g,(0,-.02,4.23),(0.03,tilt,turn));hb=empty(h);AX=np.array([.70,.60,.64]);nn=2.75
    def shape(X):z=X[...,2];k=1-.13*np.clip(-z/.64,0,1)**2;return X*np.stack([k,k,np.ones_like(k)],-1)
    def fuv(Y):u=np.stack([Y[:,0]/1.42+.5,Y[:,2]/1.42+.515],1);u[Y[:,1]>.05]=(0,0);return u
    hd0=blob(AX,mat(SK,.48,img=eyeimg,alphaimg=True,sss=.18,coat=.15),h,n=nn,U=96,Vn=64,uv=fuv,f=shape)
    for k in(-1,1):blob((.07,.10,.13),skin,h,n=2.3,loc=(k*.68,.03,-.10))
    def surf(az,el,k=1.0):az,el=math.radians(az),math.radians(el);d=np.array([sin(az)*cos(el),-cos(az)*cos(el),sin(el)]);return se(d,AX,nn)*k
    def cap(X):
        X=X*1.075;m=(X[...,1]<.12);lim=.30+.0*X[...,0];X[...,2]=np.where(m&(X[...,2]<lim),lim+(X[...,2]-lim)*.02,X[...,2]);back=~m;return X
    blob(AX,hm2,h,n=nn,U=64,Vn=48,f=cap,loc=(0,.035,.035))
    out=lambda P:np.cross(np.gradient(P,axis=0),np.stack([P[:,0],P[:,1],P[:,2]*.3],1))
    def lock(pts,w,m=hm,th=.40,tip=.12,root=.6,NN=34,h=h):loft(pts,[(w*root,w*th*.6),(w,w*th),(w*.95,w*th),(w*.62,w*th*.7),(w*tip,w*tip*.5)],m,h,n=2.1,side=out,K=20 if det else 12,N=NN if det else 18,cap=.03)
    rnd=random.Random(3);L=.75 if short else 2.35
    for layer,(cnt,m2,rr) in enumerate(((13,hm2,.90),(16,hm,1.0))):           # long back hair, two layers with waves
        for i in range(cnt):
            az=86+(274-86)*(i+.5*(layer))/(cnt-1+.5*layer);j=rnd.uniform(-1,1);r=math.radians(az);dx,dy=sin(r),-cos(r);z1=L*(.92+.10*j)
            f=lambda q,z,w=0:np.array([dx*q*1.10*rr+w*cos(r),dy*q*.92*rr+w*sin(r)*.6+.05,z]);w=.07*(1 if i%2 else -1)
            if short:lock([surf(az,74,1.08),surf(az,40,1.13),surf(az,4,1.15),surf(az,-30-6*j,1.10)],.21,m2,.42,h=hb);continue
            lock([surf(az,72,1.09*rr**.3),surf(az,38,1.12*rr**.3),surf(az,2,1.15*rr**.3),f(.80,-.62,w),f(.92,-1.10,-w*1.2),f(.90,-1.62,w*1.5),f(1.08+.08*j,-z1,-w)],.225+.03*j,m2,.42,h=hb)
    for k in(-1,1) if not short else ():                           # face-framing strands over the shoulders
        for az,l,w,m2 in((66,1.30,.17,hm),(80,1.85,.20,hm),(94,2.1,.21,hm2),(56,.62,.11,hm)):
            r=math.radians(k*az);X=np.array([sin(r)*(.80 if az<75 else .66),-cos(r)*.80-(.10 if az>75 else 0),0]);W=np.array([k*.05,0,0]);lock([surf(k*az*.5,80,1.10),surf(k*az*.9,48,1.14),surf(k*az,12,1.13),X+[k*.0,-.03,-.42]+W,X*1.02+[0,-.13,-.42-l*.38]-W,X*1.04+[0,-.10,-.42-l*.68]+W,X*.95+[-k*.02,-.09,-.42-l]],w,m2,.40,h=hb)
    for i,(az,el,w) in enumerate(((-50,-2,.17),(-34,13,.17),(-19,20,.165),(-4,17,.16),(10,22,.16),(25,18,.17),(41,8,.17),(55,-6,.15))):
        s=6 if az>0 else -6;lock([surf(az*.25,82,1.09),surf(az*.62,62,1.13),surf(az*.9,42,1.155),surf(az,(el+42)/2,1.15),surf(az+s,el,1.12)],w,hm if i%2 else hm,.40,.10,.45,26)
    lock([surf(10,84,1.08),(.06,-.06,.88),(.20,-.12,.98),(.34,-.12,.93)],.05,hm,.5)          # loose little strand on top
    if cat:
        for k in(-1,1):
            e=empty(h,(k*.40,.02,.58),(-.10,k*.30,-k*.25));pk=mat('#ff9fc0',.8,sheen=.6,sss=.1)
            loft([(0,0,-.10),(0,0,.16),(k*.02,0,.40),(k*.05,-.01,.64)],[(.30,.13),(.27,.115),(.165,.085),(.015,.015)],hm,e,n=2.3,K=36,N=30,cap=.02);loft([(0,-.075,-.02),(0,-.085,.16),(k*.018,-.065,.34),(k*.04,-.03,.50)],[(.19,.07),(.175,.06),(.10,.05),(.01,.01)],pk,e,n=2.3,K=28,N=24,cap=.02)
            for j in range(3):loft([(k*(.10-.09*j),-.12,-.06),(k*(.07-.08*j),-.17,.10),(k*(.03-.06*j),-.13,.26)],[(.05,.03),(.045,.03),(.006,.006)],mat('#fff3e6',.9,sheen=.6),e,n=2.1,K=12,N=14,cap=.02)
        loft([(0,.36,2.35),(.25,.75,2.05),(.80,.90,2.15),(1.12,.80,2.62),(.98,.72,3.05),(1.10,.72,3.32)],[(.09,)*2,(.12,)*2,(.14,)*2,(.15,)*2,(.14,)*2,(.06,)*2],hm,g,n=2,cap=.10,K=24,N=60)
        # hair clip: star
        a=np.arange(10)*pi/5;p=surf(33,38,1.32);R=[.13 if i%2==0 else .06 for i in range(10)];v=[(R[i]*sin(a[i]),0,R[i]*cos(a[i])) for i in range(10)];o=obj('star',v+[(0,-.05,0),(0,.05,0)],[(i,(i+1)%10,10) for i in range(10)]+[((i+1)%10,i,11) for i in range(10)],None,mat('#ffd75e',.3,coat=.6,emit=.25),h,False,p,(.1,.2,.55))
    return dict(g=g,h=h,hb=hb,head=hd0,legs=legs,arms=arms)
# ---------- street
def glb(kind,name,loc,rz=0,s=1):
    b=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=KK%{'h':('Halloween-Bits-1.0','kaykit_halloween_bits',name),'c':('City-Builder-Bits-1.0','kaykit_city_builder_bits',name)}[kind]);new=[o for o in bpy.data.objects if o not in b]
    e=empty(None,loc,(0,0,rz),s)
    for o in new:
        if o.parent is None:o.parent=e
        if o.type=='MESH':
            for sl in o.material_slots:
                m=sl.material
                if m and not m.get('fog'):q=next((x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'),None);m['fog']=1;q and fogOut(m,q.outputs[0])
            q=o.modifiers.new('b','BEVEL');q.width=.02/s*1.0;q.segments=2;q.limit_method='ANGLE'
    return e
def window(p,x,z,w=1.3,h=1.8,on=1,y=0):
    fr=mat('#f7ecdf',.6);box(w+.28,.20,h+.28,fr,p,.04,2,(x,y-.06,z));P=obj('pane',[(-w/2,0,-h/2),(w/2,0,-h/2),(w/2,0,h/2),(-w/2,0,h/2)],[(0,1,2,3)],[(0,0),(1,0),(1,1),(0,1)],mat('#ffffff',.3,img='window',emit=on*1.7,key='win%g'%on) if on else mat('#27365e',.08,spec=.8),p,loc=(x,y-.175,z))
    box(.07,.06,h,fr,p,.015,1,(x,y-.19,z));box(w,.06,.07,fr,p,.015,1,(x,y-.19,z+h*.12));box(w+.5,.40,.13,fr,p,.03,2,(x,y-.16,z-h/2-.16))
    for k in(-1,1):box(.42,.09,h+.2,mat('#4c6f8f' if int(x*7)%2 else '#7c4a6c',.7),p,.03,1,(x+k*(w/2+.40),y-.07,z))
FL=['#ff6f9f','#ffd35c','#ff9a56','#c98bff']
def flowers(p,x,y,z,w):
    box(w,.34,.28,mat('#8c5a3c',.8),p,.04,2,(x,y,z))
    for i in range(int(w*22)):
        q=(x+random.uniform(-w/2,w/2),y+random.uniform(-.2,.16),z+.18+random.uniform(0,.22));blob((.085,.085,.07),mat(random.choice(['#4f9a4c','#3f8348','#5fae55']+FL),.8),p,n=2,U=8,Vn=6,loc=q)
def house(x,y,w,h,side,wall,roof,shop=None,seed=0):
    g=empty(None,(x,y,0),(0,0,-side*pi/2));D=6;box(w,D,h,wall,g,.05,1,(0,D/2,h/2));box(w+.16,.25,.7,brick('#8f8794','#a39ba6','#5f5868',row=.35,w=.7),g,.04,1,(0,.0,.35))
    trim=mat('#f7ecdf',.6);[box(.32,.2,h,trim,g,.03,1,(k*(w/2-.1),-.03,h/2)) for k in(-1,1)]
    for z in([3.65] if shop else [])+[h-.05]:box(w+.35,.42,.26,trim,g,.05,2,(0,-.08,z))
    # gable facing the street with scalloped tiles
    rh=w*.52;v=[(-w/2,0,h),(w/2,0,h),(0,0,h+rh),(-w/2,D,h),(w/2,D,h),(0,D,h+rh)];o=obj('gable',v,[(0,1,2),(3,5,4)],[(a+50,c+50) for a,b,c in v],wall,g,False)
    a=math.atan2(rh,w/2);Ln=math.hypot(w/2,rh)+.55
    for k in(-1,1):
        r=empty(g,(0,-.55,h+rh+.10),(0,k*a,0));box(Ln,D+1.0,.12,mat('#4a3140',.8),r,.02,1,(k*Ln/2,D/2+.5,-.06));vs=[];fs=[];n1,n2=int(Ln/.42),int((D+1)/.46)
        for i in range(n1):
            for j in range(n2):
                yy=(j+(.5 if i%2 else 0))*.46;xx=i*.42;b=len(vs);dz=random.uniform(0,.03);vs+=[(k*xx,yy,.02+dz),(k*xx,yy+.43,.02+dz),(k*(xx+.40),yy+.43,.10+dz),(k*(xx+.50),yy+.215,.115+dz),(k*(xx+.40),yy,.10+dz),(k*(xx+.40),yy+.43,.02),(k*(xx+.50),yy+.215,.03),(k*(xx+.40),yy,.02)];fs+=[(b,b+1,b+2,b+3,b+4) if k<0 else (b+4,b+3,b+2,b+1,b),(b+2,b+5,b+6,b+3),(b+3,b+6,b+7,b+4),(b,b+4,b+7)]
        obj('tiles',vs,fs,None,mat(roof,.6,bump=(3,.3,.05)),r,False);box(Ln+.05,.16,.34,trim,r,.03,1,(k*Ln/2,.02,-.10))
    box(.9,.9,2.2,brick('#9b5648','#b06a55','#d8c7b8',row=.2,w=.45,key='ch'),g,.03,1,(w*.25,2.6,h+rh*.75))
    window(g,0,h+rh*.32,1.0,1.3,1)
    n=max(2,int(w/2.7))
    for f in range(1,int((h)/3.1)):
        for i in range(n):
            X=(i-(n-1)/2)*(w/n);z=f*3.1+2.05;window(g,X,z,1.15,1.65,1 if random.random()<(.10 if NIGHT else .72) else 0);flowers(g,X,-.42,z-1.10,1.5) if f==1 else 0
    if shop:
        box(1.35,.2,2.7,mat('#6d3b4d',.5,coat=.3),g,.05,2,(w*.30,-.05,1.35));box(.9,.08,1.1,mat('#ffcf80',.3,emit=2.2),g,.02,1,(w*.30,-.15,1.9));W=w*.52;X=-w*.16;box(W+.3,.24,2.3,trim,g,.05,2,(X,-.05,1.75));obj('pane',[(-W/2,0,-1),(W/2,0,-1),(W/2,0,1),(-W/2,0,1)],[(0,1,2,3)],[(0,0),(1,0),(1,1),(0,1)],mat('#ffffff',.3,img='window',emit=2.0,key='shop'),g,loc=(X,-.19,1.75))
        for q in(-1,1):box(.08,.08,2,trim,g,.01,1,(X+q*W/6,-.2,1.75))
        s=11
        for i in range(s):
            xx=(i-(s-1)/2)*(w*.94/s);c=mat(shop if i%2 else '#fff6ec',.8,sheen=.2);ww=w*.94/s;v=[];
            for t in np.linspace(0,1,8):v+=[(xx-ww/2,-.05-1.35*t,3.45-.62*t-.18*sin(t*pi)*-1),(xx+ww/2,-.05-1.35*t,3.45-.62*t+.18*sin(t*pi))]
            for t in np.linspace(0,pi,7):v+=[]
            b=len(v);v+=[(xx-ww/2,-1.40,2.62),(xx-ww/4,-1.40,2.54),(xx+ww/4,-1.40,2.54),(xx+ww/2,-1.40,2.62)];obj('aw',v,[(2*q,2*q+1,2*q+3,2*q+2) for q in range(7)]+[(14,15,b+3,b+2,b+1,b)],None,c,g,False)
        flowers(g,X,-.55,.45,W);light('AREA',(X,-1.2,2.4),42,'#ffb566',2.0,g,(-1.0,0,0))
    else:
        box(1.35,.2,2.7,mat('#40607c',.5,coat=.3),g,.05,2,(0,-.05,1.5));box(2.0,1.1,.3,mat('#b8b0ba',.8),g,.05,2,(0,-.5,.15));[window(g,k*w*.32,1.9,1.15,1.7,1) for k in(-1,1)];light('POINT',(0,-1.0,3.2),30,'#ffb566',.2,g)
LEAF=None
def tree(x,y,s=1,c='#4d8f58',bulbs=1):
    global LEAF
    if LEAF is None:
        LEAF={}
    if c not in LEAF:
        r=np.random.default_rng(5);vs=[];fs=[];C=[((0,0,4.6),1.55),((1.0,.1,3.9),1.1),((-1.05,-.1,4.0),1.15),((.1,-.8,3.8),1.0),((.2,.8,4.1),1.1),((-.2,0,5.6),1.0)]
        for (p,R) in C:
            for _ in range(int(900*R*R)):
                d=r.normal(size=3);d/=np.linalg.norm(d);q=np.array(p)+d*R*r.uniform(.78,1.04);u=np.cross(d+r.normal(size=3)*.45,[.3,.2,1]);u/=np.linalg.norm(u);w=np.cross(u,d+r.normal(size=3)*.4);w/=np.linalg.norm(w);z=r.uniform(.11,.19);b=len(vs);vs+=[q-w*z,q+u*z*.55,q+w*z*1.2,q-u*z*.55];fs.append((b,b+1,b+2,b+3))
        o=obj('leaf',vs,fs,None,mat(c,.7,sss=0),smooth=False);[blob((R*.80,)*3,mat('#274a35',.9),o,n=2,U=20,Vn=12,loc=p) for p,R in C];LEAF[c]=o;k=o
        k.location=(x,y,0);k.scale=(s,)*3
    else:
        for src in[LEAF[c]]+list(LEAF[c].children):
            q=src.copy();col.objects.link(q)
            if src is LEAF[c]:q.location=(x,y,0);q.scale=(s,)*3;q.rotation_euler=(0,0,x+y);par=q
            else:q.parent=par
    loft([(x,y,0),(x+.05,y,1.6*s),(x,y,3.6*s)],[(.34*s,)*2,(.20*s,)*2,(.16*s,)*2],mat('#6d4a3a',.9,bump=(6,.8,.1)),None,n=2,K=14,N=12);cyl(.75*s,.80*s,.45,brick('#8f8794','#a39ba6','#5f5868',row=.2,w=.4),None,(x,y,.1),K=28)
def post(x,y,side,cam,e=420):
    dk=mat('#3a3148',.35,metal=.7);cyl(.30,.24,.5,dk,None,(x,y,.15));cyl(.10,.07,5.6,dk,None,(x,y,.5));blob((.13,.13,.13),dk,None,n=2,loc=(x,y,6.15));loft([(x,y,5.4),(x-side*.35,y,5.95),(x-side*.85,y,6.05),(x-side*1.05,y,5.80)],[(.05,)*2]*4,dk,None,n=2,K=12,side=(0,1,0));lantern(None,(x-side*1.05,y,4.98),1.0,e,5);halo((x-side*1.05,y-.3,4.95),2.3,'#ff9d45',1.3,cam)
def bulbs(a,b,n,sag,cam):
    P=cr([a,((a[0]+b[0])/2,(a[1]+b[1])/2,(a[2]+b[2])/2-sag),b],np.linspace(0,1,n));loft(P[::2],[(.018,)*2]*len(P[::2]),mat('#221c30',.7),None,n=2,K=6,side=(0,1,0));C=['#ffb648','#ff6f91','#ffd98a','#7fd4ff','#ffb648','#b58cff']
    for i,p in enumerate(P[1:-1]):blob((.10,.10,.135),mat(C[i%6],.3,emit=7),None,n=2,U=14,Vn=10,loc=p-np.array([0,0,.15]));i%2==0 and halo(p-np.array([0,.1,.15]),.50,C[i%6],.9,cam)
def street(cam):
    cob=brick('#6a6684','#7f7893','#2c2840',row=.36,w=.56,key='cob',rough=.33,bump=.9)
    def pl(x0,x1,z,m):obj('pl',[(x0,-16,z),(x1,-16,z),(x1,70,z),(x0,70,z)],[(0,1,2,3)],[(x0,-16),(x1,-16),(x1,70),(x0,70)],m,smooth=False)
    pl(-2.6,2.6,0,cob);sl=brick('#a79aa6','#b9aab2','#5d5468',row=.9,w=.9,key='sl',rough=.6,bump=.6,offset=0)
    for k in(-1,1):
        pl(*sorted((k*2.8,k*30)),.17,sl)
        for i in range(48):box(.32,1.36,.30,mat('#c3b7bf',.7,bump=(8,.2,.03)),None,.05,2,(k*2.72,-14+i*1.42,.06))
    W=[brick('#c8705c','#d98a6c','#f0d9c4',key='w1'),brick('#e8c08a','#f0cd9c','#c99a66',row=.42,w=3.5,key='w2'),brick('#8fa8cf','#a1b8da','#6d85b0',row=.42,w=3.5,key='w3'),brick('#c79ad0','#d5addb','#a074ae',row=.42,w=3.5,key='w4'),brick('#a85f6c','#ba7280','#e6cbc4',key='w5')]
    R=['#4d5f93','#8a4157','#5b4a86','#3f7078','#94533f']
    for i,(w,h,sh) in enumerate(((7.2,7.0,'#ff7a9c'),(6.4,9.6,None),(7.4,7.0,'#5fb8a8'),(6.6,9.6,'#ffb347'),(7,7,None))):y=1.5+sum((7.6,)*i);house(-4.7,y,w,h,-1,W[(i+1)%5],R[i],sh,i)
    for i,(w,h,sh) in enumerate(((7,9.6,'#8f7cff'),(7.2,7.0,'#ffb347'),(6.4,9.6,None),(7.2,7.0,'#ff7a9c'),(7,9.6,None))):y=3.0+7.6*i;house(4.7,y,w,h,1,W[(i+3)%5],R[(i+2)%5],sh,i+9)
    for y,s in((2.6,-1),(8.5,1),(14.5,-1),(21,1),(28,-1)):post(s*3.15,y,s,cam,420 if y<20 else 250)
    for x,y,s in((3.6,5.2,.62),(-3.7,11.2,.7),(3.7,17.5,.7),(-3.7,24,.75)):tree(x,y,s,'#4d8f58' if x<0 else '#5a9a50')
    for i,y in enumerate((4.8,10.5,17,24)):bulbs((-4.5,y,7.6),(4.5,y+1,8.0),23 if i<3 else 17,1.5+.2*i,cam)
    glb('h','bench',(-3.9,5.4,.17),pi/2,1.25);glb('h','pumpkin_orange_jackolantern',(3.2,1.2,.17),-.4,.75);glb('h','pumpkin_orange_small',(3.75,.9,.17),0,.9);glb('h','pumpkin_yellow_small',(3.35,.4,.17),0,.8);glb('c','firehydrant',(-3.2,.9,.17),pi/2,4.2);'nocar' in A or glb('c','car_hatchback',(1.6,24,0),pi,3.6)
    for x,y in((-4.3,.2),(4.5,.0)):
        for j in range(26):blob((.30,.30,.26),mat(random.choice(['#3f7f4c','#4d8f58','#5aa05c']),.85),None,n=2,U=10,Vn=8,loc=(x+random.uniform(-.6,.6),y+random.uniform(-.9,.9),.4+random.uniform(0,.6)))
def sky():
    w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;n=w.node_tree.nodes;l=w.node_tree.links;tc=n.new('ShaderNodeTexCoord');s=n.new('ShaderNodeSeparateXYZ');l.new(tc.outputs['Generated'],s.inputs[0]);q=n.new('ShaderNodeValToRGB');l.new(s.outputs[2],q.inputs[0]);e=q.color_ramp.elements;e[0].position=.0;e[0].color=(.05,.045,.14,1) if NIGHT else (.36,.15,.24,1);e[1].position=.75;e[1].color=(.004,.005,.022,1) if NIGHT else (.010,.012,.055,1);e.new(.16).color=(.03,.032,.12,1) if NIGHT else (.17,.10,.31,1);e.new(.38).color=(.010,.013,.055,1) if NIGHT else (.045,.045,.19,1)
    v=n.new('ShaderNodeTexVoronoi');v.inputs['Scale'].default_value=60;l.new(tc.outputs['Generated'],v.inputs[0]);r=n.new('ShaderNodeValToRGB');r.color_ramp.elements[0].color=(2.2,2,2.4,1);r.color_ramp.elements[1].position=.035;r.color_ramp.elements[1].color=(0,0,0,1);l.new(v.outputs[0],r.inputs[0]);a=n.new('ShaderNodeMix');a.data_type='RGBA';a.blend_type='ADD';a.inputs[0].default_value=1;l.new(q.outputs[0],a.inputs[6]);l.new(r.outputs[0],a.inputs[7]);b=next(x for x in n if x.type=='BACKGROUND');l.new(a.outputs[2],b.inputs[0]);lp=n.new('ShaderNodeLightPath');mm=n.new('ShaderNodeMapRange');l.new(lp.outputs['Is Camera Ray'],mm.inputs[0]);mm.inputs[3].default_value=float(A.get('amb',2.0));mm.inputs[4].default_value=1;l.new(mm.outputs[0],b.inputs[1])
