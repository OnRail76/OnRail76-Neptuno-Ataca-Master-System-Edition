#!/usr/bin/env python3
"""Ensamblador Z80 mínimo, compatible con el subconjunto de SjASMPlus usado en NEPTUNO.
Directivas: INCLUDE INCBIN ORG DEFS/DS DB/DEFB DW/DEFW EQU ALIGN ASSERT DEVICE SAVEBIN.
Uso: z80asm.py main.asm [--sym fichero.sym]   (SAVEBIN escribe el binario)"""
import re, sys, os

R8 = {'b': 0, 'c': 1, 'd': 2, 'e': 3, 'h': 4, 'l': 5, 'a': 7}
RP = {'bc': 0, 'de': 1, 'hl': 2, 'sp': 3}
RPAF = {'bc': 0, 'de': 1, 'hl': 2, 'af': 3}
CC = {'nz': 0, 'z': 1, 'nc': 2, 'c': 3, 'po': 4, 'pe': 5, 'p': 6, 'm': 7}
ALU = {'add': 0, 'adc': 1, 'sub': 2, 'sbc': 3, 'and': 4, 'xor': 5, 'or': 6, 'cp': 7}
ROT = {'rlc': 0, 'rrc': 1, 'rl': 2, 'rr': 3, 'sla': 4, 'sra': 5, 'sll': 6, 'srl': 7}
SIMPLE = {'nop': [0], 'halt': [0x76], 'di': [0xF3], 'ei': [0xFB], 'daa': [0x27], 'cpl': [0x2F],
          'neg': [0xED, 0x44], 'ccf': [0x3F], 'scf': [0x37], 'rlca': [7], 'rrca': [0xF], 'rla': [0x17],
          'rra': [0x1F], 'exx': [0xD9], 'ldi': [0xED, 0xA0], 'ldir': [0xED, 0xB0], 'ldd': [0xED, 0xA8],
          'lddr': [0xED, 0xB8], 'cpi': [0xED, 0xA1], 'cpir': [0xED, 0xB1], 'otir': [0xED, 0xB3],
          'outi': [0xED, 0xA3], 'inir': [0xED, 0xB2], 'reti': [0xED, 0x4D], 'retn': [0xED, 0x45],
          'rrd': [0xED, 0x67], 'rld': [0xED, 0x6F]}

class Err(Exception):
    pass

