import math
import sys
from pathlib import Path

import pathops
from fontTools.agl import UV2AGL
from fontTools.fontBuilder import FontBuilder
from fontTools.misc.timeTools import timestampNow
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables.O_S_2f_2 import Panose

from glyphs import CAP, GLYPHS, XH, Face, W, notdef

FAMILY = "Graticule Mono"
VERSION = (1, 0, 1)
FONT_VERSION = f"{VERSION[0]}.{VERSION[1] * 100 + VERSION[2]:03d}"  # OpenType wants major.minor: 1.0.1 is 1.001
COPYRIGHT = "Copyright 2026 The Graticule Mono Project Authors"
LICENSE = (
    "This Font Software is licensed under the SIL Open Font License, Version 1.1. "
    "This license is available with a FAQ at: https://openfontlicense.org"
)
WEIGHTS = {"Light": (300, 56), "Regular": (400, 72), "Medium": (500, 88), "Bold": (700, 112)}
ITALIC_ANGLE = 10
ASCENT, DESCENT = 960, -240  # 1200 line: twice the advance
FONTS = Path(__file__).parent.parent / "fonts"


def outline(shape):
    pen = TTGlyphPen(None)
    if shape is not None:
        pathops.simplify(shape.path, clockwise=True).draw(Cu2QuPen(pen, max_err=0.5))
    return pen.glyph()


def build(weight, italic):
    weight_class, stem = WEIGHTS[weight]
    face = Face(stem, math.tan(math.radians(ITALIC_ANGLE)) if italic else 0.0)
    names = {cp: UV2AGL.get(cp, f"uni{cp:04X}") for cp in sorted(GLYPHS)}
    glyphs = {".notdef": outline(notdef(face))}
    glyphs.update({names[cp]: outline(GLYPHS[cp](face)) for cp in names})

    linked = weight in ("Regular", "Bold")
    style = " ".join(part for part in (weight if weight != "Regular" else "", "Italic" if italic else "") if part) or "Regular"
    linked_style = style if linked else ("Italic" if italic else "Regular")
    ps_name = f"{FAMILY.replace(' ', '')}-{style.replace(' ', '')}"
    name_strings = {
        "copyright": COPYRIGHT,
        "familyName": FAMILY if linked else f"{FAMILY} {weight}",
        "styleName": linked_style,
        "uniqueFontIdentifier": f"{FONT_VERSION};{ps_name}",
        "fullName": f"{FAMILY} {style}",
        "version": f"Version {FONT_VERSION}",
        "psName": ps_name,
        "licenseDescription": LICENSE,
        "licenseInfoURL": "https://openfontlicense.org",
    }
    if not linked:
        name_strings.update(typographicFamily=FAMILY, typographicSubfamily=style)

    bold = weight == "Bold"
    selection = (1 if italic else 0) | (32 if bold else 0) | (0 if italic or bold else 64) | 128
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(list(glyphs))
    fb.setupCharacterMap(names)
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics({name: (W, glyphs[name].xMin if glyphs[name].numberOfContours else 0) for name in glyphs})
    fb.setupHorizontalHeader(
        ascent=ASCENT,
        descent=DESCENT,
        lineGap=0,
        caretSlopeRise=1000 if italic else 1,
        caretSlopeRun=round(1000 * face.slant),
    )
    fb.setupNameTable(name_strings)
    fb.setupOS2(
        version=4,
        usWeightClass=weight_class,
        fsSelection=selection,
        sTypoAscender=ASCENT,
        sTypoDescender=DESCENT,
        sTypoLineGap=0,
        usWinAscent=ASCENT,
        usWinDescent=-DESCENT,
        sxHeight=XH,
        sCapHeight=CAP,
        xAvgCharWidth=W,
        panose=Panose(bFamilyType=2, bProportion=9),
    )
    fb.setupPost(
        isFixedPitch=1,
        italicAngle=-ITALIC_ANGLE if italic else 0,
        underlinePosition=-110,
        underlineThickness=round(2 * face.b),
    )
    stamp = timestampNow()
    fb.setupHead(
        macStyle=(1 if bold else 0) | (2 if italic else 0),
        fontRevision=float(FONT_VERSION),
        created=stamp,
        modified=stamp,
    )
    fb.font["OS/2"].recalcUnicodeRanges(fb.font)
    fb.font["OS/2"].recalcCodePageRanges(fb.font)
    for folder, flavor in (("ttf", None), ("webfonts", "woff2")):
        (FONTS / folder).mkdir(parents=True, exist_ok=True)
        fb.font.flavor = flavor
        fb.font.save(FONTS / folder / f"{ps_name}.{flavor or 'ttf'}")
    return ps_name


if __name__ == "__main__":
    for weight in sys.argv[1:] or WEIGHTS:
        for italic in (False, True):
            print(build(weight, italic))
