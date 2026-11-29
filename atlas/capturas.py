import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1] / 'pruebas' / 'emulador'))
from harness import *
from sms import SMS
P0=P+'build/NEPTUNO_ATACA_SMS_V1.0.sms'
rom=open(P0,'rb').read()
# título
m=SMS(rom); m.run(150); m.render().save('img/titulo.png')
# partidas por fase
for st in range(1,6):
    g=Game(st); g.step(10)
    g.fire=True
    for f in range(900):
        g.dx=1 if (f//80)%2==0 else -1; g.step()
        if f in (500,):
            g.m.render().save(f'img/juego{st}.png')
    # jefe
    g.poke('wave_index',109); g.fire=False
    for f in range(4000):
        g.step()
        if g.peek('boss_state')==2: break
    g.step(30); g.m.render().save(f'img/jefe{st}.png')
    if st==5:
        # muerte y final
        g.fire=True
        for f in range(5000):
            hp=g.peek('boss_hp',4); bx=g.peek('boss_x',4)
            live=[i for i in range(4) if hp[i]>0]
            if live and g.peek('boss_state')==2:
                tx=bx[live[0]]-3; px=g.peek('player_x'); g.dx=1 if px<tx-1 else (-1 if px>tx+1 else 0)
            else: g.dx=0
            g.step()
            if g.peek('boss_state')==3: break
        g.step(60); g.m.render().save('img/muerte5.png')
        for f in range(4000):
            g.step()
            if g.peek('state')==3: break
        g.step(400); g.m.render().save('img/final.png')
# game over
g=Game(1,cheat=False); g.fire=False; g.step(10)
g.m.ram[SY['score']&0x1FFF]=0x39; g.m.ram[(SY['score']&0x1FFF)+1]=0x30
for f in range(6000):
    g.step()
    if g.peek('state')==2: break
g.step(300); g.m.render().save('img/gameover.png')
print('ok')
