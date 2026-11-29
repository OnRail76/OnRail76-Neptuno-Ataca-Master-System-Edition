"""Muerte natural hasta GAME OVER y retorno; sin editar RAM."""
import run_sms as t
import json,hashlib
t.step(100);t.buttons={0};t.step(15);t.buttons.clear()
for f in range(8000):
 t.step()
 if t.val('state')==2:break
assert t.val('state')==2 and t.val('lives')==0
t.buttons={0};t.step(200);assert t.val('state')==2
t.buttons.clear();t.step(3);t.buttons={0};t.step(15);assert t.val('state')==0
result={'region':t.region.decode(),'sha256':hashlib.sha256(t.rom).hexdigest(),'ram_modified':False,'gameover_release_press':True,'frames_until_gameover':f}
(t.ROOT/'build'/f'gameover_v06_{t.region.decode()}.json').write_text(json.dumps(result,indent=2))
print(result)
