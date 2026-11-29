"""Guiones de oleadas de NEPTUNO ATACA (compositor de escenas).
Cada entrada: (x, familia, patrón, y, espera, resistencia). `espera` son los cuadros hasta la
siguiente aparición. x=255 pide una columna aleatoria (lluvia).
Familias: 0 interceptor, 1 pesado, 2 soldado, 3 tanque, 4 cuña, 5 insecto.
Patrones: ver NOMBRES (coinciden con pattern_table de main.asm)."""
from pathlib import Path
import json, math

root = Path(__file__).resolve().parent
NOMBRES = ["serpiente", "bloque_a", "lluvia", "pinza", "kamikaze", "francotirador", "orbita0", "orbita1",
           "orbita2", "orbita3", "escolta_lider", "emboscada_inferior", "danmaku", "infanteria", "tanque",
           "bloque_b", "bonus", "salida", "emboscada_lateral", "serpiente_ancha"]
P = {n: i for i, n in enumerate(NOMBRES)}

# Carriles de terreno transitable (ver terrenos.py). X de infantería y tanques por fase.
INFANTERIA = {1: (160, 168), 2: (160, 168), 3: (160, 168), 4: (144, 152, 160), 5: (144, 152, 160)}
TANQUES = {3: (40, 128, 152), 4: (144, 152), 5: (144, 152)}
N_TANQUES = {1: 0, 2: 0, 3: 14, 4: 15, 5: 16}
# Emboscadas laterales de infantería: sólo donde el borde de pantalla es terreno firme (desierto de Siria).
BORDES_LATERALES = {3: (176, 0)}


def e(x, fam, pat, y=0, espera=1, hp=2):
    return (x, fam, P[pat], y, espera, hp)


def enlazar(filas, hueco):
    """Fija la espera de la última entrada de una escena."""
    x, f, p, y, _, hp = filas[-1]
    filas[-1] = (x, f, p, y, hueco, hp)
    return filas


# ------------------------------------------------------------------ escenas aéreas
def serpiente(x, n=5, ancha=False, hueco=70, hp=2):
    pat = "serpiente_ancha" if ancha else "serpiente"
    return enlazar([e(x, 0, pat, 0, 14, hp) for _ in range(n)], hueco)


def bloque(hueco=140, hp=3):
    anclas = (44, 80, 116)
    a = [e(x, 0, "bloque_a", 0, 1, hp) for x in anclas]
    a[-1] = a[-1][:4] + (36,) + a[-1][5:]
    b = [e(x, 0, "bloque_b", 0, 1, hp) for x in anclas]
    return a + enlazar(b, hueco)


def lluvia(n=8, hueco=60, espera=11):
    return enlazar([e(255, 4, "lluvia", 0, espera + (k % 3) * 5, 1) for k in range(n)], hueco)


def pinza(n=3, hueco=90, hp=2):
    f = []
    for _ in range(n):
        f += [e(0, 0, "pinza", 64, 1, hp), e(168, 0, "pinza", 64, 14, hp)]
    return enlazar(f, hueco)


def kamikazes(xs=(30, 100, 150), hueco=90, hp=2):
    return enlazar([e(x, 0, "kamikaze", 0, 34, hp) for x in xs], hueco)


def francotiradores(xs=(24, 84, 144), hueco=120, hp=3):
    return enlazar([e(x, 0, "francotirador", 0, 40, hp) for x in xs], hueco)


def escolta(x=72, hueco=200, hp=10):
    f = [e(x, 1, "escolta_lider", 0, 1, hp)]
    f += [e(x + 4, 5, "orbita%d" % k, 0, 1, 2) for k in range(4)]
    return enlazar(f, hueco)


def emboscada(xs=(24, 84, 144), hueco=130, hp=2):
    return enlazar([e(x, 5, "emboscada_inferior", 168, 48, hp) for x in xs], hueco)


def danmaku(hueco=170, hp=30):
    return [e(72, 1, "danmaku", 0, hueco, hp)]


def bonus(lado=0, n=5, hueco=110):
    x = 0 if lado == 0 else 168
    return enlazar([e(x, 4, "bonus", 0, 9, 1) for _ in range(n)], hueco)


# ------------------------------------------------------------------ escenas terrestres
def infanteria(stage, n=4, hueco=70):
    xs = INFANTERIA[stage]
    return enlazar([e(xs[k % len(xs)], 2, "infanteria", 0, 22 + 8 * (k % 3), 2) for k in range(n)], hueco)


def emboscada_lateral(stage, n=4, hueco=90):
    bordes = BORDES_LATERALES.get(stage)
    if not bordes:
        return infanteria(stage, n, hueco)
    return enlazar([e(bordes[k % len(bordes)], 2, "emboscada_lateral", 24 + 28 * (k % 2), 20, 2) for k in range(n)], hueco)


