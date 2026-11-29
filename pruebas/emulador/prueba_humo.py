"""Prueba de humo en emulador: recorre cada fase con la nave invulnerable, comprueba que los patrones de
oleada aparecen, destruye al jefe apuntando a sus módulos y verifica el cambio de fase / el final.
Uso: python prueba_humo.py [carpeta_para_capturas]
Requiere Pillow. Primero hay que compilar (python proyecto/build.py)."""
import sys
from pathlib import Path
from harness import Game, run_timed, SY
from PIL import Image

out = Path(sys.argv[1]) if len(sys.argv) > 1 else None
ok = True
for stage in range(1, 6):
    g = Game(stage)
    g.step(10)
    patrones, ts = set(), []
    for f in range(1500):
        g.dx = 1 if (f // 90) % 2 == 0 else -1
        g.m.pad = g.pad(f)
        ts.append(run_timed(g.m))
        patrones |= {r[7] for r in g.actors()}
    ts.sort()
    g.poke('wave_index', 109)
    g.fire = True
    t = None
    for f in range(6000):
        bs, hp, bx = g.peek('boss_state'), g.peek('boss_hp', 4), g.peek('boss_x', 4)
        vivos = [i for i in range(4) if hp[i] > 0]
        if vivos and bs == 2:
            tx, px = bx[vivos[0]] - 3, g.peek('player_x')
            g.dx = 1 if px < tx - 1 else (-1 if px > tx + 1 else 0)
            t = t or f
        else:
            g.dx = 0
        g.step()
        if g.peek('stage') != stage or g.peek('state') != 1:
            break
    avanza = (g.peek('stage') == stage + 1) if stage < 5 else (g.peek('state') == 3)
    ok &= avanza and len(patrones) >= 4
    print(f"fase {stage}: patrones vistos {sorted(patrones)}; jefe vencido en {f - (t or 0)} cuadros; "
          f"avanza={avanza}; T-estados/cuadro media {sum(ts)//len(ts)} p95 {ts[int(len(ts)*.95)]} máx {ts[-1]}")
    if out:
        out.mkdir(exist_ok=True)
        g.m.render().save(out / f"fase{stage}.png")
print("PRUEBA DE HUMO:", "CORRECTA" if ok else "FALLA")
sys.exit(0 if ok else 1)
