#!/usr/bin/env python3
"""Snowman on His First Beach Job: The Melting Ice Cream Seller.

Pure-stdlib rasterizer: every pixel is computed here, and the PNG is
encoded by hand (zlib + CRC), so it runs in a bare Python image.
"""
import math
import os
import struct
import zlib

W = 1024
H = 1024
buf = bytearray(W * H * 3)


def clamp(v):
    return 0 if v < 0 else 255 if v > 255 else int(v)


def mix(a, b, t):
    return (a[0] + (b[0] - a[0]) * t,
            a[1] + (b[1] - a[1]) * t,
            a[2] + (b[2] - a[2]) * t)


def shade(c, f):
    return (c[0] * f, c[1] * f, c[2] * f)


def put(x, y, c, alpha=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if alpha >= 1.0:
            buf[i] = clamp(c[0])
            buf[i + 1] = clamp(c[1])
            buf[i + 2] = clamp(c[2])
        else:
            buf[i] = clamp(buf[i] * (1 - alpha) + c[0] * alpha)
            buf[i + 1] = clamp(buf[i + 1] * (1 - alpha) + c[1] * alpha)
            buf[i + 2] = clamp(buf[i + 2] * (1 - alpha) + c[2] * alpha)


def vgrad(y0, y1, top, bottom, wave=0.0):
    for y in range(max(0, y0), min(H, y1)):
        t = (y - y0) / max(1, (y1 - y0))
        c = mix(top, bottom, t)
        for x in range(W):
            yy = y
            if wave:
                yy = y + int(wave * math.sin(x / 55.0))
                if yy < y0 or yy >= y1:
                    continue
            put(x, yy, c)


def ellipse(cx, cy, rx, ry, color, alpha=1.0):
    x0, x1 = int(cx - rx), int(cx + rx) + 1
    y0, y1 = int(cy - ry), int(cy + ry) + 1
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            dx = (x - cx) / rx
            dy = (y - cy) / ry
            if dx * dx + dy * dy <= 1.0:
                c = color(x, y, dx, dy) if callable(color) else color
                put(x, y, c, alpha)


def ellipse_ring(cx, cy, rx, ry, width, color, alpha=1.0):
    x0, x1 = int(cx - rx - width), int(cx + rx + width) + 1
    y0, y1 = int(cy - ry - width), int(cy + ry + width) + 1
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            dx = (x - cx) / rx
            dy = (y - cy) / ry
            d = math.sqrt(dx * dx + dy * dy)
            if abs(d - 1.0) * min(rx, ry) <= width / 2.0:
                put(x, y, color, alpha)


def circle(cx, cy, r, color, alpha=1.0):
    ellipse(cx, cy, r, r, color, alpha)


def ball(cx, cy, r, base, hi=(255, 255, 255), outline=None):
    def grad(x, y, dx, dy):
        # light falls from the upper left; lower right falls into shade
        light = 0.5 - 0.42 * dx - 0.42 * dy
        light = max(0.0, min(1.0, light))
        c = mix(shade(base, 0.72), base, min(1.0, light * 1.6))
        if light > 0.72:
            c = mix(c, hi, (light - 0.72) * 2.2)
        return c
    ellipse(cx, cy, r, r, grad)
    if outline:
        ellipse_ring(cx, cy, r - 2, r - 2, 5, outline, 0.55)


def snowball(cx, cy, rx, ry):
    def grad(x, y, dx, dy):
        light = 0.55 - 0.38 * dx - 0.40 * dy
        light = max(0.0, min(1.0, light))
        c = mix((168, 205, 235), (246, 252, 255), min(1.0, light * 1.55))
        if dy > 0.55:  # wet, translucent-looking base where he melts
            c = mix(c, (150, 205, 240), (dy - 0.55) * 0.9)
        return c
    ellipse(cx, cy, rx, ry, grad)
    ellipse_ring(cx, cy, rx - 2, ry - 2, 6, (110, 165, 210), 0.65)
    # sparkle highlights
    ellipse(cx - rx * 0.38, cy - ry * 0.42, rx * 0.20, ry * 0.13,
            (255, 255, 255), 0.75)


def polygon(points, color, alpha=1.0):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    x0, x1 = int(min(xs)), int(max(xs)) + 1
    y0, y1 = int(min(ys)), int(max(ys)) + 1
    n = len(points)
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            inside = False
            j = n - 1
            for i in range(n):
                xi, yi = points[i]
                xj, yj = points[j]
                if (yi > y) != (yj > y):
                    if x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                        inside = not inside
                j = i
            if inside:
                c = color(x, y) if callable(color) else color
                put(x, y, c, alpha)


def line(x0, y0, x1, y1, width, color, alpha=1.0):
    pad = width
    lo_x, hi_x = int(min(x0, x1) - pad), int(max(x0, x1) + pad) + 1
    lo_y, hi_y = int(min(y0, y1) - pad), int(max(y0, y1) + pad) + 1
    dx, dy = x1 - x0, y1 - y0
    length2 = dx * dx + dy * dy or 1.0
    for y in range(max(0, lo_y), min(H, hi_y)):
        for x in range(max(0, lo_x), min(W, hi_x)):
            t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / length2))
            px, py = x0 + t * dx, y0 + t * dy
            if (x - px) ** 2 + (y - py) ** 2 <= (width / 2.0) ** 2:
                put(x, y, color, alpha)


