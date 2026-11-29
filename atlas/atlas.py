import sys, json, math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1] / 'proyecto'))
from pathlib import Path
from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from reportlab.lib.colors import HexColor, white, black
from reportlab.lib.units import mm
from terreno_lib import sms_rgb
A=Path(__file__).resolve().parents[1] / 'proyecto' / 'assets'
IMG=Path(__file__).resolve().parent / 'img'
sp=(A/'sprites.bin').read_bytes(); pal=list((A/'palette.bin').read_bytes())[16:]
def tile(t):
    d=sp[(t-64)*32:(t-64)*32+32]; rows=[]
    for y in range(8):
        b=d[y*4:y*4+4]
        rows.append([sum(((b[p]>>(7-x))&1)<<p for p in range(4)) for x in range(8)])
    return rows
def sprite(t0,w,h,scale=8):
    im=Image.new('RGBA',(w*8,h*8),(0,0,0,0))
    for ty in range(h):
        for tx in range(w):
            r=tile(t0+ty*w+tx)
            for y in range(8):
                for x in range(8):
                    if r[y][x]: im.putpixel((tx*8+x,ty*8+y),sms_rgb(pal[r[y][x]])+(255,))
    return im.resize((w*8*scale,h*8*scale),Image.NEAREST)
def shot(n,crop=None,scale=4):
    im=Image.open(IMG/f'{n}.png').convert('RGB')
    if crop: im=im.crop(crop)
    return im.resize((im.width*scale,im.height*scale),Image.NEAREST)

PW,PH=200*mm,300*mm
NAVY=HexColor('#0b1c33'); RED=HexColor('#c8102e'); PAPER=HexColor('#f1f4f8'); GRID=HexColor('#d5dde8'); INK=HexColor('#1b2433'); GOLD=HexColor('#f2b705'); STEEL=HexColor('#6b7a90')
c=canvas.Canvas('NEPTUNO_ATACA_atlas.pdf',pagesize=(PW,PH))
c.setTitle('NEPTUNO ATACA - Atlas ilustrado'); c.setAuthor('Tony C. Ware'); c.setSubject('Atlas ilustrado del juego para Sega Master System')
pn=[0]
def img(im,x,y,w=None,h=None):
    r=im.width/im.height
    if w and not h: h=w/r
    if h and not w: w=h*r
    c.drawImage(ImageReader(im),x,y,w,h,mask='auto'); return w,h
def page(title,sub=None):
    pn[0]+=1
    c.setFillColor(PAPER); c.rect(0,0,PW,PH,fill=1,stroke=0)
    c.setStrokeColor(GRID); c.setLineWidth(.4)
    for i in range(0,int(PW),14): c.line(i,0,i,PH)
    for j in range(0,int(PH),14): c.line(0,j,PW,j)
    c.setFillColor(NAVY); c.rect(0,PH-62,PW,62,fill=1,stroke=0)
    c.setFillColor(RED); p=c.beginPath(); p.moveTo(PW-190,PH-62); p.lineTo(PW-150,PH-62); p.lineTo(PW-130,PH); p.lineTo(PW-170,PH); p.close(); c.drawPath(p,fill=1,stroke=0)
    c.setFillColor(white); c.setFont('Helvetica-Bold',22); c.drawString(30,PH-38,title.upper())
    if sub: c.setFillColor(HexColor('#9db4d0')); c.setFont('Helvetica',9.5); c.drawString(30,PH-54,sub)
    c.setFillColor(white); c.setFont('Helvetica-Bold',9); c.drawRightString(PW-24,PH-30,'NEPTUNO ATACA')
    c.setFillColor(HexColor('#9db4d0')); c.setFont('Helvetica',8); c.drawRightString(PW-24,PH-42,'ATLAS ILUSTRADO')
    c.setFillColor(STEEL); c.setFont('Helvetica',8); c.drawString(30,18,'© 2026 Tony C. Ware'); c.drawRightString(PW-30,18,str(pn[0]))
