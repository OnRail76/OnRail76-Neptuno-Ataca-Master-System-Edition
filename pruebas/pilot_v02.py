"""Mando automático para la grabación. Sólo lee estado; no altera RAM."""
import run_sms as t
from check_v02 import arr,actors
import math

def pilot():
 px,py=t.val('player_x'),t.val('player_y')
 ac=actors();target=80;yy=150
 if t.val('boss_state')==2:
  hp=arr('boss_hp',4)
  target=arr('boss_x',4)[next((i for i,h in enumerate(hp) if h),0)]-4
 elif t.val('pickup_y')<174:
  target=t.val('pickup_x')-4;yy=max(74,min(152,t.val('pickup_y')+15))
 elif ac:
  valid=[a for a in ac if a[0]<110]
  if valid:
   enemy=min(valid,key=lambda a: -a[2]*100+a[0])
   target=max(8,min(160,enemy[1]+(6 if enemy[5]==1 else -6)))
 elif t.val('turret_y')<120 and t.val('turret_hp') and not t.val('boss_state'):
  target=t.val('turret_x')-4
 shells=arr('enemy_shots',80)
 options=[(0,0,set()),(-3,0,{6}),(3,0,{7}),(0,-3,{4}),(0,3,{5}),(-3,-3,{6,4}),(3,-3,{7,4}),(-3,3,{6,5}),(3,3,{7,5})]
 best=None
 for dx,dy,buttons in options:
  nx=max(0,min(168,px+dx));ny=max(8,min(166,py+dy))
  cost=abs(nx-target)*0.23+abs(ny-yy)*0.36
  for i in range(0,80,10):
   s=shells[i:i+10]
   if s[0]==255:continue
   major=max(1,s[8]);vx=2*s[2]/major*(1 if s[3]==1 else -1);vy=2*s[5]/major*(1 if s[6]==1 else -1)
   for dt in (0,3,6,10):
    ex=s[1]+3+vx*dt;ey=s[0]+3+vy*dt
    cx=max(0,min(168,px+dx*(dt+1)))+12;cy=max(8,min(166,py+dy*(dt+1)))+12
    dd=((ex-cx)/13)**2+((ey-cy)/15)**2
    cost+=22*math.exp(-dd)
  for a in ac:
   cost+=20*math.exp(-(((nx-a[1])/22)**2+((ny-a[0])/23)**2))
  if best is None or cost<best[0]:best=(cost,buttons)
 t.buttons=best[1]|{0}

if __name__=='__main__':
 t.step(100);t.buttons={0}
 while t.val('state')!=1:t.step()
 t.step(12)
 levels=set();deaths=0;last=t.val('lives');actors_max=0
 for f in range(3500):
  pilot();t.step();levels.add(t.val('weapon_level'));actors_max=max(actors_max,len(actors()))
  if t.val('lives')<last:deaths+=1;print('damage',f,t.val('lives'))
  last=t.val('lives')
  if t.val('state')!=1:
   print('finished',f,t.val('state'),'lives',last,'score',t.word('score'),'weaponlevels',levels,'maxactors',actors_max);break
 else:print('timeout')
