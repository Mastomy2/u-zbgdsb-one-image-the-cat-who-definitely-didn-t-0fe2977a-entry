#!/usr/bin/env python3
"""One image: an innocent cat beside a sofa it definitely never touched.

Pure standard library (math/os/random/struct/zlib): a tiny RGBA rasterizer
renders at 2x and box-downscales to 1024x1024, then writes the PNG by hand.
No text, no panels: the joke is the cat's face versus the cat-shaped dent,
claw tears, stuffing and fur all over the sofa.
"""
import math
import os
import random
import struct
import zlib

SS = 2
W = H = 1024
SW, SH = W * SS, H * SS
OUT = os.environ.get("ENTRY_OUT", "/output/entry.png")

INK = (74, 44, 34)
WALL_TOP = (250, 231, 199)
WALL_BOT = (243, 205, 160)
FLOOR = (176, 116, 72)
FLOOR_D = (150, 94, 56)
RUG = (196, 84, 72)
RUG_D = (168, 64, 56)
SOFA = (35, 116, 116)
SOFA_D = (24, 88, 92)
SOFA_L = (58, 143, 140)
CUSHION = (238, 166, 66)
CAT = (240, 140, 52)
CAT_D = (203, 102, 34)
CAT_L = (252, 176, 92)
CREAM = (255, 238, 214)
PINK = (244, 150, 150)
WHITE = (255, 252, 246)

FB = bytearray(SW * SH * 4)


def blend(px, py, c):
    """Alpha-blend color c (rgb or rgba) at supersampled pixel px,py."""
    if px < 0 or py < 0 or px >= SW or py >= SH:
        return
    i = (py * SW + px) * 4
    a = c[3] if len(c) > 3 else 255
    if a >= 255:
        FB[i], FB[i + 1], FB[i + 2], FB[i + 3] = c[0], c[1], c[2], 255
    elif a > 0:
        ia = 255 - a
        FB[i] = (c[0] * a + FB[i] * ia) // 255
        FB[i + 1] = (c[1] * a + FB[i + 1] * ia) // 255
        FB[i + 2] = (c[2] * a + FB[i + 2] * ia) // 255
        FB[i + 3] = 255


def S(v):
    return v * SS


def rect(x0, y0, x1, y1, fill):
    for py in range(max(0, int(S(y0))), min(SH, int(S(y1)))):
        for px in range(max(0, int(S(x0))), min(SW, int(S(x1)))):
            blend(px, py, fill)


def ellipse(b, fill=None, outline=None, width=1):
    x0, y0, x1, y1 = (S(v) for v in b)
    cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    if rx <= 0 or ry <= 0:
        return
    w = S(width)
    irx, iry = max(rx - w, 0), max(ry - w, 0)
    for py in range(max(0, int(y0)), min(SH, int(y1) + 1)):
        dy = (py + 0.5 - cy) / ry
        if abs(dy) >= 1:
            continue
        dx = rx * math.sqrt(1 - dy * dy)
        lo, hi = int(cx - dx), int(cx + dx)
        if fill is not None:
            lo_c, hi_c = max(0, lo), min(SW - 1, hi)
            if len(fill) == 3 or fill[3] >= 255:
                i = (py * SW + lo_c) * 4
                FB[i:i + (hi_c - lo_c + 1) * 4] = \
                    bytes(fill[:3] + (255,)) * (hi_c - lo_c + 1)
            else:
                for px in range(lo_c, hi_c + 1):
                    blend(px, py, fill)
        if outline is not None:
            idy = (py + 0.5 - cy) / iry if iry else 9
            idx = irx * math.sqrt(1 - idy * idy) if abs(idy) < 1 else 0
            for px in range(max(0, lo), min(SW, hi + 1)):
                if abs(px + 0.5 - cx) >= idx:
                    blend(px, py, outline)