def T(x,y,s,size=10,bold=False,col=INK,font=None):
    c.setFillColor(col); c.setFont(font or ('Helvetica-Bold' if bold else 'Helvetica'),size); c.drawString(x,y,s)
def wrap(x,y,s,width,size=9.5,lead=13,col=INK,bold=False):
    f='Helvetica-Bold' if bold else 'Helvetica'
    c.setFont(f,size); c.setFillColor(col); line=''
    for w in s.split():
        if c.stringWidth((line+' '+w).strip(),f,size)>width: c.drawString(x,y,line); y-=lead; line=w
        else: line=(line+' '+w).strip()
    if line: c.drawString(x,y,line); y-=lead
    return y
def card(x,y,w,h,fill=white):
    c.setFillColor(HexColor('#c9d3e0')); c.roundRect(x+2,y-2,w,h,6,fill=1,stroke=0)
    c.setFillColor(fill); c.setStrokeColor(HexColor('#aebccd')); c.setLineWidth(.6); c.roundRect(x,y,w,h,6,fill=1,stroke=1)
def tag(x,y,s,col=RED):
    c.setFillColor(col); w=c.stringWidth(s,'Helvetica-Bold',8)+14
    c.rect(x,y,w,13,fill=1,stroke=0); c.setFillColor(white); c.setFont('Helvetica-Bold',8); c.drawString(x+7,y+3.5,s); return w

# 1 carátula
c.drawImage(str(IMG/'cover.jpg'),0,0,PW,PH); pn[0]+=1; c.showPage()
# 2 sheet industrial (apaisada)
c.setPageSize((PH,PW)); c.drawImage(str(IMG/'sheet.jpg'),0,0,PH,PW); pn[0]+=1; c.showPage()
c.setPageSize((PW,PH))

# 3 historia
page('La historia','Fuerza Anti Mutante Europea · Informe de misión')
img(Image.open(IMG/'c_alien.jpg'),PW-30-190,PH-90-244,w=190)
c.setFillColor(RED); c.rect(30,PH-114,6,40,fill=1,stroke=0)
T(44,PH-98,'INVASIÓN DESDE NEPTUNO',16,True,RED)
T(44,PH-114,'Comunicado reservado a la F.A.M.E.',9,False,STEEL)
y=PH-130
story=["Los mutantes helados del planeta Neptuno han planeado una invasión total.",
"Anhelan el calor y harán cualquier cosa para apoderarse de la fuerza vital de nuestro planeta y de la energía del Sol.",
"Para ello, la Fuerza Anti Mutante Europea ha desplegado su mejor pieza armamentística: el Cielo Rojo, un caza interceptor aeroespacial capaz de combatir tanto dentro como fuera de la atmósfera.",
"Tú estás a los mandos y deberás conseguir que esos mutantes se arrepientan de poner un pie en nuestro planeta."]
for k,p in enumerate(story):
    y=wrap(30,y,p,PW-60-210 if k<2 else PW-60,11.5 if k>1 else 11.5,16)-10 if False else y
# texto a la izquierda de la imagen (alto de la imagen ~244) y resto a ancho completo
y=PH-150; lines_w=PW-60-205
y=wrap(30,y,story[0],lines_w,12,17,bold=True)-8
y=wrap(30,y,story[1],lines_w,11.5,16)-8
y=min(y,PH-90-244-18)
y=wrap(30,y,story[2],PW-60,11.5,16)-8
y=wrap(30,y,story[3],PW-60,12,17,bold=True)-14
img(Image.open(IMG/'c_bot.jpg'),30,36,w=PW-60)
c.setFillColor(HexColor('#00000066')); c.showPage()

# 4 campaña
page('La campaña','Cinco fases, cinco jefes: de Neptuno al corazón de Europa')
FASES=[(1,'Mediterráneo','Costa, convoy naval, faro y campos.','Acorazado Glacial','Rumbo a Cartagena'),
       (2,'Grecia','Islotes, pueblo blanco, templos y fortificaciones.','Rodas II','Egeo'),
       (3,'Siria','Dunas, pistas, poblados de adobe y pozos de petróleo.','Tanque Maestro','Damasco'),
       (4,'Francia nocturna','El Sena, puentes y el Campo de Marte con la torre.','Eiffel Mutante','Nocturno de Sena'),
       (5,'Barcelona','Puerto, ensanche y la Sagrada Familia.','Trono Helado XV','Flamenco de fuego')]
