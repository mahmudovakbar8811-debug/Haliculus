#!/usr/bin/env python3
"""episodes/ID.json -> videos/ID.mp4 и build/ID/sheet.jpg. Запуск: .venv/bin/python make.py ID"""
import sys,os,json,re,math,subprocess,difflib,hashlib,numpy as np,cv2,soundfile as sf
from concurrent.futures import ThreadPoolExecutor
from threading import Semaphore
from types import SimpleNamespace
from PIL import Image,ImageDraw,ImageFont
os.chdir(os.path.dirname(os.path.abspath(__file__)))
W,H,F,CW,CH=1080,1920,30,940,440   # макет в координатах 1080x1920
CH_N=110                            # кадров в куске: каждый кусок рисует свежий браузер, чтобы не копилась память
NP=3                                # сборщиков кадров сразу (около 2,5 ГБ памяти на каждого)
K=4/3;OW,OH=1440,2560               # настоящий размер кадра
px=lambda v:int(round(v*K))
INK,MINT,TEAL,OR,CR,MUT=(24,27,43),(70,214,178),(63,199,164),(255,167,92),(255,251,240),(110,114,140)
CARDS={'split':('left','right'),'list':('title','items'),'check':('title','items'),'terminal':('lines',),'big':('value','label'),'chat':('prompt',),'compare':('left','right','left_items','right_items'),'wave':('title',),'render':()}
def die(s):sys.exit('ОШИБКА: '+s)
EMO={'human':'happy joy think surprised doubt sad wink shy pout smug'.split(),'robot':'happy joy think surprised doubt sad wink'.split()}
GES={'human':'wag hair clap open shrug point wave chin fists hands cross cheeks'.split(),'robot':'open open2 shrug point wave hands count1 count2 count3'.split()}
def load_ep(i):
    e=json.load(open(f'episodes/{i}.json'));c=None
    if not(0<len(e['title'])<=100):die('title: от 1 до 100 знаков')
    if not e.get('description'):die('нет description')
    for n,l in enumerate(e['lines']):
        if l['who'] not in('human','robot'):die(f'реплика {n}: who')
        for x in([l['emo']] if isinstance(l.get('emo'),str) else l.get('emo') or []):
            if x not in EMO[l['who']]:die(f'реплика {n}: эмоция {x}')
        if l.get('ges') and l['ges'] not in GES[l['who']]:die(f"реплика {n}: жест {l['ges']}")
        if '\u0301' not in l.get('say',''):print(f'!! реплика {n}: нет ударений, запустите stress.py')
        if l.get('card'):
            c=l['card'];t=c.get('type')
            if t not in CARDS:die(f'реплика {n}: тип карточки {t}')
            for k in CARDS[t]:
                if k not in c:die(f'реплика {n}: в карточке нет {k}')
        if not c:die('у первой реплики должна быть карточка')
        l['_c']=c
    return e
