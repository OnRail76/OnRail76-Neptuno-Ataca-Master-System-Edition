"""Marcador (HUD) de NEPTUNO ATACA dibujado por código.
Panel de 8x24 tiles en las columnas 24..31, con logo, ventana de puntos de siete segmentos,
vidas como naves en miniatura (con silueta apagada para las vidas perdidas) y fase.
Sólo usa los colores fijos de la paleta de fondo (negro, blanco, rojos, naranja, dorado y
grises), por lo que se ve igual en las cinco fases.
Escribe hud.bin, life_ids.bin y los tiles 73..202 en todos los bancos de fondo y de jefe.
Uso: python marcador.py        (NEPTUNO_VISTA=carpeta guarda una vista ampliada)"""
import os
from terreno_lib import OUT, planar, sms_rgb

K, W_, RD, DR, OR, TN, GD, GL = 0, 6, 15, 7, 8, 9, 10, 11   # negro blanco rojo rojoOsc naranja dorado gris gris claro

FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "C": [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "I": ["###", ".#.", ".#.", ".#.", ".#.", ".#.", "###"],
    "N": ["#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", ".#.#.", ".#.#.", "..#.."],
}

SEG = {"t": (1, 0, 4, 2), "m": (1, 5, 4, 2), "b": (1, 10, 4, 2),
       "ul": (0, 1, 2, 4), "ur": (4, 1, 2, 4), "ll": (0, 7, 2, 4), "lr": (4, 7, 2, 4)}
DIGITOS = ["t ul ur ll lr b", "ur lr", "t ur m ll b", "t ur m lr b", "ul ur m lr", "t ul m lr b",
           "t ul m ll lr b", "t ur lr", "t m b ul ur ll lr", "t ul ur m lr b"]