y=PH-80
for n,nom,desc,jefe,mus in FASES:
    h=100; y-=h+8
    card(24,y,PW-48,h)
    img(shot(f'juego{n}',(0,0,192,192),3),32,y+6,h=h-12)
    T(32+h-12+14,y+h-26,f'FASE {n}',9,True,RED)
    T(32+h-12+14,y+h-44,nom,17,True,NAVY)
    wrap(32+h-12+14,y+h-60,desc,PW-48-(h-12)-40,9.5,12.5)
    T(32+h-12+14,y+22,f'Jefe: {jefe}',10,True,INK)
    T(32+h-12+14,y+9,f'Música: {mus}',8.5,False,STEEL)
c.showPage()

# 5 Cielo Rojo
page('El Cielo Rojo','Tu caza interceptor y su panel de mando')
card(24,PH-240,PW-48,160)
img(Image.open(IMG/'c_ship.jpg'),30,PH-234,h=148*0+142)
x0=30+142*800/380+14
T(x0,PH-104,'EN EL JUEGO',9,True,RED)
for k,(t0,lab) in enumerate(((64,'Centro'),(73,'Izquierda'),(82,'Derecha'))):
    im=sprite(t0,3,3,5); img(im,x0+k*50,PH-166,w=44); T(x0+k*50+4,PH-178,lab,7,False,STEEL)
T(x0,PH-196,'Sólo el centro de la nave',8.5,True); T(x0,PH-207,'recibe daño; el resto es',8.5); T(x0,PH-218,'inofensivo.',8.5)
T(x0+112,PH-196,'Cruceta: mover',8.5,True); T(x0+112,PH-207,'Botón 1: disparar',8.5,True)
y=PH-262
T(30,y,'EL MARCADOR',13,True,NAVY)
im=shot('juego1',(192,0,256,192),4); hh=190; img(im,30,y-12-hh,h=hh)
tx=30+hh/3+16
for i,(a_,b_) in enumerate((('PUNTOS','Tu puntuación. Cada enemigo suma según su tipo.'),('VIDAS','Naves de reserva (máximo tres). Las perdidas se apagan.'),('FASE','Número de la fase en curso.'))):
    yy=y-40-i*46; T(tx,yy,a_,10,True,RED); wrap(tx,yy-13,b_,PW-tx-30,9,11.5)
# premios y disparos a la derecha
rx=tx+190; 
yy=y-12-hh-14
T(30,yy-6,'PREMIOS',13,True,NAVY); yy-=14
w2=(PW-70)/2; x=30
for lab,t,txt in (('Mejora de arma',167,'Sube un nivel de disparo. Se pierde al cambiar de fase.'),('Reparación',175,'Recupera una vida, hasta un máximo de tres.')):
    card(x,yy-78,w2,78); img(sprite(t,2,2,6),x+10,yy-66,h=44)
    T(x+66,yy-24,lab,10,True,NAVY); wrap(x+66,yy-38,txt,w2-76,8.5,11); x+=w2+10
yy-=100
T(30,yy,'DISPAROS',13,True,NAVY); yy-=10; x=30
for lab,t in (('Arma 0',163),('Arma 1',164),('Arma 2',165),('Bala enemiga',166)):
    im=sprite(t,1,1,8); img(im,x+8,yy-34,w=30); T(x,yy-46,lab,7.5,False,STEEL); x+=100
c.showPage()

