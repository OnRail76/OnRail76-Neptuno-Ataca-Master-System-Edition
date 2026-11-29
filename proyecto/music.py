"""Banda sonora original de NEPTUNO ATACA (compositor: Tony C. Ware, 2026).

Genera siete temas de 128 pasos (título, cinco fases, final) y cinco temas de jefe de 64 pasos.
Formato por paso (10 bytes): 3 pares (latch+bajo, parte alta) de periodo PSG para bajo/melodía/acompañamiento,
3 volúmenes (0 fuerte .. 15 mudo) y un byte de percusión (0 nada, 1 pulso, 2 roce, 3 caja).

  0 Título        Re menor, himno heroico con galope de bajo.
  1 Fase 1        Sol mayor, marcha naval mediterránea.
  2 Fase 2        Re dórico, arpegios fluidos del Egeo.
  3 Fase 3        Re hijaz (escala siria), bordón y ritmo de darbuka.
  4 Fase 4        Mi menor con séptimas, noche francesa lenta.
  5 Fase 5        La frigio dominante, cadencia andaluza rápida.
  6 Final         Do mayor, victoria serena.
Uso: python music.py [--wav carpeta]   (la vista previa WAV es opcional)"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "assets"


def period(midi):
    while True:
        p = round(3579545 / (32 * 440 * 2 ** ((midi - 69) / 12)))
        if p <= 1023:
            return max(1, p)
        midi += 12


def deg(root, scale, d):
    o, i = divmod(d, len(scale))
    return root + scale[i] + 12 * o


MIN = [0, 2, 3, 5, 7, 8, 10]
MAJ = [0, 2, 4, 5, 7, 9, 11]
DOR = [0, 2, 3, 5, 7, 9, 10]
HIJ = [0, 1, 4, 5, 7, 8, 10]
M, m, M7, m7, MA7, d7 = [0, 4, 7], [0, 3, 7], [0, 4, 7, 10], [0, 3, 7, 10], [0, 4, 7, 11], [0, 3, 6, 9]
Q5 = [0, 7, 12]


def melody(text):
    t = text.split()
    assert len(t) == 32, (len(t), text)
    return t


def step_bytes(notes, vols, drum):
    b = bytearray()
    for ch, n in enumerate(notes):
        p = period(n)
        b += bytes((0x80 + ch * 0x20 + (p & 15), p >> 4))
    b += bytes(vols) + bytes((drum,))
    return b


def compose(t):
    data = bytearray()
    key, scale, lead_up = t["key"], t["scale"], t.get("lead_up", 12)
    phr = {k: melody(v) for k, v in t["phrases"].items()}
    last = key + lead_up
    for bar in range(8):
        root_off, ch = t["bars"][bar]
        unit = phr[t["order"][bar // 2]]
        for step in range(16):
            tok = unit[(bar % 2) * 16 + step]
            # melodía
            if tok == ".":
                lead, lv = last, 15
            elif tok == "h":
                lead, lv = last, t.get("hold", 9)
            else:
                lead = deg(key + lead_up, scale, int(tok))
                last = lead
                lv = t.get("lead_vol", 3) + (1 if step % 2 else 0)
            # bajo
            bo = t["bass"][step]
            if bo is None:
                bass, bv = key + root_off, 15
            else:
                bass = key + root_off + bo
                bv = t.get("bass_vol", 3) if step % 4 == 0 else t.get("bass_vol", 3) + 3
            # acompañamiento
            mode = t["pad"]
            tones = [key + 12 + root_off + x for x in ch]
            if mode == "block":
                pad = tones[[0, 1, 2, 1][step // 4] % len(tones)]
            elif mode == "arp":
                pad = tones[step % len(tones)] + (12 if step % 8 >= 4 else 0)
            elif mode == "drone":
                pad = key + 12 + (0 if step % 8 < 6 else 7)
            else:  # "fifth": alterna fundamental y quinta del acorde
                pad = tones[0] + (7 if step % 2 else 0)
            pv = t.get("pad_vol", 10)
            data += step_bytes((bass, lead, pad), (bv, lv, pv), t["drums"][step])
    assert len(data) == 1280
    return data


# --------------------------------------------------------------------------- temas
TEMAS = []

# 0. Título: himno en Re menor.
TEMAS.append(dict(
    name="Neptuno ataca (título)", key=50, scale=MIN, tempo=5,
    bars=[(0, m), (8, M), (3, M), (10, M), (0, m), (8, M), (7, M), (0, m)],
    bass=[0, None, 0, 0, 0, None, 0, 0, 0, None, 0, 0, 7, None, 12, 7],
    pad="block", pad_vol=10, bass_vol=3, lead_vol=2, hold=7,
    drums=[1, 0, 2, 0, 3, 0, 2, 0, 1, 0, 2, 0, 3, 0, 2, 2],
    phrases=dict(
        A="4 h h h 7 h h h 9 h h h 7 h 4 h  5 h h h 4 h h h 2 h h h 4 h . .",
        B="7 h 9 h 11 h 9 h 7 h h h 4 h 5 h  7 h 9 h 7 h 5 h 4 h 2 h 0 h h h",
        C="9 h h h 11 h h h 9 h 7 h 9 h h h  7 h h h 4 h h h 2 h 4 h 0 h h h"),
    order="ABAC"))

# 1. Fase 1: marcha naval en Sol mayor.
TEMAS.append(dict(
    name="Rumbo a Cartagena (fase 1)", key=43, scale=MAJ, tempo=5,
    bars=[(0, M), (0, M), (5, M), (0, M), (7, M), (5, M), (0, M), (7, M)],
    bass=[0, None, 12, None, 7, None, 12, None, 0, None, 12, None, 7, None, 12, None],
    pad="fifth", pad_vol=11, bass_vol=3, lead_vol=3, hold=8,
    drums=[3, 0, 0, 0, 1, 0, 0, 0, 3, 0, 0, 0, 1, 0, 2, 2],
    phrases=dict(
        A="0 h 2 h 4 h h h 2 h 0 h 4 h h h  5 h 4 h 2 h h h 4 h 2 h 0 h . .",
        B="4 h 4 h 7 h 4 h 2 h 2 h 5 h h h  4 h 2 h 0 h 2 h 4 h h h 2 h . .",
        C="7 h h h 9 h 7 h 4 h 7 h 4 h h h  2 h 4 h 2 h 0 h 2 h 4 h 0 h h h"),
    order="ABAC"))

# 2. Fase 2: arpegios dóricos, el Egeo.
TEMAS.append(dict(
    name="Egeo (fase 2)", key=50, scale=DOR, tempo=5,
    bars=[(0, m7), (5, M7), (0, m7), (5, M7), (3, MA7), (5, M7), (0, m7), (7, m7)],
    bass=[0, None, None, 0, None, None, 7, None, 0, None, None, 0, None, 7, None, None],
    pad="arp", pad_vol=12, bass_vol=3, lead_vol=3, hold=9,
    drums=[1, 0, 0, 2, 3, 0, 0, 2, 1, 0, 0, 2, 3, 0, 2, 0],
    phrases=dict(
        A="4 h . 5 6 h 5 4 h 2 h . 4 h 2 h  0 h . 2 4 h 2 0 h 2 h . 4 h h h",
        B="6 h 7 h 9 h 7 h 6 h 5 h 4 h . .  5 h 6 h 5 h 4 h 2 h 4 h 5 h h h",
        C="9 h 7 h 6 h 5 h 6 h 7 h 9 h h h  7 h 6 h 5 h 4 h 2 h 0 h 2 h h h"),
    order="ABAC"))

# 3. Fase 3: Siria, escala hijaz sobre bordón de Re.
TEMAS.append(dict(
    name="Damasco (fase 3)", key=50, scale=HIJ, tempo=5,
    bars=[(0, m), (0, m), (1, M), (0, m), (0, m), (1, M), (10, M), (0, m)],
    bass=[0, None, 0, 0, None, 0, 7, None, 0, None, 0, 0, None, 7, 0, None],
    pad="drone", pad_vol=10, bass_vol=3, lead_vol=2, hold=7,
    drums=[3, 0, 0, 1, 0, 2, 3, 0, 0, 1, 0, 0, 3, 0, 2, 1],
    phrases=dict(
        A="7 h 8 7 h 5 4 h h 5 4 h 1 0 h h  4 h 5 4 h 1 0 h 1 h 4 h h h . .",
        B="7 h h 8 9 8 7 h 5 h 4 h 5 h h h  4 5 4 h 1 h 0 h 1 4 5 h 4 h h h",
        C="9 h 8 9 11 9 8 h 7 h 5 h 4 h 5 h  7 h 5 4 h 1 0 h 1 0 h h 0 h h h"),
    order="ABAC"))

# 4. Fase 4: noche en Francia, Mi menor con séptimas (lenta).
TEMAS.append(dict(
    name="Nocturno de Sena (fase 4)", key=52, scale=MIN, tempo=6,
    bars=[(0, m7), (8, MA7), (5, m7), (7, M7), (0, m7), (5, m7), (2, d7), (7, M7)],
    bass=[0, None, None, None, 7, None, None, None, 0, None, None, None, 7, None, 12, None],
    pad="arp", pad_vol=12, bass_vol=4, lead_vol=3, hold=10,
    drums=[2, 0, 0, 0, 3, 0, 0, 0, 2, 0, 0, 0, 3, 0, 0, 2],
    phrases=dict(
        A="4 h h h h h 2 h 3 h h h 4 h h h  5 h h h h h 4 h 3 h h h 2 h h h",
        B="7 h h h 6 h 4 h 6 h h h 5 h h h  4 h h h 2 h 3 h 4 h h h h h . .",
        C="9 h h h 7 h h h 6 h 4 h 5 h h h  4 h h h 3 h 2 h 0 h h h h h h h"),
    order="ABAC", lead_up=12))

# 5. Fase 5: España, cadencia andaluza en La frigio dominante (rápida).
TEMAS.append(dict(
    name="Flamenco de fuego (fase 5)", key=45, scale=HIJ, tempo=4,
    bars=[(0, M), (10, M), (8, M), (7, M), (0, M), (10, M), (8, M), (7, M)],
    bass=[0, 0, None, 0, 7, None, 0, 0, 0, None, 7, 0, 12, None, 7, None],
    pad="fifth", pad_vol=10, bass_vol=3, lead_vol=2, hold=8,
    drums=[3, 2, 1, 2, 3, 2, 1, 1, 3, 2, 1, 2, 3, 1, 3, 1],
    phrases=dict(
        A="7 h 8 7 5 h 4 h 5 4 1 h 0 h h h  7 8 7 5 4 5 4 h 1 h 4 h 0 h . .",
        B="9 h 8 9 11 9 8 h 7 h 8 7 5 h h h  4 5 4 1 0 1 4 h 5 h 7 h 4 h h h",
        C="11 h 12 11 9 8 7 h 8 9 8 7 5 4 5 h  4 h 1 h 0 h 1 4 5 4 1 0 h h h h"),
    order="ABAC", lead_up=12))

# 6. Final: Do mayor, victoria serena.
TEMAS.append(dict(
    name="Amanecer en el mar (final)", key=48, scale=MAJ, tempo=6,
    bars=[(0, M), (7, M), (9, m), (5, M), (0, M), (5, M), (7, M), (0, M)],
    bass=[0, None, None, None, 7, None, None, None, 12, None, None, None, 7, None, None, None],
    pad="block", pad_vol=11, bass_vol=4, lead_vol=3, hold=10,
    drums=[2, 0, 0, 0, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0],
    phrases=dict(
        A="4 h h h 7 h h h 9 h h h 7 h h h  9 h h h 7 h h h 4 h h h 2 h . .",
        B="7 h h h 9 h h h 11 h h h 9 h 7 h  9 h h h 7 h 5 h 4 h h h 2 h h h",
        C="11 h h h 9 h 7 h 9 h h h 7 h h h  4 h 7 h 5 h 2 h 0 h h h h h h h"),
    order="ABAC", lead_up=12))


# --------------------------------------------------------------------------- jefes
def jefe(key, scale, roots, motif, bass_pat, drum_pat, bvol=4):
    """Cuatro compases: roots (semitonos), motif 16 grados, bajo/percusión de 16 pasos."""
    d = bytearray()
    for bar, r in enumerate(roots):
        for s in range(16):
            mo = motif[(s + (4 if bar == 3 else 0)) % 16]
            lead = deg(key + 12 + r, scale, mo)
            bo = bass_pat[s]
            bass = key + r + (bo or 0)
            bv = 15 if bo is None else (bvol if s % 4 == 0 else bvol + 3)
            pad = key + 12 + r + (7 if s < 8 else (6 if bar == 3 else 3))
            d += step_bytes((bass, lead, pad), (bv, 7 if s % 2 == 0 else 11, 11), drum_pat[s])
    assert len(d) == 640
    return d


def jefe1():
    d = bytearray()
    for bar, root in enumerate((50, 51, 48, 46)):
        motif = [12, 13, 19, 12, 15, 13, 10, 7, 12, 19, 24, 19, 15, 13, 12, 7]
        for s in range(16):
            notes = (root + (12 if s in (3, 11) else 0), root + motif[s], root + (19 if s < 8 else 13))
            d += step_bytes(notes, (5 if s in (0, 3, 4, 6, 8, 11, 12, 14) else 15, 7 if s % 2 == 0 else 11, 11),
                            3 if s in (4, 12) else 1 if s % 4 == 0 else 2)
    return d


JEFES = [
    ("Acero sumergido", jefe1()),
    ("Tormenta egea", jefe(50, DOR, (0, 5, 3, 7), [0, 2, 4, 2, 5, 4, 2, 0, 7, 5, 4, 2, 5, 4, 2, 1],
                           [0, None, 0, None, 7, None, 0, 0, 0, None, 0, None, 5, None, 7, 0],
                           [3, 0, 1, 0, 3, 0, 1, 2, 3, 0, 1, 0, 3, 0, 1, 1])),
    ("Fortaleza del desierto", jefe(50, HIJ, (0, 1, 0, 10), [0, 1, 4, 1, 0, 1, 4, 5, 7, 5, 4, 1, 0, 1, 0, 0],
                                    [0, 0, None, 0, 0, None, 7, 0, 0, 0, None, 0, 7, None, 0, 0],
                                    [3, 1, 0, 1, 3, 0, 1, 1, 3, 1, 0, 1, 3, 0, 3, 1])),
    ("Torre de acero", jefe(52, MIN, (0, 8, 2, 7), [0, 2, 3, 2, 4, 3, 2, 0, 7, 6, 4, 3, 2, 3, 2, 0],
                            [0, None, None, 0, None, 0, None, 7, 0, None, None, 0, None, 0, 7, None],
                            [3, 0, 0, 1, 3, 0, 1, 0, 3, 0, 0, 1, 3, 0, 3, 3], 3)),
    ("Última batalla", jefe(45, HIJ, (0, 10, 8, 7), [4, 5, 4, 1, 0, 1, 4, 5, 7, 8, 7, 5, 4, 1, 4, 5],
                            [0, 0, 7, 0, 0, 7, 0, 0, 12, 0, 7, 0, 0, 7, 12, 7],
                            [3, 1, 3, 1, 3, 1, 3, 1, 3, 1, 3, 1, 3, 3, 3, 3], 3)),
]


def wav(carpeta):
    """Vista previa aproximada con ondas cuadradas (22,05 kHz): un WAV por tema."""
    import struct
    import wave
    sr = 22050
    for nombre, datos, base, pasos in [(f"tema{i}", compose(t), t["tempo"], 128) for i, t in enumerate(TEMAS)] + \
            [(f"jefe{i + 1}", j[1], 5, 64) for i, j in enumerate(JEFES)]:
        out = bytearray()
        for s in range(pasos):
            frames = base + (s & 1 if nombre.startswith("tema") else 0) + 1
            n = int(sr * frames / 50)
            r = datos[s * 10:s * 10 + 10]
            v = []
            for c in range(3):
                p = r[c * 2] & 15 | r[c * 2 + 1] << 4
                v.append((3579545 / (32 * max(p, 1)), r[6 + c]))
            for i in range(n):
                x = 0
                for f, att in v:
                    if att < 15:
                        x += (6000 if (i * f / sr) % 1 < .5 else -6000) * (1 - att / 16)
                out += struct.pack("<h", int(max(-30000, min(30000, x / 1.6))))
        with wave.open(str(Path(carpeta) / f"{nombre}.wav"), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(bytes(out))


def main():
    OUT.mkdir(exist_ok=True)
    info = []
    for i, t in enumerate(TEMAS):
        (OUT / f"theme{i}.bin").write_bytes(compose(t))
        info.append({"tema": i, "titulo": t["name"], "pasos": 128, "cuadros_base": t["tempo"]})
    for i, (nombre, d) in enumerate(JEFES, 1):
        (OUT / f"boss{i}.bin").write_bytes(d)
        info.append({"jefe": i, "titulo": nombre, "pasos": 64})
    # el motor lee la tabla de tempos del ensamblador: debe coincidir
    (OUT / "music_info.json").write_text(json.dumps(
        {"compositor": "Tony C. Ware", "año": 2026, "temas": info,
         "tempo_cuadros": [t["tempo"] for t in TEMAS]}, ensure_ascii=False, indent=2))
    for viejo in ("music.bin", "boss_music.bin", "boss_music_info.json"):
        (OUT / viejo).unlink(missing_ok=True)
    print(f"Música original: {len(TEMAS)} temas de 1280 bytes + {len(JEFES)} de jefe de 640 bytes")
    if "--wav" in sys.argv:
        wav(sys.argv[sys.argv.index("--wav") + 1])


if __name__ == "__main__":
    main()
