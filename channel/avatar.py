"""Аватар канала из кадра робота -> channel/avatar.png"""
from PIL import Image,ImageDraw,ImageFilter
import numpy as np
S=1600;y,x=np.mgrid[0:S,0:S]/S;r=np.clip(np.hypot(x-.5,y-.45)/.72,0,1)[...,None]
im=Image.fromarray((np.array([255,196,112])*(1-r)+np.array([240,112,74])*r).astype('uint8')).convert('RGBA')
b=Image.open('assets/robot_m1_e1_a0.png').convert('RGBA');b=b.crop(b.getchannel('A').point(lambda p:255*(p>40)).getbbox())
k=min(1120/b.width,1180/b.height);b=b.resize((int(b.width*k),int(b.height*k)),Image.LANCZOS)
px,py=(S-b.width)//2,(S-b.height)//2-40
sh=Image.new('RGBA',(S,S));ImageDraw.Draw(sh).ellipse((px+110,py+b.height-90,px+b.width-90,py+b.height+50),fill=(110,35,20,150));im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(35)))
im.alpha_composite(b,(px,py));im.convert('RGB').resize((800,800),Image.LANCZOS).save('channel/avatar.png')
a=Image.open('channel/avatar.png');t=Image.new('RGB',(1300,820),'white');x0=10
for s in(800,300,96,48):
    m=Image.new('L',(s*4,s*4));ImageDraw.Draw(m).ellipse((0,0,s*4,s*4),fill=255);t.paste(a.resize((s,s),Image.LANCZOS),(x0,10),m.resize((s,s)));x0+=s+15
t.save('build/avatar_check.png')
