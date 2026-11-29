"""Genera los cinco terrenos de NEPTUNO ATACA dibujados por código, sin recursos externos.
Cada fase es un mapa de 24x112 tiles (192x896 píxeles) que se recorre una vez sin repetir
bloques. La paleta de cada fase es la existente (los jefes dependen de ella).
Uso: python terrenos.py [fase ...]      (sin argumentos, las cinco)
NEPTUNO_VISTA=carpeta guarda además un PNG de cada mapa para revisarlo."""
import math, os, sys
from pathlib import Path
from terreno_lib import *

S = math.sin
TAU = 2 * math.pi


def pal(n):
    return list((OUT / ("palette.bin" if n == 1 else f"palette{n}.bin")).read_bytes())


def smooth(v, a, b):
    t = min(1, max(0, (v - a) / (b - a)))
    return t * t * (3 - 2 * t)


def cls_grid(fn):
    return [[fn(vx, vy) for vx in range(TW + 1)] for vy in range(TH)]


def gauss(vx, vy, cx, cy, r):
    dy = (vy - cy + TH / 2) % TH - TH / 2
    return math.exp(-(((vx - cx) ** 2 + dy ** 2) / (r * r)))


def pure(cls, tx, ty, w, h, c, pad=1):
    """Todas las esquinas del rectángulo (con margen) pertenecen a la clase c."""
    for y in range(ty - pad, ty + h + pad + 1):
        for x in range(tx - pad, tx + w + pad + 1):
            if not (0 <= x <= TW) or cls[y % TH][x] != c:
                return False
    return True


def freeze(cv, tx, ty, w, h):
    for y in range(ty, ty + h):
        for x in range(tx, tx + w):
            cv.foot[(x % TW, y % TH)] = 0


# ---------------------------------------------------------------- utilidades de objetos
class Occ:
    """Ocupación de tiles para no solapar objetos."""
    def __init__(self):
        self.s = set()

    def free(self, tx, ty, w, h, pad=0):
        return all(((x % TW, y % TH) not in self.s) for x in range(tx - pad, tx + w + pad) for y in range(ty - pad, ty + h + pad))

    def take(self, tx, ty, w, h):
        for x in range(tx, tx + w):
            for y in range(ty, ty + h):
                self.s.add((x % TW, y % TH))


def scatter(cv, cls, occ, rng, count, w, h, cls_ok, xr, make, tries=4000, pad=0, ymin=0, ymax=TH):
    """Coloca count objetos de w x h tiles en posiciones aleatorias válidas."""
    placed = []
    for _ in range(tries):
        if len(placed) >= count:
            break
        tx = rng.randrange(xr[0], xr[1] - w + 1); ty = rng.randrange(ymin, ymax)
        if not occ.free(tx, ty, w, h, pad):
            continue
        if not pure(cls, tx, ty, w, h, cls_ok, 0):
            continue
        placed.append((tx, ty)); occ.take(tx, ty, w, h)
        make(tx, ty, len(placed) - 1)
    return placed


def road_mask(center, width, jog, phase=1.0, freq=2):
    m = set()
    for ty in range(TH):
        a = center + round(jog * S(TAU * freq * ty / TH + phase))
        b = center + round(jog * S(TAU * freq * (ty + 1) / TH + phase))
        for x in range(min(a, b), max(a, b) + width):
            m.add((x, ty))
    return m


def dirt_road(base, edge, spec):
    def draw(n, e, s_, w, tx, ty):
        t = [[base] * 8 for _ in range(8)]
        for (x, y) in ((2, 1), (6, 3), (3, 5), (5, 7), (1, 4)):
            t[y][x] = spec
        if not n:
            for x in range(8): t[0][x] = edge
        if not s_:
            for x in range(8): t[7][x] = edge
        if not w:
            for y in range(8): t[y][0] = edge
        if not e:
            for y in range(8): t[y][7] = edge
        return t
    return draw


