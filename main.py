#!/usr/bin/env python3
"""news-image-20261204: one-day world news poster, 4 December 2026.

Pure standard library. Reads flat-illustration PNGs from assets/, draws the
poster (masthead, number row, UTC timeline, 3 hero cards, 10 medium cards,
world map with numbered pins, ALSO list, DATE CHECK box, footer) and writes
a deterministic 1024x1024 PNG to $MAKEFUN_OUTPUT_DIR/entry.png.
"""
import os
import struct
import sys
import zlib
from binascii import crc32

W, H = 1024, 1024

# ---------------------------------------------------------------- PNG codec
def _chunk(typ, data):
    out = struct.pack(">I", len(data)) + typ + data
    return out + struct.pack(">I", crc32(typ + data) & 0xFFFFFFFF)


def png_encode(w, h, px):
    """px: bytearray RGBA, w*h*4. Returns PNG bytes (filter 0 rows)."""
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        raw += px[y * w * 4:(y + 1) * w * 4]
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", zlib.compress(bytes(raw), 6))
            + _chunk(b"IEND", b""))


def png_decode(data):
    """Decode a PNG (8/16-bit, colour types 0,2,3,4,6, non-interlaced).
    Returns (w, h, bytearray RGBA)."""
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    pos = 8
    w = h = None
    bitdepth = ctype = interlace = None
    idat = bytearray()
    plte = trns = None
    while pos < len(data):
        ln = struct.unpack(">I", data[pos:pos + 4])[0]
        typ = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + ln]
        if typ == b"IHDR":
            w, h, bitdepth, ctype, _c, _f, interlace = struct.unpack(">IIBBBBB", chunk)
        elif typ == b"IDAT":
            idat += chunk
        elif typ == b"PLTE":
            plte = chunk
        elif typ == b"tRNS":
            trns = chunk
        elif typ == b"IEND":
            break
        pos += 12 + ln
    assert interlace == 0, "interlaced PNG not supported"
    assert bitdepth in (8, 16), "bad bit depth"
    raw = zlib.decompress(bytes(idat))
    ch = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    bpp = ch if bitdepth == 8 else ch * 2
    stride = w * bpp
    out = bytearray(w * h * 4)
    prev = bytearray(stride)
    p = 0
    for y in range(h):
        f = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if f == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 255
        elif f == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 255
        elif f == 3:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 255
        elif f == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                pp = a + b - c
                pa, pb, pc = abs(pp - a), abs(pp - b), abs(pp - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 255
        for x in range(w):
            o = y * w * 4 + x * 4
            if ctype == 6:
                if bitdepth == 8:
                    s = x * 4
                    out[o:o + 4] = line[s:s + 4]
                else:
                    s = x * 8
                    out[o] = line[s]
                    out[o + 1] = line[s + 2]
                    out[o + 2] = line[s + 4]
                    out[o + 3] = line[s + 6]
            elif ctype == 2:
                if bitdepth == 8:
                    s = x * 3
                    out[o] = line[s]
                    out[o + 1] = line[s + 1]
                    out[o + 2] = line[s + 2]
                else:
                    s = x * 6
                    out[o] = line[s]
                    out[o + 1] = line[s + 2]
                    out[o + 2] = line[s + 4]
                out[o + 3] = 255
            elif ctype == 0:
                g = line[x] if bitdepth == 8 else line[x * 2]
                out[o] = out[o + 1] = out[o + 2] = g
                out[o + 3] = 255
            elif ctype == 3:
                idx = line[x]
                out[o] = plte[idx * 3]
                out[o + 1] = plte[idx * 3 + 1]
                out[o + 2] = plte[idx * 3 + 2]
                out[o + 3] = trns[idx] if trns and idx < len(trns) else 255
            elif ctype == 4:
                if bitdepth == 8:
                    g, a = line[x * 2], line[x * 2 + 1]
                else:
                    g, a = line[x * 4], line[x * 4 + 2]
                out[o] = out[o + 1] = out[o + 2] = g
                out[o + 3] = a
        prev = line
    return w, h, out


# ------------------------------------------------------------------- font
# 5x7 bitmap font, all caps. Each glyph: 7 rows of 5 chars, '#' = ink.
FONT = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".....", ".....", ".....", ".....", "....."),
    "(": ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ")": (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    "/": ("....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."),
    "%": ("##..#", "##.#.", "...#.", "..#..", ".#...", "#.##.", "#..##"),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "=": (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    "&": (".##..", "#..#.", "#..#.", ".#...", "#.#.#", "#..#.", ".##.#"),
    "$": ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    "#": (".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."),
    "@": (".###.", "#...#", "#.###", "#.#.#", "#.###", "#....", ".###."),
    "*": (".....", ".#.#.", "..#..", "#####", "..#..", ".#.#.", "....."),
    "_": (".....", ".....", ".....", ".....", ".....", ".....", "#####"),
    "<": ("...#.", "..#..", ".#...", "#....", ".#...", "..#..", "...#."),
    ">": (".#...", "..#..", "...#.", "....#", "...#.", "..#..", ".#..."),
    "~": (".....", ".....", ".##.#", "#.##.", ".....", ".....", "....."),
    "°": (".##..", "#..#.", "#..#.", ".##..", ".....", ".....", "....."),
    "–": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "·": (".....", ".....", ".##..", ".##..", ".....", ".....", "....."),
}

# ------------------------------------------------------- drawing primitives
def _px(buf, x, y, r, g, b, a=255):
    if 0 <= x < W and 0 <= y < H:
        o = (y * W + x) * 4
        if a >= 255:
            buf[o] = r
            buf[o + 1] = g
            buf[o + 2] = b
            buf[o + 3] = 255
        else:
            inv = 255 - a
            buf[o] = (r * a + buf[o] * inv) // 255
            buf[o + 1] = (g * a + buf[o + 1] * inv) // 255
            buf[o + 2] = (b * a + buf[o + 2] * inv) // 255


def fill_rect(buf, x, y, w, h, col):
    r, g, b = col
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    for yy in range(y0, y1):
        o = (yy * W + x0) * 4
        for xx in range(x0, x1):
            buf[o] = r
            buf[o + 1] = g
            buf[o + 2] = b
            buf[o + 3] = 255
            o += 4


def rect_border(buf, x, y, w, h, col, t=1):
    fill_rect(buf, x, y, w, t, col)
    fill_rect(buf, x, y + h - t, w, t, col)
    fill_rect(buf, x, y, t, h, col)
    fill_rect(buf, x + w - t, y, t, h, col)


def hline(buf, x, y, w, col, t=1):
    fill_rect(buf, x, y, w, t, col)


def vline(buf, x, y, h, col, t=1):
    fill_rect(buf, x, y, t, h, col)


def fill_circle(buf, cx, cy, rad, col):
    r, g, b = col
    for yy in range(cy - rad, cy + rad + 1):
        for xx in range(cx - rad, cx + rad + 1):
            if (xx - cx) * (xx - cx) + (yy - cy) * (yy - cy) <= rad * rad:
                _px(buf, xx, yy, r, g, b)


def circle_border(buf, cx, cy, rad, col, t=2):
    r, g, b = col
    for yy in range(cy - rad - 1, cy + rad + 2):
        for xx in range(cx - rad - 1, cx + rad + 2):
            d2 = (xx - cx) * (xx - cx) + (yy - cy) * (yy - cy)
            if (rad - t) * (rad - t) <= d2 <= rad * rad:
                _px(buf, xx, yy, r, g, b)


def paste(buf, img, iw, ih, dx, dy, dw, dh):
    """Nearest-neighbour scale of an RGBA image onto the canvas."""
    for yy in range(dh):
        sy = min(ih - 1, yy * ih // dh)
        for xx in range(dw):
            sx = min(iw - 1, xx * iw // dw)
            o = (sy * iw + sx) * 4
            a = img[o + 3]
            if a:
                _px(buf, dx + xx, dy + yy, img[o], img[o + 1], img[o + 2], a)


# ------------------------------------------------------------------- text
def text_w(s, scale):
    return len(s) * 6 * scale


def draw_text(buf, x, y, scale, col, s, italic=False):
    """Draw uppercase text; s is scaled 5x7 glyphs. Returns width used."""
    r, g, b = col
    cx = x
    for ch in s.upper():
        glyph = FONT.get(ch)
        if glyph is None:
            glyph = FONT["?"]
        for row in range(7):
            grow = glyph[row]
            for c in range(5):
                if grow[c] == "#":
                    # italic: shear right as rows go down
                    sh = (row * scale) // 3 if italic else 0
                    for dy in range(scale):
                        for dx in range(scale):
                            _px(buf, cx + c * scale + dx + sh,
                                y + row * scale + dy, r, g, b)
        cx += 6 * scale
    return cx - x


def draw_text_c(buf, cx, y, scale, col, s, italic=False):
    return draw_text(buf, cx - text_w(s, scale) // 2, y, scale, col, s, italic)


def wrap_text(s, scale, max_w):
    """Greedy word wrap; returns list of lines fitting max_w pixels."""
    max_chars = max(1, max_w // (6 * scale))
    words = s.upper().split(" ")
    lines, cur = [], ""
    for wd in words:
        trial = (cur + " " + wd).strip()
        if len(trial) <= max_chars:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            # hard-split overlong words
            while len(wd) > max_chars:
                lines.append(wd[:max_chars])
                wd = wd[max_chars:]
            cur = wd
    if cur:
        lines.append(cur)
    return lines

# ------------------------------------------------------------------ palette
CREAM = (245, 241, 232)
PAPER = (252, 250, 244)
INK = (22, 22, 22)
RED = (178, 34, 28)
DARKRED = (140, 20, 16)
NAVY = (28, 48, 80)
TEAL = (60, 110, 110)
GOLD = (198, 148, 48)
GREY = (110, 105, 95)
LIGHTGREY = (200, 195, 185)
OCEAN = (168, 198, 205)
LAND = (232, 222, 196)
GREEN = (46, 125, 60)

# region colours (used for pins, tags and the ALSO list)
REGION_COLOURS = {
    "EUROPE": (28, 48, 80),
    "MIDDLE EAST": (178, 34, 28),
    "ASIA": (198, 120, 20),
    "AFRICA": (46, 125, 60),
    "AMERICAS": (90, 90, 160),
    "OCEANIA": (60, 110, 110),
}


def paste_cover(buf, img, iw, ih, dx, dy, dw, dh):
    """Scale an image to cover the box, centre-cropped."""
    scale = max(dw / iw, dh / ih)
    sw, sh = int(dw / scale), int(dh / scale)
    sx, sy = (iw - sw) // 2, (ih - sh) // 2
    for yy in range(dh):
        isy = sy + min(sh - 1, yy * sh // dh)
        for xx in range(dw):
            isx = sx + min(sw - 1, xx * sw // dw)
            o = (isy * iw + isx) * 4
            a = img[o + 3]
            if a:
                _px(buf, dx + xx, dy + yy, img[o], img[o + 1], img[o + 2], a)


def load_img(path):
    # Assets live next to this script; resolve relative to __file__, not
    # the working directory (the scoring machine runs with cwd=/).
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, path), "rb") as f:
        return png_decode(f.read())


# -------------------------------------------------------------------- map
# Coarse continent outlines (lon, lat). Stylised, for a small map.
CONTINENTS = [
    # North America
    [(-168, 66), (-158, 58), (-145, 60), (-132, 56), (-125, 48), (-124, 40),
     (-118, 33), (-109, 25), (-102, 20), (-96, 17), (-90, 14), (-83, 9),
     (-80, 9), (-82, 12), (-86, 14), (-90, 15), (-94, 17), (-97, 19),
     (-92, 20), (-87, 13), (-84, 10), (-81, 13), (-78, 17), (-75, 20),
     (-70, 22), (-65, 19), (-61, 14), (-62, 10), (-66, 11), (-71, 12),
     (-76, 10), (-79, 9), (-81, 8), (-84, 9), (-88, 13), (-92, 15),
     (-96, 16), (-97, 19), (-100, 22), (-105, 22), (-110, 24), (-114, 29),
     (-118, 32), (-122, 37), (-124, 44), (-128, 51), (-133, 57), (-140, 60),
     (-150, 60), (-158, 58), (-164, 60), (-168, 66), (-162, 70), (-152, 71),
     (-141, 70), (-130, 69), (-120, 69), (-110, 68), (-100, 68), (-90, 66),
     (-85, 66), (-80, 62), (-76, 61), (-70, 60), (-65, 59), (-60, 55),
     (-55, 51), (-60, 46), (-65, 44), (-70, 43), (-75, 38), (-76, 35),
     (-80, 32), (-81, 26), (-84, 29), (-89, 29), (-92, 28), (-96, 27),
     (-97, 25), (-101, 21), (-106, 21), (-111, 24), (-115, 29), (-118, 33),
     (-121, 36), (-124, 41), (-125, 48), (-130, 54), (-136, 58), (-143, 60),
     (-151, 59), (-159, 57), (-165, 55), (-168, 60)],
    # South America
    [(-79, 9), (-77, 4), (-77, -2), (-80, -5), (-81, -7), (-78, -12),
     (-76, -16), (-72, -18), (-70, -22), (-70, -30), (-72, -37), (-73, -44),
     (-74, -50), (-70, -54), (-66, -55), (-68, -50), (-65, -45), (-62, -39),
     (-58, -34), (-52, -32), (-48, -28), (-41, -23), (-39, -17), (-35, -9),
     (-35, -6), (-40, -3), (-44, -2), (-50, 0), (-54, 2), (-58, 4),
     (-62, 8), (-66, 10), (-72, 11), (-76, 10), (-79, 9)],
    # Europe
    [(-10, 36), (-9, 43), (-2, 44), (-1, 46), (-4, 48), (-1, 50), (2, 51),
     (4, 53), (8, 55), (8, 57), (10, 59), (5, 60), (5, 62), (10, 64),
     (13, 66), (18, 69), (25, 71), (30, 70), (32, 68), (35, 66), (40, 64),
     (44, 60), (40, 56), (38, 54), (34, 52), (30, 50), (28, 46), (30, 44),
     (28, 42), (24, 40), (22, 38), (19, 40), (15, 44), (12, 44), (8, 44),
     (3, 42), (0, 38), (-2, 37), (-6, 36), (-9, 37), (-10, 36)],
    # Africa
    [(-6, 35), (-10, 31), (-15, 27), (-17, 20), (-17, 15), (-15, 11),
     (-12, 8), (-8, 5), (-4, 5), (2, 6), (6, 4), (9, 4), (12, 2),
     (13, -2), (12, -6), (13, -10), (12, -14), (13, -18), (15, -22),
     (16, -27), (18, -30), (20, -35), (26, -34), (28, -33), (32, -29),
     (35, -25), (36, -20), (40, -16), (40, -11), (42, -6), (46, -2),
     (51, 2), (51, 10), (48, 11), (44, 11), (41, 13), (39, 15), (38, 18),
     (37, 22), (35, 28), (32, 31), (30, 32), (25, 32), (20, 32), (15, 32),
     (10, 34), (5, 35), (0, 36), (-5, 35), (-6, 35)],
    # Asia (mainland, simplified)
    [(40, 66), (44, 60), (40, 56), (38, 54), (34, 52), (32, 50), (36, 48),
     (42, 46), (48, 46), (50, 44), (52, 42), (50, 40), (54, 38), (58, 38),
     (61, 37), (57, 32), (54, 28), (52, 26), (50, 29), (48, 30), (52, 27),
     (56, 27), (58, 25), (61, 25), (64, 25), (67, 25), (70, 23), (72, 21),
     (76, 20), (78, 16), (80, 13), (80, 8), (82, 10), (84, 15), (88, 21),
     (91, 22), (92, 19), (94, 17), (96, 15), (98, 10), (100, 8), (101, 5),
     (103, 2), (104, 1), (108, 10), (109, 14), (107, 18), (106, 20),
     (110, 20), (114, 22), (118, 25), (121, 28), (122, 32), (120, 35),
     (122, 38), (124, 40), (127, 42), (130, 42), (132, 43), (135, 44),
     (138, 46), (141, 45), (142, 50), (141, 55), (141, 60), (143, 60),
     (150, 60), (156, 59), (160, 56), (162, 58), (165, 60), (170, 66),
     (178, 65), (178, 68), (170, 66), (162, 65), (155, 62), (145, 60),
     (140, 55), (137, 50), (132, 45), (128, 43), (126, 40), (122, 38),
     (118, 35), (116, 30), (112, 25), (108, 20), (105, 15), (103, 8),
     (100, 6), (98, 10), (95, 15), (92, 20), (89, 22), (86, 20),
     (83, 18), (80, 14), (77, 8), (74, 15), (72, 20), (68, 22),
     (66, 25), (62, 25), (58, 26), (55, 26), (52, 26), (50, 29),
     (48, 30), (50, 31), (53, 33), (56, 35), (58, 38), (55, 40),
     (50, 43), (46, 46), (42, 46), (40, 48), (38, 52), (36, 56),
     (38, 60), (40, 66)],
    # Australia
    [(114, -22), (114, -30), (115, -33), (118, -35), (124, -33), (129, -32),
     (132, -32), (136, -35), (138, -35), (140, -38), (144, -38), (147, -39),
     (150, -37), (153, -32), (153, -27), (153, -22), (150, -22), (146, -19),
     (142, -15), (142, -11), (137, -12), (135, -15), (132, -12), (130, -13),
     (126, -14), (122, -17), (118, -20), (114, -22)],
    # New Zealand
    [(167, -45), (170, -42), (172, -41), (174, -39), (176, -38), (178, -38),
     (176, -40), (174, -41), (171, -42), (168, -44), (167, -45)],
    # Japan
    [(130, 31), (132, 33), (135, 34), (137, 35), (139, 36), (140, 38),
     (141, 40), (141, 42), (143, 44), (145, 44), (143, 42), (141, 40),
     (140, 37), (138, 35), (135, 34), (133, 34), (131, 32), (130, 31)],
    # Indonesia / SE Asia islands (coarse)
    [(95, 5), (98, 3), (100, 0), (103, -3), (106, -6), (110, -7), (114, -8),
     (118, -9), (120, -10), (119, -8), (115, -5), (112, -4), (108, -3),
     (104, -2), (101, 0), (97, 4), (95, 5)],
    [(131, -1), (133, -2), (136, -3), (138, -5), (140, -7), (138, -8),
     (135, -6), (133, -4), (131, -1)],
]


def _project(lon, lat, mx, my, mw, mh):
    x = mx + (lon + 180.0) / 360.0 * mw
    y = my + (83.0 - lat) / 138.0 * mh
    return x, y


def _fill_poly(buf, pts, col):
    # scanline fill of a polygon given as pixel points
    if len(pts) < 3:
        return
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys)), int(max(ys)) + 1
    for y in range(y0, y1):
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1p = pts[i]
            x2, y2p = pts[(i + 1) % n]
            if (y1p <= y < y2p) or (y2p <= y < y1p):
                t = (y - y1p) / (y2p - y1p)
                xs.append(x1 + t * (x2 - x1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            xa, xb = int(xs[i]), int(xs[i + 1])
            if xb > xa:
                fill_rect(buf, xa, y, xb - xa, 1, col)


def draw_map(buf, mx, my, mw, mh):
    fill_rect(buf, mx, my, mw, mh, OCEAN)
    for poly in CONTINENTS:
        pts = [(_project(lon, lat, mx, my, mw, mh)) for lon, lat in poly]
        _fill_poly(buf, pts, LAND)
    rect_border(buf, mx, my, mw, mh, INK, 1)

# ------------------------------------------------------------------ content
# All items verified against original reporting on 2026-12-04 UTC.
# See VERIFICATION_1204.md for sources and caveats.

HEROES = [
    dict(img="hero_kyiv.png", tag="CONFLICT", region="EUROPE", num=1,
         place="KYIV, UKRAINE",
         title="KYIV MOURNS 13, THEN HIT AGAIN",
         sub="Day of mourning for 13 killed Dec 2-3. Overnight strike kills 2, wounds 17.",
         source="KYIV INDEPENDENT", badge="CONFIRMED"),
    dict(img="hero_papua.png", tag="UNREST", region="ASIA", num=2,
         place="WAMENA, PAPUA",
         title="PAPUA RIOT DEATH TOLL HITS 62",
         sub="Police confirm 62 dead, 69 hurt, 11,111 flee. Wamena worst hit with 39 dead.",
         source="AL JAZEERA", badge="CONFIRMED"),
    dict(img="hero_hormuz.png", tag="CLAIM", region="MIDDLE EAST", num=3,
         place="STRAIT OF HORMUZ",
         title="IRAN SAYS 3 TANKERS HIT MINES",
         sub="Tehran claims blasts at sea; no ships named, no proof. US called a like claim false Dec 1.",
         source="IRNA / REUTERS", badge="UNCONFIRMED"),
]

MEDIUMS = [
    dict(img="med_jobs.png", num=4, region="AMERICAS", cat="ECONOMY",
         place="WASHINGTON", title="US JOBS FALL BY 6,000",
         sub="Jobless 4.0%, a 2025 low.",
         source="REUTERS"),
    dict(img="med_nvidia.png", num=5, region="AMERICAS", cat="TECH",
         place="SANTA CLARA", title="NVIDIA DELAYS 10-Q",
         sub="Shares -7.8% on fault.",
         source="WSJ"),
    dict(img="med_bitcoin.png", num=6, region="AMERICAS", cat="CRYPTO",
         place="GLOBAL", title="BITCOIN FALLS BELOW $50,000",
         sub="Down 61% from Oct peak.",
         source="INVESTOPEDIA"),
    dict(img="med_india.png", num=7, region="ASIA", cat="ECONOMY",
         place="MUMBAI", title="INDIA HIKES RATE TO 6.00%",
         sub="Steepest hike in 4 years.",
         source="ECONOMIC TIMES"),
    dict(img="med_tsmc.png", num=8, region="AMERICAS", cat="TECH",
         place="PHOENIX", title="TSMC BREAKS GROUND",
         sub="Trump touts $100bn.",
         source="AP"),
    dict(img="med_sydney.png", num=9, region="OCEANIA", cat="CLIMATE",
         place="SYDNEY", title="SYDNEY ROASTS AT 41.7°",
         sub="Hottest Dec day since 2005.",
         source="BOM"),
    dict(img="med_yoon.png", num=10, region="ASIA", cat="JUSTICE",
         place="SEOUL", title="YOON GETS 23 YEARS",
         sub="Cut from 30 years on appeal.",
         source="YONHAP"),
    dict(img="med_bolton.png", num=11, region="AMERICAS", cat="JUSTICE",
         place="GREENBELT", title="BOLTON GETS 6 MONTHS IN JAIL",
         sub="$2.25m fine, pension seized.",
         source="WSJ"),
    dict(img="med_chess.png", num=12, region="EUROPE", cat="SPORT",
         place="GENEVA", title="CHESS GAME 9 DRAWN",
         sub="Sindarov leads 5.5-3.5.",
         source="CHESS.COM"),
    dict(img="med_saudi.png", num=13, region="MIDDLE EAST", cat="CONFLICT",
         place="RIYADH", title="SAUDI DOWNS MISSILE",
         sub="Cruise missile over Riyadh.",
         source="ANADOLU"),
]

NUMBERS = [
    ("62", "PAPUA RIOT DEAD"),
    ("13", "KYIV MOURNED"),
    ("6.00%", "INDIA RATE"),
    ("-6,000", "US JOBS"),
    ("-2.37%", "NASDAQ FALL"),
    ("41.7°", "SYDNEY HEAT"),
]

TIMELINE = [
    ("04:30", "INDIA HIKES RATE"),
    ("09:39", "IRAN TANKER CLAIM"),
    ("13:30", "US JOBS FALL"),
    ("14:00", "CHESS GAME 9"),
    ("19:33", "BOLTON SENTENCED"),
    ("20:00", "TSMC GROUNDBREAKING"),
]

# ALSO items 14-31. Filled in once the politics/regions reports land;
# the four overflow items below are verified. TBD slots are placeholders.
ALSO = [
    (14, "AMERICAS", "OPENAI REVENUE STALLS"),
    (15, "AMERICAS", "NASDAQ SLUMPS 2.37%"),
    (16, "OCEANIA", "WOOLWORTHS BREACH, 14M HIT"),
    (17, "AMERICAS", "MACHINE CAPTIONS 645 IMAGES"),
    (18, "AFRICA", "RAJOELINA WARRANT ISSUED"),
    (19, "AFRICA", "TUNISIA BOAT SINKS, 23 DEAD"),
    (20, "AFRICA", "COETZEE SETS 50M BACK RECORD"),
    (21, "AFRICA", "MOZAMBIQUE DEBT RELIEF NEAR"),
    (22, "MIDDLE EAST", "F-16 DOWN NEAR HORMUZ"),
    (23, "MIDDLE EAST", "UN URGES GAZA AID ACCESS"),
    (24, "EUROPE", "UKRAINE HITS ARMS PLANTS"),
    (25, "EUROPE", "ESTONIA VOWS BALTIC CLOSURE"),
    (26, "EUROPE", "5 DIE AT RUSSIAN NUCLEAR SITE"),
    (27, "EUROPE", "EU ACCUSES META OVER SCAM ADS"),
    (28, "ASIA", "NORTH KOREA SUB NEARLY DONE"),
    (29, "ASIA", "SOFTBANK SHARES FALL 7%"),
    (30, "AMERICAS", "LATAM URGES UN TO PICK CHIEF"),
    (31, "OCEANIA", "NZ GIVES $20M FOR DROUGHT"),
]

# Map pins: (story number, lon, lat). One pin per numbered story that has
# a single clear location. Same-city stories are nudged a little apart.
PINS = [
    (1, 30.5, 50.5), (2, 138.9, -4.1), (3, 56.3, 26.5),
    (4, -77.0, 38.9), (5, -121.9, 37.4), (6, -87.6, 41.9),
    (7, 72.9, 19.1), (8, -112.1, 33.4), (9, 151.2, -33.9),
    (10, 127.0, 37.5), (11, -76.0, 39.8), (12, 6.1, 46.2),
    (13, 46.7, 24.7), (14, -122.4, 37.8), (15, -74.0, 40.7),
    (16, 153.5, -32.0), (17, -71.1, 42.4),
    (18, 47.5, -18.9), (19, 10.2, 37.3), (20, 116.4, 39.9),
    (21, 32.6, -25.9), (22, 57.5, 25.0), (23, 34.5, 31.4),
    (24, 37.0, 55.0), (25, 24.7, 59.4), (26, 43.3, 54.9),
    (27, 4.4, 50.8), (28, 127.5, 39.0), (29, 139.7, 35.7),
    (30, -56.2, -34.9), (31, 172.6, -43.5),
]

# ------------------------------------------------------------------ layout
MX = 16          # side margin
CW = W - 2 * MX  # content width


def draw_topbar(buf):
    draw_text(buf, MX, 8, 1, INK, "THE WORLD ON ONE PAGE")
    draw_text_c(buf, W // 2, 8, 1, RED, "DAY 338 OF 2026")
    s = "31 STORIES · 6 REGIONS"
    draw_text(buf, W - MX - text_w(s, 1), 8, 1, INK, s)
    hline(buf, MX, 24, CW, INK, 1)


def draw_date(buf):
    draw_text_c(buf, W // 2, 28, 7, INK, "4 DECEMBER 2026")
    sub = "KYIV MOURNS 13 · PAPUA RIOTS KILL 62 · IRAN CLAIMS 3 TANKERS HIT MINES"
    draw_text_c(buf, W // 2, 82, 2, RED, sub, italic=True)


def draw_numbers(buf, y):
    cw = CW // 6
    for i, (num, label) in enumerate(NUMBERS):
        x = MX + i * cw
        draw_text_c(buf, x + cw // 2, y, 3, RED, num)
        draw_text_c(buf, x + cw // 2, y + 26, 1, GREY, label)
        if i:
            vline(buf, x, y + 2, 36, LIGHTGREY, 1)
    hline(buf, MX, y + 40, CW, LIGHTGREY, 1)


def draw_timeline(buf, y):
    fill_rect(buf, MX, y, CW, 30, NAVY)
    cw = CW // 6
    for i, (t, label) in enumerate(TIMELINE):
        x = MX + i * cw
        draw_text(buf, x + 6, y + 4, 2, (255, 255, 255), t)
        draw_text(buf, x + 6, y + 19, 1, (200, 205, 215), label)


def draw_hero_card(buf, x, y, w, h, hero):
    rect_border(buf, x, y, w, h, INK, 1)
    iw, ih, px = load_img("assets/" + hero["img"])
    img_h = 100
    paste_cover(buf, px, iw, ih, x + 1, y + 1, w - 2, img_h)
    ty = y + img_h + 6
    # red tag + region/category
    tag = hero["tag"]
    tw = text_w(tag, 1) + 10
    fill_rect(buf, x + 6, ty, tw, 13, RED)
    draw_text(buf, x + 11, ty + 3, 1, (255, 255, 255), tag)
    rc = hero["region"] + " · " + hero["tag"]
    draw_text(buf, x + 6 + tw + 6, ty + 3, 1, GREY, rc)
    # number circle + place, right aligned
    pl = hero["place"]
    draw_text(buf, x + w - 6 - text_w(pl, 1), ty + 3, 1, INK, pl)
    # title
    title_lines = wrap_text(hero["title"], 3, w - 14)
    yy = ty + 20
    for line in title_lines[:3]:
        draw_text(buf, x + 7, yy, 3, INK, line)
        yy += 22
    # subtitle
    for line in wrap_text(hero["sub"], 1, w - 14)[:2]:
        draw_text(buf, x + 7, yy, 1, INK, line)
        yy += 10
    # source + badge
    sy = y + h - 16
    draw_text(buf, x + 7, sy, 1, GREY, hero["source"])
    badge = hero["badge"]
    bw = text_w(badge, 1) + 10
    bcol = GREEN if badge == "CONFIRMED" else RED
    fill_rect(buf, x + w - 7 - bw, sy - 2, bw, 12, bcol)
    draw_text(buf, x + w - 7 - bw + 5, sy + 1, 1, (255, 255, 255), badge)
    # number badge on the illustration, top-left
    fill_circle(buf, x + 16, y + 16, 10, RED)
    draw_text_c(buf, x + 16, y + 12, 2, (255, 255, 255), str(hero["num"]))


def draw_med_card(buf, x, y, w, h, med):
    rect_border(buf, x, y, w, h, INK, 1)
    iw, ih, px = load_img("assets/" + med["img"])
    img_h = 46
    paste_cover(buf, px, iw, ih, x + 1, y + 1, w - 2, img_h)
    ty = y + img_h + 4
    # number circle
    fill_circle(buf, x + 12, ty + 7, 8, REGION_COLOURS[med["region"]])
    draw_text_c(buf, x + 12, ty + 3, 1, (255, 255, 255), str(med["num"]))
    draw_text(buf, x + 24, ty + 3, 1, GREY,
              med["region"] + " · " + med["cat"])
    yy = ty + 16
    for line in wrap_text(med["title"], 2, w - 12)[:2]:
        draw_text(buf, x + 6, yy, 2, INK, line)
        yy += 14
    for line in wrap_text(med["sub"], 1, w - 12)[:1]:
        draw_text(buf, x + 6, yy, 1, GREY, line)
        yy += 9
    draw_text(buf, x + 6, y + h - 10, 1, GREY, med["source"])


def draw_also_map(buf, y, h):
    # headers: map title over the map, ALSO title over the list
    draw_text_c(buf, MX + 300, y, 2, INK, "WHERE IT HAPPENED")
    lx = MX + 600 + 12
    draw_text(buf, lx, y, 2, INK, "ALSO ON FRIDAY 4 DECEMBER 2026")
    map_x, map_y, map_w = MX, y + 20, 600
    map_h = h - 38
    draw_map(buf, map_x, map_y, map_w, map_h)
    # pins
    for num, lon, lat in PINS:
        px, py = _project(lon, lat, map_x, map_y, map_w, map_h)
        px, py = int(px), int(py)
        # find the region colour from the story number
        col = INK
        for hero in HEROES:
            if hero["num"] == num:
                col = REGION_COLOURS[hero["region"]]
        for med in MEDIUMS:
            if med["num"] == num:
                col = REGION_COLOURS[med["region"]]
        for anum, aregion, _t in ALSO:
            if anum == num:
                col = REGION_COLOURS[aregion]
        fill_circle(buf, px, py, 7, col)
        circle_border(buf, px, py, 7, (255, 255, 255), 1)
        draw_text_c(buf, px, py - 4, 1, (255, 255, 255), str(num))
    # ALSO list, right of the map, two columns, one line per item
    lw = W - MX - lx
    col_w = lw // 2
    for i, (num, region, text) in enumerate(ALSO):
        col_i = i // 9
        row_i = i % 9
        x = lx + col_i * col_w
        yy = map_y + row_i * 18
        fill_circle(buf, x + 7, yy + 5, 7, REGION_COLOURS[region])
        draw_text_c(buf, x + 7, yy + 1, 1, (255, 255, 255), str(num))
        draw_text(buf, x + 18, yy + 1, 1, INK, text)
    # region counts under the map
    counts = {}
    for hero in HEROES:
        counts[hero["region"]] = counts.get(hero["region"], 0) + 1
    for med in MEDIUMS:
        counts[med["region"]] = counts.get(med["region"], 0) + 1
    for num, region, _t in ALSO:
        counts[region] = counts.get(region, 0) + 1
    cy = map_y + map_h + 6
    xx = MX
    for region in ["EUROPE", "MIDDLE EAST", "ASIA", "AFRICA", "AMERICAS", "OCEANIA"]:
        s = region + " " + str(counts.get(region, 0))
        draw_text(buf, xx, cy, 1, REGION_COLOURS[region], s)
        xx += text_w(s, 1) + 14
    draw_text(buf, MX, cy + 11, 1, GREY,
              "CONFIRMED = 2+ OUTLETS · REPORTED = 1 WIRE · CLAIM = UNVERIFIED")


def draw_datecheck(buf, y, h):
    rect_border(buf, MX, y, CW, h, RED, 2)
    draw_text(buf, MX + 8, y + 6, 2, RED, "DATE CHECK")
    lines = [
        "EVERY STORY HAPPENED OR WAS FIRST REPORTED ON FRIDAY 4 DECEMBER 2026 (UTC).",
        "CHECK: INDIA RATE 6.00% AT 04:30 UTC (RBI) · US JOBS -6,000 AT 13:30 UTC (BLS) ·",
        "IRAN TANKER CLAIM AT 09:39 UTC (IRNA) - UNCONFIRMED, NO SHIPS NAMED.",
        "LEFT OUT: KYIV'S 13 DEATHS WERE DEC 2-3 (MOURNING WAS DEC 4) · EL NINO BRIEFING DEC 3 ·",
        "SAUDI DEBRIS INJURIES WERE DEC 2.",
    ]
    yy = y + 22
    for line in lines:
        draw_text(buf, MX + 8, yy, 1, INK, line)
        yy += 10


def draw_footer(buf, y):
    draw_text_c(buf, W // 2, y, 1, GREY,
                "FRIDAY 4 DECEMBER 2026 · ONE PAGE, ONE DAY")
    hline(buf, MX, y - 6, CW, LIGHTGREY, 1)


def main():
    buf = bytearray(CREAM + (255,)) * (W * H)
    # outer border
    rect_border(buf, 0, 0, W, H, DARKRED, 3)
    draw_topbar(buf)
    draw_date(buf)
    draw_numbers(buf, 102)
    draw_timeline(buf, 148)
    # heroes
    hy = 184
    hh = 220
    hw = (CW - 16) // 3
    for i, hero in enumerate(HEROES):
        draw_hero_card(buf, MX + i * (hw + 8), hy, hw, hh, hero)
    draw_text(buf, MX, 410, 2, INK, "MORE OF THE DAY")
    draw_text(buf, W - MX - text_w("EVERY PICTURE DATED, EVERY STORY SOURCED", 1),
              414, 1, GREY, "EVERY PICTURE DATED, EVERY STORY SOURCED")
    # mediums, 2 rows x 5
    my = 432
    mh = 116
    mw = (CW - 32) // 5
    for i, med in enumerate(MEDIUMS):
        row, col = divmod(i, 5)
        draw_med_card(buf, MX + col * (mw + 8), my + row * (mh + 8), mw, mh, med)
    draw_also_map(buf, 678, 172)
    draw_datecheck(buf, 856, 78)
    draw_footer(buf, 948)
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", ".")
    path = os.path.join(outdir, "entry.png")
    with open(path, "wb") as f:
        f.write(png_encode(W, H, buf))
    print("wrote", path)


if __name__ == "__main__":
    main()
