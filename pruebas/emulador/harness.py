import sys, re
from sms import SMS
import os
from pathlib import Path
# PROJ puede apuntar a otra carpeta «proyecto»; por defecto la hermana de pruebas/.
P=os.environ.get('PROJ', str(Path(__file__).resolve().parents[2] / 'proyecto')).rstrip('/') + '/'
def load_syms():
    d={}
    for l in open(P+'build/symbols.sym'):
        m=re.match(r'(\w+): EQU 0x([0-9A-F]+)',l)
        if m: d[m.group(1)]=int(m.group(2),16)
    return d
SY=load_syms()
class Game:
    def __init__(self, stage=1, cheat=True, rom=None):
        rom=bytearray(rom or open(P+'build/NEPTUNO_ATACA_SMS_V1.0.sms','rb').read())
        a=SY['start_game']; assert rom[a]==0x3e
        rom[a+1]=stage
        self.m=SMS(rom); self.cheat=cheat
        self.fire=True; self.dx=0; self.dy=0
        self.m.run(60); self.m.run(3,pad=0xEF); self.m.run(2,pad=0xFF)
        if cheat: self.poke('cheat_enabled',1)
    def peek(self,n,k=1):
        a=SY[n]&0x1FFF
        return self.m.ram[a] if k==1 else bytes(self.m.ram[a:a+k])
    def poke(self,n,v): self.m.ram[SY[n]&0x1FFF]=v
    def pad(self,f):
        p=0xFF
        if self.fire and f%6<3: p&=~0x10
        if self.dx<0: p&=~0x04
        if self.dx>0: p&=~0x08
        if self.dy<0: p&=~0x01
        if self.dy>0: p&=~0x02
        return p
    def step(self,n=1):
        self.m.run(n,pad=self.pad)
    def actors(self):
        raw=self.peek('enemies',48)
        out=[]
        for i in range(6):
            r=raw[i*8:i*8+8]
            if r[0]!=255: out.append(r)
        return out

from cyc import cost
def run_timed(m, pad=0xFF):
    """Ejecuta un cuadro devolviendo los T-estados aproximados de CPU."""
    c=m.cpu; t=0; n=0
    while not c.halted and n<40000:
        pc0=c.pc; sp0=c.sp
        op=m.rd(pc0); nx=m.rd(pc0+1)
        c.step()
        t+=cost(op,nx,pc0,c.pc,sp0,c.sp,0); n+=1
    m.status|=0x80; m.frame+=1
    if m.regs[1]&0x20: c.interrupt()
    return t
