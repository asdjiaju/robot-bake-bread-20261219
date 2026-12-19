#!/usr/bin/env python3
"""One Image: A Friendly Robot Trying to Bake Bread.

A tiny, earnest kitchen robot, dusted head-to-toe in flour, proudly
presents its first sourdough loaf -- which has risen heroically on one
side and sagged sadly on the other. The robot could not be prouder.

Pure-stdlib flat-shape renderer: shapes are rasterised at 2x into an
RGB framebuffer, box-downsampled to 1024x1024, and written as a PNG
with zlib. No randomness, so every run is byte-identical.
"""

import math
import os
import struct
import zlib

SS = 2            # supersampling factor
SIZE = 1024       # output is SIZE x SIZE
W = SIZE * SS     # framebuffer width/height

# palette (r, g, b)
WALL_TOP = (253, 238, 218)
WALL_BOT = (248, 216, 180)
FLOOR = (224, 172, 118)
FLOOR_DARK = (204, 150, 96)
RUG = (222, 146, 138)
RUG_IN = (233, 168, 158)
CREAM = (252, 249, 243)
CREAM_SHADE = (236, 228, 214)
TEAL = (64, 160, 158)
TEAL_DARK = (46, 128, 128)
CORAL = (238, 106, 82)
CORAL_DARK = (214, 82, 60)
APRON = (244, 120, 92)
APRON_STRIPE = (252, 226, 205)
SCREEN = (38, 48, 72)
EYE_GLOW = (168, 236, 240)
INK = (52, 42, 38)
PINK = (248, 160, 160)
LOAF = (214, 144, 70)
LOAF_LIGHT = (238, 182, 106)
LOAF_DARK = (178, 108, 48)
LOAF_DEEP = (150, 86, 36)
SCORE = (250, 226, 182)
FLOUR = (255, 255, 255)
SACK = (196, 158, 110)
SACK_DARK = (168, 130, 84)
GOLD = (252, 196, 84)

fb = bytearray(W * W * 3)


def blend(x, y, color, alpha=1.0):
    if 0 <= x < W and 0 <= y < W:
        i = (y * W + x) * 3
        if alpha >= 1.0:
            fb[i], fb[i + 1], fb[i + 2] = color
        elif alpha > 0.0:
            fb[i] = int(fb[i] + (color[0] - fb[i]) * alpha)
            fb[i + 1] = int(fb[i + 1] + (color[1] - fb[i + 1]) * alpha)
            fb[i + 2] = int(fb[i + 2] + (color[2] - fb[i + 2]) * alpha)


def rect(x0, y0, x1, y1, color, alpha=1.0):
    xa, xb = int(x0 * SS), int(x1 * SS)
    if alpha >= 1.0:
        row = bytes(color) * (xb - xa)
        for y in range(int(y0 * SS), int(y1 * SS)):
            i = (y * W + xa) * 3
            fb[i:i + len(row)] = row
    else:
        for y in range(int(y0 * SS), int(y1 * SS)):
            for x in range(xa, xb):
                blend(x, y, color, alpha)


def ellipse(cx, cy, rx, ry, color, alpha=1.0, rot=0.0):
    """Filled ellipse, optionally rotated by rot radians (row spans)."""
    cos_r, sin_r = math.cos(rot), math.sin(rot)
    # vertical extent of the rotated ellipse
    ext_y = math.sqrt((rx * sin_r) ** 2 + (ry * cos_r) ** 2)
    # quadratic coefficients for u^2/rx^2 + v^2/ry^2 = 1 in dx for fixed dy
    a = (cos_r / rx) ** 2 + (sin_r / ry) ** 2
    b_coef = 2.0 * cos_r * sin_r * (1.0 / rx ** 2 - 1.0 / ry ** 2)
    c_coef = (sin_r / rx) ** 2 + (cos_r / ry) ** 2
    for y in range(int((cy - ext_y) * SS), int((cy + ext_y) * SS) + 1):
        dy = y / SS - cy
        # a*dx^2 + b_coef*dy*dx + (c_coef*dy^2 - 1) = 0
        bb = b_coef * dy
        cc = c_coef * dy * dy - 1.0
        disc = bb * bb - 4.0 * a * cc
        if disc < 0:
            continue
        sq = math.sqrt(disc)
        x_lo = cx + (-bb - sq) / (2.0 * a)
        x_hi = cx + (-bb + sq) / (2.0 * a)
        for x in range(int(x_lo * SS), int(x_hi * SS) + 1):
            blend(x, y, color, alpha)


