# The translation: from 6502 to Z80

The CPC version of The Sentinel is not a rewrite. It is the BBC Micro's 6502 program translated
instruction by instruction into Z80, with the BBC's memory layout carried over and the operating-system
calls replaced. The manual credits the Amstrad version to Geoff Crammond, and Wikipedia says he made it
with a cross-compiler of his own; "the translator" below means that tool and the hand work around it.
This document describes the rules the translator followed, as they can be read in the
code, and the places where it had to depart from them.

The BBC side is Mark Moxon's annotated listing of the BBC version, consulted locally; it has no licence,
so nothing from it is copied here beyond routine names and addresses.

## How the routines were matched

The 6502 zero page lives at &0800-&08FF on the CPC: BBC zero-page address `n` becomes `&0800+n`. A
routine's sequence of zero-page references, in order, therefore reappears in its translation as a
sequence of references to &08xx. `translation/match.py` looks for the first eight references of each BBC
routine in the CPC code.

Of the BBC listing's 191 routines, 50 are placed at a single CPC address; the others have too few
zero-page references, or a sequence that is ambiguous. Of the 49 consecutive pairs among the 50, 48 are
in the same order on both machines: the translation keeps the source's order of routines.

## The rules

### Registers

| 6502 | Z80 |
|---|---|
| A | A |
| X | C (B kept at 0) |
| Y | E (D kept at 0) |
| S, the stack | SP, with the stack moved to the firmware's area |

Keeping B and D at zero turns BC and DE into 16-bit copies of X and Y, which is what indexed addressing
needs.

### Addressing

| 6502 | Z80 |
|---|---|
| `LDA zp` | `LD A,(&08zp)` |
| `STX zp` | `LD HL,&08zp : LD (HL),C` |
| `LDA abs,X` | `LD HL,abs : ADD HL,BC : LD A,(HL)` |
| `LDA abs,Y` | `LD HL,abs : ADD HL,DE : LD A,(HL)` |
| `BIT zp` (N and V tested) | `LD HL,… : BIT 7,(HL)` or `BIT 6,(HL)` |

The pattern `LD HL,table : ADD HL,BC` (319 times) or `ADD HL,DE` (228 times) is the most common in the
CPC code, against 480 `abs,X`/`abs,Y` instructions in the BBC listing.

### Flags

The 6502 sets N and Z on every load; the Z80 does not. Before a `BPL`, `BMI`, `BEQ` or `BNE` that tests a
value just loaded, or a value received at a routine's entry, the translation inserts `AND &FF`, which sets
S and Z from A without changing it (98 occurrences).

The 6502's carry after a subtraction is the opposite of the Z80's (set when there is no borrow). The
translation follows the meaning, not the instruction:

- `CLC : ADC` becomes `ADD`, and `SEC : SBC` becomes `SUB`, when the carry going in is known;
- CLC on its own becomes `SCF : CCF` (29 times);
- a carry that a comparison leaves for later is rebuilt explicitly, as in CheckSecretCode:
  `SUB (HL) : SCF : JR Z,… : CCF` makes the carry say "equal", as the 6502's SEC/SBC/BEQ/CLC did.

Chained `SBC` with no SEC in between became repeated `SUB`. In SpawnTrees (`LDA #&30 : SEC : SBC n : SBC n :
SBC n`) that is safe only because n, the enemy count, is at most 8, so no borrow ever occurs: the
translation is right for this game's values, not in general.

### Memory

The BBC's layout is carried over with a few moves:

| BBC | CPC |
|---|---|
| zero page &00xx | &08xx |
| &0100 page (objectFlags, and the BBC stack) | &0100 (objectFlags only) |
| &0Bxx, &0Cxx (variables) | &02xx, &03xx |
| tile data &0400 | &0400 |
| object tables &0900-&0A7F | &A200-&A4FF |
| secret code stash &3F00 | &6000 (over the spent entry code) |

### The operating system

The BBC's MOS calls are replaced by the CPC firmware's: keyboard (KM TEST KEY), screen, sound. There are
22 direct calls to the firmware jump block in the game code. Which CPC routines are new (sound, timer, interrupts) is not yet established.

## Where the rules were not enough

Three places show the translator working by hand.

**The computed return in CheckSecretCode.** When the typed code is right, the BBC discards its return
address and pushes a new one computed from objectFlags[0] at &0100:

    BBC  PLA : PLA : LDA &0100 : ADC #&B6 : PHA : ADC #&6E : PHA : RTS
    CPC  POP HL : LD A,(&0100) : ADD A,&D3 : LD H,A : ADD A,&91 : LD L,A : PUSH HL : RET

The constants changed because the target moved, and because the 6502's RTS adds one to the address it
pops while the Z80's RET does not.

**The return address planted by SmoothTileCorners.** On the BBC, GenerateLandscape's return address is
overwritten from inside the generator so that it "returns" into an instruction hidden in another
instruction's operand. The CPC version saves its stack pointer at entry (`LD (&1FEC),SP`), writes the new
address relative to it, and hides a `JR NZ` inside a `JP` operand as the BBC hid a `BMI` inside a `JMP`.
See [FIDELITY.md](FIDELITY.md).

**GetNextSeedAsBCD.** The routine that turns random values into secret-code digits was rewritten: it
draws two values instead of one and takes its digits from different nibbles. The worlds stay identical,
but every secret code differs from the BBC's. See [FIDELITY.md](FIDELITY.md).

## Cost

The BBC game code is 13,248 bytes. A linear disassembly of the CPC game area &1000-&5FFF gives 10,977
instructions against the BBC listing's 6,318, a ratio of 1.7. That area includes data and new CPC code,
so the ratio is an upper bound. The growth comes mostly from indexed addressing (three Z80 instructions
for one 6502 instruction) and from the flag fixes; a routine-by-routine count is not done.

## Figures

| Idiom | Count | Source |
|---|---|---|
| `AND &FF` (flags after a load) | 98 | CPC &1000-&5FFF, linear disassembly |
| `ADD HL,BC` / `ADD HL,DE` (indexing) | 319 / 228 | same |
| `SCF : CCF` (CLC) | 29 | same |
| `BIT 7,(HL)` / `BIT 6,(HL)` | 39 / 15 | same |
| `PUSH AF` / `POP AF` | 23 / 24 | same; BBC: 32 PHA, 33 PLA |
| firmware calls (`CALL &Bxxx`) | 22 | same |

These counts come from a linear disassembly that may decode some data as code, so they are indicative,
not exact.
