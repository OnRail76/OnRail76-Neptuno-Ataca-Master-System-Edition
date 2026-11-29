"""Partida completa por mando: dos fases, ambas familias y todos los patrones."""
import run_sms as t
from pilot_v02 import pilot
from check_v02 import arr,actors
import numpy as np,json,hashlib

t.step(100);t.buttons={0}
while t.val('state')!=1:t.step()
t.step(12)
base=t.stats[1];patterns={i:set() for i in range(1,6)};states={i:[] for i in range(1,6)};weapons=set();flashes=set();rear=[];peak=0;overflows=0;previous=None;miss=[];transition=0
captures=set();stages=set();hp_killed=set();laststage=1
for f in range(28000):
 oldtick=t.word('game_ticks');oldstage=t.val('stage');pause=t.val('respawn_timer')
 pilot();t.step()
 stage=t.val('stage');stages.add(stage);boss=t.val('boss_state')
 if stage!=laststage:transition=20;laststage=stage
 if transition:transition-=1
 elif t.val('state')==1:
  wanted=oldtick if pause else (oldtick+1)&65535
  if t.word('game_ticks')!=wanted:miss.append([f,oldtick,t.word('game_ticks')])
 assert t.stats[1]==base,('Escritura activa',f)
 if not states[stage] or states[stage][-1]!=boss:states[stage].append(boss)
 for a in actors():
  patterns[stage].add(a[7])
  if a[2]==3:assert stage==3,('Tanque fuera de Siria',stage,a)
  if a[7]==5:
   assert a[2]==1,('Avión por retaguardia',a)
   rear.append(stage)
 weapons.add(t.val('weapon_level'))
 if boss==5:flashes.add(t.val('warning_visible'))
 if boss==3:hp_killed.add(stage)
 if boss==4:assert t.val('wave_index')==t.symbols['WAVE_COUNT']
 scan=np.zeros(192,int)
 for i in range(64):
  raw=t.vram[0x3f00+i]
  if raw==208:break
  y=(raw+1)&255
  if y<192:scan[y:min(192,y+8)]+=1
 n=int(scan.max());peak=max(peak,n);overflows+=n>8
 key=None
 if 210<t.word('game_ticks')<215:key=f'fase{stage}'
 if stage==1 and any(a[7]==5 for a in actors()):key='drones_retaguardia'
 if any(a[2]==3 for a in actors()):key='tanques_siria'
 if any(a[2]==2 for a in actors()):key=f'soldados_{stage}'
 if boss==5 and t.val('warning_visible'):key='aviso_jefe'
 if boss==2:key=f'jefe{stage}'
 if key and key not in captures:t.snap('v06_'+key+'.png');captures.add(key)
 if t.val('state')!=1:break
assert t.val('state')==3,(f,t.val('state'),t.val('lives'))
assert stages==set(range(1,6)) and hp_killed==stages
assert set.union(*patterns.values())==set(range(15)),patterns
assert all(set(range(1,12))<=v for v in patterns.values()),patterns
assert 14 in patterns[3] and all(14 not in patterns[k] for k in (1,2,4,5)),patterns
assert flashes=={0,1} and set(rear)==set(range(1,6))
assert not miss,miss[:10]
assert arr('boss_hp',4)==[0]*4
score=t.word('score');t.buttons={0};t.step(200);assert t.val('state')==3
t.snap('v06_final.png')
t.buttons.clear();t.step(3);t.buttons={0};t.step(15);assert t.val('state')==0
t.buttons.clear();t.step(4);t.buttons={0};t.step(20)
assert t.val('stage')==1 and t.val('state')==1 and t.word('score')==0
result={'region':t.region.decode(),'sha256':hashlib.sha256(t.rom).hexdigest(),'frames':f+1,'ram_modified':False,'stages':sorted(stages),'patterns':{k:sorted(v) for k,v in patterns.items()},'boss_states':states,'rear_only_drones':True,'tanks_only_syria':True,'weapons':sorted(weapons),'active_display_writes':t.stats[1]-base,'missed_updates':len(miss),'peak_sprites_line':peak,'overflow_frames':overflows,'score':score,'victory_restart':True}
p=t.ROOT/'build'/('validacion_v06_'+t.region.decode()+'.json');p.write_text(json.dumps(result,indent=2));print(json.dumps(result))
