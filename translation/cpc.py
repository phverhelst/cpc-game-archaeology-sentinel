"""The CPC version's code as instructions (linear disassembly of the game at its entry point,
build/entry.bin, from tools/entry_image.py)."""
import os, re, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from cpcarch.zdis import dis

IMG = None


def image():
    global IMG
    if IMG is None:
        IMG = list(open(os.path.join(HERE, 'build', 'entry.bin'), 'rb').read())
    return IMG


def instructions(lo=0x0900, hi=0x6100):
    out = []
    for line in dis(image(), lo, hi):
        addr = int(line[:4], 16)
        text = line[6:29].strip()
        b = bytes(int(x, 16) for x in line[29:].split())
        nums = [int(x, 16) for x in re.findall(r'\$([0-9A-F]{4})', text)]
        out.append(dict(addr=addr, text=text, bytes=b, word=nums[0] if nums else None))
    return out


def call_targets(lo=0x0900, hi=0x6100):
    """Addresses called (CALL, conditional CALL) or jumped to with JP from the CPC code."""
    t = set()
    for i in instructions(lo, hi):
        if i['word'] is not None and (i['text'].startswith('CALL') or i['text'].startswith('JP')):
            t.add(i['word'])
    return t
