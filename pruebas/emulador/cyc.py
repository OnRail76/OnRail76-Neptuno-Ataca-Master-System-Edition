"""Estimación de T-estados por instrucción (aprox. ±10 %)."""
def cost(op, nxt, pc0, pc1, sp0, sp1, bc_b):
    pre = 0
    if op in (0xDD, 0xFD):
        op, pre = nxt, 4
        if op in (0xCB,): return 23
    x, y, z = op >> 6, (op >> 3) & 7, op & 7
    idx = pre and op in (0x34,0x35,0x36,0x46,0x4E,0x56,0x5E,0x66,0x6E,0x7E,0x70,0x71,0x72,0x73,0x74,0x75,0x77,0x86,0x8E,0x96,0x9E,0xA6,0xAE,0xB6,0xBE)
    if pre:
        if op in (0x34,0x35): return 23
        if op == 0x36: return 19
        if idx: return 19
        if op == 0x21: return 14
        if op in (0x2A,0x22): return 20
        if op == 0xE5: return 15
        if op == 0xE1: return 14
        if op == 0xE9: return 8
        if op in (0x09,0x19,0x29,0x39): return 15
        if op in (0x23,0x2B): return 10
        return 8
    if op == 0xED:
        sub = nxt
        if sub in (0xB0,0xB8,0xB1,0xB9,0xB2,0xBA,0xB3,0xBB): return 21 if pc1 == pc0 else 16
        if sub in (0xA0,0xA8,0xA1,0xA9,0xA2,0xAA,0xA3,0xAB): return 16
        if sub & 0xC7 == 0x43: return 20
        if sub & 0xC7 in (0x42, 0x4A): return 15
        return 8
    if op == 0xCB: return 12 if nxt & 7 == 6 else 8
    if x == 1: return 7 if (y == 6 or z == 6) else 4
    if x == 2: return 7 if z == 6 else 4
    if x == 0:
        if z == 0:
            if y == 0 or y == 1: return 4
            if y == 2: return 13 if pc1 != pc0 + 2 else 8
            return 12 if y == 3 or pc1 != pc0 + 2 else 7
        if z == 1: return 10 if not y & 1 else 11
        if z == 2: return {0:7,1:7,2:7,3:7,4:16,5:16,6:13,7:13}[y]
        if z == 3: return 6
        if z == 4 or z == 5: return 11 if y == 6 else 4
        if z == 6: return 10 if y == 6 else 7
        return 4
    # x == 3
    if z == 0: return 11 if sp1 != sp0 else 5
    if z == 1: return 10 if not y & 1 else (4 if y in (3,) else 4 if y == 3 else 10 if y == 1 else 4)
    if z == 2: return 10
    if z == 3: return {0:10,1:4,2:11,3:11,4:19,5:4,6:4,7:4}[y]
    if z == 4: return 17 if sp1 != sp0 else 10
    if z == 5: return 11 if not y & 1 else 17
    if z == 6: return 7
    return 11
