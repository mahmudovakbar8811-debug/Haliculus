// Живая анимация героев: скелет, мимика, речь, жесты, физика волос. Сборка: см. README.
import * as T from 'three';
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';
import {makeHair} from './hair.js';
import {VRMLoaderPlugin,VRMUtils,MToonMaterial} from '@pixiv/three-vrm';
const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z),{sin,cos,PI,min,max,abs,exp,floor}=Math,cl=(x,a=0,b=1)=>min(b,max(a,x)),sm=x=>{x=cl(x);return x*x*(3-2*x)},F=30,dt=1/F;
const rng=s=>()=>{s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
const wob=(t,s)=>(sin(t*1.13+s*7.1)+sin(t*1.91+s*3.7)*.6+sin(t*.53+s*1.9)*.9)/2.5;
class Sp{constructor(x=0,f=3,d=.7){this.x=x;this.v=0;this.f=f;this.d=d}to(g){const w=2*PI*this.f;for(let i=0;i<4;i++){this.v+=(w*w*(g-this.x)-2*this.d*w*this.v)*dt/4;this.x+=this.v*dt/4}return this.x}}
class Sp3{constructor(p,f=3,d=.8){this.a=[p.x,p.y,p.z].map(x=>new Sp(x,f,d))}to(p){return V(this.a[0].to(p.x),this.a[1].to(p.y),this.a[2].to(p.z))}}
// ---------- разбор реплик ----------
let TL,cur=0;
// форма рта для каждого звука: a i u e o, up уголки, press сжатые губы
const VIS={а:{a:1},я:{a:.85,i:.2},о:{o:1},ё:{o:.95},у:{u:1},ю:{u:.9,i:.1},и:{i:.95},ы:{i:.6,e:.35},э:{e:.95,a:.12},е:{e:.75,i:.25},й:{i:.5},м:{press:1},п:{press:1},б:{press:1},ф:{press:.45,i:.22},в:{press:.4,i:.22},с:{i:.52},з:{i:.52},ц:{i:.48},ш:{u:.55,e:.18},ж:{u:.55,e:.18},щ:{u:.42,i:.25},ч:{u:.4,i:.22},л:{a:.26,e:.12},н:{e:.2,a:.1},т:{i:.26,a:.06},д:{e:.24,a:.08},р:{e:.3,o:.1},к:{a:.18,e:.1},г:{a:.2},х:{a:.26},_:{}};
function plan(L){
  let hq=0,hs=0,rb=0;
  L.forEach((l,i)=>{
    const tx=l.text.replace(/\*/g,''),low=tx.toLowerCase(),q=/\?\s*$/.test(tx),last=!L.slice(i+1).some(x=>x.who===l.who),D=l.t1-l.t0;
    // ударные места: слова в звёздочках и начала фраз
    l.beats=[];let n=0,st=l.text.replace(/\*/g,'').length||1;for(const m of l.text.matchAll(/\*|(?:^|[.!?:]\s+)(?=\S)/g)){n=[...l.text.slice(0,m.index+m[0].length)].filter(c=>c!=='*').length;l.beats.push(l.t0+D*n/st)}
    l.beats=l.beats.filter((b,k,a)=>k===0||b-a[k-1]>.45);
    const num=/перв/.test(low)?1:/втор/.test(low)?2:/трет/.test(low)?3:0,neg=/(^|\s)(не|нет|нельзя|никогда)(\s|$|[.,!?])/.test(low);
    if(l.who==='human'){
      if(q){const k=hq++%5;l.emo=l.emo||[['doubt','surprised'],['think','smug'],['pout','doubt'],['shy','think'],['surprised','happy']][k];l.ges=l.ges||['open','chin','cross','cheeks','shrug'][k]}
      else{if(last){l.emo=l.emo||['smug','wink'];l.ges=l.ges||'wave'}const k=hs++%4;l.emo=l.emo||[['pout','shy'],['shy','joy'],['smug','wink'],['joy','happy']][k];l.ges=l.ges||['cross','cheeks','point','fists'][k]}
      
    }else{
      const k=rb++%5;if(last&&!l.emo)l.emo=['happy','joy'];l.emo=l.emo||(neg?['doubt','happy']:[['happy','surprised'],['happy','happy'],['surprised','joy'],['think','happy'],['happy','wink']][k]);
      l.ges=l.ges||(num?'count'+num:last?'wave':neg?'shrug':['open','point','hands','open2','point'][k]);
    }
    if(l.who==='human'&&D>1.5){l.ges2=l.ges2||{open:'point',shrug:'open',point:'wag',wave:'cheeks',chin:'wag',fists:'clap',hands:'open',cross:q?'point':'hair',cheeks:'hands',wag:'open',hair:'open',clap:'fists'}[l.ges];const m=l.t0+D*.52,c=l.beats.filter(x=>x>l.t0+D*.35&&x<l.t0+D*.75);l.tg=c.length?c.reduce((a,b)=>abs(b-m)<abs(a-m)?b:a)-.12:m}
    if(typeof l.emo==='string')l.emo=[l.emo,l.emo];
  });
}
function mood(l,t){const D=l.t1-l.t0,k=sm((t-l.t0-D*.55)/.35);return{a:l.emo[0],b:l.emo[1],k}}
function mouth(l,t,r){ // соседние звуки перетекают друг в друга, губы чуть опережают голос
  const o={a:0,i:0,u:0,e:0,o:0,press:0};if(t<l.t0-.10||t>l.t1+.10||!l.ph)return o;const q=t+.035;let S=.0001;
  l.ph.forEach(([a,b,c,g],k)=>{const d=max(0,a-q,q-b);if(d>.13)return;const v=VIS[c]||{e:.2},vow='аяоёуюиыэе'.includes(c),lab='мпб'.includes(c),w=exp(-Math.pow(d/(vow?.045:lab?.034:.030),2))*(lab?2.4:vow?1.15:.9)*(c==='_'?.8:1),m=vow?(.62+.50*g)*(1+.16*sin(k*2.4)):1;S+=w;for(const x in v)o[x]+=v[x]*w*m});
  const e=min(1,S/.5);for(const x in o)o[x]*=e/S;return o}
function mouthOpen(l,t){const m=mouth(l,t,1);return m.a+m.o*.6+m.e*.4-.35}
function beat(l,t){let y=0;for(const b of l.beats){const x=t-b;if(x>-.12&&x<.6)y+=sin(PI*cl((x+.12)/.5))*exp(-max(0,x)*2)}return y}
function blinks(seed){const r=rng(seed),a=[];let t=.9;while(t<80){a.push(t);if(r()<.22)a.push(t+.26);t+=1.5+r()*2.6}return t=>{let y=0;for(const b of a){const x=t-b;if(x>-.07&&x<.16)y=max(y,x<0?sm(1+x/.07):sm(1-(x-.03)/.13))}return y}}
function gaze(seed){const r=rng(seed),a=[];let t=0;while(t<80){a.push([t,r()<.55?0:(r()*2-1),r()<.55?0:(r()*2-1)]);t+=.7+r()*1.6}return t=>{let g=a[0];for(const q of a)if(q[0]<=t)g=q;return g}}
// ---------- девушка ----------
const HEM={happy:{6:.3,7:.35,25:.75},joy:{7:1,15:1,26:.55,25:.3},think:{9:.45,8:.25,21:.25,22:.15},surprised:{9:1,19:.75,28:.16},doubt:{5:.55,8:.3,11:.25,27:.35},sad:{8:1,18:.65,27:.5},wink:{7:.8,14:1,25:.9},shy:{8:.75,18:.35,27:.10,21:.30},pout:{5:1,11:.45,23:.55,22:.25},smug:{5:.25,7:.35,15:.42,25:.85}};
const BLU={shy:1,pout:.55,joy:.25,wink:.3,smug:.2,sad:.15};
const HEAD={happy:[0,0,.05],joy:[.06,0,.10],think:[-.10,.20,.10],surprised:[-.09,0,0],doubt:[.07,-.12,-.13],sad:[.13,.06,.06],wink:[.02,-.10,.16],shy:[.13,.26,.12],pout:[-.05,-.34,-.07],smug:[-.07,.10,.13]};
const LOOK={think:[.5,.75],doubt:[-.25,0],sad:[0,-.35],shy:[.75,-.45],pout:[.95,.05],smug:[-.15,0]};
// жесты: рука = [в сторону, вверх, вперёд] от плеча в долях длины руки, пальцы, ладонь, сгиб пальцев [указ,сред,безым,мизин,большой]
const RL=[1,1,1,1,1].map(()=>.28),OP=[.08,.10,.14,.18,.1],FI=[1.25,1.3,1.35,1.4,.9],PT=[.02,1.35,1.4,1.45,1];
const REST={p:[.22,-.88,.16],f:[.15,-1,.12],n:[-1,0,.1],c:RL};
const GES={
  open:t=>({R:{p:[.12,.10+.03*sin(t*3),.50],f:[.55,.95,.25],n:[-.15,.2,1],c:OP}}),
  shrug:t=>({R:{p:[.05,.05,.46],f:[.60,.9,.2],n:[-.1,.5,.8],c:OP},L:{p:[.05,.05,.46],f:[.60,.9,.2],n:[-.1,.5,.8],c:OP}}),
  point:t=>({R:{p:[.23,.06+.03*sin(t*4),.44],f:[.10,1,.12],n:[-.25,0,1],c:PT}}),
  wave:t=>({R:{p:[.14,.20,.42],f:[.15+.38*sin(t*9),1,.1],n:[-.1,0,1],c:OP}}),
  chin:t=>({R:{p:[.10,-.07,.40],f:[-.16,1,-.10],n:[-.7,-.1,-.7],c:PT}}),
  fists:t=>({R:{p:[-.02,.08+.045*sin(t*8),.46],f:[-.10,1,.10],n:[-.6,0,.8],c:FI},L:{p:[-.02,.08+.045*sin(t*8),.46],f:[-.10,1,.10],n:[-.6,0,.8],c:FI}}),
  hands:t=>({R:{p:[-.15,.03,.40],f:[-.30,1,-.05],n:[-.8,0,-.6],c:FI},L:{p:[-.15,.03,.40],f:[-.30,1,-.05],n:[-.8,0,-.6],c:FI}}),
  wag:t=>({R:{p:[.24+.03*sin(t*9),.04,.44],f:[.16+.38*sin(t*9),1,.12],n:[-.2,0,1],c:PT}}),
  hair:t=>({R:{p:[-.02+.02*sin(t*3),-.06+.07*sin(t*3),.36],f:[-.35,.8,-.25],n:[-.6,-.2,-.6],c:[.7,.75,.8,.85,.4]}}),
  clap:t=>{const k=.5+.5*sin(t*15);return{R:{p:[-.13+.10*k,-.08,.46],f:[-.10,1,.15],n:[-1,0,0],c:OP},L:{p:[-.13+.10*k,-.08,.46],f:[-.10,1,.15],n:[-1,0,0],c:OP}}},
cross:t=>({R:{p:[-.40,-.44,.38],f:[-1,.05,-.25],n:[-.1,-.4,-1],c:[1.1,1.15,1.2,1.25,.7]},L:{p:[-.40,-.52,.46],f:[-1,.0,-.25],n:[-.1,-.4,-1],c:[1.1,1.15,1.2,1.25,.7]}}),
  cheeks:t=>({R:{p:[.05,-.07,.34],f:[.02,1,-.16],n:[-1,.05,-.25],c:RL},L:{p:[.05,-.07,.34],f:[.02,1,-.16],n:[-1,.05,-.25],c:RL}}),
};
const toon=(c,sh,o={})=>new MToonMaterial({color:new T.Color(c),shadeColorFactor:new T.Color(sh),shadingToonyFactor:.55,shadingShiftFactor:-.05,giEqualizationFactor:.9,side:T.DoubleSide,...o});
const ink=new T.MeshBasicMaterial({color:0x5a2a3a,side:T.BackSide});
async function girl(){
  const l=new GLTFLoader();l.register(p=>new VRMLoaderPlugin(p));const v=(await l.loadAsync('/girl.vrm')).userData.vrm;VRMUtils.rotateVRM0(v);
  const S=new T.Scene(),G=new T.Group();S.add(G);G.add(v.scene);G.updateMatrixWorld(true);v.scene.traverse(o=>o.frustumCulled=false);
  const B=n=>v.humanoid.getNormalizedBoneNode(n),RB=n=>v.humanoid.getRawBoneNode(n),wp=o=>o.getWorldPosition(V()),h0=wp(RB('head')),U=1/6.6,Y=z=>h0.y+(z-.27)*U;
  const C=new T.PerspectiveCamera(2*Math.atan(.36)*180/PI,1080/1920,.1,30);C.position.set(.05*U,Y(2.1),8.2*U);C.lookAt(.05*U,Y(.85),0);
  const sun=new T.DirectionalLight(0xfff1e2,2.5);sun.position.set(-1.6,1.5,2.6);S.add(sun,new T.AmbientLight(0xe6dcff,1.15));const rim=new T.DirectionalLight(0xa9b0ff,.5);rim.position.set(2.5,1,-1.5);S.add(rim);
  // повороты в осях героини: x наклон вперёд, y вправо/влево, z набок
  const E=new T.Euler(),Q=()=>new T.Quaternion(),rot=(n,x,y,z)=>{const b=B(n);if(b)b.quaternion.setFromEuler(E.set(-x,y,-z,'YXZ'))},Q0=Q().setFromAxisAngle(V(0,1,0),PI);
  const pose=(n,x)=>x;
  // румянец: накладка по форме щёк
  const fm=[];v.scene.traverse(o=>{if(o.isSkinnedMesh&&(''+[].concat(o.material)[0].name).match(/Face_00_SKIN/)){o.updateMatrixWorld(true);fm.push(o)}});const rc=new T.Raycaster(),bc=document.createElement('canvas');bc.width=256;bc.height=128;{const x=bc.getContext('2d'),g=x.createRadialGradient(128,64,4,128,64,62);g.addColorStop(0,'rgba(255,72,98,.62)');g.addColorStop(.5,'rgba(255,80,105,.40)');g.addColorStop(1,'rgba(255,90,110,0)');x.setTransform(2,0,0,1,-128,0);x.fillStyle=g;x.fillRect(0,0,256,128);x.setTransform(1,0,0,1,0,0);x.strokeStyle='rgba(222,40,72,.55)';x.lineWidth=5;x.lineCap='round';for(const i of[-1,0,1]){x.beginPath();x.moveTo(118+i*30,80);x.lineTo(136+i*30,50);x.stroke()}}
  const bt=new T.CanvasTexture(bc);bt.colorSpace=T.SRGBColorSpace;const bm=new T.MeshBasicMaterial({map:bt,transparent:true,opacity:0,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-4,polygonOffsetUnits:-4}),bh=new T.Group();
  for(const s of[1,-1]){const n=12,P=[],UV=[],I=[];for(let j=0;j<=n;j++)for(let i=0;i<=n;i++){const x=s*.054+(i/n-.5)*.052,y=1.523+(j/n-.5)*.030;rc.set(V(x,y,1),V(0,0,-1));const h=rc.intersectObjects(fm,false)[0];P.push(x,y,(h?h.point.z:.06)+.0012);UV.push(i/n,j/n)}for(let j=0;j<n;j++)for(let i=0;i<n;i++){const a=j*(n+1)+i;I.push(a,a+1,a+n+2,a,a+n+2,a+n+1)}const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(P,3));g.setAttribute('uv',new T.Float32BufferAttribute(UV,2));g.setIndex(I);const m=new T.Mesh(g,bm);m.frustumCulled=false;m.renderOrder=5;bh.add(m)}
  bh.matrixAutoUpdate=false;G.add(bh);const bInv=RB('head').matrixWorld.clone().invert(),blu=new Sp(0,1.6,.95);
  // телесный пояс платья -> сливовый корсет
  const seen=new Map(),plum=tx=>{if(seen.has(tx))return seen.get(tx);const im=tx.image,c=document.createElement('canvas');c.width=im.width;c.height=im.height;const x=c.getContext('2d');x.drawImage(im,0,0);const d=x.getImageData(0,0,c.width,c.height),p=d.data;for(let i=0;i<p.length;i+=4){const r=p[i],g=p[i+1],b=p[i+2],k=cl((g-b-6)/16)*cl((r-170)/40)*(1-cl((r-b-105)/30));if(k>0){const l=Math.pow((r+g+b)/765,2.2);p[i]=r*(1-k)+150*l*k;p[i+1]=g*(1-k)+72*l*k;p[i+2]=b*(1-k)+136*l*k}}x.putImageData(d,0,0);const t=new T.CanvasTexture(c);t.colorSpace=tx.colorSpace;t.flipY=tx.flipY;t.wrapS=tx.wrapS;t.wrapT=tx.wrapT;t.anisotropy=4;seen.set(tx,t);return t};
  v.scene.traverse(o=>{for(const m of[].concat(o.material||[]))if(/CLOTH/.test(m.name)&&/Tops|Onepiece/.test(m.name))for(const k of['map','shadeMultiplyTexture'])if(m[k]?.image)m[k]=plum(m[k])});
  // руки вниз для измерений
  const armL=wp(RB('leftUpperArm')).distanceTo(wp(RB('leftLowerArm'))),foreL=wp(RB('leftLowerArm')).distanceTo(wp(RB('leftHand'))),AL=armL+foreL;
  const basis=(a,b)=>{const x=a.clone().normalize(),z=x.clone().cross(b).normalize(),y=z.clone().cross(x);return Q().setFromRotationMatrix(new T.Matrix4().makeBasis(x,y,z))};
  const rel=(n)=>{const g=G.getWorldQuaternion(Q()).invert();return g.multiply(B(n).parent.getWorldQuaternion(Q()))};
  const setQ=(n,q)=>{const p=rel(n);B(n).quaternion.copy(p.invert().multiply(q.clone().multiply(Q0)));B(n).updateMatrixWorld(true)};
  const FN=['Index','Middle','Ring','Little'];
  function arm(side,h){ // h: p,f,n в координатах героини (сторона наружу +)
    const s=side==='left'?1:-1,m=a=>V(a.x*s,a.y,a.z),inv=G.matrixWorld.clone().invert(),o=wp(B(side+'UpperArm')).applyMatrix4(inv);
    let d=m(h.p).multiplyScalar(AL),L=min(d.length(),AL*.985);d.setLength(L);
    const u=d.clone().normalize(),ca=(armL*armL+L*L-foreL*foreL)/(2*armL*L),pole=V(s*.75,-1,-.35);pole.addScaledVector(u,-pole.dot(u)).normalize();
    const e=u.clone().multiplyScalar(ca*armL).addScaledVector(pole,Math.sqrt(max(0,1-ca*ca))*armL),f=d.clone().sub(e).normalize(),eu=e.clone().normalize();let n=eu.clone().cross(f);if(n.length()<.02)n=eu.clone().cross(V(0,0,1));n.normalize();
    const R0=V(s,0,0),N0=V(0,-s,0);setQ(side+'UpperArm',basis(eu,n).multiply(basis(R0,N0).invert()));
    const hq=basis(m(h.f),m(h.n)).multiply(basis(R0,V(0,-1,0)).invert());let fq=basis(f,n).multiply(basis(R0,N0).invert());
    const k=fq.clone().invert().multiply(hq),tw=new T.Quaternion(k.x,0,0,k.w).normalize();if(tw.w<0)tw.set(-tw.x,0,0,-tw.w);fq.multiply(Q().slerp(tw,.55));
    setQ(side+'LowerArm',fq);setQ(side+'Hand',hq);
    FN.forEach((x,i)=>{for(const[j,w]of[['Proximal',.95],['Intermediate',1.05],['Distal',.75]])rot(side+x+j,0,j==='Proximal'?-s*(i-1.5)*.07*(1-h.c[i]):0,-s*h.c[i]*w)});
    for(const[j,w]of[['Proximal',.35],['Intermediate',.5],['Distal',.6]])rot(side+'Thumb'+j,0,-s*h.c[4]*w,-s*h.c[4]*w*.3);
  }
  for(const s of['left','right'])arm(s,{p:V(...REST.p),f:V(...REST.f),n:V(...REST.n),c:RL});
  v.update(0);G.updateMatrixWorld(true);
  const faces=[];v.scene.traverse(o=>{if(o.morphTargetInfluences&&o.morphTargetInfluences.length>40)faces.push(o)});
  const skins=[];v.scene.traverse(o=>{if(o.isSkinnedMesh&&/^body/i.test(o.name)){o.updateMatrixWorld(true);skins.push(o)}});
  // ушки
  const head=RB('head'),ears=[];const hold=new T.Group();G.add(hold);
  for(const s of[1,-1]){
    const g=new T.Group();g.position.set(s*.50*U,(1.58-.27)*U,.02*U);const surf=(w,h,b,dz)=>{const P=[],I=[],nu=18,nv=16;for(let j=0;j<=nv;j++){const a=j/nv,wd=w*Math.pow(1-a,.8)*(1+.22*sin(a*PI));for(let i=0;i<=nu;i++){const u=i/nu*2-1;P.push((u*wd+s*.10*a*a)*U,(h*a-.05*(1-a)*(1-u*u))*U,(dz-b*(1-u*u)*Math.pow(1-a,.6)+.03*a)*U)}}
      for(let j=0;j<nv;j++)for(let i=0;i<nu;i++){const a=j*(nu+1)+i;I.push(a,a+1,a+nu+2,a,a+nu+2,a+nu+1)}const q=new T.BufferGeometry();q.setAttribute('position',new T.Float32BufferAttribute(P,3));q.setIndex(I);q.computeVertexNormals();return q};
    const fur=toon(0xfff0d8,0xe8c4b8),pin=toon(0xffb3c4,0xf08aa8);
    const back=surf(.29,.60,.17,-.01);g.add(new T.Mesh(back,fur),new T.Mesh(surf(.29,.60,.07,0),fur),new T.Mesh(surf(.205,.46,.045,.02),pin));
    const e=new T.Mesh(surf(.302,.615,.12,-.05),new T.MeshBasicMaterial({color:0x5a2a3a,side:T.DoubleSide}));e.scale.setScalar(1.035);g.add(e);
    const R=rng(3);for(let i=0;i<16;i++){const b=(i/15*2-1)*.17,H=.15+R()*.11*(1-abs(b)*3)+.03;const t=new T.Mesh(new T.ConeGeometry(.02*U,H*U*1.3,6),toon(0xfffaf0,0xf0d8d0));t.position.set(b*.8*U,(H*.5)*U,(.07+R()*.03)*U);t.rotation.z=b*1.2;g.add(t)}
    hold.add(g);ears.push({g,s,sp:new Sp(0,5,.35),sx:new Sp(0,4,.4)});
  }
  // волосы: основа из модели без хвоста и концов, поверх неё настоящие волоски
  const strips=[],hv_=[],bv_=[],gv=G.matrixWorld.clone().invert(),bake=(o,out,seen)=>{const p=V(),ix=o.geometry.index,a=o.geometry.attributes.position;for(let i=0;i<ix.count;i++){const k=ix.getX(i);if(seen.has(k))continue;seen.add(k);p.fromBufferAttribute(a,k);o.applyBoneTransform(k,p);out.push(p.clone().applyMatrix4(o.matrixWorld).applyMatrix4(gv))}};
  v.scene.traverse(o=>{if(o.isSkinnedMesh&&/^hair/i.test(o.name))strips.push(o)});strips.sort((a,b)=>(+a.name.match(/_(\d+)$/)?.[1]||0)-(+b.name.match(/_(\d+)$/)?.[1]||0));
  strips.forEach((o,i)=>{if(i>=42){o.visible=false;return}bake(o,hv_,new Set());const ix=o.geometry.index,a=o.geometry.attributes.position,K=[],low=i>=15&&i<=24?1.60:1.55;for(let k=0;k<ix.count;k+=3){const t=[0,1,2].map(q=>ix.getX(k+q));if((a.getY(t[0])+a.getY(t[1])+a.getY(t[2]))/3>low)K.push(...t)}o.geometry=o.geometry.clone();o.geometry.setIndex(K);o.geometry.clearGroups();const ms=Array.isArray(o.material)?o.material:[o.material];if(ms.length>1)ms.forEach((_,q)=>o.geometry.addGroup(0,K.length,q))});
  const sb_=new Set();for(const o of skins)bake(o,bv_,sb_);
  const hair=makeHair({G,RB,hairVerts:hv_,bodyVerts:bv_,sun}),hi=head.matrixWorld.clone().invert();console.log('hair',strips.length,hv_.length,bv_.length);
  const hr=new T.Matrix4().makeTranslation(h0.x,h0.y,h0.z);hold.matrixAutoUpdate=false;const holdOff=hi.clone().multiply(hr);
  const st={rx:new Sp(0,1.6,.75),ry:new Sp(0,1.6,.75),rz:new Sp(0,1.4,.7),bx:new Sp(0,1,.8),by:new Sp(0,1,.8),bz:new Sp(0,.9,.8),gx:new Sp(0,7,.9),gy:new Sp(0,7,.9),sh:new Sp(0,2,.7),m:{},w:{},H:{}},bl=blinks(5),gz=gaze(9);
  for(const s of['left','right'])st.H[s]={p:new Sp3(V(...REST.p),1.9,.78),f:new Sp3(V(...REST.f),2.2,.8),n:new Sp3(V(...REST.n),2.2,.8),c:RL.map(x=>new Sp(x,2.6,.85))};
  let ph=V(),pvx=0,pvy=0,hx=null;
  function step(t,l,r,on){
    const lt=t-l.t0,talk=on&&t>=l.t0&&t<=l.t1,b=on?beat(l,t):0,md=mood(l,t),mix=(o,d)=>{const a=o[md.a]||d,c=o[md.b]||d;return a.map((x,i)=>x+(c[i]-x)*md.k)};
    // корпус: дыхание, перенос веса, повороты
    const joy=['joy','wink'].includes(md.k>.5?md.b:md.a)&&on?1:0,sy=talk?mouthOpen(l,t):0,hop=joy*abs(sin(t*6.2)),br=sin(t*2*PI/3.4),H=mix(HEAD,[0,0,0]),e=talk?cl(r/.15):0;
    const by=st.by.to(.19*wob(t*1.0,1)+(l.ges==='point'?.09:l.ges==='chin'?-.10:0)),bz=st.bz.to(.085*wob(t*1.1,2)+.03*joy*sin(t*6.2)+H[2]*.25),bx=st.bx.to(.02+.075*b+.035*wob(t*1.1,3)+(['smug','surprised'].includes(md.a)&&on?.05*sin(PI*cl(lt/1.6)):0)+(l.emo[0]==='surprised'&&lt<.7?-.05:0));
    const hp=B('hips');if(!hp.userData.p)hp.userData.p=hp.position.clone();hp.position.copy(hp.userData.p).add(V(-(.012*wob(t*.8,4)+bz*.25),.0025*br+.005*b+.007*hop,0));
    rot('hips',0,by*.4,-bz*.6);rot('spine',bx*.6,by*.3,bz*.8);rot('chest',bx*.4-.012*br,by*.3,bz*.5);rot('upperChest',-.018*br,by*.2,bz*.3);
    const sh=st.sh.to((l.ges==='shrug'&&lt>.1&&lt<1.4?.20:0)+.03*br+.08*b+.05*joy*abs(sin(t*6.2)));rot('leftShoulder',0,0,sh);rot('rightShoulder',0,0,-sh);
    // голова
    const rx=st.rx.to(H[0]+.17*b+.05*wob(t*1.4,5)-.055*sy),ry=st.ry.to(-.10+H[1]+.15*wob(t*1.2,6)-by*.6),rz=st.rz.to(H[2]+.09*wob(t*1.3,7)-bz*.5+.04*joy*sin(t*6.2));
    rot('neck',rx*.4,ry*.4,rz*.4);rot('head',rx*.6,ry*.6,rz*.6);
    // взгляд
    const g=gz(t),LK=mix(LOOK,[0,0]),ex=st.gx.to(cl(g[1]*.45+LK[0]-ry*.5,-1,1)),ey=st.gy.to(cl(g[2]*.35+LK[1],-1,1));rot('leftEye',-ey*.16,ex*.20,0);rot('rightEye',-ey*.16,ex*.20,0);
    G.updateMatrixWorld(true);
    // руки
    const ge=on&&lt>-.12&&t<l.t1+.02?(GES[l.ges2&&t>l.tg?l.ges2:l.ges]||(()=>({})))(t):{};
    for(const[s,k]of[['left','L'],['right','R']]){const a=ge[k]||REST,h=st.H[s],i=k==='L'?0:3,q=V(a.p[0]+.02*wob(t*1.3,8+i),a.p[1]+.02*wob(t*1.5,9+i)+(ge[k]?.07*b:.012*br),a.p[2]+(ge[k]?.05*b:0));
      arm(s,{p:h.p.to(q),f:h.f.to(V(...a.f)),n:h.n.to(V(...a.n)),c:h.c.map((x,j)=>x.to(a.c[j]+.05*wob(t*1.7,j+i)))})}
    v.update(dt);G.updateMatrixWorld(true);
    // мимика
    const w={},add=(o,k)=>{for(const i in o)w[i]=(w[i]||0)+o[i]*k};add(HEM[md.a],1-md.k);add(HEM[md.b],md.k);if(lt<.0&&!on)add({},1);w[9]=(w[9]||0)+.45*b;w[7]=(w[7]||0)+.12*(1+wob(t*2,12))*.5;
    const mo=mouth(l,t,on?r:0),op=mo.a+mo.i+mo.u+mo.e+mo.o;for(const i of[25,26,27,28,21,22])if(w[i])w[i]*=1-.72*min(1,op*1.3);w[21]=(w[21]||0)+.35*mo.press;w[22]=(w[22]||0)+.12*mo.a;w[29]=min(1.15,mo.a*1.35);w[30]=min(1.1,mo.i*1.4);w[31]=min(1.2,mo.u*1.5);w[32]=min(1.1,mo.e*1.4);w[33]=min(1.15,mo.o*1.35);
    for(const i in w){const s=st.w[i]=st.w[i]||new Sp(0,i>28?16:4.5,.95);}
    const cl15=(w[15]||0);for(const i in st.w){st.w[i].to(cl(w[i]||0))}
    const sq=st.w[15]?st.w[15].x:0,wk=st.w[14]?st.w[14].x:0,bk=bl(t)*(1-cl(sq))*(1-cl(wk));
    for(const m of faces){m.morphTargetInfluences.fill(0);for(const i in st.w)m.morphTargetInfluences[i]=cl(st.w[i].x);m.morphTargetInfluences[12]=bk}
    bm.opacity=.72*cl(blu.to((BLU[md.a]||0)*(1-md.k)+(BLU[md.b]||0)*md.k));bh.matrix.copy(G.matrixWorld.clone().invert().multiply(head.matrixWorld).multiply(bInv));
    // ушки: слушают, дёргаются, прижимаются
    const hv=wp(head);if(!hx)hx=hv.clone();const vx=(hv.x-hx.x)/dt,vy=(hv.y-hx.y)/dt;hx.copy(hv);const wx=head.getWorldQuaternion(Q()),yaw=ry+by;const ax=(yaw-pvx)/dt;pvx=yaw;
    hold.matrix.copy(G.matrixWorld.clone().invert().multiply(head.matrixWorld).multiply(holdOff));
    for(const q of ears){const tw=sin(t*1.7+q.s*2)>.93?.30*sin(t*42):0,sad=({sad:.42,doubt:.42,shy:.55,pout:.62})[md.k>.5?md.b:md.a]||0,al=['surprised'].includes(md.k>.5?md.b:md.a)?-.12:0,a=q.sp.to(q.s*-(.35+sad+al)-vx*.5+tw*.5),x=q.sx.to(-.05-sad*.5-.18*b+vy*.8);q.g.rotation.set(x,q.s*.24+tw*.4,a)}
    hair.step(t,dt);
  }
  const skin=()=>hair.upload();
  G.rotation.y=.14;return{S,C,step,skin,v}
}
// ---------- робот (координаты как в Blender: z вверх, лицо к -y) ----------
const REM={happy:{sm:.7,br:.1},joy:{sm:1,arc:1,br:.5},think:{sm:.05,br:.6,ask:1,lx:.6,ly:.8},surprised:{sm:.2,br:1,big:1},doubt:{sm:-.5,br:-.5,ask:.6,sq:.35},sad:{sm:-.7,br:.3,sad:1},wink:{sm:1,win:1,br:.4}};
const RREST=[.18,-.30,-.39];
const RG={
  open:t=>({L:{p:[.42,-.55,.12+.04*sin(t*3)],r:[.7,.5]}}),open2:t=>({L:{p:[.40,-.55,.10],r:[.7,.5]},R:{p:[.40,-.55,.10+.04*sin(t*3)],r:[.7,.5]}}),
  shrug:t=>({L:{p:[.46,-.30,.30],r:[.9,.4]},R:{p:[.46,-.30,.30],r:[.9,.4]}}),point:t=>({L:{p:[.34,-.42,.72+.05*sin(t*5)],r:[0,0],n:1}}),
  wave:t=>({L:{p:[.44+.10*sin(t*9),-.30,.78],r:[.45*sin(t*9),0]}}),hands:t=>({L:{p:[-.05,-.98,-.20],r:[-.5,.6]},R:{p:[-.05,-.98,-.20],r:[-.5,.6]}}),
  count1:t=>({L:{p:[.36,-.45,.70],r:[0,0],n:1}}),count2:t=>({L:{p:[.36,-.45,.70],r:[0,0],n:2}}),count3:t=>({L:{p:[.36,-.45,.70],r:[0,0],n:3}})};
