#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

Pure-stdlib program that paints one 1024x1024 PNG of a fridge's secret
night life: leftovers holding a meeting, a milk carton standing guard
like a bouncer, and a cake with a slice missing pretending nothing
happened. Writes /output/entry.png. Deterministic: two runs are
byte-identical.
"""
import os
import struct
import zlib
import hashlib

W = 1024
H = 1024
OUT = "/output/entry.png"

# ---------------------------------------------------------------- pixels
buf = bytearray(W * H * 3)


def px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i] = c[0]
        buf[i + 1] = c[1]
        buf[i + 2] = c[2]


def blend(x, y, c, a):
    """Blend colour c over the pixel with alpha a (0..255)."""
    if 0 <= x < W and 0 <= y < H and a > 0:
        i = (y * W + x) * 3
        buf[i] = (c[0] * a + buf[i] * (255 - a)) // 255
        buf[i + 1] = (c[1] * a + buf[i + 1] * (255 - a)) // 255
        buf[i + 2] = (c[2] * a + buf[i + 2] * (255 - a)) // 255


def fill_rect(x0, y0, x1, y1, c):
    for y in range(max(0, y0), min(H, y1)):
        base = y * W * 3
        for x in range(max(0, x0), min(W, x1)):
            i = base + x * 3
            buf[i] = c[0]
            buf[i + 1] = c[1]
            buf[i + 2] = c[2]


def fill_circle(cx, cy, r, c):
    for dy in range(-r, r + 1):
        dx = int((r * r - dy * dy) ** 0.5)
        y = cy + dy
        if 0 <= y < H:
            base = y * W * 3
            for x in range(max(0, cx - dx), min(W, cx + dx + 1)):
                i = base + x * 3
                buf[i] = c[0]
                buf[i + 1] = c[1]
                buf[i + 2] = c[2]


def fill_circle_alpha(cx, cy, r, c, a):
    for dy in range(-r, r + 1):
        dx = int((r * r - dy * dy) ** 0.5)
        for x in range(cx - dx, cx + dx + 1):
            blend(x, cy + dy, c, a)


def fill_ellipse(cx, cy, rx, ry, c):
    for dy in range(-ry, ry + 1):
        t = 1.0 - (dy * dy) / float(ry * ry)
        dx = int(rx * (t ** 0.5)) if t > 0 else 0
        y = cy + dy
        if 0 <= y < H:
            base = y * W * 3
            for x in range(max(0, cx - dx), min(W, cx + dx + 1)):
                i = base + x * 3
                buf[i] = c[0]
                buf[i + 1] = c[1]
                buf[i + 2] = c[2]


def fill_ellipse_alpha(cx, cy, rx, ry, c, a):
    for dy in range(-ry, ry + 1):
        t = 1.0 - (dy * dy) / float(ry * ry)
        dx = int(rx * (t ** 0.5)) if t > 0 else 0
        for x in range(cx - dx, cx + dx + 1):
            blend(x, cy + dy, c, a)


def thick_line(x0, y0, x1, y1, w, c):
    n = max(abs(x1 - x0), abs(y1 - y0), 1) * 2
    r = w // 2
    for s in range(n + 1):
        t = s / float(n)
        x = int(x0 + (x1 - x0) * t)
        y = int(y0 + (y1 - y0) * t)
        fill_circle(x, y, r, c)


def fill_poly(points, c):
    """Scanline polygon fill."""
    if len(points) < 3:
        return
    ys = [p[1] for p in points]
    for y in range(max(0, min(ys)), min(H, max(ys) + 1)):
        xs = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                t = (y - y0) / float(y1 - y0)
                xs.append(x0 + t * (x1 - x0))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            for x in range(max(0, int(xs[k])), min(W, int(xs[k + 1]) + 1)):
                px(x, y, c)


def rrect(x0, y0, x1, y1, r, c):
    fill_rect(x0 + r, y0, x1 - r, y1, c)
    fill_rect(x0, y0 + r, x1, y1 - r, c)
    fill_circle(x0 + r, y0 + r, r, c)
    fill_circle(x1 - r, y0 + r, r, c)
    fill_circle(x0 + r, y1 - r, r, c)
    fill_circle(x1 - r, y1 - r, r, c)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ---------------------------------------------------------------- faces
DARK = (28, 24, 22)


def eyes(cx, cy, gap, r=7, look=0):
    fill_circle(cx - gap + look, cy, r, DARK)
    fill_circle(cx + gap + look, cy, r, DARK)
    fill_circle(cx - gap + look + 2, cy - 2, 2, (255, 255, 255))
    fill_circle(cx + gap + look + 2, cy - 2, 2, (255, 255, 255))


def smile(cx, cy, w, kind="smile"):
    if kind == "smile":
        for a in range(0, 13):
            t = a / 12.0
            x = int(cx - w + 2 * w * t)
            y = int(cy + 5 * (1 - (2 * t - 1) ** 2))
            fill_circle(x, y, 3, DARK)
    elif kind == "open":
        fill_ellipse(cx, cy + 3, w, 9, DARK)
    elif kind == "flat":
        thick_line(cx - w, cy, cx + w, cy, 5, DARK)
    elif kind == "ooh":
        fill_ellipse(cx, cy + 2, 7, 9, DARK)


def shadow(cx, cy, rx):
    fill_ellipse_alpha(cx, cy, rx, 12, (0, 0, 0), 70)


# ---------------------------------------------------------------- scene
# Back wall: cool blue-grey vertical gradient inside the fridge box.
for y in range(56, 969):
    t = (y - 56) / 912.0
    c = lerp((86, 108, 150), (44, 58, 92), t)
    for x in range(56, 969):
        i = (y * W + x) * 3
        buf[i] = c[0]
        buf[i + 1] = c[1]
        buf[i + 2] = c[2]

# Side depth: darker strips at the left/right inner edges.
for x in range(56, 130):
    a = int(70 * (130 - x) / 74.0)
    for y in range(56, 969):
        blend(x, y, (10, 14, 30), a)
for x in range(894, 969):
    a = int(70 * (x - 894) / 75.0)
    for y in range(56, 969):
        blend(x, y, (10, 14, 30), a)

# Fridge bulb glow: warm pool of light from the bulb at the top centre.
BULB = (512, 108)
for y in range(56, 640):
    for x in range(120, 905):
        d2 = (x - BULB[0]) ** 2 + (y - BULB[1]) ** 2
        if d2 < 430 * 430:
            d = d2 ** 0.5
            a = int(110 * max(0.0, 1.0 - d / 430.0) ** 1.6)
            if a > 0:
                blend(x, y, (255, 214, 130), a)

# Fridge frame (the door opening around the interior).
fill_rect(0, 0, 1024, 56, (14, 18, 34))
fill_rect(0, 968, 1024, 1024, (14, 18, 34))
fill_rect(0, 0, 56, 1024, (14, 18, 34))
fill_rect(968, 0, 1024, 1024, (14, 18, 34))
fill_rect(56, 56, 968, 64, (200, 210, 225))
fill_rect(56, 960, 968, 968, (200, 210, 225))
fill_rect(56, 56, 64, 968, (200, 210, 225))
fill_rect(960, 56, 968, 968, (200, 210, 225))

# Bulb fixture + bulb.
fill_rect(468, 64, 556, 86, (40, 42, 52))
fill_circle(512, 102, 26, (255, 238, 175))
fill_circle(512, 102, 15, (255, 248, 215))

# Wall clock showing 3:00 (it is 3 a.m.).
fill_circle(150, 150, 48, (30, 30, 34))
fill_circle(150, 150, 42, (244, 244, 238))
thick_line(150, 150, 176, 150, 7, (30, 30, 34))   # hour hand -> 3
thick_line(150, 150, 150, 122, 7, (30, 30, 34))   # minute hand -> 12
fill_circle(150, 150, 5, (30, 30, 34))

# ---------------------------------------------------------------- shelves
def shelf(y):
    fill_rect(56, y, 968, y + 14, (176, 198, 216))
    fill_rect(56, y, 968, y + 4, (232, 240, 248))
    fill_rect(56, y + 14, 968, y + 18, (20, 28, 48))


shelf(400)
shelf(700)
# Fridge floor.
fill_rect(56, 940, 968, 968, (150, 172, 194))
fill_rect(56, 940, 968, 946, (220, 230, 240))

# ---------------------------------------------------------------- top shelf props
# Pickle jar.
shadow(160, 400, 55)
rrect(112, 292, 208, 400, 14, (148, 188, 138))
fill_rect(106, 276, 214, 296, (96, 120, 88))
fill_ellipse(140, 330, 16, 26, (52, 110, 52))
fill_ellipse(172, 360, 16, 26, (62, 122, 58))
fill_ellipse(158, 300, 13, 20, (70, 130, 62))
# Jam jar.
shadow(295, 400, 50)
rrect(252, 322, 338, 400, 14, (196, 70, 66))
fill_rect(246, 306, 344, 324, (214, 178, 80))
fill_ellipse(295, 344, 30, 10, (226, 110, 100))
# Cheese wedge.
shadow(700, 400, 60)
fill_poly([(640, 400), (640, 330), (762, 400)], (242, 202, 64))
fill_circle(680, 372, 9, (210, 168, 40))
fill_circle(716, 384, 7, (210, 168, 40))
fill_circle(700, 352, 6, (210, 168, 40))
# Ketchup bottle.
shadow(885, 400, 40)
rrect(856, 318, 914, 400, 12, (198, 52, 48))
fill_rect(872, 296, 898, 320, (198, 52, 48))
fill_rect(866, 282, 904, 298, (240, 240, 235))

# ---------------------------------------------------------------- the meeting (middle shelf)
# Mini whiteboard on an easel: the agenda is a pie chart (one slice gone).
thick_line(716, 640, 700, 700, 6, (90, 70, 45))
thick_line(814, 640, 830, 700, 6, (90, 70, 45))
fill_rect(696, 470, 834, 644, (52, 52, 58))
fill_rect(706, 480, 824, 634, (250, 250, 246))
# Pie chart: three quarters blue, one quarter red (the missing slice).
for dy in range(-42, 43):
    for dx in range(-42, 43):
        if dx * dx + dy * dy <= 42 * 42:
            c = (214, 70, 60) if (dx >= 0 and dy <= 0) else (70, 130, 200)
            px(765 + dx, 552 + dy, c)
fill_circle(765, 552, 42, (70, 130, 200))
fill_poly([(765, 552), (807, 552), (765, 510)], (214, 70, 60))
fill_circle(765, 552, 6, (250, 250, 246))

# Meeting table.
shadow(470, 700, 170)
fill_ellipse(470, 694, 52, 10, (110, 76, 42))
fill_rect(460, 610, 480, 694, (122, 86, 48))
fill_ellipse(470, 606, 165, 30, (168, 120, 66))
fill_ellipse(470, 600, 165, 28, (196, 146, 84))

# Chairman: a little container standing ON the table, running the meeting.
rrect(436, 512, 504, 600, 12, (88, 158, 198))
fill_rect(430, 496, 510, 516, (58, 110, 150))
eyes(470, 548, 16, look=2)
smile(470, 566, 10, "open")
# Tiny red tie.
fill_poly([(470, 574), (458, 590), (470, 598), (482, 590)], (198, 52, 48))
# Raised arm, gesturing at the whiteboard.
thick_line(500, 540, 548, 500, 9, (58, 110, 150))
fill_circle(550, 498, 8, (58, 110, 150))
# Coffee mug on the table.
rrect(556, 566, 592, 600, 6, (240, 240, 235))
fill_ellipse(592, 582, 10, 12, (240, 240, 235))
fill_ellipse(592, 582, 6, 8, (88, 158, 198))

# Left attendee: green tupperware, listening hard.
shadow(295, 700, 55)
rrect(248, 606, 342, 700, 12, (66, 172, 112))
fill_rect(242, 590, 348, 610, (44, 138, 88))
eyes(295, 644, 17, look=6)
smile(295, 664, 10, "ooh")
thick_line(342, 640, 392, 622, 9, (44, 138, 88))
fill_circle(394, 621, 8, (44, 138, 88))

# Right attendee: orange takeout box, agreeing.
shadow(646, 700, 55)
rrect(600, 606, 692, 700, 10, (232, 142, 62))
fill_poly([(600, 606), (620, 588), (672, 588), (692, 606)], (200, 112, 40))
eyes(646, 646, 17, look=-5)
smile(646, 666, 10, "smile")
thick_line(692, 640, 716, 606, 9, (200, 112, 40))
fill_circle(717, 604, 8, (200, 112, 40))

# Front attendee: small white container, lid ajar, peeking over the table.
shadow(430, 700, 45)
rrect(392, 648, 470, 700, 10, (238, 238, 232))
fill_poly([(388, 650), (470, 636), (476, 652), (394, 664)], (200, 200, 194))
eyes(431, 676, 14, look=0)
smile(431, 690, 8, "smile")

# ---------------------------------------------------------------- milk bouncer (floor, right)
shadow(882, 940, 62)
# Carton body + gable top + cap.
fill_poly([(836, 940), (836, 800), (882, 758), (928, 800), (928, 940)], (246, 246, 240))
fill_rect(872, 742, 892, 762, (52, 96, 168))
fill_rect(836, 800, 928, 812, (52, 96, 168))
# Sunglasses.
fill_rect(848, 828, 876, 846, (16, 16, 18))
fill_rect(890, 828, 918, 846, (16, 16, 18))
thick_line(876, 836, 890, 836, 4, (16, 16, 18))
# Stern flat mouth.
thick_line(866, 872, 900, 872, 5, DARK)
# Arms crossed.
thick_line(842, 886, 922, 912, 11, (210, 210, 204))
thick_line(922, 886, 842, 912, 11, (226, 226, 220))
fill_circle(842, 886, 8, (226, 226, 220))
fill_circle(922, 886, 8, (210, 210, 204))

# ---------------------------------------------------------------- cake (floor, left)
# Plate.
fill_ellipse(232, 934, 138, 18, (240, 240, 235))
fill_ellipse(232, 930, 138, 16, (250, 250, 246))
shadow(232, 940, 120)
# Cake body with a wedge missing on the right.
rrect(142, 856, 322, 930, 18, (196, 138, 88))
fill_rect(142, 856, 322, 884, (255, 208, 224))
fill_circle(150, 884, 10, (255, 208, 224))
fill_circle(190, 884, 10, (255, 208, 224))
fill_circle(230, 884, 10, (255, 208, 224))
fill_circle(270, 884, 10, (255, 208, 224))
fill_circle(310, 884, 10, (255, 208, 224))
# The missing wedge: a proper slice cut out from the cake's centre to its
# right edge, so the cake keeps most of its body and the gap reads as one
# slice gone (the slice itself is leaning on the plate in disguise).
fill_poly([(232, 890), (322, 876), (322, 930)], (46, 60, 95))
# Crumb-coloured cut face along the diagonal, so the gap reads as cake.
thick_line(232, 890, 322, 876, 5, (240, 205, 150))
# Candle on the cake, still lit at 3 a.m.
fill_rect(228, 828, 238, 858, (250, 250, 246))
fill_circle(233, 824, 7, (255, 214, 90))
fill_circle(233, 824, 4, (255, 160, 40))
# The missing slice, leaning on the plate in disguise: sunglasses + moustache.
fill_poly([(348, 934), (348, 872), (398, 934)], (232, 178, 120))
fill_poly([(348, 872), (398, 934), (398, 884)], (255, 208, 224))
fill_rect(356, 896, 372, 908, (16, 16, 18))
fill_rect(378, 896, 394, 908, (16, 16, 18))
thick_line(372, 901, 378, 901, 3, (16, 16, 18))
fill_ellipse(373, 918, 14, 5, (30, 24, 20))
fill_ellipse(362, 916, 7, 4, (30, 24, 20))
fill_ellipse(384, 916, 7, 4, (30, 24, 20))

# ---------------------------------------------------------------- PNG encode
def chunk(typ, data):
    out = struct.pack(">I", len(data)) + typ + data
    out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
    return out


raw = bytearray()
for y in range(H):
    raw.append(0)
    raw += buf[y * W * 3:(y + 1) * W * 3]

png = b"\x89PNG\r\n\x1a\n"
png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
png += chunk(b"IEND", b"")

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "wb") as f:
    f.write(png)

print("wrote %s %dx%d %d bytes sha256=%s" % (
    OUT, W, H, len(png), hashlib.sha256(png).hexdigest()))
