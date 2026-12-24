"""Builds the PrintSans-*.ttf fonts used by excel-to-pdf v19.2.

PrintSans = Liberation Sans, with every original glyph and width untouched,
plus symbols it lacks (rupee, ticks, boxes, diameter, warning sign, ...)
copied from the Noto fonts. All sources are SIL OFL 1.1.

  pip install fonttools
  npm i @expo-google-fonts/noto-sans @expo-google-fonts/noto-sans-math \
        @expo-google-fonts/noto-sans-symbols @expo-google-fonts/noto-sans-symbols-2
  python3 build-print-fonts.py <path to node_modules/@expo-google-fonts>
"""
import sys
from pathlib import Path
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

HERE, NOTO = Path(__file__).parent, Path(sys.argv[1])
RANGES = [(0x2010, 0x205E), (0x2070, 0x209F), (0x20A0, 0x20C0), (0x2100, 0x23FF),
          (0x2460, 0x27BF), (0x2900, 0x297F), (0x2B00, 0x2BFF)]
# Characters no source font has, shown with the closest text-style symbol.
LOOKALIKE = {0x2705: 0x2714, 0x274C: 0x2718}
ZERO_WIDTH = [0x200C, 0x200D, 0x2060, 0xFE0E, 0xFE0F, 0xFEFF]


def noto(folder, name, weight):
    return TTFont(NOTO / folder / weight / f"{name}_{weight}.ttf")


def build(style, bold):
    font = TTFont(HERE / f"LiberationSans-{style}.ttf")
    w = "700Bold" if bold else "400Regular"
    sources = [noto("noto-sans", "NotoSans", w),
               noto("noto-sans-symbols-2", "NotoSansSymbols2", "400Regular"),
               noto("noto-sans-symbols", "NotoSansSymbols", w),
               noto("noto-sans-math", "NotoSansMath", "400Regular")]
    cmap, glyf, hmtx = font.getBestCmap(), font["glyf"], font["hmtx"]
    have, added = set(cmap), {}

    def add(code, glyph, width):
        name = f"sym{code:04X}"
        glyf[name] = glyph
        hmtx[name] = (width, getattr(glyph, "xMin", 0) or 0)
        added[code] = name

    def copy(code, frm):
        for src in sources:
            g = src.getBestCmap().get(frm)
            if not g:
                continue
            k = font["head"].unitsPerEm / src["head"].unitsPerEm
            glyphs, rec, pen = src.getGlyphSet(), None, TTGlyphPen(None)
            rec = DecomposingRecordingPen(glyphs)
            glyphs[g].draw(rec)
            rec.replay(TransformPen(pen, (k, 0, 0, k, 0, 0)))
            glyph = pen.glyph()
            glyph.recalcBounds(glyf)
            add(code, glyph, round(src["hmtx"][g][0] * k))
            return

    for lo, hi in RANGES:
        for code in range(lo, hi + 1):
            if code not in have:
                copy(code, LOOKALIKE.get(code, code))
    empty = lambda: TTGlyphPen(None).glyph()
    for code in ZERO_WIDTH:
        if code not in have:
            add(code, empty(), 0)
    if 0x09 not in have:
        add(0x09, empty(), hmtx[cmap[0x20]][0])

    for table in font["cmap"].tables:
        if table.isUnicode():
            table.cmap.update(added)
    for tag in ("hdmx", "LTSH", "VDMX", "DSIG"):  # per-glyph caches, now stale
        if tag in font:
            del font[tag]
    for rec in list(font["name"].names):
        if rec.nameID in (1, 3, 4, 6, 7, 16, 18):
            text = rec.toUnicode().replace("Liberation Sans", "Print Sans").replace("LiberationSans", "PrintSans")
            if rec.nameID == 7 or "Liberation" in text:
                font["name"].removeNames(nameID=rec.nameID)
            else:
                rec.string = text
    font.save(HERE / f"PrintSans-{style}.ttf")
    print(style, "added", len(added))


for style, bold in (("Regular", 0), ("Bold", 1), ("Italic", 0), ("BoldItalic", 1)):
    build(style, bold)
