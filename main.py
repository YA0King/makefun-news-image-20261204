#!/usr/bin/env python3
"""One page, one day - Friday 4 December 2026. v2: 42 stories.

Pure standard library (os, sys, zlib, struct). Self-written PNG codec,
5x7 dot-matrix font, layout, map. Deterministic output.
"""
import os
import sys
import zlib
import struct

W, H = 1024, 1024

# ---------- palette ----------
PAPER   = (245, 241, 232)
INK     = (20, 20, 22)
RED     = (178, 34, 28)
NAVY    = (24, 44, 74)
TEAL    = (70, 130, 128)
ORANGE  = (214, 110, 44)
GOLD    = (198, 154, 66)
CREAM   = (250, 247, 240)
MAPSEA  = (178, 210, 205)
MAPLAND = (232, 220, 188)
GREY    = (110, 108, 100)
GREEN   = (46, 125, 60)
DARKRED = (140, 20, 16)

REGION_COLOR = {
    'EUROPE':      (38, 62, 128),
    'MIDDLE EAST': (178, 34, 28),
    'ASIA':        (214, 110, 44),
    'AFRICA':      (46, 125, 60),
    'AMERICAS':    (90, 70, 150),
    'OCEANIA':     (0, 130, 135),
}

# ---------- PNG codec ----------
def _crc(chunk_type, data):
    return struct.pack('>I', zlib.crc32(chunk_type + data) & 0xffffffff)

def _chunk(chunk_type, data):
    return struct.pack('>I', len(data)) + chunk_type + data + _crc(chunk_type, data)

def write_png(path, w, h, rgb):
    """rgb: bytes of w*h*3. Writes a plain RGB PNG, filter 0 rows."""
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    data = zlib.compress(bytes(raw), 6)
    ihdr = struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)
    out = b'\x89PNG\r\n\x1a\n'
    out += _chunk(b'IHDR', ihdr)
    out += _chunk(b'IDAT', data)
    out += _chunk(b'IEND', b'')
    with open(path, 'wb') as f:
        f.write(out)

def _paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c

def read_png(path):
    """Decode an 8-bit non-interlaced RGB/RGBA PNG. Returns (w, h, rgb bytes)."""
    with open(path, 'rb') as f:
        data = f.read()
    assert data[:8] == b'\x89PNG\r\n\x1a\n', 'not a png: ' + path
    pos = 8
    w = h = None
    ctype = None
    idat = bytearray()
    while pos < len(data):
        ln = struct.unpack('>I', data[pos:pos + 4])[0]
        typ = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + ln]
        if typ == b'IHDR':
            w, h, depth, ctype, comp, filt, inter = struct.unpack('>IIBBBBB', body)
            assert depth == 8 and inter == 0, 'unsupported png'
            assert ctype in (2, 6), 'unsupported color type'
        elif typ == b'IDAT':
            idat += body
        elif typ == b'IEND':
            break
        pos += 12 + ln
    ch = 3 if ctype == 2 else 4
    raw = zlib.decompress(bytes(idat))
    stride = w * ch
    out = bytearray(w * h * 3)
    prev = bytearray(stride)
    p = 0
    for y in range(h):
        ftype = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if ftype == 1:
            for i in range(ch, stride):
                line[i] = (line[i] + line[i - ch]) & 0xff
        elif ftype == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xff
        elif ftype == 3:
            for i in range(stride):
                a = line[i - ch] if i >= ch else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 0xff
        elif ftype == 4:
            for i in range(stride):
                a = line[i - ch] if i >= ch else 0
                b = prev[i]
                c = prev[i - ch] if i >= ch else 0
                line[i] = (line[i] + _paeth(a, b, c)) & 0xff
        for x in range(w):
            o = (y * w + x) * 3
            s = x * ch
            out[o] = line[s]
            out[o + 1] = line[s + 1]
            out[o + 2] = line[s + 2]
        prev = line
    return w, h, bytes(out)

