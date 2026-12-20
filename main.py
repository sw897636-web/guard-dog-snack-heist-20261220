#!/usr/bin/env python3
"""World's Worst Guard Dog: The Snack Heist.

A wordless comic picture drawn with the Python standard library only.
The scene: a big, dopey, over-friendly guard dog proudly holds a grocery
bag wide open while a tiny raccoon on the kitchen counter gleefully
tosses stolen snacks into it. No words anywhere; the joke is all in the
faces, the poses and the arc of flying cookies.

Rendering: shapes are scanline-filled polygons on a 2x supersampled
canvas, then box-downsampled to 1024x1024 for clean anti-aliased edges,
and written as a PNG with zlib + struct. No third-party imports.
"""

import math
import os
import struct
import zlib

SIZE = 1024
SS = 2
W = SIZE * SS
H = SIZE * SS

INK = (58, 38, 30)          # warm dark brown outline
WALL = (255, 232, 201)      # pale peach wall
WALL_LOW = (250, 214, 170)
TILE = (191, 227, 221)      # mint backsplash
TILE_LINE = (158, 205, 198)
FLOOR = (201, 139, 90)
FLOOR_LINE = (172, 112, 66)
COUNTER_TOP = (138, 90, 59)
COUNTER_EDGE = (110, 68, 42)
CABINET = (46, 125, 116)
CABINET_DARK = (34, 100, 92)
RUG = (224, 122, 95)
RUG_RING = (240, 160, 120)

DOG = (232, 163, 61)        # golden coat
DOG_DARK = (205, 128, 42)
DOG_CREAM = (255, 238, 205)
EAR = (196, 116, 44)
COLLAR = (214, 64, 64)
GOLD = (250, 196, 64)
CAP = (52, 96, 164)
CAP_DARK = (38, 72, 128)
TONGUE = (244, 130, 150)
MOUTH = (120, 44, 44)
BLUSH = (248, 168, 138)

COON = (122, 127, 138)      # raccoon grey
COON_DARK = (84, 89, 102)
COON_CREAM = (238, 236, 228)
MASK = (52, 52, 62)

BAG = (217, 160, 91)        # paper grocery bag
BAG_DARK = (188, 128, 66)
BAG_IN = (146, 96, 50)

COOKIE = (222, 168, 96)
CHOCO = (96, 56, 34)
CHIP_RED = (224, 74, 74)
CHIP_TEAL = (52, 168, 164)
CANDY = (244, 114, 182)
DONUT = (240, 150, 180)
DOUGH = (232, 186, 120)
GLASS = (196, 228, 238)
WHITE = (255, 255, 255)
HEART = (238, 92, 110)
SPARK = (250, 196, 64)

canvas = bytearray(W * H * 3)


def put_span(y, x0, x1, color):
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    start = (y * W + x0) * 3
    canvas[start:start + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)


def poly(points, color):
    """Scanline-fill a polygon given in 1024-space coordinates."""
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    y_top = max(0, int(math.floor(min(ys))))
    y_bot = min(H - 1, int(math.ceil(max(ys))))
    n = len(pts)
    for y in range(y_top, y_bot + 1):
        yc = y + 0.5
        nodes = []
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= yc < y2) or (y2 <= yc < y1):
                nodes.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            put_span(y, int(math.ceil(nodes[i] - 0.5)),
                     int(math.floor(nodes[i + 1] - 0.5)), color)


def centroid(points):
    return (sum(p[0] for p in points) / len(points),
            sum(p[1] for p in points) / len(points))


def grown(points, grow):
    cx, cy = centroid(points)
    out = []
    for x, y in points:
        dx, dy = x - cx, y - cy
        d = math.hypot(dx, dy) or 1.0
        out.append((x + dx / d * grow, y + dy / d * grow))
    return out


def shape(points, color, outline=7):
    if outline:
        poly(grown(points, outline), INK)
    poly(points, color)


