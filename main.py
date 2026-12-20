#!/usr/bin/env python3
"""Caught red-handed: a guilty cat, a tipped mug, and a terrible alibi.

Standard-library-only renderer. Draws at 2x supersampling with simple
scanline primitives (ellipses, polygons, capsules), box-downsamples to
1024x1024, and writes a PNG with a hand-rolled zlib encoder (no PIL).
Output directory comes from MAKEFUN_OUTPUT_DIR (default /output).
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2
CW, CH = W * SS, H * SS
canvas = [bytearray(CW * 3) for _ in range(CH)]


def _span(y, x0, x1, rgb):
    if y < 0 or y >= CH:
        return
    x0 = max(0, int(x0))
    x1 = min(CW - 1, int(x1))
    if x1 < x0:
        return
    row = canvas[y]
    seg = bytes(rgb) * (x1 - x0 + 1)
    row[x0 * 3:(x1 + 1) * 3] = seg


def rect(x, y, w, h, rgb):
    for yy in range(int(y * SS), int((y + h) * SS)):
        _span(yy, x * SS, (x + w) * SS - 1, rgb)


def ellipse(cx, cy, rx, ry, rgb):
    y0, y1 = int((cy - ry) * SS), int((cy + ry) * SS)
    for yy in range(y0, y1 + 1):
        t = ((yy / SS) - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(yy, (cx - dx) * SS, (cx + dx) * SS, rgb)


def ring(cx, cy, rx, ry, thick, rgb):
    ellipse(cx, cy, rx, ry, rgb)
    ellipse(cx, cy, rx - thick, ry - thick, _peek(cx, cy))


def _peek(cx, cy):
    x, y = int(cx * SS), int(cy * SS)
    row = canvas[min(CH - 1, max(0, y))]
    i = min(CW - 1, max(0, x)) * 3
    return tuple(row[i:i + 3])


def poly(points, rgb):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            _span(yy, nodes[i], nodes[i + 1], rgb)


def capsule(x1, y1, x2, y2, r, rgb):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / 3))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, r, rgb)


def arc(cx, cy, rx, ry, a0, a1, r, rgb):
    steps = max(8, int(abs(a1 - a0) * max(rx, ry) / 4))
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        ellipse(cx + rx * math.cos(a), cy + ry * math.sin(a), r, r, rgb)


# palette
WALL = (66, 118, 122)
WALL_D = (52, 98, 104)
TABLE = (150, 96, 58)
TABLE_D = (122, 74, 42)
CREAM = (252, 240, 214)
ORANGE = (238, 140, 52)
ORANGE_D = (198, 102, 34)
ORANGE_L = (250, 176, 96)
PINK = (244, 150, 150)
COFFEE = (74, 40, 20)
COFFEE_L = (112, 66, 34)
INK = (38, 28, 24)
WHITE = (255, 252, 246)
RED = (196, 52, 48)
TEAL_MUG = (36, 140, 150)


def scene():
    # kitchen wall + wainscot line
    rect(0, 0, W, 700, WALL)
    for x in range(0, W, 128):
        rect(x, 0, 3, 700, WALL_D)
    rect(0, 688, W, 14, WALL_D)
    # crooked picture frame (collateral damage), tilted polygon
    poly([(96, 96), (300, 72), (322, 252), (118, 278)], (96, 62, 34))
    poly([(116, 114), (284, 94), (302, 234), (134, 256)], (240, 226, 190))
    ellipse(208, 158, 34, 34, (240, 190, 70))          # little sun
    poly([(128, 250), (196, 176), (252, 250)], (110, 160, 110))
    poly([(196, 250), (262, 190), (300, 244)], (88, 138, 96))
    # hanging lamp
    capsule(838, 0, 838, 92, 4, INK)
    poly([(762, 176), (914, 176), (866, 92), (810, 92)], (232, 178, 74))
    ellipse(838, 186, 26, 14, (255, 226, 140))
    # tabletop
    rect(0, 700, W, 324, TABLE)
    for y in (752, 824, 906):
        rect(0, y, W, 5, TABLE_D)
    for x, y in ((140, 786), (880, 862), (520, 952)):
        ellipse(x, y, 42, 7, TABLE_D)
    rect(0, 700, W, 10, (176, 118, 74))

    # ---- coffee spill (drawn before mug/cat paws) ----
    ellipse(700, 862, 300, 62, COFFEE)
    ellipse(560, 838, 190, 44, COFFEE)
    ellipse(806, 820, 170, 40, COFFEE_L)
    ellipse(430, 872, 120, 30, COFFEE)
    for cx, cy, r in ((338, 846, 16), (396, 902, 12), (920, 900, 18),
                      (962, 838, 11), (286, 884, 9), (650, 928, 13)):
        ellipse(cx, cy, r, r * 0.55, COFFEE)
    # glossy streaks on the puddle
    capsule(520, 852, 700, 838, 7, COFFEE_L)
    capsule(640, 886, 830, 872, 6, COFFEE_L)
    # pawprints in coffee, marching from the spill straight to the cat:
    # pale prints pressed into the dark puddle so the trail reads clearly
    for px, py, s in ((648, 884, 1.0), (566, 902, 0.92), (492, 884, 0.85)):
        ellipse(px, py, 21 * s, 15 * s, (150, 98, 58))
        for dx, dy in ((-21, -15), (-7, -21), (7, -21), (21, -15)):
            ellipse(px + dx * s, py + dy * s, 7 * s, 9 * s, (150, 98, 58))
    # airborne splash droplets, the mug fell a second ago
    for cx, cy, r in ((724, 742, 9), (764, 706, 7), (690, 700, 6),
                      (812, 688, 6), (656, 748, 5)):
        ellipse(cx, cy, r, r * 1.35, COFFEE)
    # rocking arcs around the still-settling mug
    arc(868, 786, 118, 104, math.radians(300), math.radians(345), 5, CREAM)
    arc(868, 786, 142, 126, math.radians(305), math.radians(340), 5, CREAM)

    # ---- tipped mug, on its side, mouth toward the spill ----
    # body: rotated rounded shape via stacked ellipses along its axis
    for i in range(26):
        t = i / 25
        cx = 806 + 128 * t
        cy = 792 - 26 * t
        ellipse(cx, cy, 58, 74 - 10 * t, TEAL_MUG)
    ellipse(806, 792, 58, 74, (24, 104, 114))          # open mouth rim
    ellipse(806, 792, 44, 60, COFFEE)                  # coffee still inside
    ellipse(796, 766, 18, 24, COFFEE_L)
    # handle sticking up off the far end of the fallen mug
    arc(942, 712, 44, 52, math.radians(190), math.radians(500), 14, TEAL_MUG)
    # drips running from the mouth
    capsule(772, 838, 744, 862, 9, COFFEE)
    capsule(820, 852, 812, 878, 7, COFFEE)
    # steam curls rising off the fresh spill
    for sx in (700, 790):
        arc(sx, 700, 26, 44, math.radians(90), math.radians(300), 6, (226, 238, 238))
        arc(sx + 8, 612, 20, 36, math.radians(90), math.radians(300), 5, (210, 228, 228))

    # ---- the cat ----
    # tail curling around, tip twitching up with a coffee-dipped end
    arc(300, 806, 190, 66, math.radians(150), math.radians(330), 34, ORANGE)
    arc(300, 806, 190, 66, math.radians(150), math.radians(330), 34, ORANGE)
    capsule(128, 742, 104, 640, 30, ORANGE)
    ellipse(102, 622, 32, 38, ORANGE_D)
    ellipse(102, 600, 24, 20, COFFEE)                  # dipped tail tip
    # haunches + body
    ellipse(268, 782, 118, 96, ORANGE)
    ellipse(560, 782, 118, 96, ORANGE)
    ellipse(414, 690, 196, 212, ORANGE)
    ellipse(414, 736, 118, 148, CREAM)                 # chest bib
    # coffee splatter on the chest: Exhibit A
    for cx, cy, r in ((392, 668, 15), (438, 706, 11), (404, 742, 9),
                      (452, 656, 7), (366, 712, 7)):
        ellipse(cx, cy, r, r * 0.8, COFFEE)
    capsule(392, 676, 388, 716, 5, COFFEE)
    # body stripes
    for sx, sy in ((252, 640), (240, 706), (576, 640), (588, 706)):
        capsule(sx, sy, sx + (26 if sx < 414 else -26), sy + 12, 9, ORANGE_D)
    # front legs planted, paws neat and innocent
    capsule(352, 800, 348, 884, 34, ORANGE)
    capsule(476, 800, 480, 884, 34, ORANGE)
    ellipse(348, 892, 46, 24, CREAM)
    ellipse(480, 892, 46, 24, CREAM)
    for px in (330, 348, 366, 462, 480, 498):
        capsule(px, 880, px, 902, 3, ORANGE_D)
    # left paw raised in a "who, me?" shrug
    capsule(268, 640, 168, 540, 36, ORANGE)
    ellipse(156, 522, 48, 44, CREAM)
    for dx, dy in ((-30, -30), (-10, -40), (12, -40), (32, -28)):
        ellipse(156 + dx, 522 + dy, 13, 16, CREAM)
    ellipse(156, 528, 20, 16, PINK)                    # paw pad
    # right arm frozen mid-reach toward the mug, paw dripping coffee
    capsule(548, 652, 668, 712, 36, ORANGE)
    ellipse(690, 722, 50, 42, CREAM)
    for dx, dy in ((-34, 22), (-12, 34), (12, 34), (34, 20)):
        ellipse(690 + dx, 722 + dy, 13, 15, CREAM)
    ellipse(690, 728, 20, 15, COFFEE)                  # coffee-soaked pad
    capsule(672, 758, 668, 792, 5, COFFEE)             # drip, mid-fall
    ellipse(668, 802, 8, 12, COFFEE)

    # head, big and readable
    ellipse(414, 402, 228, 196, ORANGE)
    # flattened guilty ears, splayed sideways
    poly([(238, 330), (88, 330), (128, 430), (252, 438)], ORANGE)
    poly([(590, 330), (740, 330), (700, 430), (576, 438)], ORANGE)
    poly([(226, 352), (136, 352), (158, 412), (240, 416)], PINK)
    poly([(602, 352), (692, 352), (670, 412), (588, 416)], PINK)
    # forehead stripes
    for sx in (356, 414, 472):
        capsule(sx, 226, sx, 282, 11, ORANGE_D)
    capsule(268, 300, 316, 322, 9, ORANGE_D)
    capsule(560, 300, 512, 322, 9, ORANGE_D)
    # muzzle
    ellipse(414, 502, 132, 84, CREAM)
    ellipse(414, 548, 84, 48, CREAM)
    # huge eyes, pupils slid hard away from the mug (to the left, up)
    for ex in (322, 506):
        ellipse(ex, 398, 66, 76, WHITE)
        ellipse(ex, 398, 66, 76, WHITE)
    for ex in (322, 506):
        ellipse(ex - 38, 362, 27, 34, (70, 150, 84))   # iris slid hard away
        ellipse(ex - 42, 362, 11, 19, INK)             # small guilty pupil
        ellipse(ex - 48, 348, 6, 6, WHITE)             # catchlight
    # worried brows: inner ends jacked up, outer ends drooping
    capsule(258, 312, 362, 268, 11, ORANGE_D)
    capsule(570, 312, 466, 268, 11, ORANGE_D)
    # lower-lid tension lines under the eyes
    arc(322, 412, 58, 66, math.radians(25), math.radians(155), 4, ORANGE_D)
    arc(506, 412, 58, 66, math.radians(25), math.radians(155), 4, ORANGE_D)
    # eyelid lines
    arc(322, 398, 66, 76, math.radians(180), math.radians(360), 5, INK)
    arc(506, 398, 66, 76, math.radians(180), math.radians(360), 5, INK)
    # nose + tiny wavy mouth
    poly([(392, 478), (436, 478), (414, 504)], PINK)
    arc(392, 512, 24, 16, math.radians(10), math.radians(160), 5, INK)
    arc(438, 512, 24, 16, math.radians(20), math.radians(170), 5, INK)
    # one fang of pure innocence
    poly([(446, 526), (462, 526), (454, 552)], WHITE)
    # whiskers, one bent, one coffee-tipped
    for x1, y1, x2, y2 in ((300, 492, 168, 462), (300, 518, 176, 524),
                           (528, 492, 660, 462), (528, 518, 652, 524)):
        capsule(x1, y1, x2, y2, 4, WHITE)
    capsule(176, 524, 150, 560, 4, WHITE)              # bent whisker
    ellipse(660, 462, 7, 7, COFFEE)                    # coffee drop on whisker
    # sweat drop of guilt
    poly([(618, 300), (596, 352), (640, 352)], (150, 205, 235))
    ellipse(618, 356, 22, 18, (150, 205, 235))
    ellipse(610, 348, 7, 9, WHITE)
    # blush
    ellipse(268, 492, 34, 18, (248, 170, 140))
    ellipse(560, 492, 34, 18, (248, 170, 140))

    caption()


FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ' ': ("00000",) * 7,
}


def caption():
    text = "I WAS NOWHERE NEAR IT."
    scale = 7
    tw = len(text) * 6 * scale - scale
    x0 = (W - tw) // 2
    y0 = 946
    rect(x0 - 26, y0 - 18, tw + 52, 7 * scale + 36, (30, 24, 22))
    rect(x0 - 26, y0 - 18, tw + 52, 5, RED)
    for i, ch in enumerate(text):
        glyph = FONT[ch]
        for r, rowbits in enumerate(glyph):
            for c, bit in enumerate(rowbits):
                if bit == '1':
                    rect(x0 + (i * 6 + c) * scale, y0 + r * scale,
                         scale, scale, CREAM)


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        r0, r1 = canvas[2 * y], canvas[2 * y + 1]
        base = y * W * 3
        for x in range(W):
            i = x * 6
            o = base + x * 3
            out[o] = (r0[i] + r0[i + 3] + r1[i] + r1[i + 3]) >> 2
            out[o + 1] = (r0[i + 1] + r0[i + 4] + r1[i + 1] + r1[i + 4]) >> 2
            out[o + 2] = (r0[i + 2] + r0[i + 5] + r1[i + 2] + r1[i + 5]) >> 2
    return bytes(out)


def write_png(path, pixels):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    scene()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    size = write_png(os.path.join(out_dir, "entry.png"), downsample())
    print(f"entry.png {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
