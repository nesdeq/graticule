import sys
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).parent.parent
TTF, PROOFS, DOCS = ROOT / "fonts" / "ttf", ROOT / "proofs", ROOT / "documentation"
TEXT = [
    "The quick brown fox jumps over the lazy dog. 0123456789",
    "SPHINX OF BLACK QUARTZ, JUDGE MY VOW! Il1| O0o 5S 8B 2Z",
    "fn main() -> Result<(), Error> { let x = [1, 2]; x[0] += 1; }",
    "if (a != b && c <= d || !e) { return f(x) * 2 % 7 ^ ~mask; }",
    'git commit -m "fix: handle #42" && echo $HOME/path_to/file@v1.0',
]
SPECIMEN = [
    ("Light", "Light    300  Sphinx of black quartz, judge my vow"),
    ("Regular", "Regular  400  fn main() -> Result<(), Error> { }"),
    ("Medium", "Medium   500  0O 1lI| 5S 8B 2Z  != <= >= -> =>"),
    ("Bold", "Bold     700  42 ms  99.98 %  [ OK ]  /usr/bin"),
    ("Italic", "Italic        an oblique of ten degrees, no more"),
]


def face(style, size):
    return ImageFont.truetype(str(TTF / f"GraticuleMono-{style}.ttf"), size)


def sheet(style, columns, size):
    """Every glyph of the font on a grid."""
    chars = [chr(cp) for cp in sorted(TTFont(TTF / f"GraticuleMono-{style}.ttf").getBestCmap()) if cp > 32]
    step, line = round(size * 0.6), round(size * 1.3)
    rows = [chars[i : i + columns] for i in range(0, len(chars), columns)]
    img = Image.new("L", (step * columns + 40, line * len(rows) + 40), 255)
    draw = ImageDraw.Draw(img)
    for r, row in enumerate(rows):
        draw.text((20, 20 + r * line), "".join(row), font=face(style, size), fill=0)
    return img


def text(style, sizes):
    """Running text at terminal sizes, dark on light and light on dark."""
    height = sum(round(s * 1.3) * len(TEXT) + 20 for s in sizes) + 20
    img = Image.new("L", (round(max(sizes) * 0.6 * max(map(len, TEXT))) + 40, 2 * height), 255)
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, height, img.width, 2 * height], fill=24)
    for top, ink in ((0, 0), (height, 235)):
        y = top + 20
        for size in sizes:
            for line in TEXT:
                draw.text((20, y), line, font=face(style, size), fill=ink)
                y += round(size * 1.3)
            y += 20
    return img


def specimen():
    """Lead image of the README, at GitHub's social preview size: the name, then one line per style."""
    img = Image.new("L", (1280, 640), 24)
    draw = ImageDraw.Draw(img)
    draw.text((56, 24), "Graticule", font=face("Light", 150), fill=235)
    draw.text((56, 190), "Mono", font=face("Bold", 150), fill=235)
    for i, (style, line) in enumerate(SPECIMEN):
        draw.text((56, 378 + i * 46), line, font=face(style, 30), fill=235)
    return img


if __name__ == "__main__":
    PROOFS.mkdir(exist_ok=True)
    DOCS.mkdir(exist_ok=True)
    for path in sorted(TTF.glob("*.ttf")):
        style = path.stem.split("-")[1]
        if not sys.argv[1:] or style in sys.argv[1:]:
            sheet(style, 16, 120).save(PROOFS / f"{style}-glyphs.png")
            text(style, [26, 32, 44]).save(PROOFS / f"{style}-text.png")
    specimen().save(DOCS / "graticule-mono-monospace-font-specimen.png")
    sheet("Regular", 16, 120).save(DOCS / "graticule-mono-regular-character-set.png")
    text("Regular", [26, 32, 44]).save(DOCS / "graticule-mono-code-and-terminal-text.png")