def columna(stage, tanques, soldados=0, hueco=80, hp=7):
    """Tanques por los carriles de la fase (de dos en dos), con infantería entre medias."""
    lanes = TANQUES[stage]
    t = [e(lanes[k % len(lanes)], 3, "tanque", 0, 38 if k % 2 == 0 else 110, hp) for k in range(tanques)]
    s = [e(INFANTERIA[stage][k % len(INFANTERIA[stage])], 2, "infanteria", 0, 30, 2) for k in range(soldados)]
    mix = []
    while t or s:
        for _ in range(2):
            if t: mix.append(t.pop(0))
        if s: mix.append(s.pop(0))
    return enlazar(mix, hueco)


def plan(stage):
    s = stage
    if s == 1:
        sc = [serpiente(72), lluvia(8), infanteria(1, 3), bloque(), lluvia(8), serpiente(100, 5, True), infanteria(1, 4),
              pinza(2), lluvia(10), kamikazes((40, 120), 80), bloque(), bonus(0), infanteria(1, 3), francotiradores((40, 110)),
              serpiente(60, 5), lluvia(10), pinza(3), bonus(1), serpiente(110, 5, True), lluvia(8)]
    elif s == 2:
        sc = [serpiente(80, 5, True), lluvia(10), infanteria(2, 4), pinza(3), bloque(), kamikazes(), lluvia(8), infanteria(2, 4),
              francotiradores(), bonus(1), serpiente(60, 5), escolta(hp=11), lluvia(10), infanteria(2, 3), bloque(),
              pinza(3), kamikazes((24, 84, 144)), bonus(0), serpiente(100, 5, True), lluvia(8)]
    elif s == 3:
        sc = [serpiente(72), columna(3, 5, 2), lluvia(8), emboscada_lateral(3, 4), kamikazes(), bloque(),
              columna(3, 5, 2), pinza(3), francotiradores(), escolta(hp=12), bonus(0), columna(3, 4, 2),
              emboscada_lateral(3, 4), lluvia(10), kamikazes((30, 100, 150)), bloque(), serpiente(100, 5, True),
              bonus(1), lluvia(8)]
    elif s == 4:
        sc = [serpiente(72, 5, True), columna(4, 5, 2), emboscada(), pinza(3), bloque(), columna(4, 5, 2), lluvia(10),
              escolta(hp=13), kamikazes(), infanteria(4, 4), columna(4, 5, 2), francotiradores(), bonus(1), emboscada((50, 110, 150)),
              danmaku(), serpiente(60, 5), bloque(), lluvia(8), bonus(0)]
    else:
        sc = [serpiente(72, 5, True), columna(5, 6, 2), emboscada(), kamikazes(), danmaku(120), pinza(3), columna(5, 5, 2),
              bloque(), escolta(hp=14), lluvia(10), columna(5, 5, 2), francotiradores(), emboscada((40, 100, 150)),
              bonus(0), danmaku(), serpiente(100, 5, True), bloque(), kamikazes((30, 100, 150)), lluvia(8), bonus(1)]
    return [r for esc in sc for r in esc]


scripts = [plan(s) for s in range(1, 6)]
largo = max(map(len, scripts))
for k, sc in enumerate(scripts):
    # igualar longitudes con lluvia extra en el centro (el motor tiene un único WAVE_COUNT)
    while len(sc) < largo:
        sc.insert(len(sc) // 2, e(255, 4, "lluvia", 0, 12, 1))
    st = k + 1
    tanques = sum(1 for r in sc if r[1] == 3)
    assert tanques == N_TANQUES[st], (st, tanques, N_TANQUES[st])
    for x, fam, pat, y, espera, hp in sc:
        assert 1 <= espera <= 255 and 1 <= hp <= 60
        if fam == 3:
            assert x in TANQUES[st] and pat == P["tanque"], (st, x)
        if fam == 2 and pat == P["infanteria"]:
            assert x in INFANTERIA[st], (st, x)
        if pat == P["emboscada_lateral"]:
            assert x in BORDES_LATERALES[st], (st, x)
        if x != 255:
            assert 0 <= x <= 176
    print(f"fase {st}: {len(sc)} entradas, {tanques} tanques, {sum(r[4] for r in sc)} cuadros de guion")

out = ["; Generado por waves.py: entradas verificadas por fase.", f"WAVE_COUNT equ {largo}",
       "wave_pointers: dw wave_script1,wave_script2,wave_script3,wave_script4,wave_script5"]
for i, sc in enumerate(scripts, 1):
    out.append(f"wave_script{i}:")
    out.extend("    db " + ",".join(map(str, r)) + " ; " + NOMBRES[r[2]] for r in sc)
out += ["sine_path:", "    db " + ",".join(str(round(20 * math.sin(i * math.tau / 64)) & 255) for i in range(64))]
(root / "src/waves.inc").write_text("\n".join(out) + "\n")
(root / "assets/waves.json").write_text(json.dumps({"patterns": NOMBRES, "stages": scripts}, indent=2))