def rrect(b, r, fill=None, outline=None, width=1):
    x0, y0, x1, y1 = (S(v) for v in b)
    rr = min(S(r), (x1 - x0) / 2, (y1 - y0) / 2)
    w = S(width)

    def span(py, inset):
        """Horizontal span of the rounded rect (shrunk by inset) on row py."""
        yc = py + 0.5
        if yc < y0 + inset or yc > y1 - inset:
            return None
        r = rr - inset
        if r <= 0:
            return int(x0 + inset), int(x1 - inset)
        cy = min(max(yc, y0 + rr), y1 - rr)
        dy = yc - cy
        if abs(dy) >= r:
            return None
        dx = math.sqrt(r * r - dy * dy)
        return int(x0 + rr - dx), int(x1 - rr + dx)

    for py in range(max(0, int(y0)), min(SH, int(y1) + 1)):
        sp = span(py, 0)
        if sp is None:
            continue
        lo, hi = max(0, sp[0]), min(SW - 1, sp[1])
        if fill is not None:
            if len(fill) == 3 or fill[3] >= 255:
                i = (py * SW + lo) * 4
                FB[i:i + (hi - lo + 1) * 4] = \
                    bytes(fill[:3] + (255,)) * (hi - lo + 1)
            else:
                for px in range(lo, hi + 1):
                    blend(px, py, fill)
        if outline is not None:
            inner = span(py, w)
            if inner is None:
                ranges = [(lo, hi)]
            else:
                ranges = [(lo, inner[0] - 1), (inner[1] + 1, hi)]
            for a, b in ranges:
                a, b = max(0, a), min(SW - 1, b)
                if a <= b:
                    i = (py * SW + a) * 4
                    FB[i:i + (b - a + 1) * 4] = \
                        bytes(outline[:3] + (255,)) * (b - a + 1)


def polygon(pts, fill=None, outline=None, width=1):
    p = [(S(x), S(y)) for x, y in pts]
    if fill is not None:
        ys = [q[1] for q in p]
        for py in range(max(0, int(min(ys))), min(SH, int(max(ys)) + 1)):
            yc = py + 0.5
            nodes = []
            for i in range(len(p)):
                ax, ay = p[i]
                bx, by = p[(i + 1) % len(p)]
                if (ay <= yc < by) or (by <= yc < ay):
                    nodes.append(ax + (yc - ay) * (bx - ax) / (by - ay))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                for px in range(max(0, int(nodes[i])), min(SW, int(nodes[i + 1]) + 1)):
                    blend(px, py, fill)
    if outline is not None:
        for i in range(len(pts)):
            line([pts[i], pts[(i + 1) % len(pts)]], outline, width)


def stamp(cx, cy, r, fill):
    for py in range(max(0, int(cy - r)), min(SH, int(cy + r) + 1)):
        dy = py + 0.5 - cy
        if abs(dy) >= r:
            continue
        dx = math.sqrt(r * r - dy * dy)
        for px in range(max(0, int(cx - dx)), min(SW, int(cx + dx) + 1)):
            blend(px, py, fill)


def line(pts, fill, width):
    r = S(width) / 2
    for i in range(len(pts) - 1):
        ax, ay = S(pts[i][0]), S(pts[i][1])
        bx, by = S(pts[i + 1][0]), S(pts[i + 1][1])
        steps = max(1, int(math.hypot(bx - ax, by - ay) / max(1.0, r * 0.5)))
        for s in range(steps + 1):
            t = s / steps
            stamp(ax + (bx - ax) * t, ay + (by - ay) * t, r, fill)


def arc(b, a0, a1, fill, width):
    x0, y0, x1, y1 = (S(v) for v in b)
    cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    if a1 < a0:
        a1 += 360
    steps = max(8, int((a1 - a0) * max(rx, ry) / 180))
    pts = []
    for s in range(steps + 1):
        t = math.radians(a0 + (a1 - a0) * s / steps)
        pts.append(((cx + rx * math.cos(t)) / SS, (cy + ry * math.sin(t)) / SS))
    line(pts, fill, width)