# 6 enemigos
page('Enemigos','Seis familias bajo el mando de los mutantes helados')
ENE=[('Interceptor','Avión',(91,100),3,3,'2–3','25','Fases 1–5','El grueso de la flota aérea: serpientes, bloques, pinzas, kamikazes, francotiradores y lluvia.'),
     ('Bombardero pesado','Avión grande',(109,118),3,3,'10–14 (danmaku 30)','100','Fases 2–5','Líder de escoltas y emisor de balas en anillos y espirales. El más resistente del aire.'),
     ('Soldado','Infantería',(127,131),2,2,'2','25','Fases 1–5','Corre por carreteras y bulevares; en Siria sale por los bordes en emboscada.'),
     ('Tanque','Blindado',(135,144),3,3,'7','100','Fases 3–5','Avanza despacio por pistas y bulevares disparando proyectiles. 14, 15 y 16 por fase.'),
     ('Cuña','Caza ligero',(153,),2,3,'1–3','25','Fases 1–5','Escuadrón rápido de la oleada bonus: no dispara y suelta un premio si cae entero.'),
     ('Insecto','Escolta',(159,),2,2,'2','50','Fases 2–5','Cuatro insectos orbitan alrededor del bombardero pesado de la escolta.')]
y=PH-80
for nom,fam,ts,w,h,hp,pts,fases,desc in ENE:
    H=68; y-=H+7; card(24,y,PW-48,H)
    x=36
    for t in ts:
        im=sprite(t,w,h,6); ww,hh=img(im,x,y+(H-min(h*8*.62,H-10))/2,h=min(h*8*.62,H-10)); x+=ww+6
    T(150,y+H-20,nom,13,True,NAVY); T(150+c.stringWidth(nom,'Helvetica-Bold',13)+8,y+H-20,fam,8.5,False,STEEL)
    T(150,y+H-34,f'Resistencia {hp}   ·   {pts} puntos   ·   {fases}',8.5,True,RED)
    wrap(150,y+H-47,desc,PW-48-130,8.8,11)
c.showPage()

# trayectorias reales
TR=[]
for s in range(1,6): TR+= [dict(t,stage=s) for t in json.load(open(f'tr{s}.json'))]
def group(pats,window=80,maxn=5,stage=None,minlen=15):
    cand=[t for t in TR if t['pat'] in pats and len(t['pts'])>=minlen and (stage is None or t['stage']==stage)]
    if not cand: return []
    cand.sort(key=lambda t:(t['stage'],t['start']))
    first=cand[0]; sel=[t for t in cand if t['stage']==first['stage'] and 0<=t['start']-first['start']<=window]
    return sel[:maxn]
def pathbox(x,y,s,tracks,title,desc,hp,colors=None):
    card(x,y,s,s+54)
    # campo
    fx,fy=x+8,y+8; fs=s-16
    c.setFillColor(HexColor('#0e2a52')); c.rect(fx,fy,fs,fs,fill=1,stroke=0)
    c.setStrokeColor(HexColor('#1d4378')); c.setLineWidth(.4)
    for i in range(1,6): c.line(fx+fs*i/6,fy,fx+fs*i/6,fy+fs); c.line(fx,fy+fs*i/6,fx+fs,fy+fs*i/6)
    cols=[HexColor(v) for v in ('#ffd23f','#ff6b6b','#6bd6ff','#9bff8a','#ffa94d','#d8a7ff')]
    for k,t in enumerate(tracks):
        pts=[(fx+(px+12)/192*fs,fy+fs-(py+12)/192*fs) for px,py in t['pts'] if 0<=py<200]
        if len(pts)<2: continue
        col=cols[k%len(cols)]; c.setStrokeColor(col); c.setLineWidth(1.4)
        p=c.beginPath(); p.moveTo(*pts[0])
        for q in pts[1:]: p.lineTo(*q)
        c.drawPath(p,stroke=1,fill=0)
        c.setFillColor(col); c.circle(pts[0][0],pts[0][1],2.6,fill=1,stroke=0)
        # punta de flecha
        a=pts[-1]; b=pts[max(0,len(pts)-4)]; ang=math.atan2(a[1]-b[1],a[0]-b[0])
        p=c.beginPath(); p.moveTo(a[0]+5*math.cos(ang),a[1]+5*math.sin(ang))
        p.lineTo(a[0]+4*math.cos(ang+2.5),a[1]+4*math.sin(ang+2.5)); p.lineTo(a[0]+4*math.cos(ang-2.5),a[1]+4*math.sin(ang-2.5)); p.close(); c.drawPath(p,fill=1,stroke=0)
    T(x+8,y+s+38,title,10.5,True,NAVY); 
    if hp and c.stringWidth(title,'Helvetica-Bold',10.5)+c.stringWidth(hp,'Helvetica',7.5)+24<s: T(x+s-8-c.stringWidth(hp,'Helvetica',7.5),y+s+38,hp,7.5,False,STEEL)
    wrap(x+8,y+s+25,desc,s-16,7.6,9.2)
