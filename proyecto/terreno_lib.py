"""Biblioteca de terrenos: lienzo de 192x896 píxeles con índices de paleta, campo de clases
con mezcla por esquinas (cuadrícula dual), superposiciones por tiles, objetos y empaquetado
en los 157 huecos de tile libres de cada banco de fase."""
from pathlib import Path
from PIL import Image
import random, math

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "assets"
W, H, TW, TH = 192, 896, 24, 112
T = None  # transparente en arte ASCII


def words(b):
    return [b[i] | b[i + 1] << 8 for i in range(0, len(b), 2)]


def sms_rgb(c):
    return ((c & 3) * 85, ((c >> 2) & 3) * 85, ((c >> 4) & 3) * 85)


def planar(rows):
    out = bytearray()
    for y in range(8):
        for plane in range(4):
            out.append(sum(((rows[y][x] >> plane) & 1) << (7 - x) for x in range(8)))
    return bytes(out)


def fixed_slots():
    fixed = {0, 1}
    for f in ("font_ids.bin", "score_ids.bin", "life_ids.bin", "turret_tiles.bin", "hud.bin"):
        fixed |= {w & 511 for w in words((OUT / f).read_bytes())}
    return fixed


def art(lines, legend):
    """Arte ASCII -> matriz de índices (None = transparente)."""
    return [[legend.get(ch) if ch != "." else None for ch in line] for line in lines]


class Canvas:
    def __init__(self, seed):
        self.p = [[0] * W for _ in range(H)]
        self.k = [[0] * W for _ in range(H)]  # clase de cada píxel (para efectos)
        self.rng = random.Random(seed)
        self.foot = {}  # (tx,ty) -> variante forzada

    # ----- primitivas -----
    def put(self, x, y, c):
        if c is not None and 0 <= x < W:
            self.p[y % H][x] = c

    def stamp(self, x, y, a):
        for j, row in enumerate(a):
            for i, c in enumerate(row):
                self.put(x + i, y + j, c)

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.put(x, y, c)

    def tile_at(self, tx, ty):
        return [self.p[(ty * 8 + y) % H][tx * 8:tx * 8 + 8] for y in range(8)]

    # ----- campo de clases por esquinas -----
    def field(self, cls, textures, dither=0.9, pure_variants=3, seed=1):
        """cls[vy][vx] enteros (vy mod 112, 25 columnas). textures[c] = (base, [(umbral,color)], dash)."""
        r = random.Random(seed)
        perm = list(range(64)); r.shuffle(perm)
        D = [[(perm[y * 8 + x] + 0.5) / 64 - 0.5 for x in range(8)] for y in range(8)]
        spk = {}
        for c in textures:
            spk[c] = [[r.random() for _ in range(8)] for _ in range(8)]
        for ty in range(TH):
            for tx in range(TW):
                c00 = cls[ty % TH][tx]; c10 = cls[ty % TH][tx + 1]
                c01 = cls[(ty + 1) % TH][tx]; c11 = cls[(ty + 1) % TH][tx + 1]
                pure = c00 == c10 == c01 == c11
                v = 0
                if pure:
                    v = self.foot.get((tx, ty), (tx * 7 + ty * 13 + (tx * ty) % 5) % pure_variants)
                for y in range(8):
                    for x in range(8):
                        u = (x + .5) / 8; w = (y + .5) / 8
                        val = (1 - u) * (1 - w) * c00 + u * (1 - w) * c10 + (1 - u) * w * c01 + u * w * c11
                        c = int(math.floor(val + .5 + dither * D[y][x]))
                        base, specks, dash = textures[c]
                        s = spk[c][(y + 5 * v) % 8][(x + 3 * v) % 8]
                        col = base
                        for thr, sc in specks:
                            if s < thr:
                                col = sc; break
                        else:
                            if dash:
                                sl = spk[c][(y + 5 * v) % 8][(x - 1 + 3 * v) % 8]
                                for thr, sc in specks:
                                    if sl < thr:
                                        col = sc; break
                        px, py = tx * 8 + x, ty * 8 + y
                        self.p[py][px] = col
                        self.k[py][px] = c

    def edge_fx(self, a, b, color, every=1):
        """Pinta con color los píxeles de clase a que tocan clase b (espuma, orilla)."""
        todo = []
        for y in range(H):
            for x in range(W):
                if self.k[y][x] != a:
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    xx = x + dx
                    if 0 <= xx < W and self.k[(y + dy) % H][xx] == b:
                        if (x + y) % every == 0:
                            todo.append((x, y))
                        break
        for x, y in todo:
            self.p[y][x] = color

    # ----- máscaras de tiles con autotile de cuatro vecinos -----
    def mask_layer(self, mask, drawer):
        """mask: conjunto de (tx,ty); drawer(n,e,s,w,tx,ty)-> matriz 8x8 de índices (None = no tocar)."""
        for (tx, ty) in sorted(mask):
            n = (tx, (ty - 1) % TH) in mask
            s = (tx, (ty + 1) % TH) in mask
            e = (tx + 1, ty) in mask
            w = (tx - 1, ty) in mask
            t = drawer(n, e, s, w, tx, ty)
            for y in range(8):
                for x in range(8):
                    c = t[y][x]
                    if c is not None:
                        self.p[(ty * 8 + y) % H][tx * 8 + x] = c

    # ----- salida -----
    def pack(self, stage):
        fixed = fixed_slots()
        slots = [i for i in range(320) if i not in fixed]
        base = (OUT / "background.bin").read_bytes()
        lookup = {}; order = []
        world = []
        for ty in range(TH):
            row = []
            for tx in range(TW):
                key = planar(self.tile_at(tx, ty))
                if key not in lookup:
                    lookup[key] = len(order); order.append(key)
                row.append(lookup[key])
            world.append(row)
        if len(order) > len(slots):
            raise SystemExit(f"fase {stage}: {len(order)} tiles distintos, el límite es {len(slots)}")
        bank = [bytes(32)] * 320
        for i in fixed:
            bank[i] = base[i * 32:i * 32 + 32]
        for key, slot in zip(order, slots):
            bank[slot] = key
        wb = b"".join((slots[t]).to_bytes(2, "little") for row in world for t in row)
        (OUT / (f"background{stage}.bin" if stage > 1 else "background.bin")).write_bytes(b"".join(bank))
        (OUT / (f"world{stage}.bin" if stage > 1 else "world.bin")).write_bytes(wb)
        return len(order), len(slots)

    def preview(self, path, pal, scale=1):
        rgb = [sms_rgb(c) for c in pal]
        im = Image.new("RGB", (W, H))
        im.putdata([rgb[c] for row in self.p for c in row])
        if scale != 1:
            im = im.resize((W * scale, H * scale), Image.NEAREST)
        im.save(path)


class Spr:
    """Sprite de índices de paleta con transparencia (None)."""
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.a = [[None] * w for _ in range(h)]

    def px(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.a[y][x] = c

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.px(x, y, c)

    def line(self, x0, y0, x1, y1, c):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            self.px(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), c)

    def disc(self, cx, cy, r, c):
        for y in range(self.h):
            for x in range(self.w):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                    self.px(x, y, c)

    def ring(self, cx, cy, r0, r1, c):
        for y in range(self.h):
            for x in range(self.w):
                d = (x - cx) ** 2 + (y - cy) ** 2
                if r0 * r0 <= d <= r1 * r1:
                    self.px(x, y, c)


def put_sprite(cv, tx, ty, spr):
    """Estampa el sprite alineado a tiles (tx,ty en tiles)."""
    cv.stamp(tx * 8, ty * 8, spr.a)
