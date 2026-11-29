import sys, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1] / 'pruebas' / 'emulador'))
from harness import *
st=int(sys.argv[1]); g=Game(st); g.step(10); g.fire=False; g.dx=0
tracks=[]; cur={}   # slot -> track
for f in range(4300):
    g.step()
    raw=g.peek('enemies',48)
    for i in range(6):
        r=raw[i*8:i*8+8]
        if r[0]==255 or r[0]>200:
            cur.pop(i,None); continue
        t=cur.get(i)
        if t is None or t['pat']!=r[7]:
            t={'pat':r[7],'start':f,'pts':[],'kind':r[2]}; cur[i]=t; tracks.append(t)
        t['pts'].append((r[1],r[0]))
    if g.peek('boss_state')!=0: break
json.dump(tracks,open(f'tr{st}.json','w'))
print(st,len(tracks))