def polygon(points, color, alpha=1.0):
    ys = [p[1] for p in points]
    for y in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        py = y / SS
        nodes = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= py < y1) or (y1 <= py < y0):
                nodes.append(x0 + (py - y0) / (y1 - y0) * (x1 - x0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(int(nodes[i] * SS), int(nodes[i + 1] * SS) + 1):
                blend(x, y, color, alpha)


def capsule(x0, y0, x1, y1, r, color, alpha=1.0):
    """Thick line with round caps, stamped with ellipse spans."""
    steps = max(1, int(math.hypot(x1 - x0, y1 - y0) / max(2.0, r * 0.5)))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, r, color, alpha)


def ring(cx, cy, r, width, color, alpha=1.0):
    for y in range(int((cy - r) * SS), int((cy + r) * SS) + 1):
        for x in range(int((cx - r) * SS), int((cx + r) * SS) + 1):
            d = math.hypot(x / SS - cx, y / SS - cy)
            if r - width <= d <= r:
                blend(x, y, color, alpha)


def star(cx, cy, r, color, alpha=1.0):
    """Four-point sparkle."""
    w = r * 0.22
    polygon([(cx, cy - r), (cx + w, cy - w), (cx + r, cy), (cx + w, cy + w),
             (cx, cy + r), (cx - w, cy + w), (cx - r, cy), (cx - w, cy - w)],
            color, alpha)


def draw_background():
    for y in range(0, 800, 4):
        t = y / 800
        c = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                  for i in range(3))
        rect(0, y, SIZE, y + 4, c)
    rect(0, 800, SIZE, SIZE, FLOOR)
    rect(0, 792, SIZE, 806, FLOOR_DARK)
    for x in range(90, SIZE, 180):
        capsule(x, 812, x - 26, SIZE, 3, FLOOR_DARK, 0.55)
    # warm halo behind the robot
    for r, a in ((470, 0.10), (400, 0.12), (330, 0.14)):
        ellipse(512, 500, r, r, (255, 252, 240), a)
    # rug
    ellipse(512, 912, 372, 64, RUG)
    ellipse(512, 912, 316, 48, RUG_IN)
    ellipse(512, 912, 240, 34, RUG, 0.6)


def draw_flour_sack():
    # tipped flour sack, bottom left, with a spilled pile
    ellipse(196, 896, 118, 26, (120, 80, 50), 0.25)          # shadow
    polygon([(128, 892), (140, 776), (168, 742), (238, 742), (262, 780),
             (268, 892)], SACK)
    polygon([(128, 892), (140, 776), (168, 742), (196, 742), (196, 892)],
            SACK_DARK, 0.45)
    ellipse(203, 744, 58, 20, FLOUR)                          # flour top
    ellipse(190, 738, 34, 14, FLOUR)
    polygon([(140, 776), (262, 780), (258, 806), (144, 802)],
            SACK_DARK, 0.55)                                  # folded cuff
    ellipse(202, 848, 34, 26, APRON_STRIPE, 0.9)              # cloth patch
    ellipse(202, 848, 34, 26, SACK_DARK, 0.25)
    ellipse(310, 900, 74, 18, FLOUR, 0.95)                    # spilled pile
    ellipse(288, 890, 40, 14, FLOUR)
    ellipse(352, 908, 30, 10, FLOUR, 0.8)
    # rolling pin abandoned on the floor, dusted white
    ellipse(806, 912, 104, 16, (120, 80, 50), 0.22)
    capsule(724, 896, 888, 884, 17, (196, 144, 88))
    capsule(724, 892, 888, 880, 13, (216, 168, 112))
    capsule(696, 900, 726, 896, 9, (168, 116, 66))
    capsule(886, 884, 916, 880, 9, (168, 116, 66))
    ellipse(800, 884, 62, 10, FLOUR, 0.55, -0.06)


def draw_robot_body():
    # feet: one planted, one stepped proudly forward
    ellipse(512, 902, 210, 30, (120, 80, 50), 0.28)          # shadow
    ellipse(446, 886, 56, 26, CORAL_DARK)
    ellipse(446, 878, 56, 24, CORAL)
    ellipse(596, 896, 60, 27, CORAL_DARK)
    ellipse(596, 888, 60, 25, CORAL)
    # legs
    capsule(452, 800, 448, 866, 24, TEAL_DARK)
    capsule(578, 800, 590, 874, 24, TEAL_DARK)
    # body: plump egg
    ellipse(512, 690, 168, 158, CREAM_SHADE)
    ellipse(512, 682, 168, 158, CREAM)
    # apron
    polygon([(424, 596), (600, 596), (624, 806), (400, 806)], APRON)
    polygon([(424, 596), (600, 596), (606, 650), (418, 650)], CORAL_DARK, 0.35)
    for i, x in enumerate(range(448, 592, 36)):
        capsule(x, 660, x - 6, 796, 7, APRON_STRIPE, 0.75)
    # apron pocket with a wooden spoon peeking out
    capsule(566, 716, 592, 648, 9, (176, 124, 72))
    ellipse(596, 640, 17, 23, (196, 144, 88), 1.0, 0.5)
    polygon([(528, 724), (600, 724), (594, 786), (534, 786)], CORAL_DARK, 0.55)
    polygon([(536, 732), (592, 732), (588, 778), (540, 778)], APRON)
    # neck ring
    ellipse(512, 548, 74, 26, TEAL)
    ellipse(512, 542, 74, 24, TEAL_DARK, 0.35)


