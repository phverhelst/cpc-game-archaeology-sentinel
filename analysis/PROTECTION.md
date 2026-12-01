# The original disk's protection: ARMOURLOC v1.1

"Verified" means run on the emulated CPC 464 with its disc interface, which reads the disk image as it is (`emulation/`). "Read" means read in the code. `tools/protection.py` prints every listing below from your own copy. `tools/entry_image.py` runs the whole chain and times it.

## The disk

`Sentinel_UK_1987_Original.dsk`: 42 tracks of 9 sectors of 512 bytes.

**Two tracks are not AMSDOS's format** (`tools/dskinfo.py`):
- **Track 1** has sectors &F7-&FF instead of &C1-&C9. All of them are empty (&E5).
- **Track 40** also has sectors &F7-&FF. It lies beyond the 40 tracks (0-39) that AMSDOS formats and copies.

All of track 40's sectors are empty except &FF, which holds 60 bytes of code.

**The catalogue is disguised.**
- On the emulated machine, `CAT` lists no file at all, only "0K free" (verified).
- The real files have the "system" attribute, which hides them from `CAT` (read in the directory).
- The first directory entry is a fake one: its name contains "0K free", and it claims blocks 2-8, on track 1, where AMSDOS finds no sector it can read (read).

| File (name on disk) | Size | Load | What it is |
|---|---|---|---|
| `SENTINEL.` | 255 bytes | &0170 | protected BASIC (encrypted on disk, decrypted by the firmware on loading) |
| `".` (the name is a double quote) | 128 bytes | &BE80 | the decrypting stage |
| `SENTINEL.SCN` | 11 008 bytes | header: &C000 | the title screen with its code; really loaded at &1000 |
| `SENTINEL.BIN` | 22 474 bytes | header: &0040 | the game; really loaded at &0900, started at &6000 |

## The chain (verified)

Times count from `RUN"SENTINEL`, in CPC time:

| Time | Address | What happens |
|---|---|---|
| 0 s | | AMSDOS loads `SENTINEL.`; the firmware decrypts the protected BASIC |
| 2.88 s | &BE80 | BASIC's line 0 has loaded `".` and called it |
| 2.89 s | &BEC8 | the stage, decrypted, calls AMSDOS's sector reading: track 40, sector &FF |
| 4.41 s | &0300 | the sector's code runs |
| 5.62 s | &1000 | `SENTINEL.SCN` runs: the title screen |
| 10.22 s | &6000 | the game's entry point |

### 1. The BASIC loader

As it is in memory once loaded:

    line 0 (declared length &FF17): LOAD CHR$(34):CALL &BE80:CALL 0
    line 1: :'  [a frame of graphic characters]  This disc is protected by **** ARMOURLOC v1.1 ****
                Copyright  S.Thomas  1985
    line 10: MEMORY&1FFF
    line 20: LOAD"!"
    line 30: CALL ...

- **Line 0.** BASIC's editor cannot create a line numbered 0, which makes the program hard to inspect. Its declared length is false: `LIST` and a re-saved copy go wrong.
- **What it does.** It loads the file named `"` and calls it. If the call ever returns, `CALL 0` resets the machine.
- **Lines 10 to 30** are a decoy, never run.
- **Line 1's text** is the message shown on failure.

### 2. The decrypting stage at &BE80 (read and verified)

The stage works in five steps:

1. **It finds a value only the genuine loader gives.** It calls MC WAIT FLYBACK, then reads back the return address that call left on the stack (`DEC SP / DEC SP / POP HL`, giving &BE83).
2. **It builds the key.** It subtracts the word at &0172, which is the BASIC program's first line number, and &BE64. It then puts the two bytes ORed together into the Z80's refresh register R. With line 0, the key is R = &1F.
3. **It decrypts the rest of itself.** It XORs &BEB0-&BF2F with R and with its own bytes from &BE80 on. R increases at every instruction, so the key stream depends on the exact instructions executed: single-stepping in a debugger or a different loop breaks it.
   Of the 256 possible keys, only &1F gives code with firmware calls in it (`tools/protection.py`). Any other first line number gives garbage.
4. **It runs what it decrypted.**
   - It copies a fallback routine to &0300. The fallback sets mode 1, prints line 1's message, and beeps forever.
   - It calls AMSDOS's sector reader in ROM 7 directly (`RST &18`, a FAR CALL to &C666): track 40 (D = &28), drive A (E = 0), sector &FF (C), to &0300 (HL).
   - If the sector is there, it overwrites the fallback. If not (a copy made with AMSDOS or a standard copier), the fallback stays.
5. **It erases itself.** It jumps back to &BE80 and runs the same loop a second time. This re-encrypts the stage: 96 of its 128 bytes come back as on disk, and &BEB0 becomes the `RET` the disk file begins its encrypted part with. The `RET` goes to &0300.

### 3. The sector (read and verified)

The 60 bytes of track 40, sector &FF:

1. load `SENTINEL.SCN` to &1000 and call it (the title screen);
2. push &6000;
3. load `SENTINEL.BIN` to &0900 (not &0040, as its header says);
4. close the file and return, so execution goes to &6000.

The addresses in the headers are therefore false as well: loading the files with AMSDOS alone puts them in the wrong place.

## The deprotected copy

`Sentinel_UK_1987.dsk` is a standard disk with two files:
- `SENTINEL.` (11 767 bytes at &6000) bundles the title screen and a new loader;
- `SENTINEL.EB1` (21 935 bytes) is the game.

It is the **English** version. The original disk is the **French** one (`FIRST_LOOK.md`).

## About ARMOURLOC

The name and the copyright are only known from the message in line 1. A quick search of CPCWiki found no page on it.

What the protection relies on is cheap and effective for 1985:
- a sector an AMSDOS copier never reads;
- a decryption keyed on things a cracker changes without noticing: the first line's number, and the exact instructions executed.

It does not resist a person who reads the code, as this page shows.
