#!/usr/bin/env -S fontforge -script
"""
Build web fonts (EOT, TTF, WOFF, WOFF2, SVG) from single-colour SVG icons.

Run it with FontForge's own Python interpreter:

    fontforge -script fonts/build_webfont.py
    fontforge -script fonts/build_webfont.py omsys      # build only one font

(or, thanks to the shebang above, simply:  ./fonts/build_webfont.py omsys)

Everything is driven by the CONFIG list below -- that is the only part you
normally need to edit. Each entry turns one SVG icon into one icon font and
writes the five output files straight into the given folder (no subfolder).

Internal conventions (ours, not IcoMoon's)
------------------------------------------
* em square ........ 1024 units, ascent 960, descent 64  (ascent + descent == em)
* icon sizing ...... the icon is scaled so its longest side fills 90% of the
                      em and is centred on the em box
* space glyph ...... U+0020 is always added (blank, half-em advance)
* icon codepoints .. Unicode Private Use Area, starting at U+E900 and assigned
                      in order below (each icon gets its own codepoint)
* glyph names ...... "<font>-icon"

The script is idempotent: re-running simply overwrites the generated files.
The `backup/` folders are never touched.
"""

from __future__ import annotations

import os
import struct
import sys

import fontforge

# ---------------------------------------------------------------------------
# Convention constants
# ---------------------------------------------------------------------------
EM = 1024           # units per em
ASCENT = 960        # above baseline
DESCENT = 64        # below baseline (FontForge wants this positive)
ICON_FILL = 0.90    # icon fills 90% of the em box

# Formats FontForge can write directly.
NATIVE_FORMATS = ("ttf", "woff", "woff2", "svg")
# Everything we ship, in the order printed. EOT is assembled from the TTF
# afterwards (FontForge's own ".eot" export is not a real EOT file).
FORMATS = ("ttf", "woff", "woff2", "eot", "svg")

# ---------------------------------------------------------------------------
# CONFIG -- one entry per font. Edit / add entries here.
# ---------------------------------------------------------------------------
CONFIG = [
    {
        "name": "omsys",
        "svg": "img/omsys_graphics/omsys_icon.svg",
        "outdir": "fonts/omsys_fonts",
        "basename": "omsys",            # -> omsys.ttf, omsys.woff, ...
        "family": "omsys",              # CSS font-family name
        "style": "Regular",
        "codepoint": 0xE900,            # private-use codepoint
        "glyphname": "omsys-icon",
    },
    {
        "name": "sam-ai",
        "svg": "img/sam_imgs/sam-ai-logo.svg",
        "outdir": "fonts/sam_fonts",
        "basename": "samai",            # -> samai.ttf, samai.woff, ...
        "family": "sam-ai",
        "style": "Regular",
        "codepoint": 0xE901,
        "glyphname": "sam-ai-icon",
    },
]

# Shared metadata for every font we build.
VERSION = "1.0"
COPYRIGHT = "Copyright (c) 2026 Olga Moreira. All rights reserved."
DESIGNER = "Olga Moreira"
LICENSE = "MIT"
LICENSE_URL = "https://opensource.org/licenses/MIT"


def script_path():
    """Absolute path of this script, however it was invoked."""
    for candidate in (globals().get("__file__"), sys.argv[0] if sys.argv else None):
        if candidate and candidate.endswith(".py"):
            return os.path.abspath(candidate)
    raise SystemExit("error: cannot determine the script location")


def project_root():
    """.../omsys_website  (the parent of the folder holding this script)."""
    return os.path.dirname(os.path.dirname(script_path()))


def build_eot(ttf_path, eot_path):
    """Assemble a real Embedded OpenType file from a TrueType font.

    FontForge's ``.eot`` export is actually a Type 1 font, so we build the EOT
    container ourselves: an uncompressed EOT (version 0x00020001) is just a
    header, four UTF-16 name strings and the raw TrueType data appended.
    """
    from fontTools.ttLib import TTFont

    with open(ttf_path, "rb") as handle:
        ttf = handle.read()

    ttf_font = TTFont(ttf_path)
    os2 = ttf_font["OS/2"]
    head = ttf_font["head"]
    name = ttf_font["name"]

    def name_str(name_id):
        record = name.getName(name_id, 3, 1, 0x409) or name.getName(name_id, 1, 0, 0)
        return str(record) if record else ""

    def panose_bytes():
        fields = ("bFamilyType", "bSerifStyle", "bWeight", "bProportion",
                  "bContrast", "bStrokeVariation", "bArmStyle", "bLetterForm",
                  "bMidline", "bXHeight")
        try:
            return bytes(int(getattr(os2.panose, f)) for f in fields)
        except Exception:
            return b"\x00" * 10

    names = [name_str(1).encode("utf-16-le"), name_str(2).encode("utf-16-le"),
             name_str(5).encode("utf-16-le"), name_str(4).encode("utf-16-le")]
    family, style, version, fullname = names

    italic = 1 if (os2.fsSelection & 0x01) else 0

    header = struct.pack("<III", 0, 0, 0x00020001)      # EOTSize/FontDataSize patched below
    header += struct.pack("<I", 0)                      # Flags
    header += panose_bytes()                            # FontPANOSE[10]
    header += struct.pack("<BB", 0x01, italic)          # Charset, Italic
    header += struct.pack("<I", os2.usWeightClass)      # Weight
    header += struct.pack("<H", os2.fsType)             # fsType
    header += struct.pack("<H", 0x504C)                 # MagicNumber
    header += struct.pack("<IIII", os2.ulUnicodeRange1, os2.ulUnicodeRange2,
                          os2.ulUnicodeRange3, os2.ulUnicodeRange4)
    header += struct.pack("<II", getattr(os2, "ulCodePageRange1", 0),
                          getattr(os2, "ulCodePageRange2", 0))
    header += struct.pack("<I", head.checkSumAdjustment)
    header += struct.pack("<IIII", 0, 0, 0, 0)          # Reserved1..4
    header += struct.pack("<H", 0)                      # Padding1

    body = struct.pack("<H", len(family)) + family      # FamilyNameSize + data
    for chunk in (style, version, fullname):            # PaddingN + Size + data
        body += struct.pack("<HH", 0, len(chunk)) + chunk
    body += struct.pack("<HH", 0, 0)                    # Padding5 + RootStringSize

    eot = header + body + ttf
    eot = struct.pack("<II", len(eot), len(ttf)) + eot[8:]   # patch the two sizes
    with open(eot_path, "wb") as handle:
        handle.write(eot)


