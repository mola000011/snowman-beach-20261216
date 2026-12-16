#!/usr/bin/env python3
"""Snowman on His First Beach Job: The Melting Ice Cream Seller.

One original square picture, 1024x1024, palette PNG, stdlib only.
A snowman in a straw boater hat and sunglasses, bravely selling ice
cream from his striped pushcart on a sunny beach, melting just a
little, smiling anyway. No text except ICE CREAM on the cart.
Deterministic: same bytes on every run.
"""
import binascii
import math
import os
import struct
import zlib

W = H = 1024
OUT = "/output/entry.png"

# ---- palette (index -> RGB) ----
PAL = [
    (95, 178, 240),    # 0 sky top
    (124, 195, 245),   # 1 sky
    (156, 210, 248),   # 2 sky
    (188, 226, 251),   # 3 sky
    (216, 240, 253),   # 4 sky low
    (255, 243, 214),   # 5 horizon warm
    (255, 217, 61),    # 6 sun
    (255, 184, 48),    # 7 sun ray
    (255, 255, 255),   # 8 white / snow / foam
    (227, 241, 252),   # 9 cloud shade
    (62, 198, 192),    # 10 sea top
    (30, 158, 174),    # 11 sea mid
    (18, 128, 143),    # 12 sea deep
    (242, 220, 168),   # 13 sand
    (227, 201, 143),   # 14 sand dark
    (232, 213, 168),   # 15 wet sand
    (220, 239, 251),   # 16 snow shade
    (183, 217, 238),   # 17 outline blue
    (255, 140, 46),    # 18 carrot
    (229, 110, 18),    # 19 carrot dark
    (34, 38, 43),      # 20 coal
    (255, 158, 176),   # 21 cheek pink
    (230, 57, 70),     # 22 scarf red
    (176, 35, 48),     # 23 scarf dark
    (234, 201, 110),   # 24 straw
    (138, 90, 43),     # 25 wood
    (107, 68, 32),     # 26 wood dark
    (160, 106, 51),    # 27 wood light
    (255, 246, 232),   # 28 cream
    (255, 158, 198),   # 29 ice pink
    (143, 227, 176),   # 30 ice mint
    (232, 163, 76),    # 31 cone
    (201, 126, 46),    # 32 cone dark
    (191, 230, 245),   # 33 puddle
    (143, 203, 232),   # 34 puddle dark
    (74, 90, 102),     # 35 gull grey
    (255, 140, 66),    # 36 starfish
    (42, 157, 143),    # 37 teal
    (27, 42, 51),      # 38 lens
    (122, 74, 33),     # 39 chocolate
    (255, 241, 196),   # 40 ice cream pale
]
(SKY0, SKY1, SKY2, SKY3, SKY4, HORIZ, SUN, RAY, WHITE, CSHAD,
 SEA0, SEA1, SEA2, SAND, SANDD, WET, SNOWSH, OUTL, CARROT, CARROTD,
 COAL, CHEEK, SCARF, SCARFD, STRAW, WOOD, WOODD, WOODL, CREAM,
 PINK, MINT, CONE, CONED, PUDDLE, PUDDLED, GULL, STAR, TEAL,
 LENS, CHOC, PALE) = range(len(PAL))

canvas = bytearray(W * H)


def rect(x0, y0, x1, y1, col):
    x0 = max(0, x0); y0 = max(0, y0)
    x1 = min(W, x1); y1 = min(H, y1)
    if x0 >= x1 or y0 >= y1:
        return
    row = bytes([col]) * (x1 - x0)
    for y in range(y0, y1):
        canvas[y * W + x0:y * W + x1] = row


def circle(cx, cy, r, col):
    r = int(r)
    for dy in range(-r, r + 1):
        y = cy + dy
        if y < 0 or y >= H:
            continue
        dx = int((r * r - dy * dy) ** 0.5)
        x0 = max(0, cx - dx)
        x1 = min(W, cx + dx + 1)
        canvas[y * W + x0:y * W + x1] = bytes([col]) * (x1 - x0)