# ---------- голос ----------
def align(y,sr,x):
    """где в записи звучит каждая буква: [[начало, конец, звук, громкость], ...] в секундах"""
    C={**dict.fromkeys('аяоёуюиыэе','v'),**dict.fromkeys('сзшжщчцфх','f'),**dict.fromkeys('птк','s'),**dict.fromkeys('бвгдлмнрй','n')};S=[]
    for c in x.lower().replace('*','').replace('\u0301',''):
        k=C.get(c) or ('p' if c in '.,:!?;—–' else 'n' if c.isalnum() else None)
        if k and not(k=='p' and S and S[-1][1]=='p'):S.append((c if k!='p' else '_',k))
    while S and S[-1][1]=='p':S.pop()
    h=sr//100;w=h*3;T=max(1,(len(y)-w)//h);fr=np.stack([y[i*h:i*h+w] for i in range(T)])*np.hanning(w);P=abs(np.fft.rfft(fr))**2;q=np.fft.rfftfreq(w,1/sr)
    E=np.log10(P.sum(1)+1e-9);lo,hi=np.percentile(E,5),np.percentile(E,92);e=((E-max(lo,hi-4))/(hi-max(lo,hi-4)+1e-6)).clip(0,1);r=(P[:,q>3800].sum(1)/(P.sum(1)+1e-9)).clip(0,1)**.5;N=len(S)
    if N<2 or T<N+2:return [[i*len(y)/sr/N,(i+1)*len(y)/sr/N,c,1] for i,(c,_) in enumerate(S)]
    K={'v':(1-e)*2.2+r*1.6,'f':(1-r)*1.5+e*.2,'s':e*1.3,'n':abs(e-.6)*1.2+r*1.2,'p':e*3.5};wt=np.array([{'v':1.5,'f':1.15,'s':.95,'n':.8,'p':0}[k] for _,k in S])
    # длительности: у каждого звука есть обычная длина, отклоняться от неё «дорого»; тишина достаётся паузам
    M=60;q=e<.12;sil=0;i=0
    while i<T:
        j=i
        while j<T and q[j]:j+=1
        if j-i>=12:sil+=j-i
        i=max(j,i+1)
    sc=max(3,T-sil)/max(wt.sum(),1);ds=np.arange(1,M+1);G=np.full(T+1,1e9);G[0]=0;B=[]
    for n,(_,k) in enumerate(S):
        cs=np.r_[0,np.cumsum(K[k])];dc=.004*ds if k=='p' else 2.2*np.log(ds/max(2.5,wt[n]*sc))**2+(ds<3)*2.
        H=np.full(T+1,1e9);A=np.zeros(T+1,int)
        for t in range(1,T+1):
            m=min(M,t);c=G[t-ds[:m]]+cs[t]-cs[t-ds[:m]]+dc[:m];j=int(c.argmin());H[t]=c[j];A[t]=t-ds[j]
        G=H;B.append(A)
    b=[0]*(N+1);b[N]=T
    for n in range(N-1,0,-1):b[n]=int(B[n][b[n+1]])
    return [[round((b[i]+(1 if i else 0))/100,3),round((b[i+1]+1)/100,3),k,round(float(e[b[i]:max(b[i]+1,b[i+1])].max()),2)] for i,(k,_) in enumerate(S)]
def soft(y,sr):
    """мягче и воздушнее: меньше резкости на 2,5-5 кГц, чуть больше верха"""
    f=np.fft.rfft(y);h=np.fft.rfftfreq(len(y),1/sr);g=-3.2*np.exp(-((np.log2(h+1)-np.log2(3500))/.55)**2)+2.5/(1+np.exp(-(h-8500)/900))+1*np.exp(-((np.log2(h+1)-np.log2(350))/.7)**2)
    return np.fft.irfft(f*10**(g/20),len(y)).astype('float32')