def polyline(points, width, color, alpha=1.0):
    for a, b in zip(points, points[1:]):
        line(a[0], a[1], b[0], b[1], width, color, alpha)
    for p in points:
        circle(p[0], p[1], width / 2.0, color, alpha)


def arc(cx, cy, r, a0, a1, width, color, alpha=1.0, ry=None):
    steps = max(8, int(abs(a1 - a0) * r / 4))
    pts = []
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        pts.append((cx + r * math.cos(a), cy + (ry or r) * math.sin(a)))
    polyline(pts, width, color, alpha)


def rect(x0, y0, x1, y1, color, alpha=1.0):
    for y in range(max(0, int(y0)), min(H, int(y1))):
        for x in range(max(0, int(x0)), min(W, int(x1))):
            c = color(x, y) if callable(color) else color
            put(x, y, c, alpha)


def droplet(cx, cy, s, color=(90, 190, 245)):
    ellipse(cx, cy + s * 0.35, s * 0.62, s * 0.72, color, 0.92)
    polygon([(cx - s * 0.55, cy + s * 0.25), (cx + s * 0.55, cy + s * 0.25),
             (cx, cy - s)], color, 0.92)
    ellipse(cx - s * 0.2, cy + s * 0.2, s * 0.16, s * 0.3, (255, 255, 255), 0.8)


def sparkle(cx, cy, s, color=(255, 255, 255)):
    polygon([(cx, cy - s), (cx + s * 0.22, cy - s * 0.22), (cx + s, cy),
             (cx + s * 0.22, cy + s * 0.22), (cx, cy + s),
             (cx - s * 0.22, cy + s * 0.22), (cx - s, cy),
             (cx - s * 0.22, cy - s * 0.22)], color, 0.9)


def pseudo(seed):
    # deterministic speckle source (no random module state to worry about)
    v = (seed * 1103515245 + 12345) & 0x7FFFFFFF
    return v / 0x7FFFFFFF


