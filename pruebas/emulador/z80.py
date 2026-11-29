"""Z80 mínimo pero completo en lo documentado. Sólo para verificación del proyecto NEPTUNO ATACA."""

PAR = [bin(i).count("1") % 2 == 0 for i in range(256)]


class Z80:
    def __init__(self, bus):
        self.bus = bus              # objeto con rd(a), wr(a,v), inp(p), out(p,v)
        self.r = [0] * 8            # B C D E H L (hl) A
        self.f = 0
        self.alt = [0] * 8
        self.altf = 0
        self.ix = self.iy = 0
        self.sp = 0xDFF0
        self.pc = 0
        self.iff1 = self.iff2 = False
        self.im = 1
        self.halted = False
        self.i = 0
        self.rr = 0
        self.ei_delay = False
        self.count = 0

    # ----- acceso
    def rd(self, a): return self.bus.rd(a & 0xFFFF)
    def wr(self, a, v): self.bus.wr(a & 0xFFFF, v & 255)
    def rd16(self, a): return self.rd(a) | self.rd(a + 1) << 8
    def wr16(self, a, v): self.wr(a, v); self.wr(a + 1, v >> 8)
    def fetch(self):
        v = self.bus.rd(self.pc); self.pc = (self.pc + 1) & 0xFFFF; return v
    def fetch16(self):
        lo = self.fetch(); return lo | self.fetch() << 8
    def push(self, v):
        self.sp = (self.sp - 2) & 0xFFFF; self.wr16(self.sp, v)
    def pop(self):
        v = self.rd16(self.sp); self.sp = (self.sp + 2) & 0xFFFF; return v

    def get(self, n): return (self.r[0] << 8 | self.r[1], self.r[2] << 8 | self.r[3], self.r[4] << 8 | self.r[5], self.sp)[n]
    def put(self, n, v):
        v &= 0xFFFF
        if n == 3: self.sp = v
        else: self.r[n * 2] = v >> 8; self.r[n * 2 + 1] = v & 255
    @property
    def hl(self): return self.r[4] << 8 | self.r[5]
    @property
    def bc(self): return self.r[0] << 8 | self.r[1]
    @property
    def de(self): return self.r[2] << 8 | self.r[3]

    # ----- flags: bit7 S,6 Z,5 Y,4 H,3 X,2 P/V,1 N,0 C
    def szp(self, v):
        return (v & 0xA8) | (0x40 if v == 0 else 0) | (4 if PAR[v] else 0)

    def alu(self, op, v):
        a = self.r[7]
        if op in (0, 1):                       # ADD/ADC
            c = (self.f & 1) if op == 1 else 0
            t = a + v + c
            res = t & 255
            f = (res & 0xA8) | (0x40 if res == 0 else 0) | (0x10 if (a & 15) + (v & 15) + c > 15 else 0)
            if (~(a ^ v) & (a ^ res)) & 0x80: f |= 4
            if t > 255: f |= 1
            self.f = f; self.r[7] = res
        elif op in (2, 3, 7):                  # SUB/SBC/CP
            c = (self.f & 1) if op == 3 else 0
            t = a - v - c
            res = t & 255
            f = (res & 0xA8) | (0x40 if res == 0 else 0) | 2 | (0x10 if (a & 15) - (v & 15) - c < 0 else 0)
            if ((a ^ v) & (a ^ res)) & 0x80: f |= 4
            if t < 0: f |= 1
            if op == 7: f = (f & ~0x28) | (v & 0x28)
            self.f = f
            if op != 7: self.r[7] = res
        elif op == 4:
            res = a & v; self.f = self.szp(res) | 0x10; self.r[7] = res
        elif op == 5:
            res = a ^ v; self.f = self.szp(res); self.r[7] = res
        else:
            res = a | v; self.f = self.szp(res); self.r[7] = res

    def inc8(self, v):
        res = (v + 1) & 255
        f = (self.f & 1) | (res & 0xA8) | (0x40 if res == 0 else 0) | (0x10 if (v & 15) == 15 else 0) | (4 if v == 0x7F else 0)
        self.f = f; return res

    def dec8(self, v):
        res = (v - 1) & 255
        f = (self.f & 1) | (res & 0xA8) | (0x40 if res == 0 else 0) | (0x10 if (v & 15) == 0 else 0) | (4 if v == 0x80 else 0) | 2
        self.f = f; return res

    def cc(self, n):
        f = self.f
        return (not f & 0x40, bool(f & 0x40), not f & 1, bool(f & 1), not f & 4, bool(f & 4), not f & 0x80, bool(f & 0x80))[n]

    def add16(self, a, b):
        t = a + b
        self.f = (self.f & 0xC4) | ((t >> 8) & 0x28) | (0x10 if (a & 0xFFF) + (b & 0xFFF) > 0xFFF else 0) | (1 if t > 0xFFFF else 0)
        return t & 0xFFFF

    def adc16(self, a, b, sub):
        c = self.f & 1
        if sub:
            t = a - b - c; res = t & 0xFFFF
            f = 2 | (0x10 if (a & 0xFFF) - (b & 0xFFF) - c < 0 else 0) | (1 if t < 0 else 0)
            if ((a ^ b) & (a ^ res)) & 0x8000: f |= 4
        else:
            t = a + b + c; res = t & 0xFFFF
            f = (0x10 if (a & 0xFFF) + (b & 0xFFF) + c > 0xFFF else 0) | (1 if t > 0xFFFF else 0)
            if (~(a ^ b) & (a ^ res)) & 0x8000: f |= 4
        f |= (res >> 8) & 0xA8
        if res == 0: f |= 0x40
        self.f = f; return res

    def rot(self, y, v):
        c = self.f & 1
        if y == 0: c = v >> 7; res = ((v << 1) | c) & 255
        elif y == 1: c = v & 1; res = (v >> 1) | (c << 7)
        elif y == 2: nc = v >> 7; res = ((v << 1) | c) & 255; c = nc
        elif y == 3: nc = v & 1; res = (v >> 1) | (c << 7); c = nc
        elif y == 4: c = v >> 7; res = (v << 1) & 255
        elif y == 5: c = v & 1; res = (v >> 1) | (v & 0x80)
        elif y == 6: c = v >> 7; res = ((v << 1) | 1) & 255
        else: c = v & 1; res = v >> 1
        self.f = self.szp(res) | c
        return res

    # ----- operandos r8 con prefijo
    def rget(self, n, pre, d):
        if n == 6:
            return self.rd((self.hl if pre is None else (pre + d)) & 0xFFFF)
        if pre is not None and n in (4, 5) and d is None:
            return (pre >> 8) if n == 4 else pre & 255
        return self.r[n]

    def rset(self, n, v, pre, d):
        v &= 255
        if n == 6:
            self.wr(self.hl if pre is None else pre + d, v)
        elif pre is not None and n in (4, 5) and d is None:
            if n == 4: self.setpre(pre, (pre & 255) | v << 8)
            else: self.setpre(pre, (pre & 0xFF00) | v)
        else:
            self.r[n] = v

    def setpre(self, old, new):
        if self.cur == 0xDD: self.ix = new
        else: self.iy = new

    # ----- ejecución de una instrucción
    def step(self):
        if self.halted:
            return
        if self.ei_delay:
            self.ei_delay = False; self.iff1 = self.iff2 = True
        op = self.fetch()
        self.rr = (self.rr + 1) & 127
        self.count += 1
        if op in (0xDD, 0xFD):
            self.cur = op
            pre = self.ix if op == 0xDD else self.iy
            self.exec_main(self.fetch(), pre)
        else:
            self.exec_main(op, None)

    def exec_main(self, op, pre):
        x, y, z = op >> 6, (op >> 3) & 7, op & 7
        r = self.r
        if x == 0:
            if z == 0:
                if y == 0: pass
                elif y == 1:
                    r[7], self.alt[7] = self.alt[7], r[7]; self.f, self.altf = self.altf, self.f
                elif y == 2:
                    d = self.fetch(); d = d - 256 if d > 127 else d
                    r[0] = (r[0] - 1) & 255
                    if r[0]: self.pc = (self.pc + d) & 0xFFFF
                else:
                    d = self.fetch(); d = d - 256 if d > 127 else d
                    if y == 3 or self.cc(y - 4): self.pc = (self.pc + d) & 0xFFFF
            elif z == 1:
                p = y >> 1
                if not y & 1:
                    v = self.fetch16()
                    if p == 2 and pre is not None: self.setpre(pre, v)
                    else: self.put(p, v)
                else:
                    hl = self.hl if pre is None else pre
                    other = hl if p == 2 else self.get(p)
                    res = self.add16(hl, other)
                    if pre is None: self.put(2, res)
                    else: self.setpre(pre, res)
            elif z == 2:
                if y == 0: self.wr(self.bc, r[7])
                elif y == 1: r[7] = self.rd(self.bc)
                elif y == 2: self.wr(self.de, r[7])
                elif y == 3: r[7] = self.rd(self.de)
                elif y == 4:
                    a = self.fetch16(); self.wr16(a, self.hl if pre is None else pre)
                elif y == 5:
                    a = self.fetch16(); v = self.rd16(a)
                    if pre is None: self.put(2, v)
                    else: self.setpre(pre, v)
                elif y == 6: self.wr(self.fetch16(), r[7])
                else: r[7] = self.rd(self.fetch16())
            elif z == 3:
                p = y >> 1
                d = 1 if not y & 1 else -1
                if p == 2 and pre is not None: self.setpre(pre, (pre + d) & 0xFFFF)
                else: self.put(p, self.get(p) + d)
            elif z in (4, 5, 6):
                d = None
                if y == 6 and pre is not None:
                    d = self.fetch(); d = d - 256 if d > 127 else d
                if z == 6:
                    n = self.fetch(); self.rset(y, n, pre, d)
                else:
                    v = self.rget(y, pre, d)
                    v = self.inc8(v) if z == 4 else self.dec8(v)
                    self.rset(y, v, pre, d)
            else:
                a = r[7]
                if y == 0: c = a >> 7; r[7] = ((a << 1) | c) & 255; self.f = (self.f & 0xC4) | (r[7] & 0x28) | c
                elif y == 1: c = a & 1; r[7] = (a >> 1) | (c << 7); self.f = (self.f & 0xC4) | (r[7] & 0x28) | c
                elif y == 2: c = a >> 7; r[7] = ((a << 1) | (self.f & 1)) & 255; self.f = (self.f & 0xC4) | (r[7] & 0x28) | c
                elif y == 3: c = a & 1; r[7] = (a >> 1) | ((self.f & 1) << 7); self.f = (self.f & 0xC4) | (r[7] & 0x28) | c
                elif y == 4:
                    f = self.f; adj = 0; c = f & 1
                    if (f & 0x10) or (a & 15) > 9: adj |= 6
                    if c or a > 0x99: adj |= 0x60; c = 1
                    if f & 2:
                        res = (a - adj) & 255; h = 0x10 if (f & 0x10) and (a & 15) < 6 else 0
                        if (a & 15) > 9 and not (f & 0x10): h = 0
                        h = 0x10 if ((a & 15) - (adj & 15)) < 0 else 0
                    else:
                        res = (a + adj) & 255; h = 0x10 if (a & 15) + (adj & 15) > 15 else 0
                    r[7] = res; self.f = self.szp(res) | (f & 2) | h | c
                elif y == 5: r[7] = a ^ 255; self.f = (self.f & 0xC5) | (r[7] & 0x28) | 0x12
                elif y == 6: self.f = (self.f & 0xC4) | (a & 0x28) | 1
                else: c = self.f & 1; self.f = (self.f & 0xC4) | (a & 0x28) | (0x10 if c else 0) | (0 if c else 1)
        elif x == 1:
            if z == 6 and y == 6:
                self.halted = True
                return
            d = None
            if (y == 6 or z == 6) and pre is not None:
                d = self.fetch(); d = d - 256 if d > 127 else d
            if y == 6 or z == 6:
                # con (IX+d) el otro operando es H/L real
                if y == 6: v = r[z] if z != 6 else 0; self.wr((pre + d) & 0xFFFF if pre is not None else self.hl, v)
                else: r[y] = self.rd((pre + d) & 0xFFFF if pre is not None else self.hl)
            else:
                self.rset(y, self.rget(z, pre, d), pre, d)
        elif x == 2:
            d = None
            if z == 6 and pre is not None:
                d = self.fetch(); d = d - 256 if d > 127 else d
            self.alu(y, self.rget(z, pre, d))
        else:
            if z == 0:
                if self.cc(y): self.pc = self.pop()
            elif z == 1:
                if not y & 1:
                    p = y >> 1
                    v = self.pop()
                    if p == 3: r[7] = v >> 8; self.f = v & 255
                    elif p == 2 and pre is not None: self.setpre(pre, v)
                    else: self.put(p, v)
                else:
                    if y == 1: self.pc = self.pop()
                    elif y == 3:
                        for i in range(7): r[i], self.alt[i] = self.alt[i], r[i]
                    elif y == 5: self.pc = self.hl if pre is None else pre
                    elif y == 7: self.sp = self.hl if pre is None else pre
            elif z == 2:
                a = self.fetch16()
                if self.cc(y): self.pc = a
            elif z == 3:
                if y == 0: self.pc = self.fetch16()
                elif y == 1: self.exec_cb(pre)
                elif y == 2: self.bus.out(self.fetch(), r[7])
                elif y == 3: r[7] = self.bus.inp(self.fetch() | r[7] << 8)
                elif y == 4:
                    v = self.rd16(self.sp)
                    if pre is None: self.wr16(self.sp, self.hl); self.put(2, v)
                    else: self.wr16(self.sp, pre); self.setpre(pre, v)
                elif y == 5:
                    d, h = self.de, self.hl
                    self.put(1, h); self.put(2, d)
                elif y == 6: self.iff1 = self.iff2 = False
                else: self.ei_delay = True
            elif z == 4:
                a = self.fetch16()
                if self.cc(y): self.push(self.pc); self.pc = a
            elif z == 5:
                if not y & 1:
                    p = y >> 1
                    if p == 3: v = r[7] << 8 | self.f
                    elif p == 2 and pre is not None: v = pre
                    else: v = self.get(p)
                    self.push(v)
                elif y == 1:
                    a = self.fetch16(); self.push(self.pc); self.pc = a
                elif y == 3:
                    self.cur = 0xDD; self.exec_main(self.fetch(), self.ix)
                elif y == 5:
                    self.exec_ed()
                else:
                    self.cur = 0xFD; self.exec_main(self.fetch(), self.iy)
            elif z == 6:
                self.alu(y, self.fetch())
            else:
                self.push(self.pc); self.pc = y * 8

    def exec_cb(self, pre):
        d = None
        if pre is not None:
            d = self.fetch(); d = d - 256 if d > 127 else d
        op = self.fetch()
        x, y, z = op >> 6, (op >> 3) & 7, op & 7
        if pre is not None:
            addr = (pre + d) & 0xFFFF
            v = self.rd(addr)
        elif z == 6:
            addr = self.hl; v = self.rd(addr)
        else:
            addr = None; v = self.r[z]
        if x == 0:
            res = self.rot(y, v)
        elif x == 1:
            f = (self.f & 1) | 0x10 | (v & 0x28)
            if not v & (1 << y): f |= 0x44
            if y == 7 and v & 0x80: f |= 0x80
            self.f = f
            return
        elif x == 2: res = v & ~(1 << y)
        else: res = v | (1 << y)
        if addr is not None:
            self.wr(addr, res)
            if pre is not None and z != 6: self.r[z] = res
        else:
            self.r[z] = res

    def exec_ed(self):
        op = self.fetch()
        x, y, z = op >> 6, (op >> 3) & 7, op & 7
        r = self.r
        if x == 1:
            if z == 0:
                v = self.bus.inp(self.bc)
                self.f = (self.f & 1) | self.szp(v)
                if y != 6: r[y] = v
            elif z == 1:
                self.bus.out(self.bc, r[y] if y != 6 else 0)
            elif z == 2:
                p = y >> 1
                self.put(2, self.adc16(self.hl, self.get(p), not y & 1))
            elif z == 3:
                a = self.fetch16(); p = y >> 1
                if not y & 1: self.wr16(a, self.get(p))
                else: self.put(p, self.rd16(a))
            elif z == 4:
                a = r[7]; res = (-a) & 255
                self.f = (res & 0xA8) | (0x40 if res == 0 else 0) | 2 | (0x10 if a & 15 else 0) | (4 if a == 0x80 else 0) | (1 if a else 0)
                r[7] = res
            elif z == 5:
                self.pc = self.pop(); self.iff1 = self.iff2
            elif z == 6:
                self.im = (0, 0, 1, 2, 0, 0, 1, 2)[y]
            else:
                if y == 0: self.i = r[7]
                elif y == 2:
                    r[7] = self.i; self.f = (self.f & 1) | self.szp(r[7]) & 0xE8 | (4 if self.iff2 else 0)
                elif y == 1: pass
                elif y == 3:
                    r[7] = self.rr; self.f = (self.f & 1) | self.szp(r[7]) & 0xE8 | (4 if self.iff2 else 0)
                elif y == 4:
                    hl = self.rd(self.hl); a = r[7]
                    self.wr(self.hl, (a & 15) << 4 | hl >> 4); r[7] = (a & 0xF0) | (hl & 15)
                    self.f = (self.f & 1) | self.szp(r[7])
                elif y == 5:
                    hl = self.rd(self.hl); a = r[7]
                    self.wr(self.hl, (hl << 4 & 0xF0) | (a & 15)); r[7] = (a & 0xF0) | (hl >> 4)
                    self.f = (self.f & 1) | self.szp(r[7])
        elif x == 2 and y >= 4 and z < 4:
            self.block(y, z)

    def block(self, y, z):
        r = self.r
        inc = 1 if y in (4, 6) else -1
        rep = y >= 6
        while True:
            if z == 0:      # LDI/LDD
                self.wr(self.de, self.rd(self.hl))
                self.put(2, self.hl + inc); self.put(1, self.de + inc)
                bc = (self.bc - 1) & 0xFFFF; self.put(0, bc)
                self.f = (self.f & 0xC1) | (4 if bc else 0)
                if rep and bc: continue
            elif z == 1:    # CPI/CPD
                v = self.rd(self.hl); a = r[7]; res = (a - v) & 255
                self.put(2, self.hl + inc)
                bc = (self.bc - 1) & 0xFFFF; self.put(0, bc)
                self.f = (self.f & 1) | (res & 0x80) | (0x40 if res == 0 else 0) | 2 | (0x10 if (a & 15) < (v & 15) else 0) | (4 if bc else 0)
                if rep and bc and res != 0: continue
            elif z == 2:    # INI/IND
                self.wr(self.hl, self.bus.inp(self.bc))
                self.put(2, self.hl + inc); r[0] = (r[0] - 1) & 255
                self.f = (self.f & 1) | 2 | (0x40 if r[0] == 0 else 0)
                if rep and r[0]: continue
            else:           # OUTI/OUTD
                v = self.rd(self.hl)
                r[0] = (r[0] - 1) & 255
                self.bus.out(self.bc, v)
                self.put(2, self.hl + inc)
                self.f = (self.f & 1) | 2 | (0x40 if r[0] == 0 else 0)
                if rep and r[0]: continue
            break

    def interrupt(self):
        if not self.iff1: return False
        self.halted = False
        self.iff1 = self.iff2 = False
        if self.halted: pass
        # el PC puede apuntar al HALT
        self.push(self.pc); self.pc = 0x38
        return True