def rot(pts, cx, cy, deg):
    t = math.radians(deg)
    return [(cx + (x - cx) * math.cos(t) - (y - cy) * math.sin(t),
             cy + (x - cx) * math.sin(t) + (y - cy) * math.cos(t))
            for x, y in pts]


def canvas():
    for py in range(SH):
        y = py / SS
        if y < 700:
            t = y / 700
            c = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                      for i in range(3))
        else:
            c = FLOOR
        row = bytes(c + (255,)) * SW
        FB[py * SW * 4:(py + 1) * SW * 4] = row


def room():
    for y in range(724, 1024, 52):
        line([(0, y), (1024, y + 10)], FLOOR_D, 3)
    for x in range(60, 1024, 170):
        line([(x, 706), (x - 46, 1024)], FLOOR_D, 3)
    rect(0, 688, 1024, 708, (232, 196, 152))
    ellipse((70, 796, 972, 1006), fill=RUG)
    ellipse((112, 820, 930, 982), fill=RUG_D)
    ellipse((150, 842, 892, 962), fill=RUG)
    # crooked picture (no text): tiny landscape knocked askew, drawn rotated
    cx, cy, deg = 751, 174, -7

    def rp(pts):
        return rot([(636 + x, 84 + y) for x, y in pts], cx, cy, deg)

    polygon(rp([(0, 0), (230, 0), (230, 180), (0, 180)]), fill=(120, 76, 46))
    polygon(rp([(16, 16), (214, 16), (214, 164), (16, 164)]), fill=(168, 216, 228))
    ex, ey = rp([(173, 53)])[0]
    ellipse((ex - 23, ey - 23, ex + 23, ey + 23), fill=(252, 205, 84))
    polygon(rp([(16, 164), (96, 76), (160, 164)]), fill=(92, 150, 96))
    polygon(rp([(96, 164), (166, 94), (214, 164)]), fill=(70, 128, 82))


def sofa():
    ellipse((372, 806, 986, 884), fill=(120, 66, 44, 120))
    rrect((408, 322, 962, 648), 56, fill=SOFA, outline=INK, width=6)
    rrect((436, 348, 672, 612), 42, fill=SOFA_L)
    rrect((684, 348, 934, 612), 42, fill=SOFA_L)
    for cx in (554, 809):
        for cy in (440, 530):
            ellipse((cx - 9, cy - 9, cx + 9, cy + 9), fill=SOFA_D)
    rrect((424, 596, 676, 764), 40, fill=SOFA_L, outline=INK, width=5)
    rrect((684, 596, 944, 764), 40, fill=SOFA_L, outline=INK, width=5)
    rrect((404, 736, 962, 832), 30, fill=SOFA_D, outline=INK, width=5)
    for x in (448, 900):
        polygon([(x, 828), (x + 34, 828), (x + 26, 878), (x + 6, 878)],
                fill=(104, 64, 40), outline=INK, width=3)
    rrect((368, 486, 492, 800), 52, fill=SOFA, outline=INK, width=6)
    rrect((884, 486, 992, 800), 52, fill=SOFA, outline=INK, width=6)
    ellipse((368, 462, 492, 548), fill=SOFA_L, outline=INK, width=5)
    ellipse((884, 462, 992, 548), fill=SOFA_L, outline=INK, width=5)


def cat_dent():
    """The giveaway: a cat-shaped dent pressed into the right seat cushion."""
    dark = (14, 62, 66, 200)
    ellipse((698, 614, 926, 744), fill=dark)
    ellipse((708, 584, 820, 700), fill=dark)
    polygon([(720, 606), (724, 552), (762, 594)], fill=dark)
    polygon([(772, 594), (802, 556), (806, 610)], fill=dark)
    arc((736, 632, 950, 758), 300, 130, dark, 28)
    arc((702, 618, 922, 740), 195, 320, (150, 220, 210, 130), 6)


