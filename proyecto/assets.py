"""Arte original, paletas SMS y conversión a tiles de cuatro planos."""
from pathlib import Path
from PIL import Image, ImageDraw
from math import sin, pi
import random, json

ROOT=Path(__file__).resolve().parent
OUT=ROOT/"assets"
OUT.mkdir(exist_ok=True)
# RGB de dos bits por componente, todos representables en Master System.
BG=[0x00,0x10,0x20,0x34,0x39,0x3e,0x3f,0x02,0x06,0x1b,0x15,0x2a,0x08,0x04,0x0d,0x03]
SP=[0x00,0x00,0x03,0x02,0x17,0x3f,0x38,0x3c,0x2a,0x15,0x0f,0x0b,0x30,0x24,0x0c,0x08]
FONT = {
'A':["01110","10001","10001","11111","10001","10001","10001"],
'B':["11110","10001","10001","11110","10001","10001","11110"],
'C':["01111","10000","10000","10000","10000","10000","01111"],
'D':["11110","10001","10001","10001","10001","10001","11110"],
'E':["11111","10000","10000","11110","10000","10000","11111"],
'F':["11111","10000","10000","11110","10000","10000","10000"],
'G':["01111","10000","10000","10111","10001","10001","01111"],
'H':["10001","10001","10001","11111","10001","10001","10001"],
'I':["111","010","010","010","010","010","111"],
'J':["00111","00010","00010","00010","10010","10010","01100"],
'K':["10001","10010","10100","11000","10100","10010","10001"],
'L':["10000","10000","10000","10000","10000","10000","11111"],
'M':["10001","11011","10101","10101","10001","10001","10001"],
'N':["10001","11001","11001","10101","10011","10011","10001"],
'O':["01110","10001","10001","10001","10001","10001","01110"],
'P':["11110","10001","10001","11110","10000","10000","10000"],
'Q':["01110","10001","10001","10001","10101","10010","01101"],
'R':["11110","10001","10001","11110","10100","10010","10001"],
'S':["01111","10000","10000","01110","00001","00001","11110"],
'T':["11111","00100","00100","00100","00100","00100","00100"],
'U':["10001","10001","10001","10001","10001","10001","01110"],
'V':["10001","10001","10001","10001","10001","01010","00100"],
'W':["10001","10001","10001","10101","10101","11011","10001"],
'X':["10001","10001","01010","00100","01010","10001","10001"],
'Y':["10001","10001","01010","00100","00100","00100","00100"],
'Z':["11111","00001","00010","00100","01000","10000","11111"],
'0':["01110","10001","10011","10101","11001","10001","01110"],
'1':["00100","01100","00100","00100","00100","00100","01110"],
'2':["01110","10001","00001","00010","00100","01000","11111"],
'3':["11110","00001","00001","01110","00001","00001","11110"],
'4':["00010","00110","01010","10010","11111","00010","00010"],
'5':["11111","10000","10000","11110","00001","00001","11110"],
'6':["01110","10000","10000","11110","10001","10001","01110"],
'7':["11111","00001","00010","00100","01000","01000","01000"],
'8':["01110","10001","10001","01110","10001","10001","01110"],
'9':["01110","10001","10001","01111","00001","00001","01110"],
'.':["0","0","0","0","0","1","1"],
'-':["000","000","000","111","000","000","000"],
' ':["000"]*7
}
def text(im,xy,string,col=6,scale=1,center=False):
    d=ImageDraw.Draw(im); x,y=xy
    width=sum((len(FONT[ch][0])+1)*scale for ch in string)-scale
    if center:x-=width//2
    for ch in string:
        for yy,row in enumerate(FONT[ch]):
            for xx,bit in enumerate(row):
                if bit=="1":d.rectangle((x+xx*scale,y+yy*scale,x+(xx+1)*scale-1,y+(yy+1)*scale-1),fill=col)
        x+=(len(FONT[ch][0])+1)*scale
def planar(im):
    result=bytearray()
    for y in range(8):
        for plane in range(4):
            result.append(sum(((im.getpixel((x,y))>>plane)&1)<<(7-x) for x in range(8)))
    return bytes(result)
def native_asset(filename,box,size,palette,transparent=False):
    src=Image.open(ROOT/'art'/filename).convert('RGBA').crop(box)
    src=src.crop(src.getbbox()).resize(size,Image.Resampling.LANCZOS)
    rgb=[((c&3)*85,((c>>2)&3)*85,((c>>4)&3)*85) for c in palette]
    out=Image.new('P',size)
    out.putdata([0 if transparent and px[3]<112 else (1 if not transparent and px[3]<112 else min(range(1 if transparent else 0,16),key=lambda i:sum((px[k]-rgb[i][k])**2 for k in range(3)))) for px in src.get_flattened_data()])
    return out


tiles=[]; lookup={}
def tile(im):
    key=planar(im)
    if key not in lookup:lookup[key]=len(tiles);tiles.append(key)
    return lookup[key]
def tile_image(im):
    return [[tile(im.crop((x,y,x+8,y+8))) for x in range(0,im.width,8)] for y in range(0,im.height,8)]
def words(rows):
    return b"".join(v.to_bytes(2,"little") for row in rows for v in row)
tile(Image.new('P',(8,8),1))  # 0 mar oscuro.
tile(Image.new('P',(8,8),0))  # 1 negro.
rng=random.Random(2026)
sea=[]
for k in range(8):
    im=Image.new('P',(8,8),1);d=ImageDraw.Draw(im)
    if k%2==0:
        x=rng.randrange(4);y=rng.randrange(1,7)
        d.line((x,y,x+2,y),fill=2)
        if k==0:d.point((x+1,y-1),fill=3)
    sea.append(tile(im))
