# Project status

## Done

**Phase 1: the releases identified** (`analysis/FIRST_LOOK.md`). The protected original is the French version; the deprotected copy is the English one.

**Phase 2: the files read** (`extract.py`), the original's odd tracks included.

**Phase 3: the original run to the game's entry point** (`tools/entry_image.py`, `build/entry.bin`):
- the protection is run as it is, not bypassed (`analysis/PROTECTION.md`);
- the emulator gained ROM selection, AMSDOS and a µPD765 disc controller (`emulation/`);
- the game is reached and the first landscape is shown.

**The translation** (`analysis/TRANSLATION.md`): instruction-by-instruction 6502 to Z80, zero page at &0800, X and Y in C and E; the flag and carry rules; the routines matched with the BBC version (50 placed, 48 of 49 pairs in the same order); three hand adaptations.

**The fidelity** (`analysis/FIDELITY.md`, `translation/fidelity.py`): the BBC code (Moxon's listing on a 6502 core) and the CPC original generate the same landscapes. On 204 landscapes, the tile data and the object tables are identical; the secret codes all differ, because the CPC rewrote GetNextSeedAsBCD. A model of the CPC rule reproduces the 204 CPC codes.

## Scope

The study is bounded (decision of 2026-12-01): the BBC version is documented exhaustively by Mark Moxon, so only the translator and the fidelity are studied. What remains within that scope is in `OPEN_QUESTIONS.md`.

## Tools

| Script | What it does |
|---|---|
| `extract.py` | checks the disk images and reads their files into `build/files/` |
| `tools/dskinfo.py` | lists the tracks and sectors of an Extended DSK image |
| `tools/dskfiles.py` | reads a data-format disk's files, tolerating non-standard sector IDs |
| `tools/entry_image.py` | runs the original from `RUN"SENTINEL` to &6000; saves the memory image and the machine |
| `tools/title_state.py` | runs the game from its entry point to the title screen; saves `build/title.state` |
| `tools/protection.py` | prints the protection's stages |
| `translation/bbc.py`, `cpc.py` | read Moxon's listing (local, `BBC_SENTINEL`) and the CPC memory image as instruction lists |
| `translation/m6502.py` | an NMOS 6502 core, to run the BBC code |
| `translation/match.py`, `addrmap.py` | match the routines, vote the address map |
| `translation/fidelity.py` | generates landscapes on both machines and compares them |
| `emulation/` | the CPC 464 with its disc interface: `cpc464.py`, `fdc.py`, `machine.py` (boot, keys, save and restore), `screen.py` (CRTC-aware rendering) |

The ROM images are not distributed: `cpc464.rom` and `amsdos.rom` at the top of the repository, or the variables `CPC464_ROM` and `AMSDOS_ROM`.
