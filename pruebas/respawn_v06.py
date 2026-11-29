"""Muerte y reaparición observadas con entradas de mando, sin editar RAM."""
import run_sms as t
import json,hashlib

t.step(120);t.buttons={0}
while t.val('state')!=1:t.step()
t.buttons.clear();t.step(12)
hz=t.val('video_hz');assert hz==(50 if t.region==b'pal' else 60)
for f in range(1000):
 t.step()
 if t.val('lives')<3:break
else:raise AssertionError('No llegó el impacto de prueba')
assert t.val('respawn_timer')>0
pos=(t.val('player_x'),t.val('player_y'));ticks=t.word('game_ticks');distance=t.word('distance');pause=0
t.buttons={6,4,0}
while t.val('respawn_timer'):
 t.step();pause+=1
 assert t.word('distance')==distance and t.word('game_ticks')==ticks
 if t.val('respawn_timer'):assert (t.val('player_x'),t.val('player_y'))==pos
assert (t.val('player_x'),t.val('player_y'))==(84,152)
assert pause==hz//2,(pause,hz)
assert t.val('invulnerable')==hz*2
t.buttons.clear();duration=0;visible=set()
while t.val('invulnerable'):
 t.step();duration+=1
 if t.val('invulnerable'):assert t.val('lives')==2
 tiles=[]
 for i in range(64):
  if t.vram[0x3f00+i]==208:break
  tiles.append(t.vram[0x3f81+2*i])
 visible.add(any(64<=x<91 for x in tiles))
assert duration==hz*2 and visible=={True,False},(duration,visible)
result={'region':t.region.decode(),'rom_sha256':hashlib.sha256(t.rom).hexdigest(),'ram_modified':False,'pause_frames':pause,'pause_seconds':pause/hz,'invulnerable_frames':duration,'invulnerable_seconds':duration/hz,'world_and_controls_frozen':True,'respawn_position':[84,152],'visible_and_hidden_frames':True}
(t.ROOT/'build'/('reaparicion_v06_'+t.region.decode()+'.json')).write_text(json.dumps(result,indent=2));print(json.dumps(result))
