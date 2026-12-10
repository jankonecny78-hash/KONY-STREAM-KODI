#!/usr/bin/env python3
"""Purely decorative Kodi textures; actual movie artwork is never invented."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from math import sin

ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/'plugin.video.konystream/resources/media'
DIR.mkdir(exist_ok=True,parents=True)
font_path='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
try:
    font=ImageFont.truetype(font_path,30)
except OSError:
    font=ImageFont.load_default()

def gradient(size, c1, c2, vertical=True):
    im=Image.new('RGBA',size); px=im.load()
    for y in range(size[1]):
        for x in range(size[0]):
            v=(y/(size[1]-1)) if vertical else (x/(size[0]-1))
            px[x,y]=tuple(int(c1[i]*(1-v)+c2[i]*v) for i in range(3))+(255,)
    return im

bg=Image.new('RGBA',(1920,1080)); p=bg.load()
for y in range(1080):
    for x in range(1920):
        t=y/1079; glow=max(0,1-abs(x-620)/1100)*.05
        p[x,y]=(int(5+11*t+24*glow),int(7+7*t),int(16+15*t+44*glow),255)
bg.save(DIR/'cinema_bg_060.png',optimize=True)

s=gradient((272,1080),(5,5,14),(12,7,28)); d=ImageDraw.Draw(s,'RGBA')
d.line([(271,0),(271,1080)],fill=(130,45,190,75),width=2)
s.save(DIR/'sidebar_bg_060.png',optimize=True)

def roundgrad(w,h,filename,start,end,outline=None):
    alpha=Image.new('L',(w,h)); d=ImageDraw.Draw(alpha);d.rounded_rectangle((1,1,w-2,h-2),radius=15,fill=255)
    im=gradient((w,h),start,end,False);im.putalpha(alpha)
    if outline:
        d=ImageDraw.Draw(im);d.rounded_rectangle((2,2,w-3,h-3),radius=14,outline=outline,width=2)
    im.save(DIR/filename,optimize=True)

roundgrad(238,56,'sidebar_focus_060.png',(162,26,252),(66,12,116))
roundgrad(238,56,'sidebar_active_060.png',(53,18,80),(29,13,48))
roundgrad(245,51,'cta_focus_060.png',(192,52,255),(98,21,145))

# Hero gradient over real CT image: dark on left, clear on right, fades at bottom.
mask=Image.new('RGBA',(1648,410),(0,0,0,0)); px=mask.load()
for y in range(410):
    for x in range(1648):
        a=max(0,(1-x/1010))**1.25*246
        bottom=min(1,max(0,(y-260)/150))
        a=int(max(a, 220*bottom))
        px[x,y]=(4,5,12,max(0,min(a,249)))
mask.save(DIR/'hero_mask_060.png',optimize=True)

# High-visibility poster selection border for a 182x237 cell.
focus=Image.new('RGBA',(184,235),(0,0,0,0));d=ImageDraw.Draw(focus)
d.rounded_rectangle((1,1,182,233),radius=12,fill=(57,22,86,120),outline=(212,80,254,255),width=5)
focus.save(DIR/'poster_focus_060.png',optimize=True)
fg=Image.new('RGBA',(164,86),(0,0,0,0));d=ImageDraw.Draw(fg)
d.rounded_rectangle((2,2,161,83),radius=12,outline=(224,107,250,255),width=4)
fg.save(DIR/'genre_focus_060.png',optimize=True)

# Empty image deliberately generic (not a false film poster).
emp=gradient((350,525),(28,21,45),(8,12,23));d=ImageDraw.Draw(emp)
d.rounded_rectangle((28,32,322,490),radius=18,outline=(97,58,136,255),width=3)
d.text((76,215),'KONY',font=font,fill=(230,212,246,255))
d.text((58,268),'STREAM',font=font,fill=(189,94,226,255))
emp.save(DIR/'poster_empty_060.png',optimize=True)
hero=gradient((1400,440),(26,16,45),(8,10,20),False);d=ImageDraw.Draw(hero)
for i in range(8):
    x=600+i*120
    d.ellipse((x,40+(i%3)*17,x+250,290+(i%3)*17),outline=(95,34,136,60),width=3)
hero.convert('RGB').save(DIR/'hero_empty_060.jpg',quality=84)

colors={
 'drama':((108,46,35),(30,14,24)), 'krimi':((34,69,105),(12,19,42)),
 'komedie':((139,100,20),(39,25,11)), 'romantika':((142,39,83),(33,12,33)),
 'historicke':((104,65,41),(35,22,17)), 'scifi':((24,91,126),(10,22,61)),
 'dobrodruzne':((37,82,107),(16,28,48)), 'dokumenty':((37,89,47),(17,35,28)),
 'rodinne':((98,45,112),(30,20,47)),
}
labels={'drama':'DRAMA','krimi':'KRIMI','komedie':'KOMEDIE','romantika':'ROMANTIKA',
        'historicke':'HISTORICKÉ','scifi':'SCI-FI','dobrodruzne':'DOBRODRUŽNÉ',
        'dokumenty':'DOKUMENTY','rodinne':'RODINNÉ'}
try:
    fontgenre=ImageFont.truetype(font_path,19)
except OSError:
    fontgenre=font
for key,(a,b) in colors.items():
    im=gradient((160,80),a,b,False); d=ImageDraw.Draw(im,'RGBA')
    d.rounded_rectangle((1,1,158,78),radius=11,outline=(235,235,255,42),width=1)
    d.ellipse((111,-37,193,45),fill=(255,255,255,20))
    label=labels[key]
    bbox=d.textbbox((0,0),label,font=fontgenre)
    width=bbox[2]-bbox[0]
    if width>153:
        f=ImageFont.truetype(font_path,16)
        bbox=d.textbbox((0,0),label,font=f);width=bbox[2]-bbox[0]
    else:
        f=fontgenre
    d.text(((160-width)/2,28),label,font=f,fill=(252,248,255,255),stroke_width=0)
    im.save(DIR/('genre_'+key+'_060.png'),optimize=True)
print('[OK] Generated Kodi cinema textures; no false movie art.')
