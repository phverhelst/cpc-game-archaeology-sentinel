"""A small NMOS 6502 core (official opcodes, decimal mode included), written for this study to run the BBC
version's routines next to their CPC translations. No cycle counts; flags as the NMOS 6502 sets them.

    cpu = CPU(memory)        # memory: a list of 65 536 ints, shared with the caller
    cpu.call(addr)           # runs a routine until its final RTS returns, returns the number of steps
"""
C, Z, I, D, B, U, V, N = 1, 2, 4, 8, 16, 32, 64, 128


class CPU:
    def __init__(self, mem):
        self.m = mem
        self.a = self.x = self.y = 0
        self.sp = 0xFF
        self.p = U | I
        self.pc = 0
        self.hooks = {}                  # address -> function(cpu): replaces a JSR target (an OS call, ...)
        self.trace = None

    # ------------------------------------------------------------ helpers
    def rd(self, a): return self.m[a & 0xFFFF]
    def wr(self, a, v): self.m[a & 0xFFFF] = v & 0xFF
    def rw(self, a): return self.rd(a) | self.rd(a + 1) << 8
    def rwz(self, a): return self.rd(a & 0xFF) | self.rd((a + 1) & 0xFF) << 8
    def push(self, v): self.wr(0x100 + self.sp, v); self.sp = (self.sp - 1) & 0xFF
    def pull(self): self.sp = (self.sp + 1) & 0xFF; return self.rd(0x100 + self.sp)
    def nz(self, v):
        v &= 0xFF
        self.p = (self.p & ~(N | Z)) | (v & N) | (0 if v else Z)
        return v
    def flag(self, f, on): self.p = (self.p | f) if on else (self.p & ~f)

    def fetch(self):
        v = self.rd(self.pc); self.pc = (self.pc + 1) & 0xFFFF; return v

    def fetchw(self):
        v = self.rw(self.pc); self.pc = (self.pc + 2) & 0xFFFF; return v

    # addressing modes: return an address
    def ea(self, mode):
        if mode == 'zp': return self.fetch()
        if mode == 'zpx': return (self.fetch() + self.x) & 0xFF
        if mode == 'zpy': return (self.fetch() + self.y) & 0xFF
        if mode == 'abs': return self.fetchw()
        if mode == 'absx': return (self.fetchw() + self.x) & 0xFFFF
        if mode == 'absy': return (self.fetchw() + self.y) & 0xFFFF
        if mode == 'indx': return self.rwz(self.fetch() + self.x)
        if mode == 'indy': return (self.rwz(self.fetch()) + self.y) & 0xFFFF
        raise ValueError(mode)

    def operand(self, mode):
        if mode == 'imm': return self.fetch()
        return self.rd(self.ea(mode))

    # arithmetic
    def adc(self, v):
        a, c = self.a, self.p & C
        if self.p & D:
            lo = (a & 15) + (v & 15) + c
            hi = (a >> 4) + (v >> 4)
            if lo > 9: lo += 6; hi += 1
            z = ((a + v + c) & 0xFF) == 0
            n = (hi << 4) & 0x80
            vv = ((a ^ v) & 0x80) == 0 and ((a ^ (hi << 4)) & 0x80) != 0
            if hi > 9: hi += 6
            r = ((hi << 4) | (lo & 15)) & 0xFF
            self.flag(C, hi > 15); self.flag(Z, z); self.flag(N, n); self.flag(V, vv)
            self.a = r
            return
        r = a + v + c
        self.flag(C, r > 0xFF)
        self.flag(V, (~(a ^ v) & (a ^ r) & 0x80) != 0)
        self.a = self.nz(r)

    def sbc(self, v):
        a, c = self.a, self.p & C
        r = a - v - (1 - c)
        self.flag(V, ((a ^ v) & (a ^ r) & 0x80) != 0)
        if self.p & D:
            lo = (a & 15) - (v & 15) - (1 - c)
            hi = (a >> 4) - (v >> 4)
            if lo < 0: lo -= 6; hi -= 1
            if hi < 0: hi -= 6
            self.flag(C, r >= 0)
            self.nz(r)
            self.a = ((hi << 4) | (lo & 15)) & 0xFF
            return
        self.flag(C, r >= 0)
        self.a = self.nz(r)

    def cmp(self, reg, v):
        r = reg - v
        self.flag(C, r >= 0)
        self.nz(r)

    def shift(self, op, v):
        if op == 'ASL': self.flag(C, v & 0x80); v = v << 1
        elif op == 'LSR': self.flag(C, v & 1); v = v >> 1
        elif op == 'ROL': c = self.p & C; self.flag(C, v & 0x80); v = (v << 1) | c
        elif op == 'ROR': c = self.p & C; self.flag(C, v & 1); v = (v >> 1) | (c << 7)
        return self.nz(v)

    # ------------------------------------------------------------ one instruction
    def step(self):
        pc = self.pc
        if self.trace: self.trace(self, pc)
        op = self.fetch()
        name, mode = OPS[op]
        if name is None:
            raise ValueError('illegal opcode &%02X at &%04X' % (op, pc))
        if name in ('LDA', 'LDX', 'LDY'):
            v = self.nz(self.operand(mode))
            if name == 'LDA': self.a = v
            elif name == 'LDX': self.x = v
            else: self.y = v
        elif name in ('STA', 'STX', 'STY'):
            self.wr(self.ea(mode), {'STA': self.a, 'STX': self.x, 'STY': self.y}[name])
        elif name == 'ADC': self.adc(self.operand(mode))
        elif name == 'SBC': self.sbc(self.operand(mode))
        elif name == 'AND': self.a = self.nz(self.a & self.operand(mode))
        elif name == 'ORA': self.a = self.nz(self.a | self.operand(mode))
        elif name == 'EOR': self.a = self.nz(self.a ^ self.operand(mode))
        elif name == 'CMP': self.cmp(self.a, self.operand(mode))
        elif name == 'CPX': self.cmp(self.x, self.operand(mode))
        elif name == 'CPY': self.cmp(self.y, self.operand(mode))
        elif name == 'BIT':
            v = self.operand(mode)
            self.flag(Z, (self.a & v) == 0); self.flag(N, v & 0x80); self.flag(V, v & 0x40)
        elif name in ('ASL', 'LSR', 'ROL', 'ROR'):
            if mode == 'acc':
                self.a = self.shift(name, self.a)
            else:
                a = self.ea(mode); self.wr(a, self.shift(name, self.rd(a)))
        elif name in ('INC', 'DEC'):
            a = self.ea(mode); self.wr(a, self.nz(self.rd(a) + (1 if name == 'INC' else -1)))
        elif name == 'INX': self.x = self.nz(self.x + 1)
        elif name == 'INY': self.y = self.nz(self.y + 1)
        elif name == 'DEX': self.x = self.nz(self.x - 1)
        elif name == 'DEY': self.y = self.nz(self.y - 1)
        elif name == 'TAX': self.x = self.nz(self.a)
        elif name == 'TAY': self.y = self.nz(self.a)
        elif name == 'TXA': self.a = self.nz(self.x)
        elif name == 'TYA': self.a = self.nz(self.y)
        elif name == 'TSX': self.x = self.nz(self.sp)
        elif name == 'TXS': self.sp = self.x
        elif name == 'PHA': self.push(self.a)
        elif name == 'PLA': self.a = self.nz(self.pull())
        elif name == 'PHP': self.push(self.p | B | U)
        elif name == 'PLP': self.p = (self.pull() & ~B) | U
        elif name in BRANCH:
            off = self.fetch()
            f, want = BRANCH[name]
            if bool(self.p & f) == want:
                self.pc = (self.pc + (off - 256 if off & 0x80 else off)) & 0xFFFF
        elif name == 'JMP':
            if mode == 'abs': self.pc = self.fetchw()
            else:
                a = self.fetchw()
                self.pc = self.rd(a) | self.rd((a & 0xFF00) | ((a + 1) & 0xFF)) << 8   # the NMOS page bug
        elif name == 'JSR':
            t = self.fetchw()
            if t in self.hooks:
                self.hooks[t](self)
            else:
                r = (self.pc - 1) & 0xFFFF
                self.push(r >> 8); self.push(r & 0xFF)
                self.pc = t
        elif name == 'RTS':
            lo = self.pull(); hi = self.pull()
            self.pc = ((hi << 8 | lo) + 1) & 0xFFFF
        elif name == 'RTI':
            self.p = (self.pull() & ~B) | U
            lo = self.pull(); hi = self.pull(); self.pc = hi << 8 | lo
        elif name == 'CLC': self.p &= ~C
        elif name == 'SEC': self.p |= C
        elif name == 'CLI': self.p &= ~I
        elif name == 'SEI': self.p |= I
        elif name == 'CLD': self.p &= ~D
        elif name == 'SED': self.p |= D
        elif name == 'CLV': self.p &= ~V
        elif name == 'NOP': pass
        elif name == 'BRK':
            raise ValueError('BRK at &%04X' % pc)
        else:
            raise ValueError(name)

    def call(self, addr, limit=10_000_000):
        """JSR addr from a sentinel; runs until the routine returns. Returns the steps taken."""
        self.push(0xFF); self.push(0xFE)        # return to &FFFF
        self.pc = addr
        n = 0
        while self.pc != 0xFFFF:
            self.step(); n += 1
            if n > limit:
                raise TimeoutError('no return from &%04X after %d steps' % (addr, n))
        return n


