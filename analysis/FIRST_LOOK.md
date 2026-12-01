# First look: The Sentinel on the Amstrad CPC

## The game

*The Sentinel* was designed by Geoff Crammond, and published by Firebird on the BBC Micro in 1986, then on other machines in 1987. The player is a robot on a landscape of tiles. It cannot walk: it moves by absorbing and creating objects and bodies, and by transferring into a body placed higher, until it absorbs the Sentinel from the highest point. The game holds 10 000 landscapes, each generated from its number, and each opened by a secret code earned by finishing the one before.

**The CPC version.** The manual's credits say "Amstrad version programmed by Geoff Crammond". Wikipedia says the CPC version was made "with a cross-compiler written by Crammond", from the BBC version's 6502 code. The code confirms it (below).

**The reference.** Mark Moxon has documented the BBC Micro version in full (thesentinel.bbcelite.com, 2025-2026). The BBC original's routines and data structures are known: what this study can add is how the CPC version came out of it.

## The releases (`checksums.sha256`)

| Image | SHA-256 | Format | Language |
|---|---|---|---|
| `Sentinel_UK_1987_Original.dsk` | `b2ff3499…02079` | protected (ARMOURLOC v1.1, `PROTECTION.md`) | **French** |
| `Sentinel_UK_1987.dsk` | `c8353a60…2ffdd` | standard, deprotected and repacked | English |

**Both are labelled "UK", yet the protected original speaks French** (verified, on screen and in memory):

| Original | Deprotected copy |
|---|---|
| NUMERO DU PAYSAGE? | LANDSCAPE NUMBER? |
| MAUVAIS CODE | WRONG SECRET CODE |
| PAYSAGE | LANDSCAPE |
| CODE D'ENTREE | SECRET ENTRY CODE |
| PRESS ANY KEY | PRESS ANY KEY |

"PRESS ANY KEY" was left in English in the French version.

**The game is the same.** At the title screen, the two versions' memory differs in 246 bytes of the game area (&0900-&60FF), in 44 places: the texts and their positions, at least. The rest of the differences lie outside the game: the title screen's code above &6100, and the loaders below &0900.

**The study uses the original.** The French original is studied, run as it is, protection included. The English copy serves for comparison.

## Running the original

The study's emulator (Python, SkoolKit's Z80, the CPC's ROMs; `emulation/`) gained two things for this game:

- **ROM selection:** upper ROM selection, with AMSDOS as ROM 7;
- **A disc controller:** a µPD765 floppy disc controller (`emulation/fdc.py`). It reads an Extended DSK image as it is, non-standard sector numbers and extra tracks included.

The original disk then boots as on a CPC 464 with its DDI-1 interface, with keys typed in: `RUN"SENTINEL`, the title screen, the landscape number. The PROTOCOL.md's note that "copy-protected disks are not read directly yet" no longer holds for this kind of protection.

`tools/entry_image.py` saves the 64 KB memory at the game's entry point, 10.2 s of CPC time after `RUN"SENTINEL`: `build/entry.bin` (SHA-256 `04114cea…3c15c9`, never committed).

## First observations

Screens seen in the emulator:

- **The title screen:** the Sentinel on its pedestal, "THE SENTINEL", "PRESS ANY KEY". Mode 0, standard CRTC settings.
- **The landscape prompt:** "NUMERO DU PAYSAGE?", typed digits, then for landscape 0000 a bird's-eye view of the generated landscape with "PAYSAGE 0000". The landscape is drawn in perspective on a starry sky, with the player's robot and the Sentinel.

**Memory at the entry point:**

| Range | Content |
|---|---|
| &0300-&033D | the sector's code from track 40 |
| &0800-&08FF | the game's variables (see below) |
| &0900-&60C9 | `SENTINEL.BIN` |
| &1000 | `SENTINEL.SCN` before the game overwrote it |
| &C000-&FFFF | the screen |

Two remnants of the development tools sit in memory: "…ATED WITH B…" and "NEXT ADDRESS" around &A82F and &A9FB, and "SENTINEL2" at &4F8E.

## The code is translated 6502

The CPC code reads like the output of a translator from 6502 code, one 6502 instruction at a time. A sample from &1B40-&1BB0 (`cpcarch.zdis` on `build/entry.bin`):

| Z80 | What it reads as in 6502 |
|---|---|
| `LD HL,&0874 / SLA (HL) / RL A` | `ASL &74 / ROL A` |
| `LD A,(&086B) / AND &FF / JP P,…` | `LDA &6B / BPL …` (a Z80 load does not set the flags, so a dummy `AND &FF` does) |
| `LD A,0 / LD HL,&086A / SUB (HL) / … / LD A,0 / LD HL,&086B / SBC A,(HL)` | `SEC / LDA #0 / SBC &6A / … / LDA #0 / SBC &6B`, a 16-bit negation |
| `LD HL,&1040 / ADD HL,BC / LD A,(HL)` | `LDA &1040,X`, with X in C and B kept at 0 |
| `LD HL,&0867 / BIT 7,(HL) / JR NZ` and `BIT 6,(HL) / JR NZ` | `BIT &67 / BMI` and `BVS` (6502's BIT copies bits 7 and 6 into N and V) |

**The memory layout follows from it:**
- The 6502's zero page sits at &0800-&08FF.
- Every "zero page" access is an absolute address in that page.

**What this predicts** (to be checked):
- the CPC routines map one to one onto the BBC routines Mark Moxon documented;
- the landscapes and secret codes are the same on both machines;
- some differences, or bugs, may come from how the translator handled flags. The 6502's carry after a subtraction is the opposite of the Z80's.

## Next steps

1. **The map.** Map the code with a recursive disassembly from &6000 and the interrupt handler.
2. **Matching.** Match routines to the BBC version, by their data references and their shape.
3. **The translation scheme.** Describe it: registers, flags, stack, the cases the translator handles specially.
4. **First model:** the landscape generator, seeded by the landscape number, checked against the game for many landscapes.
5. **The secret codes.**
6. **The two versions.** Compare the French and English versions in full, the 246 differing bytes first.
