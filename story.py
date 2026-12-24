#!/usr/bin/env python3
"""Рисованная история: stories/ID.json и stories/ID.js -> videos/s-ID.mp4 и build/s-ID/sheet.jpg. Запуск: .venv/bin/python story.py ID [blocks: объёмный блочный мир] [preview: только раскадровка]"""
import sys,os,json,subprocess,io,numpy as np,soundfile as sf
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
import make;from make import die,F
def words(l):
    """слова реплики с выделением и временем начала"""
    o=[];hl=False
    for w in l['text'].split():
        a=w.startswith('*') or hl
        if w.count('*')%2:hl=not hl
        x=w.replace('*','');o.append([x,bool(a or '*' in w),sum(c.isalnum() for c in x)])
    ph=[p for p in l['ph'] if p[2]!='_'];i=0
    for w in o:w.append(ph[min(i,len(ph)-1)][0]);i+=w[2]
    return o
def caps(L):
    C=[]
    for l in L:
        g=[];G=[]
        for w in words(l):
            if g and(len(g)>=4 or sum(len(x[0])+1 for x in g)+len(w[0])>24 or g[-1][0][-1] in '.!?:,'):G.append(g);g=[]
            g.append(w)
        if len(g)==1 and G and len(g[0][0])<5 and G[-1][-1][0][-1] not in '.!?:':G[-1]+=g
        elif g:G.append(g)
        for k,g in enumerate(G):
            s=[w[:2] for w in g];n=sum(len(w[0])+1 for w in s);r=[s]
            if n>15 and len(s)>1:
                j=min(range(1,len(s)),key=lambda j:abs(sum(len(w[0])+1 for w in s[:j])-n/2));r=[s[:j],s[j:]]
            C.append(dict(a=round(g[0][3]-.04,3) if k else l['t0']-.05,b=G[k+1][0][3]-.04 if k+1<len(G) else l['t1']+.15,rows=r))
    for a,b in zip(C,C[1:]):a['b']=min(a['b'],b['a'])
    return C
def sfx(kind,sr):
    t=lambda s:np.arange(int(s*sr))/sr
    if kind=='whoosh':
        x=t(.22);n=np.random.default_rng(1).normal(size=len(x));n=np.convolve(n,np.ones(9)/9,'same');return .10*n*np.sin(np.pi*x/.22)**2
    if kind=='beep':x=t(.16);return .13*np.sin(2*np.pi*1180*x)*np.exp(-x*14)
    if kind=='buzz':x=t(.42);return .10*np.tanh(3*np.sin(2*np.pi*128*x))*np.exp(-x*5)
    if kind=='ding':x=t(.8);return .12*(np.sin(2*np.pi*1318*x)+.5*np.sin(2*np.pi*1976*x))*np.exp(-x*6)
    if kind=='thud':x=t(.7);return .42*np.sin(2*np.pi*(62*x-22*x*x))*np.exp(-x*6)
    if kind=='pop':x=t(.14);return .16*np.sin(2*np.pi*(300*x+2600*x*x))*np.exp(-x*18)
    if kind=='click':x=t(.09);return .16*np.sin(2*np.pi*(900*x-3500*x*x))*np.exp(-x*40)
    if kind=='creak':x=t(.7);return .07*np.tanh(4*np.sin(2*np.pi*(95*x+18*np.sin(9*x))))*np.sin(np.pi*x/.7)**2*np.sin(2*np.pi*21*x)**2
    die('нет звука '+kind)