AIR=[('Serpiente',(0,19),'Misma curva en S con retardo entre naves.','2 impactos',1),
     ('Formación en bloque',(1,15),'Dos filas barren de lado a lado.','3 impactos',1),
     ('Lluvia directa',(2,),'Caen en vertical en columnas aleatorias.','1 impacto',1),
     ('Pinza lateral',(3,),'Entran por los bordes y convergen.','2 impactos',1),
     ('Kamikaze',(4,),'Se detienen, fijan al jugador y se lanzan.','2 impactos',1),
     ('Francotiradores',(5,),'Tres tiros dirigidos y huida hacia arriba.','3 impactos',2),
     ('Escolta',(6,7,8,9,10),'Bombardero grande con cuatro insectos en órbita.','10–14 / 2',2),
     ('Emboscada inferior',(11,),'Aviso parpadeante abajo y subida veloz.','2 impactos',4),
     ('Danmaku',(12,),'Fijo arriba: anillos y espirales de balas.','30 impactos',4),
     ('Oleada bonus',(16,),'Diagonal rápida, sin disparar; premio si caen todos.','1 impacto',1)]
def air_page(items,title,sub):
    page(title,sub)
    s=180
    xs=[(PW-2*s-22)/2,(PW-2*s-22)/2+s+22]; ytop=PH-80
    for k,(nom,pats,desc,hp,stg) in enumerate(items):
        col=k%2; row=k//2
        y=ytop-(row+1)*(s+54+10)
        tracks=group(pats,window=(160 if pats==(2,) else 70),maxn=(6 if pats==(2,) else 5))
        if pats==(0,19): tracks=group((0,),stage=1)[:5]
        if pats==(1,15): tracks=group((1,15),window=70,maxn=6)
        if pats==(6,7,8,9,10): tracks=group((6,7,8,9,10),window=40,maxn=5,minlen=30)
        pathbox(xs[col],y,s,tracks,nom,desc,hp)
    if len(items)<6: return
    c.showPage()
air_page(AIR[:6],'Oleadas aéreas (1/2)','Trayectorias reales grabadas del juego · el punto marca la salida')
air_page(AIR[6:],'Oleadas aéreas (2/2)','Trayectorias reales grabadas del juego · el punto marca la salida')
# terrestres
y=PH-80-2*(180+64)-14
T(30,y,'OLEADAS TERRESTRES',12,True,NAVY)
card(24,y-170,PW-48,158)
img(shot('juego3',(0,0,192,192),3),32,y-164,h=146)
x=32+146+14
for t,w,h,lab,desc in ((127,2,2,'Soldados','Avanzan en rush por carreteras; en Siria salen por los bordes.'),(135,3,3,'Tanques','Columnas por pistas y bulevares, sólo en fases 3, 4 y 5.')):
    img(sprite(t,w,h,5),x,y-70 if lab=='Soldados' else y-150,h=44)
    T(x+60,y-38 if lab=='Soldados' else y-118,lab,10,True,NAVY)
    wrap(x+60,y-52 if lab=='Soldados' else y-132,desc,PW-48-(x+60)+12,8.5,11)
    
c.showPage()