def pitch(y,up):
    if not up or not len(y):return y
    m=len(y)+8000;q=int(m/2**(up/12));f=np.fft.rfft(np.pad(y,4000));return (np.fft.irfft(f[:q//2+1],q)*q/m).astype('float32')
# голос героини из ElevenLabs. Ключ подставляет сеть облачной среды, в коде и в репозитории его нет
EL='https://api.elevenlabs.io/v1/';JESSICA='cgSgspJ2msm6clMCkdW9';ELSEM=Semaphore(2)
TAG={'happy':'sweetly, cheerful','joy':'giggles, delighted','think':'softly','surprised':'amazed, sweetly','doubt':'softly, curious','sad':'softly, sad','wink':'playfully, sweetly','shy':'shyly, sweetly','pout':'pouting, cute','smug':'playful, cute'}
ELUP,ELTEMPO=2,.98   # подъём тона в полутонах и темп: так голос милее
def el_req(l):
    x=(l.get('say') or l['text']).replace('*','');m=([l['emo']] if isinstance(l.get('emo'),str) else l.get('emo') or [''])[0]
    g=l.get('tone') or TAG.get(m)   # tone: свой тон реплики по-английски, иначе по первой эмоции
    return dict(text=(f'[{g}] ' if g else '')+x,model_id='eleven_v3',language_code='ru',voice_settings=dict(stability=.5))
def el_file(q,k):
    return 'build/el/'+hashlib.sha256((JESSICA+json.dumps(q,sort_keys=True,ensure_ascii=False)+str(k)).encode()).hexdigest()[:24]+'.mp3'
def el_say(l,k,sr):
    """реплика голосом Jessica; готовая запись берётся с диска, второй раз кредиты не тратятся"""
    q=el_req(l);p=el_file(q,k)
    if not os.path.exists(p):
        os.makedirs('build/el',exist_ok=True)
        with ELSEM:c=subprocess.run(['curl','-s','-m','90','-o',p+'.part','-w','%{http_code}','-H','Content-Type: application/json','-d',json.dumps(q),EL+f'text-to-speech/{JESSICA}?output_format=mp3_44100_128'],capture_output=True,text=True).stdout
        if c!='200':raise RuntimeError(f'ElevenLabs ответил {c}: '+open(p+'.part',errors='replace').read()[:200] if os.path.exists(p+'.part') else f'ElevenLabs ответил {c}')
        os.replace(p+'.part',p)
    ff=lambda a,b,**o:np.frombuffer(subprocess.run(['ffmpeg','-v','error',*a,'-ac','1','-ar',str(sr),*b,'-f','f32le','-'],capture_output=True,check=True,**o).stdout,'<f4').copy()
    y=pitch(ff(['-i',p],[]),ELUP)
    return ff(['-f','f32le','-ar',str(sr),'-ac','1','-i','-'],['-af',f'atempo={ELTEMPO/2**(ELUP/12):.4f}'],input=y.astype('<f4').tobytes())
def el_ok(L):
    """хватает ли уже оплаченных кредитов; если тариф разрешает доплату сверх лимита, не пользуемся"""
    need=sum(len(el_req(l)['text']) for l in L if l['who']=='human' and not os.path.exists(el_file(el_req(l),0)))
    if not need:return True
    try:u=json.loads(subprocess.run(['curl','-s','-m','30',EL+'user/subscription'],capture_output=True,text=True).stdout);left=u['character_limit']-u['character_count'];pay=u['can_extend_character_limit'] or u['allowed_to_extend_character_limit'] or u['max_credit_limit_extension']
    except Exception as x:print('!! ElevenLabs недоступен, голос запасной:',repr(x)[:150]);return False
    print(f'ElevenLabs: нужно {need}, осталось {left}')
    if u.get('tier')=='free':print('!! Платный тариф ElevenLabs закончился, голос запасной');return False
    if pay or left<need*1.5:print('!! ElevenLabs не используем (мало кредитов или включена доплата), голос запасной');return False
    return True
def voice(e,d):
    use=e.get('voice','jessica')=='jessica' and el_ok(e['lines'])
    if use:
        try:return voice_(e,d,True)
        except RuntimeError as x:
            if 'ElevenLabs' not in str(x):raise
            print('!!',x,'-> голос запасной для всего ролика')
    return voice_(e,d,False)
def voice_(e,d,jes):
    import sherpa_onnx as s
    m='.models/sherpa-onnx-supertonic-3-tts-int8-2026-05-11/';a='.models/sherpa-onnx-whisper-base/base-'
    SP={'robot':(5,1.05,0),'human':(4,1.0,3.2)}  # номер голоса, темп, подъём тона в полутонах
    L=e['lines'];n=lambda x:re.sub(r'[^а-яa-z0-9]','',re.sub(r'\b(ля|ла|да)([ ,.-]+\1)+\b','',x.lower().replace('\u0301','').replace('ё','е')))   # напев «ля-ля-ля» не сравниваем, только слова
    # голос героини: смесь трёх женских голосов, записан на место номера 4
    b=open(m+'voice.bin','rb').read();f=np.frombuffer(b[48:],'<f4').copy();h=np.frombuffer(b[:48],'<i8');c=int(h[0]*h[1]*h[2])
    for z in(f[:c].reshape(h[:3]),f[c:].reshape(h[3:])):z[4]=.45*z[0]+.30*z[1]+.25*z[3]
    open(d+'/voice.bin','wb').write(b[:48]+f.tobytes())
    # настроение -> прибавка тона, темп, громкость
    MOOD={'shy':(.3,.90,.80),'pout':(-.2,1.03,1.04),'joy':(.9,1.07,1.05),'surprised':(.8,1.05,1),'think':(0,.94,.92),'sad':(-.4,.90,.85),'doubt':(0,.97,.95),'smug':(.1,.96,.97),'wink':(.4,1,1)}
    mood=lambda l:MOOD.get(([l['emo']] if isinstance(l.get('emo'),str) else l.get('emo') or [''])[0],(0,1,1)) if l['who']=='human' else RMOOD.get(([l['emo']] if isinstance(l.get('emo'),str) else l.get('emo') or [''])[0],(0,1,1))
    RMOOD={'happy':(.2,1.02,1),'joy':(.6,1.05,1.03),'surprised':(.6,1.04,1),'think':(-.2,.95,.96),'doubt':(-.2,.96,.97),'sad':(-.6,.92,.92),'wink':(.3,1,1)}   # робот: те же приёмы, но слабее
    def work(k):
        t=s.OfflineTts(s.OfflineTtsConfig(model=s.OfflineTtsModelConfig(supertonic=s.OfflineTtsSupertonicModelConfig(duration_predictor=m+'duration_predictor.int8.onnx',text_encoder=m+'text_encoder.int8.onnx',vector_estimator=m+'vector_estimator.int8.onnx',vocoder=m+'vocoder.int8.onnx',tts_json=m+'tts.json',unicode_indexer=m+'unicode_indexer.bin',voice_style=d+'/voice.bin'),num_threads=1)))
        r=s.OfflineRecognizer.from_whisper(encoder=a+'encoder.int8.onnx',decoder=a+'decoder.int8.onnx',tokens=a+'tokens.txt',language='ru',num_threads=1);o={}
        for i in range(k,len(L),4):
            x=(L[i].get('say') or L[i]['text']).replace('*','');b=(-1,)
            J=jes and L[i]['who']=='human'
            for tr in range(2 if J else 3):
                g=s.GenerationConfig();g.sid,v0,up=SP[L[i]['who']];dm=mood(L[i]);v0*=dm[1]*e.get('tempo',1);up+=dm[0];g.speed=v0/2**(up/12);g.num_steps=16;g.extra['lang']='ru'
                if J:
                    if b[0]>=.85:break
                    y=el_say(L[i],tr,t.sample_rate);u=SimpleNamespace(sample_rate=t.sample_rate)
                else:u=t.generate(x,g);y=pitch(np.array(u.samples,dtype='float32'),up)
                if not len(y):continue
                q=r.create_stream();q.accept_waveform(u.sample_rate,y);r.decode_stream(q);h=q.result.text;v=difflib.SequenceMatcher(None,n(x),n(h)).ratio()
                if v>b[0]:b=(v,y,u.sample_rate,h)
            if b[0]<0:raise RuntimeError('пустой звук: '+x)
            o[i]=b
        return o
    A={}
    with ThreadPoolExecutor(4) as p:
        for o in p.map(work,range(4)):A.update(o)
    t=.35;au=[];bad=[]
    for i,l in enumerate(L):
        q,y,SR,h=A[i];k=np.where(abs(y)>.015)[0];y=y[max(0,k[0]-1200):k[-1]+3000];y=soft(y,SR) if l['who']=='human' else y;y=y*(.1*mood(l)[2]/np.sqrt(np.mean(y[abs(y)>.02]**2)))
        l['t0'],l['t1']=t,t+len(y)/SR;l['ph']=[[round(a+t,3),round(b+t,3),c,g] for a,b,c,g in align(y,SR,l.get('say') or l['text'])];au.append((t,y));t=l['t1']+.22
        print(('!! ' if q<.75 else '   ')+f'{q:.2f} {l["text"]} => {h}')
        if q<.75:bad.append(i)
    D=t+1;z=np.zeros(int(D*SR)+SR)
    for q,y in au:k=int(q*SR);z[k:k+len(y)]+=y
    z=z[:int(D*SR)];z*=.8/abs(z).max();sf.write(d+'/voice.wav',z,SR);sf.write(d+'/mix.wav',music(z,SR),SR)
    v=z;rms=[float(np.sqrt(np.mean(v[int(i/F*SR):int((i+1)/F*SR)]**2)+1e-9)) for i in range(int(D*F))]
    json.dump(dict(dur=D,lines=L,rms=rms),open(d+'/tl.json','w'),ensure_ascii=False);print(f'длина {D:.1f} с');return bad,D
def music(v,sr):
    n=len(v);y=np.zeros(n+sr*3);b=60/92;ch=[(57,60,64,67),(53,57,60,64),(48,55,60,64),(55,59,62,65)];rng=np.random.default_rng(1);i=0
    def note(t,m,d,a,h):
        k=int(t*sr)
        if k>=n:return
        x=np.arange(int(d*sr*3))/sr;f=440*2**((m-69)/12);s=sum(np.sin(2*np.pi*f*q*x)/q**2.2 for q in range(1,h+1))*np.exp(-x/d)*np.minimum(x/.006,1)*a;s=s[:len(y)-k];y[k:k+len(s)]+=s
    while i*b/2<n/sr:
        c=ch[(i//8)%4];note(i*b/2,c[[0,2,1,3,2,1,3,2][i%8]]+12,.28,.10,4)
        if i%8==0:note(i*b/2,c[0]-12,.9,.22,3)
        i+=1
    y=y[:n]/abs(y).max();env=np.convolve(abs(v),np.ones(8000)/8000,'same');return (v+y*(.17-.09*np.minimum(env/.05,1))*np.minimum(1,np.arange(n)[::-1]/(sr*.9))).clip(-1,1)
# ---------- картинка ----------
class Fo:
    def __init__(s,p,z):s.size=z;s.f=ImageFont.truetype(p,max(1,z*K))
    def getlength(s,t):return s.f.getlength(t)/K
class Dr:
    """ImageDraw, который принимает координаты макета и рисует в настоящем размере"""
    def __init__(s,im):s.d=ImageDraw.Draw(im)
    def _p(s,p):return [(x*K,y*K) for x,y in p] if isinstance(p[0],(tuple,list)) else [v*K for v in p]
    def _k(s,o):
        if 'width' in o:o['width']=px(o['width'])
        return o
    def rectangle(s,p,**o):s.d.rectangle(s._p(p),**s._k(o))
    def ellipse(s,p,**o):s.d.ellipse(s._p(p),**s._k(o))
    def polygon(s,p,**o):s.d.polygon(s._p(p),**s._k(o))
    def line(s,p,**o):s.d.line(s._p(p),**s._k(o))
    def rounded_rectangle(s,p,r,**o):s.d.rounded_rectangle(s._p(p),r*K,**s._k(o))
    def text(s,p,t,font,**o):s.d.text((p[0]*K,p[1]*K),t,font=font.f,**o)
fnt=lambda s,w='Bold':Fo(f'/usr/share/fonts/opentype/inter/Inter-{w}.otf',s)
mono=lambda s:Fo('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf',s)
ease=lambda x:1-(1-min(max(x,0),1))**3
def fit(t,w,s,k='Bold',f=None):
    f=f or (lambda z:fnt(z,k))
    while s>16 and f(s).getlength(t)>w:s-=1
    return f(s)
def base(c):
    im=Image.new('RGB',(px(CW),px(CH)),c);return im,Dr(im)
def ctr(d,x,y,t,f,c):d.text((x,y),t,font=f,fill=c,anchor='mm')
def crop(im,w,h,cy=.52):
    w,h=px(w),px(h)
    im=im.resize((w,int(im.height*w/im.width)),Image.LANCZOS);y=int(im.height*cy-h/2);return im.crop((0,y,w,y+h))
class R:
    def __init__(s,d):
        s.d=d;T=json.load(open(d+'/tl.json'));s.L=T['lines'];s.D=T['dur'];s.N=int(s.D*F);s.v,s.SR=sf.read(d+'/voice.wav')
        def ld(p):
            im=cv2.imread(f'assets/{p}.png',-1).astype(np.float32)/255
            if im.shape[2]==4:im[...,:3]*=im[...,3:]
            return cv2.resize(im,(OW,OH),interpolation=cv2.INTER_CUBIC).clip(0,1)
        s.BG={w:(ld(w+'_bg')[...,:3]*255).astype(np.uint8) for w in('robot','human')}
        s.full=Image.open('assets/robot_full.png').convert('RGB');s.FU=crop(s.full,CW,CH);s.WI=crop(Image.open('assets/robot_wire.png').convert('RGB'),CW,CH);s.th=crop(s.full,150,165)
        m=Image.new('L',(CW*2,CH*2));ImageDraw.Draw(m).rounded_rectangle((0,0,CW*2-1,CH*2-1),72,fill=255);s.CM=m.resize((px(CW),px(CH)),Image.LANCZOS)
        s.SU=[s.subs(l) for l in s.L];s.cs=[]
        for i,l in enumerate(s.L):s.cs.append(l['t0']-.12 if l.get('card') else s.cs[-1])
    def card(s,c,t,ph,l):
        k=c['type']
        if k in('split','compare'):
            im,d=base(CR);d.rectangle((CW//2,0,CW,CH),fill=(255,214,160))
            for x,z in((235,'left'),(705,'right')):ctr(d,x,62,c[z],fit(c[z],420,42,'ExtraBold'),INK)
            if k=='split':
                for i,w in enumerate((350,280,320,180)):d.rounded_rectangle((60,135+i*62,60+max(26,w*ease(t*1.6-i*.35)),161+i*62),13,fill=(190,186,172))
                d.rounded_rectangle((540,115,870,385),28,fill=TEAL);r=58+5*math.sin(t*5);d.ellipse((705-r,250-r,705+r,250+r),fill=CR);d.polygon([(688,220),(688,280),(738,250)],fill=INK)
            else:
                for x,z,o in((36,'left_items',0),(506,'right_items',.5)):
                    for i,q in enumerate(c[z][:3]):
                        if t>.3+o+i*.35:d.rounded_rectangle((x,122+i*98,x+398,202+i*98),22,fill='white' if x>400 else (236,229,208));ctr(d,x+199,162+i*98,q,fit(q,366,34,'SemiBold'),INK)
        elif k=='list':
            im,d=base(CR);d.text((50,32),c['title'],font=fit(c['title'],840,42,'ExtraBold'),fill=INK);n=int(t*60)
            for i,q in enumerate(c['items'][:4]):
                y=118+i*78
                if n>0:d.rounded_rectangle((50,y,62,y+46),6,fill=TEAL if i%2==0 else (242,177,52));d.text((84,y+23),q[:n],font=fit(q,800,36,'Medium'),fill=(60,62,80),anchor='lm')
                n-=len(q)
        elif k=='check':
            im,d=base(CR);d.text((50,32),c['title'],font=fit(c['title'],840,42,'ExtraBold'),fill=INK)
            for i,q in enumerate(c['items'][:3]):
                y=128+i*98;on=t>.6+i*.5;d.rounded_rectangle((54,y,114,y+60),16,fill=TEAL if on else 'white',outline=TEAL,width=4)
                if on:d.line([(69,y+31),(80,y+43),(100,y+18)],fill='white',width=8,joint='curve')
                d.text((142,y+30),q,font=fit(q,740,40,'SemiBold'),fill=INK,anchor='lm')
        elif k=='terminal':
            im,d=base((22,26,38));n=int(t*55)
            for i,z in enumerate(((255,95,87),(254,188,46),(40,200,64))):d.ellipse((36+i*40,32,60+i*40,56),fill=z)
            d.text((CW-40,44),c.get('title','терминал'),font=fnt(28,'Medium'),fill=(140,146,175),anchor='rm');z=max(c['lines'],key=len);f=fit(z,850,38,f=mono)
            for i,q in enumerate(c['lines'][:5]):
                if n>0:d.text((44,96+i*62),q[:n],font=f,fill=MINT if i==0 or i==len(c['lines'])-1 else (226,230,245))
                n-=len(q)
        elif k=='big':
            im,d=base(INK);f=fit(c['value'],820,170,'Black');ctr(d,CW/2,165,c['value'],fnt(f.size*(.6+.4*ease(t*2.5)),'Black'),OR);ctr(d,CW/2,285,c['label'],fit(c['label'],840,38,'SemiBold'),'white');h=c.get('chips',[])[:4]
            for i,q in enumerate(h):
                x=(CW-len(h)*212+18)/2+i*212
                if t>.35+i*.18:d.rounded_rectangle((x,338,x+194,400),31,fill=(52,58,92));ctr(d,x+97,369,q,fit(q,174,30),MINT)
        elif k=='chat':
            im,d=base(CR);p=c['prompt'];a=c.get('reply');q=p[:int(max(0,t-.4)*22)]
            if a:
                f=fit(p,760,38,'SemiBold');w=f.getlength(p)+60;d.rounded_rectangle((890-w,50,890,140),34,fill=(222,228,250))
                d.text((920-w,95),q,font=f,fill=INK,anchor='lm');u=t-.7-len(p)/22
                if u>0:
                    d.rounded_rectangle((50,175,890,390),34,fill='white',outline=(205,200,186),width=3);x=a if isinstance(a,list) else [a];n=int(u*32)
                    for i,z in enumerate(x[:3]):
                        if n>0:d.text((86,222+i*60),z[:n],font=fit(z,770,36,'Medium'),fill=(60,62,80),anchor='lm')
                        n-=len(z)
            else:
                d.rounded_rectangle((360,40,880,245),34,fill=(222,228,250));im.paste(s.th,(px(382),px(60)));g=c.get('file','пример.mp4');d.text((560,142),g,font=fit(g,300,36),fill=INK,anchor='lm')
                d.rounded_rectangle((50,290,890,390),50,fill='white',outline=(205,200,186),width=3);d.text((90,340),q+('|' if int(t*3)%2 else ''),font=fit(p+'|',690,42,'SemiBold'),fill=INK,anchor='lm')
                d.ellipse((800,300,880,380),fill=OR);d.polygon([(840,318),(862,346),(818,346)],fill='white');d.rectangle((834,344,846,362),fill='white')
        elif k=='wave':
            im,d=base(INK);d.text((50,34),c['title'],font=fit(c['title'],480,42,'ExtraBold'),fill='white');g=c.get('note','');d.text((CW-50,46),g,font=fit(g,340,32,'Medium'),fill=(170,176,205),anchor='ra')
            q=s.v[int(l['t0']*s.SR):int(l['t1']*s.SR)];n=64;z=len(q)//n
            for i in range(n):h=12+240*min(1,3*float(np.sqrt(np.mean(q[i*z:(i+1)*z]**2))));x=54+i*13.2;d.rounded_rectangle((x,265-h/2,x+8,265+h/2),4,fill=MINT if i/n<ph else (78,84,120))
        else:
            im=s.WI.copy();x=int(CW*ease((t-1)/1.4))
            if x>0:im.paste(s.FU.crop((0,0,px(x),px(CH))),(0,0))
            d=Dr(im)
            if 0<x<CW:d.rectangle((x-4,0,x+4,CH),fill='white')
        return im
    def subs(s,l):
        f=fnt(54);tok=[];acc=False;sp=f.getlength(' ');rows=[[]];x=0
        for w in l['text'].split():
            a=acc or w.startswith('*');acc=True if w.startswith('*') else acc
            if '*' in w[1:]:acc=False
            tok.append((w.replace('*',''),a))
        for w,a in tok:
            q=f.getlength(w)
            if x+q>800:rows.append([]);x=0
            rows[-1].append((w,a,x,q));x+=q+sp
        if len(rows)>3:die('слишком длинная реплика: '+l['text'])
        h=len(rows)*70+44;ww=int(max(r[-1][2]+r[-1][3] for r in rows))+72;im=Image.new('RGBA',(px(ww),px(h)));d=Dr(im);d.rounded_rectangle((0,0,ww-1,h-1),28,fill=(18,18,32,222))
        for i,r in enumerate(rows):
            o=(ww-r[-1][2]-r[-1][3])/2
            for w,a,x,q in r:d.text((o+x,57+i*70),w,font=f,fill=OR if a else ('white' if l['who']=='human' else (190,247,230)),anchor='lm')
        return im
    def frame(s,n,c):
        t=n/F;i=max([j for j,l in enumerate(s.L) if t>=l['t0']-.12] or [0]);l=s.L[i];w=l['who'];lt=t-l['t0']+.12
        z=1+.035*min(lt/4,1);cy=1000;dy=0 if w=='robot' else 70;wa=lambda im,d,b:cv2.warpAffine(im,np.float32([[z,0,K*540*(1-z)],[0,z,K*(cy*(1-z)+z*d)]]),(OW,OH),borderMode=b)
        bg=wa(s.BG[w],0,cv2.BORDER_REPLICATE)[...,::-1].astype(np.float32);c=wa(c,dy,cv2.BORDER_CONSTANT).astype(np.float32)
        im=Image.fromarray((bg*(1-c[...,3:]/255)+c[...,:3]).clip(0,255).astype(np.uint8));ct=t-s.cs[i];k=s.card(l['_c'],ct,(t-l['t0'])/(l['t1']-l['t0']),l);e=ease(ct*4);y=int(120-40*(1-e))
        im.paste((10,10,24),(px(70),px(y+12)),s.CM.point(lambda q:int(q*.35*e)));im.paste(k,(px(70),px(y)),s.CM.point(lambda q:int(q*e)));b=s.SU[i];im.paste(b,((OW-b.width)//2,int(px(1475)-b.height/2+px(14)*(1-ease(lt*7)))),b);return im
def live(d,a,b,ls=None):
    """Кадры героев из anim/stage.js: по одному RGBA-массиву на кадр"""
    p=subprocess.Popen(['node','anim/render.cjs',d+'/tl.json',str(OW),str(OH),str(a),str(b)]+([','.join(map(str,ls))] if ls else []),stdout=subprocess.PIPE,stderr=subprocess.DEVNULL if ls else None)
    for n in ls or range(a,b):
        h=p.stdout.read(8);y,k=np.frombuffer(h,'<u4') if len(h)==8 else (0,1);x=p.stdout.read(int(k)*OW*4)
        if len(h)<8 or len(x)<k*OW*4:die(f'анимация остановилась на кадре {n}')
        c=np.zeros((OH,OW,4),np.uint8);c[OH-y-k:OH-y]=np.frombuffer(x,np.uint8).reshape(-1,OW,4)[::-1];yield n,c
    p.wait()
def part(d,k):
    cv2.setNumThreads(1);r=R(d);q=CH_N
    p=subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s {OW}x{OH} -r {F} -i - -c:v libx264 -threads 1 -preset fast -rc-lookahead 15 -crf 20 -pix_fmt yuv420p {d}/t{k}.mp4'.split(),stdin=subprocess.PIPE)
    for n,c in live(d,k*q,min(k*q+q,r.N)):p.stdin.write(r.frame(n,c).tobytes())
    p.stdin.close()
    if p.wait():sys.exit(1)
    os.replace(f'{d}/t{k}.mp4',f'{d}/p{k}.mp4');sys.exit()
def main(i):
    e=load_ep(i);d=f'build/{i}';os.makedirs(d,exist_ok=True)
    if os.environ.get('RESUME'):bad,D=[],json.load(open(d+'/tl.json'))['dur']  # продолжить прерванную сборку: RESUME=1
    else:
        for x in os.listdir(d):
            if re.fullmatch(r'[pt]\d+\.mp4',x):os.remove(f'{d}/{x}')
        bad,D=voice(e,d)
    n=math.ceil(int(D*F)/CH_N)
    def seg(k):
        if os.path.exists(f'{d}/p{k}.mp4'):return True
        for _ in range(3):
            if subprocess.run([sys.executable,__file__,d,str(k)]).returncode==0:return True
            print(f'кусок {k}: повтор',flush=True)
    with ThreadPoolExecutor(NP) as p:
        if not all(p.map(seg,range(n))):die('сборка кадров')
    open(d+'/l.txt','w').write(''.join(f"file 'p{k}.mp4'\n" for k in range(n)));o=f'videos/{i}.mp4'
    subprocess.run(f'ffmpeg -v error -y -f concat -safe 0 -i {d}/l.txt -i {d}/mix.wav -c:v copy -af loudnorm=I=-15:TP=-1.5 -ar 48000 -c:a aac -b:a 160k -movflags +faststart -shortest {o}'.split(),check=True)
    r=R(d);S=Image.new('RGB',(7*270,480*math.ceil(len(r.L)/7)))
    ls=[min(r.N-1,int((l['t0']+(l['t1']-l['t0'])*.6)*F)) for l in r.L]
    for j,(n,c) in enumerate(live(d,0,ls[-1]+1,ls)):S.paste(r.frame(n,c).resize((270,480)),(j%7*270,j//7*480))
    S.save(d+'/sheet.jpg');print(o,f'{os.path.getsize(o)/1e6:.1f} МБ; кадры: {d}/sheet.jpg')
    if D>58:die('ролик длиннее 58 с, сократите текст')
    if bad:die(f'неразборчивые реплики {bad}: перепишите проще или задайте say')
if __name__=='__main__':
    if len(sys.argv)==3:part(sys.argv[1],int(sys.argv[2]))
    main(sys.argv[1])
