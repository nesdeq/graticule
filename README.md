# Graticule Mono: an open-source monospaced typeface for code, terminals and interfaces

**Graticule Mono** is a free, **open-source monospaced font** for **code editors, terminals and user interfaces**. Four weights, each with an oblique, as **TTF and WOFF2**, under the **SIL Open Font License**. It is a **parametric typeface**: every letter is computed by a Python program from one pen and one curve, so the whole family is redrawn by changing a number.

![Graticule Mono, an open-source monospaced coding font, in Light, Regular, Medium, Bold and Italic](documentation/graticule-mono-monospace-font-specimen.png)

Most monospaced typefaces are apologies. They apologise for the grid, for the terminal, for the indignity of an `i` and an `m` being issued the same width, and they do it with slab serifs, with ligatures, with charm. Graticule Mono does not apologise. It considers the grid the only honest thing on your screen and conducts itself accordingly.

A graticule is the lattice etched into the glass of an oscilloscope: the fixed ruling against which a signal is read. That is the brief. It is also the whole of the brief.

## Provenance

Two typefaces were in the room while this one was drawn. Neither was copied from.

**Raleway** lent a manner: one unhurried stroke, apexes that arrive at a point because they intend to, apertures left open as a courtesy.

**Berkeley Mono** lent a climate: the control panel, the machine-readable form, the settled conviction that a zero and a capital O are separate facts and ought to look it.

Nothing was traced, imported or interpolated from either. There is not a single drawn outline in this repository. There are skeletons, and there is a pen that walks them, and the family is whatever follows.

## Doctrine

1. **One pen.** Every glyph is the path of a single elliptical nib, a tenth finer on the horizontal than on the vertical. Contrast beyond that is an affectation.
2. **One curve.** Every round is the same superellipse, squareness 0.67, which places it between the circle (0.5523) and the square (1), and rather closer to good taste than either. Lowercase bowls stay nearly round. Capitals and figures stand taller and so go straight-sided of their own accord.
3. **Terminals are cut on the grid.** Level or plumb, never at whatever angle the stroke happened to be travelling. You will notice it in `c`, `e` and `s` before you can say why.
4. **The cell is 1:2.** Advance 600, line 1200, on an em of 1000. Not approximately.
5. **Nothing is ambiguous.** The zero is slashed. `1`, `l`, `I` and `|` have been introduced to one another and told to keep their distance.
6. **No ligatures.** An arrow is a hyphen followed by a greater-than sign. We see no reason to lie to you about it.
7. **No hinting.** The outlines are correct. Screens that require assistance are not our concern.

## The family

| Style | Weight | Stem |
|---|---|---|
| Light | 300 | 56 |
| Regular | 400 | 72 |
| Medium | 500 | 88 |
| Bold | 700 | 112 |

Each weight has an italic: an oblique of ten degrees, pivoted on the operator axis so that brackets stay where you left them. A true italic in a fixed pitch is a costume.

228 characters per style: ASCII, Latin-1, the Windows-1252 typographic set, four arrows and the comparison signs, for those who know what they mean. Box drawing is absent. A competent terminal draws its own.

![The full character set of Graticule Mono Regular: ASCII, Latin-1 accented letters, punctuation, currency, arrows](documentation/graticule-mono-regular-character-set.png)

![Graticule Mono Regular as a programming and terminal font: code and shell text at three sizes, dark on light and light on dark](documentation/graticule-mono-code-and-terminal-text.png)

## Download and install

Take the zip from the latest [release](../../releases), or the files in `fonts/ttf` (desktop) and `fonts/webfonts` (web).

| System | Install |
|---|---|
| macOS | `cp fonts/ttf/*.ttf ~/Library/Fonts/` |
| Linux | `mkdir -p ~/.local/share/fonts && cp fonts/ttf/*.ttf ~/.local/share/fonts/ && fc-cache -f` |
| Windows | select the `.ttf` files, right-click, Install |

## Use

Ghostty:

```
font-family = Graticule Mono
```

Ghostty with Medium as the regular weight and the real Bold for bold:

```
font-family = Graticule Mono
font-style = Medium
font-style-italic = Medium Italic
```

Visual Studio Code, editor and integrated terminal (`settings.json`):

```json
{
  "editor.fontFamily": "'Graticule Mono', monospace",
  "terminal.integrated.fontFamily": "'Graticule Mono', monospace"
}
```

A web page:

```css
@font-face {
  font-family: "Graticule Mono";
  src: url("GraticuleMono-Regular.woff2") format("woff2");
  font-weight: 400;
}

code, pre {
  font-family: "Graticule Mono", monospace;
}
```

## Building

The letterforms live in `sources/glyphs.py`. The pen lives in `sources/geometry.py`. Change a constant and the entire family reconsiders its position, in eight styles, in about a second. We remain surprised this is not how everyone does it.

```
uv venv --python 3.13
uv pip install -r requirements.txt
.venv/bin/python sources/build.py
.venv/bin/python scripts/proof.py
```

`build.py` writes `fonts/`. `proof.py` writes a glyph sheet and a text sheet per style to `proofs/` and refreshes the images in `documentation/`.

## FAQ

**Is Graticule Mono free for commercial use?** Yes. The SIL Open Font License allows personal and commercial use, embedding, modification and redistribution. It forbids one thing: selling the fonts by themselves.

**Does it have programming ligatures?** No. `->` is two characters and looks like two characters.

**Is it a Nerd Font? Does it have Powerline or icon glyphs?** No. Box drawing, block elements and Powerline shapes are left to the terminal. Ghostty, for one, draws its own.

**Is there a variable font?** No. There are four static weights, each drawn at its own stem width and not interpolated from its neighbours.

**Which languages does it cover?** Those written with ASCII and Latin-1: English and the Western European languages. There is no Greek and no Cyrillic.

**Is it hinted?** No.

**Can I use it on a website?** Yes. The WOFF2 files are in `fonts/webfonts`.

**Can I change it?** That is rather the point. The license permits it and the build takes about a second.

## License

This Font Software is licensed under the SIL Open Font License, Version 1.1. This license is available with a FAQ at https://openfontlicense.org

You may use it, study it, modify it and redistribute it. You may not sell it by itself, and you may not improve it without our noticing.