# bosses
page('Jefes finales','Cada módulo aguanta 32–64 impactos y dispara danmaku')
JEFES=[('Acorazado Glacial','Fase 1 · Mediterráneo'),('Rodas II','Fase 2 · Grecia'),('Tanque Maestro','Fase 3 · Siria'),('Eiffel Mutante','Fase 4 · Francia'),('Trono Helado XV','Fase 5 · Barcelona')]
w=(PW-48-10)/2; hh=w*192/256*0+118
pos=[(24,0),(24+w+10,0),(24,1),(24+w+10,1),(24,2)]
for k,((nm,sub),(x,r)) in enumerate(zip(JEFES,pos)):
    y=PH-80-(r+1)*(150+8)
    card(x,y,w,150); img(shot(f'jefe{k+1}',(0,0,192,192),2),x+6,y+30,h=114*0+114)
    T(x+6+114+10,y+120,sub,8,True,RED); T(x+6+114+10,y+104,nm,11,True,NAVY)
    T(x+6,y+12,f'Resistencia por módulo: {32+8*k}',8.5,False,STEEL)
x,y=24+w+10,PH-80-3*158
card(x,y,w,150); img(shot('muerte5',(0,0,192,192),2),x+6,y+30,h=114)
T(x+6+114+10,y+120,'FINAL',8,True,RED); T(x+6+114+10,y+104,'Muerte',11,True,NAVY)
wrap(x+6+114+10,y+90,'Hasta diez explosiones a la vez.',w-134,8,10)
T(x+6,y+12,'Cuatro módulos que hay que destruir',8.5,False,STEEL)
c.showPage()

# pantallas y música
page('Pantallas y música','Una melodía propia para cada pantalla')
w=(PW-48-20)/3
for k,(n,lab) in enumerate((('titulo','Título'),('gameover','Game Over'),('final60','Final'))):
    x=24+k*(w+10); card(x,PH-80-w*.75-30,w,w*.75+30); img(shot(n,(0,0,256,192),2),x+5,PH-80-w*.75-22,w=w-10); T(x+8,PH-80-w*.75-27+w*.75+22+0,'',8)
    T(x+8,PH-80-w*.75-24+0-2,'',8)
yb=PH-80-w*.75-30
for k,lab in enumerate(('Título','Game Over: sólo la puntuación','Final: Barcelona al atardecer')):
    pass
T(30,yb-26,'BANDA SONORA',13,True,NAVY)
MUS=[('Título','Neptuno ataca','Re menor, himno'),('Fase 1','Rumbo a Cartagena','Sol mayor, marcha naval'),('Fase 2','Egeo','Arpegios dóricos'),('Fase 3','Damasco','Escala hijaz sobre bordón'),('Fase 4','Nocturno de Sena','Mi menor, lento'),('Fase 5','Flamenco de fuego','Cadencia andaluza, rápido'),('Final','Amanecer en el mar','Do mayor, victoria serena'),('Jefes','Cinco temas de combate','Uno distinto por jefe')]
yy=yb-40
for lab,nm,desc in MUS:
    card(24,yy-30,PW-48,32); T(34,yy-17,lab,9,True,RED); T(100,yy-17,nm,11,True,NAVY); T(300,yy-17,desc,9,False,STEEL); yy-=38
c.showPage()

# ficha técnica
page('Ficha técnica','Sega Master System · 2026')
img(Image.open(IMG/'c_mid.jpg'),30,PH-90-170*480/1024*1.0*0-150,w=PW-60)
rows=[('Máquina','Sega Master System (Z80, VDP modo 4, PSG)'),('Cartucho','256 KiB con mapper de bancos'),('Campo de juego','192 × 192 píxeles + panel de 64 píxeles'),('Fases','5, con jefe final y escena final'),('Enemigos','Aviones, infantería, tanques, torretas y jefes'),('Oleadas','10 patrones aéreos, rush, emboscadas y columnas'),('Música','7 temas de pantalla + 5 temas de jefe'),('Autor','Tony C. Ware'),('Año','2026')]
y=PH-90-150-30
for a_,b_ in rows:
    T(36,y,a_.upper(),8.5,True,RED); T(170,y,b_,10); c.setStrokeColor(GRID); c.line(30,y-7,PW-30,y-7); y-=24
T(30,y-14,'Atlas generado a partir de la propia ROM: capturas y trayectorias grabadas en emulador.',8.5,False,STEEL)
c.showPage()
c.save()