BRANCH = {'BPL': (N, False), 'BMI': (N, True), 'BVC': (V, False), 'BVS': (V, True),
          'BCC': (C, False), 'BCS': (C, True), 'BNE': (Z, False), 'BEQ': (Z, True)}

OPS = [(None, None)] * 256
def _op(code, name, mode): OPS[code] = (name, mode)
for name, base in [('ORA', 0x00), ('AND', 0x20), ('EOR', 0x40), ('ADC', 0x60), ('STA', 0x80), ('LDA', 0xA0), ('CMP', 0xC0), ('SBC', 0xE0)]:
    for off, mode in [(0x01, 'indx'), (0x05, 'zp'), (0x09, 'imm'), (0x0D, 'abs'), (0x11, 'indy'), (0x15, 'zpx'), (0x19, 'absy'), (0x1D, 'absx')]:
        if not (name == 'STA' and mode == 'imm'):
            _op(base + off, name, mode)
for name, base in [('ASL', 0x00), ('ROL', 0x20), ('LSR', 0x40), ('ROR', 0x60)]:
    _op(base + 0x06, name, 'zp'); _op(base + 0x0A, name, 'acc'); _op(base + 0x0E, name, 'abs')
    _op(base + 0x16, name, 'zpx'); _op(base + 0x1E, name, 'absx')