def ellipse_pts(cx, cy, rx, ry, rot=0.0, a0=0.0, a1=360.0, steps=72):
    pts = []
    r = math.radians(rot)
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        ex, ey = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + ex * math.cos(r) - ey * math.sin(r),
                    cy + ex * math.sin(r) + ey * math.cos(r)))
    return pts


def ellipse(cx, cy, rx, ry, color, outline=7, rot=0.0):
    if outline:
        poly(ellipse_pts(cx, cy, rx + outline, ry + outline, rot), INK)
    poly(ellipse_pts(cx, cy, rx, ry, rot), color)


def circle(cx, cy, r, color, outline=7):
    ellipse(cx, cy, r, r, color, outline)


def capsule(x1, y1, x2, y2, width, color, outline=7):
    ang = math.atan2(y2 - y1, x2 - x1)
    pts = []
    for cx, cy, base in ((x2, y2, ang), (x1, y1, ang + math.pi)):
        for i in range(25):
            a = base - math.pi / 2 + math.pi * i / 24
            pts.append((cx + width / 2 * math.cos(a),
                        cy + width / 2 * math.sin(a)))
    shape(pts, color, outline)


def arc(cx, cy, rx, ry, a0, a1, width, color):
    steps = 48
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev is not None:
            capsule(prev[0], prev[1], p[0], p[1], width, color, outline=0)
        prev = p


def rrect(x, y, w, h, r, color, outline=7):
    pts = []
    for cx, cy, a0 in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0),
                       (x + r, y + h - r, 90), (x + r, y + r, 180)):
        for i in range(13):
            a = math.radians(a0 + 90 * i / 12)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    shape(pts, color, outline)


def star(cx, cy, r, color=GOLD):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rad = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    shape(pts, color, outline=5)


def heart(cx, cy, s, color):
    pts = []
    for i in range(49):
        t = 2 * math.pi * i / 48
        x = 16 * math.sin(t) ** 3
        y = (13 * math.cos(t) - 5 * math.cos(2 * t)
             - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * s / 16, cy - y * s / 16))
    shape(pts, color, outline=5)


def sparkle(cx, cy, s, color=SPARK):
    pts = [(cx, cy - s), (cx + s * 0.28, cy - s * 0.28), (cx + s, cy),
           (cx + s * 0.28, cy + s * 0.28), (cx, cy + s),
           (cx - s * 0.28, cy + s * 0.28), (cx - s, cy),
           (cx - s * 0.28, cy - s * 0.28)]
    shape(pts, color, outline=4)


def cookie(cx, cy, r, rot=0.0):
    circle(cx, cy, r, COOKIE, outline=6)
    for dx, dy, dr in ((-0.38, -0.3, 0.16), (0.3, -0.42, 0.14),
                       (0.42, 0.28, 0.17), (-0.3, 0.4, 0.14),
                       (0.02, 0.02, 0.15), (-0.55, 0.12, 0.12)):
        a = math.radians(rot)
        px = cx + r * (dx * math.cos(a) - dy * math.sin(a))
        py = cy + r * (dx * math.sin(a) + dy * math.cos(a))
        circle(px, py, r * dr, CHOCO, outline=0)


def chip_bag(cx, cy, w, h, color, rot=0.0):
    a = math.radians(rot)

    def tr(dx, dy):
        return (cx + dx * math.cos(a) - dy * math.sin(a),
                cy + dx * math.sin(a) + dy * math.cos(a))

    pts = [tr(-w / 2, -h / 2 + 8), tr(-w / 4, -h / 2 - 6), tr(0, -h / 2 + 8),
           tr(w / 4, -h / 2 - 6), tr(w / 2, -h / 2 + 8),
           tr(w / 2 - 6, h / 2), tr(-w / 2 + 6, h / 2)]
    shape(pts, color, outline=6)
    ex, ey = tr(0, 2)
    ellipse(ex, ey, w * 0.3, h * 0.26, WHITE, outline=0, rot=rot)
    cookie(ex, ey, w * 0.17, rot)