def build(cfg):
    """Turn one SVG into one icon font, generating all output formats."""
    root = project_root()
    svg_path = os.path.join(root, cfg["svg"])
    outdir = os.path.join(root, cfg["outdir"])

    if not os.path.isfile(svg_path):
        raise SystemExit(f"error: source SVG not found: {svg_path}")
    os.makedirs(outdir, exist_ok=True)

    # --- create the font and set its metrics + names --------------------
    font = fontforge.font()
    font.em = EM
    font.ascent = ASCENT
    font.descent = DESCENT
    # Identifiers. A family name may contain "-" (e.g. "sam-ai"), so the
    # PostScript name is set separately and the SubFamily pinned explicitly.
    font.fontname = f'{cfg["basename"]}-{cfg["style"]}'   # PostScript name
    font.familyname = cfg["family"]
    font.fullname = f'{cfg["family"]} {cfg["style"]}'
    font.version = VERSION
    font.copyright = COPYRIGHT
    font.encoding = "UnicodeBMP"
    for key, value in (("SubFamily", cfg["style"]), ("Designer", DESIGNER),
                       ("License", LICENSE), ("License URL", LICENSE_URL)):
        try:
            font.appendSFNTName("English (US)", key, value)
        except Exception:
            pass  # older FontForge builds may not know every name id

    # Lock the vertical metrics to the em box so both fonts render the same.
    # The "*_add" flags default to on and would offset these values.
    font.hhea_ascent_add = font.hhea_descent_add = False
    font.os2_typoascent_add = font.os2_typodescent_add = False
    font.os2_winascent_add = font.os2_windescent_add = False
    font.hhea_ascent = ASCENT
    font.hhea_descent = -DESCENT
    font.os2_typoascent = ASCENT
    font.os2_typodescent = -DESCENT
    font.os2_typolinegap = 0
    font.os2_winascent = ASCENT
    font.os2_windescent = DESCENT

    # --- blank space glyph ---------------------------------------------
    space = font.createChar(0x20, "space")
    space.width = EM // 2

    # --- the icon glyph -------------------------------------------------
    glyph = font.createChar(cfg["codepoint"], cfg["glyphname"])
    glyph.importOutlines(svg_path)

    # FontForge fits the SVG to the em box; rescale/centre so every icon is
    # consistently sized and positioned within the em.
    xmin, ymin, xmax, ymax = glyph.boundingBox()
    width = xmax - xmin
    height = ymax - ymin
    if width <= 0 or height <= 0:
        raise SystemExit(f'error: {cfg["svg"]} produced an empty outline')

    scale = (ICON_FILL * EM) / max(width, height)
    tx = EM / 2.0 - scale * (xmin + xmax) / 2.0          # centre horizontally
    ty = (ASCENT - DESCENT) / 2.0 - scale * (ymin + ymax) / 2.0  # centre vertically
    glyph.transform((scale, 0, 0, scale, tx, ty))
    glyph.width = EM
    glyph.round()

    # --- generate every format -----------------------------------------
    base = os.path.join(outdir, cfg["basename"])
    written = []
    for ext in NATIVE_FORMATS:
        out = f"{base}.{ext}"
        font.generate(out)
        written.append(out)
    font.close()

    # EOT is assembled from the TTF, because FontForge cannot emit a real one.
    eot = f"{base}.eot"
    build_eot(f"{base}.ttf", eot)
    written.append(eot)

    return written


def main(argv):
    wanted = {a for a in argv if not a.startswith("-")}
    targets = [c for c in CONFIG if not wanted or c["name"] in wanted]
    if wanted and not targets:
        names = ", ".join(c["name"] for c in CONFIG)
        raise SystemExit(f"error: unknown font(s): {sorted(wanted)} (available: {names})")

    for cfg in targets:
        outputs = build(cfg)
        rel = os.path.relpath(outputs[0], project_root())
        print(f'built "{cfg["name"]}" -> {os.path.dirname(rel)}/ '
              f'({", ".join(FORMATS)})')

    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
