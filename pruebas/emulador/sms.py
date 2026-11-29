"""Master System mínimo: mapper Sega, VDP modo 4, PSG registrado, pad 1. Para verificar NEPTUNO ATACA."""
from z80 import Z80
from PIL import Image


class SMS:
    def __init__(self, rom):
        self.rom = bytes(rom)
        self.ram = bytearray(0x2000)
        self.banks = [0, 1, 2]
        self.vram = bytearray(0x4000)
        self.cram = bytearray(32)
        self.regs = [0] * 16
        self.regs[1] = 0
        self.ctl_latch = None
        self.addr = 0
        self.code = 0
        self.readbuf = 0
        self.status = 0
        self.pad = 0xFF           # 1 = no pulsado
        self.psg = []
        self.cpu = Z80(self)
        self.frame = 0
        self.vblank_pending = False
        self.line_irq = False

    # ---- bus
    def rd(self, a):
        if a < 0x4000:
            if a < 0x400: return self.rom[a] if a < len(self.rom) else 0xFF
            return self.rom[(self.banks[0] * 0x4000 + a) % len(self.rom)]
        if a < 0x8000: return self.rom[(self.banks[1] * 0x4000 + a - 0x4000) % len(self.rom)]
        if a < 0xC000: return self.rom[(self.banks[2] * 0x4000 + a - 0x8000) % len(self.rom)]
        return self.ram[a & 0x1FFF]

    def wr(self, a, v):
        if a >= 0xC000:
            self.ram[a & 0x1FFF] = v
            if a >= 0xFFFC:
                if a == 0xFFFD: self.banks[0] = v
                elif a == 0xFFFE: self.banks[1] = v
                elif a == 0xFFFF: self.banks[2] = v

    def inp(self, p):
        p &= 0xFF
        if p == 0xBF:
            s = self.status; self.status &= 0x1F; self.ctl_latch = None; return s
        if p == 0xBE:
            v = self.readbuf; self.readbuf = self.vram[self.addr & 0x3FFF]; self.addr = (self.addr + 1) & 0x3FFF
            self.ctl_latch = None; return v
        if p == 0x7E: return 0
        if p == 0xDC: return self.pad
        if p == 0xDD: return 0xFF
        return 0xFF

    def out(self, p, v):
        p &= 0xFF
        if p == 0xBF:
            if self.ctl_latch is None:
                self.ctl_latch = v
            else:
                w = self.ctl_latch | v << 8
                self.ctl_latch = None
                self.code = w >> 14
                self.addr = w & 0x3FFF
                if self.code == 0:
                    self.readbuf = self.vram[self.addr]; self.addr = (self.addr + 1) & 0x3FFF
                elif self.code == 2:
                    self.regs[(w >> 8) & 15] = w & 255
        elif p == 0xBE:
            self.ctl_latch = None
            if self.code == 3: self.cram[self.addr & 31] = v
            else: self.vram[self.addr & 0x3FFF] = v
            self.readbuf = v
            self.addr = (self.addr + 1) & 0x3FFF
        elif p == 0x7F:
            self.psg.append((self.frame, v))

    # ---- ejecución
    def run_frame(self, instr=12000):
        c = self.cpu
        for _ in range(instr):
            if c.halted: break
            c.step()
        self.status |= 0x80
        self.frame += 1
        if self.regs[1] & 0x20:
            c.interrupt()

    def run(self, frames, pad=None):
        for _ in range(frames):
            if pad is not None: self.pad = pad(self.frame) if callable(pad) else pad
            self.run_frame()

    # ---- vídeo
    def color(self, i):
        v = self.cram[i]
        return ((v & 3) * 85, ((v >> 2) & 3) * 85, ((v >> 4) & 3) * 85)

    def tile_row(self, base, idx, y):
        o = base + idx * 32 + y * 4
        b = self.vram[o:o + 4]
        return [((b[0] >> (7 - x)) & 1) | ((b[1] >> (7 - x)) & 1) << 1 | ((b[2] >> (7 - x)) & 1) << 2 | ((b[3] >> (7 - x)) & 1) << 3 for x in range(8)]

    def render(self):
        img = Image.new("RGB", (256, 192), self.color(16 + (self.regs[7] & 15)))
        px = img.load()
        if not self.regs[1] & 0x40:
            return img
        nt = (self.regs[2] & 0x0E) << 10
        sx = self.regs[8]; sy = self.regs[9]
        lock_top = self.regs[0] & 0x40
        lock_right = self.regs[0] & 0x80
        prio = [[False] * 256 for _ in range(192)]
        for y in range(192):
            for x in range(256):
                xs = 0 if (lock_top and y < 16) else sx
                ys = 0 if (lock_right and x >= 192) else sy
                X = (x - xs) & 255
                Y = (y + ys) % 224
                e = self.vram[nt + (Y >> 3) * 64 + (X >> 3) * 2] | self.vram[nt + (Y >> 3) * 64 + (X >> 3) * 2 + 1] << 8
                tx, ty = X & 7, Y & 7
                if e & 0x200: tx = 7 - tx
                if e & 0x400: ty = 7 - ty
                c = self.tile_row(0, e & 0x1FF, ty)[tx]
                px[x, y] = self.color(c + (16 if e & 0x800 else 0))
                prio[y][x] = bool(e & 0x1000) and c != 0
        # sprites
        sat = (self.regs[5] & 0x7E) << 7
        base = 0x2000 if self.regs[6] & 4 else 0
        n = 0
        taken = [0] * 192
        for i in range(64):
            yy = self.vram[sat + i]
            if yy == 0xD0: break
            xx = self.vram[sat + 128 + i * 2]
            t = self.vram[sat + 128 + i * 2 + 1]
            if self.regs[0] & 8: xx -= 8
            for ty in range(8):
                Y = yy + 1 + ty
                if not 0 <= Y < 192: continue
                taken[Y] += 1
                if taken[Y] > 8: continue
                row = self.tile_row(base, t, ty)
                for tx in range(8):
                    X = xx + tx
                    if 0 <= X < 256 and row[tx] and not prio[Y][X]:
                        px[X, Y] = self.color(16 + row[tx])
        return img
