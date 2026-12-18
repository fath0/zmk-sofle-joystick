#!/usr/bin/env python3
"""Generate src/nice_view/art.c for the right-hand nice!view.

Draw each image upright in portrait, 68 px wide x 140 px tall. The script
rotates it 90 degrees clockwise (the screen draws the art rotated), turns it
into 1-bit black and white, and writes an LVGL 9 I1 image per input file.

    python3 scripts/nice_view_art.py art/one.png art/two.png
    python3 scripts/nice_view_art.py --placeholder

Light pixels become the screen's background colour and dark pixels its
foreground colour, so CONFIG_NICE_VIEW_WIDGET_INVERTED still inverts the art.
Greys are dithered unless --threshold is given. Use --invert to swap black and
white in the art only, if it shows up as a negative on the screen. With several images, one is
picked at random on each boot. PNG input needs Pillow (pip install pillow);
--placeholder does not.
"""

import argparse
import re
import sys
from pathlib import Path

PORTRAIT_W, PORTRAIT_H = 68, 140
STORED_W, STORED_H = PORTRAIT_H, PORTRAIT_W  # 140 x 68 after rotating
STRIDE = (STORED_W + 7) // 8
OUT = Path(__file__).resolve().parent.parent / "src" / "nice_view" / "art.c"


def placeholder():
    """Portrait test card: border, orientation block at the top-left corner,
    and tick marks every 10 px down the left edge (long ones every 50 px)
    to show how much of the image the status area covers."""
    px = [[1] * PORTRAIT_W for _ in range(PORTRAIT_H)]  # 1 = background
    for y in range(PORTRAIT_H):
        for x in range(PORTRAIT_W):
            if x in (0, PORTRAIT_W - 1) or y in (0, PORTRAIT_H - 1):
                px[y][x] = 0
    for y in range(3, 15):
        for x in range(3, 15):
            px[y][x] = 0
    for y in range(10, PORTRAIT_H - 1, 10):
        for x in range(1, 13 if y % 50 == 0 else 7):
            px[y][x] = 0
    for i in range(PORTRAIT_H):  # diagonals across the whole card
        for x in (i * (PORTRAIT_W - 1) // (PORTRAIT_H - 1),
                  (PORTRAIT_W - 1) - i * (PORTRAIT_W - 1) // (PORTRAIT_H - 1)):
            px[i][x] = 0
    return px


def load_png(path, threshold):
    try:
        from PIL import Image
    except ImportError:
        sys.exit("Pillow is needed to read images: pip install pillow")
    img = Image.open(path)
    if img.size != (PORTRAIT_W, PORTRAIT_H):
        sys.exit(f"{path}: is {img.size[0]}x{img.size[1]}, needs to be "
                 f"{PORTRAIT_W}x{PORTRAIT_H} (portrait)")
    if img.mode in ("RGBA", "LA", "P"):
        rgba = img.convert("RGBA")
        bg = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        img = Image.alpha_composite(bg, rgba)  # transparent -> background
    grey = img.convert("L")
    if threshold is None:
        mono = grey.convert("1")  # Floyd-Steinberg dither
    else:
        mono = grey.point(lambda v: 255 if v >= threshold else 0).convert("1", dither=0)
    return [[1 if mono.getpixel((x, y)) else 0 for x in range(PORTRAIT_W)]
            for y in range(PORTRAIT_H)]


def rotate_cw(px):
    """Portrait (68x140) -> stored landscape (140x68), rotated 90 deg clockwise."""
    return [[px[PORTRAIT_H - 1 - x][y] for x in range(STORED_W)] for y in range(STORED_H)]


def pack(stored):
    data = []
    for row in stored:
        for b in range(STRIDE):
            byte = 0
            for bit in range(8):
                x = b * 8 + bit
                if x < STORED_W and row[x]:
                    byte |= 0x80 >> bit
            data.append(byte)
    return data


def c_image(name, data):
    lines = []
    for i in range(0, len(data), 15):
        lines.append("        " + ", ".join(f"0x{v:02x}" for v in data[i:i + 15]) + ",")
    body = "\n".join(lines)
    return f"""static const LV_ATTRIBUTE_MEM_ALIGN LV_ATTRIBUTE_LARGE_CONST uint8_t {name}_map[] = {{
#if CONFIG_NICE_VIEW_WIDGET_INVERTED
        0xff, 0xff, 0xff, 0xff, /*Color of index 0*/
        0x00, 0x00, 0x00, 0xff, /*Color of index 1*/
#else
        0x00, 0x00, 0x00, 0xff, /*Color of index 0*/
        0xff, 0xff, 0xff, 0xff, /*Color of index 1*/
#endif

{body}
}};

static const lv_image_dsc_t {name} = {{
    .header.cf = LV_COLOR_FORMAT_I1,
    .header.w = {STORED_W},
    .header.h = {STORED_H},
    .data_size = {8 + len(data)},
    .data = {name}_map,
}};
"""


def c_name(path):
    stem = re.sub(r"[^0-9a-zA-Z_]", "_", Path(path).stem).lower()
    return f"art_{stem}" if not stem[:1].isalpha() else stem


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("images", nargs="*", help="portrait 68x140 images")
    ap.add_argument("--placeholder", action="store_true", help="write the test card")
    ap.add_argument("--threshold", type=int, metavar="0-255",
                    help="hard black/white cut-off instead of dithering")
    ap.add_argument("--invert", action="store_true",
                    help="swap black and white in the art")
    ap.add_argument("-o", "--output", type=Path, default=OUT)
    args = ap.parse_args()
    if args.placeholder == bool(args.images):
        ap.error("give either image files or --placeholder")

    if args.placeholder:
        images = [("placeholder", placeholder())]
        source = "scripts/nice_view_art.py --placeholder"
    else:
        images = [(c_name(p), load_png(p, args.threshold)) for p in args.images]
        names = [n for n, _ in images]
        if len(set(names)) != len(names):
            sys.exit("two images map to the same C name; rename one of the files")
        source = "scripts/nice_view_art.py " + " ".join(Path(p).name for p in args.images)

    if args.invert:
        images = [(n, [[1 - v for v in row] for row in px]) for n, px in images]
        source += " --invert"

    out = [f"""/*
 * Generated by {source}
 * Regenerate with that script rather than editing by hand.
 * SPDX-License-Identifier: MIT
 */

#include <zephyr/sys/util.h>
#include <lvgl.h>

#include "art.h"

#ifndef LV_ATTRIBUTE_MEM_ALIGN
#define LV_ATTRIBUTE_MEM_ALIGN
#endif
"""]
    for name, px in images:
        out.append(c_image(name, pack(rotate_cw(px))))
    refs = ", ".join(f"&{n}" for n, _ in images)
    out.append(f"const lv_image_dsc_t *const eyelash_art[] = {{{refs}}};\n"
               f"const size_t eyelash_art_count = ARRAY_SIZE(eyelash_art);\n")
    args.output.write_text("\n".join(out))
    print(f"wrote {args.output} ({len(images)} image{'s' if len(images) > 1 else ''})")


if __name__ == "__main__":
    main()
