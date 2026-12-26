---
name: "revive-a-face"
description: "Use when making a free digital font from a historical printed typeface: sources, tracing, redrawing, spacing, proofing and release."
---

# Revive a face

The worked example is github.com/xdonavon/gorgie (CC0). Read its README, FINDINGS.md and src/ before starting, and reuse its pipeline where it fits.

## Rules
- Sources are historical printed references only. Never open, trace or measure a digital revival.
- Change only what is circled or named. Show before and after, large. Wait for "go" before pushing.
- Keep replies short, to spare the usage limit.
- Flag everything that is drawn or adapted rather than sourced.

## Order
1. Check whether a digital version exists, and say so.
2. Gather the references and list them: book, page, year, size, foundry's name for the face. Read every label; a page about a type is not always set in it. The same name can belong to different faces, so settle which one first.
3. Keep one size range as the master. Capitals at least 100 px tall where possible.
4. List which characters the references show and which are missing.
5. Trace. Check the debug images: a matching count does not prove the letters are right.
6. Redraw with few curves and true straight lines (beautify). Do not overlay scans once they have given all they can.
7. Fix one shared part once (serif, terminal, bar) and reuse it across glyphs.
8. Even cap, x and ascender heights; let round letters overshoot.
9. Show a full glyph chart and wait for approval.
10. Space by the printed pages, then check evenness in words. Proof at text and display sizes and on the real site.
11. Extra weights, italic, accents, ligatures and missing symbols come after the main cut is approved.

## Release
- OTF and woff2, a glyph chart, a specimen image.
- README: a dated version note in plain words, what is missing, and that it is still being updated.
- FINDINGS.md: what was interpreted, and lessons.
- Licence CC0, credited as a collaboration with Claude.

## Checking outlines
Font renderers hint and can show flat spots that are not there. Judge curves from the outline itself (render the path as SVG).