def candy(cx, cy, r, color, rot=0.0):
    a = math.radians(rot)
    for sgn in (-1, 1):
        tip = (cx + sgn * r * 2.1 * math.cos(a),
               cy + sgn * r * 2.1 * math.sin(a))
        side = (-math.sin(a), math.cos(a))
        base = (cx + sgn * r * 0.7 * math.cos(a),
                cy + sgn * r * 0.7 * math.sin(a))
        shape([tip, (base[0] + side[0] * r * 0.85,
                     base[1] + side[1] * r * 0.85),
               (base[0] - side[0] * r * 0.85,
                base[1] - side[1] * r * 0.85)], color, outline=5)
    circle(cx, cy, r, color, outline=5)
    arc(cx, cy, r * 0.62, r * 0.62, -60 + rot, 120 + rot, 7, WHITE)


def donut(cx, cy, r):
    circle(cx, cy, r, DOUGH, outline=6)
    circle(cx, cy, r * 0.82, DONUT, outline=0)
    circle(cx, cy, r * 0.34, DOUGH, outline=5)
    for dx, dy, c in ((-0.45, -0.3, WHITE), (0.4, -0.45, CHIP_TEAL),
                      (0.55, 0.35, GOLD), (-0.5, 0.42, CHIP_RED),
                      (0.05, -0.62, CANDY)):
        capsule(cx + dx * r - 7, cy + dy * r, cx + dx * r + 7,
                cy + dy * r + 5, 7, c, outline=0)


def background():
    poly([(0, 0), (1024, 0), (1024, 760), (0, 760)], WALL)
    poly([(0, 560), (1024, 560), (1024, 760), (0, 760)], WALL_LOW)
    # mint tile backsplash behind the counter
    poly([(330, 300), (1024, 300), (1024, 628), (330, 628)], TILE)
    for x in range(330, 1025, 86):
        capsule(x, 300, x, 628, 5, TILE_LINE, outline=0)
    for y in range(300, 629, 82):
        capsule(330, y, 1024, y, 5, TILE_LINE, outline=0)
    # floor with plank seams
    poly([(0, 760), (1024, 760), (1024, 1024), (0, 1024)], FLOOR)
    for y in (830, 905, 975):
        capsule(0, y, 1024, y, 6, FLOOR_LINE, outline=0)
    for x, y in ((140, 760), (520, 830), (880, 760), (300, 905),
                 (700, 975), (90, 975)):
        capsule(x, y, x - 26, y + 70, 6, FLOOR_LINE, outline=0)
    # the wall stays bare up top so the eye goes straight to the
    # dog, the raccoon and the bag
    # round rug under the dog
    ellipse(330, 945, 300, 62, RUG, outline=6)
    ellipse(330, 945, 238, 44, RUG_RING, outline=0)
    ellipse(330, 945, 168, 30, RUG, outline=0)


def counter():
    # cabinet front
    poly([(392, 656), (1024, 656), (1024, 928), (392, 928)], CABINET)
    for x in (470, 660, 850):
        rrect(x, 700, 150, 180, 14, CABINET_DARK, outline=5)
        circle(x + 75, 724, 10, GOLD, outline=4)
    # wooden worktop slab the raccoon stands on
    poly([(368, 612), (1024, 612), (1024, 662), (368, 662)], COUNTER_TOP)
    poly([(368, 644), (1024, 644), (1024, 662), (368, 662)], COUNTER_EDGE)
    capsule(368, 612, 1024, 612, 8, INK, outline=0)


def counter_snacks():
    # two cookies left on the counter, next in line for the bag
    cookie(958, 594, 28, 20)
    cookie(986, 564, 24, -15)