# ---------- 5x7 dot-matrix font ----------
# Each glyph: 5 columns, each a 7-bit int (bit6 = top row).
FONT = {
 'A': [0x3F,0x48,0x48,0x48,0x3F],
 'B': [0x7F,0x49,0x49,0x49,0x36],
 'C': [0x3E,0x41,0x41,0x41,0x22],
 'D': [0x7F,0x41,0x41,0x41,0x3E],
 'E': [0x7F,0x49,0x49,0x49,0x41],
 'F': [0x7F,0x48,0x48,0x48,0x40],
 'G': [0x3E,0x41,0x49,0x49,0x2E],
 'H': [0x7F,0x08,0x08,0x08,0x7F],
 'I': [0x41,0x41,0x7F,0x41,0x41],
 'J': [0x02,0x01,0x41,0x41,0x7E],
 'K': [0x7F,0x08,0x14,0x22,0x41],
 'L': [0x7F,0x01,0x01,0x01,0x01],
 'M': [0x7F,0x20,0x18,0x20,0x7F],
 'N': [0x7F,0x20,0x10,0x08,0x7F],
 'O': [0x3E,0x41,0x41,0x41,0x3E],
 'P': [0x7F,0x48,0x48,0x48,0x30],
 'Q': [0x3E,0x41,0x41,0x42,0x3F],
 'R': [0x7F,0x48,0x4C,0x4A,0x31],
 'S': [0x32,0x49,0x49,0x49,0x66],
 'T': [0x40,0x40,0x7F,0x40,0x40],
 'U': [0x7E,0x01,0x01,0x01,0x7E],
 'V': [0x7C,0x02,0x01,0x02,0x7C],
 'W': [0x7E,0x01,0x06,0x01,0x7E],
 'X': [0x41,0x22,0x1C,0x22,0x41],
 'Y': [0x60,0x10,0x0F,0x10,0x60],
 'Z': [0x43,0x45,0x49,0x51,0x61],
 '0': [0x3E,0x45,0x49,0x51,0x3E],
 '1': [0x00,0x21,0x7F,0x01,0x00],
 '2': [0x23,0x45,0x49,0x49,0x31],
 '3': [0x22,0x49,0x49,0x49,0x36],
 '4': [0x0C,0x14,0x24,0x7F,0x04],
 '5': [0x72,0x51,0x51,0x51,0x4E],
 '6': [0x3E,0x49,0x49,0x49,0x06],
 '7': [0x40,0x43,0x4C,0x50,0x60],
 '8': [0x36,0x49,0x49,0x49,0x36],
 '9': [0x30,0x49,0x49,0x49,0x3E],
 ' ': [0x00,0x00,0x00,0x00,0x00],
 '.': [0x00,0x00,0x03,0x03,0x00],
 ',': [0x00,0x02,0x03,0x00,0x00],
 ':': [0x00,0x00,0x36,0x00,0x00],
 ';': [0x00,0x02,0x37,0x00,0x00],
 '-': [0x00,0x08,0x08,0x08,0x00],
 "'": [0x00,0x00,0x60,0x00,0x00],
 '"': [0x00,0x60,0x00,0x60,0x00],
 '(': [0x00,0x1C,0x22,0x41,0x00],
 ')': [0x00,0x41,0x22,0x1C,0x00],
 '/': [0x01,0x02,0x0C,0x10,0x60],
 '%': [0x61,0x42,0x24,0x0B,0x71],
 '+': [0x00,0x08,0x3E,0x08,0x00],
 '=': [0x00,0x28,0x28,0x28,0x00],
 '?': [0x20,0x40,0x45,0x48,0x30],
 '!': [0x00,0x00,0x7D,0x00,0x00],
 '&': [0x36,0x49,0x55,0x42,0x35],
 '$': [0x12,0x2A,0x7F,0x2A,0x34],
 '#': [0x12,0x7F,0x12,0x7F,0x12],
 '@': [0x3E,0x41,0x5D,0x51,0x3C],
 '*': [0x08,0x2A,0x1C,0x2A,0x08],
 '\u00b7': [0x00,0x00,0x08,0x00,0x00],
 '\u00b0': [0x20,0x50,0x50,0x20,0x00],
 '\u2014': [0x08,0x08,0x08,0x08,0x08],
 '\u2019': [0x00,0x00,0x60,0x00,0x00],
 '\u201d': [0x00,0x60,0x00,0x60,0x00],
 '\u2013': [0x00,0x08,0x08,0x08,0x00],
 '\u20ac': [0x3E,0x41,0x7F,0x41,0x3E],
}

