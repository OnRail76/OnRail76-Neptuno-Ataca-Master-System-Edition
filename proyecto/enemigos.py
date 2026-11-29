"""Dibuja los enemigos de NEPTUNO ATACA y los escribe en assets/sprites.bin.
Sustituye únicamente los bloques de tiles de los enemigos (interceptor, bombardero pesado, soldado, tanque,
formación en cuña y enjambre); la nave del jugador, disparos, premios y explosiones no cambian.
Paleta de sprites: 1 negro, 2 rojo, 3 rojo oscuro, 4 salmón, 5 blanco, 6 azul claro, 7 cian,
8 gris, 9 gris oscuro, 10 amarillo, 11 naranja, 12 azul, 13 azul oscuro, 14 verde, 15 verde oscuro.
Uso: python enemigos.py        (NEPTUNO_VISTA=carpeta guarda una hoja ampliada)"""
import os
from pathlib import Path
from terreno_lib import Spr, OUT, planar, sms_rgb

# ids de tile de sprite (ver assets/constants.inc)
BLOQUES = {
    "interceptor0": (91, 3, 3), "interceptor1": (100, 3, 3),
    "pesado0": (109, 3, 3), "pesado1": (118, 3, 3),
    "soldado0": (127, 2, 2), "soldado1": (131, 2, 2),
    "tanque0": (135, 3, 3), "tanque1": (144, 3, 3),
    "formacion": (153, 2, 3), "enjambre": (159, 2, 2),
}


