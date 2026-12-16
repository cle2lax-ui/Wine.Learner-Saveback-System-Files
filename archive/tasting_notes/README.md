# Tasting Notes: archived source and design log

These files were moved here from the WSET Diploma Prep project knowledge on 2026-12-16 to free up space in the project. They sit under `archive/` because the project's GitHub sync leaves that folder out, so they don't count against the project's knowledge limit.

The live app is the Tasting Notes PWA at https://cle2lax-ui.github.io/tasting-notes/ (repo `cle2lax-ui/tasting-notes`).

| File | What it is | Status |
|---|---|---|
| `tasting-notes-2.0-design.md` | Design decisions and release log for Tasting Notes 2.0 (v2.1 to v2.54) | Current reference |
| `BlindTasting.gs` | Google Form and Sheets edition (Apps Script, v2.8) | Superseded by the PWA |
| `BlindTasting_Shared.gs` | Shared one-link edition, one Sheet per user (Apps Script, v3.0) | Superseded by the PWA |
| `ReviewsFinder.gs` | Gemini review finder (Apps Script) | Removed in v2.31; kept as history |
| `build_blind_tasting_workbook.py` | Builds the WSET L4 blind-tasting Excel workbook (.xlsm) | Excel edition |
| `vba_bin.py` | Writes `vbaProject.bin` from VBA source (MS-OVBA / MS-CFB) | Used by the workbook builder |
| `lex_part.py` | Lexicon sheet fragment, run by the workbook builder | Used by the workbook builder |

The workbook builder expects `lex_part.py` and `vba_bin.py` at `/home/claude/xl/`. Copy them there, or edit the two paths in the script, before you run it.