def field_style(c1, c2, border):
    def draw(n, e, s_, w, tx, ty):
        t = [[c1 if (y // 2) % 2 == 0 else c2 for _ in range(8)] for y in range(8)]
        if not n:
            for x in range(8): t[0][x] = border
        if not s_:
            for x in range(8): t[7][x] = border
        if not w:
            for y in range(8): t[y][0] = border
        if not e:
            for y in range(8): t[y][7] = border
        return t
    return draw


def tree_sprite(kind):
    L = {"a": 12, "b": 14, "c": 13, "d": 0}
    pats = [
        ["..cccc..", ".caabbc.", "caabbaac", "caabaaac", "caaaaaac", ".caaaac.", "..cccc..", "........"],
        ["..cccc..", ".cbaabc.", "cbaaaabc", "caaaaaac", "caaaaaac", ".caaaac.", "..cccc..", "........"],
        ["...cc...", "..caac..", ".cabbac.", "caabaaac", ".caaaac.", "..cddc..", "...dd...", "........"],
    ]
    return art(pats[kind], L)


def house_sprite(roof_a, roof_b, wall, shade):
    s = Spr(16, 16)
    s.rect(1, 2, 14, 14, shade)             # sombra
    s.rect(0, 1, 13, 12, wall)
    s.rect(1, 2, 12, 11, roof_a)
    s.rect(7, 2, 12, 11, roof_b)
    s.line(6, 2, 6, 11, wall)
    s.rect(3, 4, 4, 5, wall)
    return s


def ship_sprite():
    s = Spr(24, 72)
    cx = 12
    def hw(y):
        if y < 14: return 1 + (y / 14) ** .8 * 9
        if y < 54: return 10
        return 10 - (y - 54) * .45
    for y in range(64):
        w = int(round(hw(y)))
        for x in range(cx - w, cx + w + 1):
            edge = x in (cx - w, cx + w) or y in (0, 63) or y < 2
            s.px(x, y, 0 if edge else (10 if (x < cx - w + 2 or x > cx + w - 2) else 11))
    for y in range(3, 60, 4):
        pass
    s.rect(cx - 6, 24, cx + 6, 34, 0); s.rect(cx - 5, 25, cx + 5, 33, 6)
    s.rect(cx - 5, 25, cx + 5, 26, 11); s.rect(cx - 3, 28, cx - 2, 29, 0); s.rect(cx + 2, 28, cx + 3, 29, 0)
    s.rect(cx - 3, 37, cx + 3, 43, 0); s.rect(cx - 2, 38, cx + 2, 42, 7); s.rect(cx - 1, 39, cx + 1, 41, 0)
    s.disc(cx, 14, 4, 0); s.disc(cx, 14, 3, 10); s.line(cx, 14, cx, 6, 0)
    s.disc(cx, 49, 4, 0); s.disc(cx, 49, 3, 10); s.line(cx, 49, cx, 57, 0)
    s.px(cx, 20, 6); s.px(cx, 21, 6)
    # estela
    for k in range(8):
        s.px(cx - 4 - k, 64 + k, 4); s.px(cx + 4 + k, 64 + k, 4)
        if k < 6:
            s.px(cx - 2 - k, 66 + k, 5); s.px(cx + 2 + k, 66 + k, 5)
    for k in (0, 1, 2): s.px(cx + (k - 1) * 2, 64 + k, 6)
    # ola de proa
    for k in range(6):
        s.px(cx - 3 - k, 5 + 2 * k, 4); s.px(cx + 3 + k, 5 + 2 * k, 4)
    return s


def lighthouse():
    s = Spr(16, 16)
    s.disc(7.5, 7.5, 7.4, 0); s.disc(7.5, 7.5, 6.3, 6); s.ring(7.5, 7.5, 3.2, 4.6, 7); s.disc(7.5, 7.5, 2.4, 6)
    s.px(7, 7, 8); s.px(8, 7, 8); s.px(7, 8, 8); s.px(8, 8, 8)
    return s


# ---------------------------------------------------------------- fase 1
def stage1():
    P = pal(1)
    cv = Canvas(1)
    rng = random.Random(101)

    def coast(vy):
        return 13.4 + 2.6 * S(TAU * vy / TH + .6) + 1.5 * S(TAU * 3 * vy / TH + 2.0) + .8 * S(TAU * 5 * vy / TH)

    heads = [(40, 3.2)]
    isles = [(30, 11.5, 1.9), (92, 12.0, 1.6)]

    def f(vx, vy):
        d = vx - coast(vy)
        for (cy, pu) in heads:
            d += pu * gauss(vx, vy, coast(cy) + 1, cy, 2.6)
        for (cy, cx, r) in isles:
            d += 8 * gauss(vx, vy, cx, cy, r)
        return 0 if d < -3.4 else 1 if d < -.9 else 2 if d < 1.1 else 3
    cls = cls_grid(f)
    for vy in range(TH):
        for vx in range(19, TW + 1):
            assert cls[vy][vx] == 3, (vx, vy)
    tex = {0: (1, [(.05, 2)], True), 1: (2, [(.06, 3)], True),
           2: (9, [(.05, 8), (.08, 6)], False), 3: (13, [(.08, 12), (.12, 14)], False)}
    occ = Occ()
    ships = [(4, 4), (1, 45), (1, 80)]
    for sx, sy in ships:
        freeze(cv, sx, sy, 3, 9); occ.take(sx, sy, 3, 9)
    # caminos y campos se reservan antes de pintar
    road = road_mask(20, 2, 1, 1.0, 2)
    assert all((20, y) in road or (21, y) in road for y in range(TH))
    for t in road: occ.s.add(t)
    cv.field(cls, tex, dither=.8, seed=11)
    cv.edge_fx(1, 2, 4, 1)
    cv.edge_fx(0, 1, 2, 3)
    # barcos del convoy
    sh = ship_sprite()
    for sx, sy in ships:
        assert pure(cls, sx, sy, 3, 9, 0, 1), (sx, sy)
        put_sprite(cv, sx, sy, sh)
    # campos
    def field_mask(tx, ty, k):
        pass
    fm = set()
    def mk_field(tx, ty, k):
        for x in range(tx, tx + 3 + k % 2):
            for y in range(ty, ty + 4):
                fm.add((x, y % TH))
    scatter(cv, cls, occ, rng, 8, 4, 4, 3, (11, 24), mk_field, pad=1)
    scatter(cv, cls, occ, rng, 3, 3, 5, 3, (11, 24), mk_field, pad=1)
    cv.mask_layer(fm, field_style(12, 14, 13))
    cv.mask_layer(road, dirt_road(9, 8, 8))
    # casas
    roofs = [(7, 8, 6, 10), (7, 8, 6, 10), (8, 7, 6, 10)]
    def mk_house(tx, ty, k):
        put_sprite(cv, tx, ty, house_sprite(*roofs[k % 3]))
    scatter(cv, cls, occ, rng, 9, 2, 2, 3, (11, 24), mk_house, pad=1)
    # faro en el cabo
    lx = int(round(coast(40) + 2.5)); put_sprite(cv, lx, 39, lighthouse())
    # árboles
    def mk_tree(tx, ty, k):
        cv.foot[(tx, ty)] = 0
        cv.stamp(tx * 8, ty * 8, tree_sprite(k % 3))
    scatter(cv, cls, occ, rng, 70, 1, 1, 3, (11, 24), mk_tree, tries=20000)
    return cv, P, cls


# ---------------------------------------------------------------- piezas comunes
def fort_pad(base, rim, bag, dark=0):
    """Plataforma 32x32 bajo una torreta: hormigón, borde y sacos de arena en las esquinas."""
    s = Spr(32, 32)
    s.rect(0, 0, 31, 31, base)
    for k in range(32):
        s.px(k, 0, dark); s.px(k, 31, dark); s.px(0, k, dark); s.px(31, k, dark)
    for k in range(1, 31):
        s.px(k, 1, rim); s.px(1, k, rim)
    for (cx, cy) in ((3, 3), (28, 3), (3, 28), (28, 28)):
        s.rect(cx - 2, cy - 2, cx + 2, cy + 2, bag); s.rect(cx - 2, cy + 2, cx + 2, cy + 2, dark); s.px(cx, cy, dark)
    for x in (8, 16, 24):
        s.px(x, 4, rim); s.px(x, 27, dark)
    return s


def boulder(c_hi, c_mid, c_lo):
    s = Spr(8, 8)
    s.disc(3.5, 3.5, 3.3, c_lo); s.disc(3.2, 3.0, 2.5, c_mid); s.px(2, 2, c_hi); s.px(3, 2, c_hi); s.px(2, 3, c_hi)
    return s


def white_house(wall, roof, shade, dome=None):
    s = Spr(16, 16)
    s.rect(2, 3, 14, 14, shade)
    s.rect(1, 2, 13, 12, wall)
    s.rect(1, 2, 13, 2, roof)
    if dome is not None:
        s.disc(7, 7, 4, dome[0]); s.disc(6.5, 6.5, 3, dome[1]); s.px(6, 5, wall)
    else:
        s.rect(3, 5, 10, 9, roof); s.rect(3, 5, 10, 5, wall)
    return s


def temple():
    s = Spr(40, 24)
    s.rect(0, 2, 39, 23, 0)
    s.rect(1, 3, 38, 22, 11)          # estilóbato
    s.rect(3, 5, 36, 20, 6)           # cubierta
    s.rect(3, 5, 36, 6, 12)
    for x in range(4, 37, 4):         # columnas
        s.rect(x, 7, x + 1, 8, 10); s.rect(x, 17, x + 1, 18, 10)
    s.rect(5, 9, 34, 16, 14)
    s.rect(5, 9, 34, 9, 6)
    s.line(20, 9, 20, 16, 11)
    for x in range(6, 34, 4): s.px(x, 12, 11)
    return s


def column_ruin():
    s = Spr(8, 8)
    s.disc(3.5, 3.5, 3.2, 10); s.disc(3.5, 3.5, 2.4, 12); s.px(3, 3, 11); s.px(4, 3, 11)
    return s


# ---------------------------------------------------------------- fase 2
def stage2():
    P = pal(2)
    cv = Canvas(2)
    rng = random.Random(202)

    def coast(vy):
        return 11.8 + 3.0 * S(TAU * 2 * vy / TH + 1.0) + 1.6 * S(TAU * 4 * vy / TH) + 1.0 * S(TAU * 7 * vy / TH + 2)
    isles = [(8, 8.0, 2.7), (22, 3.0, 1.5), (46, 6.0, 1.9), (68, 4.0, 1.3), (80, 9.0, 2.3), (98, 3.0, 1.6), (104, 8.0, 1.2)]

    def f(vx, vy):
        d = vx - coast(vy)
        for (cy, cx, r) in isles:
            d += 8 * gauss(vx, vy, cx, cy, r)
        return 0 if d < -3.0 else 1 if d < -.9 else 2 if d < .8 else 3
    cls = cls_grid(f)
    for vy in range(TH):
        for vx in range(19, TW + 1):
            assert cls[vy][vx] == 3, (vx, vy)
    tex = {0: (1, [(.06, 2)], True), 1: (2, [(.07, 3)], True),
           2: (9, [(.06, 6), (.10, 8)], False), 3: (11, [(.07, 10), (.11, 14), (.13, 9)], False)}
    occ = Occ()
    occ.take(6, 6, 4, 4); occ.take(19, 59, 4, 4)
    road = road_mask(20, 2, 1, 2.0, 3)
    occ.s |= road
    cv.field(cls, tex, dither=.8, seed=22)
    cv.edge_fx(1, 2, 5, 1)
    cv.edge_fx(0, 1, 3, 3)
    # templos
    for (tx, ty) in ((14, 18), (13, 96)):
        if occ.free(tx, ty, 5, 3, 1):
            put_sprite(cv, tx, ty, temple()); occ.take(tx, ty, 5, 3)
    cv.mask_layer(road, dirt_road(9, 8, 6))
    # pueblo blanco junto a la costa
    walls = [(12, 3, 2), (12, 3, 2), (6, 8, 10), (12, 1, 2)]
    def mk_house(tx, ty, k):
        w, r, sh = [(12, 3, 11), (12, 4, 11)][k % 2]
        dome = (2, 3) if k % 2 == 0 else None
        put_sprite(cv, tx, ty, white_house(w, r, sh, dome))
    scatter(cv, cls, occ, rng, 16, 2, 2, 3, (9, 19), mk_house, pad=0, tries=30000)
    # plataformas de torreta
    put_sprite(cv, 6, 6, fort_pad(11, 6, 9, 0)); put_sprite(cv, 19, 59, fort_pad(11, 6, 9, 0))
    # rocas y ruinas
    def mk_rock(tx, ty, k):
        cv.foot[(tx, ty)] = 0
        cv.stamp(tx * 8, ty * 8, (boulder(11, 10, 0) if k % 3 else column_ruin()).a)
    scatter(cv, cls, occ, rng, 24, 1, 1, 3, (9, 24), mk_rock, tries=20000)
    return cv, P, cls


# ---------------------------------------------------------------- fase 3
def pump():
    s = Spr(16, 16)
    s.rect(0, 0, 15, 15, 11); s.rect(0, 0, 15, 0, 10); s.rect(0, 15, 15, 15, 0); s.rect(0, 0, 0, 15, 10); s.rect(15, 0, 15, 15, 0)
    s.disc(11, 4, 3, 0); s.disc(11, 4, 2, 10); s.disc(4, 11, 3, 0); s.disc(4, 11, 2, 4)
    s.line(5, 10, 10, 5, 0); s.rect(7, 7, 8, 8, 7)
    return s


def mud_house(a, b, c):
    s = Spr(16, 16)
    s.rect(2, 3, 14, 14, c)
    s.rect(1, 2, 13, 12, a)
    s.rect(1, 2, 13, 3, b)
    s.rect(4, 6, 6, 8, c); s.rect(8, 7, 11, 10, b)
    return s


def wreck():
    s = Spr(16, 16)
    s.rect(2, 4, 13, 12, 0); s.rect(3, 5, 12, 11, 12); s.rect(5, 6, 10, 10, 0); s.disc(7.5, 8, 2, 4)
    s.line(8, 8, 15, 6, 0); s.px(1, 3, 4); s.px(14, 13, 8); s.px(0, 13, 8)
    s.rect(3, 4, 12, 4, 10)
    return s


def palm(kind):
    pats = [["...22...", "..2332..", ".233332.", "23333332", ".233332.", "..2332..", "...22...", "........"],
            ["..2..2..", ".2332.2.", "23.3.32.", "..333...", ".2.33.2.", "2.2332.2", "..2..2..", "........"]]
    return art(pats[kind], {"2": 13, "3": 14})


def stage3():
    P = pal(3)
    cv = Canvas(3)
    rng = random.Random(303)

    def f(vx, vy):
        a = S(TAU * 3 * vy / TH + vx * .55) + .7 * S(TAU * 5 * vy / TH - vx * .35 + 1.0)
        b = S(TAU * 2 * vy / TH + vx * .22 + 2.0) + .5 * S(vx * .6 + TAU * 4 * vy / TH)
        return 2 if b > 1.15 else 1 if a > .55 else 0
    cls = cls_grid(f)
    tex = {0: (9, [(.05, 1), (.09, 2)], False), 1: (2, [(.07, 3), (.12, 1)], False),
           2: (10, [(.08, 12), (.13, 11), (.16, 4)], False)}
    occ = Occ()
    occ.take(6, 6, 4, 4); occ.take(19, 59, 4, 4)
    asphalt = road_mask(19, 4, 0)
    trackA = road_mask(4, 4, 1, 1.7, 3)
    trackB = road_mask(15, 4, 1, 4.1, 2)
    # Los tanques (x=40 y x=128) y la infantería (x=160..175) siempre pisan pista.
    assert all((5, y) in trackA and (6, y) in trackA and (16, y) in trackB and (17, y) in trackB and all((x, y) in asphalt for x in range(19, 23)) for y in range(TH))
    occ.s |= asphalt | trackA | trackB
    # el oasis y las pistas no deben ser terreno rocoso
    cv.field(cls, tex, dither=.8, seed=33)
    cv.mask_layer(trackA | trackB, dirt_road(12, 8, 4))
    cv.mask_layer(asphalt, dirt_road(10, 11, 11))
    # poblados de adobe
    def mk_mud(tx, ty, k):
        a, b, c = [(9, 2, 12), (2, 3, 12), (9, 3, 8)][k % 3]
        put_sprite(cv, tx, ty, mud_house(a, b, c))
    for (cx, cy) in ((9, 20), (10, 70), (11, 100)):
        scatter(cv, cls, occ, rng, 4, 2, 2, 0, (cx - 2, cx + 4), mk_mud, pad=0, tries=4000, ymin=cy - 5, ymax=cy + 6)
    # instalaciones petrolíferas
    scatter(cv, cls, occ, rng, 6, 2, 2, 0, (7, 19), lambda tx, ty, k: put_sprite(cv, tx, ty, pump()), tries=8000)
    # restos de blindados junto a las pistas
    for (tx, ty) in ((4, 30), (15, 55), (3, 88), (16, 12)):
        if occ.free(tx, ty, 2, 2, 0):
            put_sprite(cv, tx, ty, wreck()); occ.take(tx, ty, 2, 2)
    # oasis
    def mk_palm(tx, ty, k):
        cv.foot[(tx, ty)] = 0
        cv.stamp(tx * 8, ty * 8, palm(k % 2))
    scatter(cv, cls, occ, rng, 16, 1, 1, 0, (7, 19), mk_palm, tries=20000)
    scatter(cv, cls, occ, rng, 14, 1, 1, 1, (7, 19), mk_palm, tries=20000)
    put_sprite(cv, 6, 6, fort_pad(4, 3, 9, 0)); put_sprite(cv, 19, 59, fort_pad(4, 3, 9, 0))
    def mk_rock(tx, ty, k):
        cv.foot[(tx, ty)] = 0
        cv.stamp(tx * 8, ty * 8, boulder(11, 10, 0).a)
    scatter(cv, cls, occ, rng, 30, 1, 1, 2, (0, 24), mk_rock, tries=20000)
    return cv, P, cls


# ---------------------------------------------------------------- ciudades
def block_sprite(wt, ht, roof, hi, lo, win, courtyard=None, chamfer=0, outline=0):
    """Manzana de edificios vista desde arriba, de wt x ht tiles. Las ventanas dependen sólo de
    las coordenadas locales para que los tiles interiores sean idénticos entre manzanas."""
    w, h = wt * 8, ht * 8
    s = Spr(w, h)
    s.rect(0, 0, w - 1, h - 1, outline)
    s.rect(1, 1, w - 2, h - 2, roof)
    s.rect(1, 1, w - 2, 1, hi); s.rect(1, 1, 1, h - 2, hi)
    s.rect(2, h - 2, w - 2, h - 2, lo); s.rect(w - 2, 2, w - 2, h - 2, lo)
    for y in range(3, h - 3):
        for x in range(3, w - 3):
            if x % 4 == 1 and y % 4 == 1:
                s.px(x, y, win)
    if courtyard is not None:
        c0, c1 = courtyard
        s.rect(8, 8, w - 9, h - 9, c0)
        for y in range(8, h - 8):
            for x in range(8, w - 8):
                if (x * 3 + y * 5) % 11 == 0:
                    s.px(x, y, c1)
        s.rect(8, 8, w - 9, 8, lo); s.rect(8, 8, 8, h - 9, lo)
    for k in range(chamfer):
        for j in range(chamfer - k):
            for (x, y) in ((k, j), (w - 1 - k, j), (k, h - 1 - j), (w - 1 - k, h - 1 - j)):
                s.a[y][x] = None
    return s


def avenue(base, edge, line, tree=None):
    def draw(n, e, s_, w, tx, ty):
        t = [[base] * 8 for _ in range(8)]
        if not w:
            for y in range(8): t[y][0] = edge
        if not e:
            for y in range(8): t[y][7] = edge
        if not n:
            for x in range(8): t[0][x] = edge
        if not s_:
            for x in range(8): t[7][x] = edge
        if e and w is False:
            pass
        if (e and not w) is False and (w and not e) is False:
            pass
        # raya central entre las dos columnas de la avenida
        if e and not w and line is not None:
            for y in range(8):
                if y % 4 < 2: t[y][7] = line
        if w and not e and line is not None:
            for y in range(8):
                if y % 4 < 2: t[y][0] = line
        return t
    return draw


def eiffel():
    s = Spr(40, 40)
    s.rect(0, 0, 39, 39, 12)
    for k in range(40):
        s.px(k, 0, 0); s.px(k, 39, 0); s.px(0, k, 0); s.px(39, k, 0)
    s.rect(5, 5, 34, 34, 13)
    for (a, b) in (((5, 5), (34, 34)), ((34, 5), (5, 34))):
        s.line(a[0], a[1], b[0], b[1], 8); s.line(a[0] + 1, a[1], b[0] + 1, b[1], 8); s.line(a[0], a[1] + 1, b[0], b[1] + 1, 8)
    s.rect(14, 14, 25, 25, 0); s.rect(15, 15, 24, 24, 8); s.rect(17, 17, 22, 22, 9); s.rect(19, 19, 20, 20, 6)
    for (cx, cy) in ((5, 5), (34, 5), (5, 34), (34, 34)):
        s.rect(cx - 3, cy - 3, cx + 3, cy + 3, 0); s.rect(cx - 2, cy - 2, cx + 2, cy + 2, 9); s.px(cx, cy, 6)
    for k in (9, 30):
        s.line(k, 5, k, 34, 9) if False else None
    return s


def poplar(kind):
    pats = [["..1111..", ".133331.", "13344331", "13434331", "13333331", ".133331.", "..1111..", "........"],
            ["...11...", "..1331..", ".133331.", "13344331", ".133331.", "..1331..", "...11...", "........"]]
    return art(pats[kind], {"1": 1, "3": 13, "4": 14})


# ---------------------------------------------------------------- fase 4
def champ_de_mars():
    s = Spr(64, 80)
    s.rect(0, 0, 63, 79, 12)
    for y in range(80):
        for x in range(64):
            if (x * 3 + y * 5) % 11 == 0: s.px(x, y, 13)
    for k in range(64):
        s.px(k, 0, 9); s.px(k, 79, 9)
    for k in range(80):
        s.px(0, k, 9); s.px(63, k, 9)
    s.rect(31, 1, 32, 78, 9); s.rect(1, 39, 62, 40, 9)          # paseos en cruz
    for (cx, cy) in ((16, 20), (47, 20), (16, 59), (47, 59)):
        s.disc(cx, cy, 6, 9); s.disc(cx, cy, 5, 13); s.disc(cx, cy, 2, 5); s.px(cx, cy, 6)
    for k in range(4, 60, 6):
        s.px(3, k + 8, 14); s.px(60, k + 8, 14)
    t = eiffel()
    for y in range(40):
        for x in range(40):
            s.px(12 + x, 20 + y, t.a[y][x])
    return s


def stage4():
    P = pal(4)
    cv = Canvas(4)
    rng = random.Random(404)

    def rc(vy):
        return 8.0 + 2.4 * S(TAU * vy / TH + .4) + 1.2 * S(TAU * 3 * vy / TH + 1.0) + .6 * S(TAU * 7 * vy / TH + 2.2)

    def f(vx, vy):
        d = abs(vx - rc(vy))
        return 0 if d < 1.9 else 1 if d < 3.0 else 2
    cls = cls_grid(f)
    for vy in range(TH):
        for vx in range(14, TW + 1):
            assert cls[vy][vx] == 2, (vx, vy)
    tex = {0: (2, [(.07, 3), (.12, 4)], True), 1: (11, [(.08, 10), (.12, 13)], False),
           2: (12, [(.06, 13), (.04, 1)], False)}
    occ = Occ()
    occ.take(6, 6, 4, 4); occ.take(19, 59, 4, 4)
    cv.field(cls, tex, dither=.8, seed=44)
    cv.edge_fx(0, 1, 4, 2)
    # Campo de Marte con la torre, en la orilla este donde el río queda a la izquierda
    best = None
    for ty in range(22, 70):
        r = max(rc(ty + k) for k in range(0, 11))
        if r < 7.2 and (best is None or r < best[0]): best = (r, ty)
    ty0 = best[1]; tx0 = 10
    assert tx0 >= max(rc(ty0 + k) for k in range(0, 11)) + 3.3, best
    put_sprite(cv, tx0, ty0, champ_de_mars()); occ.take(tx0 - 1, ty0 - 1, 10, 12)
    # calles y puentes
    boul = set((x, y) for y in range(TH) for x in (18, 19, 20, 21))
    bridge_rows = [10, 46, 84]
    street_rows = [3, 22, 31, 60, 68, 76, 96, 105]
    bridges = set((x, y) for y in bridge_rows for x in range(0, 18))
    streets = set()
    for y in street_rows:
        for x in range(int(rc(y)) + 3, 18):
            if occ.free(x, y, 1, 1, 0): streets.add((x, y))
    road = boul | bridges | streets
    cv.mask_layer(road, avenue(10, 11, None))
    cv.mask_layer(boul, avenue(10, 11, 6))
    occ.s |= road
    # manzanas: rellenan los huecos entre calles de la orilla este
    styles = [(13, 10, 0, 8), (10, 11, 0, 8)]
    rows = sorted(bridge_rows + street_rows + [TH + 3])
    for a, b in zip(rows, rows[1:]):
        y = a + 1
        while y < b - 1:
            hgt = min(rng.choice((3, 4, 5, 6)), b - y)
            if hgt < 2: break
            x = int(max(rc(y + k) for k in range(hgt))) + 4
            while x + 2 <= 17:
                wd = min(rng.choice((2, 3, 4)), 18 - x)
                if wd >= 2 and occ.free(x, y, wd, hgt, 0) and pure(cls, x, y, wd, hgt, 2, 0) and rng.random() < .85:
                    st = styles[rng.randrange(2)]
                    put_sprite(cv, x, y, block_sprite(wd, hgt, st[0], st[1], st[2], st[3], None)); occ.take(x, y, wd, hgt)
                x += wd + 1
            if occ.free(22, y, 2, hgt, 0):
                st = styles[rng.randrange(2)]
                put_sprite(cv, 22, y, block_sprite(2, hgt, st[0], st[1], st[2], st[3], None)); occ.take(22, y, 2, hgt)
            y += hgt + 1
    # orilla oeste: granjas, campos y chopos
    def mk_house(tx, ty, k):
        put_sprite(cv, tx, ty, block_sprite(2, 2, 13, 10, 0, 8, None))
    scatter(cv, cls, occ, rng, 8, 2, 2, 2, (0, 12), mk_house, pad=1, tries=30000)
    fm = set()
    def mk_field(tx, ty, k):
        for x in range(tx, tx + 3):
            for y in range(ty, ty + 4): fm.add((x, y % TH))
    scatter(cv, cls, occ, rng, 7, 3, 4, 2, (0, 12), mk_field, pad=1, tries=30000)
    cv.mask_layer(fm, field_style(13, 12, 1))
    def mk_tree(tx, ty, k):
        cv.foot[(tx, ty)] = 0
        cv.stamp(tx * 8, ty * 8, poplar(0))
    scatter(cv, cls, occ, rng, 30, 1, 1, 2, (0, 24), mk_tree, tries=40000)
    put_sprite(cv, 6, 6, fort_pad(10, 11, 13, 0)); put_sprite(cv, 19, 59, fort_pad(10, 11, 13, 0))
    return cv, P, cls


# ---------------------------------------------------------------- fase 5
def sagrada():
    s = Spr(48, 64)
    c = {"w": 6, "l": 11, "g": 10, "d": 0, "t": 8}
    s.rect(0, 0, 47, 63, 12)
    for k in range(64):
        s.px(0, k, 0); s.px(47, k, 0)
    for k in range(48):
        s.px(k, 0, 0); s.px(k, 63, 0)
    s.rect(2, 2, 45, 61, 13)
    s.rect(17, 6, 30, 58, 0); s.rect(18, 7, 29, 57, 11)         # nave
    s.rect(4, 24, 43, 38, 0); s.rect(5, 25, 42, 37, 11)         # crucero
    s.rect(18, 7, 29, 8, 6); s.rect(5, 25, 42, 26, 6)
    for y in range(10, 56, 4): s.rect(21, y, 26, y, 10)
    s.rect(22, 7, 25, 57, 6)
    for (cx, cy) in ((8, 28), (8, 34), (39, 28), (39, 34), (21, 10), (26, 10), (21, 54), (26, 54), (12, 31), (35, 31)):
        s.disc(cx, cy, 3, 0); s.disc(cx, cy, 2, 6); s.px(cx, cy, 8)
    s.disc(23.5, 31.5, 7, 0); s.disc(23.5, 31.5, 6, 11); s.disc(23.5, 31.5, 4, 6); s.disc(23.5, 31.5, 2, 8)
    return s


def container(c):
    s = Spr(16, 8)
    s.rect(0, 0, 15, 7, 0); s.rect(1, 1, 14, 6, c)
    for x in range(3, 14, 3): s.rect(x, 1, x, 6, 0)
    s.rect(1, 1, 14, 1, 6) if False else None
    return s


def stage5():
    P = pal(5)
    cv = Canvas(5)
    rng = random.Random(505)

    def coast(vy):
        return 6.4 + 1.5 * S(TAU * 2 * vy / TH + .3) + .8 * S(TAU * 5 * vy / TH + 1.7)

    def f(vx, vy):
        d = vx - coast(vy)
        return 0 if d < -3.0 else 1 if d < -.9 else 2 if d < .8 else 3
    cls = cls_grid(f)
    for vy in range(TH):
        for vx in range(12, TW + 1):
            assert cls[vy][vx] == 3, (vx, vy)
    tex = {0: (1, [(.06, 2)], True), 1: (2, [(.07, 3)], True),
           2: (9, [(.05, 8), (.08, 6)], False), 3: (11, [(.07, 10), (.04, 9)], False)}
    occ = Occ()
    occ.take(6, 6, 4, 4); occ.take(19, 59, 4, 4)
    ships = []
    for ty in range(0, TH):
        if all(cls[(ty + k) % TH][x] == 0 for k in range(-1, 11) for x in range(0, 5)) and \
                all(abs(ty - o[1]) > 30 and abs(ty - o[1] - TH) > 30 for o in ships):
            ships.append((0, ty))
    ships = ships[:2]
    assert ships, 'sin hueco para barcos'
    for sx, sy in ships:
        freeze(cv, sx, sy, 3, 9); occ.take(sx, sy, 3, 9)
    cv.field(cls, tex, dither=.8, seed=55)
    cv.edge_fx(1, 2, 4, 1)
    cv.edge_fx(0, 1, 2, 3)
    sh = ship_sprite()
    for sx, sy in ships:
        put_sprite(cv, sx, sy, sh)
    # gran vía
    boul = set((x, y) for y in range(TH) for x in (18, 19, 20, 21))
    cv.mask_layer(boul, avenue(10, 11, 6))
    occ.s |= boul
    # Sagrada Familia y sus jardines
    sgx, sgy = 11, 50
    gard = set((x, y) for x in range(sgx - 2, sgx + 8) for y in range(sgy - 2, sgy + 11))
    occ.s |= gard
    # manzanas del Eixample: 4x6 con calles de un tile
    palettes = [(8, 7, 14, 9), (9, 8, 6, 6)]
    for row in range(16):
        by = row * 7 + 1
        for bx, bw in ((11, 3), (15, 3)):
            if not (occ.free(bx, by, bw, 6, 0)) or not pure(cls, bx, by, bw, 6, 3, 0):
                continue
            pal_ = palettes[(row + bx) % 2]
            parkcell = (row * 3 + bx) % 7 == 0
            if parkcell:
                sp = block_sprite(bw, 6, 12, 13, 0, 13, (12, 13), 0, 0)
            else:
                sp = block_sprite(bw, 6, pal_[0], pal_[1], 0 if False else pal_[2], pal_[3], (12, 13), 3, 0)
            put_sprite(cv, bx, by, sp); occ.take(bx, by, bw, 6)
        if occ.free(22, by, 2, 6, 0):
            pal_ = palettes[(row + 1) % 2]
            put_sprite(cv, 22, by, block_sprite(2, 6, pal_[0], pal_[1], pal_[2], pal_[3], None, 3, 0)); occ.take(22, by, 2, 6)
    put_sprite(cv, sgx, sgy + 1, sagrada())
    # almacén del puerto con contenedores
    for i, (cx, cy) in enumerate(((11, 90), (13, 90), (11, 91), (13, 91), (11, 93), (13, 93))):
        if occ.free(cx, cy, 2, 1, 0) and pure(cls, cx, cy, 2, 1, 3, 0):
            put_sprite(cv, cx, cy, container((7, 8, 14, 9)[i % 4])); occ.take(cx, cy, 2, 1)
    put_sprite(cv, 6, 6, fort_pad(11, 6, 9, 0)); put_sprite(cv, 19, 59, fort_pad(11, 6, 9, 0))
    return cv, P, cls


STAGES = {1: stage1, 2: stage2, 3: stage3, 4: stage4, 5: stage5}

if __name__ == "__main__":
    which = [int(a) for a in sys.argv[1:] if a.isdigit()] or sorted(STAGES)
    for n in which:
        cv, P, cls = STAGES[n]()
        used, cap = cv.pack(n)
        if os.environ.get("NEPTUNO_VISTA"):
            cv.preview(os.path.join(os.environ["NEPTUNO_VISTA"], f"terreno{n}.png"), P)
        print(f"fase {n}: {used}/{cap} tiles")
