"""The ARMOURLOC v1.1 protection of the original disk, step by step (analysis/PROTECTION.md).

    python3 tools/protection.py

1. The BASIC loader, as it is in memory once loaded (decrypted by the firmware), listed token by token.
2. The 128-byte stage at &BE80: its decrypting loop is run for the 256 possible values of the key in R, and
   the one that gives clean code is shown (it is the value the loader's check produces).
3. The sector the stage reads (track 40, sector &FF), disassembled.
Needs the ROM images (emulation/machine.py) for step 1; steps 2 and 3 need only the disk image.
"""
import os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'tools'))
from cpcarch.cpcsim import Simulator
from cpcarch.zdis import dis
from dskinfo import tracks

TOKENS = {0x83: 'CALL', 0xA8: 'LOAD', 0xC0: "'", 0xAA: 'MEMORY', 0xC5: 'REM'}
FUNCS = {0x03: 'CHR$'}


def basic_loader():
    from emulation.machine import machine, type_text
    c = machine()
    type_text(c, 'run"sentinel\n')
    while not (c.R[24] == 0xBE80 and not c.lower_on):
        c.run(1)
    m = bytes(c.ram(a) for a in range(0x170, 0x2A0))
    print('BASIC program at &0170, as loaded:')
    p = 0
    while p < len(m) and (m[p] | m[p + 1] << 8):
        length, number = m[p] | m[p + 1] << 8, m[p + 2] | m[p + 3] << 8
        body = m[p + 4:]
        end = body.index(0)
        print('  line %d (declared length &%04X): %s' % (number, length, detok(body[:end])))
        if length > 0x200:                  # the false length: the next line starts after the end marker
            p += 4 + end + 1
        else:
            p += length


def detok(b):
    out, i = [], 0
    while i < len(b):
        x = b[i]
        if x == 0xFF:
            out.append(FUNCS.get(b[i + 1], 'FN%02X' % b[i + 1])); i += 2
        elif x == 0x1C:
            out.append('&%X' % (b[i + 1] | b[i + 2] << 8)); i += 3
        elif x == 0x19:
            out.append(str(b[i + 1])); i += 2
        elif 0x0E <= x <= 0x17:
            out.append(str(x - 0x0E)); i += 1
        elif x == 0x01:
            out.append(':'); i += 1
        elif x >= 0x80 and x in TOKENS:
            out.append(TOKENS[x]); i += 1
        elif 0x20 <= x < 0x7F:
            out.append(chr(x)); i += 1
        else:
            out.append('<%02X>' % x); i += 1
    return ''.join(out)


def stage1():
    dot = open(os.path.join(HERE, 'build/files/FR/_.'), 'rb').read()
    results = []
    for key in range(256):
        mem = [0] * 65536
        mem[0xBE80:0xBF00] = list(dot)
        sim = Simulator(mem, {'PC': 0xBE97, 'SP': 0xBFF0})
        sim.registers[15] = key           # R, as LD R,A at &BE95 leaves it
        while sim.registers[24] != 0xBEB0:
            sim.run()
        code = bytes(mem[0xBEB0:0xBEDB])
        calls = sum(1 for i in range(len(code) - 2) if code[i] == 0xCD and code[i + 2] in (0xBB, 0xBC, 0xBD))
        results.append((calls, key, mem))
    results.sort(key=lambda r: -r[0])
    calls, key, mem = results[0]
    print('\nStage at &BE80: the key that gives clean code is R = &%02X (%d firmware calls in the first 43 bytes;'
          ' the next best key gives %d)' % (key, calls, results[1][0]))
    print('\n'.join('  ' + l for l in dis(mem, 0xBEB0, 0xBEF3)))


def sector():
    dsk = open(os.path.join(HERE, 'original/Sentinel_UK_1987_Original.dsk'), 'rb').read()
    for tr, side, info, secs in tracks(dsk):
        if tr == 40:
            data = next(s['data'] for s in secs if s['r'] == 0xFF)
    mem = [0] * 65536
    mem[0x300:0x300 + 0x40] = list(data[:0x40])
    print('\nTrack 40, sector &FF, as read to &0300:')
    print('\n'.join('  ' + l for l in dis(mem, 0x300, 0x326)))
    print('  0326  "%s"' % bytes(data[0x26:0x3E]).decode('latin1'))


if __name__ == '__main__':
    basic_loader()
    stage1()
    sector()
