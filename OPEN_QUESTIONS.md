# Open questions

## The releases

- **Is there an English original?** Is the protected French disk a French release sold as such, or a European release? The image's name says "UK". Does an English original with the same protection exist?
- **The 246 bytes.** What, besides the texts, makes up the 246 bytes that differ between the French and English game areas?
- **The remnants.** Where do the development remnants in memory ("…ATED WITH B…", "NEXT ADDRESS", "SENTINEL2") come from?

## The translation

- **Indirect addressing.** How is `(zp),Y` translated (102 uses in the BBC listing)? Not yet read.
- **The match with the BBC.** 141 of 191 routines are not placed by the zero-page method. Which CPC routines are new: screen, keyboard, sound, interrupts?
- **The codes: why?** The CPC's secret codes all differ from the BBC's (`analysis/FIDELITY.md`). The change looks deliberate; is there a source (Crammond, Firebird, a magazine) that says so? What is known of Crammond's cross-compiler?
- **Beyond generation.** Play is not compared: enemy tactics, drain, hyperspace, the next landscape's number, the right-code path.
- **Translation bugs.** None found in generation. The chained SUB in SpawnTrees is correct only for this game's values; are there flag shortcuts elsewhere that are not?
- **All 10,000 landscapes.** 204 compared (about 8 s each; the full run is about 22 hours).

## The protection

- **ARMOURLOC.** Which other CPC disks used ARMOURLOC, and who is "S. Thomas"?
