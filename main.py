#!/usr/bin/env python3
"""World's Worst Guard Dog: The Snack Heist.

A wordless comedy scene drawn entirely with raster primitives and encoded
as a PNG using only the Python standard library (struct + zlib).

Scene: a huge, proud, hopelessly friendly guard dog (complete with a little
guard cap and badge) enthusiastically holds a ladder steady while a smug
raccoon sits on the kitchen counter hugging a giant cookie jar, snacks
spilling everywhere. No text, no captions, no labels anywhere.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024

# --------------------------------------------------------------------------
# Tiny raster canvas
# --------------------------------------------------------------------------

class Canvas:
    def __init__(self, width, height):
        self.w = width
        self.h = height
        self.px = bytearray(width * height * 3)

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = color[0]
            self.px[i + 1] = color[1]
            self.px[i + 2] = color[2]

    def rect(self, x0, y0, x1, y1, color):
        x0 = max(0, int(x0)); x1 = min(self.w - 1, int(x1))
        y0 = max(0, int(y0)); y1 = min(self.h - 1, int(y1))
        row = bytes(color) * (x1 - x0 + 1)
        for y in range(y0, y1 + 1):
            i = (y * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def vgrad(self, x0, y0, x1, y1, top, bottom):
        span = max(1, y1 - y0)
        for y in range(int(y0), int(y1) + 1):
            t = (y - y0) / span
            color = tuple(int(top[c] + (bottom[c] - top[c]) * t)
                          for c in range(3))
            self.rect(x0, y, x1, y, color)

    def ellipse(self, cx, cy, rx, ry, color, outline=None, ow=5):
        x0 = int(cx - rx - 1); x1 = int(cx + rx + 1)
        y0 = int(cy - ry - 1); y1 = int(cy + ry + 1)
        inner = 1.0
        if outline is not None:
            inner = max(0.0, 1.0 - ow / max(1.0, min(rx, ry)))
        for y in range(y0, y1 + 1):
            dy = (y - cy) / ry
            if dy * dy > 1.0:
                continue
            half = rx * math.sqrt(1.0 - dy * dy)
            xa = int(cx - half); xb = int(cx + half)
            if outline is None:
                self.rect(xa, y, xb, y, color)
            else:
                self.rect(xa, y, xb, y, outline)
                if abs(dy) < inner:
                    ihalf = rx * inner * math.sqrt(
                        max(0.0, 1.0 - (dy / inner) ** 2))
                    self.rect(int(cx - ihalf), y, int(cx + ihalf), y, color)

    def circle(self, cx, cy, r, color, outline=None, ow=5):
        self.ellipse(cx, cy, r, r, color, outline, ow)

    def polygon(self, points, color):
        ys = [p[1] for p in points]
        y0 = max(0, int(min(ys))); y1 = min(self.h - 1, int(max(ys)))
        n = len(points)
        for y in range(y0, y1 + 1):
            nodes = []
            for i in range(n):
                xa, ya = points[i]
                xb, yb = points[(i + 1) % n]
                if (ya <= y < yb) or (yb <= y < ya):
                    nodes.append(xa + (y - ya) * (xb - xa) / (yb - ya))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.rect(int(nodes[i]), y, int(nodes[i + 1]), y, color)

    def thick_line(self, x0, y0, x1, y1, width, color):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(2, int(dist / 3))
        r = width / 2.0
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, color)

    def polyline(self, points, width, color):
        for i in range(len(points) - 1):
            self.thick_line(points[i][0], points[i][1],
                            points[i + 1][0], points[i + 1][1],
                            width, color)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color):
        steps = max(8, int(abs(a1 - a0) * max(rx, ry) / 4))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev is not None:
                self.thick_line(prev[0], prev[1], p[0], p[1], width, color)
            prev = p

    def rounded_rect(self, x0, y0, x1, y1, r, color, outline=None, ow=5):
        if outline is not None:
            self.rounded_rect(x0 - ow, y0 - ow, x1 + ow, y1 + ow,
                              r + ow, outline)
        self.rect(x0 + r, y0, x1 - r, y1, color)
        self.rect(x0, y0 + r, x1, y1 - r, color)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.circle(cx, cy, r, color)

    def star(self, cx, cy, r, color):
        pts = []
        for i in range(8):
            ang = math.pi / 2 + i * math.pi / 4
            rad = r if i % 2 == 0 else r * 0.32
            pts.append((cx + rad * math.cos(ang), cy - rad * math.sin(ang)))
        self.polygon(pts, color)

    def heart(self, cx, cy, s, color):
        self.circle(cx - s * 0.45, cy - s * 0.25, s * 0.5, color)
        self.circle(cx + s * 0.45, cy - s * 0.25, s * 0.5, color)
        self.polygon([(cx - s * 0.9, cy), (cx + s * 0.9, cy),
                      (cx, cy + s * 1.05)], color)


# --------------------------------------------------------------------------
# Palette
# --------------------------------------------------------------------------

INK      = (58, 38, 28)
WALL_TOP = (255, 236, 199)
WALL_BOT = (255, 205, 150)
FLOOR    = (176, 116, 66)
FLOOR_D  = (146, 90, 48)
TEAL     = (38, 132, 128)
TEAL_D   = (26, 96, 96)
TEAL_L   = (86, 176, 168)
CREAM    = (255, 248, 230)
SKY      = (150, 214, 246)
SUN      = (255, 214, 64)
RED      = (214, 48, 49)
RED_D    = (160, 30, 36)
GOLD     = (244, 172, 60)
DOG      = (238, 168, 74)
DOG_D    = (196, 122, 44)
DOG_EAR  = (140, 82, 38)
DOG_BELLY = (255, 226, 178)
PINK     = (246, 130, 150)
NAVY     = (34, 52, 96)
GREY     = (128, 134, 146)
GREY_D   = (72, 76, 90)
GREY_L   = (196, 200, 210)
COOKIE   = (196, 130, 66)
COOKIE_D = (120, 70, 34)
GLASS    = (196, 232, 240)
CHIPBAG  = (240, 120, 40)
CHIP     = (252, 206, 84)
GREEN    = (84, 176, 84)


def cookie(c, cx, cy, r):
    c.circle(cx, cy, r, COOKIE, COOKIE_D, 4)
    for dx, dy in ((-0.4, -0.3), (0.35, -0.45), (0.05, 0.15),
                   (-0.45, 0.4), (0.5, 0.35)):
        c.circle(cx + dx * r, cy + dy * r, max(3, r * 0.14), COOKIE_D)


# --------------------------------------------------------------------------
# Scene
# --------------------------------------------------------------------------

def draw(c):
    # --- kitchen shell -----------------------------------------------------
    c.vgrad(0, 0, W - 1, 800, WALL_TOP, WALL_BOT)
    # faint wall tiles
    for x in range(0, W, 86):
        c.rect(x, 0, x + 2, 800, (246, 214, 166))
    for y in range(0, 800, 86):
        c.rect(0, y, W - 1, y + 2, (246, 214, 166))
    # floor with planks
    c.rect(0, 800, W - 1, H - 1, FLOOR)
    for y in range(800, H, 56):
        c.rect(0, y, W - 1, y + 4, FLOOR_D)
    for x in range(40, W, 190):
        c.rect(x, 800, x + 4, H - 1, FLOOR_D)
    c.rect(0, 792, W - 1, 804, (120, 72, 40))          # skirting board

    # --- window (top left) -------------------------------------------------
    c.rounded_rect(52, 56, 356, 348, 18, SKY, INK, 7)
    c.circle(286, 128, 40, SUN, (232, 168, 32), 5)
    for cx, cy, r in ((120, 140, 34), (164, 126, 42), (210, 144, 32)):
        c.circle(cx, cy, r, (255, 255, 255))
    c.polygon([(52, 348), (170, 258), (268, 348)], GREEN)
    c.polygon([(196, 348), (292, 276), (356, 348)], (64, 148, 72))
    c.rect(196, 56, 212, 348, CREAM)                    # window cross
    c.rect(52, 192, 356, 208, CREAM)
    c.polygon([(52, 56), (128, 56), (96, 250), (52, 300)], RED)   # curtains
    c.polygon([(356, 56), (280, 56), (312, 250), (356, 300)], RED)
    c.rect(40, 348, 368, 368, (150, 96, 54))            # sill
    # little plant on the sill
    c.polygon([(292, 348), (338, 348), (330, 312), (300, 312)], (190, 90, 50))
    for dx, dy in ((-16, -34), (0, -48), (16, -34), (-8, -22), (10, -20)):
        c.ellipse(315 + dx, 312 + dy, 13, 22, GREEN)

    # --- wall clock (no numerals) ------------------------------------------
    c.circle(462, 138, 58, CREAM, INK, 7)
    c.thick_line(462, 138, 462, 102, 9, INK)
    c.thick_line(462, 138, 492, 152, 9, INK)
    c.circle(462, 138, 8, RED)

    # --- hanging utensils (kept clear of the dog's head) ---------------------
    c.rect(468, 250, 556, 262, INK)
    c.thick_line(496, 256, 496, 330, 10, (150, 96, 54))     # wooden spoon
    c.ellipse(496, 352, 20, 28, (196, 140, 82), INK, 4)
    c.thick_line(540, 256, 540, 322, 10, (120, 128, 140))   # ladle
    c.circle(540, 344, 22, (170, 178, 190), INK, 4)

    # --- upper cabinets (top right) -----------------------------------------
    c.rounded_rect(566, 52, 990, 292, 14, TEAL, TEAL_D, 7)
    for x0 in (586, 724, 862):
        c.rounded_rect(x0, 74, x0 + 118, 270, 10, TEAL_L, TEAL_D, 5)
        c.circle(x0 + 96, 172, 9, GOLD, INK, 3)
    # one cabinet door swung open, snack shelf inside
    c.rounded_rect(724, 74, 842, 270, 10, (250, 226, 180), TEAL_D, 5)
    c.rect(724, 168, 842, 180, (170, 110, 60))
    cookie(c, 762, 138, 24)
    c.rounded_rect(796, 104, 830, 166, 8, CHIPBAG, RED_D, 4)
    c.polygon([(796, 104), (830, 104), (813, 84)], RED)
    c.rounded_rect(738, 206, 778, 262, 8, RED, RED_D, 4)
    c.rounded_rect(790, 196, 828, 262, 8, (90, 160, 220), NAVY, 4)

    # --- counter -------------------------------------------------------------
    c.rect(512, 648, W - 1, 906, TEAL)
    for x0 in (540, 700, 860):
        c.rounded_rect(x0, 690, x0 + 136, 872, 12, TEAL_L, TEAL_D, 5)
        c.circle(x0 + 112, 780, 9, GOLD, INK, 3)
    c.rect(496, 618, W - 1, 652, (120, 76, 44))         # worktop slab
    c.rect(496, 618, W - 1, 630, (168, 112, 64))
    # sink + tap hint at far right
    c.arc(952, 618, 30, 44, math.pi, 2 * math.pi, 11, (120, 128, 140))
    c.thick_line(982, 618, 982, 592, 11, (120, 128, 140))

    # --- ladder leaning on the counter (the dog is "helping") ---------------
    rail = (150, 96, 54)
    c.thick_line(428, 892, 606, 626, 34, INK)           # dark outline pass
    c.thick_line(512, 892, 690, 626, 34, INK)
    c.thick_line(428, 892, 606, 626, 24, rail)
    c.thick_line(512, 892, 690, 626, 24, rail)
    for t in (0.16, 0.36, 0.56, 0.76, 0.94):
        xa = 428 + (606 - 428) * t
        ya = 892 + (626 - 892) * t
        xb = 512 + (690 - 512) * t
        yb = ya
        c.thick_line(xa, ya, xb, yb, 17, (196, 140, 82))

    # =======================================================================
    # THE DOG - huge, standing on hind legs, holding the ladder, beaming
    # =======================================================================
    # wagging tail (behind body) + motion arcs
    c.polyline([(196, 760), (118, 720), (84, 640)], 44, DOG)
    c.circle(84, 632, 30, DOG_BELLY)
    for r in (86, 122):
        c.arc(150, 700, r, r, math.radians(150), math.radians(215),
              9, DOG_D)

    # hind legs + big feet
    c.ellipse(212, 856, 58, 66, DOG, DOG_D, 6)
    c.ellipse(392, 856, 58, 66, DOG, DOG_D, 6)
    c.ellipse(196, 918, 76, 30, DOG, INK, 6)
    c.ellipse(408, 918, 76, 30, DOG, INK, 6)
    for fx in (196, 408):
        for dx in (-34, 0, 34):
            c.thick_line(fx + dx, 900, fx + dx, 926, 6, DOG_D)

    # body + belly
    c.ellipse(302, 672, 158, 196, DOG, INK, 7)
    c.ellipse(302, 716, 102, 142, DOG_BELLY)

    # front arms stretched out, paws gripping the ladder rails
    c.thick_line(404, 612, 520, 668, 58, DOG)
    c.thick_line(420, 706, 500, 782, 58, DOG)
    c.circle(528, 672, 40, DOG, INK, 6)                 # upper paw on rail
    c.circle(502, 788, 40, DOG, INK, 6)                 # lower paw on rail
    for px, py in ((528, 672), (502, 788)):
        for dx in (-20, 0, 20):
            c.thick_line(px + dx, py - 26, px + dx, py - 6, 6, DOG_D)

    # floppy ears (behind head)
    c.ellipse(168, 408, 56, 118, DOG_EAR, INK, 6)
    c.ellipse(436, 408, 56, 118, DOG_EAR, INK, 6)

    # head
    c.circle(302, 384, 150, DOG, INK, 7)
    # muzzle
    c.ellipse(302, 462, 96, 70, DOG_BELLY, DOG_D, 5)
    c.ellipse(302, 428, 40, 28, INK)                    # nose
    c.ellipse(288, 418, 13, 9, (255, 255, 255))         # nose shine
    # enormous proud grin
    c.arc(302, 446, 78, 58, math.radians(18), math.radians(162), 11, INK)
    # tongue lolling out happily
    c.rounded_rect(268, 492, 336, 566, 30, PINK, (196, 84, 108), 5)
    c.thick_line(302, 508, 302, 548, 6, (214, 104, 128))
    # rosy cheeks
    c.ellipse(196, 452, 30, 20, (250, 170, 140))
    c.ellipse(408, 452, 30, 20, (250, 170, 140))

    # eyes: wide, adoring, looking up at the raccoon
    for ex in (238, 366):
        c.ellipse(ex, 366, 34, 40, (255, 255, 255), INK, 5)
        c.circle(ex + 13, 350, 17, INK)
        c.circle(ex + 19, 343, 6, (255, 255, 255))
    # raised delighted eyebrows
    c.arc(238, 322, 40, 24, math.radians(200), math.radians(330), 10, DOG_EAR)
    c.arc(366, 322, 40, 24, math.radians(210), math.radians(340), 10, DOG_EAR)

    # little guard cap, worn at a jaunty angle
    c.polygon([(196, 300), (408, 268), (392, 196), (222, 222)], NAVY)
    c.ellipse(302, 208, 92, 34, NAVY)
    c.ellipse(396, 286, 74, 20, (24, 38, 72))           # brim
    c.circle(302, 240, 20, GOLD, INK, 4)                # cap badge
    c.star(302, 240, 12, (255, 240, 190))

    # collar + shiny badge (he takes the job VERY seriously)
    c.arc(302, 500, 118, 66, math.radians(24), math.radians(156), 30, RED)
    c.circle(302, 574, 26, GOLD, INK, 5)
    c.star(302, 574, 15, (255, 240, 190))

    # pride sparkles + hearts around the dog
    c.star(120, 300, 26, SUN)
    c.star(492, 420, 22, SUN)
    c.star(112, 520, 18, SUN)
    c.heart(470, 300, 24, PINK)
    c.heart(128, 168, 20, PINK)

    # =======================================================================
    # THE RACCOON - on the counter, hugging the cookie jar, smug as anything
    # =======================================================================
    # striped tail curling around the counter edge
    tail_pts = [(648, 566), (596, 596), (574, 648), (592, 700)]
    for i in range(len(tail_pts) - 1):
        col = GREY if i % 2 == 0 else GREY_D
        c.thick_line(tail_pts[i][0], tail_pts[i][1],
                     tail_pts[i + 1][0], tail_pts[i + 1][1], 46, col)
    c.circle(594, 706, 24, GREY_D)

    # body sitting on the counter
    c.ellipse(742, 536, 112, 96, GREY, INK, 7)
    c.ellipse(742, 562, 66, 62, GREY_L)
    # feet dangling over the counter edge
    c.ellipse(676, 632, 40, 24, GREY_D, INK, 5)
    c.ellipse(812, 632, 40, 24, GREY_D, INK, 5)

    # ears
    c.polygon([(668, 372), (652, 292), (724, 330)], GREY)
    c.polygon([(816, 372), (832, 292), (760, 330)], GREY)
    c.polygon([(676, 352), (668, 312), (706, 334)], PINK)
    c.polygon([(808, 352), (816, 312), (778, 334)], PINK)

    # head
    c.circle(742, 412, 102, GREY, INK, 7)
    # bandit mask
    c.ellipse(742, 402, 92, 42, GREY_D)
    c.polygon([(650, 402), (600, 386), (648, 428)], GREY_D)
    c.polygon([(834, 402), (884, 386), (836, 428)], GREY_D)
    # sly half-lidded eyes glancing at the dog
    for ex in (700, 784):
        c.ellipse(ex, 402, 24, 20, (255, 255, 255))
        c.circle(ex - 9, 404, 10, INK)
        c.circle(ex - 12, 400, 4, (255, 255, 255))
        c.arc(ex, 394, 26, 16, math.radians(195), math.radians(345), 8, INK)
    # snout + smug smirk
    c.ellipse(742, 466, 54, 38, GREY_L)
    c.ellipse(742, 444, 18, 13, INK)
    c.arc(752, 462, 34, 24, math.radians(15), math.radians(120), 8, INK)
    c.polygon([(770, 486), (786, 486), (778, 506)], (255, 255, 255))  # fang

    # --- the giant cookie jar, hugged tight ---------------------------------
    jar_x0, jar_y0, jar_x1, jar_y1 = 838, 392, 982, 618
    c.rounded_rect(jar_x0, jar_y0, jar_x1, jar_y1, 34, GLASS, INK, 7)
    cookie(c, 886, 560, 40)
    cookie(c, 944, 528, 36)
    cookie(c, 900, 478, 34)
    cookie(c, 950, 452, 28)
    c.rounded_rect(jar_x0 + 16, jar_y0 + 22, jar_x0 + 44, jar_y1 - 40,
                   13, (255, 255, 255))                 # glass shine
    c.rounded_rect(jar_x0 - 8, jar_y0 - 34, jar_x1 + 8, jar_y0 + 12,
                   16, RED, RED_D, 6)                   # lid, popped askew
    c.circle(910, jar_y0 - 44, 18, RED_D, INK, 4)

    # raccoon arms wrapped around the jar
    c.thick_line(812, 520, 884, 556, 42, GREY)
    c.circle(892, 560, 28, GREY_D, INK, 5)
    c.thick_line(820, 462, 872, 452, 40, GREY)
    c.circle(880, 452, 27, GREY_D, INK, 5)
    # free paw raised in triumph
    c.thick_line(656, 500, 606, 424, 40, GREY)
    c.circle(602, 416, 30, GREY_D, INK, 5)
    for dx in (-18, 0, 18):
        c.thick_line(602 + dx, 392, 602 + dx, 408, 6, GREY_L)

    # --- snack chaos ----------------------------------------------------------
    # tipped-over chip bag on the counter, chips spilling out
    c.polygon([(560, 618), (566, 522), (652, 540), (646, 618)], CHIPBAG)
    c.polygon([(566, 522), (652, 540), (640, 500), (580, 488)], RED)
    c.circle(606, 576, 26, SUN)
    for cx, cy in ((540, 606), (668, 608), (700, 618), (516, 618)):
        c.polygon([(cx - 20, cy), (cx + 20, cy - 6), (cx, cy - 26)], CHIP)
    # cookies escaping across counter and floor
    cookie(c, 726, 606, 22)
    cookie(c, 566, 700, 26)                             # mid-air, falling
    cookie(c, 520, 842, 30)
    cookie(c, 640, 936, 34)
    cookie(c, 852, 948, 28)
    cookie(c, 120, 958, 26)
    # crumbs everywhere
    for cx, cy, r in ((600, 640, 7), (700, 660, 6), (760, 640, 8),
                      (480, 920, 7), (580, 900, 6), (720, 900, 8),
                      (920, 880, 7), (330, 962, 6), (880, 700, 6)):
        c.circle(cx, cy, r, COOKIE_D)
    # a donut rolling away across the floor, motion lines trailing behind it
    for dy in (-16, 0, 16):
        c.thick_line(798, 934 + dy, 852, 934 + dy, 7, DOG_D)
    c.circle(902, 934, 38, (246, 170, 196), INK, 5)
    c.circle(902, 934, 14, FLOOR, INK, 4)
    for dx, dy in ((-20, -14), (16, -20), (22, 12), (-16, 18), (2, -27)):
        c.circle(902 + dx, 934 + dy, 5, (255, 255, 255))

    # (no ground shadows: solid ellipses drawn last would bury the feet
    #  and the escaped cookies; the floor planks ground the scene enough)


# --------------------------------------------------------------------------
# PNG encoding (stdlib only)
# --------------------------------------------------------------------------

def write_png(path, canvas):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)                                   # filter: none
        raw.extend(canvas.px[y * stride:(y + 1) * stride])

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", canvas.w, canvas.h,
                                        8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    canvas = Canvas(W, H)
    draw(canvas)
    os.makedirs("/output", exist_ok=True)
    size = write_png("/output/entry.png", canvas)
    print(f"wrote /output/entry.png ({canvas.w}x{canvas.h}, {size} bytes)")


if __name__ == "__main__":
    main()