def draw_arms():
    # arms reaching out and up to present the loaf
    capsule(372, 668, 262, 626, 30, CREAM_SHADE)
    capsule(372, 662, 262, 620, 30, CREAM)
    capsule(652, 668, 762, 626, 30, CREAM_SHADE)
    capsule(652, 662, 762, 620, 30, CREAM)
    # teal cuffs
    capsule(296, 634, 268, 624, 33, TEAL)
    capsule(728, 634, 756, 624, 33, TEAL)


def draw_head():
    # ear caps
    ellipse(356, 392, 34, 48, TEAL_DARK)
    ellipse(356, 386, 34, 48, TEAL)
    ellipse(668, 392, 34, 48, TEAL_DARK)
    ellipse(668, 386, 34, 48, TEAL)
    ellipse(356, 386, 16, 26, GOLD)
    ellipse(668, 386, 16, 26, GOLD)
    # dome head, held high and proud
    ellipse(512, 388, 168, 150, CREAM_SHADE)
    ellipse(512, 380, 168, 150, CREAM)
    # face screen
    ellipse(512, 396, 128, 104, SCREEN)
    ellipse(512, 388, 128, 104, (48, 60, 92))
    # proud sparkling eyes, looking at the viewer
    for cx in (462, 562):
        ellipse(cx, 382, 31, 42, EYE_GLOW)
        ellipse(cx, 388, 17, 27, INK)
        ellipse(cx - 8, 370, 9, 12, FLOUR)
        ellipse(cx + 9, 402, 4, 6, FLOUR, 0.9)
    # raised happy brow arcs
    capsule(438, 332, 462, 319, 8, EYE_GLOW, 0.95)
    capsule(462, 319, 488, 330, 8, EYE_GLOW, 0.95)
    capsule(536, 330, 562, 319, 8, EYE_GLOW, 0.95)
    capsule(562, 319, 586, 332, 8, EYE_GLOW, 0.95)
    # wide open proud smile, fully clear of the loaf
    ellipse(512, 448, 40, 30, INK)
    ellipse(512, 430, 42, 22, (48, 60, 92))
    ellipse(512, 464, 21, 12, PINK)
    # rosy cheeks
    ellipse(412, 440, 28, 17, PINK, 0.8)
    ellipse(612, 440, 28, 17, PINK, 0.8)
    # antenna, bent with effort, coral ball
    capsule(564, 254, 612, 192, 8, TEAL_DARK)
    ellipse(618, 184, 20, 20, CORAL)
    ellipse(611, 176, 7, 7, FLOUR, 0.85)
    # chef hat, tilted, flour-dusted
    ellipse(452, 234, 62, 44, CREAM_SHADE)
    ellipse(446, 226, 62, 44, FLOUR)
    ellipse(516, 210, 72, 52, FLOUR)
    ellipse(578, 234, 54, 40, FLOUR)
    polygon([(404, 264), (620, 240), (626, 284), (410, 308)], CREAM)
    polygon([(404, 264), (620, 240), (622, 258), (406, 282)], CREAM_SHADE, 0.6)


