import run_sms as t
from pilot_v02 import pilot
import json,hashlib

def reset():
 t.buttons=set();t.lib.retro_reset();t.step(100)
 assert t.val('state')==0 and t.val('cheat_enabled')==0

def press(button,frames=3):
 t.buttons={button};t.step(frames);t.buttons=set();t.step(3)

reset();t.snap('titulo_v061.png')
press(5,90);press(8);assert not t.val('cheat_enabled'),'Mantener abajo no son dos pulsaciones'
reset();press(5);press(6);press(5);press(8);assert not t.val('cheat_enabled'),'Entrada incorrecta no reinicia'
reset();press(5);press(5);press(8);assert t.val('cheat_enabled')==1
press(0,15);assert t.val('state')==1 and t.val('cheat_enabled')==1
t.buttons=set();t.step(1000)
assert t.val('lives')==3 and t.val('respawn_timer')==0 and t.val('invulnerable')==0
# El piloto sólo pulsa el mando; el truco debe sobrevivir al cambio de fase.
for f in range(6000):
 pilot();t.step()
 if t.val('stage')==2 and t.word('game_ticks')>40:break
assert t.val('stage')==2 and t.val('cheat_enabled')==1
reset();press(0,15)
for f in range(1000):
 t.step()
 if t.val('lives')<3:break
assert t.val('lives')<3 and t.val('cheat_enabled')==0,'La partida normal debe permitir daño'
result={'region':t.region.decode(),'sha256':hashlib.sha256(t.rom).hexdigest(),'ram_modified':False,'held_down_not_double':True,'incorrect_sequence_rejected':True,'down_down_button2_enabled':True,'1000_frames_without_life_loss':True,'persists_next_stage':True,'normal_damage_and_reset':True}
(t.ROOT/'build'/f'cheat_v061_{t.region.decode()}.json').write_text(json.dumps(result,indent=2));print(result)
