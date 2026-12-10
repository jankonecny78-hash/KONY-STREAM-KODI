#!/usr/bin/env python3
"""Build the real Kodi 1920x1080 WindowXMLDialog for KONY Cinema."""
from pathlib import Path
from xml.etree import ElementTree as E
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'plugin.video.konystream/resources/skins/Default/1080i/KonyStreamCinema.xml'

def elem(parent, tag, content=None, **props):
    x=E.SubElement(parent,tag, {k:str(v) for k,v in props.items()})
    if content is not None: x.text=str(content)
    return x

def ctl(parent,typ,cid=None,**options):
    c=elem(parent,'control',None,type=typ,**({'id':cid} if cid is not None else {}))
    for key,value in options.items():
        elem(c,key,value)
    return c

def base(c,x,y,w,h):
    for key,val in (('left',x),('top',y),('width',w),('height',h)):
        elem(c,key,val)

def image(parent,x,y,w,h,texture,id=None,ratio='stretch',visible=None):
    c=ctl(parent,'image',id)
    base(c,x,y,w,h);elem(c,'texture',texture);elem(c,'aspectratio',ratio)
    if visible: elem(c,'visible',visible)
    return c

def label(parent,x,y,w,h,text,font='font13',color='FFFFFFFF',id=None,align=None):
    c=ctl(parent,'label',id)
    base(c,x,y,w,h);elem(c,'label',text);elem(c,'font',font);elem(c,'textcolor',color)
    elem(c,'aligny','center')
    if align: elem(c,'align',align)
    return c

def textbox(parent,x,y,w,h,text,font='font13',color='FFFFFFFF',id=None):
    c=ctl(parent,'textbox',id)
    base(c,x,y,w,h);elem(c,'label',text);elem(c,'font',font);elem(c,'textcolor',color)
    return c

def button(parent,cid,x,y,w,h,text,focus,no='-',font='font13',size_offset=0,
           up=None,down=None,left=None,right=None,bold=False):
    c=ctl(parent,'button',cid);base(c,x,y,w,h)
    elem(c,'label',text);elem(c,'font',font)
    elem(c,'textcolor','FFE6E2F0');elem(c,'focusedcolor','FFFFFFFF')
    elem(c,'align','left' if size_offset else 'center');elem(c,'aligny','center')
    if size_offset: elem(c,'textoffsetx',size_offset)
    elem(c,'texturefocus',focus);elem(c,'texturenofocus',no)
    if up is not None:elem(c,'onup',up)
    if down is not None:elem(c,'ondown',down)
    if left is not None:elem(c,'onleft',left)
    if right is not None:elem(c,'onright',right)
    return c

window=E.Element('window')
elem(window,'defaultcontrol','101',always='true')
coords=elem(window,'coordinates');elem(coords,'system','1');elem(coords,'posx','0');elem(coords,'posy','0')
cc=elem(window,'controls')
image(cc,0,0,1920,1080,'$INFO[Window.Property(kony.bg)]')
# Hero artwork, with image-dependent safe fade for legible text.
image(cc,272,0,1648,410,'$INFO[Window.Property(kony.hero.image)]',id=20,ratio='scale')
image(cc,272,0,1648,410,'$INFO[Window.Property(kony.hero.fade)]',id=21)
image(cc,0,0,272,1080,'sidebar_bg_060.png',id=4)
image(cc,19,13,229,89,'$INFO[Window.Property(kony.logo)]',id=5,ratio='keep')
# Sidebar active marker behind the focusable buttons.
nav={101:'Domů',102:'Filmy',103:'Seriály',104:'Dokumenty',105:'Žánry',
     106:'Můj seznam',107:'Historie',108:'Hledat',109:'Nastavení'}
navicons={101:'⌂',102:'▣',103:'▤',104:'▥',105:'◇',106:'♡',107:'◴',108:'⌕',109:'⚙'}
for i,(cid,name) in enumerate(nav.items()):
    top=122+i*68
    image(cc,16,top,238,56,'$INFO[Window.Property(kony.nav.active.texture)]' if False else 'sidebar_active_060.png',
          visible='String.IsEqual(Window.Property(kony.nav.active),%d)'%cid)
    button(cc,cid,16,top,238,56,name,'$INFO[Window.Property(kony.nav.focus)]',
           size_offset=67,up=cid-1 if cid>101 else 101,
           down=cid+1 if cid<109 else 210,left=cid,right=250)
    label(cc,41,top+4,34,48,navicons[cid],font='font30',color='FFD9CCE9')
# Provider selection is visibly honest about integration status.
label(cc,29,754,219,36,'ZDROJE OBSAHU','font13','FFE1D6EF')
for cid,y,txt in ((210,798,'●  ČT iVysílání'),(211,860,'○  Prima+  (brzy)'),(212,922,'○  Oneplay  (brzy)')):
    button(cc,cid,18,y,236,48,txt,'$INFO[Window.Property(kony.nav.focus)]',size_offset=14,
           up=109 if cid==210 else cid-1,
           down=cid+1 if cid<212 else 101,left=cid,right=400)
