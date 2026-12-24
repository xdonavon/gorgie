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
  lowercase comes chiefly from a passage on Ronaldson and Binny in MacKellar's
  text settings. Those pages sit under "Ronaldson Series" but are labelled
  *Old Style No. 4* and *No. 8*; that they match the display roman, No. 72, is
  not established.
- Accents, several punctuation marks and the dashes are new drawings.
- Capital, x and ascender heights were evened for screen use. The printed face
  is less regular.

## Lessons
- A page about a type is not always set in it. Read every label.
- Thicken outlines as vectors. Drawing to pixels and tracing again leaves
  facets on curves.
- Give a bold its own file, or the browser fakes one.
- CFF outlines want outer contours anticlockwise.
- Check letters in words and on one line, not only one at a time.
