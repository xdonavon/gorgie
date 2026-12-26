# Findings

What is in the font, and how sure of it we are.

## Traced, then redrawn
The roman began as traces of the sources in the README. The traces carried the
accidents of ink and scanning, so the curves and serifs were redrawn by hand
in code, by eye.

## Interpreted
- **Light** is nearest the page. **Regular** and **Bold** are offsets of it,
  not historical cuts.
- **Italic** capitals are mostly the roman, slanted and thickened. The
  lowercase was traced from a passage on Ronaldson and Binny, chiefly in
  MacKellar's text settings. Its forms agree with the italic of *Old Style
  No. 72* as set in the American Type Founders *Handy Specimen Book*, 1897,
  pp. 74–75.
- Accents, several punctuation marks and the dashes are new drawings.
- The **ct ligature** follows MacKellar, p. 113, redrawn by eye. The roman joins
  Gorgie's `c` and `t` with a drawn loop; the italic with a drawn stroke in the
  shape of the printed one, smoother than the page.
- The tips of the `t` and `c` tails and the end of the `t` crossbar are cleaner
  than the print.
- The **roman &** is adapted from the italic sort in the MacKellar page footers,
  which are not labelled with a type name. No historical roman & is verified yet.
- The **$** follows the form on a 1907 *Lard Machinery* advertising page,
  redrawn by eye. The ball ends borrow from the `f`; the strokes stand more
  upright than in the print. The italic is adapted.
- Capital, x and ascender heights were evened for screen use. The printed face
  is less regular.

## Lessons
- A page about a type is not always set in it. Read every label.
- Thicken outlines as vectors. Drawing to pixels and tracing again leaves
  facets on curves.
- Give a bold its own file, or the browser fakes one.
- CFF outlines want outer contours anticlockwise.
- Check letters in words and on one line, not only one at a time.
- Renderers hint, and can show flat spots that are not there. Judge a curve
  from the outline.
