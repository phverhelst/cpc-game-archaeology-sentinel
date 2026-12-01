# Fidelity of the translation

Does the CPC version generate the same worlds as the BBC Micro original? This document compares the two
machines landscape by landscape, by running both programs, not by reading them.

## Method

`translation/fidelity.py` generates a landscape twice:

- **BBC side.** The 6502 code assembled from Mark Moxon's annotated listing (read locally, never copied into
  this repository) runs on `translation/m6502.py`, a small NMOS 6502 core written for this study. MOS calls
  (`&FFxx`) are ignored: during generation they only draw on the screen.
- **CPC side.** The original French disk's game, loaded by its own protected loader on the emulated
  CPC 464 + DDI-1 (`emulation/`), from a snapshot taken at the title screen.

Each side runs the same sequence as the game once a landscape number and a code have been typed:
ResetVariables, InitialiseSeeds, then GenerateLandscape (BBC &1149, &33B7, &2A9C; CPC &1F8C, &50FB,
&4534), with a wrong code typed (`FF FF FF FF`). The run stops when CheckSecretCode exits (BBC &14C3/&14D5,
CPC &23E1/&23F3). It then compares:

| What | BBC | CPC | Size |
|---|---|---|---|
| tile data (altitudes, shapes, objects on tiles) | &0400 | &0400 | 1024 bytes |
| object tables: flags, X, Y, Z, angles, types | &0100, &0900-&0A7F | &0100, &A200-&A4FF | 7 × 64 bytes |
| the secret code: the four values compared with the typed code | A at &14AA, X = &81-&84 | A at &23C2, C = &81-&84 | 4 bytes |

The object tables' CPC addresses were found by searching the CPC memory for the BBC's blocks (landscape
0000); the tile data sits at &0400 on both machines.

### Two pitfalls met on the way

**GenerateLandscape does not return to its caller**, on either machine. On the BBC, SmoothTileCorners writes
&5F7D over the return address (`STA &0100,X` with X = &FF then &FE: the top of the stack page, since the
main loop runs at `LDX #&FF : TXS`). The RTS then lands at &5F7E, in the middle of a `JMP &3F30`
(`4C 30 3F`): the bytes `30 3F` read as `BMI &5FBF`, which goes on to spawn the objects and check the code.
A harness that calls GenerateLandscape like an ordinary subroutine never sees the code check.

The CPC translation keeps the trick and re-encodes it for the Z80:

- the entry code saves its stack pointer (`LD (&1FEC),SP` at &6000), as the BBC sets its own with TXS;
- the translated SmoothTileCorners writes &599C just below that saved pointer (&46FA-&470B);
- the RET lands at &599C, inside a `JP &4A20` (`C3 20 4A` at &599B): the bytes `20 4A` read as
  `JR NZ,&59E8`, and &59E8 calls &2309 as the BBC's &5FBF calls &1410 (SpawnEnemies).

The translator therefore rebuilt an overlapping-instruction trick by hand, with a decoy jump of the same
shape. This is an observation from the code and from running it; the harness reproduces it by calling
GenerateLandscape from the stack level saved at &1FEC.

**The title-screen snapshot sits inside a firmware call**, with the lower ROM paged in. Calling game code
below &4000 from there executes the ROM instead. The harness first calls KL L ROM DISABLE (&B909), so that
the firmware's own record of the paging agrees and interrupts do not page the ROM back in.

## Results

A fixed random sample of 200 landscapes (seed 1987, between 0037 and 9989), plus 0000 to 0003:

| Compared | Identical |
|---|---|
| tile data | 204 / 204 landscapes, 1024 / 1024 bytes each |
| object tables | 204 / 204 landscapes, 448 / 448 bytes each |
| secret code | **0 / 204** |

The terrain, the Sentinel, the sentries, the trees and the player's start are the same on both machines.
**The secret codes are all different.**

## Why the codes differ

The pseudo-random generator is the same on both machines and is seeded the same way. For landscape 0000 the
BBC draws 1,257 values and the CPC 1,300; the first 1,257 are identical, in the same order. The CPC's 43
extra draws all happen during the code check. The difference is in GetNextSeedAsBCD, which turns
one random value into a two-digit BCD number for each step of the code check (43 calls per landscape).

On the BBC (&3364), it draws **one** value, saves it with PHA, fixes its low nibble to a decimal digit
(minus 6 when 10 or more), recovers it with PLA and fixes its high nibble the same way.

On the CPC (&5092), it draws **two** values. It shifts the first one right four times (`RRA` ×4, then
`AND &0F`) to get the units digit from its *high* nibble, and the second one left four times (`RLA` ×4,
then `AND &F0`) to get the tens digit from its *low* nibble. The same decimal fix follows.

A model of the CPC rule, grafted onto the BBC code (`BBC.run(n, cpc_rule=True)`), reproduces the CPC's
code for all 204 landscapes. The two rules explain the two built-in codes for landscape 0000, which the
game fills in itself for the first game: the BBC's table at &108C holds `87 53 04 06` and the CPC's at
&1E9C holds `66 42 95 41`, and each is what its own rule produces.

Since the rule only runs after the objects are placed, the change does not affect the worlds, only the
codes. The CPC's display of the code at the end of a landscape (&50CF, the translation of
SpawnSecretCode3D) calls the same routine, so the CPC version is consistent with itself.

### A deliberate change? (inference)

The rest of the translation turns PHA/PLA into PUSH AF/POP AF (23 PUSH AF and 24 POP AF in the CPC game
code, against 32 PHA and 33 PLA in the BBC listing). Here the translator did not, and wrote a rule that
reads a different digit from each of two draws. A mechanical slip would more likely have produced a wrong
or degenerate code; this one is well formed, uniform over the digits and consistent with the built-in
table. Since the conversion is credited to Crammond himself, the likeliest reading is a deliberate change by the author, so that a list of BBC codes would not open the CPC's
landscapes. It is an inference: nothing in the disk or in the published sources says so.

## Reproducing

    python3 translation/fidelity.py 0 4               # landscapes 0000-0003
    python3 translation/fidelity.py sample K 200      # slice K (0-3) of the 200-landscape sample

The BBC side needs Mark Moxon's `compile.txt` locally (variable `BBC_SENTINEL`); the CPC side needs
`build/title.state` (`tools/entry_image.py`, then `tools/title_state.py`). About 8 seconds a landscape.

## Limits

- 204 of 10,000 landscapes. The full run is about 23 hours on this machine; the sample makes a systematic
  difference in the generator very unlikely to be missed, but a rare branch could be.
- Only what generation produces is compared, not play: the enemies' tactics, the drain, the hyperspace
  and the next landscape's number are not.
- The code check is run with a wrong code. The right-code path (the computed return at &14D5 / &23F3)
  is not exercised here.
