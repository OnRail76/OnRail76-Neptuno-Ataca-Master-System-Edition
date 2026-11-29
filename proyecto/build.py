"""Construye la ROM de NEPTUNO ATACA y sella el encabezado Sega.

Ensamblador: SjASMPlus si está disponible (variable SJASMPLUS o PATH); si no,
tools/z80asm.py, incluido en el proyecto, que genera una ROM idéntica byte a byte.
Recursos: si existe la carpeta art/ se regeneran con assets.py (requiere Pillow);
si no, se usan los datos ya generados de assets/. Los terrenos de las cinco fases los dibuja
siempre terrenos.py (requiere Pillow) y sustituyen a los de assets.py.
"""
import hashlib, json, os, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ROM_NAME = "NEPTUNO_ATACA_SMS_V1.0.sms"
(ROOT / "build").mkdir(exist_ok=True)

def run(*args, **kw):
    subprocess.run([str(a) for a in args], check=True, **kw)

# 1. Recursos y datos generados.
if (ROOT / "art").is_dir():
    run(sys.executable, ROOT / "assets.py")
else:
    print("art/ no está presente: se usan los recursos ya generados en assets/.")
run(sys.executable, ROOT / "marcador.py", cwd=ROOT)
run(sys.executable, ROOT / "gameover.py", cwd=ROOT)
run(sys.executable, ROOT / "terrenos.py", cwd=ROOT)
run(sys.executable, ROOT / "enemigos.py", cwd=ROOT)
run(sys.executable, ROOT / "music.py")
run(sys.executable, ROOT / "waves.py")

# 2. Ensamblado del banco base (64 KiB).
assembler = os.environ.get("SJASMPLUS") or shutil.which("sjasmplus")
if assembler:
    run(assembler, "--sym=../build/symbols.sym", "main.asm", cwd=ROOT / "src")
else:
    print("SjASMPlus no encontrado: se usa tools/z80asm.py.")
    run(sys.executable, "-I", ROOT / "tools/z80asm.py", "main.asm", "--sym", "../build/symbols.sym", cwd=ROOT / "src")

# 3. Bancos de terreno, jefes y final; checksum Sega.
rom = bytearray((ROOT / "build/base.bin").read_bytes())
for stage in range(2, 6):
    bank = (ROOT / f"assets/background{stage}.bin").read_bytes() + (ROOT / f"assets/world{stage}.bin").read_bytes()
    assert len(bank) <= 16384
    rom.extend(bank.ljust(16384, b"\xff"))
for stage in range(1, 6):
    rom.extend((ROOT / f"assets/boss_background{stage}.bin").read_bytes().ljust(16384, b"\xff"))
endbank = (ROOT / "assets/ending.bin").read_bytes()
assert len(endbank) == 15888
rom.extend(endbank.ljust(16384, b"\xff"))
rom.extend(b"\xff" * (262144 - len(rom)))
rom[0x7ffa:0x7ffc] = ((sum(rom[:0x7ff0]) + sum(rom[0x8000:])) & 65535).to_bytes(2, "little")
assert len(rom) == 262144 and rom[0x7ff0:0x7ff8] == b"TMR SEGA"

(ROOT / "build" / ROM_NAME).write_bytes(rom)
(ROOT / "build/build_manifest.json").write_text(json.dumps({
    "rom_sha256": hashlib.sha256(rom).hexdigest(),
    "symbols_sha256": hashlib.sha256((ROOT / "build/symbols.sym").read_bytes()).hexdigest()}, indent=2))
print(f"ROM de {len(rom)} bytes; checksum {rom[0x7ffa:0x7ffc].hex()}")