def poly(s, pts, c):
    """Relleno de polígono por paridad."""
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
            if (y0 <= y + .5 < y1) or (y1 <= y + .5 < y0):
                xs.append(x0 + (y + .5 - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for a, b in zip(xs[::2], xs[1::2]):
            for x in range(int(round(a)), int(round(b))):
                s.px(x, y, c)


def sym(s, pts, c, w=None):
    """Polígono con su reflejo horizontal."""
    w = w or s.w
    poly(s, pts, c)
    poly(s, [(w - x, y) for x, y in pts][::-1], c)


def outline(s, c=1):
    """Contorno de un color alrededor de lo dibujado (sólo hacia píxeles transparentes)."""
    add = []
    for y in range(s.h):
        for x in range(s.w):
            if s.a[y][x] is None:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    xx, yy = x + dx, y + dy
                    if 0 <= xx < s.w and 0 <= yy < s.h and s.a[yy][xx] not in (None, c):
                        add.append((x, y)); break
    for x, y in add:
        s.a[y][x] = c


# ------------------------------------------------------------------ interceptor
def interceptor(frame):
    s = Spr(24, 24)
    # alas en flecha (la proa apunta hacia abajo, la cola arriba)
    sym(s, [(11, 15), (11, 9), (1, 3), (1, 7), (3, 8), (8, 15)], 13)
    sym(s, [(11, 14), (11, 10), (3, 5), (3, 7), (9, 13)], 12)
    sym(s, [(11, 7), (11, 3), (7, 0), (7, 2)], 9)           # estabilizadores
    # fuselaje
    sym(s, [(11, 2), (9, 5), (9, 17), (11, 23)], 8)
    sym(s, [(11, 4), (10, 6), (10, 16), (11, 20)], 5)
    s.rect(10, 10, 13, 14, 9)
    s.rect(11, 11, 12, 13, 7)                             # cabina
    s.px(11, 11, 5)
    # motor y llama
    s.rect(10, 1, 13, 2, 9)
    if frame == 0:
        s.rect(11, 0, 12, 0, 11)
        s.px(1, 3, 2); s.px(22, 3, 2)
    else:
        s.rect(11, 0, 12, 0, 10)
        s.px(11, 1, 10); s.px(12, 1, 10)
        s.px(1, 7, 2); s.px(22, 7, 2)
    s.px(2, 5, 6); s.px(21, 5, 6)
    outline(s)
    return s


# ------------------------------------------------------------------ bombardero pesado
def pesado(frame):
    s = Spr(24, 24)
    # alas en delta ancha (proa hacia abajo)
    sym(s, [(12, 4), (12, 17), (0, 14), (0, 8), (3, 7)], 13)
    sym(s, [(12, 6), (12, 15), (2, 13), (2, 9), (4, 8)], 12)
    # góndolas de motor
    for x0 in (3, 17):
        s.rect(x0, 2, x0 + 3, 14, 9)
        s.rect(x0 + 1, 3, x0 + 2, 13, 8)
        s.rect(x0, 14, x0 + 3, 16, 1)
        s.rect(x0 + 1, 0, x0 + 2, 1, 11 if frame == 0 else 10)
        s.px(x0 + 1, 15, 2); s.px(x0 + 2, 15, 2)
    # fuselaje central
    sym(s, [(12, 2), (8, 5), (8, 18), (12, 23)], 9)
    sym(s, [(12, 4), (9, 7), (9, 17), (12, 21)], 8)
    s.rect(10, 8, 13, 15, 5)
    s.rect(11, 9, 12, 14, 7)
    s.px(11, 9, 5)
    s.rect(11, 18, 12, 22, 2 if frame == 0 else 3)           # morro con luz roja
    s.rect(10, 5, 13, 6, 11)
    # luces de ala
    s.px(1, 11, 2 if frame == 0 else 11); s.px(22, 11, 11 if frame == 0 else 2)
    outline(s)
    return s


# ------------------------------------------------------------------ soldado
def soldado(frame):
    s = Spr(16, 16)
    # cuerpo visto desde arriba, avanzando hacia abajo
    s.rect(4, 5, 11, 10, 15)                  # hombros
    s.rect(5, 4, 10, 11, 14)
    s.rect(7, 5, 8, 10, 15)                   # mochila
    s.disc(7.5, 7.5, 2.6, 9)                  # casco
    s.disc(7.5, 7.5, 1.8, 8)
    s.px(7, 6, 5)
    # brazos y fusil
    s.rect(3, 6, 4, 9, 14); s.rect(11, 6, 12, 9, 14)
    s.rect(11, 9, 12, 15, 1); s.px(11, 14, 8); s.px(12, 15, 8)
    s.rect(11, 8, 12, 8, 4)                   # manos
    # piernas alternas
    if frame == 0:
        s.rect(5, 12, 6, 14, 15); s.rect(9, 11, 10, 12, 15); s.rect(5, 15, 6, 15, 1)
    else:
        s.rect(5, 11, 6, 12, 15); s.rect(9, 12, 10, 14, 15); s.rect(9, 15, 10, 15, 1)
    outline(s)
    return s


# ------------------------------------------------------------------ tanque
def tanque(frame):
    s = Spr(24, 24)
    # orugas
    for x0 in (2, 17):
        s.rect(x0, 2, x0 + 4, 21, 1)
        s.rect(x0 + 1, 3, x0 + 3, 20, 9)
        for y in range(3 + (frame * 2), 21, 4):
            s.rect(x0 + 1, y, x0 + 3, y + 1, 8)
    # casco
    s.rect(7, 3, 16, 20, 15)
    s.rect(8, 4, 15, 19, 14)
    s.rect(8, 4, 15, 5, 15)
    s.rect(8, 18, 15, 19, 15)
    s.rect(7, 3, 16, 3, 1); s.rect(7, 20, 16, 20, 1)
    for y in (7, 11, 15):
        s.rect(9, y, 14, y, 15)
    # torreta y cañón (apunta hacia abajo)
    s.disc(11.5, 11.5, 5.6, 1)
    s.disc(11.5, 11.5, 4.7, 15)
    s.disc(11.0, 11.0, 3.4, 14)
    s.disc(11.0, 10.5, 1.6, 15)
    s.px(10, 10, 5)
    s.rect(10, 16, 13, 22, 1)
    s.rect(11, 16, 12, 22, 8)
    s.rect(10, 22, 13, 23, 1)
    s.px(11, 23, 11 if frame == 0 else 10)
    # señal de mando
    s.rect(9, 6, 10, 7, 11)
    return s


# ------------------------------------------------------------------ formación en cuña
def formacion():
    s = Spr(16, 24)
    sym(s, [(8, 16), (8, 9), (1, 4), (1, 8), (3, 9), (7, 16)], 9)
    sym(s, [(8, 13), (8, 10), (3, 6), (3, 8)], 11)
    sym(s, [(8, 4), (6, 9), (6, 17), (8, 23)], 8)
    sym(s, [(8, 6), (7, 9), (7, 16), (8, 20)], 10)
    s.rect(7, 12, 8, 15, 9)
    s.rect(7, 13, 8, 14, 7)
    s.rect(7, 1, 8, 3, 9); s.rect(7, 0, 8, 0, 11)
    outline(s)
    return s


# ------------------------------------------------------------------ enjambre
def enjambre():
    s = Spr(16, 16)
    s.disc(7.5, 7.5, 4.6, 12)
    s.disc(7.5, 7.5, 3.6, 7)
    s.disc(7.5, 8.2, 2.2, 6)
    s.rect(5, 6, 6, 7, 5); s.rect(9, 6, 10, 7, 5)
    s.px(6, 7, 1); s.px(10, 7, 1)
    for (x0, y0, x1, y1) in ((2, 2, 5, 5), (13, 2, 10, 5), (2, 13, 5, 10), (13, 13, 10, 10)):
        s.line(x0, y0, x1, y1, 9)
    s.px(7, 12, 11); s.px(8, 12, 11)
    outline(s)
    return s


DIBUJOS = {"interceptor0": lambda: interceptor(0), "interceptor1": lambda: interceptor(1),
           "pesado0": lambda: pesado(0), "pesado1": lambda: pesado(1),
           "soldado0": lambda: soldado(0), "soldado1": lambda: soldado(1),
           "tanque0": lambda: tanque(0), "tanque1": lambda: tanque(1),
           "formacion": formacion, "enjambre": enjambre}


def main():
    sp = bytearray((OUT / "sprites.bin").read_bytes())
    vis = bytearray((OUT / "sprite_visible.bin").read_bytes())
    sheet = []
    for nombre, (tile0, w, h) in BLOQUES.items():
        spr = DIBUJOS[nombre]()
        assert spr.w == w * 8 and spr.h == h * 8, nombre
        sheet.append((nombre, spr))
        for ty in range(h):
            for tx in range(w):
                rows = [[(spr.a[ty * 8 + y][tx * 8 + x] or 0) for x in range(8)] for y in range(8)]
                t = tile0 + ty * w + tx - 64
                sp[t * 32:t * 32 + 32] = planar(rows)
                vis[tile0 + ty * w + tx] = 1 if any(any(r) for r in rows) else 0
    (OUT / "sprites.bin").write_bytes(bytes(sp))
    (OUT / "sprite_visible.bin").write_bytes(bytes(vis))
    if os.environ.get("NEPTUNO_VISTA"):
        from PIL import Image
        pal = list((OUT / "palette.bin").read_bytes())[16:]
        im = Image.new("RGB", (14 * 26, 30), (40, 40, 40))
        x = 2
        for nombre, spr in sheet:
            for y in range(spr.h):
                for xx in range(spr.w):
                    c = spr.a[y][xx]
                    if c:
                        im.putpixel((x + xx, 3 + y), sms_rgb(pal[c]))
            x += spr.w + 3
        im.resize((im.width * 5, im.height * 5), Image.NEAREST).save(os.path.join(os.environ["NEPTUNO_VISTA"], "enemigos.png"))
    print("enemigos redibujados:", len(sheet), "bloques")


if __name__ == "__main__":
    main()
