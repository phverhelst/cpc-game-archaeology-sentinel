"""Reads the BBC Micro version from Mark Moxon's assembled listing (compile.txt of
github.com/markmoxon/the-sentinel-source-code-bbc-micro, cloned locally; the repository has no licence,
so nothing from it is copied here: this module reads it at run time).

    BBC_SENTINEL=/path/to/the-sentinel-source-code-bbc-micro

instructions(): every 6502 instruction as (address, bytes, mnemonic, operand text, label of its routine)
routines(): routine label -> its instructions (a routine runs from an upper-case label to the next)
"""
import os, re
ROOT = os.environ.get('BBC_SENTINEL', '/home/claude/vendor/the-sentinel-source-code-bbc-micro')
LINE = re.compile(r'^\s+([0-9A-F]{4})   ((?:[0-9A-F]{2}(?: |$))+)\s*(\S.*)?$')

MODES_ZP = ('zp', 'zpx', 'zpy', 'indy', 'indx')


def parse():
    out, label, sub = [], None, None
    for line in open(os.path.join(ROOT, '3-assembled-output', 'compile.txt'), encoding='latin1'):
        line = line.rstrip('\n')
        if line.startswith('.'):
            name = line[1:].strip()
            if name[:1].isupper():
                label = name
            sub = name
            continue
        m = LINE.match(line)
        if not m or not m.group(3):
            continue
        addr = int(m.group(1), 16)
        b = bytes(int(x, 16) for x in m.group(2).split())
        text = m.group(3).strip()
        parts = text.split(None, 1)
        mnem = parts[0]
        if not re.fullmatch(r'[A-Z]{3}', mnem):
            continue                      # data lines (EQUB, ...) have no mnemonic here
        operand = parts[1] if len(parts) > 1 else ''
        out.append(dict(addr=addr, bytes=b, mnem=mnem, operand=operand, routine=label, label=sub, mode=mode(b, operand)))
    return out


def mode(b, op):
    op = op.replace(' ', '')
    if len(b) == 1:
        return 'imp' if op in ('', 'A') else 'imp'
    if op.startswith('#'):
        return 'imm'
    if op.startswith('('):
        return 'indy' if op.endswith(',Y') else 'indx' if op.endswith(',X)') else 'ind'
    if len(b) == 2:
        if b[0] & 0x1F == 0x10:
            return 'rel'
        return 'zpx' if op.endswith(',X') else 'zpy' if op.endswith(',Y') else 'zp'
    return 'absx' if op.endswith(',X') else 'absy' if op.endswith(',Y') else 'abs'


def operand_value(ins):
    b = ins['bytes']
    if ins['mode'] in ('zp', 'zpx', 'zpy', 'indy', 'indx', 'imm', 'rel'):
        return b[1]
    if len(b) == 3:
        return b[1] | b[2] << 8
    return None


_cache = None


def instructions():
    global _cache
    if _cache is None:
        _cache = parse()
    return _cache


def routines():
    r = {}
    for ins in instructions():
        r.setdefault(ins['routine'], []).append(ins)
    return r


def memory():
    """The BBC version's memory as assembled (every listed byte at its assembly address; where two uses share
    memory, the later listing wins)."""
    mem = [0] * 65536
    for line in open(os.path.join(ROOT, '3-assembled-output', 'compile.txt'), encoding='latin1'):
        m = LINE.match(line.rstrip('\n'))
        if m:
            a = int(m.group(1), 16)
            for k, x in enumerate(m.group(2).split()):
                mem[(a + k) & 0xFFFF] = int(x, 16)
    return mem