def dog_tail_and_body():
    # wagging tail swung clear of the body, with two paler ghost
    # tails either side of the swing so the wag itself is the shape
    capsule(190, 830, 64, 742, 78, (240, 190, 110), outline=0)
    capsule(190, 830, 96, 622, 78, (240, 190, 110), outline=0)
    capsule(186, 824, 76, 676, 86, DOG, outline=8)
    ellipse(70, 658, 48, 62, DOG_CREAM, outline=8, rot=-24)
    # haunches and big sitting body
    ellipse(196, 842, 118, 108, DOG_DARK, outline=7, rot=18)
    ellipse(452, 848, 104, 100, DOG_DARK, outline=7, rot=-16)
    ellipse(322, 706, 196, 252, DOG, outline=8)
    ellipse(338, 748, 128, 184, DOG_CREAM, outline=0)
    # navy guard vest panels and a gold star badge, so the dog's job
    # (and how badly he is doing it) reads before anything else
    shape([(196, 560), (268, 612), (252, 880), (168, 820), (158, 640)],
          CAP, outline=7)
    shape([(452, 566), (398, 620), (420, 884), (492, 816), (500, 646)],
          CAP, outline=7)
    star(222, 700, 34)
    # hind feet splayed happily on the rug
    ellipse(178, 938, 92, 40, DOG, outline=7, rot=-8)
    ellipse(478, 940, 92, 40, DOG, outline=7, rot=8)
    for fx in (128, 168, 428, 468):
        capsule(fx, 918, fx, 946, 8, INK, outline=0)


def dog_arms_and_bag():
    # both front legs stretched out, holding the bag wide open like a
    # doorman who has completely misunderstood the job; the far arm is
    # drawn again over the bag front below so the helping pose reads
    capsule(424, 648, 500, 552, 76, DOG, outline=7)
    capsule(448, 738, 672, 552, 76, DOG, outline=7)
    # bag interior and the haul already inside, poking up proudly:
    # a snack bag and a loose cookie, nothing unidentifiable
    shape([(452, 566), (742, 566), (716, 884), (478, 884)], BAG, outline=8)
    ellipse(597, 572, 148, 40, BAG_IN, outline=7)
    donut(552, 512, 42)
    cookie(648, 512, 38, 25)
    # bag front, folded rim and creases
    shape([(452, 600), (742, 600), (716, 884), (478, 884)], BAG, outline=8)
    poly([(452, 600), (742, 600), (738, 652), (456, 652)], BAG_DARK)
    capsule(452, 600, 742, 600, 9, INK, outline=0)
    capsule(520, 680, 512, 856, 8, BAG_DARK, outline=0)
    capsule(676, 680, 684, 856, 8, BAG_DARK, outline=0)
    cookie(597, 758, 52, 12)   # plain cookie emblem, no lettering
    # bag handles looped up into the dog's paws, pulled wide apart
    arc(512, 602, 68, 66, 180, 360, 23, INK)
    arc(512, 602, 68, 66, 180, 360, 13, BAG_DARK)
    arc(684, 602, 68, 66, 180, 360, 23, INK)
    arc(684, 602, 68, 66, 180, 360, 13, BAG_DARK)
    # the paws themselves are drawn last (dog_paws) so neither the
    # dog's head nor the raccoon can cover the grip on the handles


def dog_paws():
    # forearms reaching in over the rim, paws clamped on the handles;
    # the far forearm stays short above the rim so it cannot read as
    # something sticking out of the bag
    capsule(445, 640, 505, 552, 62, DOG, outline=7)
    capsule(648, 598, 680, 548, 58, DOG, outline=7)
    ellipse(512, 538, 44, 39, DOG, outline=7, rot=-10)
    ellipse(684, 538, 44, 39, DOG, outline=7, rot=10)
    # fingers wrapped over the handles, so the grip itself is visible
    for px in (490, 512, 534, 662, 684, 706):
        capsule(px, 540, px, 572, 17, DOG, outline=5)


