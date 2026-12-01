"""Runs the game from its entry point (build/entry.state, made by tools/entry_image.py) to the title screen,
where it waits for a key, and saves the machine there: build/title.state, which translation/fidelity.py
starts from. The game is then set up (its stack level saved at &1FEC, its variables reset).

    python3 tools/title_state.py
"""
import os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE); os.chdir(HERE)
from emulation.machine import restore, save

c = restore('build/entry.state')
steps = 0
while steps < 40_000_000:
    c.run(100_000); steps += 100_000
    # the title screen waits for a key in the firmware, with the game's stack level saved
    if steps >= 4_000_000 and c.lower_on and (c.ram(0x1FEC) | c.ram(0x1FED) << 8) >= 0xBF00:
        break
save(c, 'build/title.state')
print('build/title.state saved after %d steps; game stack level &%04X' % (steps, c.ram(0x1FEC) | c.ram(0x1FED) << 8))