for name, base in [('DEC', 0xC0), ('INC', 0xE0)]:
    _op(base + 0x06, name, 'zp'); _op(base + 0x0E, name, 'abs'); _op(base + 0x16, name, 'zpx'); _op(base + 0x1E, name, 'absx')
for code, name, mode in [(0xA2, 'LDX', 'imm'), (0xA6, 'LDX', 'zp'), (0xAE, 'LDX', 'abs'), (0xB6, 'LDX', 'zpy'), (0xBE, 'LDX', 'absy'),
                         (0xA0, 'LDY', 'imm'), (0xA4, 'LDY', 'zp'), (0xAC, 'LDY', 'abs'), (0xB4, 'LDY', 'zpx'), (0xBC, 'LDY', 'absx'),
                         (0x86, 'STX', 'zp'), (0x8E, 'STX', 'abs'), (0x96, 'STX', 'zpy'), (0x84, 'STY', 'zp'), (0x8C, 'STY', 'abs'), (0x94, 'STY', 'zpx'),
                         (0xE0, 'CPX', 'imm'), (0xE4, 'CPX', 'zp'), (0xEC, 'CPX', 'abs'), (0xC0, 'CPY', 'imm'), (0xC4, 'CPY', 'zp'), (0xCC, 'CPY', 'abs'),
                         (0x24, 'BIT', 'zp'), (0x2C, 'BIT', 'abs'), (0x4C, 'JMP', 'abs'), (0x6C, 'JMP', 'ind'), (0x20, 'JSR', 'abs'),
                         (0x60, 'RTS', 'imp'), (0x40, 'RTI', 'imp'), (0x00, 'BRK', 'imp'), (0xEA, 'NOP', 'imp'),
                         (0xAA, 'TAX', 'imp'), (0xA8, 'TAY', 'imp'), (0x8A, 'TXA', 'imp'), (0x98, 'TYA', 'imp'), (0xBA, 'TSX', 'imp'), (0x9A, 'TXS', 'imp'),
                         (0x48, 'PHA', 'imp'), (0x68, 'PLA', 'imp'), (0x08, 'PHP', 'imp'), (0x28, 'PLP', 'imp'),
                         (0xE8, 'INX', 'imp'), (0xC8, 'INY', 'imp'), (0xCA, 'DEX', 'imp'), (0x88, 'DEY', 'imp'),
                         (0x18, 'CLC', 'imp'), (0x38, 'SEC', 'imp'), (0x58, 'CLI', 'imp'), (0x78, 'SEI', 'imp'), (0xB8, 'CLV', 'imp'),
                         (0xD8, 'CLD', 'imp'), (0xF8, 'SED', 'imp')]:
    _op(code, name, mode)
for name, code in [('BPL', 0x10), ('BMI', 0x30), ('BVC', 0x50), ('BVS', 0x70), ('BCC', 0x90), ('BCS', 0xB0), ('BNE', 0xD0), ('BEQ', 0xF0)]:
    _op(code, name, 'rel')