# ---------- canvas ----------
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.buf = bytearray(w * h * 3)
        self.fill(0, 0, w, h, bg)

    def px(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            o = (y * self.w + x) * 3
            self.buf[o] = c[0]
            self.buf[o + 1] = c[1]
            self.buf[o + 2] = c[2]

    def fill(self, x, y, w, h, c):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                o = base + (xx - x0) * 3
                self.buf[o] = c[0]
                self.buf[o + 1] = c[1]
                self.buf[o + 2] = c[2]

    def hline(self, x, y, w, c, t=1):
        self.fill(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.fill(x, y, t, h, c)

    def rect(self, x, y, w, h, c, t=1):
        self.hline(x, y, w, c, t)
        self.hline(x, y + h - t, w, c, t)
        self.vline(x, y, h, c, t)
        self.vline(x + w - t, y, h, c, t)

    def circle(self, cx, cy, r, c):
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            for xx in range(cx - dx, cx + dx + 1):
                self.px(xx, cy + dy, c)

    def ring(self, cx, cy, r, c):
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            self.px(cx - dx, cy + dy, c)
            self.px(cx + dx, cy + dy, c)

    def poly(self, pts, c):
        """Scanline fill of a polygon given as [(x,y), ...]."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if y1 == y2:
                    continue
                if (y1 <= y < y2) or (y2 <= y < y1):
                    t = (y - y1) / (y2 - y1)
                    xs.append(x1 + t * (x2 - x1))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                xa, xb = int(xs[k]), int(xs[k + 1])
                for xx in range(max(0, xa), min(self.w, xb + 1)):
                    self.px(xx, y, c)

    # ----- text -----
    def glyph(self, x, y, ch, s, c, italic=False):
        cols = FONT.get(ch)
        if cols is None:
            cols = FONT.get(ch.upper(), FONT['?'])
        for ci, col in enumerate(cols):
            for row in range(7):
                if col & (0x40 >> row):
                    sx = x + ci * s
                    if italic:
                        sx += row * s // 4
                    for dy in range(s):
                        for dx in range(s):
                            self.px(sx + dx, y + row * s + dy, c)

    def text(self, x, y, s, c, txt, italic=False):
        cx = x
        for ch in txt:
            self.glyph(cx, y, ch, s, c, italic)
            cx += 6 * s
        return cx

    def text_w(self, s, txt):
        return len(txt) * 6 * s - s

    def text_c(self, cx, y, s, c, txt, italic=False):
        self.text(cx - self.text_w(s, txt) // 2, y, s, c, txt, italic)

    def wrap(self, txt, s, maxw):
        """Greedy word wrap. Returns list of lines."""
        words = txt.split(' ')
        lines, cur = [], ''
        for wd in words:
            trial = (cur + ' ' + wd).strip()
            if self.text_w(s, trial) <= maxw or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = wd
        if cur:
            lines.append(cur)
        return lines

    def blit(self, img, x, y, w, h):
        """Paste decoded (iw, ih, rgb) into rect, centre-cropped, nearest neighbour."""
        iw, ih, rgb = img
        # crop source to target aspect
        ta = w / h
        sa = iw / ih
        if sa > ta:
            cw = int(ih * ta)
            ox = (iw - cw) // 2
            oy, chh = 0, ih
        else:
            chh = int(iw / ta)
            oy = (ih - chh) // 2
            ox, cw = 0, iw
        for dy in range(h):
            sy = oy + dy * chh // h
            for dx in range(w):
                sx = ox + dx * cw // w
                so = (sy * iw + sx) * 3
                self.px(x + dx, y + dy, (rgb[so], rgb[so + 1], rgb[so + 2]))

    def bytes(self):
        return bytes(self.buf)


def load_assets(base):
    names = ['hero_kyiv', 'hero_papua', 'hero_hormuz',
             'med_jobs', 'med_nvidia', 'med_bitcoin', 'med_india',
             'med_tsmc', 'med_sydney', 'med_yoon', 'med_bolton',
             'med_chess', 'med_saudi', 'med_kim', 'med_airout']
    out = {}
    for n in names:
        out[n] = read_png(os.path.join(base, 'assets', n + '.png'))
    return out

# ---------- world map ----------
# Simplified continent outlines as (lon, lat) polygons.
EURASIA = [(-9,37),(-9,43),(-2,48),(-4,50),(0,51),(4,53),(8,56),(8,58),(12,57),
 (18,56),(21,55),(24,58),(21,60),(18,62),(12,65),(16,68),(20,70),(26,71),
 (32,70),(38,68),(44,68),(50,69),(56,69),(62,69),(68,68),(74,69),(80,70),
 (86,71),(92,72),(98,72),(104,73),(110,73),(116,73),(122,72),(128,72),
 (134,72),(140,72),(146,72),(152,70),(158,68),(160,64),(162,60),(158,54),
 (156,50),(150,46),(142,44),(140,40),(135,36),(130,33),(127,32),(122,30),
 (120,25),(116,22),(112,20),(109,18),(108,12),(105,9),(103,6),(100,8),
 (98,12),(96,15),(93,20),(91,22),(89,22),(87,21),(85,19),(83,17),(80,14),
 (78,8),(76,10),(74,15),(72,20),(70,22),(68,24),(66,25),(64,25),(62,25),
 (60,25),(58,26),(56,27),(54,27),(52,28),(50,29),(48,30),(47,30),(48,29),
 (50,28),(52,26),(54,24),(56,22),(58,20),(59,18),(57,16),(55,17),(53,16),
 (51,15),(49,14),(47,13),(45,12),(43,11),(41,11),(39,13),(38,16),(36,19),
 (35,21),(34,24),(33,27),(32,29),(31,31),(30,31),(28,32),(26,33),(24,34),
 (22,34),(20,33),(18,32),(16,31),(14,32),(12,33),(10,34),(8,35),(6,36),
 (4,37),(2,37),(0,36),(-2,35),(-5,35),(-8,36),(-9,37)]
NAMERICA = [(-168,66),(-158,58),(-150,60),(-140,60),(-132,56),(-126,50),(-124,42),
 (-120,34),(-112,28),(-108,22),(-100,18),(-94,17),(-90,14),(-86,12),(-82,9),
 (-79,8),(-80,10),(-84,14),(-87,18),(-90,21),(-95,25),(-93,30),(-88,30),
 (-84,30),(-81,26),(-80,32),(-76,35),(-74,39),(-70,42),(-67,45),(-64,44),
 (-60,47),(-56,50),(-60,55),(-65,60),(-70,58),(-76,62),(-82,66),(-90,66),
 (-95,69),(-105,68),(-120,70),(-135,69),(-150,70),(-162,70),(-168,66)]
GREENLAND = [(-56,64),(-50,60),(-43,60),(-40,65),(-32,68),(-22,70),(-20,74),
 (-28,76),(-40,76),(-52,75),(-58,72),(-58,64)]
SAMERICA = [(-79,9),(-77,4),(-80,-3),(-81,-6),(-77,-12),(-72,-18),(-70,-24),
 (-70,-32),(-72,-40),(-73,-48),(-70,-54),(-66,-55),(-64,-48),(-60,-40),
 (-57,-32),(-55,-25),(-50,-22),(-44,-23),(-40,-18),(-36,-10),(-35,-6),
 (-40,-3),(-45,-2),(-50,0),(-54,4),(-58,7),(-63,10),(-70,12),(-75,10),(-79,9)]
AFRICA = [(-17,15),(-16,22),(-14,28),(-9,32),(-5,35),(0,36),(10,37),(12,34),
 (20,32),(26,32),(31,31),(33,28),(35,23),(37,20),(39,15),(41,11),(44,11),
 (48,11),(51,12),(51,10),(46,4),(42,0),(40,-5),(40,-10),(38,-16),(35,-22),
 (33,-27),(29,-31),(24,-34),(19,-35),(17,-30),(15,-25),(13,-18),(12,-12),
 (12,-6),(9,-1),(9,4),(-8,5),(-13,8),(-17,12),(-17,15)]
AUSTRALIA = [(113,-22),(114,-30),(115,-35),(118,-35),(124,-33),(129,-32),(132,-32),
 (135,-35),(138,-35),(140,-38),(145,-38),(150,-37),(153,-32),(153,-27),
 (150,-22),(146,-19),(142,-15),(142,-11),(137,-12),(135,-15),(132,-12),
 (130,-13),(126,-14),(122,-17),(118,-20),(113,-22)]
UK = [(-5,50),(-3,53),(-5,56),(-3,58),(-1,57),(0,53),(1,51),(-1,50),(-5,50)]
JAPAN = [(130,31),(132,33),(134,34),(136,35),(138,35),(140,36),(141,39),
 (141,41),(140,43),(142,44),(144,44),(145,43),(143,41),(141,39),(139,37),
 (137,36),(135,34),(133,34),(131,33),(130,31)]
SUMATRA = [(95,5),(100,0),(104,-3),(106,-6),(104,-6),(100,-2),(97,2),(95,5)]
BORNEO = [(109,1),(113,4),(117,6),(119,1),(117,-2),(114,-3),(110,-3),(109,1)]
JAVA = [(105,-6),(110,-7),(114,-7),(114,-8),(108,-8),(105,-6)]
NEWGUINEA = [(131,-1),(136,-2),(141,-3),(146,-6),(147,-8),(143,-8),(139,-8),
 (135,-4),(132,-2),(131,-1)]
PHILIPPINES = [(120,18),(122,18),(122,14),(121,13),(120,14),(120,18)]
MADAGASCAR = [(44,-16),(47,-15),(50,-16),(49,-20),(47,-24),(44,-25),(43,-21),(44,-16)]
NEWZEALAND = [(167,-45),(171,-41),(174,-38),(176,-37),(178,-38),(174,-41),
 (172,-43),(169,-46),(167,-45)]

CONTINENTS = [EURASIA, NAMERICA, GREENLAND, SAMERICA, AFRICA, AUSTRALIA,
              UK, JAPAN, SUMATRA, BORNEO, JAVA, NEWGUINEA, PHILIPPINES,
              MADAGASCAR, NEWZEALAND]

def project(lon, lat, mx, my, mw, mh):
    """Equirectangular: lon -180..180, lat 85..-60."""
    x = mx + (lon + 180.0) / 360.0 * mw
    y = my + (85.0 - lat) / 145.0 * mh
    return (int(x), int(y))

def draw_map(cv, mx, my, mw, mh):
    cv.fill(mx, my, mw, mh, MAPSEA)
    for poly_ll in CONTINENTS:
        pts = [project(lon, lat, mx, my, mw, mh) for lon, lat in poly_ll]
        cv.poly(pts, MAPLAND)
    cv.rect(mx, my, mw, mh, NAVY, 1)

# ---------- story data: 42 items, all Friday 4 December 2026 (UTC) ----------
# Main cards: (num, region, cat, img, title, lines, source, status, why, lon, lat)
MAIN = [
 (1, 'EUROPE', 'CONFLICT', 'hero_kyiv',
  'KYIV MOURNS 13, HIT AGAIN',
  ['DAY OF MOURNING FOR 13 KILLED DEC 2-3.',
   'OVERNIGHT STRIKE KILLS 2, WOUNDS 17.'],
  'KYIV INDEPENDENT', 'CONFIRMED',
  'WHY: DEADLIEST STRIKES ON CIVILIANS IN MONTHS.',
  30.52, 50.45),
 (2, 'ASIA', 'UNREST', 'hero_papua',
  'PAPUA RIOT DEATH TOLL: 62',
  ['POLICE CONFIRM 62 DEAD, 69 HURT, 11,111 FLEE.',
   'WAMENA WORST HIT WITH 39 DEAD.'],
  'AL JAZEERA', 'CONFIRMED',
  'WHY: INDONESIA\u2019S DEADLIEST UNREST IN YEARS.',
  138.95, -4.10),
 (3, 'MIDDLE EAST', 'CLAIM', 'hero_hormuz',
  'IRAN: 3 TANKERS HIT MINES',
  ['TEHRAN CLAIMS BLASTS AT SEA: NO SHIPS NAMED,',
   'NO PROOF. US CALLED A LIKE CLAIM FALSE DEC 1.'],
  'IRNA / REUTERS', 'UNCONFIRMED',
  'WHY: FIRST TANKER HITS IN THE STRAIT SINCE JUNE.',
  56.3, 26.5),
]

# Medium cards: (num, region, cat, img, title, lines, source, lon, lat)
MEDIUM = [
 (4, 'AMERICAS', 'ECONOMY', 'med_jobs',
  'US JOBS FALL BY 6,000',
  ['JOBLESS 4.0%, A 2025 LOW. PAYROLLS',
   'MISS BY 96,000.'],
  'REUTERS', -77.0, 38.9),
 (5, 'AMERICAS', 'TECH', 'med_nvidia',
  'NVIDIA DELAYS 10-Q',
  ['SHARES -7.8% ON FAULT. FILING DELAYED',
   'AFTER CONTROL LAPSE.'],
  'WSJ', -121.96, 37.37),
 (6, 'AMERICAS', 'CRYPTO', 'med_bitcoin',
  'BITCOIN FALLS BELOW $50,000',
  ['DOWN 61% FROM OCT PEAK. FIRST TIME',
   'SINCE AUG 2024.'],
  'INVESTOPEDIA', -74.0, 40.7),
 (7, 'ASIA', 'ECONOMY', 'med_india',
  'INDIA HIKES RATE TO 6.00%',
  ['STEEPEST HIKE IN 4 YEARS. GDP SEEN',
   'AT 7.5%.'],
  'ECONOMIC TIMES', 77.2, 28.6),
 (8, 'AMERICAS', 'TECH', 'med_tsmc',
  'TSMC BREAKS GROUND',
  ['TRUMP TOUTS $100BN. 5TH PHOENIX FAB',
   'UNDER WAY.'],
  'AP', -112.0, 33.6),
 (9, 'OCEANIA', 'CLIMATE', 'med_sydney',
  'SYDNEY ROASTS AT 41.7\u00b0',
  ['HOTTEST DEC DAY SINCE 2005. AIRPORT',
   'HIT 41.7C.'],
  'BOM', 151.21, -33.87),
 (10, 'ASIA', 'JUSTICE', 'med_yoon',
  'YOON GETS 23 YEARS',
  ['CUT FROM 30 YEARS ON APPEAL. EX-MINISTER',
   'ALSO 23.'],
  'YONHAP', 126.98, 37.57),
 (11, 'AMERICAS', 'JUSTICE', 'med_bolton',
  'BOLTON GETS 6 MONTHS IN JAIL',
  ['$2.25M FINE, PENSION SEIZED.',
   'SURRENDER FEB 8.'],
  'WSJ', -76.9, 39.0),
 (12, 'EUROPE', 'SPORT', 'med_chess',
  'CHESS GAME 9 DRAWN',
  ['SINDAROV LEADS 5.5-3.5. 41 MOVES',
   'IN GENEVA.'],
  'CHESS.COM', 6.14, 46.2),
 (13, 'MIDDLE EAST', 'CONFLICT', 'med_saudi',
  'SAUDI DOWNS MISSILE',
  ['CRUISE MISSILE OVER RIYADH. DRONE',
   'ALSO DOWNED.'],
  'ANADOLU', 46.7, 24.7),
 (14, 'ASIA', 'DIPLOMACY', 'med_kim',
  'KIM HOME AFTER CHINA TRIP',
  ['FIRST STATE VISIT IN 40+ YEARS. XI TALKS',
   '\u201cNEW STAGE\u201d OF TIES.'],
  'REUTERS', 125.75, 39.0),
 (15, 'AMERICAS', 'MARKETS', 'med_airout',
  'STOCKS ROUT ON TECH FEARS',
  ['COREWEAVE -12%, ORACLE -9%, KOSPI -5%.',
   'OPENAI REVENUE FEARS SPREAD.'],
  'XTB', -74.0, 40.7),
]

# ALSO list: (num, region, headline, lon, lat)
ALSO = [
 (16, 'AMERICAS', 'OPENAI REVENUE STALLS', -122.42, 37.77),
 (17, 'AMERICAS', 'NASDAQ SLUMPS 2.37%', -74.0, 40.7),
 (18, 'OCEANIA', 'WOOLWORTHS BREACH, 14M HIT', 151.21, -33.87),
 (19, 'AMERICAS', 'MACHINE CAPTIONS 645 IMAGES', -71.1, 42.37),
 (20, 'AFRICA', 'RAJOELINA WARRANT ISSUED', 47.5, -18.9),
 (21, 'AFRICA', 'TUNISIA BOAT SINKS, 23 DEAD', 10.18, 36.8),
 (22, 'AFRICA', 'COETZEE SETS 50M BACK RECORD', 116.4, 39.9),
 (23, 'AFRICA', 'MOZAMBIQUE DEBT RELIEF NEAR', 32.58, -25.97),
 (24, 'MIDDLE EAST', 'F-16 DOWN NEAR HORMUZ', 56.3, 26.5),
 (25, 'MIDDLE EAST', 'UN URGES GAZA AID ACCESS', 34.47, 31.5),
 (26, 'EUROPE', 'UKRAINE HITS ARMS PLANTS', 30.52, 50.45),
 (27, 'EUROPE', 'ESTONIA VOWS BALTIC CLOSURE', 24.75, 59.44),
 (28, 'EUROPE', '5 DIE AT RUSSIAN NUCLEAR SITE', 43.33, 54.93),
 (29, 'EUROPE', 'EU ACCUSES META OVER SCAM ADS', 4.35, 50.85),
 (30, 'ASIA', 'NORTH KOREA SUB NEARLY DONE', 128.2, 40.0),
 (31, 'ASIA', 'SOFTBANK SHARES FALL 7%', 139.69, 35.68),
 (32, 'AMERICAS', 'LATAM URGES UN TO PICK CHIEF', -74.0, 40.7),
 (33, 'OCEANIA', 'NZ GIVES $20M FOR DROUGHT', 174.78, -41.29),
 (34, 'AMERICAS', 'MILEI TAKES MERCOSUR CHAIR', -56.16, -34.9),
 (35, 'MIDDLE EAST', 'NETANYAHU BACKS OCT 7 INQUIRY', 35.21, 31.77),
 (36, 'MIDDLE EAST', 'GAZA CAMPS DECLARED DISASTER ZONES', 34.47, 31.5),
 (37, 'AFRICA', 'KENYA\u2019S FIRST OIL REACHES MOMBASA', 39.67, -4.05),
 (38, 'AFRICA', 'META AXES 1.8M SEXTORTION ACCOUNTS', 3.38, 6.52),
 (39, 'ASIA', 'SARA DUTERTE TAKES THE STAND', 120.98, 14.6),
 (40, 'EUROPE', 'ITALY STRIKE GROUNDS 256 FLIGHTS', 12.5, 41.9),
 (41, 'AMERICAS', 'UTAH 34, TEXAS TECH 33', -97.1, 32.7),
 (42, 'AMERICAS', 'IGUANA PROTEIN SLASHES DENGUE', -111.89, 40.77),
]

NUMBERS = [
 ('62', 'PAPUA DEAD'),
 ('13', 'KYIV MOURNED'),
 ('6.00%', 'INDIA RATE'),
 ('-6,000', 'US JOBS'),
 ('-2.37%', 'NASDAQ'),
 ('41.7\u00b0', 'SYDNEY HEAT'),
]

TIMELINE = [
 ('04:30', 'INDIA HIKES RATE'),
 ('09:39', 'IRAN TANKER CLAIM'),
 ('13:30', 'US JOBS FALL'),
 ('14:00', 'CHESS GAME 9'),
 ('19:33', 'BOLTON SENTENCED'),
 ('20:00', 'TSMC GROUNDBREAKING'),
]

REGION_COUNTS = [
 ('EUROPE', 7), ('MIDDLE EAST', 6), ('ASIA', 7),
 ('AFRICA', 6), ('AMERICAS', 13), ('OCEANIA', 3),
]

# ---------- layout ----------
MX = 10
RX = W - 10

def draw_badge(cv, x, y, num, region, cat, status=None):
    """Number circle + region/cat label. Returns x after the label."""
    rc = REGION_COLOR[region]
    cv.circle(x + 7, y + 6, 7, RED)
    numtxt = str(num)
    cv.text(x + 7 - cv.text_w(1, numtxt) // 2, y + 3, 1, CREAM, numtxt)
    lab = region + ' \u00b7 ' + cat
    cv.text(x + 17, y + 3, 1, rc, lab)
    return x + 17 + cv.text_w(1, lab)

def draw_status(cv, x, y, status):
    col = GREEN if status == 'CONFIRMED' else DARKRED
    w = cv.text_w(1, status) + 8
    cv.fill(x - w, y, w, 11, col)
    cv.text(x - w + 4, y + 2, 1, CREAM, status)
    return x - w

def render(base_dir, out_path):
    assets = load_assets(base_dir)
    cv = Canvas(W, H, PAPER)
    cv.rect(0, 0, W, H, RED, 4)

    # top bar
    cv.text(MX, 8, 1, INK, 'THE WORLD ON ONE PAGE')
    cv.text_c(W // 2, 8, 1, GREY, 'DAY 338 OF 2026')
    right = '42 STORIES \u00b7 6 REGIONS'
    cv.text(RX - cv.text_w(1, right), 8, 1, INK, right)

    # date
    cv.text_c(W // 2, 24, 8, INK, '4 DECEMBER 2026')

    # subtitle
    sub = 'KYIV MOURNS 13 \u00b7 PAPUA RIOTS KILL 62 \u00b7 IRAN CLAIMS 3 TANKERS HIT MINES'
    cv.text_c(W // 2, 84, 2, RED, sub, italic=True)

    # number row
    y0 = 100
    cw = (RX - MX) // 6
    for i, (big, lab) in enumerate(NUMBERS):
        x = MX + i * cw
        cv.text_c(x + cw // 2, y0, 3, NAVY, big)
        cv.text_c(x + cw // 2, y0 + 24, 1, GREY, lab)
        if i:
            cv.vline(x, y0 + 2, 28, GREY, 1)
    cv.hline(MX, y0 + 32, RX - MX, GREY, 1)

    # UTC timeline
    ty = 136
    cv.fill(MX, ty, RX - MX, 20, NAVY)
    cv.text(MX + 6, ty + 6, 1, (0, 200, 200), 'UTC')
    seg = (RX - MX - 50) // len(TIMELINE)
    for i, (t, lab) in enumerate(TIMELINE):
        x = MX + 50 + i * seg
        cv.text(x, ty + 6, 1, (0, 200, 200), t)
        cv.text(x + 34, ty + 6, 1, CREAM, lab)

    # main cards
    my = 160
    mcw = 329
    mgap = 8
    for i, (num, region, cat, img, title, lines, src, status, why, lon, lat) in enumerate(MAIN):
        x = MX + i * (mcw + mgap)
        cv.blit(assets[img], x, my, mcw, 130)
        by = my + 134
        draw_badge(cv, x, by, num, region, cat, status)
        draw_status(cv, x + mcw, by, status)
        tlines = cv.wrap(title, 2, mcw)
        yy = by + 16
        for ln in tlines[:2]:
            cv.text(x, yy, 2, NAVY, ln)
            yy += 15
        yy = by + 34
        for ln in lines:
            cv.text(x, yy, 1, INK, ln)
            yy += 10
        cv.text(x, by + 56, 1, GREY, 'SOURCE: ' + src)
        # why box
        wy = my + 206
        cv.fill(x, wy, mcw, 20, RED)
        cv.text(x + 5, wy + 6, 1, CREAM, why)

    # more-of-the-day header
    hy = 398
    cv.text(MX, hy, 2, NAVY, 'MORE OF THE DAY')
    rlab = 'EVERY PICTURE DATED, EVERY STORY SOURCED'
    cv.text(RX - cv.text_w(1, rlab), hy + 4, 1, GREY, rlab)
    cv.hline(MX, hy + 16, RX - MX, RED, 2)

    # medium grid: 4 cols x 3 rows
    gy = 420
    gw = 245
    ggap = 8
    gh = 128
    rgap = 6
    for i, (num, region, cat, img, title, lines, src, lon, lat) in enumerate(MEDIUM):
        col = i % 4
        row = i // 4
        x = MX + col * (gw + ggap)
        y = gy + row * (gh + rgap)
        cv.blit(assets[img], x, y, gw, 70)
        by = y + 73
        draw_badge(cv, x, by, num, region, cat)
        tlines = cv.wrap(title, 1, gw)
        yy = by + 13
        for ln in tlines[:2]:
            cv.text(x, yy, 1, NAVY, ln)
            cv.text(x + 1, yy, 1, NAVY, ln)
            yy += 9
        yy += 2
        for ln in lines:
            cv.text(x, yy, 1, INK, ln)
            yy += 9
        cv.text(x, yy + 1, 1, GREY, 'SOURCE: ' + src)

    # bottom headers
    bhy = 818
    cv.text(MX, bhy, 2, NAVY, 'WHERE IT HAPPENED')
    cv.text(MX + 510, bhy, 2, NAVY, 'ALSO ON FRIDAY 4 DECEMBER 2026')
    cv.hline(MX, bhy + 16, RX - MX, RED, 2)

    # map
    mapx, mapy, mapw, maph = MX, 838, 495, 130
    draw_map(cv, mapx, mapy, mapw, maph)
    # pins for all 42 stories, fanned out in a star pattern when clustered
    placed = []
    allpins = []
    for item in MAIN:
        allpins.append((item[0], item[1], item[9], item[10]))
    for item in MEDIUM:
        allpins.append((item[0], item[1], item[7], item[8]))
    for item in ALSO:
        allpins.append((item[0], item[1], item[3], item[4]))
    offsets = [(0, 0), (14, 0), (-14, 0), (0, -14), (0, 14),
               (14, -14), (-14, -14), (14, 14), (-14, 14),
               (28, 0), (-28, 0), (0, -28), (0, 28),
               (28, -14), (-28, -14), (28, 14), (-28, 14),
               (42, 0), (-42, 0), (0, -42), (42, -14), (-42, -14)]
    for num, region, lon, lat in allpins:
        bx, by = project(lon, lat, mapx, mapy, mapw, maph)
        px, py = bx, by
        for dx, dy in offsets:
            px, py = bx + dx, by + dy
            if all((px - qx) ** 2 + (py - qy) ** 2 >= 13 * 13 for qx, qy in placed):
                break
        placed.append((px, py))
        rc = REGION_COLOR[region]
        cv.circle(px, py, 6, rc)
        cv.ring(px, py, 6, CREAM)
        numtxt = str(num)
        cv.text(px - cv.text_w(1, numtxt) // 2, py - 3, 1, CREAM, numtxt)
    # region counts under the map
    counts = '  '.join('%s %d' % (r, n) for r, n in REGION_COUNTS)
    cv.text_c(mapx + mapw // 2, 972, 1, GREY, counts)

    # ALSO list, two columns
    ax = MX + 510
    aw = RX - ax
    colw = aw // 2
    for i, (num, region, head, lon, lat) in enumerate(ALSO):
        col = 0 if i < 14 else 1
        row = i if i < 14 else i - 14
        x = ax + col * colw
        y = 838 + row * 10
        rc = REGION_COLOR[region]
        cv.text(x, y, 1, rc, str(num))
        cv.text(x + 14, y, 1, INK, head)

    # date check
    dy = 986
    cv.rect(MX, dy, RX - MX, 26, RED, 2)
    cv.text(MX + 8, dy + 5, 1, RED, 'DATE CHECK: EVERY STORY IS FROM FRIDAY 4 DECEMBER 2026.')
    cv.text(MX + 8, dy + 15, 1, RED,
            'EXCLUDED AS DEC 3: SINGAPORE SILO BLAST \u00b7 CARNEY CLIMATE U-TURN \u00b7 UK REACTOR PLAN.')

    write_png(out_path, W, H, cv.bytes())


def main():
    base = os.path.dirname(os.path.abspath(__file__))
    outdir = os.environ.get('MAKEFUN_OUTPUT_DIR', '')
    if outdir:
        out = os.path.join(outdir, 'entry.png')
    else:
        out = os.path.join(base, 'entry.png')
    render(base, out)
    print('wrote', out)


if __name__ == '__main__':
    main()