def draw_loaf():
    # the hero: a hilariously lopsided sourdough, tilted, one side
    # risen like a mountain, the other sagging over the robot's hand
    ellipse(512, 700, 292, 38, (120, 80, 50), 0.20)          # soft shadow
    # sagging right tip first (behind main body), drooping low
    ellipse(762, 682, 104, 58, LOAF_DARK, 1.0, 0.62)
    ellipse(754, 672, 100, 54, LOAF, 1.0, 0.62)
    # main loaf body: tall and domed, tilted toward the sag
    ellipse(498, 640, 272, 150, LOAF_DARK, 1.0, -0.12)
    ellipse(498, 628, 272, 150, LOAF, 1.0, -0.12)
    # the heroic bulge on the left, towering over the rest
    ellipse(344, 566, 140, 122, LOAF, 1.0, -0.28)
    ellipse(336, 548, 114, 96, LOAF_LIGHT, 0.9, -0.28)
    ellipse(322, 528, 76, 58, (246, 202, 138), 0.8, -0.3)
    # golden top light sweeping down to the sag
    ellipse(500, 578, 224, 86, LOAF_LIGHT, 0.7, -0.12)
    ellipse(448, 556, 146, 56, (246, 202, 138), 0.65, -0.16)
    # crust shading along the bottom
    ellipse(504, 706, 240, 62, LOAF_DEEP, 0.45, -0.08)
    # crescent shadow where the bulge meets the body
    ellipse(452, 600, 60, 108, LOAF_DEEP, 0.16, -0.3)
    # score slashes: short and fat across the bulge, shrinking to the sag
    for (x, y) in ((300, 522), (378, 498), (456, 514), (556, 550),
                   (644, 590)):
        capsule(x - 30, y + 15, x + 30, y - 15, 13, SCORE, 0.9)
        capsule(x - 30, y + 21, x + 30, y - 9, 5, LOAF_DEEP, 0.45)
    # a crack where the sagging side tore
    capsule(676, 600, 706, 642, 6, LOAF_DEEP, 0.8)
    capsule(706, 642, 688, 676, 5, LOAF_DEEP, 0.8)
    # flour dusting on top
    ellipse(388, 500, 96, 30, FLOUR, 0.55, -0.2)
    ellipse(548, 544, 108, 26, FLOUR, 0.4, -0.1)
    ellipse(296, 548, 52, 20, FLOUR, 0.5, -0.3)
    # hands gripping the loaf's sides
    ellipse(240, 632, 40, 34, CREAM_SHADE)
    ellipse(240, 626, 40, 34, CREAM)
    ellipse(784, 632, 40, 34, CREAM_SHADE)
    ellipse(784, 626, 40, 34, CREAM)
    for dx in (-18, 0, 18):
        capsule(240 + dx, 606, 240 + dx, 628, 5, CREAM_SHADE)
        capsule(784 + dx, 606, 784 + dx, 628, 5, CREAM_SHADE)


def draw_flour_and_sparkle():
    # flour dusted all over the robot
    ellipse(430, 272, 54, 22, FLOUR, 0.8, -0.3)               # on the hat
    ellipse(604, 302, 40, 18, FLOUR, 0.7, 0.4)                # on the dome
    ellipse(392, 520, 44, 20, FLOUR, 0.65, -0.5)              # shoulder
    ellipse(452, 856, 30, 12, FLOUR, 0.7)                     # on a boot
    # flour handprint pressed on the dome
    ellipse(374, 424, 14, 16, FLOUR, 0.85)
    for dx in (-14, -5, 5, 13):
        ellipse(374 + dx, 401, 5, 10, FLOUR, 0.85)
    # drifting flour puffs and sparkles around the loaf
    for (x, y, r, a) in ((222, 486, 30, 0.5), (258, 452, 20, 0.45),
                         (806, 470, 26, 0.5), (772, 436, 17, 0.4)):
        ellipse(x, y, r, r * 0.72, FLOUR, a)
    for (x, y, r) in ((196, 348, 26), (828, 318, 30), (772, 540, 18),
                      (248, 574, 16), (676, 282, 20), (338, 282, 15)):
        star(x, y, r, GOLD, 0.95)
    # tiny floating flour motes
    for (x, y) in ((180, 300), (300, 196), (706, 190), (866, 440),
                   (150, 560), (884, 620), (420, 156), (614, 138)):
        ellipse(x, y, 6, 6, FLOUR, 0.75)
    # warm steam wisps curling off the loaf, clear of the face
    for (x, y) in ((318, 442), (648, 500)):
        capsule(x, y, x - 16, y - 46, 8, FLOUR, 0.4)
        capsule(x - 16, y - 46, x + 4, y - 88, 7, FLOUR, 0.3)


def draw_scene():
    draw_background()
    draw_flour_sack()
    draw_robot_body()
    draw_arms()
    draw_head()
    draw_loaf()
    draw_flour_and_sparkle()


def downsample():
    out = bytearray(SIZE * SIZE * 3)
    n = SS * SS
    for y in range(SIZE):
        for x in range(SIZE):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * W + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += fb[i]
                    g += fb[i + 1]
                    b += fb[i + 2]
            o = (y * SIZE + x) * 3
            out[o], out[o + 1], out[o + 2] = r // n, g // n, b // n
    return out


def write_png(path, pixels):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw_scene()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    size = write_png(os.path.join(out_dir, "entry.png"), downsample())
    print(f"entry.png: {SIZE}x{SIZE}, {size} bytes")


if __name__ == "__main__":
    main()