land=[]
for k in range(4):
    im=Image.new('P',(8,8),12);d=ImageDraw.Draw(im)
    for _ in range(15):d.point((rng.randrange(8),rng.randrange(8)),fill=rng.choice((13,14,12)))
    land.append(tile(im))
beach=[]
for k in range(4):
    im=Image.new('P',(8,8),9);d=ImageDraw.Draw(im)
    for _ in range(8):d.point((rng.randrange(8),rng.randrange(8)),fill=8)
    beach.append(tile(im))
edges=[]
for k in range(8):
    im=Image.new('P',(8,8),1);d=ImageDraw.Draw(im)
    for y in range(8):
        x=2+((y+k)//3)%3
        d.line((x,y,7,y),fill=9);d.point((x,y),fill=6);d.point((max(0,x-1),y),fill=4)
    edges.append(tile(im))

world=[[0]*24 for _ in range(112)]
for y in range(112):
    coast=19+round(2*sin(y*pi/28))
    for x in range(24):
        world[y][x] = sea[(x*3+y*5)%8] if x<coast else edges[y%8] if x==coast else beach[(x+y)%4] if x==coast+1 else land[(x+y)%4]

# Fragata original de 32x64, torre de proa en (64,56).
boat=Image.new('P',(32,64),1);d=ImageDraw.Draw(boat)
d.polygon([(16,1),(25,9),(29,46),(25,59),(7,59),(3,46),(7,9)],fill=0)
d.polygon([(16,3),(23,10),(27,46),(23,57),(9,57),(5,46),(9,10)],fill=11)
d.line([(16,5),(11,12),(8,44),(11,54),(22,54)],fill=6)
d.polygon([(16,9),(21,14),(23,45),(20,52),(12,52),(9,44),(11,14)],fill=10)
d.rectangle((10,29,22,43),fill=0);d.rectangle((11,30,21,41),fill=11)
d.rectangle((12,31,20,34),fill=4)
for x in (13,17):d.line((x,31,x,34),fill=0)
d.rectangle((13,36,19,39),fill=6)
d.line((16,25,16,31),fill=0);d.line((12,27,20,27),fill=6)
d.ellipse((11,45,21,53),fill=0);d.ellipse((13,47,19,51),fill=11)
for x in (7,24):
    for y in range(18,50,6):d.point((x,y),fill=0)
d.line((7,57,4,63),fill=4);d.line((24,57,27,63),fill=4)
def place(im,x,y):
    rows=tile_image(im)
    for j,row in enumerate(rows):
        for i,t in enumerate(row):
            world[(y+j)%112][x+i]=t
place(boat,6,4)
place(boat,11,72)

dock=Image.new('P',(48,24),10);d=ImageDraw.Draw(dock)
d.rectangle((0,0,47,23),outline=0);d.line((1,1,47,1),fill=6)
for x in range(3,48,5):d.line((x,3,x,20),fill=11)
for x in (5,25):d.rectangle((x,8,x+8,17),fill=0);d.rectangle((x+1,9,x+7,15),fill=9)
place(dock,18,60)
# Relleno del emplazamiento costero de la torreta.
base=Image.new('P',(16,16),10);d=ImageDraw.Draw(base);d.rectangle((0,0,15,15),outline=0);d.line((1,1,14,1),fill=6)
place(base,20,60)

# Consola naval: biseles de acero, carril cian y cartelas independientes.
hud=Image.new('P',(64,192),0);d=ImageDraw.Draw(hud)
d.rectangle((0,0,63,191),fill=0)
d.line((0,0,0,191),fill=6);d.line((1,0,1,191),fill=3)
d.rectangle((2,0,5,191),fill=10);d.line((3,0,3,191),fill=11)
d.rectangle((61,0,63,191),fill=10);d.line((61,0,61,191),fill=11)
for y in range(3,192,16):
    d.point((3,y),fill=6);d.point((62,y+4),fill=0)
d.polygon([(6,0),(60,0),(60,30),(53,37),(6,37)],fill=10)
d.line([(7,1),(59,1),(59,28),(51,35),(7,35)],fill=11)
d.line((8,33,50,33),fill=3)
text(hud,(33,6),'NEPTUNO',0,center=True)
text(hud,(32,5),'NEPTUNO',6,center=True)
text(hud,(32,18),'ATACA',15,center=True)
for y,label in ((45,'PUNTOS'),(93,'VIDAS'),(141,'FASE')):
    d.polygon([(8,y-3),(54,y-3),(58,y+1),(58,y+10),(8,y+10)],fill=0)
    d.line((9,y-2,53,y-2),fill=3)
    text(hud,(33,y),label,4,center=True)
    d.line((8,y+37,57,y+37),fill=10)
    d.line((8,y+38,57,y+38),fill=11)
for y in (87,135):
    for x in (10,16,22):d.line((x,y,x+2,y-2),fill=8)
# Número de fase dibujado por el motor con sus cifras nativas.
for x in range(9,58,4):d.line((x,186,x+2,184),fill=3)
hud_rows=tile_image(hud)
font_ids={}
for ch in '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ .-':
    im=Image.new('P',(8,8),0);text(im,(1,0),ch,6);font_ids[ch]=tile(im)
# Cifras altas de 8x16, dos filas de tiles por dígito.
score_ids=[]
for ch in '0123456789':
    im=Image.new('P',(8,16),0);d=ImageDraw.Draw(im)
    for yy,row in enumerate(FONT[ch]):
        for xx,bit in enumerate(row):
            if bit=='1':
                d.line((xx+2,yy*2+2,xx+2,yy*2+3),fill=10)
                d.line((xx+1,yy*2+1,xx+1,yy*2+2),fill=6 if yy<4 else 4)
    score_ids.append([tile(im.crop((0,y,8,y+8))) for y in (0,8)])
for i in range(6):
    hud_rows[8][1+i]=score_ids[0][0];hud_rows[9][1+i]=score_ids[0][1]
life=Image.new('P',(16,16));d=ImageDraw.Draw(life)
d.polygon([(7,1),(9,5),(10,7),(14,10),(14,13),(9,11),(9,14),(5,14),(5,11),(1,13),(1,10),(5,7)],fill=7)
d.line((7,2,7,8),fill=6);d.line((3,10,5,9),fill=15);d.line((10,9,12,10),fill=15)
d.rectangle((6,9,8,11),fill=15);d.point((7,7),fill=4)
life_rows=tile_image(life);life_id=life_rows[0][0]
for x in (1,3,5):
    for y in range(2):hud_rows[13+y][x:x+2]=life_rows[y]
OUT.joinpath('score_ids.bin').write_bytes(words(score_ids))
OUT.joinpath('life_ids.bin').write_bytes(words(life_rows))
over_rows=[[1]*32 for _ in range(24)]
for row,label in ((6,"NEPTUNO ATACA"),(10,"GAME OVER"),(15,"PULSA BOTON 1"),(21,"TONY C. WARE")):
    start=(32-len(label))//2
    over_rows[row][start:start+len(label)]=[font_ids[c] for c in label]
OUT.joinpath("gameover.bin").write_bytes(words(over_rows))
turret_rows=[]
for direction,(dx,dy) in enumerate(((0,-1),(1,-1),(1,0),(1,1),(0,1),(-1,1),(-1,0),(-1,-1),(0,0))):
    im=native_asset('resources/02_ENEMIGOS_Y_JEFES/TORRETA/frames_rgba/torreta_00.png',(0,0,32,32),(16,16),BG,True)
    # Fondo de plataforma, cañón orientable y centro rojo de la torreta aportada.
    for yy in range(16):
        for xx in range(16):
            if im.getpixel((xx,yy))==0:im.putpixel((xx,yy),10)
    d=ImageDraw.Draw(im)
    if direction<8:
        d.line((8,8,8+dx*6,8+dy*6),fill=0,width=3)
        d.line((8,8,8+dx*6,8+dy*6),fill=6)
    else:d.ellipse((4,4,12,12),fill=0);d.line((5,9,10,6),fill=7)
    turret_rows.extend(tile_image(im))
OUT.joinpath("turret_tiles.bin").write_bytes(words(turret_rows))
shared_tiles=list(tiles); shared_lookup=dict(lookup)
# Acorazado Glacial transversal. Casco en el plano de fondo: ningún sprite.
boss=Image.new('P',(144,48),1);d=ImageDraw.Draw(boss)
d.polygon([(2,12),(14,6),(115,6),(141,23),(115,40),(14,40),(2,34)],fill=0)
d.polygon([(4,13),(15,8),(114,8),(137,23),(114,38),(15,38),(4,33)],fill=11)
d.line([(5,14),(16,9),(112,9),(134,23)],fill=6)
d.line([(5,32),(16,36),(112,36),(130,26)],fill=10)
d.polygon([(10,16),(21,12),(110,12),(129,23),(110,33),(21,33),(10,29)],fill=10)
for x in range(20,112,16):
    d.rectangle((x,13,x+11,31),outline=0)
    d.line((x+1,14,x+10,14),fill=11)
    d.line((x+2,30,x+10,30),fill=11)
    d.point((x+2,16),fill=6);d.point((x+9,29),fill=6)
    for yy in (19,22,25):d.line((x+3,yy,x+8,yy),fill=11)
    d.line((x+2,17,x+2,27),fill=0)
# Puente de mando en el eje, chimeneas y remaches.
d.rectangle((58,8,78,16),fill=0);d.rectangle((60,9,76,14),fill=4)
for x in range(62,77,4):d.line((x,9,x,13),fill=0)
d.line((67,1,67,8),fill=6);d.line((62,3,73,3),fill=11)
for x in (46,82):
    d.rectangle((x,9,x+7,15),fill=0);d.rectangle((x+1,10,x+6,13),fill=11)
for x in range(16,116,8):
    d.point((x,10),fill=0);d.point((x,35),fill=0)
for x in (8,48,88,120):
    d.rectangle((x,16,x+15,31),fill=10,outline=0)
# Espuma fragmentada a lo largo de la línea de flotación.
for x in range(9,124,12):
    d.line((x,41,x+7,41),fill=3);d.line((x+3,42,x+9,42),fill=4)
boss_rows=tile_image(boss)
boss_scene=[[sea[(x*3+y*5)%8] for x in range(24)] for y in range(24)]
for y,row in enumerate(boss_rows):boss_scene[y+2][3:21]=row
for x in (4,9,14,18):
    boss_scene[4][x:x+2]=turret_rows[8]
    boss_scene[5][x:x+2]=turret_rows[9]
boss_scene.extend([[sea[(x*3+y*5)%8] for x in range(24)] for y in range(24,28)])
OUT.joinpath('boss_scene.bin').write_bytes(words(boss_scene))
victory_rows=[[1]*32 for _ in range(24)]
for row,label in ((4,'NEPTUNO ATACA'),(8,'CONVOY DESTRUIDO'),(11,'RODAS II DESTRUIDO'),(16,'PULSA BOTON 1'),(21,'TONY C. WARE')):
    start=(32-len(label))//2
    victory_rows[row][start:start+len(label)]=[font_ids[c] for c in label]
OUT.joinpath('victory.bin').write_bytes(words(victory_rows))
assert len(tiles)<=320,len(tiles)
OUT.joinpath("background.bin").write_bytes(b''.join(tiles).ljust(320*32,b'\0'))
OUT.joinpath("world.bin").write_bytes(words(world))
OUT.joinpath("hud.bin").write_bytes(words(hud_rows))

OUT.joinpath("palette.bin").write_bytes(bytes(BG+SP))


def pack_stage(patterns,scene,worlddata,extra_keep=()):
    # Reciclar sólo tiles que esta fase no referencia; índices del HUD invariables.
    fixed={0,1,*font_ids.values()}
    for rows in (hud_rows,score_ids,life_rows,turret_rows):
        fixed.update(t for row in rows for t in row)
    fixed.update(extra_keep)
    used={t for rows in (scene,worlddata) for row in rows for t in row}
    new=sorted(used-fixed)
    slots=[i for i in range(320) if i not in fixed]
    assert len(new)<=len(slots),(len(new),len(slots))
    mapping={i:i for i in fixed};mapping.update(zip(new,slots))
    out=[bytes(32)]*320
    for old,idx in mapping.items():out[idx]=patterns[old]
    return b''.join(out),[[mapping[t] for t in row] for row in scene],[[mapping[t] for t in row] for row in worlddata]

# Mediterráneo aportado: mar, acantilados, costa y convoy sin torretas añadidas.
terrain=native_asset('03_terreno_16x16_paleta_SMS_RGBA.png',(0,0,112,112),(112,112),BG)
macros={}
for key,xy in {'water':(1,5),'sand':(3,0),'grass':(5,2),'edge':(0,4)}.items():
    xx,yy=xy
    patch=terrain.crop((xx*16+1,yy*16+1,xx*16+15,yy*16+15)).resize((16,16),Image.Resampling.NEAREST)
    if key=='water':
        # Mar menos ruidoso: detalles del recurso sobre azul continuo, sin bordes de hoja.
        for py in range(16):
            for px in range(16):
                if patch.getpixel((px,py)) in (0,1) or (px+py)%3:patch.putpixel((px,py),2)
        water_patch=patch.copy()
    if key=='sand':
        patch=terrain.crop((53,2,62,10)).resize((16,16),Image.Resampling.NEAREST)
    if key=='edge':patch=patch.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    macros[key]=tile_image(patch)
new_world=[[0]*24 for _ in range(112)]
for my in range(56):
    coast=8+round(sin(my*pi/16))
    for mx in range(12):
        name='water' if mx<coast else 'edge' if mx==coast else 'sand' if mx==coast+1 else 'grass'
        for j,row in enumerate(macros[name]):new_world[my*2+j][mx*2:mx*2+2]=row
ship=native_asset('04_flota_y_decoracion_RGBA.png',(30,275,185,550),(32,64),BG,True)
for py in range(64):
    for px in range(32):
        if ship.getpixel((px,py))==0:ship.putpixel((px,py),water_patch.getpixel((px%16,py%16)))
shiprows=tile_image(ship)
for sx,sy in ((5,8),(10,48),(3,84)):
    for j,row in enumerate(shiprows):new_world[sy+j][sx:sx+4]=row
packed,boss_scene,new_world=pack_stage(tiles,boss_scene,new_world)
OUT.joinpath('background.bin').write_bytes(packed)
OUT.joinpath('boss_scene.bin').write_bytes(words(boss_scene))
OUT.joinpath('world.bin').write_bytes(words(new_world))

# Banco de Grecia: mismos índices comunes (HUD/torretas), arte exclusivo.
f1_tiles,f1_lookup=tiles,lookup
tiles=list(shared_tiles);lookup=dict(shared_lookup)
greek_palette=list(BG)
greek_palette[1:6]=[0x20,0x34,0x38,0x3d,0x3e]
greek_palette[12:15]=[0x3f,0x3a,0x2a]
greek_sheet=native_asset('GRECIA_terreno_16x16_SMS_RGBA.png',(0,0,128,128),(128,128),greek_palette)
greek_macros={}
for name,num in [('water',0),('coast',21),('sand',25),('city',35)]:
    xx=(num%8)*16;yy=(num//8)*16
    patch=greek_sheet.crop((xx,yy,xx+16,yy+16))
    if name=='water':
        # Olitas del motor, mismo azul que el tileset.
        patch=Image.new('P',(16,16),1);d=ImageDraw.Draw(patch);d.line((3,5,5,5),fill=2);d.line((11,13,13,13),fill=3)
    greek_macros[name]=tile_image(patch)
greek_world=[[0]*24 for _ in range(112)]
for my in range(56):
    coast=7+round(sin(my*pi/16))
    for mx in range(12):
        name='water' if mx<coast else 'coast' if mx==coast else 'sand' if mx==coast+1 or my%4==0 else 'city'
        for j,row in enumerate(greek_macros[name]):greek_world[my*2+j][mx*2:mx*2+2]=row
# Templo del nuevo tileset, reducido conservando frontón y columnata.
temple=native_asset('GRECIA_TEMPLO_RGBA.png',(0,0,190,129),(32,24),greek_palette,True)
for py in range(24):
    for px in range(32):
        if temple.getpixel((px,py))==0:temple.putpixel((px,py),9)
temple_rows=tile_image(temple)
for yy in (12,34,70,94):
    for j,row in enumerate(temple_rows):greek_world[yy+j][20:24]=row
# Isleta fortificada bajo la torreta naval y muelle costero.
for yy in range(4,11):
    for xx in range(6,10):greek_world[yy][xx]=beach[(xx+yy)%4]
greek_world[7][7:9]=turret_rows[8];greek_world[8][7:9]=turret_rows[9]
rodas=native_asset('NEPTUNO_RODAS_II_RGBA.png',(0,0,450,290),(128,48),greek_palette)
rodas_rows=tile_image(rodas)
greek_scene=[[sea[(x*3+y*5)%8] for x in range(24)] for y in range(28)]
for yy,row in enumerate(rodas_rows):greek_scene[yy+2][4:20]=row
# Los cuatro módulos armados son blancos independientes; núcleo visible entre ellos.
# Rodas conserva íntegros su núcleo y armamento del dibujo aportado.
packed,greek_scene,greek_world=pack_stage(tiles,greek_scene,greek_world)
OUT.joinpath('background2.bin').write_bytes(packed)
OUT.joinpath('world2.bin').write_bytes(words(greek_world))
OUT.joinpath('boss_scene2.bin').write_bytes(words(greek_scene))
OUT.joinpath('palette2.bin').write_bytes(bytes(greek_palette))
print('Grecia: banco compactado de 320 tiles')
tiles,lookup=f1_tiles,f1_lookup

sprite_tiles=[]; sprite_ids={}; sprite_visible=[0]*64
def sprite(name,im):
    sprite_ids[name]=64+len(sprite_tiles)
    for y in range(0,im.height,8):
        for x in range(0,im.width,8):
            part=im.crop((x,y,x+8,y+8))
            sprite_tiles.append(planar(part))
            sprite_visible.append(int(any(part.tobytes())))
# Metasprites originales. Tres columnas para los cazas, siluetas de 24 px.
def fighter(bank=0,flame=0):
    im=Image.new('P',(24,24));d=ImageDraw.Draw(im)
    # La inclinación cambia el contorno, la luz y la anchura de las alas.
    l=1+max(bank,0)*4;r=22+min(bank,0)*4;c=11+bank
    d.polygon([(c,0),(c+2,5),(c+3,10),(r,15),(r,19),(c+4,17),(c+4,21),(c-3,21),(c-3,17),(l,19),(l,15),(c-2,10),(c-1,5)],fill=1)
    d.polygon([(c,2),(c+1,6),(c+2,12),(r-1,16),(r-1,17),(c+3,15),(c+3,19),(c-2,19),(c-2,15),(l+1,17),(l+1,16),(c-1,12)],fill=2)
    d.line((c,2,c,7),fill=5);d.line((c+1,6,c+1,9),fill=4)
    d.rectangle((c-1,8,c+1,11),fill=1);d.line((c,8,c,10),fill=7)
    d.line((l+2,16,c-3,13),fill=5 if bank<=0 else 3)
    d.line((c+4,13,r-2,16),fill=5 if bank>=0 else 3)
    d.line((c-2,13,c-2,18),fill=4);d.line((c+2,13,c+2,18),fill=3)
    for x in (c-3,c+3):
        d.rectangle((x,18,x+1,20),fill=9);d.point((x,18),fill=5)
        d.line((x,21,x,22+flame),fill=10);d.point((x,21),fill=5)
    return im
for bank,name in ((0,'player'),(-1,'player_left'),(1,'player_right')):
    sprite(name+'0',fighter(bank,0))
# Recursos normalizados del paquete vigente: se remapean a UNA paleta de sprites.
for family,folder,files,size in [
 ('interceptor','NAVE_VERTICAL',['abajo_00.png','abajo_01.png'],(24,24)),
 ('bomber','DRON',['dron_00.png','dron_01.png'],(24,24)),
 ('soldier','SOLDADO',['apuntado_S_00.png','apuntado_S_01.png'],(16,16)),
 ('tank','TANQUE_SIRIA',['S_00.png','S_01.png'],(24,24))]:
    for f,file in enumerate(files):
        path=ROOT/'art/resources/02_ENEMIGOS_Y_JEFES'/folder/'frames_rgba'/file
        source=Image.open(path)
        sprite(family+str(f),native_asset(str(path.relative_to(ROOT/'art')),(0,0,*source.size),size,SP,True))
# Formaciones y enjambres tienen versiones compactas: nunca saturar una línea con tres alas anchas.
for name,folder,file,size in [('formation','NAVE_VERTICAL','abajo_00.png',(16,24)),('swarm','DRON','dron_00.png',(16,16))]:
    path=ROOT/'art/resources/02_ENEMIGOS_Y_JEFES'/folder/'frames_rgba'/file
    im=Image.open(path)
    sprite(name,native_asset(str(path.relative_to(ROOT/'art')),(0,0,*im.size),size,SP,True))
for name in ('bullet','bullet2','bullet3','shell'):
    im=Image.new('P',(8,8));d=ImageDraw.Draw(im)
    if name=='shell':
        d.ellipse((0,0,7,7),fill=1);d.ellipse((1,1,6,6),fill=2);d.ellipse((2,2,5,5),fill=10);d.rectangle((3,2,4,3),fill=5)
    elif name=='bullet':
        d.rectangle((2,0,5,7),fill=1);d.rectangle((3,0,4,6),fill=10);d.line((3,0,3,4),fill=5)
    else:
        for x in (0,5):
            d.rectangle((x,0,x+2,7),fill=1);d.line((x+1,0,x+1,6),fill=5 if name=='bullet3' else 10)
        if name=='bullet3':d.line((3,2,3,7),fill=7)
    sprite(name,im)
for kind in ('power','repair'):
    for f in range(2):
        im=Image.new('P',(16,16));d=ImageDraw.Draw(im)
        d.rounded_rectangle((0,0,15,15),radius=3,fill=1)
        d.rounded_rectangle((1,1,14,14),radius=2,outline=5 if f else 10)
        d.rectangle((3,3,12,12),fill=9);d.line((3,3,12,3),fill=8)
        if kind=='power':text(im,(5,5),'P',10)
        else:d.rectangle((7,5,8,10),fill=12);d.rectangle((5,7,10,8),fill=12)
        sprite(kind+str(f),im)
for k in (0,2):
    im=Image.new('P',(16,16));d=ImageDraw.Draw(im)
    d.ellipse((k, k,15-k,15-k),fill=1)
    for a in range(8):
        dx=round(7*sin(a*pi/4));dy=round(7*sin(a*pi/4+pi/2))
        d.line((8,8,8+dx,8+dy),fill=2,width=3)
    d.ellipse((3+k,3+k,12-k,12-k),fill=10);d.ellipse((5,5,10,10),fill=5)
    sprite('explosion'+str(k),im)
OUT.joinpath('sprite_visible.bin').write_bytes(bytes(sprite_visible).ljust(256,b'\0'))
assert len(sprite_tiles)<=128,len(sprite_tiles)
OUT.joinpath("sprites.bin").write_bytes(b''.join(sprite_tiles).ljust(128*32,b'\0'))
constants={**{f'SPR_{k.upper()}':v for k,v in sprite_ids.items()},'SPR_TURRET0':0,'TILE_LIFE':life_id,**{f'DIGIT_{ch}':font_ids[ch] for ch in '0123456789'},'TILE_BLACK':1}
OUT.joinpath("constants.inc").write_text('\n'.join(f'{k} equ {v}' for k,v in constants.items())+'\n')
OUT.joinpath("font_ids.bin").write_bytes(b''.join(font_ids[ch].to_bytes(2,'little') for ch in '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ .-'))
print(f'Fondo compactado a 320 tiles, {len(sprite_tiles)} tiles de sprites')

# Cinco escenarios y cinco bancos exclusivos de jefe. No coexisten sus tiles.
from math import cos
RESOURCE=ROOT/'art/resources'
phase_names=['01_MEDITERRANEO','02_GRECIA','03_SIRIA','04_FRANCIA_NOCHE','05_BARCELONA']
boss_names=['01_ACORAZADO_GLACIAL','02_RODAS_II','03_TANQUE_MAESTRO','04_EIFFEL_MUTANTE','05_TRONO_HELADO_XV']
phase_palettes=[BG,greek_palette,list(BG),list(BG),list(BG)]
phase_palettes[2][1:6]=[0x1b,0x0b,0x2f,0x2a,0x3e]
phase_palettes[2][12:15]=[0x05,0x09,0x0e]
phase_palettes[3][1:6]=[0x10,0x20,0x31,0x35,0x3d]
phase_palettes[3][12:15]=[0x11,0x25,0x30]
phase_palettes[4][1:6]=[0x20,0x34,0x38,0x3d,0x3e]
phase_palettes[4][12:15]=[0x08,0x0d,0x3a]
for stage in range(3,6):
    tiles=list(shared_tiles);lookup=dict(shared_lookup)
    pal=phase_palettes[stage-1]
    sheet=native_asset('resources/01_TERRENOS/'+phase_names[stage-1]+'/terreno_16x16_SMS_RGBA.png',(0,0,128,128),(128,128),pal)
    # Espacio central despejado; los edificios y accidentes quedan en los laterales.
    selected=[0,1,9,18,32,33,41,49] if stage==3 else [0,1,27,32,33,41,49,50]
    macro=[]
    for num in selected:
        xx=num%8*16;yy=num//8*16
        patch=sheet.crop((xx,yy,xx+16,yy+16))
        if num==0:
            # Rebajar el ruido del suelo bajo los proyectiles, manteniendo su textura.
            for y in range(16):
                for x in range(16):
                    patch.putpixel((x,y),2 if ((x*31+y*17+x*y*7)%29)==0 else 1)
        macro.append(tile_image(patch))
    worldn=[[0]*24 for _ in range(112)]
    for my in range(56):
        for mx in range(12):
            num=0 if 2<=mx<=8 else 1+(my//4+mx)%3
            if my%14 in (0,1):num=4 if mx%4 else 5
            for j,row in enumerate(macro[num]):worldn[my*2+j][mx*2:mx*2+2]=row
    if stage in (4,5):
        landmark='TORRE_EIFFEL_RGBA.png' if stage==4 else 'SAGRADA_FAMILIA_RGBA.png'
        f=RESOURCE/'01_TERRENOS'/phase_names[stage-1]/landmark
        pic=Image.open(f);im=native_asset(str(f.relative_to(ROOT/'art')),(0,0,*pic.size),(32,48),pal,True)
        for y in range(48):
            for x in range(32):
                if im.getpixel((x,y))==0:im.putpixel((x,y),1)
        rows=tile_image(im)
        for offset in (24,72):
            for j,row in enumerate(rows):worldn[offset+j][20:24]=row
    packed,_,worldn=pack_stage(tiles,[],worldn)
    OUT.joinpath(f'background{stage}.bin').write_bytes(packed)
    OUT.joinpath(f'world{stage}.bin').write_bytes(words(worldn))
for stage,pal in enumerate(phase_palettes,1):OUT.joinpath(f'palette{stage}.bin').write_bytes(bytes(pal))
# Los índices fijos mantienen HUD, fuentes y vida válidos durante la carga de jefe.
# El jefe se ajusta proporcionalmente: nunca estirar una nave vertical hasta hacerla horizontal.
boss_targets=[];manifest=[]
for stage,name in enumerate(boss_names,1):
    tiles=list(shared_tiles);lookup=dict(shared_lookup)
    pal=phase_palettes[stage-1]
    path=RESOURCE/'02_ENEMIGOS_Y_JEFES'/name/'frames_rgba/activo_00.png'
    pic=Image.open(path).convert('RGBA');pic=pic.crop(pic.getbbox())
    scale=min(160/pic.width,88/pic.height)
    w=max(8,round(pic.width*scale));h=max(8,round(pic.height*scale))
    # Ajuste al presupuesto: eliminar originales de torretas de este banco sin alterar sus IDs fijos.
    canvas=Image.new('P',(192,112),1)
    rgba=pic.resize((w,h),Image.Resampling.LANCZOS)
    rgb=[((c&3)*85,((c>>2)&3)*85,((c>>4)&3)*85) for c in pal]
    converted=Image.new('P',(w,h));converted.putdata([1 if px[3]<112 else min(range(16),key=lambda i:sum((px[k]-rgb[i][k])**2 for k in range(3))) for px in rgba.get_flattened_data()])
    x=(192-w)//2;y=8;canvas.paste(converted,(x,y))
    # Cuatro puertos reconocibles: borde oscuro y LED rojo, integrados en el casco.
    # Buscar cuatro emplazamientos que realmente estén sobre píxeles del casco.
    candidates=[]
    for yy in range(16,y+h-8,8):
        valid=[]
        for xx in range((x//8)*8,x+w-7,8):
            opaque=sum(0<=xx+dx-x<w and 0<=yy+dy-y<h and rgba.getpixel((xx+dx-x,yy+dy-y))[3]>=112 for dy in range(8) for dx in range(8))
            if opaque>=48:valid.append(xx)
        if len(valid)>=4:candidates.append((len(valid)-abs(yy-(y+h*.55))*.03,yy,valid))
    assert candidates,name
    _,target_y,valid=max(candidates)
    xs=[valid[round((len(valid)-1)*f)] for f in (.1,.35,.65,.9)]
    assert len(set(xs))==4
    d=ImageDraw.Draw(canvas)
    for xx in xs:
        d.rectangle((xx+1,target_y+1,xx+6,target_y+6),fill=0)
        d.line((xx+2,target_y+1,xx+5,target_y+1),fill=6)
        d.rectangle((xx+2,target_y+3,xx+5,target_y+5),fill=15)
    scene=tile_image(canvas);scene.extend([[0]*24 for _ in range(28-len(scene))])
    # El atlas de jefe necesita HUD/cifras, pero no las torretas de costa.
    saved_turrets=turret_rows;turret_rows=[]
    dead=Image.new('P',(8,8),10);dd=ImageDraw.Draw(dead)
    dd.rectangle((0,0,7,7),outline=0);dd.line((2,2,5,5),fill=7);dd.line((2,5,5,2),fill=7)
    while len(tiles)<=319:tiles.append(bytes(32))
    # El tile319 puede estar referenciado por el dibujo: moverlo antes de reservarlo.
    if any(319 in row for row in scene):
        moved=len(tiles);tiles.append(tiles[319]);scene=[[moved if t==319 else t for t in row] for row in scene]
    tiles[319]=planar(dead)
    packed,scene,_=pack_stage(tiles,scene,[],extra_keep=(319,))
    turret_rows=saved_turrets
    OUT.joinpath(f'boss_background{stage}.bin').write_bytes(packed)
    OUT.joinpath(f'boss_scene{stage}.bin').write_bytes(words(scene))
    boss_targets.append(xs+[target_y])
    manifest.append({'stage':stage,'boss':name,'size':[w,h],'targets':xs,'target_y':target_y})
OUT.joinpath('boss_targets.bin').write_bytes(bytes(v for row in boss_targets for v in row))
OUT.joinpath('resource_manifest.json').write_text(json.dumps(manifest,indent=2))

# La pantalla de título tiene su propio banco gráfico. Se carga con vídeo apagado.
play_tiles=len(tiles)
tiles=[];lookup={}
# Conversión determinista del logo aportado al formato nativo de tiles SMS.
# Se conserva el dibujo, se limita a 16 colores y se rasteriza a 216x96.
TITLE_PALETTE=[0x00,0x10,0x20,0x30,0x3c,0x3d,0x3f,0x01,0x02,0x03,0x0b,0x0f,0x15,0x25,0x2a,0x3e]
palette_rgb=[((c&3)*85,((c>>2)&3)*85,((c>>4)&3)*85) for c in TITLE_PALETTE]
source=Image.open(ROOT/'art/logo_rgba.png').convert('RGBA')
source=Image.alpha_composite(Image.new('RGBA',source.size,(0,0,0,255)),source).convert('RGB')
logo=source.crop((140,0,1266,512)).resize((240,108),Image.Resampling.LANCZOS)
indexed=Image.new('P',logo.size)
indexed.putdata([min(range(16),key=lambda i:sum((rgb[k]-palette_rgb[i][k])**2 for k in range(3))) for rgb in list(logo.get_flattened_data())])
title=Image.new('P',(256,192),0)
title.paste(indexed,(8,0));d=ImageDraw.Draw(title)
d.line((32,111,223,111),fill=3)
d.line((48,113,207,113),fill=4)
text(title,(128,143),'PULSA BOTON 1',6,1,True)
text(title,(128,179),'2026 TONY C. WARE',4,1,True)
OUT.joinpath('title_palette.bin').write_bytes(bytes(TITLE_PALETTE))
preview=title.copy();preview.putpalette([v for rgb in palette_rgb for v in rgb]+[0]*(768-48))
preview.convert('RGB').save(ROOT/'art/titulo_sms_256x192.png')
title_rows=tile_image(title)
OUT.joinpath('title.bin').write_bytes(words(title_rows))
OUT.joinpath('title_patterns.bin').write_bytes(b''.join(tiles))
with OUT.joinpath('constants.inc').open('a') as f:f.write(f'TITLE_PATTERN_BYTES equ {len(tiles)*32}\n')
assert len(tiles)<=448,len(tiles)
print(f'Juego: bancos de 320 tiles BG, {len(sprite_tiles)}/128 sprites. Título {len(tiles)} tiles.')

# Rótulo del usuario convertido a un banco temporal de 64 tiles (256..319).
warning=Image.open(ROOT/'art/aviso_rgba.png').convert('RGBA')
warning=Image.alpha_composite(Image.new('RGBA',warning.size,(0,0,0,255)),warning).convert('RGB')
warning=warning.crop((65,110,2120,650)).resize((128,32),Image.Resampling.LANCZOS)
rgb_bg=[((c&3)*85,((c>>2)&3)*85,((c>>4)&3)*85) for c in BG]
warn=Image.new('P',(128,32))
warn.putdata([min((0,7,15,6),key=lambda i:sum((rgb[k]-rgb_bg[i][k])**2 for k in range(3))) for rgb in warning.get_flattened_data()])
inner=warn.resize((120,24),Image.Resampling.NEAREST)
warn=Image.new('P',(128,32),1);warn.paste(inner,(4,4));d=ImageDraw.Draw(warn)
d.rectangle((0,0,127,31),outline=11);d.rectangle((1,1,126,30),outline=6)
d.line((5,2,122,2),fill=7);d.line((5,29,122,29),fill=7)
for x in (2,124):
    for y in (2,28):d.rectangle((x,y,x+1,y+1),fill=8)
tiles=[];lookup={}
warning_map=tile_image(warn)
assert len(tiles)<=64,len(tiles)
OUT.joinpath('warning_patterns.bin').write_bytes(b''.join(tiles).ljust(2048,b'\0'))
OUT.joinpath('warning_map.bin').write_bytes(words([[t+256 for t in row] for row in warning_map]))
print(f'Aviso: {len(tiles)} tiles temporales')
# Pantallas finales codificadas por rachas para dejar sitio al nuevo flujo.
for name in ('gameover','victory'):
    raw=OUT.joinpath(name+'.bin').read_bytes();ids=[int.from_bytes(raw[i:i+2],'little') for i in range(0,len(raw),2)]
    packed=bytearray();i=0
    while i<len(ids):
        count=1
        while i+count<len(ids) and ids[i+count]==ids[i] and count<255:count+=1
        packed.extend((count,ids[i]&255,ids[i]>>8));i+=count
    packed.append(0);OUT.joinpath(name+'_rle.bin').write_bytes(packed)

# Final aportado: conservar escena y corregir únicamente el rótulo inferior.
endroot=ROOT/'art/ending'
raw=(endroot/'tiles_4bpp.bin').read_bytes()
endtiles=[raw[i:i+32] for i in range(0,len(raw),32)]
raw=(endroot/'tilemap_32x24.bin').read_bytes()
endmap=[int.from_bytes(raw[i:i+2],'little') for i in range(0,len(raw),2)]
# La adaptación original contiene letras fragmentadas a la derecha; cartela limpia.
for yy in range(21,24):
    for xx in range(18,32):endmap[yy*32+xx]=-1
used={t&511 for t in endmap if t>=0}
free=[i for i in range(448) if i not in used]
# Liberar unos patrones de uso escaso mediante la aproximación más próxima.
from collections import Counter
while len(free)<8:
    counts=Counter(t&511 for t in endmap if t>=0)
    options=sorted(counts,key=lambda k:counts[k])[:32]
    ints=[int.from_bytes(t,'little') for t in endtiles]
    _,old,replacement=min((counts[i]*(ints[i]^ints[j]).bit_count(),i,j) for i in options for j in counts if i!=j)
    endmap=[(t&~511)|replacement if t>=0 and t&511==old else t for t in endmap]
    free.append(old)
def endtile(im):
    data=planar(im)
    for i,t in enumerate(endtiles):
        if t==data:
            if i in free:free.remove(i)
            return i
    assert free,'Sin espacio para el rótulo final'
    i=free.pop();endtiles[i]=data;return i
blank=endtile(Image.new('P',(8,8),0))
endmap=[blank if t<0 else t for t in endmap]
for j,ch in enumerate('THE END'):
    im=Image.new('P',(8,8),0);text(im,(1,0),ch,15)
    endmap[22*32+23+j]=endtile(im)
OUT.joinpath('ending.bin').write_bytes(b''.join(endtiles)+b''.join(t.to_bytes(2,'little') for t in endmap)+(endroot/'palette_sms.bin').read_bytes())