class Asm:
    def __init__(self):
        self.sym = {}; self.mem = bytearray(0x10000); self.pc = 0
        self.pass_no = 1; self.saves = []; self.base = '.'

    # ---------- expresiones ----------
    def ev(self, s, ctx=None):
        s = s.strip()
        toks = re.findall(r"\$[0-9a-fA-F]+|0x[0-9a-fA-F]+|%[01]+|\d+|[A-Za-z_.@][\w.@]*|\$|<<|>>|[-+*/()&|^~%]", s)
        if ''.join(toks).replace(' ', '') != re.sub(r'\s+', '', s):
            raise Err('expresión no válida: ' + s)
        py = []
        for t in toks:
            if t == '$': py.append(str(self.pc))
            elif t[0] == '$' and len(t) > 1: py.append(str(int(t[1:], 16)))
            elif t.startswith('0x'): py.append(str(int(t, 16)))
            elif t[0] == '%' and len(t) > 1 and t[1] in '01': py.append(str(int(t[1:], 2)))
            elif t[0].isdigit(): py.append(str(int(t)))
            elif t[0].isalpha() or t[0] in '_.@':
                if t in self.sym: py.append(str(self.sym[t]))
                elif self.pass_no == 1: py.append('0')
                else: raise Err('símbolo no definido: ' + t)
            elif t == '/': py.append('//')
            else: py.append(t)
        try:
            return int(eval(' '.join(py), {'__builtins__': {}}, {}))
        except Err: raise
        except Exception as e:
            raise Err('expresión %r: %s' % (s, e))

    # ---------- operandos ----------
    def classify(self, o):
        o0 = o.strip(); l = o0.lower()
        if l in R8: return ('r8', R8[l])
        if l in RPAF or l in ('ix', 'iy', 'sp'): return ('rp', l)
        if l in ('af\'',): return ('af2', 0)
        if l == '(hl)': return ('(hl)', 0)
        if l in ('(bc)', '(de)', '(sp)', '(c)'): return (l, 0)
        m = re.fullmatch(r'\((ix|iy)\s*([+-].*)?\)', l)
        if m: return ('idx', (m.group(1), self.ev(m.group(2)) if m.group(2) else 0))
        if l in ('i', 'r'): return (l, 0)
        if l in CC: return ('cc', CC[l])
        if o0.startswith('(') and o0.endswith(')') and self.balanced(o0[1:-1]):
            return ('mem', o0[1:-1])
        return ('imm', o0)

    @staticmethod
    def balanced(s):
        d = 0
        for ch in s:
            if ch == '(': d += 1
            elif ch == ')':
                d -= 1
                if d < 0: return False
        return d == 0

    def split_ops(self, s):
        out = []; cur = ''; d = 0; q = None
        for ch in s:
            if q:
                cur += ch
                if ch == q: q = None
                continue
            if ch in '"\'' and not (ch == "'" and cur.strip().lower() == 'af'): q = ch; cur += ch; continue
            if ch == '(': d += 1
            if ch == ')': d -= 1
            if ch == ',' and d == 0: out.append(cur); cur = ''
            else: cur += ch
        if cur.strip() or out: out.append(cur)
        return [x.strip() for x in out]

    def b(self, v):
        if self.pass_no == 2 and not -128 <= v <= 255: raise Err('byte fuera de rango: %d' % v)
        return v & 255
    def w(self, v):
        v &= 0xFFFF; return [v & 255, v >> 8]

    # ---------- instrucciones ----------
    def encode(self, mn, ops):
        mn = mn.lower()
        if mn in SIMPLE and not ops: return list(SIMPLE[mn])
        if mn == 'im': return [0xED, {0: 0x46, 1: 0x56, 2: 0x5E}[self.ev(ops[0])]]
        if mn == 'rst': return [0xC7 | self.ev(ops[0])]
        co = [self.classify(o) for o in ops]
        K = [c[0] for c in co]
        def pref(x):  # prefijo ix/iy
            return 0xDD if x == 'ix' else 0xFD
        if mn == 'ld': return self.enc_ld(co, ops)
        if mn in ALU:
            if len(co) == 2:
                if mn in ('add', 'adc', 'sbc') and K[0] == 'rp' and co[0][1] in ('hl', 'ix', 'iy'):
                    h = co[0][1]; rr = co[1][1]
                    if h in ('ix', 'iy') and rr == h: rr = 'hl'
                    if mn == 'add': return ([pref(h)] if h != 'hl' else []) + [0x09 | RP[rr] << 4]
                    return [0xED, (0x4A if mn == 'adc' else 0x42) | RP[rr] << 4]
                assert co[0] == ('r8', 7), 'ALU'
                co = co[1:]; ops = ops[1:]
            c = co[0]; base = ALU[mn] << 3
            if c[0] == 'r8': return [0x80 | base | c[1]]
            if c[0] == '(hl)': return [0x86 | base]
            if c[0] == 'idx': return [pref(c[1][0]), 0x86 | base, self.b(c[1][1])]
            return [0xC6 | base, self.b(self.ev(ops[0]))]
        if mn in ('inc', 'dec'):
            c = co[0]; d = 1 if mn == 'dec' else 0
            if c[0] == 'r8': return [0x04 | c[1] << 3 | d]
            if c[0] == '(hl)': return [0x34 | d]
            if c[0] == 'idx': return [pref(c[1][0]), 0x34 | d, self.b(c[1][1])]
            if c[0] == 'rp':
                if c[1] in ('ix', 'iy'): return [pref(c[1]), 0x23 | d << 3]
                return [0x03 | RP[c[1]] << 4 | d << 3]
        if mn in ('jp', 'call', 'jr'):
            if mn == 'jp' and len(co) == 1 and (K[0] == '(hl)' or (K[0] == 'mem' and ops[0].lower() in ('(ix)', '(iy)'))):
                return [0xE9]
            if mn == 'jp' and ops[0].lower() == '(hl)': return [0xE9]
            cc = None
            if len(co) == 2:
                cc = CC[ops[0].lower()]; tgt = ops[1]
            else: tgt = ops[0]
            if mn == 'jp': return [0xC3 if cc is None else 0xC2 | cc << 3] + self.w(self.ev(tgt))
            if mn == 'call': return [0xCD if cc is None else 0xC4 | cc << 3] + self.w(self.ev(tgt))
            off = self.ev(tgt) - (self.pc + 2)
            if self.pass_no == 2 and not -128 <= off <= 127: raise Err('salto relativo fuera de rango: %d' % off)
            return [0x18 if cc is None else 0x20 | cc << 3, off & 255]
        if mn == 'djnz':
            off = self.ev(ops[0]) - (self.pc + 2)
            if self.pass_no == 2 and not -128 <= off <= 127: raise Err('djnz fuera de rango')
            return [0x10, off & 255]
        if mn == 'ret':
            if not ops: return [0xC9]
            return [0xC0 | CC[ops[0].lower()] << 3]
        if mn in ('push', 'pop'):
            r = co[0][1]; op = 0xC5 if mn == 'push' else 0xC1
            if r in ('ix', 'iy'): return [pref(r), op | 2 << 4]
            return [op | RPAF[r] << 4]
        if mn == 'ex':
            a, c = ops[0].lower(), ops[1].lower()
            if (a, c) == ('de', 'hl'): return [0xEB]
            if a == 'af': return [0x08]
            if a == '(sp)' and c == 'hl': return [0xE3]
            if a == '(sp)' and c in ('ix', 'iy'): return [pref(c), 0xE3]
        if mn == 'in':
            if K[1] == '(c)': return [0xED, 0x40 | co[0][1] << 3]
            return [0xDB, self.b(self.ev(co[1][1]))]
        if mn == 'out':
            if K[0] == '(c)': return [0xED, 0x41 | co[1][1] << 3]
            return [0xD3, self.b(self.ev(co[0][1]))]
        if mn in ('bit', 'res', 'set'):
            n = self.ev(ops[0]); c = co[1]; base = {'bit': 0x40, 'res': 0x80, 'set': 0xC0}[mn] | n << 3
            if c[0] == 'r8': return [0xCB, base | c[1]]
            if c[0] == '(hl)': return [0xCB, base | 6]
            if c[0] == 'idx': return [pref(c[1][0]), 0xCB, self.b(c[1][1]), base | 6]
        if mn in ROT:
            c = co[0]; base = ROT[mn] << 3
            if c[0] == 'r8': return [0xCB, base | c[1]]
            if c[0] == '(hl)': return [0xCB, base | 6]
            if c[0] == 'idx': return [pref(c[1][0]), 0xCB, self.b(c[1][1]), base | 6]
        raise Err('instrucción no soportada: %s %s' % (mn, ','.join(ops)))

    def enc_ld(self, co, ops):
        d, s = co; K = (d[0], s[0])
        def pref(x): return 0xDD if x == 'ix' else 0xFD
        if d[0] == 'r8' and s[0] == 'r8': return [0x40 | d[1] << 3 | s[1]]
        if d[0] == 'r8' and s[0] == '(hl)': return [0x46 | d[1] << 3]
        if d[0] == '(hl)' and s[0] == 'r8': return [0x70 | s[1]]
        if d[0] == 'idx' and s[0] == 'r8': return [pref(d[1][0]), 0x70 | s[1], self.b(d[1][1])]
        if d[0] == 'r8' and s[0] == 'idx': return [pref(s[1][0]), 0x46 | d[1] << 3, self.b(s[1][1])]
        if d[0] == 'idx' and s[0] == 'imm': return [pref(d[1][0]), 0x36, self.b(d[1][1]), self.b(self.ev(s[1]))]
        if d[0] == '(hl)' and s[0] == 'imm': return [0x36, self.b(self.ev(s[1]))]
        if d[0] == 'r8' and s[0] == 'imm': return [0x06 | d[1] << 3, self.b(self.ev(s[1]))]
        if d == ('r8', 7):
            if s[0] == '(bc)': return [0x0A]
            if s[0] == '(de)': return [0x1A]
            if s[0] == 'mem': return [0x3A] + self.w(self.ev(s[1]))
            if s[0] == 'i': return [0xED, 0x57]
            if s[0] == 'r': return [0xED, 0x5F]
        if s == ('r8', 7):
            if d[0] == '(bc)': return [0x02]
            if d[0] == '(de)': return [0x12]
            if d[0] == 'mem': return [0x32] + self.w(self.ev(d[1]))
        if d[0] == 'i' and s == ('r8', 7): return [0xED, 0x47]
        if d[0] == 'r' and s == ('r8', 7): return [0xED, 0x4F]
        if d[0] == 'rp':
            r = d[1]
            if s[0] == 'imm':
                if r in ('ix', 'iy'): return [pref(r), 0x21] + self.w(self.ev(s[1]))
                return [0x01 | RP[r] << 4] + self.w(self.ev(s[1]))
            if s[0] == 'mem':
                v = self.ev(s[1])
                if r == 'hl': return [0x2A] + self.w(v)
                if r in ('ix', 'iy'): return [pref(r), 0x2A] + self.w(v)
                return [0xED, 0x4B | RP[r] << 4] + self.w(v)
            if r == 'sp' and s[0] == 'rp' and s[1] == 'hl': return [0xF9]
        if d[0] == 'mem' and s[0] == 'rp':
            v = self.ev(d[1]); r = s[1]
            if r == 'hl': return [0x22] + self.w(v)
            if r in ('ix', 'iy'): return [pref(r), 0x22] + self.w(v)
            return [0xED, 0x43 | RP[r] << 4] + self.w(v)
        raise Err('ld no soportado: %s' % ','.join(ops))

    # ---------- ficheros ----------
    def strlit(self, s):
        out = []; i = 0
        for part in self.split_ops(s):
            part = part.strip()
            if part[:1] in '"\'' and part[-1:] == part[:1] and len(part) >= 2:
                out += list(part[1:-1].encode('latin-1'))
            else: out.append(self.b(self.ev(part)))
        return out

    def emit(self, data):
        if self.pass_no == 2:
            for i, x in enumerate(data): self.mem[(self.pc + i) & 0xFFFF] = x
        self.pc += len(data)

    def run(self, path):
        lines = self.load(path)
        for self.pass_no in (1, 2):
            self.pc = 0; self.saves = []
            for (f, n, text) in lines:
                try: self.line(text, f)
                except Err as e: raise SystemExit('%s:%d: %s\n    %s' % (f, n, e, text.strip()))

    def load(self, path):
        out = []
        base = os.path.dirname(os.path.abspath(path))
        for n, text in enumerate(open(path, encoding='utf-8').read().split('\n'), 1):
            m = re.match(r'^\s*INCLUDE\s+"([^"]+)"', text, re.I)
            if m:
                inc = os.path.normpath(os.path.join(base, m.group(1)))
                out += self.load(inc)
            else: out.append((path, n, text))
        self.cwd = base
        return out

    def strip_comment(self, t):
        q = None
        for i, ch in enumerate(t):
            if q:
                if ch == q: q = None
            elif ch in '"': q = ch
            elif ch == ';': return t[:i]
        return t

    def line(self, text, f):
        base = os.path.dirname(os.path.abspath(f))
        t = self.strip_comment(text).rstrip()
        if not t.strip(): return
        label = None
        m = re.match(r'^([A-Za-z_.@][\w.@]*):?(?:\s+(.*))?$', t) if not t[0].isspace() else None
        if m:
            label = m.group(1); t = m.group(2) or ''
            # "label equ valor" sin dos puntos
        t = t.strip()
        mm = re.match(r'^(\w+)\s*(.*)$', t)
        mn = mm.group(1) if mm else ''; rest = mm.group(2).strip() if mm else ''
        up = mn.upper()
        if up == 'EQU':
            self.sym[label] = self.ev(rest); return
        if label:
            if self.pass_no == 1 and label in self.sym and label not in ('',) : raise Err('etiqueta duplicada: ' + label)
            self.sym[label] = self.pc
        if not mn: return
        if up == 'DEVICE': return
        if up == 'ORG': self.pc = self.ev(rest); return
        if up in ('DEFS', 'DS'):
            a = self.split_ops(rest); n = self.ev(a[0]); v = self.b(self.ev(a[1])) if len(a) > 1 else 0
            self.emit([v] * n); return
        if up in ('DB', 'DEFB', 'BYTE'): self.emit(self.strlit(rest)); return
        if up in ('DW', 'DEFW', 'WORD'):
            d = []
            for p in self.split_ops(rest): d += self.w(self.ev(p))
            self.emit(d); return
        if up == 'ALIGN':
            a = self.ev(rest); self.emit([0] * ((-self.pc) % a)); return
        if up == 'ASSERT':
            if self.pass_no == 2 and not self.ev(re.sub(r'<=', '<=', rest).replace('<=', '<=') ) if False else False: pass
            expr = rest; m2 = re.match(r'^(.*?)(<=|>=|==|<|>)(.*)$', expr)
            if m2 and self.pass_no == 2:
                a, op, b2 = self.ev(m2.group(1)), m2.group(2), self.ev(m2.group(3))
                ok = {'<=': a <= b2, '>=': a >= b2, '==': a == b2, '<': a < b2, '>': a > b2}[op]
                if not ok: raise Err('ASSERT falló: %s (%d %s %d)' % (expr, a, op, b2))
            return
        if up == 'INCBIN':
            p = re.match(r'"([^"]+)"', rest).group(1)
            self.emit(list(open(os.path.join(base, p), 'rb').read())); return
        if up == 'SAVEBIN':
            a = self.split_ops(rest); p = a[0].strip('"')
            if self.pass_no == 2:
                st, ln = self.ev(a[1]), self.ev(a[2])
                self.saves.append((os.path.join(base, p), st, bytes(self.mem[st:st + ln])))
            return
        self.emit(self.encode(mn, self.split_ops(rest)))

def main():
    if len(sys.argv) < 2: raise SystemExit(__doc__)
    a = Asm(); a.run(sys.argv[1])
    for (p, s, data) in a.saves:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'wb').write(data); print('escrito', p, len(data), 'bytes')
    if '--sym' in sys.argv:
        sp = sys.argv[sys.argv.index('--sym') + 1]
        with open(sp, 'w') as fh:
            for k, v in sorted(a.sym.items()):
                fh.write('%s: EQU 0x%08X\n' % (k, v))

if __name__ == '__main__':
    main()
