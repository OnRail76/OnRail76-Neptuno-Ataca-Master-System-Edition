"""Pantalla de GAME OVER: letras enormes de 5x7 celdas (cada celda es un ladrillo biselado de 8x8 píxeles)
y la puntuación final en cifras de 3x5 celdas. Genera src/gameover.inc y assets/gameover_rle.bin."""
from pathlib import Path
from terreno_lib import planar, sms_rgb

ROOT = Path(__file__).resolve().parent
LETRAS = {
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
}
CIFRAS = ["111101101101111", "010110010010111", "111001111100111", "111001111001111", "101101111001001",
          "111100111001111", "111100111101111", "111001001001001", "111101111101111", "111101111001111"]
# paleta: 0 azul noche, 1 blanco, 2-8 degradado superior, 9-15 sombras del degradado
BASES = [0x0F, 0x0F, 0x0B, 0x0B, 0x07, 0x07, 0x03]
SOMBRAS = [0x0A, 0x0A, 0x06, 0x06, 0x02, 0x02, 0x01]
PALETA = [0x10, 0x3F] + BASES + SOMBRAS


def ladrillo(r):
    base, sombra = 2 + r, 9 + r
    t = [[base] * 8 for _ in range(8)]
    for y in range(8):
        for x in range(8):
            if y == 0 and x < 7 or x == 0 and y < 7:
                t[y][x] = 1
            elif y == 7 or x == 7:
                t[y][x] = sombra
            elif y >= 5:
                t[y][x] = sombra
    t[2][2] = t[2][3] = 1
    return t


def barra():
    t = [[0] * 8 for _ in range(8)]
    for x in range(8):
        t[2][x] = 11; t[3][x] = 4; t[4][x] = 4; t[5][x] = 11
    return t


def main():
    tiles = bytearray(32)                          # tile 0: vacío
    for r in range(7):
        tiles += planar(ladrillo(r))
    tiles += planar(barra())
    (ROOT / "assets/gameover_tiles.bin").write_bytes(bytes(tiles))
    # mapa vacío en RLE: 32x28 palabras de tile 0
    rle = bytearray()
    resto = 32 * 28
    while resto:
        n = min(255, resto); rle += bytes((n, 0, 0)); resto -= n
    rle += b"\x00"
    (ROOT / "assets/gameover_rle.bin").write_bytes(bytes(rle))
    out = ["; Generado por gameover.py", "over_palette:", "    db " + ",".join(f"${c:02x}" for c in PALETA),
           "over_tiles: incbin \"../assets/gameover_tiles.bin\""]
    orden = list(LETRAS)
    out.append("over_glyphs:")
    for k in orden:
        out.append("g_%s:  db " % k + ",".join("%%%s" % (row + "000") for row in LETRAS[k]))
    out.append("over_digits:")
    for d, bits in enumerate(CIFRAS):
        out.append("    db " + ",".join("%%%s" % (bits[i * 3:i * 3 + 3] + "00000") for i in range(5)) + f" ; {d}")
    out.append("over_layout:")
    for fila, palabra in ((1, "GAME"), (9, "OVER")):
        for i, ch in enumerate(palabra):
            out.append(f"    dw g_{ch},$3800+{fila}*64+{4 + 6 * i}*2")
    (ROOT / "src/gameover.inc").write_text("\n".join(out) + "\n")
    print("gameover:", len(tiles) // 32, "tiles,", len(rle), "bytes de mapa")


if __name__ == "__main__":
    main()
