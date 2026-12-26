# Gorgie Old Style

A free revival of Ronaldson Old Style (MacKellar, Smiths & Jordan, Philadelphia,
1884), named for Gorgie, outside Edinburgh, where James Ronaldson was born.

It was drawn from printed pages only. No digital revival was opened, traced or
measured. No rights are reserved: use it, change it, sell what you make with it.

Made by Donavon Smallwood in collaboration with Claude.

**Still in progress.** Gorgie is updated as new historical documents are found,
and as letters and spacing are corrected. Expect the shapes to change.

![Specimen](images/specimen.png)

## Use it

On a website, one line in your CSS:

```css
@import url("https://cdn.jsdelivr.net/gh/xdonavon/gorgie@main/gorgie.css");
```

`@import` goes at the very top of the file. If you would rather not, paste the
contents of [`gorgie.css`](gorgie.css) anywhere in it. Then:

```html
<div class="gorgie">Regular</div>
<div class="gorgie-light">Light</div>
```

For the desktop, install the `.otf` files in [`fonts/`](fonts).

| style | weight | |
|---|---|---|
| Light | 300 | closest to the printed page |
| Regular | 400 | heavier, for screens |
| Bold | 700 | |
| Italic | 400 | |

## Glyphs

[The full chart](images/glyph-chart.png). Old-style figures, and accented
letters for Western European use.

Not yet drawn: `! ? ( )` and most symbols (`# % * + / = @`).

## Notes

**1.006**

- The `$` redrawn after a 1907 *Lard Machinery* advertising page: two thin
  slanted strokes through a small `S` with ball ends. The print is very small,
  so the outline is our own drawing, and its tilt is set by eye. The italic is
  adapted from it.

**1.005**

- A roman `&`, adapted from the italic one in the footer of the MacKellar pages:
  stood upright, narrowed, and weighted for each roman. It is not a historical
  roman, and will give way to one if it is found.

**1.004**

- Roman letters spaced one by one against MacKellar's 10 and 11 pt Ronaldson:
  tighter after `f` and `r`, roomier after `a`, `h` and `n`.
- A little more room in `gi` and `rt`.
- A fuller, taller head on the `i`, to stand level with the `v`.

**1.003**

- A `ct` ligature in all four styles, after MacKellar, p. 113. It is on by
  default; CSS `letter-spacing` turns it off.
- The italic `ct` is the italic `c` and `t` with one connecting stroke, drawn
  after the print and smoothed.
- Roman `t`: the crossbar is level and round at its end. The tails of `t` and
  `c` are blunted at the tip.
- Italic `t`: a straighter stem, a rounder foot and crossbar end.

## Spacing

The starting fit follows the rhythm of two well-spaced text faces, Liberation
Serif (the metrics of Times New Roman) and Gelasio (the metrics of Georgia),
measured on Gorgie's own shapes. No outlines are taken from either. The roman
lowercase was then adjusted against the printed gaps in MacKellar, p. 112, and
a few pairs by eye. The italic has not yet been checked against the page.

## Sources

- American Type Founders, *Handy Specimen Book*, 1897, pp. 74–75 (*Old Style
  No. 72*, roman and italic)
- American Type Founders, specimen book, pp. 76–78
- American Type Founders, *Desk Book of Type Specimens*, pp. 488–489
- MacKellar, Smiths & Jordan, specimen book, 1892, and its "Ronaldson Series"
  text settings; p. 112 for spacing and
  p. 113 for the `ct` ligature
- A page of machinery advertising, 1907
- Other period specimen pages, for checking

What is historical and what is not is set out in [FINDINGS.md](FINDINGS.md).

## The method

[`src/`](src) holds the working code. [`.claude/skills/`](.claude/skills)
holds the procedure, so that someone else can do this for another lost face:

- [`revive-a-face`](.claude/skills/revive-a-face/SKILL.md): from printed
  references to a released font.
- [`beautify`](.claude/skills/beautify/SKILL.md): redrawing rough shapes.

## Licence

[CC0 1.0](LICENSE). The tracing script depends on `potracer`, which is GPL and
is not included.