function robot(rd){
  const S=new T.Scene(),up=new T.Group();up.rotation.x=-PI/2;S.add(up);const root=new T.Group();root.rotation.z=-22*PI/180;root.position.set(.10,0,0);up.add(root);
  const C=new T.PerspectiveCamera(2*Math.atan(.36)*180/PI,1080/1920,.5,40);C.position.set(0,2.1,9);C.lookAt(0,1.12,0);
  // окружение для бликов
  const es=new T.Scene(),pan=(x,y,z,w,h,c,k)=>{const m=new T.Mesh(new T.PlaneGeometry(w,h),new T.MeshBasicMaterial({color:new T.Color(c).multiplyScalar(k),side:T.DoubleSide}));m.position.set(x,y,z);m.lookAt(0,0,0);es.add(m)};es.add(new T.Mesh(new T.BoxGeometry(30,30,30),new T.MeshBasicMaterial({color:0x2b3158,side:T.BackSide})));
  pan(-7,8,8,7,5,0xffe6c8,9);pan(8,5,-5,4,8,0x9aa8ff,7);pan(6,1,10,7,4,0xffc4d6,1.6);pan(0,12,-2,9,6,0xd9c8ff,2.5);pan(0,-8,0,16,16,0x7a4a2b,1);
  const pm=new T.PMREMGenerator(rd);S.environment=pm.fromScene(es,.03).texture;S.environmentIntensity=.95;
  const k=new T.DirectionalLight(0xffe6cc,2.3);k.position.set(-3.5,5,4.5);k.castShadow=true;k.shadow.mapSize.set(2048,2048);k.shadow.radius=7;k.shadow.bias=-.0006;k.shadow.normalBias=.02;Object.assign(k.shadow.camera,{left:-3,right:3,top:3.5,bottom:-2,near:1,far:16});const k2=new T.DirectionalLight(0x9aa8ff,1.6);k2.position.set(3.6,3.4,-1.8);S.add(k,k2);
  const P=(c,o={})=>new T.MeshPhysicalMaterial({color:c,roughness:.35,...o}),gl=(c,e)=>new T.MeshStandardMaterial({color:0x000000,emissive:c,emissiveIntensity:e,roughness:.4});
  const Bm=P(0x3fe0b8,{roughness:.3,clearcoat:.8,clearcoatRoughness:.12}),D=P(0x279a87,{clearcoat:.5,clearcoatRoughness:.15}),ME=P(0xc4ced8,{roughness:.22,metalness:1}),GL=P(0x0b131c,{roughness:.10,clearcoat:.6,clearcoatRoughness:.05,envMapIntensity:.55}),RU=P(0x2a3843,{roughness:.6}),LI=gl(0xeafff6,1),MO=gl(0xffa86a,1),BL=gl(0xff7f8a,.85),BU=gl(0xffc14d,1.1);
  const add=(p,g,m,l=[0,0,0])=>{const o=new T.Mesh(g,m);o.position.set(...l);o.castShadow=o.receiveShadow=true;p.add(o);return o};
  const sb=(sc,p,n=48)=>{const g=new T.SphereGeometry(1,n*2,n),a=g.attributes.position;for(let i=0;i<a.count;i++){const x=a.getX(i),y=a.getY(i),z=a.getZ(i),q=Math.pow(abs(x)**p+abs(y)**p+abs(z)**p,1/p);a.setXYZ(i,x/q*sc[0],y/q*sc[1],z/q*sc[2])}g.deleteAttribute('uv');g.computeVertexNormals();
    const N=g.attributes.normal;for(let j=0;j<=n;j++){const s=j*(n*2+1),e=s+n*2,v=V().fromBufferAttribute(N,s).add(V().fromBufferAttribute(N,e)).normalize();N.setXYZ(s,v.x,v.y,v.z);N.setXYZ(e,v.x,v.y,v.z)}return g};
  const cy=(r,h,b=.02)=>{const p=[new T.Vector2(0,-h/2),new T.Vector2(r-b,-h/2),new T.Vector2(r,-h/2+b),new T.Vector2(r,h/2-b),new T.Vector2(r-b,h/2),new T.Vector2(0,h/2)];return new T.LatheGeometry(p,48)};
  const body=new T.Group();root.add(body);const bd=new T.Group();body.add(bd);
  add(bd,sb([1.12,.88,.86],3.6,64),Bm,[0,0,1]);add(bd,sb([.95,.17,.66],4.5),D,[0,-.72,1.04]);add(bd,sb([.87,.14,.58],5),GL,[0,-.80,1.04]);
  const face=new T.Group();bd.add(face);const ns=o=>{o.castShadow=o.receiveShadow=false;return o};
  const arc=(w,h,r)=>{const g=new T.TubeGeometry(new T.QuadraticBezierCurve3(V(-w,0,0),V(0,0,h*2),V(w,0,0)),24,r,10);return g},cap=(m,w,r)=>{for(const s of[-1,1]){const c=new T.Mesh(new T.SphereGeometry(r,12,10),m.material);c.position.set(s*w,0,0);m.add(c)}return m};
  const eyes=[-1,1].map(s=>{const g=new T.Group();g.position.set(s*.40,-.935,1.13);face.add(g);const e=ns(add(g,sb([.125,.035,.20],3.2,24),LI)),a=cap(ns(add(g,arc(.13,.085,.026),LI)),.13,.026),b=cap(ns(add(g,arc(.12,.025,.022),LI,[0,0,.31])),.12,.022),c=ns(add(face,sb([.09,.02,.05],2.2,16),BL,[s*.62,-.925,.89]));return{s,g,e,a,b,c}});
  const smile=ns(new T.Mesh(new T.BufferGeometry(),MO));face.add(smile);const mth=ns(add(face,sb([1,.03,1],2.5,24),MO,[0,-.935,.77])),tong=ns(add(face,sb([1,.02,1],2.2,16),gl(0xff5f5f,.95),[0,-.965,.74]));
  const disc=[-1,1].map(s=>{const g=new T.Group();g.position.set(s*1.10,.02,1.08);g.rotation.z=-s*PI/2;bd.add(g);add(g,cy(.27,.16,.04),D);add(g,cy(.17,.10,.02),ME,[0,.08,0]);const q=add(g,cy(.07,.06,.02),MO,[0,.13,0]);for(let i=0;i<6;i++)add(g,new T.SphereGeometry(.016,10,8),RU,[.125*cos(i*PI/3),.135,.125*sin(i*PI/3)]);return g});
  for(const x of[-.8,.8])for(const z of[.5,1.58]){const o=add(bd,cy(.035,.03,.008),ME,[x,-.795,z])}
  const led=[0xff6b5e,0xffc34d,0x5fe08a].map((c,i)=>ns(add(bd,new T.SphereGeometry(.03,12,10),gl(c,1),[-.72+.1*i,-.80,.43])));for(let i=0;i<3;i++){const o=add(bd,new T.CapsuleGeometry(.012,.18,4,8),RU,[.71,-.79,.40+.045*i]);o.rotation.z=PI/2}
  // антенна
  const an=new T.Group();an.position.set(0,0,1.87);bd.add(an);const c0=add(an,cy(.15,.08,.03),D);c0.rotation.x=PI/2;const seg=[];let par=an;for(let i=0;i<5;i++){const g=new T.Group();g.position.z=i?.085:.03;par.add(g);par=g;const o=add(g,new T.CylinderGeometry(.028,.028,.09,14),ME,[0,0,.045]);o.rotation.x=PI/2;add(g,new T.TorusGeometry(.055,.014,10,24),ME,[0,0,.03]);seg.push(g)}const bulb=ns(add(par,new T.SphereGeometry(.135,32,24),BU,[0,0,.17]));add(par,new T.TorusGeometry(.07,.02,12,28),ME,[0,0,.085]);
  // ноги
  const feet=[-1,1].map(s=>{const g=new T.Group();g.position.set(s*.5,0,0);root.add(g);add(g,sb([.27,.34,.18],3,24),D,[0,-.06,.13]);add(g,sb([.29,.37,.075],4,24),RU,[0,-.07,-.02]);return g});
  const sc=document.createElement('canvas');sc.width=sc.height=128;const sx=sc.getContext('2d'),sg=sx.createRadialGradient(64,64,4,64,64,64);sg.addColorStop(0,'rgba(12,5,10,.85)');sg.addColorStop(.45,'rgba(12,5,10,.5)');sg.addColorStop(1,'rgba(12,5,10,0)');sx.fillStyle=sg;sx.fillRect(0,0,128,128);const sm_=new T.MeshBasicMaterial({map:new T.CanvasTexture(sc),transparent:true,depthWrite:false}),shad=[[-.5,-.06,.85,1.0],[.5,-.06,.85,1.0],[0,.05,2.7,1.8]].map(a=>{const m=new T.Mesh(new T.PlaneGeometry(a[2],a[3]),sm_);m.position.set(a[0],a[1],-.098);root.add(m);return m});
  // руки
  const arms=[-1,1].map(s=>{add(bd,new T.SphereGeometry(.13,24,18),ME,[s*1.16,-.14,.66]);const tube=new T.Mesh(new T.BufferGeometry(),RU);tube.castShadow=true;root.add(tube);const h=new T.Group();root.add(h);add(h,sb([.155,.15,.155],2,24),Bm);const f=[-1,0,1].map(k=>{const g=new T.Group();g.position.set(k*.085,-.02,.09);g.rotation.y=k*.32;h.add(g);add(g,new T.CapsuleGeometry(.047,.10,8,14).rotateX(PI/2),D,[0,0,.07]);return g});const th=new T.Group();th.position.set(-s*.12,-.03,.0);th.rotation.y=-s*1.15;h.add(th);add(th,new T.CapsuleGeometry(.045,.07,8,14).rotateX(PI/2),D,[0,0,.06]);
    return{s,tube,h,f,th,p:new Sp3(V(...RREST),1.9,.62),r:[new Sp(PI,2,.7),new Sp(0,2,.7)],c:[0,0,0].map(()=>new Sp(.6,3,.8))}});
  const st={x:new Sp(0,1.3,.5),y:new Sp(0,1.3,.5),z:new Sp(0,1.3,.5),h:new Sp(0,2.2,.4),ax:new Sp(0,2.6,.16),ay:new Sp(0,2.6,.16),gx:new Sp(0,7,.9),gy:new Sp(0,7,.9),o:new Sp(0,14,.9),w:new Sp(.15,14,.9),e:{}},bl=blinks(17),gz=gaze(31);let px=0,pz=0,Sm=0;
  function step(t,l,r,on){
    const lt=t-l.t0,talk=on&&t>=l.t0&&t<=l.t1,b=on?beat(l,t):0,md=mood(l,t),e={};for(const k of['sm','br','arc','ask','big','sq','sad','win','lx','ly']){const a=REM[md.a][k]||0,c=REM[md.b][k]||0;(st.e[k]=st.e[k]||new Sp(a,4,.75)).to(a+(c-a)*md.k);e[k]=st.e[k].x}
    const amp=talk?cl(r/.14):0,by=sin(t*2*PI/2.6),pop=lt>=0&&lt<.25?.10:0;
    const h=st.h.to(.035*by+.07*b+pop+.02*amp),rx=st.x.to(.05*b-.02+.025*wob(t*1.3,1)+(e.sad>.5?.06:0)),ry=st.y.to(.06*wob(t*1.1,2)+.05*e.ask),rz=st.z.to(.16*wob(t*.9,3)+(l.ges==='point'?.08:0));
    body.position.z=h;body.rotation.set(rx,ry,rz);const s=1+.9*(h-.03)*.18;bd.scale.set(2-s-0,2-s,s);
    feet.forEach((f,i)=>{const tap=i&&sin(t*.8)>.35?max(0,sin(t*2*PI*1.6)):0;f.rotation.x=-.22*tap;f.position.z=.03*tap;f.rotation.z=.05*wob(t*.7,i)});
    disc.forEach((g,i)=>{g.rotation.y=.9*wob(t*.9,i)+.5*b});led.forEach((o,i)=>o.material.emissiveIntensity=.35+.75*(sin(t*(4+i)+i*2)>0?1:0));
    // антенна отстаёт от корпуса
    const vx=(rz-px)/dt,vy=(ry-pz)/dt;px=rz;pz=ry;const ax=st.ax.to(-ry*1.2-vy*.35+.05*wob(t*2,5)),ay=st.ay.to(-rx*1.5-.25*b+.05*wob(t*2.3,6));seg.forEach(g=>g.rotation.set(ay*.35,ax*.35+vx*.02,0));BU.emissiveIntensity=.85+.5*amp+.15*sin(t*5);bulb.scale.setScalar(1+.07*amp);
    // лицо
    const g=gz(t),lx=st.gx.to(cl(g[1]*.5+e.lx,-1,1)),ly=st.gy.to(cl(g[2]*.4+e.ly,-1,1)),bk=bl(t);face.position.set(lx*.07,0,ly*.05);
    for(const q of eyes){const wn=q.s>0?e.win:0,ar=max(e.arc,wn),sc=(1+.22*e.big+.05*b)*(1-.45*e.sq)*(1-ar)*(1-.93*bk);q.e.visible=ar<.92;q.e.scale.set(1+.08*e.big+.12*bk,1,max(.05,sc));q.a.visible=ar>.4;q.a.scale.set(1,1,cl((ar-.4)/.5,.05));q.a.position.z=-.03;
      q.b.position.z=.30+.075*(e.br+.6*b)+(q.s>0?.07*e.ask:-.03*e.ask);q.b.rotation.y=q.s*(.30*e.sad-.22*max(0,-e.br))-(q.s>0?.10*e.ask:0);q.c.scale.setScalar(1+.25*max(0,e.sm)*(e.arc+.4));q.g.position.x=q.s*.40}
    const mo=mouth(l,t,on?r:0),O=st.o.to(cl(mo.a*1+mo.o*.8+mo.e*.6+mo.i*.35+mo.u*.5-mo.press*.3)),Wd=st.w.to(.145+.045*mo.i+.03*mo.e-.06*mo.o-.09*mo.u+.02*max(0,e.sm));mth.visible=O>.10;mth.scale.set(Wd,1,.028+.115*O);tong.visible=O>.35;tong.scale.set(Wd*.58,1,.05*O);tong.position.z=.77-.07*O;smile.visible=O<=.10;Sm=e.sm;
    // руки
    const ge=on&&lt>-.12&&t<l.t1+.02?(RG[l.ges]||(()=>({})))(t):{};body.updateMatrix();bd.updateMatrix();
    for(const a of arms){const q=ge[a.s>0?'L':'R'],i=a.s>0?0:3,p=q?q.p:RREST,w=a.p.to(V(p[0]+.03*wob(t*1.4,i+7),p[1]+(q?-.06*b:0),p[2]+.03*wob(t*1.6,i+8)+(q?.08*b:.02*by)));a.now=w;const rr=q?q.r:[PI-.25,.15];a.h.rotation.set(-a.r[1].to(rr[1]*-1+.0),a.s*a.r[0].to(rr[0]+.10*wob(t*2,i)),0);
      const n=q?(q.n||3):3;a.f.forEach((f,j)=>{const on_=n===3||(n===1&&j===1)||(n===2&&j>0),c=a.c[j].to(on_?(q?.05:.45)+.10*wob(t*2.2,j+i):2.1);f.rotation.x=c;f.scale.z=c>1.2?.75:1});a.th.rotation.x=.3*(n<3?1:0)}
  }
  function skin(){
    const q=new T.QuadraticBezierCurve3(V(-.16,-.95,.79+.03*Sm),V(0,-.965,.79-.13*Sm),V(.16,-.95,.79+.03*Sm));smile.geometry.dispose();smile.geometry=new T.TubeGeometry(q,24,.024,10);
    root.updateMatrixWorld(true);const M=root.matrixWorld.clone().invert().multiply(bd.matrixWorld);
    for(const a of arms){const A=V(a.s*1.16,-.14,.66).applyMatrix4(M),B=A.clone().add(V(a.now.x*a.s,a.now.y,a.now.z)),m=A.clone().lerp(B,.5).add(V(a.s*.20,.06,-.16)),c=new T.CatmullRomCurve3([A,A.clone().lerp(m,.55).add(V(a.s*.06,0,0)),m,B.clone().lerp(m,.4),B]);a.h.position.copy(B);a.tube.geometry.dispose();a.tube.geometry=new T.TubeGeometry(c,40,.072,14)}
  }
  return{S,C,step,skin}
}
// ---------- запуск ----------
let rd,A,buf,W,H;
window.setup=async(tl,w,h)=>{TL=tl;W=w;H=h;plan(TL.lines);rd=new T.WebGLRenderer({antialias:true,alpha:true,preserveDrawingBuffer:true});rd.setPixelRatio(1);rd.setSize(w,h,false);rd.setClearColor(0,0);rd.shadowMap.enabled=true;rd.shadowMap.type=T.PCFSoftShadowMap;document.body.appendChild(rd.domElement);A={human:await girl(),robot:robot(rd)};buf=new Uint8Array(w*h*4);return TL.lines.map(l=>[l.who,l.emo.join('>'),l.ges])};
const at=t=>{let i=0;TL.lines.forEach((l,j)=>{if(t>=l.t0-.12)i=j});return TL.lines[i]};
function sim(n){const t=n/F,l=at(t),r=TL.rms[min(n,TL.rms.length-1)];for(const w of['human','robot']){const o=l.who===w?l:TL.lines.find(x=>x.who===w&&x.t0>t)||TL.lines.filter(x=>x.who===w).pop();if(!o)continue;A[w].step(t,o,o===l?r:0,o===l)}return l.who}
const PR=[];window.run=async(a,b,list)=>{let q=Promise.resolve(),T0=performance.now(),ts=0,k2=0;const bA=new Uint8Array(buf.length),bB=new Uint8Array(buf.length);for(let n=0;n<b;n++){const w=sim(n);if(n<a||(list&&!list.includes(n)))continue;if(!ts)ts=performance.now()-T0;const x=A[w];const a0=performance.now();x.skin();rd.render(x.S,x.C);const g=rd.getContext();const y0=w==='robot'?floor(H*.30):0,yh=w==='robot'?floor(H*.45):floor(H*.80);g.readPixels(0,y0,W,yh,g.RGBA,g.UNSIGNED_BYTE,buf);const a1=performance.now();if(list)await q;PR.push([w[0],a1-a0|0,performance.now()-a1|0]);await q;const c=k2++%2?bA:bB;const z=W*yh*4;c.set(buf.subarray(0,z));q=fetch('/f?'+y0+','+yh,{method:'POST',body:c.subarray(0,z)}).then(r=>r.text())}await q;return[ts|0,performance.now()-T0|0,JSON.stringify(PR)]};
