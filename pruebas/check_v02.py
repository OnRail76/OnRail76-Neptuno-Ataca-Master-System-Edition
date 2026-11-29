import run_sms as t
import numpy as np
from collections import Counter

def arr(name,n):
 i=t.symbols[name]-0xc000;return list(t.ram[i:i+n])
def actors():
 a=arr('enemies',32);return [a[i:i+8] for i in range(0,32,8) if a[i]!=255]
def autopilot(f):
 t.buttons={0};px=t.val('player_x');py=t.val('player_y')
 pickup=t.val('pickup_y')
 if pickup<180:
  target=t.val('pickup_x')-4;yy=min(150,pickup+15)
 else:
  enemies=actors()
  target=enemies[0][1] if enemies else t.val('turret_x')-4 if t.val('turret_y')<130 and t.val('turret_hp') else 80
  yy=150
 if px<target-3:t.buttons.add(7)
 elif px>target+3:t.buttons.add(6)
 if py<yy-3:t.buttons.add(5)
 elif py>yy+3:t.buttons.add(4)

if __name__=='__main__':
 t.step(100);t.buttons={0}
 while t.val('state')!=1:t.step()
 t.step(15)
 before=t.stats[1];previous=t.word('game_ticks');miss=[];peak=0;over=0;weapons=set();types=set();maxactors=0;maxshells=0;counts=Counter()
 for f in range(3500):
  t.setval('invulnerable',2);autopilot(f);t.step()
  now=t.word('game_ticks')
  if now!=(previous+1)&65535:miss.append((f,previous,now))
  previous=now
  ac=actors();maxactors=max(maxactors,len(ac));types.update(a[2] for a in ac)
  maxshells=max(maxshells,sum(arr('enemy_shots',80)[i]!=255 for i in range(0,80,10)))
  scan=np.zeros(192,int)
  for i in range(t.val('sprite_count')):
   y=(t.ram[i]+1)&255
   if y<192:scan[y:min(y+8,192)]+=1
  p=int(scan.max());peak=max(peak,p);over+=p>8;counts[p]+=1
  weapons.add(t.val('weapon_level'))
  if f in (100,200,300,500,1000):t.snap(f'V02_PLAY_{f}.png')
 print({'missed':len(miss),'examples':miss[:10],'vdp_active_writes':t.stats[1]-before,'peak_sprites':peak,'overflow_frames':over,'hist':dict(counts),'weapons':list(weapons),'types':list(types),'max_actors':maxactors,'max_shells':maxshells,'score':t.word('score')})