def dark(v,sr,joy=()):
    """тревожная музыка: низкий гул и редкая музыкальная шкатулка; joy=(с,по) весёлый кусок"""
    n=len(v);x=np.arange(n)/sr;z=.030*(np.sin(2*np.pi*55*x)+.7*np.sin(2*np.pi*82.4*x+np.sin(x*.7))+.4*np.sin(2*np.pi*110.6*x))*(.7+.3*np.sin(x*.9));b=.42;A=[440,523.3,659.3,622.3,523.3,440,415.3,493.9];J=[523.3,659.3,784,1046.5,880,784,659.3,784]
    for i in range(int(n/sr/b)):
        s=i*b;j=joy and joy[0]<=s<joy[1]
        if not j and i%2:continue
        f=(J if j else A)[(i if j else i//2)%8];m=min(int(1.6*sr),n-int(s*sr));y=np.arange(m)/sr;k=int(s*sr);z[k:k+m]+=(.040 if j else .032)*(np.sin(2*np.pi*f*y)+.35*np.sin(2*np.pi*f*2.76*y)*np.exp(-y*9))*np.exp(-y*3.2)
        if j and i%2==0:z[k:k+m]+=.05*np.sin(2*np.pi*(130.8 if i%4==0 else 196)*y)*np.exp(-y*7)
    h=int(.15*sr);r=np.sqrt(np.convolve(v[::h]**2,np.ones(3)/3,'same'));g=1-.45*np.clip(np.interp(np.arange(n),np.arange(len(r))*h,r)/.12,0,1);return v+z*g

def render(d,js,a,b,w=1080,ls=None):
    return ['node','story/render.cjs',d+'/tl.json',js,str(w),str(a),str(b)]+([','.join(map(str,ls))] if ls else [])
def sheet(d,js,ls,out,w=270,n=7):
    r=subprocess.run(render(d,js,0,0,540,ls),stdout=subprocess.PIPE)
    if r.returncode:die('рисование')
    J=[b'\xff\xd8'+x for x in r.stdout.split(b'\xff\xd8\xff')[1:]];J=[b'\xff\xd8\xff'+x[2:] for x in J];h=w*16//9
    S=Image.new('RGB',(n*w,(len(J)+n-1)//n*h))
    for k,x in enumerate(J):S.paste(Image.open(io.BytesIO(x)).resize((w,h)),(k%n*w,k//n*h))
    S.save(out,quality=90)
def main(i,pre=False,st=''):
    js=f'stories/{i}{st}.js';e=json.load(open(f'stories/{i}.json'));d='build/s-'+i;os.makedirs(d,exist_ok=True)
    if not(0<len(e['title'])<=100):die('title: от 1 до 100 знаков')
    if not((pre or os.environ.get('RESUME')) and os.path.exists(d+'/v.json')):  # RESUME=1: не озвучивать заново
        bad,_=make.voice(e,d)
        if bad:die(f'речь неразборчива в репликах {bad}')
        os.replace(d+'/tl.json',d+'/v.json');os.replace(d+'/mix.wav',d+'/m0.wav')
    T=json.load(open(d+'/v.json'));L=T['lines'];at=lambda l,a:max(0,L[l]['t0']-.10+a*(L[l]['t1']-L[l]['t0']))
    T['shots']=[dict(t=round(at(l,a),3) if k else 0,s=s) for k,(l,a,s) in enumerate(e['shots'])];T['caps']=caps(L);T['dur']+=.5;json.dump(T,open(d+'/tl.json','w'),ensure_ascii=False)
    if e.get('music')=='dark':
        v,sr=sf.read(d+'/voice.wav');sf.write(d+'/m0.wav',dark(v,sr,[at(l,0) for l in e.get('joy',[])]),sr)
    m,sr=sf.read(d+'/m0.wav');m=m if m.ndim==1 else m.mean(1);m=np.r_[m,np.zeros(int(.5*sr)+sr)]
    for k,t in [('whoosh',s['t']-.05) for s in T['shots'][1:]]+[(k,at(l,a)) for k,l,a in e.get('sfx',[])]:
        y=sfx(k,sr);q=int(t*sr);m[q:q+len(y)]+=y
    N=int(T['dur']*F);m=m[:int(N/F*sr)];sf.write(d+'/mix.wav',m*min(1,.95/abs(m).max()),sr)
    S=T['shots']+[dict(t=T['dur'])];ls=[int((a['t']+(b['t']-a['t'])*.72)*F) for a,b in zip(S,S[1:])];sheet(d,js,ls,d+'/sheet.jpg')
    if pre:return print(d+'/sheet.jpg',f"{T['dur']:.1f} с")
    n=(N+199)//200
    def seg(k):
        p=subprocess.Popen(render(d,js,k*200,min(N,k*200+200)),stdout=subprocess.PIPE)
        q=subprocess.run(f'ffmpeg -v error -y -f image2pipe -framerate {F} -c:v mjpeg -i - -an -c:v libx264 -preset medium -crf 17 -pix_fmt yuv420p -colorspace bt709 {d}/p{k}.mp4'.split(),stdin=p.stdout);return p.wait()==0 and q.returncode==0
    with ThreadPoolExecutor(3 if st else 4) as x:
        if not all(x.map(seg,range(n))):die('сборка кадров')
    open(d+'/l.txt','w').write(''.join(f"file 'p{k}.mp4'\n" for k in range(n)));o=f"videos/s-{i}{st.replace('.','-')}.mp4"
    subprocess.run(f'ffmpeg -v error -y -f concat -i {d}/l.txt -i {d}/mix.wav -c:v copy -c:a aac -b:a 192k -af loudnorm=I=-14:TP=-1.5 -ar 48000 -movflags +faststart -shortest {o}'.split(),check=True)
    print(o,round(os.path.getsize(o)/1e6,1),'МБ')
if __name__=='__main__':main(sys.argv[1],'preview' in sys.argv,'.blocks' if 'blocks' in sys.argv else '')