label(cc,23,997,242,58,'KODI  •  TV REŽIM','font13','FF9083AB')
# Movie hero content; no duplicate top navigation.
label(cc,318,38,800,38,'$INFO[Window.Property(kony.hero.kicker)]','font13','FFC59FEE')
textbox(cc,315,80,810,127,'$INFO[Window.Property(kony.hero.title)]', 'font60','FFFFFFFF')
label(cc,319,222,900,33,'$INFO[Window.Property(kony.hero.meta)]','font13','FFD5D2DF')
textbox(cc,317,265,695,56,'$INFO[Window.Property(kony.hero.description)]','font13','FFF0EDF2')
button(cc,250,315,331,244,54,'▶  DETAIL POŘADU', '$INFO[Window.Property(kony.button.focus)]',
       no='sidebar_active_060.png',up=101,down=400,left=101,right=251)
button(cc,251,573,331,219,54,'▶  SLEDOVAT', '$INFO[Window.Property(kony.button.focus)]',
       no='sidebar_active_060.png',up=101,down=400,left=250,right=252)
button(cc,252,807,331,230,54,'＋  MŮJ SEZNAM', '$INFO[Window.Property(kony.button.focus)]',
       no='sidebar_active_060.png',up=101,down=400,left=251,right=252)
label(cc,1535,24,320,31,'$INFO[Window.Property(kony.provider.info)]','font13','FFD6C7E4',align='right')
# Categories as real selectable cards; genre labels are embedded in Kodi textures.
label(cc,304,397,575,35,'$INFO[Window.Property(kony.genres.heading)]','font30','FFFFFFFF')

def panel(parent,cid,y,height,itemw,itemh,art_x,art_y,art_w,art_h,portrait=True):
    c=ctl(parent,'panel',cid)
    base(c,299,y,1605,height)
    elem(c,'orientation','horizontal');elem(c,'scrolltime','175')
    elem(c,'itemwidth',itemw);elem(c,'itemheight',itemh);elem(c,'focusposition',0)
    elem(c,'onleft',101);elem(c,'onright',cid)
    elem(c,'onup',250 if cid==400 else (400 if cid==500 else 500))
    elem(c,'ondown',500 if cid==400 else (501 if cid==500 else 260))
    if cid==400:
        for fname in ('itemlayout','focusedlayout'):
            layout=elem(c,fname,None,width=itemw,height=itemh)
            if fname=='focusedlayout':
                image(layout,2,0,164,86,'$INFO[Window.Property(kony.genre.focus)]')
            image(layout,5,4,158,79,'$INFO[ListItem.Art(thumb)]',ratio='stretch')
        return c
    for fname in ('itemlayout','focusedlayout'):
        layout=elem(c,fname,None,width=itemw,height=itemh)
        if fname=='focusedlayout':
            image(layout,1,0,184,235,'$INFO[Window.Property(kony.card.focus)]')
        # True 2:3 DVD poster frame; no landscape stretching.
        image(layout,11,7,164,200,'$INFO[ListItem.Art(poster)]',ratio='scale')
        image(layout,13,9,47,24,'sidebar_active_060.png')
        label(layout,17,7,42,26,'$INFO[ListItem.Property(source)]','font13','FFFFFFFF')
        itemlbl=label(layout,11,208,167,26,'$INFO[ListItem.Label]','font13',
                      'FFFFFFFF' if fname=='focusedlayout' else 'FFC8C2D3')
        elem(itemlbl,'scroll','true' if fname=='focusedlayout' else 'false')
    return c

panel(cc,400,434,85,168,85,0,0,0,0,False)
label(cc,307,532,1250,34,'$INFO[Window.Property(kony.rail.1.title)]','font30','FFFFFFFF')
label(cc,1566,534,320,31,'$INFO[Window.Property(kony.rail.more)]','font13','FFBA92E3',align='right')
panel(cc,500,569,235,187,235,0,0,0,0)
label(cc,307,807,1225,33,'$INFO[Window.Property(kony.rail.2.title)]','font30','FFFFFFFF')
button(cc,260,1582,806,300,38,'$INFO[Window.Property(kony.more)]',
       '$INFO[Window.Property(kony.button.focus)]',size_offset=7,up=501,down=501,left=501,right=260)
panel(cc,501,844,235,187,235,0,0,0,0)
# No text overlays on posters, no bottom footer covering cards.
# Kodi resolves custom Kodi addon images reliably by absolute media paths.
for tag in ("texture", "texturefocus", "texturenofocus"):
    for node in window.iter(tag):
        if (node.text or "").endswith("_060.png") and not node.text.startswith("$INFO"):
            node.text = "$INFO[Window.Property(kony.static.%s)]" % node.text[:-4]
OUT.parent.mkdir(parents=True,exist_ok=True)
E.indent(window,space='  ')
OUT.write_bytes(E.tostring(window,encoding='utf-8',xml_declaration=True))
print('[OK] Native Kodi XML:',OUT)