def claw_tears():
    for i in range(4):
        x = 398 + i * 24
        pts = [(x, 560), (x + 12, 616), (x + 2, 668), (x + 14, 724)]
        line(pts, (250, 246, 232), 11)
        line(pts, (214, 196, 168), 4)
    rng = random.Random(7)
    for cx, cy, r in [(424, 612, 30), (452, 676, 24), (406, 712, 20),
                      (662, 646, 24), (640, 676, 16)]:
        for _ in range(7):
            ox, oy = rng.uniform(-r, r), rng.uniform(-r * 0.6, r * 0.6)
            rr = rng.uniform(10, 20)
            ellipse((cx + ox - rr, cy + oy - rr * 0.8,
                     cx + ox + rr, cy + oy + rr * 0.8),
                    fill=WHITE, outline=(216, 200, 178), width=2)


def fur():
    spots = [(520, 440), (610, 550), (760, 430), (880, 540), (560, 670),
             (470, 780), (640, 870), (520, 930), (930, 700), (452, 392)]
    for cx, cy in spots:
        for k in (-1, 0, 1):
            x0, y0 = cx + 7 * k, cy
            line([(x0, y0), (x0 + 9 * k, y0 - 13)], CAT_L if k else CAT, 4)


def toppled_cushion():
    """A mustard cushion face-down on the rug, paw print in the middle."""
    cx, cy, deg = 768, 876, 14

    def rp(pts):
        return rot([(618 + x, 756 + y) for x, y in pts], cx, cy, deg)

    def rounded_pts(x0, y0, x1, y1, r):
        pts = []
        for ccx, ccy, a0 in [(x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                             (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)]:
            for s in range(7):
                t = math.radians(a0 + 90 * s / 6)
                pts.append((ccx + r * math.cos(t), ccy + r * math.sin(t)))
        return rp(pts)

    polygon(rounded_pts(14, 14, 286, 226, 48), fill=CUSHION, outline=INK, width=6)
    polygon(rounded_pts(44, 44, 256, 196, 36), outline=(196, 124, 40), width=5)
    paw = (176, 104, 34, 220)
    ex, ey = rp([(152, 142)])[0]
    ellipse((ex - 34, ey - 30, ex + 34, ey + 30), fill=paw)
    for x, y in [(119, 104), (155, 86), (193, 88), (219, 112)]:
        ex, ey = rp([(x, y)])[0]
        ellipse((ex - 15, ey - 20, ex + 15, ey + 20), fill=paw)
    line(rp([(56, 170), (96, 196), (84, 214)]), (250, 246, 232), 10)


def cat():
    ellipse((86, 842, 396, 916), fill=(120, 66, 44, 110))
    arc((84, 700, 402, 904), 10, 170, INK, 50)
    arc((84, 700, 402, 904), 10, 170, CAT, 40)
    ellipse((104, 668, 384, 896), fill=CAT, outline=INK, width=6)
    ellipse((138, 520, 352, 880), fill=CAT, outline=INK, width=6)
    ellipse((182, 560, 312, 838), fill=CREAM)
    for y in (600, 656, 712):
        arc((140, y - 44, 238, y + 44), 100, 210, CAT_D, 11)
        arc((254, y - 44, 352, y + 44), -30, 80, CAT_D, 11)
    rrect((196, 690, 242, 872), 22, fill=CAT, outline=INK, width=5)
    rrect((248, 690, 294, 872), 22, fill=CAT, outline=INK, width=5)
    ellipse((188, 848, 248, 892), fill=CAT_L, outline=INK, width=5)
    ellipse((242, 848, 302, 892), fill=CAT_L, outline=INK, width=5)
    for x in (208, 224, 262, 278):
        line([(x, 862), (x, 882)], CAT_D, 4)
    polygon([(140, 372), (128, 238), (226, 316)], fill=CAT, outline=INK, width=5)
    polygon([(350, 372), (362, 238), (264, 316)], fill=CAT, outline=INK, width=5)
    polygon([(156, 346), (150, 272), (204, 318)], fill=PINK)
    polygon([(334, 346), (340, 272), (286, 318)], fill=PINK)
    ellipse((116, 300, 374, 566), fill=CAT, outline=INK, width=6)
    for x in (212, 245, 278):
        line([(x, 318), (x + (x - 245) // 4, 362)], CAT_D, 11)
    ellipse((156, 440, 334, 556), fill=CREAM)
    ellipse((138, 452, 196, 500), fill=(248, 170, 140, 160))
    ellipse((294, 452, 352, 500), fill=(248, 170, 140, 160))
    for cx in (196, 294):
        ellipse((cx - 40, 392, cx + 40, 478), fill=WHITE, outline=INK, width=5)
        ellipse((cx - 30, 398, cx + 18, 456), fill=(96, 168, 92))
        ellipse((cx - 20, 406, cx + 6, 448), fill=(38, 30, 28))
        ellipse((cx - 16, 410, cx - 2, 428), fill=WHITE)
        ellipse((cx + 2, 436, cx + 12, 448), fill=WHITE)
    arc((152, 352, 240, 404), 200, 330, CAT_D, 9)
    arc((250, 352, 338, 404), 210, 340, CAT_D, 9)
    polygon([(232, 478), (258, 478), (245, 494)], fill=(232, 110, 120),
            outline=INK, width=3)
    ellipse((232, 502, 258, 530), fill=(146, 74, 66), outline=INK, width=4)
    ellipse((238, 514, 252, 528), fill=PINK)
    for dy, tilt in [(-8, -14), (6, 0), (20, 14)]:
        line([(176, 486 + dy), (84, 478 + dy + tilt)], (120, 84, 64), 4)
        line([(314, 486 + dy), (406, 478 + dy + tilt)], (120, 84, 64), 4)
    arc((168, 196, 322, 248), 0, 360, (252, 205, 84), 13)
    arc((168, 196, 322, 248), 0, 360, (214, 164, 52), 4)
    for cx, cy, r in [(292, 856, 17), (308, 842, 12), (276, 842, 11),
                      (330, 306, 15), (346, 292, 11), (316, 292, 10)]:
        ellipse((cx - r, cy - r * 0.8, cx + r, cy + r * 0.8),
                fill=WHITE, outline=(216, 200, 178), width=2)


def paw_prints():
    for cx, cy, s in [(560, 838, 1.0), (492, 878, 0.92), (428, 846, 0.85)]:
        ellipse((cx - 17 * s, cy - 8 * s, cx + 17 * s, cy + 20 * s),
                fill=(214, 110, 44, 200))
        for dx, dy in [(-22, -16), (-8, -24), (8, -24), (22, -14)]:
            ellipse((cx + dx * s - 7 * s, cy + dy * s - 9 * s,
                     cx + dx * s + 7 * s, cy + dy * s + 9 * s),
                    fill=(214, 110, 44, 200))


def write_png(path):
    """Box-downscale the 2x framebuffer to RGB and write a PNG by hand."""
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        r0 = (2 * y) * SW * 4
        r1 = (2 * y + 1) * SW * 4
        for x in range(W):
            i0 = r0 + 8 * x
            i1 = r1 + 8 * x
            for ch in range(3):
                raw.append((FB[i0 + ch] + FB[i0 + 4 + ch]
                            + FB[i1 + ch] + FB[i1 + 4 + ch] + 2) // 4)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    canvas()
    room()
    sofa()
    cat_dent()
    claw_tears()
    fur()
    toppled_cushion()
    paw_prints()
    cat()
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    size = write_png(OUT)
    print(OUT, (W, H), size)


if __name__ == "__main__":
    main()