def dog_head():
    # floppy ears flying out with enthusiasm
    ellipse(176, 356, 66, 138, EAR, outline=8, rot=22)
    ellipse(486, 344, 62, 128, EAR, outline=8, rot=-26)
    ellipse(190, 372, 34, 92, DOG_DARK, outline=0, rot=22)
    # head
    ellipse(332, 372, 188, 176, DOG, outline=8)
    ellipse(332, 300, 120, 74, DOG, outline=0)
    # too-small guard cap, tilted, blank gold badge
    shape(ellipse_pts(318, 228, 128, 78, rot=-9, a0=180, a1=360), CAP,
          outline=7)
    ellipse(404, 238, 96, 26, CAP_DARK, outline=7, rot=7)
    star(318, 196, 30)
    # raised dopey brows
    arc(258, 330, 44, 30, 195, 330, 13, INK)
    arc(402, 322, 44, 30, 210, 345, 13, INK)
    # wide shining eyes, glancing proudly toward the raccoon
    ellipse(262, 372, 40, 48, WHITE, outline=6)
    ellipse(406, 364, 40, 48, WHITE, outline=6)
    circle(278, 378, 19, INK, outline=0)
    circle(422, 370, 19, INK, outline=0)
    circle(285, 370, 7, WHITE, outline=0)
    circle(429, 362, 7, WHITE, outline=0)
    # muzzle, huge grin, tongue lolling
    ellipse(344, 470, 118, 84, DOG_CREAM, outline=6)
    ellipse(352, 428, 46, 34, INK, outline=0, rot=-6)
    ellipse(338, 418, 16, 10, WHITE, outline=0, rot=-20)
    shape(ellipse_pts(348, 492, 82, 58, a0=8, a1=172), MOUTH, outline=6)
    rrect(292, 486, 112, 30, 12, WHITE, outline=5)
    ellipse(356, 540, 40, 34, TONGUE, outline=6, rot=8)
    capsule(356, 518, 356, 556, 7, (222, 96, 122), outline=0)
    circle(196, 452, 30, BLUSH, outline=0)
    circle(486, 438, 28, BLUSH, outline=0)
    # collar with a blank round tag
    arc(332, 512, 150, 104, 24, 156, 34, COLLAR)
    arc(332, 512, 150, 104, 24, 156, 8, INK)
    circle(332, 622, 27, GOLD, outline=6)
    circle(332, 622, 12, (240, 168, 48), outline=0)