def ellipse(cx, cy, rx, ry, col):
    for dy in range(-ry, ry + 1):
        y = cy + dy
        if y < 0 or y >= H:
            continue
        t = 1.0 - (dy * dy) / float(ry * ry)
        dx = int(rx * (t ** 0.5)) if t > 0 else 0
        x0 = max(0, cx - dx)
        x1 = min(W, cx + dx + 1)
        canvas[y * W + x0:y * W + x1] = bytes([col]) * (x1 - x0)


def line(x0, y0, x1, y1, col, w=1):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    r = max(1, w // 2)
    for i in range(steps + 1):
        t = i / steps
        circle(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t), r, col)


def arc(cx, cy, r, a0, a1, col, w=5):
    n = max(8, int(abs(a1 - a0) * r / 6))
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        circle(int(cx + r * math.cos(a)), int(cy + r * math.sin(a)),
               max(1, w // 2), col)


def poly(points, col):
    # scanline fill of a simple polygon
    ys = [p[1] for p in points]
    for y in range(max(0, min(ys)), min(H, max(ys) + 1)):
        xs = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            x0 = max(0, int(math.ceil(xs[i])))
            x1 = min(W, int(math.floor(xs[i + 1])) + 1)
            if x1 > x0:
                canvas[y * W + x0:y * W + x1] = bytes([col]) * (x1 - x0)


def rrect(x0, y0, x1, y1, r, col):
    rect(x0 + r, y0, x1 - r, y1, col)
    rect(x0, y0 + r, x1, y1 - r, col)
    circle(x0 + r, y0 + r, r, col)
    circle(x1 - r, y0 + r, r, col)
    circle(x0 + r, y1 - r, r, col)
    circle(x1 - r, y1 - r, r, col)


# ---- 5x7 bitmap font (ICE CREAM only needs I C E R A M) ----
FONT = {
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def draw_text(text, x, y, scale, col):
    cx = x
    for ch in text:
        g = FONT.get(ch, FONT[" "])
        for row_i, row in enumerate(g):
            for col_i, bit in enumerate(row):
                if bit == "1":
                    rect(cx + col_i * scale, y + row_i * scale,
                         cx + (col_i + 1) * scale, y + (row_i + 1) * scale, col)
        cx += 5 * scale + scale


def star(cx, cy, r, col):
    pts = []
    for i in range(10):
        ang = math.radians(-90 + i * 36)
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((int(cx + rr * math.cos(ang)), int(cy + rr * math.sin(ang))))
    poly(pts, col)


def lcg(seed):
    while True:
        seed = (1103515245 * seed + 12345) & 0x7FFFFFFF
        yield seed


def draw():
    # ---- sky bands ----
    bands = [(0, 72, SKY0), (72, 144, SKY1), (144, 216, SKY2),
             (216, 288, SKY3), (288, 360, SKY4), (360, 432, HORIZ)]
    for y0, y1, c in bands:
        rect(0, y0, W, y1, c)

    # ---- sun with rays ----
    for i in range(12):
        a = math.radians(i * 30)
        line(int(830 + 84 * math.cos(a)), int(120 + 84 * math.sin(a)),
             int(830 + 118 * math.cos(a)), int(120 + 118 * math.sin(a)),
             RAY, 10)
    circle(830, 120, 70, SUN)
    circle(818, 108, 16, CREAM)  # sun highlight

    # ---- clouds ----
    for cx, cy, s in ((200, 105, 1.0), (640, 72, 0.8), (120, 215, 0.65)):
        ellipse(cx, cy, int(90 * s), int(26 * s), WHITE)
        ellipse(cx - int(48 * s), cy + int(8 * s), int(58 * s), int(20 * s), WHITE)
        ellipse(cx + int(50 * s), cy + int(8 * s), int(62 * s), int(20 * s), WHITE)
        ellipse(cx, cy + int(12 * s), int(80 * s), int(16 * s), CSHAD)

    # ---- sea ----
    rect(0, 430, W, 470, SEA0)
    rect(0, 470, W, 515, SEA1)
    rect(0, 515, W, 560, SEA2)
    rect(0, 428, W, 432, WHITE)
    for base, amp in ((462, 5), (497, 6), (538, 6)):
        for x in range(0, W, 6):
            y = int(base + amp * math.sin(x / 42.0))
            circle(x, y, 3, WHITE)

    # ---- sand ----
    rect(0, 560, W, H, SAND)
    rect(0, 545, W, 580, WET)
    gen = lcg(1234567)
    for _ in range(520):
        x = next(gen) % 1024
        y = 590 + next(gen) % 420
        circle(x, y, 2, SANDD)

    # ---- melting puddle under the snowman ----
    ellipse(430, 1002, 285, 30, PUDDLE)
    ellipse(430, 1000, 240, 22, PUDDLED)

    # ---- pushcart (right side) ----
    # awning poles
    rect(652, 640, 660, 700, WOODD)
    rect(940, 640, 948, 700, WOODD)
    # striped awning
    for i in range(10):
        c = SCARF if i % 2 == 0 else CREAM
        rect(640 + i * 32, 600, 640 + (i + 1) * 32, 648, c)
    for i in range(10):
        c = SCARF if i % 2 == 0 else CREAM
        circle(656 + i * 32, 648, 16, c)
    # counter + tubs
    rect(640, 692, 960, 702, WOODD)
    for x0, c in ((655, PINK), (730, MINT), (805, PALE)):
        rrect(x0, 652, x0 + 62, 692, 10, c)
        circle(x0 + 31, 652, 16, c)
    # cone leaning on counter
    poly([(905, 692), (935, 692), (920, 640)], CONE)
    circle(920, 632, 18, PINK)
    circle(920, 626, 8, PALE)
    # cart body
    rect(640, 702, 960, 872, WOODL)
    for y in (742, 782, 822):
        rect(640, y, 960, y + 5, WOODD)
    rect(640, 702, 960, 710, WOOD)
    # ICE CREAM sign
    rrect(665, 748, 935, 818, 8, CREAM)
    rect(665, 748, 935, 754, WOODD)
    rect(665, 812, 935, 818, WOODD)
    draw_text("ICE CREAM", 694, 766, 4, SCARFD)
    # wheels
    for wx in (700, 900):
        circle(wx, 895, 56, WOODD)
        circle(wx, 895, 44, WOODL)
        for i in range(6):
            a = math.radians(i * 30)
            line(wx, 895, int(wx + 42 * math.cos(a)),
                 int(895 + 42 * math.sin(a)), WOODD, 6)
        circle(wx, 895, 13, CREAM)
        circle(wx, 895, 5, WOODD)
    # handle
    line(640, 730, 596, 700, WOODD, 10)

    # ---- snowman ----
    # bottom ball
    circle(430, 830, 185, WHITE)
    arc(430, 830, 178, -25, 75, SNOWSH, 16)
    # middle ball
    circle(430, 615, 135, WHITE)
    arc(430, 615, 128, -25, 75, SNOWSH, 13)
    # head
    circle(430, 445, 100, WHITE)
    arc(430, 445, 93, -25, 70, SNOWSH, 11)

    # ---- scarf ----
    rect(322, 532, 538, 568, SCARF)
    rect(322, 532, 538, 542, SCARFD)
    poly([(470, 560), (520, 560), (530, 660), (478, 660)], SCARF)
    rect(470, 640, 530, 652, SCARFD)

    # ---- arms (stick) ----
    line(308, 600, 212, 498, WOODD, 12)
    line(212, 498, 196, 470, WOODD, 7)
    line(212, 498, 232, 474, WOODD, 7)
    line(212, 498, 214, 526, WOODD, 7)
    line(552, 600, 636, 668, WOODD, 12)

    # ---- ice cream cone in raised hand ----
    poly([(186, 470), (226, 470), (206, 528)], CONE)
    line(192, 488, 220, 488, CONED, 3)
    line(196, 502, 216, 502, CONED, 3)
    circle(206, 458, 24, PINK)
    circle(206, 450, 10, PALE)
    circle(206, 486, 5, PINK)  # drip

    # ---- face ----
    # sunglasses
    rrect(366, 412, 420, 452, 10, LENS)
    rrect(440, 412, 494, 452, 10, LENS)
    line(420, 430, 440, 430, LENS, 6)
    line(366, 428, 338, 420, LENS, 6)
    line(494, 428, 522, 420, LENS, 6)
    circle(380, 424, 6, WHITE)
    circle(454, 424, 6, WHITE)
    # carrot nose
    poly([(428, 448), (428, 476), (506, 463)], CARROT)
    line(428, 476, 506, 463, CARROTD, 3)
    # smile
    arc(430, 462, 40, 15, 165, COAL, 7)
    # cheeks
    circle(368, 478, 15, CHEEK)
    circle(492, 478, 15, CHEEK)

    # ---- straw boater hat ----
    ellipse(430, 352, 136, 22, STRAW)
    ellipse(430, 356, 136, 14, WOODL)
    rrect(372, 292, 488, 352, 12, STRAW)
    rect(372, 326, 488, 352, SCARFD)
    rect(372, 326, 488, 332, SCARF)

    # ---- melting drips + sweat drop ----
    rect(348, 880, 356, 930, PUDDLED)
    circle(352, 932, 7, PUDDLED)
    rect(516, 860, 524, 905, PUDDLED)
    circle(520, 907, 7, PUDDLED)
    circle(548, 396, 11, PUDDLED)
    poly([(548, 372), (538, 392), (558, 392)], PUDDLED)

    # ---- foreground beach bits ----
    # bucket + spade
    poly([(138, 900), (202, 900), (194, 962), (146, 962)], SCARF)
    rect(138, 900, 202, 910, SCARFD)
    line(146, 902, 176, 856, WOODD, 7)
    line(176, 856, 246, 900, WOODD, 7)
    poly([(246, 900), (262, 922), (238, 928)], WOODL)
    # beach ball
    circle(880, 962, 44, WHITE)
    for i, c in enumerate((SCARF, TEAL, SUN, SCARF, TEAL, SUN)):
        a0 = math.radians(i * 60 - 90)
        a1 = math.radians((i + 1) * 60 - 90)
        poly([(880, 962),
              (int(880 + 44 * math.cos(a0)), int(962 + 44 * math.sin(a0))),
              (int(880 + 44 * math.cos(a1)), int(962 + 44 * math.sin(a1)))], c)
    circle(880, 962, 10, WHITE)
    # starfish + shells
    star(300, 972, 26, STAR)
    ellipse(620, 972, 16, 10, CREAM)
    ellipse(760, 988, 14, 9, PINK)
    ellipse(250, 1002, 12, 8, CREAM)

    # ---- seagulls ----
    for gx, gy, s in ((150, 180, 1.0), (700, 200, 0.9), (560, 148, 0.7)):
        line(int(gx - 18 * s), int(gy + 8 * s), gx, gy, GULL, 5)
        line(gx, gy, int(gx + 18 * s), int(gy + 8 * s), GULL, 5)


def chunk(typ, data):
    out = struct.pack(">I", len(data)) + typ + data
    out += struct.pack(">I", binascii.crc32(typ + data) & 0xFFFFFFFF)
    return out


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += canvas[y * W:(y + 1) * W]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 3, 0, 0, 0)
    plte = b"".join(bytes(rgb) for rgb in PAL)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"PLTE", plte)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


if __name__ == "__main__":
    draw()
    n = write_png(OUT)
    print(f"wrote {OUT} {n} bytes {W}x{H}")
