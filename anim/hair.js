// Волосы: направляющие цепочки с физикой (вес, инерция, столкновения) и ~10 тысяч тонких волосков на видеокарте
import * as T from 'three';
const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z),{sin,cos,PI,min,max,abs,floor}=Math,cl=(x,a=0,b=1)=>min(b,max(a,x)),sm=x=>{x=cl(x);return x*x*(3-2*x)};
const rng=s=>()=>{s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
export function makeHair({G,RB,hairVerts,bodyVerts,bust,sun}){
  const R=rng(7),head=RB('head'),chest=RB('upperChest')||RB('chest'),c0=V(0,1.60,-.012),NN=18,UP=40;
  const inv=()=>G.matrixWorld.clone().invert(),mat=b=>inv().multiply(b.matrixWorld);
  // форма головы по исходной причёске: полярная карта радиусов
  const NF=72,NT=30,rad=new Float32Array(NF*NT);for(const p of hairVerts){if(p.y<1.48)continue;const d=p.clone().sub(c0),r=d.length(),th=Math.acos(d.y/r),f=(Math.atan2(d.x,d.z)+2*PI)%(2*PI),i=floor(f/2/PI*NF)%NF,j=min(NT-1,floor(th/(PI*.6)*NT));rad[j*NF+i]=max(rad[j*NF+i],r)}
  for(let k=0;k<10;k++){const o=rad.slice();for(let j=0;j<NT;j++)for(let i=0;i<NF;i++){let s=0,n=0;for(let a=-1;a<2;a++)for(let b=-1;b<2;b++){const jj=j+a;if(jj<0||jj>=NT)continue;const v=o[jj*NF+(i+b+NF)%NF];if(v){s+=v;n++}}if(n&&(!o[j*NF+i]||k>3))rad[j*NF+i]=o[j*NF+i]?max(o[j*NF+i]*.5+s/n*.5,s/n):s/n}}
  const Rr=(f,th)=>{const a=((f/2/PI*NF-.5)%NF+NF)%NF,b=cl(th/(PI*.6)*NT-.5,0,NT-1.001),i=floor(a),j=floor(b),u=a-i,w=b-j,g=(j,i)=>rad[j*NF+i%NF]||.12;return(g(j,i)*(1-u)+g(j,i+1)*u)*(1-w)+(g(j+1,i)*(1-u)+g(j+1,i+1)*u)*w};
  const on=(f,th,e)=>{const r=Rr(f,th)+e;return V(sin(th)*sin(f)*r,cos(th)*r,sin(th)*cos(f)*r).add(c0)};
  // рельеф тела спереди и сзади
  const bx=x=>cl(floor((x+.3)/.6*48),0,47),by=y=>cl(floor((y-.95)/.5*40),0,39),fz=new Float32Array(1920).fill(-9),bz=new Float32Array(1920).fill(9);for(const p of bodyVerts){if(p.y<.95||p.y>1.45||abs(p.x)>.3)continue;const k=by(p.y)*48+bx(p.x);fz[k]=max(fz[k],p.z);bz[k]=min(bz[k],p.z)}
  const near=(m,x,y,s)=>{let b=s>0?-9:9;for(let j=-1;j<2;j++)for(let i=-1;i<2;i++){const v=m[cl(by(y)+j,0,39)*48+cl(bx(x)+i,0,47)];b=s>0?max(b,v):min(b,v)}return abs(b)>8?0:b};
  // направляющие
  const guides=[];const resample=P=>{const L=[0];for(let i=1;i<P.length;i++)L.push(L[i-1]+P[i].distanceTo(P[i-1]));const o=[],S=L[L.length-1];let k=0;for(let i=0;i<NN;i++){const s=S*i/(NN-1);while(k<P.length-2&&L[k+1]<s)k++;o.push(P[k].clone().lerp(P[k+1],(s-L[k])/(L[k+1]-L[k]||1)))}return{o,S}};
  const add=(P,grp,onh)=>{const{o,S}=resample(P);guides.push({grp,rest:o,seg:S/(NN-1),hold:onh/S*(NN-1)})};
  const D=PI/180,len=P=>{let s=0;for(let i=1;i<P.length;i++)s+=P[i].distanceTo(P[i-1]);return s};
  const NB=24;for(let i=0;i<NB;i++){const u=i/(NB-1)*2-1,f=u*60*D,ye=1.583-.016*u*u+(i%3-1)*.004,P=[];for(let k=0;k<=40;k++){const th=(4+k*2.6)*D,p=on(f+.05*sin(k*.12)*Math.sign(u||1),th,.007);if(p.y<ye)break;P.push(p)}add(P,0,len(P)*.72)}
  for(const s of[1,-1]){const NS=16;for(let i=0;i<NS;i++){const q=i/(NS-1),f=s*(50+58*q)*D,P=[];for(let k=0;k<=22;k++)P.push(on(f,(4+k*4.1)*D,.008));const h=len(P),p0=P[P.length-1],yb=1.09+.07*R(),xt=s*(.074+.080*q),wv=R()*6;for(let k=1;k<=26;k++){const t=k/26,y=p0.y+(yb-p0.y)*t,e=sm((p0.y-y)/.20),x=p0.x+(xt-p0.x)*e+.006*sin(wv+t*8)*t;let z=p0.z;if(y<1.45)z=max(near(fz,x,y,1),.03)+.014+.010*(i%3);else z=p0.z+(.050-p0.z)*sm((p0.y-y)/.15);P.push(V(x,y,z))}
    for(let k=24;k<P.length-1;k++)P[k].z=(P[k-1].z+2*P[k].z+P[k+1].z)/4;add(P,s>0?1:2,h)}}
  const NK=34;for(let i=0;i<NK;i++){const q=i/(NK-1),f=(100+160*q)*D,P=[];for(let k=0;k<=22;k++)P.push(on(f,(4+k*4.1)*D,.007));const h=len(P),p0=P[P.length-1],yb=1.02+.07*R(),wv=R()*6;for(let k=1;k<=26;k++){const t=k/26,y=p0.y+(yb-p0.y)*t,x=p0.x*(1+.45*Math.pow(t,.8))+.008*sin(wv+t*7)*t;P.push(V(x,y,min(p0.z-.05*t,y<1.45?near(bz,x,y,-1)-.02:p0.z)-.01*(i%2)))}add(P,3,h)}
  const N=guides.length,hi=mat(head).invert(),ci=mat(chest).invert();
  for(const g of guides){g.lh=g.rest.map(p=>p.clone().applyMatrix4(hi));g.lc=g.rest.map(p=>p.clone().applyMatrix4(ci));g.x=g.rest.map(p=>p.clone());g.o=g.rest.map(p=>p.clone())}
  // столкновения: капсулы на костях
  const cap=(b1,p1,b2,p2,r)=>({a:[b1,p1.applyMatrix4(mat(b1).invert())],b:[b2,p2.applyMatrix4(mat(b2).invert())],r}),wp=b=>b.getWorldPosition(V()).applyMatrix4(inv()),CO=[];
  CO.push(cap(head,V(0,1.605,-.01),head,V(0,1.60,-.01),.098),cap(RB('neck'),wp(RB('neck')),head,wp(head),.042),cap(RB('leftShoulder'),V(.02,1.375,-.01),RB('leftUpperArm'),wp(RB('leftUpperArm')),.050),cap(RB('rightShoulder'),V(-.02,1.375,-.01),RB('rightUpperArm'),wp(RB('rightUpperArm')),.050),cap(RB('spine'),V(0,1.12,0),chest,V(0,1.31,0),.078));
  for(const s of[1,-1])CO.push(cap(chest,V(s*.062,1.285,.075),chest,V(s*.055,1.30,.065),.062));
  for(const s of['left','right'])CO.push(cap(RB(s+'UpperArm'),wp(RB(s+'UpperArm')),RB(s+'LowerArm'),wp(RB(s+'LowerArm')),.046),cap(RB(s+'LowerArm'),wp(RB(s+'LowerArm')),RB(s+'Hand'),wp(RB(s+'Hand')),.042));
  let first=true;const d=V(),q=V(),ab=V();
  function sub(h,t,hm,cm,K){
    const gx=1.0*(sin(t*.9)+.6*sin(t*2.1+1)),gz=.45*sin(t*1.3);
    guides.forEach((g,gi)=>{const w=.8+.4*sin(gi*1.7+t*1.6);for(let i=0;i<NN;i++){const x=g.x[i],o=g.o[i],T_=i/(NN-1);const A=q.copy(g.lh[i]).applyMatrix4(hm);if(i<=g.hold-(g.grp?1:0)){o.copy(x);x.copy(A);continue}
        const b=sm((i-g.hold)/(NN-g.hold)*1.6);const Z=d.copy(g.lc[i]).applyMatrix4(cm);A.lerp(Z,g.grp?b:0);
        const vx=(x.x-o.x)*.978,vy=(x.y-o.y)*.978,vz=(x.z-o.z)*.978;o.copy(x);x.x+=vx+gx*w*T_*h*h;x.y+=vy-9.8*h*h*(g.grp?1:.25);x.z+=vz+gz*w*T_*h*h;x.lerp(A,g.grp?.030*(1-.72*b)+(g.grp===3?.004:.006):.16)}
      for(let it=0;it<8;it++){for(let i=1;i<NN;i++){const a=g.x[i-1],b=g.x[i];d.copy(b).sub(a);const L=d.length()||1e-6,e=(L-g.seg)/L,fa=i-1<=g.hold-(g.grp?1:0);if(i<=g.hold-(g.grp?1:0))continue;if(fa)b.addScaledVector(d,-e);else{a.addScaledVector(d,e*.5);b.addScaledVector(d,-e*.5)}}
        if(g.grp&&it%2)for(let i=max(1,Math.ceil(g.hold));i<NN;i++){const x=g.x[i];for(const k of K){ab.copy(k.B).sub(k.A);d.copy(x).sub(k.A);const s=cl(d.dot(ab)/(ab.lengthSq()||1e-9));d.addScaledVector(ab,-s);const L=d.length(),r=k.r+.008+(gi%3)*.004;if(L<r&&L>1e-6){x.addScaledVector(d,(r-L)/L);const f=.25;g.o[i].lerp(x,f)}}}}
    })}
  function step(t,dt){const hm=mat(head),cm=mat(chest),K=CO.map(k=>({A:k.a[1].clone().applyMatrix4(mat(k.a[0])),B:k.b[1].clone().applyMatrix4(mat(k.b[0])),r:k.r})),n=first?90:2;
    if(!step.hm){step.hm=hm.clone();step.cm=cm.clone()}
    for(let s=1;s<=n;s++){if(first)sub(dt/2,0,hm,cm,K);else{const a=s/n,mx=(p,c)=>{const m=new T.Matrix4();for(let i=0;i<16;i++)m.elements[i]=p.elements[i]*(1-a)+c.elements[i]*a;return m};sub(dt/2,t,mx(step.hm,hm),mx(step.cm,cm),K)}}
    step.hm=hm;step.cm=cm;first=false;U.uC.value.copy(c0).applyMatrix4(hi).applyMatrix4(hm)}
  // текстура с формой цепочек
  const data=new Float32Array(N*UP*4),tx=new T.DataTexture(data,UP,N,T.RGBAFormat,T.FloatType);tx.minFilter=tx.magFilter=T.NearestFilter;
  const c4=(a,b,c,d,t)=>.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t*t*t);
  function upload(){guides.forEach((g,k)=>{for(let j=0;j<UP;j++){const u=j/(UP-1)*(NN-1),i=min(NN-2,floor(u)),f=u-i,P=m=>g.x[cl(m,0,NN-1)],a=P(i-1),b=P(i),c=P(i+1),e=P(i+2),z=(k*UP+j)*4;data[z]=c4(a.x,b.x,c.x,e.x,f);data[z+1]=c4(a.y,b.y,c.y,e.y,f);data[z+2]=c4(a.z,b.z,c.z,e.z,f)}});tx.needsUpdate=true}
  // волоски
  const SEG=22,base=new T.InstancedBufferGeometry(),bp=[],ix=[];for(let j=0;j<=SEG;j++)for(const s of[-1,1])bp.push(s,j/SEG,0);for(let j=0;j<SEG;j++){const a=j*2;ix.push(a,a+1,a+2,a+1,a+3,a+2)}
  base.setAttribute('position',new T.Float32BufferAttribute(bp,3));base.setIndex(ix);const A1=[],A2=[],A3=[];
  const pairs={};for(let i=0;i<N-1;i++)if(guides[i].grp===guides[i+1].grp)(pairs[guides[i].grp]=pairs[guides[i].grp]||[]).push(i);
  const put=(grp,n)=>{const lays=Array.from({length:n},()=>Math.pow(R(),.7)).sort((a,b)=>b-a);for(let k=0;k<n;k++){const p=pairs[grp],i=p[floor(R()*p.length)],lay=lays[k],long=grp?1:0;A1.push(i,i+1,R(),grp);A2.push(lay,R(),R(),grp?1-.16*R()*R():1-.10*R());A3.push(R()<.045?1:0,R()*2-1,grp?(R()<.5?0:.16*R()):.14*R()*R(),R()*6.28)}};
  put(0,1700);put(1,2000);put(2,2000);put(3,2200); // ближние первыми: закрытые волоски видеокарта пропускает
  base.setAttribute('a1',new T.InstancedBufferAttribute(new Float32Array(A1),4));base.setAttribute('a2',new T.InstancedBufferAttribute(new Float32Array(A2),4));base.setAttribute('a3',new T.InstancedBufferAttribute(new Float32Array(A3),4));base.instanceCount=A1.length/4;
  const C=h=>new T.Color(h),U={uG:{value:tx},uC:{value:c0.clone()},uL:{value:sun.position.clone().normalize()},uN:{value:N},c1:{value:C('#f9e8cf')},c2:{value:C('#f9cfd0')},c3:{value:C('#f283b0')}};
  const m=new T.ShaderMaterial({uniforms:U,side:T.DoubleSide,vertexShader:`
uniform sampler2D uG;uniform vec3 uC;attribute vec4 a1,a2,a3;varying vec3 vT,vW,vN;varying vec4 vI;varying float vG,vY;
vec3 S(float g,float u){float x=clamp(u,0.,1.)*${UP-1}.;float i=min(floor(x),${UP-2}.);vec3 a=texelFetch(uG,ivec2(int(i),int(g)),0).xyz,b=texelFetch(uG,ivec2(int(i)+1,int(g)),0).xyz;return mix(a,b,x-i);}
vec3 P(float u){float w=mix(a1.z,.5+(a1.z-.5)*.42,smoothstep(.5,1.,u));vec3 p=mix(S(a1.x,u),S(a1.y,u),w);vec3 c=vec3(uC.x,min(p.y,uC.y),uC.z);vec3 n=normalize(p-c+vec3(1e-5));float lg=step(.5,a1.w);
 float th=mix(.004,.013*smoothstep(.0,.45,u)+.004,lg)*(1.-.45*smoothstep(.75,1.,u));p+=n*(a2.x-.35)*th;vec3 s=normalize(cross(n,vec3(0,1,0)));
 float fr=u*u*(.0022+.010*a3.x);p+=s*(sin(u*9.+a3.w)*fr+a3.y*.0035*u)+n*cos(u*7.+a3.w*1.7)*fr*.7;p+=n*.006*a3.x*smoothstep(.1,.6,u);return p;}
void main(){float u=mix(a3.z,a2.w,position.y);vec3 p=P(u),q=P(u+.02),o=P(u-.02);vec3 t=normalize(q-o+vec3(0,-1e-6,0));vec4 w=modelMatrix*vec4(p,1.);vec3 v=normalize(cameraPosition-w.xyz);vec3 tw=normalize(mat3(modelMatrix)*t);
 vec3 sd=normalize(cross(tw,v));float wd=(.00068+.00060*a2.y)*(a1.w>2.5?1.25:1.)*(1.-.8*smoothstep(.8,1.,position.y))*(.35+.65*smoothstep(0.,.08,position.y));w.xyz+=sd*position.x*wd;vec3 c=vec3(uC.x,min(p.y,uC.y),uC.z);vN=normalize(mat3(modelMatrix)*(p-c));vT=tw;vW=w.xyz;vI=vec4(a2.x,a2.y,a2.z,u);vG=a1.w;vY=p.y-uC.y;gl_Position=projectionMatrix*viewMatrix*w;}`,
  fragmentShader:`uniform vec3 uL,c1,c2,c3;varying vec3 vT,vW,vN;varying vec4 vI;varying float vG,vY;
void main(){vec3 V=normalize(cameraPosition-vW),L=normalize(uL),T=normalize(vT),N=normalize(vN);float g=smoothstep(-.02,-.24,vY),g2=smoothstep(-.20,-.50,vY);vec3 c=mix(mix(c1,c2,g),c3,g2);if(vG<.5)c=mix(c1,c2,.35*smoothstep(.6,1.,vI.w));
 c*=.86+.22*vI.y;c=mix(c,c*c,.30*(1.-vI.x)+.10*step(.86,vI.z));float df=.70+.36*smoothstep(-.5,.8,dot(N,L));df*=mix(.70,1.04,smoothstep(0.,.55,vI.x));if(vG>2.5)df*=mix(1.,.74,smoothstep(-.02,-.10,vY));
 float sh=(vI.z-.5)*.16;vec3 H=normalize(L+V+vec3(0.,.35,0.));float a=dot(normalize(T+N*(.05+sh)),H),b=dot(normalize(T+N*(-.12+sh)),H);float s1=pow(max(0.,1.-a*a),150.),s2=pow(max(0.,1.-b*b),28.);float fc=smoothstep(-.1,.5,dot(N,V));
 vec3 o=c*df+vec3(1.,.97,.93)*s1*.34*fc+c*s2*.13*fc;float rim=pow(1.-abs(dot(N,V)),3.);o+=vec3(.55,.50,1.)*rim*.10;gl_FragColor=vec4(o,1.);
 #include <colorspace_fragment>
}`});
  const mesh=new T.Mesh(base,m);mesh.frustumCulled=false;G.add(mesh);return{step,upload,mesh,guides}
}