def raccoon():
    # striped tail curling up behind, bands clear of the body so it
    # reads as a raccoon tail and not a spare arm
    capsule(866, 572, 952, 462, 58, COON, outline=7)
    for t in (0.16, 0.42, 0.68):
        x = 866 + (952 - 866) * t
        y = 572 + (462 - 572) * t
        capsule(x - 24, y + 16, x + 24, y - 16, 26, COON_DARK, outline=0)
    ellipse(956, 452, 26, 35, COON_DARK, outline=7, rot=30)
    # body leaning toward the bag, feet planted on the counter
    ellipse(792, 516, 104, 116, COON, outline=8, rot=-10)
    ellipse(766, 540, 64, 82, COON_CREAM, outline=0, rot=-10)
    ellipse(730, 618, 52, 24, COON_DARK, outline=6, rot=-6)
    # far foot kicked up mid-scramble, motion ticks behind it
    ellipse(852, 596, 52, 24, COON_DARK, outline=6, rot=-32)
    arc(884, 612, 58, 40, -30, 70, 9, INK)
    arc(884, 612, 86, 62, -24, 62, 9, INK)
    # one arm flinging a cookie, the other hugging a chip bag
    capsule(716, 478, 618, 408, 48, COON, outline=7)
    circle(606, 400, 30, COON_DARK, outline=6)
    capsule(848, 500, 884, 566, 48, COON, outline=7)
    cookie(902, 592, 44, 16)
    # head with bandit mask and stuffed cheeks
    ellipse(716, 330, 34, 44, COON, outline=7, rot=-24)
    ellipse(836, 318, 34, 44, COON, outline=7, rot=24)
    ellipse(716, 330, 16, 24, COON_CREAM, outline=0, rot=-24)
    ellipse(836, 318, 16, 24, COON_CREAM, outline=0, rot=24)
    ellipse(778, 392, 108, 96, COON, outline=8)
    ellipse(778, 448, 76, 52, COON_CREAM, outline=0)
    shape(ellipse_pts(778, 382, 104, 44, rot=-4), MASK, outline=5)
    ellipse(738, 384, 26, 30, WHITE, outline=5)
    ellipse(818, 378, 26, 30, WHITE, outline=5)
    # pupils darting sideways toward the loot, brows angled down:
    # a thief mid-heist, not a guest being served
    circle(724, 392, 13, INK, outline=0)
    circle(804, 386, 13, INK, outline=0)
    circle(729, 386, 5, WHITE, outline=0)
    circle(809, 380, 5, WHITE, outline=0)
    capsule(708, 356, 760, 346, 12, INK, outline=0)
    capsule(848, 350, 798, 344, 12, INK, outline=0)
    # bulging stuffed cheeks, a cookie clamped in the grin
    circle(696, 456, 48, COON_CREAM, outline=6)
    circle(860, 448, 48, COON_CREAM, outline=6)
    ellipse(778, 434, 24, 17, INK, outline=0)
    arc(778, 442, 56, 40, 14, 166, 12, INK)
    cookie(838, 486, 30, -20)
    # crumbs flying from the stuffed cheeks
    for cx, cy in ((648, 478), (672, 508), (902, 500), (884, 532)):
        circle(cx, cy, 7, COOKIE, outline=4)
    circle(700, 420, 18, BLUSH, outline=0)
    circle(862, 412, 18, BLUSH, outline=0)


def flying_snacks():
    # a single cookie just leaving the raccoon's paw, dotted path
    # dropping into the open bag: one clear action line, no rain of
    # floating snacks blurring who is doing what
    for t in (0.25, 0.5, 0.75):
        x = 580 + (597 - 580) * t - 40 * math.sin(math.pi * t)
        y = 392 + (540 - 392) * t - 70 * math.sin(math.pi * t)
        circle(x, y, 8, INK, outline=0)
    cookie(572, 378, 34, 30)


def affection():
    # no hearts: the dog is not in love, he is bursting with pride
    # at a job catastrophically done; two sparkles carry the glow
    sparkle(128, 168, 34)
    sparkle(566, 116, 26)


def render():
    background()
    counter()
    counter_snacks()
    dog_tail_and_body()
    dog_arms_and_bag()
    dog_head()
    raccoon()
    dog_paws()
    flying_snacks()
    affection()


def downsample():
    out = bytearray(SIZE * SIZE * 3)
    stride = W * 3
    for y in range(SIZE):
        r0 = (2 * y) * stride
        r1 = r0 + stride
        o = y * SIZE * 3
        for x in range(SIZE):
            i = x * 6
            j = o + x * 3
            out[j] = (canvas[r0 + i] + canvas[r0 + i + 3]
                      + canvas[r1 + i] + canvas[r1 + i + 3]) >> 2
            out[j + 1] = (canvas[r0 + i + 1] + canvas[r0 + i + 4]
                          + canvas[r1 + i + 1] + canvas[r1 + i + 4]) >> 2
            out[j + 2] = (canvas[r0 + i + 2] + canvas[r0 + i + 5]
                          + canvas[r1 + i + 2] + canvas[r1 + i + 5]) >> 2
    return bytes(out)


def write_png(path, pixels):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = bytearray()
    row = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw.extend(pixels[y * row:(y + 1) * row])
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    render()
    pixels = downsample()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    size = write_png(os.path.join(out_dir, "entry.png"), pixels)
    print("wrote entry.png", SIZE, "x", SIZE, size, "bytes")


if __name__ == "__main__":
    main()
