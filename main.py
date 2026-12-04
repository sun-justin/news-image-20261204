#!/usr/bin/env python3
"""Friday 4 December 2026 in one image.

A broadsheet drawn entirely in code: 37 dated stories, 9 regions, 13
numbered cards with drawn scenes, a numbered world map, a UTC timeline,
a stats strip, a region breakdown, a DATE CHECK box and a HOW SURE
legend. Standard library only (zlib + struct for the PNG writer).
Deterministic: two runs write byte-identical output.

Run:  python3 main.py
Out:  /output/entry.png  (or $ENTRY_OUT when set)
"""

import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (247, 242, 231)
PAPER2 = (241, 235, 220)
INK = (26, 26, 26)
INK2 = (74, 70, 62)
RULE = (26, 26, 26)
RED = (163, 22, 33)
BLUE = (31, 78, 121)
GREEN = (46, 107, 52)
GOLD = (146, 104, 16)
GREY = (128, 122, 110)
LIGHT = (214, 206, 190)
SEA = (208, 222, 228)
LAND = (232, 222, 196)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
CREAM = (252, 248, 238)


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def hline(self, x0, x1, y, c, t=1):
        if x1 < x0:
            x0, x1 = x1, x0
        for yy in range(y, y + t):
            for x in range(max(0, x0), min(self.w, x1 + 1)):
                self.set(x, yy, c)

    def vline(self, x, y0, y1, c, t=1):
        if y1 < y0:
            y0, y1 = y1, y0
        for xx in range(x, x + t):
            for y in range(max(0, y0), min(self.h, y1 + 1)):
                self.set(xx, y, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        x, y = x0, y0
        while True:
            for a in range(t):
                for b in range(t):
                    self.set(x + a - t // 2, y + b - t // 2, c)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def rect(self, x, y, w, h, c):
        for yy in range(y, y + h):
            self.hline(x, x + w - 1, yy, c)

    def rect_outline(self, x, y, w, h, c, t=1):
        self.hline(x, x + w - 1, y, c, t)
        self.hline(x, x + w - 1, y + h - t, c, t)
        self.vline(x, y, y + h - 1, c, t)
        self.vline(x + w - t, y, y + h - 1, c, t)

    def circle(self, cx, cy, r, c, fill=True):
        if fill:
            for yy in range(cy - r, cy + r + 1):
                dx = int((r * r - (yy - cy) ** 2) ** 0.5)
                self.hline(cx - dx, cx + dx, yy, c)
        else:
            for a in range(360):
                import math
                x = int(round(cx + r * math.cos(math.radians(a))))
                y = int(round(cy + r * math.sin(math.radians(a))))
                self.set(x, y, c)

    def ellipse(self, cx, cy, rx, ry, c):
        for yy in range(cy - ry, cy + ry + 1):
            t = (yy - cy) / ry if ry else 0
            dx = int(rx * (max(0.0, 1 - t * t)) ** 0.5)
            self.hline(cx - dx, cx + dx, yy, c)

    def polygon(self, pts, c):
        # scanline fill of a simple polygon
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.hline(int(round(xs[i])), int(round(xs[i + 1])), y, c)

    def vgrad(self, x, y, w, h, c0, c1):
        for yy in range(h):
            t = yy / max(1, h - 1)
            c = tuple(int(c0[i] + (c1[i] - c0[i]) * t) for i in range(3))
            self.hline(x, x + w - 1, y + yy, c)

    def to_png(self):
        raw = bytearray()
        stride = self.w * 3
        for y in range(self.h):
            raw.append(0)
            raw += self.px[y * stride:(y + 1) * stride]
        comp = zlib.compress(bytes(raw), 9)

        def chunk(kind, data):
            out = struct.pack(">I", len(data)) + kind + data
            return out + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)
        png = b"\x89PNG\r\n\x1a\n"
        png += chunk(b"IHDR", ihdr)
        png += chunk(b"IDAT", comp)
        png += chunk(b"IEND", b"")
        return png

# ---------------------------------------------------------------- vector font
# Hand-drawn single-stroke serif glyphs on a 10 x 12 grid (baseline y=12,
# descenders to y=15). Each glyph: (advance width, [strokes]); a stroke is
# a polyline "x,y x,y ...". Vertical stems get small serif ticks at their
# ends when rendered, which is what makes the face read as a serif face.
GLYPHS = {
    'A': (9, ['1,12 5,0 9,12', '3,8 7,8']),
    'B': (9, ['1,0 1,12', '1,0 6,0 8,1 9,3 8,5 6,6 1,6',
              '1,6 6,6 8,7 9,9 8,11 6,12 1,12']),
    'C': (9, ['8,1 6,0 4,0 2,2 1,4 1,8 2,10 4,12 6,12 8,11']),
    'D': (9, ['1,0 1,12', '1,0 6,0 8,2 9,4 9,8 8,10 6,12 1,12']),
    'E': (8, ['1,0 1,12', '1,0 7,0', '1,6 6,6', '1,12 7,12']),
    'F': (8, ['1,0 1,12', '1,0 7,0', '1,6 6,6']),
    'G': (9, ['8,1 6,0 4,0 2,2 1,4 1,8 2,10 4,12 6,12 8,11 8,8 5,8']),
    'H': (9, ['1,0 1,12', '9,0 9,12', '1,6 9,6']),
    'I': (5, ['2,0 2,12']),
    'J': (8, ['7,0 7,11 6,12 3,12 2,11', '5,0 8,0']),
    'K': (9, ['1,0 1,12', '8,0 1,7', '3,5 8,12']),
    'L': (8, ['1,0 1,12', '1,12 7,12']),
    'M': (11, ['1,12 1,0 5,8 9,0 9,12']),
    'N': (10, ['1,12 1,0 9,12 9,0']),
    'O': (10, ['5,0 8,1 9,3 9,9 8,11 5,12 2,11 1,9 1,3 2,1 5,0']),
    'P': (9, ['1,0 1,12', '1,0 6,0 8,1 9,3 8,5 6,6 1,6']),
    'Q': (10, ['5,0 8,1 9,3 9,9 8,11 5,12 2,11 1,9 1,3 2,1 5,0',
               '6,9 9,12']),
    'R': (9, ['1,0 1,12', '1,0 6,0 8,1 9,3 8,5 6,6 1,6', '5,6 9,12']),
    'S': (9, ['8,1 6,0 4,0 2,1 1,3 1,5 3,6 6,6 8,7 9,9 8,11 6,12 3,12 1,11']),
    'T': (9, ['1,0 9,0', '5,0 5,12']),
    'U': (9, ['1,0 1,9 2,11 4,12 6,12 8,11 9,9 9,0']),
    'V': (9, ['1,0 5,12 9,0']),
    'W': (12, ['1,0 3,12 6,4 8,12 11,0']),
    'X': (9, ['1,0 9,12', '9,0 1,12']),
    'Y': (9, ['1,0 5,6 9,0', '5,6 5,12']),
    'Z': (9, ['1,0 9,0 1,12 9,12']),
    'a': (8, ['7,5 8,6 8,11 7,12 4,12 3,11 3,7 4,5 7,5', '8,5 8,12']),
    'b': (8, ['2,0 2,12', '2,7 5,5 7,6 8,8 7,11 5,12 2,12']),
    'c': (8, ['8,6 7,5 4,5 3,7 3,10 4,12 7,12 8,11']),
    'd': (8, ['7,0 7,12', '7,7 4,5 2,6 1,8 2,11 4,12 7,12']),
    'e': (8, ['7,6 6,5 4,5 3,7 3,10 4,12 7,12 8,11', '3,8 8,8']),
    'f': (7, ['5,12 5,2 6,0 8,0', '3,4 7,4']),
    'g': (8, ['7,5 8,6 8,11 7,12 4,12 3,11 3,7 4,5 7,5',
              '8,5 8,13 7,15 4,15 3,14']),
    'h': (8, ['2,0 2,12', '2,7 5,5 7,6 8,8 8,12']),
    'i': (4, ['2,0 2,1', '2,5 2,12']),
    'j': (4, ['2,0 2,1', '2,5 2,13 1,15']),
    'k': (8, ['2,0 2,12', '7,5 2,9', '4,7 8,12']),
    'l': (4, ['2,0 2,12']),
    'm': (11, ['2,5 2,12', '2,5 4,5 5,6 5,12', '5,5 7,5 8,6 8,12']),
    'n': (8, ['2,5 2,12', '2,5 4,5 6,6 6,12']),
    'o': (8, ['4,5 6,5 7,7 7,10 6,12 4,12 3,10 3,7 4,5']),
    'p': (8, ['2,5 2,15', '2,7 5,5 7,6 8,8 7,11 5,12 2,12']),
    'q': (8, ['7,5 7,15', '7,7 4,5 2,6 1,8 2,11 4,12 7,12']),
    'r': (7, ['2,5 2,12', '2,7 4,5 6,5 7,6']),
    's': (8, ['7,5 5,5 3,6 3,8 5,9 7,9 8,11 7,12 4,12 3,11']),
    't': (7, ['4,0 4,12 5,12 6,11', '2,4 6,4']),
    'u': (8, ['2,5 2,11 3,12 5,12 6,11 6,5', '6,5 6,12']),
    'v': (8, ['1,5 4,12 7,5']),
    'w': (11, ['1,5 3,12 5,6 7,12 9,5']),
    'x': (8, ['1,5 7,12', '7,5 1,12']),
    'y': (8, ['1,5 4,11 7,5', '4,11 4,14 3,15 1,15']),
    'z': (8, ['1,5 7,5 1,12 7,12']),
    '0': (9, ['4,0 6,0 8,2 9,4 9,8 8,10 6,12 4,12 2,10 1,8 1,4 2,2 4,0']),
    '1': (7, ['3,2 5,0 5,12', '2,12 6,12']),
    '2': (9, ['2,2 4,0 6,0 8,2 8,4 3,12 8,12']),
    '3': (9, ['2,1 5,0 7,0 8,2 7,4 5,5 7,6 8,8 7,11 5,12 2,12']),
    '4': (9, ['6,0 6,12', '2,8 8,8', '6,0 1,8']),
    '5': (9, ['8,0 2,0 2,5 6,5 8,6 8,9 7,11 5,12 2,12']),
    '6': (9, ['8,1 6,0 4,1 3,3 3,8 4,11 6,12 8,11 9,9 9,7 7,5 4,5']),
    '7': (9, ['1,0 9,0 5,12']),
    '8': (9, ['4,0 6,0 8,2 8,4 6,6 4,6 2,4 2,2 4,0',
              '4,6 6,6 8,8 8,10 6,12 4,12 2,10 2,8 4,6']),
    '9': (9, ['2,11 4,12 6,11 7,9 7,4 6,1 4,0 2,1 1,3 1,5 3,7 6,7']),
    ' ': (4, []),
    '.': (4, ['2,11 2,12']),
    ',': (4, ['2,11 2,12 1,14']),
    ':': (4, ['2,5 2,6', '2,11 2,12']),
    ';': (4, ['2,5 2,6', '2,11 2,12 1,14']),
    '!': (4, ['2,0 2,9', '2,11 2,12']),
    '?': (8, ['2,2 3,0 6,0 7,2 7,4 5,6 5,8', '5,11 5,12']),
    "'": (4, ['2,0 1,3']),
    '"': (6, ['2,0 1,3', '5,0 4,3']),
    '(': (5, ['4,0 2,3 2,9 4,12']),
    ')': (5, ['1,0 3,3 3,9 1,12']),
    '-': (8, ['1,7 7,7']),
    '—': (10, ['0,7 9,7']),
    '·': (4, ['2,6 2,7']),
    '•': (5, ['2,6 4,6 4,8 2,8 2,6']),
    '%': (11, ['2,1 2,3 3,4 4,3 4,1 3,0 2,1',
               '7,8 7,10 8,11 9,10 9,8 8,7 7,8', '9,0 2,12']),
    '$': (9, ['7,1 6,0 4,0 2,1 2,4 4,5 6,5 8,6 8,9 6,12 4,12 2,11',
              '5,0 5,12']),
    '£': (9, ['8,1 7,0 3,0 2,2 2,5 7,5', '2,8 7,8', '2,5 2,11 3,12 7,12']),
    '€': (9, ['8,2 6,0 4,1 3,3 3,9 4,11 6,12 8,10', '2,5 6,5', '2,8 6,8']),
    '/': (8, ['7,0 2,12']),
    '&': (9, ['7,0 5,1 4,3 5,5 8,7 9,9 8,11 6,12 4,12 3,11',
              '4,3 2,5 2,7 3,9']),
    '+': (9, ['5,3 5,11', '1,7 9,7']),
    '=': (9, ['1,5 8,5', '1,9 8,9']),
    '°': (6, ['2,1 4,1 5,3 4,5 2,5 1,3 2,1']),
    '*': (8, ['4,2 4,10', '1,4 7,8', '7,4 1,8']),
    '#': (10, ['4,0 3,12', '7,0 6,12', '1,4 9,4', '1,8 9,8']),
    '@': (11, ['9,4 8,2 5,2 3,4 3,8 4,10 7,10 9,8 9,5 7,4 5,5 5,8 6,9']),
    '_': (9, ['1,12 8,12']),
    '[': (5, ['4,0 1,0 1,12 4,12']),
    ']': (5, ['1,0 4,0 4,12 1,12']),
    '<': (7, ['6,2 2,6 6,10']),
    '>': (7, ['1,2 5,6 1,10']),
    '~': (8, ['1,7 2,5 4,5 5,7 7,7']),
    '\\': (8, ['1,0 7,12']),
    '|': (4, ['2,0 2,12']),
    '^': (8, ['1,6 4,2 7,6']),
    '`': (5, ['2,0 4,3']),
}

TRACK = 0.6  # extra units of space between glyphs


def _parse(stroke):
    pts = []
    for tok in stroke.split():
        x, y = tok.split(',')
        pts.append((int(x), int(y)))
    return pts


def text_width(text, scale):
    w = 0.0
    for ch in text:
        g = GLYPHS.get(ch)
        if g is None:
            raise ValueError('no glyph for %r' % ch)
        w += g[0] + TRACK
    return w * scale


def draw_text(cv, x, y, text, scale, color, bold=False):
    """Draw text with baseline at y (y = bottom of cap height)."""
    lw = max(1, int(round(scale * 1.7)))
    cx = float(x)
    for ch in text:
        adv, strokes = GLYPHS[ch]
        for stroke in strokes:
            pts = _parse(stroke)
            for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                x0 = int(round(cx + ax * scale))
                y0 = int(round(y - 12 * scale + ay * scale))
                x1 = int(round(cx + bx * scale))
                y1 = int(round(y - 12 * scale + by * scale))
                cv.line(x0, y0, x1, y1, color, lw)
                if bold:
                    cv.line(x0 + 1, y0, x1 + 1, y1, color, lw)
                # serif ticks on long vertical stems
                if ax == bx and abs(by - ay) >= 6:
                    tick = max(1, int(round(1.8 * scale)))
                    for yy, xx in ((ay, ax), (by, bx)):
                        ty = int(round(y - 12 * scale + yy * scale))
                        tx = int(round(cx + xx * scale))
                        cv.hline(tx - tick, tx + tick, ty, color, lw)
                        if bold:
                            cv.hline(tx - tick + 1, tx + tick + 1, ty, color, lw)
        cx += (adv + TRACK) * scale
    return cx


def wrap(text, scale, max_w):
    """Word-wrap to lines fitting max_w; returns list of lines."""
    lines = []
    for para in text.split('\n'):
        words = para.split(' ')
        cur = ''
        for wd in words:
            trial = (cur + ' ' + wd).strip()
            if text_width(trial, scale) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = wd
        if cur:
            lines.append(cur)
    return lines


def draw_lines(cv, x, y, lines, scale, color, leading, bold=False):
    for ln in lines:
        draw_text(cv, x, y, ln, scale, color, bold)
        y += leading
    return y

# ---------------------------------------------------------------- the news
# Every card: number, place, tag, headline, body, sources, region, map pin.
# Bodies are written from the outlets named; every figure in a body was
# read in a source story. All 37 stories are dated 4 Dec with a UTC time.
CARDS = [
    dict(n=1, place='NEW DELHI', tag='OFFICIAL', region='S. ASIA',
         utc='09:58',
         head='INDIA VOTES 33% OF SEATS FOR WOMEN IN A BIGGER HOUSE',
         body=('Parliament clears three bills tying the quota to delimitation. '
               'The Rajya Sabha passes them 177-65 after 16 hours of debate; '
               'the Lok Sabha had voted 363-166. The House grows from 543 to '
               '850 seats, about 273 of them reserved for women, in time for '
               'the 2029 election. Half the states must still ratify.'),
         src='Hindu BusinessLine - LawBeat - TBS News - Informist',
         pin=(77.2, 28.6)),
    dict(n=2, place='PACIFIC', tag='OFFICIAL', region='SE ASIA & PACIFIC',
         utc='19:22',
         head='STRONGEST EL NINO ON RECORD TO PEAK IN DECEMBER',
         body=('The WMO says Pacific seas will run 3.7C above normal in '
               'December and 3.8C in January, beating the 2.6C peak of '
               '2015-16. The event is "literally off our monitoring charts".'),
         src='WMO - AFP - UN News - BusinessDay',
         pin=(-150.0, 0.0)),
    dict(n=3, place='WASHINGTON', tag='CONFIRMED', region='N. AMERICA',
         utc='21:35',
         head='HUANG ADMITS NVIDIA CHIPS WERE SMUGGLED TO CHINA',
         body=('Nvidia\'s CEO tells the Senate that advanced chips reached '
               'China via an intermediary, after a scandal wiped $1.5TN off '
               'its value. Senators demand his resignation.'),
         src='CBS News - NPR - Blockonomi - Fox News',
         pin=(-77.0, 38.9)),
    dict(n=4, place='KATHMANDU', tag='OFFICIAL', region='S. ASIA',
         utc='05:38',
         head='NEPAL DECLARES 3,915 MISSING DEAD; FLOOD TOLL 5,366',
         body=('The disaster authority declares 3,915 missing dead, taking '
               'the August flood toll to 5,366, including 623 foreigners '
               'from 19 countries.'),
         src='AFP - CNN - BBC - NDRRMA',
         pin=(85.3, 27.7)),
    dict(n=5, place='CORUM', tag='OFFICIAL', region='E. EUROPE',
         utc='12:01',
         head='5.5 QUAKE SHAKES CENTRAL TURKEY, FELT IN ANKARA',
         body=('AFAD puts the Iskilip quake at 15:01 local time, 12.03 km '
               'deep, with a 3.9 aftershock six minutes later. No deaths '
               'reported.'),
         src='AFAD - Xinhua - TBS News',
         pin=(34.8, 40.5)),
    dict(n=6, place='RAFAH', tag='CONFIRMED', region='MIDDLE EAST',
         utc='18:56',
         head='500 PEACEKEEPERS TO ENTER GAZA WITHIN 60 DAYS',
         body=('The force commander says troops will deploy to Rafah to '
               'disarm Hamas, after Israel approved a limited pilot. Morocco '
               'and Uganda go first.'),
         src='Reuters - Xinhua - TBS News',
         pin=(34.25, 31.3)),
    dict(n=7, place='BRUSSELS', tag='CONFIRMED', region='W. EUROPE',
         utc='10:30',
         head='RUBIO WARNS UKRAINE WAR COULD "METASTASIZE"',
         body=('At NATO, Rubio warns of "almost unimaginable" dangers as '
               'Russian missiles enter Poland and Ukraine hits ships in the '
               'Gulf of Finland.'),
         src='Reuters - SRN News - Al Jazeera',
         pin=(4.35, 50.85)),
    dict(n=8, place='FORT HOOD', tag='CONFIRMED', region='N. AMERICA',
         utc='14:00',
         head='FIRING SQUAD SET FOR SATURDAY AFTER COURT RULING',
         body=('The 10th Circuit clears the way to execute Nidal Hasan, who '
               'killed 13 in 2009, the first US military execution since '
               '1961.'),
         src='AP - Marine Corps Times - KTRH',
         pin=(-97.8, 31.1)),
    dict(n=9, place='LONDON', tag='REPORTED', region='W. EUROPE',
         utc='16:00',
         head='ASYLUM OVERHAUL "COULD COST £992M" OVER 10 YEARS',
         body=('The Refugee Council says 30-month checks mean 1.4m extra '
               'reviews and waits of up to 30 years. The Home Office rejects '
               'the £1bn figure.'),
         src='Refugee Council - The Guardian - Daily Fox',
         pin=(-0.1, 51.5)),
    dict(n=10, place='BRUSSELS', tag='OFFICIAL', region='W. EUROPE',
         utc='16:14',
         head='SUMMER WEATHER COST THE EU €112BN, STUDY FINDS',
         body=('Heat, drought and floods cost the EU €112BN, more than double '
               '2025\'s €43bn. Losses may reach €304bn by 2030; food prices '
               'rise 0.3-0.8 points.'),
         src='Nature - Morningstar - ECB',
         pin=(13.4, 52.5)),
    dict(n=11, place='JAYAPURA', tag='REPORTED', region='SE ASIA & PACIFIC',
         utc='08:00',
         head='AT LEAST 38 DEAD AS PAPUA UNREST SPREADS',
         body=('Riots in six regions follow false rumours of 18 students '
               'killed in Kendari. The government counts 38 dead; local '
               'media put the toll at 53.'),
         src='Amnesty - Reuters - AP',
         pin=(140.7, -2.5)),
    dict(n=12, place='SAN FRANCISCO', tag='CLAIM', region='E. ASIA',
         utc='12:15',
         head='AI "PROOF" OF RIEMANN LEAVES $1M PRIZE UNDECIDED',
         body=('Alpoge and Claude produced a 17.4m-line machine-checked proof '
               'of the 1859 puzzle. Clay has not decided who gets the '
               '$1 million.'),
         src='BBC News - TBS News - WinBuzzer',
         pin=(-122.4, 37.8)),
    dict(n=13, place='GENEVA', tag='CONFIRMED', region='W. EUROPE',
         utc='11:52',
         head='GUKESH STOPS THE SLIDE; SINDAROV LEADS 4.5-2.5',
         body=('The champion holds Game 7 in 48 moves with the French Defence '
               'after two straight losses. Sindarov needs three more points '
               'to reach 7.5.'),
         src='ChessBase - Chess.com - Lichess',
         pin=(6.1, 46.2)),
]

# 24 more dated stories: (number, headline, source, region)
ALSO = [
    (14, 'Syrian naval chief dies in Saudi drill', 'Dumpling', 'MIDDLE EAST'),
    (15, 'Amazon crime reaches 423 municipalities', 'Dumpling', 'LATIN AMERICA'),
    (16, 'Second Oregon dairy worker tests H5N1 positive', 'Dumpling', 'N. AMERICA'),
    (17, 'Wisconsin infant dies of congenital measles', 'Dumpling', 'N. AMERICA'),
    (18, 'DRC-Uganda rift threatens joint Congo ops', 'Dumpling', 'AFRICA'),
    (19, 'Eisenkot faces deadline to form coalition', 'Dumpling', 'MIDDLE EAST'),
    (20, 'South Korea plans 2m EVs a year by 2030', 'Korea News', 'E. ASIA'),
    (21, 'German EV sales pass hybrids in November', 'Germany Issue', 'W. EUROPE'),
    (22, 'Haaland hits milestone as City win again', 'Jagran', 'W. EUROPE'),
    (23, 'Gagan Narang confirmed as IOA president', 'Jagran', 'S. ASIA'),
    (24, 'UN seeks $2.8bn to fight hunger in Horn', 'Jagran', 'AFRICA'),
    (25, 'Nepal unveils Kathmandu Valley Vision 2040', 'Jagran', 'S. ASIA'),
    (26, 'Sweden signals deeper partnership with India', 'Jagran', 'W. EUROPE'),
    (27, "Romania's Dan rejects corruption speech claim", 'News Romania', 'E. EUROPE'),
    (28, 'Ecuador journalist Tomas Beltran murdered', 'News Ecuador', 'LATIN AMERICA'),
    (29, 'Kenya court allows case against IEBC chair', 'Kenya', 'AFRICA'),
    (30, 'Torino FC marks 120 years', 'Italy Issue', 'W. EUROPE'),
    (31, 'Russia summons French and British envoys', 'EU Issue', 'E. EUROPE'),
    (32, 'Settlers set fire to churches in West Bank', 'Air Media', 'MIDDLE EAST'),
    (33, 'Quebec presents eviction bill', 'Canada Issue', 'N. AMERICA'),
    (34, 'Abhishek Sharma stars for India in cricket', 'Jagran', 'S. ASIA'),
    (35, 'New Zealand recall McLeod, Knight for Bangladesh', 'Jagran', 'SE ASIA & PACIFIC'),
    (36, 'ADB approves $350m for Bangladesh schools', 'Jagran', 'S. ASIA'),
    (37, 'UAE quits Quad group on Sudan', 'Jagran', 'AFRICA'),
]

REGIONS = ['N. AMERICA', 'LATIN AMERICA', 'W. EUROPE', 'E. EUROPE',
           'MIDDLE EAST', 'AFRICA', 'S. ASIA', 'E. ASIA', 'SE ASIA & PACIFIC']

# (figure, label) — every figure must appear verbatim in a story body.
STATS = [('5,366', 'NEPAL TOLL'), ('177-65', 'RAJYA SABHA VOTE'),
         ('3.7C', 'EL NINO, DEC'), ('€112BN', 'EU SUMMER LOSSES'),
         ('$1.5TN', 'NVIDIA VALUE LOST'), ('423', 'AMAZON TOWNS')]

# (UTC time, what broke) — real times the day's news broke.
TIMELINE = [
    ('05:38', 'Nepal declares 3,915 missing dead'),
    ('09:58', 'Rajya Sabha passes bills 177-65'),
    ('12:01', '5.5 quake hits Corum, Turkey'),
    ('18:56', 'ISF: 500 troops to Gaza in 60 days'),
    ('19:22', 'WMO: strongest El Nino on record'),
    ('21:35', 'Huang grilled for four hours in Senate'),
    ('00:02', 'Warnock demands Huang resign'),
]

DATE_CHECK = ('LEFT OUT ON PURPOSE: Alaska 7.5 quake + tsunami warning, 30 Nov; '
              'Mexico 6.8 quake, 30 Nov; Myanmar bus crash, 24 dead, 29 Nov; '
              "Kim's China visit, 1-3 Dec; UN Lebanon report, 1 Dec; "
              'Mauritania boat, 1 Dec.')

MAP_PLACES = ['1 New Delhi', '2 Pacific', '3 Washington', '4 Kathmandu',
              '5 Corum', '6 Rafah', '7 Brussels', '8 Fort Hood', '9 London',
              '10 Berlin', '11 Jayapura', '12 San Francisco', '13 Geneva']

# ---------------------------------------------------------------- illustrations
# Each scene is drawn in a box (x, y, w, h). Small, specific, recognisable.

def scene_parliament(cv, x, y, w, h):
    cv.rect(x, y, w, h, (233, 224, 200))
    cx = x + w // 2
    cv.ellipse(cx, y + h // 5, w // 6, h // 6, (120, 90, 60))
    cv.rect(cx - w // 5, y + h // 4, 2 * w // 5, max(2, h // 20), (120, 90, 60))
    n = 5
    for i in range(n):
        ccx = x + w // 10 + i * (w * 4 // 5) // (n - 1)
        cv.vline(ccx, y + h // 3, y + 4 * h // 5, (90, 70, 50), 3)
    cv.hline(x + w // 12, x + w - w // 12, y + h // 3, (90, 70, 50), 3)
    cv.rect(x, y + 4 * h // 5, w, h // 5, GREEN)
    cv.vline(cx, y + 2, y + h // 6, INK, 1)
    cv.line(cx, y + 2, cx + w // 8, y + h // 12, RED, 2)


def scene_ocean(cv, x, y, w, h):
    cv.rect(x, y, w, h, (200, 224, 232))
    cv.circle(x + w - 18, y + 14, 10, (230, 150, 40))
    cv.circle(x + w - 18, y + 14, 14, (230, 150, 40))
    for k in range(3):
        yy = y + h - 26 + k * 8
        for xx in range(x + 4, x + w - 4, 12):
            cv.line(xx, yy, xx + 6, yy - 4, BLUE, 2)
            cv.line(xx + 6, yy - 4, xx + 12, yy, BLUE, 2)
    bars = [3.7, 3.8, 3.4]
    for i, v in enumerate(bars):
        bx = x + 8 + i * 18
        bh = int(v * 7)
        cv.rect(bx, y + h - 8 - bh, 12, bh, RED if i == 1 else (200, 90, 60))
    cv.hline(x + 6, x + w - 6, y + h - 8, INK, 1)


def scene_chip(cv, x, y, w, h):
    cv.rect(x, y, w, h, (226, 232, 238))
    cx, cy = x + w // 2, y + h // 2 + 4
    cv.rect(cx - 20, cy - 17, 40, 34, (30, 40, 55))
    cv.rect(cx - 11, cy - 9, 22, 18, (70, 110, 140))
    for i in range(5):
        px = cx - 16 + i * 8
        cv.vline(px, cy - 23, cy - 17, (120, 120, 120), 2)
        cv.vline(px, cy + 17, cy + 23, (120, 120, 120), 2)
        py = cy - 14 + i * 7
        cv.hline(cx - 26, cx - 20, py, (120, 120, 120), 2)
        cv.hline(cx + 20, cx + 26, py, (120, 120, 120), 2)


def scene_mountains(cv, x, y, w, h):
    cv.rect(x, y, w, h, (222, 232, 226))
    cv.polygon([(x + 4, y + h - 10), (x + w // 3, y + 8),
                (x + w // 2, y + h - 10)], (90, 100, 110))
    cv.polygon([(x + w // 3, y + h - 10), (x + 2 * w // 3, y + 2),
                (x + w - 4, y + h - 10)], (70, 80, 95))
    cv.polygon([(x + w // 3 - 5, y + 14), (x + w // 3, y + 8),
                (x + w // 3 + 5, y + 14)], WHITE)
    cv.polygon([(x + 2 * w // 3 - 6, y + 10), (x + 2 * w // 3, y + 2),
                (x + 2 * w // 3 + 6, y + 10)], WHITE)
    for k in range(3):
        yy = y + h - 12 + k * 4
        cv.hline(x + 4, x + w - 5, yy, BLUE, 1)
    cv.polygon([(x + w - 22, y + h - 22), (x + w - 12, y + h - 22),
                (x + w - 8, y + h - 12), (x + w - 26, y + h - 12)], RED)


def scene_seismo(cv, x, y, w, h):
    cv.rect(x, y, w, h, (240, 234, 222))
    cv.rect(x + 4, y + 8, 12, h - 20, (150, 130, 110))
    cv.rect(x + 20, y + 16, 11, h - 28, (150, 130, 110))
    cv.line(x + 20, y + 16, x + 26, y + 30, INK, 2)
    cv.line(x + 26, y + 30, x + 20, y + 44, INK, 2)
    cv.rect(x + 36, y + 6, w - 42, h - 12, WHITE)
    cv.rect_outline(x + 36, y + 6, w - 42, h - 12, INK, 1)
    pts = []
    xx = x + 39
    yy = y + h // 2
    pts.append((xx, yy))
    for dx, dy in [(4, 0), (2, -9), (2, 11), (2, -16), (2, 19), (2, -7),
                   (3, 2), (2, -3), (3, 0)]:
        xx += dx
        yy += dy
        pts.append((xx, yy))
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        cv.line(ax, ay, bx, by, RED, 2)


def scene_helmet(cv, x, y, w, h):
    cv.rect(x, y, w, h, (220, 228, 216))
    cx = x + w // 2
    cv.ellipse(cx, y + 20, 18, 12, (40, 90, 160))
    cv.rect(cx - 20, y + 30, 40, 5, (30, 70, 130))
    cv.rect(cx - 2, y + 32, 4, 12, WHITE)
    cv.vline(cx - 20, y + 38, y + h - 8, (90, 120, 90), 2)
    for i in range(4):
        yy = y + 40 + i * 6
        cv.line(cx - 20, yy, cx - 12, yy + 4, GREEN, 2)
    cv.line(cx + 20, y + h - 8, cx + 12, y + h - 20, GREEN, 2)


def scene_nato(cv, x, y, w, h):
    cv.rect(x, y, w, h, (226, 232, 238))
    import math
    cx, cy, r = x + w // 2, y + h // 2 - 4, 20
    for i in range(8):
        a = math.radians(i * 45)
        sx = int(cx + r * math.cos(a))
        sy = int(cy + r * math.sin(a))
        cv.circle(sx, sy, 2, GOLD)
    cv.circle(cx, cy, 3, BLUE)
    cv.rect(x + 6, y + h - 14, w - 12, 4, (120, 90, 60))
    cv.rect(x + w // 2 - 8, y + h - 26, 16, 12, (90, 70, 50))


def scene_gavel(cv, x, y, w, h):
    cv.rect(x, y, w, h, (238, 230, 214))
    cv.line(x + 10, y + 12, x + w - 12, y + 30, (90, 60, 40), 5)
    cv.line(x + w - 12, y + 30, x + w - 24, y + h - 12, (120, 90, 60), 3)
    cv.ellipse(x + w // 2 - 14, y + h - 16, 14, 5, (150, 120, 80))
    cv.vline(x + 10, y + h - 26, y + h - 8, INK, 2)
    cv.hline(x + 4, x + 16, y + h - 26, INK, 2)
    cv.hline(x + 4, x + 16, y + h - 8, INK, 2)
    cv.vline(x + w - 14, y + h - 26, y + h - 8, INK, 2)
    cv.hline(x + w - 20, x + w - 8, y + h - 26, INK, 2)
    cv.hline(x + w - 20, x + w - 8, y + h - 8, INK, 2)
    cv.line(x + 10, y + h - 26, x + w - 14, y + h - 26, INK, 1)


def scene_passport(cv, x, y, w, h):
    cv.rect(x, y, w, h, (228, 226, 216))
    cv.rect(x + w // 2 - 16, y + 8, 32, h - 16, (40, 60, 110))
    cv.rect_outline(x + w // 2 - 16, y + 8, 32, h - 16, GOLD, 1)
    cv.circle(x + w // 2, y + 20, 6, GOLD)
    cv.vline(x + w // 2 - 8, y + h // 2 + 2, y + h - 12, INK, 3)
    cv.line(x + w // 2 + 8, y + h // 2 + 2, x + w // 2 - 8, y + h - 12, INK, 3)
    cv.rect(x + 6, y + 8, 12, h - 16, (60, 60, 60))
    cv.rect(x + 8, y + 10, 8, 6, GOLD)
    cv.hline(x + 8, x + 15, y + h - 12, GOLD, 2)


def scene_sun(cv, x, y, w, h):
    cv.rect(x, y, w, h, (240, 232, 200))
    cx, cy = x + 16, y + 16
    cv.circle(cx, cy, 10, (230, 150, 40))
    import math
    for i in range(8):
        a = math.radians(i * 45)
        cv.line(int(cx + 13 * math.cos(a)), int(cy + 13 * math.sin(a)),
                int(cx + 18 * math.cos(a)), int(cy + 18 * math.sin(a)),
                (230, 150, 40), 2)
    cv.rect(x + w - 22, y + 8, 14, h - 16, WHITE)
    cv.rect_outline(x + w - 22, y + 8, 14, h - 16, INK, 1)
    cv.rect(x + w - 19, y + h - 14, 8, 6, RED)
    cv.line(x + w - 30, y + h - 8, x + w - 38, y + h - 22, (200, 170, 60), 2)
    cv.line(x + w - 38, y + h - 22, x + w - 34, y + h - 30, (200, 170, 60), 2)
    cv.line(x + w - 30, y + h - 8, x + w - 26, y + h - 20, (200, 170, 60), 2)


def scene_papua(cv, x, y, w, h):
    cv.rect(x, y, w, h, (222, 232, 220))
    cv.polygon([(x + 6, y + h - 16), (x + 14, y + 14), (x + 30, y + 8),
                (x + w - 8, y + 16), (x + w - 14, y + h - 20),
                (x + 26, y + h - 10)], (120, 160, 100))
    cx, cy = x + w // 2 + 8, y + 14
    cv.ellipse(cx - 5, cy, 5, 8, (230, 120, 40))
    cv.ellipse(cx - 2, cy + 4, 3, 5, (240, 200, 60))
    cv.rect(cx - 1, cy + 10, 3, 10, (90, 60, 40))


def scene_zeta(cv, x, y, w, h):
    cv.rect(x, y, w, h, (230, 228, 238))
    pts = []
    import math as _math
    for i in range(41):
        xx = x + 6 + i * (w - 12) // 40
        yy = y + h // 2 + int(9 * _math.sin(i * 0.55) * (1 - i / 55.0))
        pts.append((xx, yy))
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        cv.line(ax, ay, bx, by, BLUE, 2)
    cv.hline(x + 4, x + w - 5, y + h // 2 + 16, INK, 1)
    cv.rect(x + 6, y + 6, 20, 12, (30, 40, 55))
    cv.rect(x + 9, y + 9, 14, 6, (70, 110, 140))


def scene_chess(cv, x, y, w, h):
    cv.rect(x, y, w, h, (236, 228, 210))
    s = (min(w, h) - 8) // 4
    ox, oy = x + (w - 4 * s) // 2, y + (h - 4 * s) // 2
    for r in range(4):
        for c in range(4):
            if (r + c) % 2 == 0:
                cv.rect(ox + c * s, oy + r * s, s, s, (60, 45, 35))
            else:
                cv.rect(ox + c * s, oy + r * s, s, s, CREAM)
    kx, ky = ox + s, oy + s
    cv.rect(kx + 2, ky + s - 6, s - 4, 6, INK)
    cv.line(kx + 3, ky + s - 6, kx + s - 4, ky + 2, INK, 3)
    cv.line(kx + s - 4, ky + 2, kx + s - 2, ky + 6, INK, 3)
    cv.circle(ox + 3 * s + s // 2, oy + 2 * s + s // 2, s // 3, WHITE)
    cv.circle(ox + 3 * s + s // 2, oy + 2 * s + s // 2, s // 3, INK, fill=False)


SCENES = {1: scene_parliament, 2: scene_ocean, 3: scene_chip,
          4: scene_mountains, 5: scene_seismo, 6: scene_helmet,
          7: scene_nato, 8: scene_gavel, 9: scene_passport,
          10: scene_sun, 11: scene_papua, 12: scene_zeta, 13: scene_chess}

# ---------------------------------------------------------------- world map
CONTINENTS = [
    [(-168, 66), (-140, 70), (-125, 71), (-110, 68), (-95, 69), (-85, 66),
     (-80, 73), (-70, 62), (-65, 60), (-55, 52), (-60, 46), (-70, 42),
     (-75, 35), (-80, 32), (-81, 26), (-90, 21), (-95, 19), (-97, 16),
     (-92, 14), (-86, 12), (-83, 9), (-79, 9), (-83, 13), (-90, 14),
     (-95, 16), (-100, 18), (-105, 20), (-110, 23), (-114, 28), (-120, 34),
     (-124, 40), (-124, 48), (-130, 55), (-140, 60), (-155, 58), (-165, 60)],
    [(-79, 9), (-75, 11), (-72, 12), (-64, 11), (-60, 8), (-55, 6),
     (-52, 4), (-50, 0), (-44, -3), (-38, -5), (-35, -8), (-40, -20),
     (-48, -27), (-55, -34), (-58, -38), (-65, -41), (-68, -50), (-70, -54),
     (-73, -50), (-73, -40), (-73, -30), (-70, -20), (-75, -15), (-80, -6),
     (-81, -1), (-80, 3)],
    [(-17, 15), (-17, 21), (-13, 27), (-9, 32), (-5, 35), (0, 36),
     (10, 37), (11, 34), (19, 32), (25, 32), (30, 31), (32, 31), (34, 28),
     (36, 22), (38, 18), (40, 15), (43, 12), (48, 11), (51, 11), (51, 2),
     (48, -2), (42, -5), (40, -10), (39, -15), (36, -20), (32, -26),
     (28, -33), (20, -35), (17, -32), (14, -22), (12, -15), (12, -6),
     (9, 0), (9, 4), (-3, 5), (-8, 5), (-13, 8), (-17, 12)],
    [(-10, 36), (-9, 43), (-2, 48), (0, 50), (2, 51), (5, 53), (8, 57),
     (10, 59), (5, 60), (5, 62), (10, 64), (18, 69), (25, 71), (30, 70),
     (40, 68), (50, 69), (60, 69), (70, 73), (80, 73), (90, 75), (100, 77),
     (110, 74), (120, 73), (130, 72), (140, 72), (150, 70), (158, 66),
     (162, 60), (158, 52), (150, 59), (142, 55), (140, 50), (135, 43),
     (130, 42), (127, 40), (122, 38), (120, 32), (115, 23), (110, 20),
     (108, 18), (105, 10), (103, 8), (100, 6), (98, 10), (95, 15),
     (92, 21), (89, 22), (86, 20), (80, 15), (77, 8), (75, 12), (73, 16),
     (70, 20), (66, 25), (62, 25), (58, 26), (56, 27), (52, 29), (50, 30),
     (48, 30), (44, 29), (42, 31), (39, 31), (36, 36), (33, 36), (30, 36),
     (27, 37), (26, 38), (23, 36), (20, 40), (18, 40), (15, 44), (12, 44),
     (8, 44), (3, 43), (0, 40), (-2, 37), (-6, 36)],
    [(114, -22), (114, -30), (115, -35), (120, -34), (125, -32), (130, -32),
     (135, -35), (138, -35), (140, -38), (145, -38), (150, -37), (153, -32),
     (153, -27), (150, -22), (146, -19), (142, -15), (142, -11), (137, -12),
     (135, -15), (132, -12), (130, -13), (126, -14), (122, -17), (118, -20)],
    [(-45, 60), (-40, 64), (-32, 68), (-25, 70), (-20, 74), (-25, 76),
     (-35, 77), (-50, 76), (-55, 72), (-53, 66), (-48, 62)],
]


def draw_map(cv, x, y, w, h):
    cv.rect(x, y, w, h, SEA)
    # graticule: equator and tropics, to orient the strip map
    for lat in (23.5, 0.0, -23.5):
        gy = int(y + (75 - lat) / 130.0 * h)
        cv.hline(x, x + w - 1, gy, (190, 205, 212), 1)
    for poly in CONTINENTS:
        pts = [(int(x + (lon + 180) / 360.0 * w),
                int(y + (75 - lat) / 130.0 * h)) for lon, lat in poly]
        cv.polygon(pts, LAND)
    # nudge clustered pins apart so every number stays readable
    OFFSETS = {1: (-5, 0), 4: (8, 3), 5: (-11, -2), 6: (11, 3),
               7: (0, 9), 9: (-12, -2), 10: (12, -5)}
    for card in CARDS:
        lon, lat = card['pin']
        dx, dy = OFFSETS.get(card['n'], (0, 0))
        px = int(x + (lon + 180) / 360.0 * w) + dx
        py = int(y + (75 - lat) / 130.0 * h) + dy
        cv.circle(px, py, 6, RED)
        num = str(card['n'])
        sc = 0.5 if len(num) > 1 else 0.55
        tw = text_width(num, sc)
        draw_text(cv, px - tw / 2, py + 2.5, num, sc, WHITE, bold=True)


# ---------------------------------------------------------------- lead chart
def draw_vote_chart(cv, x, y, w):
    draw_text(cv, x, y + 10, 'THE VOTE', 0.75, INK2, bold=True)
    draw_text(cv, x + w - text_width('FOR - AGAINST', 0.6), y + 10,
              'FOR - AGAINST', 0.6, INK2)
    y += 14
    for label, f, a, tot in [('LOK SABHA', 363, 166, 530),
                             ('RAJYA SABHA', 177, 65, 242)]:
        draw_text(cv, x, y + 9, label, 0.62, INK, bold=True)
        bx, bw = x + 96, w - 96 - 62
        cv.rect(bx, y, int(bw * f / tot), 10, GREEN)
        cv.rect(bx + int(bw * f / tot), y, int(bw * a / tot), 10, RED)
        cv.rect_outline(bx, y, bw, 10, INK, 1)
        draw_text(cv, bx + bw + 6, y + 9, '%d-%d' % (f, a), 0.62, INK, bold=True)
        y += 14
    draw_text(cv, x, y + 10, 'SEATS 543 -> 850  (+50%)', 0.7, INK, bold=True)
    draw_text(cv, x + w - text_width('~273 FOR WOMEN', 0.62), y + 10,
              '~273 FOR WOMEN', 0.62, RED, bold=True)
    y += 16
    return y

# ---------------------------------------------------------------- layout
TAG_COLORS = {'OFFICIAL': GREEN, 'CONFIRMED': BLUE, 'REPORTED': GOLD,
              'CLAIM': RED}
TL_SHORT = ['05:38 Nepal toll 5,366', '09:58 Bills pass 177-65',
            '12:01 Corum quake 5.5', '18:56 ISF: 500 to Gaza',
            '19:22 Strongest El Nino', '21:35 Huang grilled',
            '00:02 Warnock: resign']


def region_counts():
    counts = {r: 0 for r in REGIONS}
    for c in CARDS:
        counts[c['region']] += 1
    for _, _, _, r in ALSO:
        counts[r] += 1
    return counts


def assert_consistency():
    assert len(CARDS) == 13, len(CARDS)
    assert len(ALSO) == 24, len(ALSO)
    assert len(CARDS) + len(ALSO) == 37
    counts = region_counts()
    assert set(counts) == set(REGIONS), counts
    assert sum(counts.values()) == 37, counts
    assert [c['n'] for c in CARDS] == list(range(1, 14))
    assert [a[0] for a in ALSO] == list(range(14, 38))
    bodies = [c['body'] for c in CARDS] + [a[1] for a in ALSO]
    joined = ' '.join(bodies)
    for fig, _label in STATS:
        assert fig.lower() in joined.lower(), 'stat not in a body: ' + fig
    for c in CARDS:
        text = c['head'] + ' ' + c['body'] + ' ' + c['src']
        assert '4 Dec' not in text and '4 DEC' not in text
    for ch in ''.join(bodies) + ''.join(c['head'] for c in CARDS):
        assert ch in GLYPHS, 'missing glyph: %r' % ch


def tag_chip(cv, x, y, tag):
    w = text_width(tag, 0.58) + 10
    cv.rect(int(x), int(y), int(w), 12, TAG_COLORS[tag])
    draw_text(cv, x + 5, y + 9.5, tag, 0.58, WHITE, bold=True)
    return w


def draw_card(cv, c, x, y, w, h, big=False):
    cv.rect_outline(x, y, w, h, LIGHT, 1)
    ix, iy = x + 4, y + 4
    iw = 96 if big else 68
    ih = 96 if big else 68
    SCENES[c['n']](cv, ix, iy, iw, ih)
    tx = x + iw + 12
    tw = w - iw - 20
    ky = y + 13
    draw_text(cv, tx, ky, '%d - %s' % (c['n'], c['place']), 0.62, INK2, bold=True)
    tag_chip(cv, tx + text_width('%d - %s' % (c['n'], c['place']), 0.62) + 8,
             y + 3, c['tag'])
    dat = '4 DEC - %s UTC' % c['utc']
    draw_text(cv, tx + tw - text_width(dat, 0.6), ky, dat, 0.6, INK2)
    hs = 1.05 if big else 0.95
    head_lines = wrap(c['head'], hs, tw)
    hy = y + 40 if big else y + 31
    lead = 15 if big else 12
    for ln in head_lines[:2]:
        draw_text(cv, tx, hy, ln, hs, INK, bold=True)
        hy += lead
    bs = 0.8 if big else 0.72
    body_lines = wrap(c['body'], bs, tw)
    by = hy + 2 if big else hy + 1
    for ln in body_lines[:3 if big else 2]:
        draw_text(cv, tx, by, ln, bs, INK2)
        by += 12 if big else 9
    draw_text(cv, tx, y + h - 5, c['src'], 0.58 if big else 0.55, GREY)


def build():
    assert_consistency()
    cv = Canvas(W, H, PAPER)
    M = 8
    X0, X1 = M, W - M
    CW = X1 - X0

    # masthead
    cv.hline(X0, X1, 8, RULE, 2)
    title = 'THE WORLD TODAY'
    tw = text_width(title, 2.4)
    draw_text(cv, X0 + (CW - tw) / 2, 40, title, 2.4, INK, bold=True)
    draw_text(cv, X0, 40, 'ONE DAY, ONE PAGE', 0.6, INK2)
    draw_text(cv, X1 - text_width('ALL TIMES UTC', 0.6), 40, 'ALL TIMES UTC',
              0.6, INK2)
    date = 'FRIDAY 4 DECEMBER 2026'
    dw = text_width(date, 1.05)
    draw_text(cv, X0 + (CW - dw) / 2, 62, date, 1.05, RED, bold=True)
    cv.hline(X0, X1, 70, RULE, 2)
    sub = '37 DATED STORIES  •  9 REGIONS  •  13 DRAWN SCENES'
    sw = text_width(sub, 0.62)
    draw_text(cv, X0 + (CW - sw) / 2, 76, sub, 0.62, INK2)

    # stats strip
    y = 84
    cv.rect(X0, y, CW, 24, PAPER2)
    cv.hline(X0, X1, y, RULE, 1)
    cv.hline(X0, X1, y + 24, RULE, 1)
    bw = CW // 6
    for i, (fig, label) in enumerate(STATS):
        cx = X0 + i * bw
        fw = text_width(fig, 1.15)
        draw_text(cv, cx + (bw - fw) / 2, y + 13, fig, 1.15, INK, bold=True)
        lw = text_width(label, 0.5)
        draw_text(cv, cx + (bw - lw) / 2, y + 22, label, 0.5, INK2)
        if i:
            cv.vline(cx, y + 3, y + 21, LIGHT, 1)

    # region strip
    counts = region_counts()
    parts = ['%s %d' % (r, counts[r]) for r in REGIONS]
    rline = '  •  '.join(parts) + '  =  37'
    rw = text_width(rline, 0.6)
    draw_text(cv, X0 + (CW - rw) / 2, 118, rline, 0.6, INK2)

    # timeline strip
    y = 122
    cv.rect(X0, y, CW, 20, (232, 226, 210))
    cv.hline(X0, X1, y, RULE, 1)
    cv.hline(X0, X1, y + 20, RULE, 1)
    draw_text(cv, X0 + 4, y + 14, 'THE DAY IN UTC', 0.6, INK, bold=True)
    tw_all = text_width('THE DAY IN UTC', 0.6)
    avail = CW - tw_all - 16
    step = avail / len(TL_SHORT)
    for i, item in enumerate(TL_SHORT):
        draw_text(cv, X0 + tw_all + 12 + i * step, y + 14, item, 0.6, INK)

    # lead feature
    lead = CARDS[0]
    y = 146
    cv.rect_outline(X0, y, CW, 148, RULE, 2)
    lx = X0 + 10
    lw_ = 600
    draw_text(cv, lx, y + 14, '1 - NEW DELHI', 0.66, INK2, bold=True)
    tag_chip(cv, lx + text_width('1 - NEW DELHI', 0.66) + 10, y + 3, 'OFFICIAL')
    dat = '4 DEC - 09:58 UTC'
    draw_text(cv, lx + lw_ - text_width(dat, 0.62), y + 14, dat, 0.62, INK2)
    hl = wrap(lead['head'], 1.45, lw_)
    hy = y + 42
    for ln in hl[:2]:
        draw_text(cv, lx, hy, ln, 1.45, INK, bold=True)
        hy += 23
    bl = wrap(lead['body'], 0.85, lw_)
    by = hy + 4
    for ln in bl[:4]:
        draw_text(cv, lx, by, ln, 0.85, INK2)
        by += 13
    draw_text(cv, lx, y + 148 - 6, lead['src'], 0.6, GREY)
    # right column: scene + vote chart + why it matters
    rx = X0 + 622
    rw_ = CW - 622 - 10
    SCENES[1](cv, rx + (rw_ - 150) // 2, y + 6, 150, 44)
    cy = draw_vote_chart(cv, rx, y + 50, rw_)
    cv.rect(rx, cy + 2, rw_, 36, (238, 228, 200))
    draw_text(cv, rx + 6, cy + 13, 'WHY IT MATTERS', 0.6, RED, bold=True)
    why = ('The quota finally gets a date: 2029. Delimitation redraws '
           'every seat first, freezing each state\'s share until 2051.')
    wl = wrap(why, 0.62, rw_ - 12)
    wy = cy + 25
    for ln in wl[:2]:
        draw_text(cv, rx + 6, wy, ln, 0.62, INK)
        wy += 9

    # cards 2 and 3
    y = 298
    for i, c in enumerate(CARDS[1:3]):
        draw_card(cv, c, X0 + i * 504, y, 500, 108, big=True)

    # map
    y = 410
    cv.rect_outline(X0, y, CW, 84, RULE, 1)
    draw_text(cv, X0 + 6, y + 12, 'WHERE IT HAPPENED', 0.66, INK, bold=True)
    draw_text(cv, X0 + 6 + text_width('WHERE IT HAPPENED', 0.66) + 8, y + 12,
              '13 PLACES, NUMBERED TO THE STORIES', 0.58, INK2)
    draw_map(cv, X0 + 6, y + 16, 620, 64)
    px = X0 + 640
    for i, name in enumerate(MAP_PLACES):
        col = i // 7
        row = i % 7
        draw_text(cv, px + col * 180, y + 28 + row * 9, name, 0.58, INK)

    # cards 4 to 13
    y = 498
    for i, c in enumerate(CARDS[3:]):
        row, col = divmod(i, 2)
        draw_card(cv, c, X0 + col * 504, y + row * 76, 500, 76)

    # also on
    y = 878
    draw_text(cv, X0, y + 10, 'ALSO ON FRIDAY 4 DECEMBER', 0.8, INK, bold=True)
    draw_text(cv, X0 + text_width('ALSO ON FRIDAY 4 DECEMBER', 0.8) + 8, y + 10,
              '24 MORE DATED STORIES, EACH WITH ITS SOURCE', 0.6, INK2)
    cv.hline(X0, X1, y + 14, RULE, 1)
    colw = CW // 3
    for i, (n, head, src, _r) in enumerate(ALSO):
        col, row = divmod(i, 8)
        line = '%d. %s (%s)' % (n, head, src)
        draw_text(cv, X0 + col * colw, y + 22 + row * 9, line, 0.6, INK2)

    # bottom: date check, legend, footer
    y = 966
    cv.hline(X0, X1, y, RULE, 1)
    dc = wrap('DATE CHECK - ' + DATE_CHECK, 0.58, CW)
    dy = y + 10
    for ln in dc[:2]:
        draw_text(cv, X0, dy, ln, 0.58, INK)
        dy += 9
    leg = ('HOW SURE - OFFICIAL: the authority\'s own words  •  CONFIRMED: 2+ '
           'outlets  •  REPORTED: 1 outlet or monitor  •  CLAIM: one side, '
           'not verified')
    draw_text(cv, X0, dy + 2, leg, 0.58, INK2)
    foot = ('THE WORLD TODAY  •  FRIDAY 4 DECEMBER 2026  •  37 DATED STORIES  •  '
            '9 REGIONS  •  DRAWN IN CODE, NO PHOTOS  •  ALL TIMES UTC')
    fw = text_width(foot, 0.6)
    draw_text(cv, X0 + (CW - fw) / 2, 1013, foot, 0.6, INK2)
    return cv


def main():
    cv = build()
    out = os.environ.get('ENTRY_OUT') or '/output/entry.png'
    parent = os.path.dirname(out)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(out, 'wb') as f:
        f.write(cv.to_png())


if __name__ == '__main__':
    main()