def draw():
    # ---------- sky, sea, sand ----------
    vgrad(0, 470, (84, 196, 250), (205, 244, 255))
    vgrad(430, 660, (24, 178, 205), (94, 222, 222))
    # foam line where sea meets sand
    for x in range(W):
        edge = 640 + int(14 * math.sin(x / 90.0))
        for y in range(edge, edge + 16):
            put(x, y, (255, 255, 255), 0.85 - (y - edge) / 22.0)
    vgrad(648, H, (252, 232, 180), (244, 205, 140))
    for i in range(900):  # sand speckle
        x = int(pseudo(i * 3 + 1) * W)
        y = 665 + int(pseudo(i * 3 + 2) * (H - 675))
        put(x, y, (226, 188, 122), 0.5)
        put(x + 1, y, (255, 244, 205), 0.5)
    # gentle wave arcs on the sea
    for i, (wx, wy, wr) in enumerate([(120, 500, 60), (330, 545, 80),
                                      (700, 505, 70), (905, 555, 85),
                                      (520, 585, 65), (180, 600, 55)]):
        arc(wx, wy, wr, math.pi * 1.08, math.pi * 1.92, 6,
            (255, 255, 255), 0.55, ry=wr * 0.32)

    # ---------- sun with heat rays ----------
    sx, sy = 898, 126
    for k in range(12):
        a = k * math.pi / 6 + 0.26
        x0, y0 = sx + 108 * math.cos(a), sy + 108 * math.sin(a)
        x1, y1 = sx + 152 * math.cos(a), sy + 152 * math.sin(a)
        line(x0, y0, x1, y1, 17, (255, 176, 32), 0.95)
        circle(x1, y1, 9, (255, 176, 32), 0.95)
    ball(sx, sy, 96, (255, 205, 40), hi=(255, 248, 190))
    ellipse_ring(sx, sy, 94, 94, 6, (240, 150, 20), 0.7)
    # the sun is grinning at him
    circle(sx - 32, sy - 14, 9, (120, 70, 10))
    circle(sx + 32, sy - 14, 9, (120, 70, 10))
    arc(sx, sy + 6, 42, math.pi * 0.15, math.pi * 0.85, 9, (120, 70, 10))
    ellipse(sx - 56, sy + 22, 16, 10, (255, 140, 90), 0.65)
    ellipse(sx + 56, sy + 22, 16, 10, (255, 140, 90), 0.65)
    # wavy heat lines drifting down from the sun
    for hx in (688, 748, 962):
        pts = [(hx + 13 * math.sin(t / 24.0), 292 + t) for t in range(0, 126, 5)]
        polyline(pts, 8, (255, 150, 60), 0.42)

    # ---------- clouds ----------
    for cx, cy, s in [(185, 130, 1.0), (480, 86, 0.72)]:
        for dx, dy, rx, ry in [(-70, 12, 62, 34), (0, -14, 78, 46),
                               (72, 10, 60, 32), (0, 20, 95, 30)]:
            ellipse(cx + dx * s, cy + dy * s, rx * s, ry * s,
                    (255, 255, 255), 0.96)

    # ---------- ice-cream cart (left) ----------
    # umbrella: alternating red / cream wedges
    ux, uy, ur = 238, 430, 215
    for k in range(8):
        a0 = math.pi + k * math.pi / 8
        a1 = math.pi + (k + 1) * math.pi / 8
        pts = [(ux, uy)]
        for i in range(9):
            a = a0 + (a1 - a0) * i / 8
            pts.append((ux + ur * math.cos(a), uy + ur * 0.62 * math.sin(a)))
        polygon(pts, (232, 62, 72) if k % 2 == 0 else (255, 246, 228))
    arc(ux, uy, ur, math.pi, 2 * math.pi, 7, (170, 40, 55), 0.8, ry=ur * 0.62)
    circle(ux, uy - ur * 0.62 - 6, 13, (232, 62, 72))
    line(ux, uy - 120, ux, 800, 11, (120, 82, 52))  # pole
    # cart body with stripes
    rect(96, 612, 392, 806, lambda x, y: (255, 246, 228))
    for i in range(6):
        rect(96 + i * 50, 612, 121 + i * 50, 806, (245, 120, 140))
    rect(88, 596, 400, 622, (150, 96, 58))          # counter top
    rect(88, 596, 400, 606, (190, 132, 84))
    rect(96, 770, 392, 806, (150, 96, 58))
    # little tubs of flavours on the counter
    for i, c in enumerate([(255, 150, 180), (160, 230, 190), (150, 95, 60)]):
        tx = 140 + i * 82
        rect(tx - 30, 560, tx + 30, 598, (210, 225, 235))
        ellipse(tx, 560, 31, 12, c)
        ball(tx, 548, 17, c)
    # wheels
    for wx in (150, 340):
        circle(wx, 828, 34, (90, 60, 40))
        circle(wx, 828, 15, (200, 170, 130))
    ellipse(245, 872, 185, 22, (190, 150, 95), 0.45)  # cart shadow

    # ---------- his melt puddle (under everything of him) ----------
    ellipse(585, 928, 265, 58, (120, 200, 242), 0.85)
    ellipse(585, 920, 225, 44, (165, 222, 252), 0.9)
    ellipse(500, 912, 90, 16, (230, 250, 255), 0.75)
    ellipse_ring(585, 928, 258, 54, 5, (80, 170, 225), 0.7)
    # his scarf, floating sadly in the puddle
    scarf = [(408 + i * 16, 936 + 13 * math.sin(i / 1.6)) for i in range(13)]
    polyline(scarf, 26, (214, 48, 64), 0.95)
    polyline(scarf, 9, (245, 110, 120), 0.9)
    for fx in range(5):  # fringe
        line(408, 936, 388 - fx * 3, 922 + fx * 9, 6, (214, 48, 64), 0.95)

    # ---------- snowman ----------
    cx = 585
    ellipse(cx + 10, 905, 205, 34, (190, 150, 95), 0.35)  # soft shadow
    snowball(cx, 798, 178, 138)      # base, already slumping wide
    snowball(cx, 632, 138, 122)      # middle
    snowball(cx, 458, 108, 102)      # head
    # melt drips running down his sides
    for dx, top, ln in [(-150, 760, 90), (152, 745, 110), (-118, 600, 70),
                        (120, 590, 84), (-92, 470, 58)]:
        pts = [(cx + dx + 6 * math.sin(t / 18.0), top + t)
               for t in range(0, ln, 8)]
        polyline(pts, 13, (170, 218, 250), 0.85)
        droplet(cx + dx, top + ln + 12, 15)

    # stick arms (behind apron, in front of body edges)
    brown = (110, 72, 42)
    # his left arm (viewer right) proudly holds the cone high
    polyline([(cx + 118, 600), (cx + 198, 528), (cx + 216, 448)], 17, brown)
    polyline([(cx + 216, 448), (cx + 248, 420)], 11, brown)
    polyline([(cx + 216, 448), (cx + 190, 418)], 11, brown)
    # his right arm (viewer left) gives a brave thumbs-up
    polyline([(cx - 118, 612), (cx - 212, 560), (cx - 238, 478)], 17, brown)
    polyline([(cx - 238, 478), (cx - 238, 430)], 13, brown)   # thumb
    polyline([(cx - 238, 478), (cx - 268, 452)], 10, brown)
    polyline([(cx - 238, 478), (cx - 210, 450)], 10, brown)

    # striped seller apron over middle + base
    apron = [(cx - 88, 548), (cx + 88, 548), (cx + 128, 838), (cx - 128, 838)]
    polygon(apron, lambda x, y: (255, 252, 244))
    for i in range(-3, 4):
        stripe = [(cx + i * 38 - 9, 548), (cx + i * 38 + 9, 548),
                  (cx + i * 50 + 12, 838), (cx + i * 50 - 12, 838)]
        # clip stripes to the apron by drawing only inside its span per row
        polygon(stripe, (232, 62, 72), 0.92)
    # re-trim apron edges over the stripes
    line(cx - 88, 548, cx - 128, 838, 7, (190, 60, 70), 0.9)
    line(cx + 88, 548, cx + 128, 838, 7, (190, 60, 70), 0.9)
    rect(cx - 92, 536, cx + 92, 556, (232, 62, 72))       # waistband top
    # short neck straps that stop below his chin, clear of the grin
    line(cx - 66, 548, cx - 46, 516, 12, (232, 62, 72))
    line(cx + 66, 548, cx + 46, 516, 12, (232, 62, 72))
    # pocket with a spare cone poking out
    polygon([(cx - 52, 730), (cx + 52, 730), (cx + 44, 812), (cx - 44, 812)],
            (255, 240, 220))
    polyline([(cx - 52, 730), (cx + 52, 730), (cx + 44, 812), (cx - 44, 812),
              (cx - 52, 730)], 6, (190, 60, 70), 0.85)
    polygon([(cx + 18, 742), (cx + 46, 742), (cx + 32, 700)], (222, 160, 92))
    ball(cx + 32, 696, 16, (255, 150, 180))
    # coal buttons peeking above the apron
    circle(cx, 575, 10, (40, 42, 58))

    # ---------- face: brave grin, drooping carrot ----------
    # eyes, squeezed cheerfully shut-ish but open and shiny
    for ex in (cx - 40, cx + 42):
        ellipse(ex, 438, 13, 17, (35, 38, 55))
        circle(ex - 4, 431, 5, (255, 255, 255))
    arc(cx - 40, 414, 20, math.pi * 1.15, math.pi * 1.85, 7, (90, 120, 150))
    arc(cx + 42, 414, 20, math.pi * 1.15, math.pi * 1.85, 7, (90, 120, 150))
    # rosy, overheated cheeks
    ellipse(cx - 66, 486, 24, 15, (255, 130, 130), 0.75)
    ellipse(cx + 70, 486, 24, 15, (255, 130, 130), 0.75)
    # carrot nose, wilting downward in the heat
    polygon([(cx - 6, 452), (cx + 16, 460), (cx + 58, 512), (cx + 34, 522),
             (cx + 2, 478)], (245, 124, 32))
    line(cx + 14, 474, cx + 34, 482, 6, (205, 88, 20), 0.8)
    line(cx + 28, 494, cx + 44, 500, 6, (205, 88, 20), 0.8)
    droplet(cx + 52, 534, 13)  # drip off the carrot tip
    # big brave grin (open smile with tongue)
    arc(cx - 6, 492, 46, math.pi * 0.08, math.pi * 0.92, 11, (60, 40, 50))
    ellipse(cx - 6, 522, 30, 17, (120, 45, 60))
    ellipse(cx - 6, 530, 20, 10, (245, 120, 140))
    arc(cx - 6, 492, 46, math.pi * 0.08, math.pi * 0.92, 7, (60, 40, 50))

    # paper seller hat, slightly askew
    polygon([(cx - 78, 392), (cx + 66, 366), (cx + 44, 292), (cx - 40, 306)],
            lambda x, y: (255, 252, 244))
    polygon([(cx - 60, 356), (cx + 54, 332), (cx + 48, 306), (cx - 46, 330)],
            (232, 62, 72), 0.95)
    line(cx - 80, 394, cx + 68, 368, 13, (232, 62, 72))
    droplet(cx - 84, 420, 14)   # sweat flying off the hat brim
    droplet(cx + 96, 402, 16)
    droplet(cx - 112, 470, 15)
    droplet(cx + 118, 486, 13)
    droplet(cx - 88, 548, 12)

    # ---------- the triple-scoop cone he is so proud of ----------
    kx, ky = cx + 216, 448  # cone tip held in his twig fingers, clear of the sun
    polygon([(kx - 44, ky - 96), (kx + 44, ky - 96), (kx, ky)],
            lambda x, y: mix((238, 182, 105), (198, 132, 66),
                             (y - (ky - 96)) / 96.0))
    for i in range(-2, 3):  # waffle cross-hatch
        line(kx + i * 18 - 26, ky - 94, kx + i * 7, ky - 8, 5,
             (170, 108, 52), 0.75)
        line(kx + i * 18 + 26, ky - 94, kx + i * 7, ky - 8, 5,
             (170, 108, 52), 0.75)
    ball(kx, ky - 118, 52, (150, 95, 60), outline=(110, 66, 40))    # choc
    ball(kx - 6, ky - 182, 47, (168, 232, 196), outline=(105, 185, 145))  # mint
    ball(kx + 2, ky - 240, 42, (255, 150, 182), outline=(220, 105, 145))  # berry
    circle(kx + 2, ky - 292, 15, (214, 40, 60))                      # cherry
    arc(kx + 14, ky - 312, 16, math.pi * 0.9, math.pi * 1.9, 5, (90, 60, 40))
    ellipse(kx - 12, ky - 298, 6, 4, (255, 255, 255), 0.85)
    # long melt drips off every scoop
    for dx, top, ln, c in [(-40, ky - 210, 78, (255, 150, 182)),
                           (38, ky - 196, 58, (168, 232, 196)),
                           (-46, ky - 128, 66, (150, 95, 60)),
                           (44, ky - 118, 92, (255, 170, 195))]:
        pts = [(kx + dx + 4 * math.sin(t / 16.0), top + t)
               for t in range(0, ln, 8)]
        polyline(pts, 14, c, 0.95)
        droplet(kx + dx, top + ln + 14, 14, color=c)

    # ---------- seagull, watching with professional concern ----------
    gx, gy = 884, 812
    ellipse(gx, gy + 66, 62, 13, (190, 150, 95), 0.4)
    line(gx - 12, gy + 34, gx - 14, gy + 64, 7, (245, 150, 50))
    line(gx + 16, gy + 34, gx + 18, gy + 64, 7, (245, 150, 50))
    ellipse(gx, gy, 66, 42, lambda x, y, dx, dy:
            mix((205, 218, 232), (255, 255, 255), 0.5 - 0.5 * dy))
    ellipse(gx + 6, gy - 2, 44, 26, (178, 196, 216))          # wing
    polygon([(gx + 52, gy - 8), (gx + 96, gy + 14), (gx + 48, gy + 22)],
            (150, 170, 196))                                   # tail
    ball(gx - 56, gy - 38, 30, (255, 255, 255), outline=(170, 190, 212))
    polygon([(gx - 82, gy - 40), (gx - 122, gy - 28), (gx - 80, gy - 22)],
            (245, 150, 50))                                    # beak
    circle(gx - 64, gy - 46, 6, (35, 38, 55))
    circle(gx - 66, gy - 48, 2, (255, 255, 255))
    droplet(gx - 30, gy - 78, 11)  # even the gull is sweating for him

    # sparkles on the water and around the hero
    for px, py, s in [(140, 470, 16), (760, 470, 14), (950, 620, 15),
                      (430, 300, 13), (330, 700, 12)]:
        sparkle(px, py, s)


def chunk(kind, data):
    return (struct.pack(">I", len(data)) + kind + data
            + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))


def main():
    draw()
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw.extend(buf[y * stride:(y + 1) * stride])
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(png)
    os.chmod(path, 0o644)
    print("wrote", path, len(png), "bytes")


if __name__ == "__main__":
    main()