class Lienzo:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.p = [[K] * w for _ in range(h)]

    def px(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.p[y][x] = c

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.px(x, y, c)

    def hline(self, x0, x1, y, c):
        self.rect(x0, y, x1, y, c)

    def texto(self, s, x, y, c, sombra=K):
        for ch in s:
            g = FONT[ch]
            for j, row in enumerate(g):
                for i, v in enumerate(row):
                    if v == "#":
                        if sombra is not None:
                            self.px(x + i + 1, y + j + 1, sombra)
            for j, row in enumerate(g):
                for i, v in enumerate(row):
                    if v == "#":
                        self.px(x + i, y + j, c)
            x += len(g[0]) + 1

    @staticmethod
    def ancho(s):
        return sum(len(FONT[ch][0]) + 1 for ch in s) - 1

    def centrado(self, s, x0, x1, y, c, sombra=K):
        self.texto(s, x0 + (x1 - x0 + 1 - self.ancho(s)) // 2, y, c, sombra)


def digito(n):
    """Tile doble 8x16 de una cifra de siete segmentos con segmentos apagados."""
    t = Lienzo(8, 16)
    on = DIGITOS[n].split()
    for nombre, (x, y, w, h) in SEG.items():
        lit = nombre in on
        for j in range(h):
            for i in range(w):
                c = GD
                if lit:
                    c = W_ if (i < w - 1 and j < h - 1) or w == 2 and i == 0 or h == 2 and j == 0 else TN
                t.px(1 + x + i, 2 + y + j, c)
    return t


def nave(vida=True):
    """Icono 16x16 de nave en miniatura; vida=False deja sólo la silueta apagada."""
    t = Lienzo(16, 16)
    def pon(x, y, c):
        t.px(x, y, c)
    cuerpo = [(7, 1), (8, 1)] + [(x, y) for y in range(2, 14) for x in (7, 8)]
    alas = [(x, y) for y in range(7, 14) for x in range(7 - (y - 5), 8 + (y - 5)) if 0 <= x < 16]
    cola = [(x, y) for y in (12, 13) for x in (3, 4, 11, 12)]
    for (x, y) in alas + cuerpo + cola:
        pon(x, y, RD if vida else GD)
    if vida:
        for (x, y) in alas:
            if x in (7, 8):
                continue
            if (x < 7 and x == 7 - (y - 5)) or (x > 8 and x == 7 + (y - 5)):
                pon(x, y, W_ if y in (11, 12) else DR)
        for y in range(7, 14):
            for x in (5, 10):
                pon(x, y, DR)
        for y in range(3, 6):
            pon(7, y, W_); pon(8, y, GL)
        pon(7, 7, W_); pon(8, 7, W_); pon(7, 8, GL); pon(8, 8, GL)
        pon(3, 13, OR); pon(12, 13, OR); pon(7, 14, TN); pon(8, 14, TN); pon(7, 15, OR); pon(8, 15, OR)
    else:
        for (x, y) in alas + cuerpo + cola:
            pon(x, y, GD)
        for y in range(3, 6):
            pon(7, y, GL)
    return t


def panel(estado=None):
    """Panel completo 64x192 (sin cifras ni naves, que se pintan aparte)."""
    c = Lienzo(64, 192)
    # carriles laterales: tubo de acero con remaches
    for y in range(192):
        for x, col in enumerate((K, GD, GL, W_, GL, GD, K, K)):
            c.px(x, y, col)
        for x, col in enumerate((K, K, GD, GL, W_, GL, GD, K)):
            c.px(56 + x, y, col)
        if y % 24 == 12:
            c.rect(3, y, 4, y + 1, OR); c.rect(59, y, 60, y + 1, OR)
    # placa del logotipo
    c.rect(8, 0, 55, 39, GD)
    c.hline(8, 55, 0, GL); c.hline(8, 55, 1, W_)
    c.hline(8, 55, 38, K); c.hline(8, 55, 39, K)
    for y in range(2, 38):
        c.px(8, y, GL); c.px(9, y, GL)
    c.rect(10, 3, 53, 37, K)
    c.rect(11, 4, 52, 36, GD)
    c.rect(11, 4, 52, 4, GL)
    c.centrado("NEPTUNO", 11, 52, 8, W_, K)
    c.centrado("ATACA", 11, 52, 20, RD, DR)
    c.hline(14, 49, 31, TN); c.hline(14, 49, 32, OR)
    for (x, y) in ((13, 6), (50, 6), (13, 34), (50, 34)):
        c.rect(x, y, x + 1, y + 1, OR)
    # cabeceras
    def cabecera(y0, texto):
        c.rect(8, y0, 55, y0 + 15, GD)
        c.hline(8, 55, y0, K); c.hline(8, 55, y0 + 1, GL)
        c.hline(8, 55, y0 + 14, K); c.hline(8, 55, y0 + 15, K)
        c.rect(12, y0 + 3, 51, y0 + 12, K)
        c.centrado(texto, 12, 51, y0 + 5, TN, K)
        for x in (9, 10, 53, 54):
            c.rect(x, y0 + 6, x, y0 + 9, OR)
    cabecera(40, "PUNTOS")
    cabecera(88, "VIDAS")
    cabecera(128, "FASE")
    # biseles de las ventanas
    def ventana(y0, y1):
        c.hline(8, 55, y0, GL); c.hline(8, 55, y0 + 1, GD)
        c.hline(8, 55, y1, GD); c.hline(8, 55, y1 - 1, GL)
    ventana(56, 87)         # puntos
    c.hline(8, 55, 82, K); c.hline(8, 55, 83, K)
    c.hline(8, 55, 84, TN); c.hline(8, 55, 85, OR)
    c.hline(8, 55, 86, K); c.hline(8, 55, 87, K)
    c.hline(8, 55, 120, GD); c.hline(8, 55, 121, TN); c.hline(8, 55, 122, OR)
    c.hline(8, 55, 123, K); c.hline(8, 55, 124, GD); c.hline(8, 55, 125, GL); c.hline(8, 55, 126, K); c.hline(8, 55, 127, K)
    # ventana decorativa de fase: retícula tenue
    c.hline(8, 55, 144, GL); c.hline(8, 55, 145, GD)
    for y in range(146, 160):
        for x in range(8, 56):
            if (x - 8) % 8 == 0 or (y - 146) % 8 == 0:
                c.px(x, y, GD)
    c.hline(8, 55, 158, GD); c.hline(8, 55, 159, GL)
    # chevrones de fase
    for k in range(3):
        for j in range(8):
            d = abs(j - 3.5)
            c.px(10 + k * 4 + int(d), 164 + j, OR)
            c.px(53 - k * 4 - int(d), 164 + j, OR)
    c.hline(8, 55, 160, K); c.hline(8, 55, 161, K)
    c.hline(8, 55, 176, GD); c.hline(8, 55, 177, TN); c.hline(8, 55, 178, OR); c.hline(8, 55, 179, K)
    # franja de peligro y base
    for y in range(176 + 4, 192):
        for x in range(8, 56):
            c.px(x, y, GD)
    for y in range(184, 190):
        for x in range(8, 56):
            c.px(x, y, TN if ((x + y) // 4) % 2 == 0 else K)
    c.hline(8, 55, 183, GL); c.hline(8, 55, 190, K); c.hline(8, 55, 191, K)
    return c


def tile(c, tx, ty):
    return tuple(tuple(c.p[ty * 8 + y][tx * 8 + x] for x in range(8)) for y in range(8))


def main():
    ids_digitos = list(range(179, 199))
    ids_vida = [199, 200, 201, 202]
    ids_vida_apagada = [175, 176, 177, 178]
    banco = {}                     # id -> bytes
    pan = panel()
    # celdas dinámicas del mapa (fila, columna)
    dinamica = {}
    for c in range(1, 7):
        dinamica[(8, c)] = 179; dinamica[(9, c)] = 180
    for k, c in enumerate(range(1, 7)):
        dinamica[(13, c)] = (199, 200)[k % 2]; dinamica[(14, c)] = (201, 202)[k % 2]
    for c in (3, 4):
        dinamica[(20, c)] = 179; dinamica[(21, c)] = 180
    # el fondo de las celdas dinámicas del panel es negro
    for (r, c) in dinamica:
        for y in range(8):
            for x in range(8):
                pan.px(c * 8 + x, r * 8 + y, K)
    pool = list(range(73, 175))
    vistos = {}
    mapa = []
    for r in range(24):
        fila = []
        for c in range(8):
            if (r, c) in dinamica:
                fila.append(dinamica[(r, c)]); continue
            t = tile(pan, c, r)
            if all(v == 0 for row in t for v in row):
                fila.append(1); continue
            if t not in vistos:
                vistos[t] = pool.pop(0)
                banco[vistos[t]] = planar([list(row) for row in t])
            fila.append(vistos[t])
        mapa.append(fila)
    # cifras y naves
    for n in range(10):
        d = digito(n)
        for part in (0, 1):
            rows = [d.p[part * 8 + y] for y in range(8)]
            banco[ids_digitos[n * 2 + part]] = planar(rows)
    for k, (v, ids) in enumerate(((True, ids_vida), (False, ids_vida_apagada))):
        n = nave(v)
        for i, (tx, ty) in enumerate(((0, 0), (1, 0), (0, 1), (1, 1))):
            rows = [n.p[ty * 8 + y][tx * 8:tx * 8 + 8] for y in range(8)]
            banco[ids[i]] = planar(rows)
    ocupados = len(vistos)
    assert ocupados <= len(pool) + ocupados, ocupados
    # ficheros de mapa y de ids
    (OUT / "hud.bin").write_bytes(b"".join(v.to_bytes(2, "little") for fila in mapa for v in fila))
    # life_ids: ocho palabras de nave viva (dos filas) seguidas de las de nave apagada
    # (la rutina del motor suma 8 bytes para obtener la versión apagada).
    vida = ids_vida
    apag = ids_vida_apagada
    # vida: fila1 = (199,200) fila2 = (201,202) ; apagada: fila1 = (175,176) fila2 = (177,178)
    datos = b"".join(v.to_bytes(2, "little") for v in (vida[0], vida[1], vida[2], vida[3], apag[0], apag[1], apag[2], apag[3]))
    (OUT / "life_ids.bin").write_bytes(datos)
    # parchear todos los bancos
    for nombre in ["background.bin"] + [f"background{i}.bin" for i in range(2, 6)] + [f"boss_background{i}.bin" for i in range(1, 6)]:
        b = bytearray((OUT / nombre).read_bytes())
        for idt, bs in banco.items():
            b[idt * 32:idt * 32 + 32] = bs
        (OUT / nombre).write_bytes(bytes(b))
    print(f"marcador: {ocupados} tiles de panel, hasta {max(vistos.values())}")
    if os.environ.get("NEPTUNO_VISTA"):
        from PIL import Image
        pal = list((OUT / "palette.bin").read_bytes())[:16]
        im = Image.new("RGB", (64, 192))
        def tl(i):
            b = banco.get(i)
            if b is None:
                return [[0] * 8 for _ in range(8)]
            return [[sum(((b[y * 4 + k] >> (7 - x)) & 1) << k for k in range(4)) for x in range(8)] for y in range(8)]
        lives, score, stage = 2, 4380, 3
        digs = "%06d" % score
        for r in range(24):
            for c in range(8):
                i = mapa[r][c]
                if (r, c) in dinamica:
                    if r in (8, 9):
                        i = ids_digitos[int(digs[c - 1]) * 2 + (r - 8)]
                    elif r in (13, 14):
                        slot = (c - 1) // 2
                        base = ids_vida if slot < lives else ids_vida_apagada
                        i = base[(r - 13) * 2 + (c - 1) % 2]
                    else:
                        i = ids_digitos[(0 if c == 3 else stage) * 2 + (r - 20)]
                t = tl(i)
                for y in range(8):
                    for x in range(8):
                        im.putpixel((c * 8 + x, r * 8 + y), sms_rgb(pal[t[y][x]]))
        im.resize((64 * 5, 192 * 5), Image.NEAREST).save(os.path.join(os.environ["NEPTUNO_VISTA"], "marcador.png"))


if __name__ == "__main__":
    main()
