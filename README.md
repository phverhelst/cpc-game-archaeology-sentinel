# The Sentinel (Firebird, 1987), Amstrad CPC: verified reverse engineering

*The Sentinel* was designed and programmed by Geoff Crammond. It was published by Firebird, on the BBC Micro in 1986 and on the Amstrad CPC in 1987.

The CPC version was programmed by Crammond, from the BBC version's 6502 code. Wikipedia says this was done with a cross-compiler he wrote, and the CPC code confirms the translation. The original disk is protected by ARMOURLOC v1.1 (© S. Thomas 1985).

The BBC Micro version is fully documented by Mark Moxon: https://thesentinel.bbcelite.com/. This study is therefore bounded to what the CPC adds: how the protection works, how the 6502 code was translated to Z80, and whether the translation is faithful.

## Findings

- **The protection** is run as it is, on an emulated CPC 464 with its disc interface reading the disk image unmodified (`analysis/PROTECTION.md`).
- **The translation** is instruction by instruction, with the BBC's zero page at &0800 and X and Y in C and E; three places were adapted by hand (`analysis/TRANSLATION.md`).
- **The fidelity:** on 204 landscapes, the CPC generates the same terrain and objects as the BBC, byte for byte, but every secret code differs, because the routine that makes the code's digits was rewritten (`analysis/FIDELITY.md`).

Where to go next: `PROJECT_STATUS.md`, `OPEN_QUESTIONS.md`, and the repository's issues.

## Reproducing

This study follows the [cpc-game-archaeology](https://github.com/phverhelst/cpc-game-archaeology) protocol. No game material is in this repository: no disk image, no extracted file, no memory image, no disassembly listing. Everything is regenerated from your own copy of the disk:

    python3 extract.py                  # checks your images against checksums.sha256
    python3 tools/entry_image.py        # runs the original to the game's entry point
    python3 translation/fidelity.py 0 4 # compares landscapes 0000-0003 with the BBC version

You need the CPC 464 and AMSDOS ROM images (`cpc464.rom`, `amsdos.rom`, or the variables `CPC464_ROM` and `AMSDOS_ROM`), SkoolKit 10.2 and the cpc-game-archaeology toolkit on `PYTHONPATH`, and, for the BBC side, Mark Moxon's assembled listing on your machine (variable `BBC_SENTINEL`). That listing has no licence, so it is read at run time and never copied.

## Licence

Code: MIT. Documentation: CC BY 4.0. Holder: Philippe Verhelst and contributors. The work was done with the assistance of Claude (Anthropic).

*The Sentinel* is © Geoff Crammond and its publishers; this repository is an independent study and is not affiliated with them.
