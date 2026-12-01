"""Runs the original disk from RUN"SENTINEL to the game's entry point (&6000, jumped to by the sector on
track 40) and saves the 64 KB RAM image there (build/entry.bin) with its SHA-256, and the machine state
(build/entry.state). Also records the loading chain's milestones in T-states."""
import hashlib
from emulation.machine import machine, type_text, save
c = machine()
type_text(c, 'run"sentinel\n')
R = c.R
marks = {0xBE80: 'the BASIC loader calls the decrypting stage', 0xBEC8: 'far call into AMSDOS: read track 40, sector &FF',
         0x0300: 'the sector\'s code runs', 0x1000: 'SENTINEL.SCN runs (title screen)', 0x6000: 'the game\'s entry point'}
t0 = R[25]
seen = set()
while True:
    pc = R[24]
    if pc in marks and pc not in seen and not (pc < 0x4000 and c.lower_on):
        seen.add(pc)
        print('%8.2f s  &%04X  %s' % ((R[25] - t0) / 4e6, pc, marks[pc]))
        if pc == 0x6000:
            break
    c.run(1)
img = c.ram_image()
open('build/entry.bin', 'wb').write(img)
save(c, 'build/entry.state')
print('build/entry.bin', hashlib.sha256(img).hexdigest())
