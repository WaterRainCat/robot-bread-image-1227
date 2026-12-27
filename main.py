#!/usr/bin/env python3
"""A tiny flour-dusted kitchen robot proudly presenting a lopsided sourdough.

Pure standard library. Drawn procedurally at 2x and box-downsampled to a
1024x1024 PNG written to $MAKEFUN_OUTPUT_DIR/entry.png (default /output).
"""
import math
import os
import struct
import zlib

S = 2                      # supersampling factor
W = H = 1024
CW = W * S
buf = bytearray(CW * CW * 3)


def C(hexstr):
    h = hexstr.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


INK = C('#4a2c22')         # warm cartoon outline
CREAM = C('#fff6e8')
FLOUR = C('#ffffff')


def px(x, y, col, a=1.0):
    if 0 <= x < CW and 0 <= y < CW:
        i = (y * CW + x) * 3
        if a >= 1.0:
            buf[i:i + 3] = bytes(col)
        else:
            buf[i] = int(buf[i] * (1 - a) + col[0] * a)
            buf[i + 1] = int(buf[i + 1] * (1 - a) + col[1] * a)
            buf[i + 2] = int(buf[i + 2] * (1 - a) + col[2] * a)


def ellipse(cx, cy, rx, ry, col, a=1.0, rot=0.0):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    R = max(rx, ry) + 2
    ca, sa = math.cos(rot), math.sin(rot)
    for y in range(int(cy - R), int(cy + R) + 1):
        for x in range(int(cx - R), int(cx + R) + 1):
            dx, dy = x - cx, y - cy
            u = (dx * ca + dy * sa) / rx
            v = (-dx * sa + dy * ca) / ry
            if u * u + v * v <= 1.0:
                px(x, y, col, a)


def ring(cx, cy, rx, ry, width, col, a=1.0, rot=0.0):
    ellipse(cx, cy, rx, ry, col, a, rot)
    # punch-out is not possible with alpha; caller draws inner shape after


def rrect(x0, y0, x1, y1, r, col, a=1.0):
    x0, y0, x1, y1, r = x0 * S, y0 * S, x1 * S, y1 * S, r * S
    for y in range(int(y0), int(y1) + 1):
        for x in range(int(x0), int(x1) + 1):
            qx = max(x0 + r - x, 0, x - (x1 - r))
            qy = max(y0 + r - y, 0, y - (y1 - r))
            if qx * qx + qy * qy <= r * r:
                px(x, y, col, a)


def capsule(x0, y0, x1, y1, w, col, a=1.0):
    x0, y0, x1, y1, w = x0 * S, y0 * S, x1 * S, y1 * S, w * S / 2
    lo_x, hi_x = int(min(x0, x1) - w - 1), int(max(x0, x1) + w + 1)
    lo_y, hi_y = int(min(y0, y1) - w - 1), int(max(y0, y1) + w + 1)
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy or 1.0
    for y in range(lo_y, hi_y + 1):
        for x in range(lo_x, hi_x + 1):
            t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / L2))
            ex, ey = x - (x0 + t * dx), y - (y0 + t * dy)
            if ex * ex + ey * ey <= w * w:
                px(x, y, col, a)


def poly(pts, col, a=1.0):
    P = [(x * S, y * S) for x, y in pts]
    ys = [p[1] for p in P]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(len(P)):
            x0, y0 = P[i]
            x1, y1 = P[(i + 1) % len(P)]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(int(nodes[i]), int(nodes[i + 1]) + 1):
                px(x, y, col, a)


def smooth(pts, closed=True, n=10):
    """Catmull-Rom through pts."""
    P = list(pts)
    if closed:
        P = [P[-1]] + P + [P[0], P[1]]
    else:
        P = [P[0]] + P + [P[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for j in range(n):
            t = j / n
            t2, t3 = t * t, t * t * t
            out.append(tuple(
                0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t
                       + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                       + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3)
                for k in (0, 1)))
    if closed:
        out.append(out[0])
    else:
        out.append(P[-2])
    return out


def stroke(pts, w, col, a=1.0, closed=False):
    P = list(pts) + ([pts[0]] if closed else [])
    for i in range(len(P) - 1):
        capsule(P[i][0], P[i][1], P[i + 1][0], P[i + 1][1], w, col, a)


def blob(pts, col, outline=9, a=1.0):
    P = smooth(pts)
    poly(P, col, a)
    if outline:
        stroke(P, outline, INK, closed=True)


def sparkle(cx, cy, r, col):
    pts = []
    for i in range(8):
        ang = i * math.pi / 4
        rad = r if i % 2 == 0 else r * 0.32
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    poly(pts, col)


def heart(cx, cy, r, col, a=1.0):
    ellipse(cx - r * 0.45, cy - r * 0.25, r * 0.55, r * 0.55, col, a)
    ellipse(cx + r * 0.45, cy - r * 0.25, r * 0.55, r * 0.55, col, a)
    poly([(cx - r * 0.95, cy), (cx + r * 0.95, cy), (cx, cy + r * 1.15)], col, a)


# ---------------------------------------------------------------- scene
def background():
    top, bot = C('#f9e7c8'), C('#f2c894')
    for y in range(CW):
        t = y / CW
        col = tuple(int(top[i] * (1 - t) + bot[i] * t) for i in range(3))
        row = bytes(col) * CW
        buf[y * CW * 3:(y + 1) * CW * 3] = row
    # faint kitchen tiles
    tile = C('#eecfa3')
    for gx in range(0, 1025, 128):
        capsule(gx, 0, gx, 800, 3, tile, 0.55)
    for gy in range(0, 801, 128):
        capsule(0, gy, 1024, gy, 3, tile, 0.55)
    # warm halo behind the hero
    ellipse(540, 470, 400, 400, C('#fff3d9'), 0.75)
    ellipse(540, 470, 330, 330, C('#ffedcb'), 0.65)
    # floor + rug
    poly([(0, 806), (1024, 806), (1024, 1024), (0, 1024)], C('#d98d5f'))
    capsule(0, 806, 1024, 806, 7, C('#b96f45'))
    for gx in range(-200, 1200, 170):
        capsule(gx, 1024, gx + 130, 806, 4, C('#c97c50'), 0.7)
    ellipse(500, 930, 360, 72, C('#b8543f'))
    ellipse(500, 930, 322, 58, C('#cf6a4e'))
    ellipse(500, 930, 270, 44, C('#e08a63'))
    # little shelf with jars, top-left, kept quiet
    capsule(56, 196, 268, 196, 14, C('#a96a42'))
    capsule(56, 196, 268, 196, 6, C('#c08355'))
    for jx, jc, jh in ((92, '#e8a13c', 62), (152, '#7fb069', 78), (214, '#d96c4f', 54)):
        rrect(jx - 24, 196 - jh, jx + 24, 192, 10, INK)
        rrect(jx - 19, 196 - jh + 5, jx + 19, 187, 8, C(jc))
        rrect(jx - 26, 196 - jh - 12, jx + 26, 196 - jh + 4, 6, C('#8a5a36'))


def flour_sack():
    # tipped-over sack, bottom-left, flour spilling out
    ellipse(196, 916, 150, 34, C('#000000'), 0.13)
    blob([(96, 902), (84, 790), (128, 716), (206, 692), (268, 738),
          (282, 830), (258, 902)], C('#e5c491'))
    blob([(128, 730), (206, 706), (252, 744), (226, 782), (160, 786),
          (122, 762)], C('#cfa873'), outline=0)
    # folded-down sack mouth + stitching so it reads as a sack
    stroke(smooth([(112, 752), (196, 724), (272, 758)], closed=False),
           7, C('#b98d55'))
    for sx in range(128, 264, 24):
        capsule(sx, 762 - abs(sx - 196) // 6, sx + 10,
                758 - abs(sx - 196) // 6, 4, C('#a87c48'), a=0.8)
    ellipse(196, 826, 52, 40, CREAM)
    stroke(smooth([(196, 852), (196, 812)], closed=False), 6, C('#c98f3d'))
    for dy in (0, 14, 28):
        capsule(196, 846 - dy, 178, 830 - dy, 6, C('#c98f3d'))
        capsule(196, 846 - dy, 214, 830 - dy, 6, C('#c98f3d'))
    # spill: a low mound beside the sack, clear of the shoe
    ellipse(306, 922, 72, 20, FLOUR, 0.95)
    ellipse(282, 908, 42, 18, FLOUR, 0.95)
    ellipse(336, 912, 32, 13, FLOUR, 0.9)
    ellipse(302, 912, 38, 11, C('#f3e9d8'))


def robot_body():
    ellipse(470, 928, 210, 36, C('#000000'), 0.16)
    # legs: one planted, one kicked up in a proud tiptoe
    capsule(420, 838, 412, 900, 40, INK)
    capsule(420, 838, 412, 900, 28, C('#3d8b8b'))
    capsule(520, 838, 578, 872, 40, INK)
    capsule(520, 838, 578, 872, 28, C('#3d8b8b'))
    # shoes
    blob([(356, 918), (356, 890), (404, 878), (452, 890), (458, 918)],
         C('#e4572e'))
    blob([(560, 884), (588, 850), (632, 852), (644, 884), (606, 902),
          (570, 900)], C('#e4572e'))
    capsule(360, 914, 454, 914, 9, CREAM)
    # torso
    rrect(338, 648, 572, 862, 78, INK)
    rrect(348, 658, 562, 852, 70, C('#46a3a2'))
    ellipse(455, 690, 96, 40, C('#5fb8b2'), 0.8)
    # apron
    blob([(386, 690), (524, 690), (548, 848), (362, 848)], CREAM)
    capsule(386, 690, 524, 690, 8, C('#e8d9bd'))
    rrect(420, 772, 492, 828, 14, C('#e9d3ac'))
    rrect(426, 778, 486, 822, 11, C('#f3e6cb'))
    stroke([(426, 792), (486, 792)], 5, C('#c9a86f'))
    heart(456, 724, 17, C('#e4572e'))
    # neck + collar
    rrect(428, 628, 484, 664, 10, C('#2f6f6e'))
    blob([(392, 664), (456, 700), (520, 664), (500, 640), (412, 640)],
         C('#e4572e'))


def robot_arms():
    # both arms stretched high, presenting the loaf like a trophy
    for pts in ([(362, 706), (278, 536), (366, 362)],
                [(556, 700), (656, 552), (672, 398)]):
        stroke(smooth(pts, closed=False), 46, INK)
        stroke(smooth(pts, closed=False), 32, C('#46a3a2'))
        # elbow joint
        ellipse(pts[1][0], pts[1][1], 21, 21, C('#2f6f6e'))
        ellipse(pts[1][0], pts[1][1], 9, 9, C('#ffd166'))


def robot_head():
    # ears
    for ex in (296, 614):
        ellipse(ex, 548, 34, 44, INK)
        ellipse(ex, 548, 26, 36, C('#46a3a2'))
        ellipse(ex, 548, 12, 20, C('#ffd166'))
    # shell
    rrect(306, 424, 604, 672, 96, INK)
    rrect(316, 434, 594, 662, 88, C('#cdeae2'))
    ellipse(400, 470, 120, 34, FLOUR, 0.55)
    # face screen
    rrect(342, 462, 568, 640, 76, INK)
    rrect(350, 470, 560, 632, 70, C('#22333f'))
    ellipse(455, 500, 96, 26, C('#31485a'), 0.8)
    # raised earnest brows
    stroke(smooth([(372, 512), (402, 496), (434, 510)], closed=False),
           10, C('#ffe9b8'))
    stroke(smooth([(478, 506), (508, 490), (538, 504)], closed=False),
           10, C('#ffe9b8'))
    # big eyes gazing up at the bread
    for ex, ey in ((404, 548), (508, 542)):
        ellipse(ex, ey, 30, 38, FLOUR)
        ellipse(ex + 9, ey - 13, 15, 19, C('#22333f'))
        ellipse(ex + 14, ey - 20, 6, 7, FLOUR)
        ellipse(ex + 2, ey - 4, 3.5, 4, FLOUR)
    # open proud grin
    blob([(416, 592), (496, 592), (484, 630), (456, 640), (428, 630)],
         C('#7a2e22'), outline=0)
    ellipse(456, 626, 22, 11, C('#ef7d7d'))
    stroke(smooth([(414, 590), (456, 606), (498, 590)], closed=False),
           9, FLOUR)
    # blush
    ellipse(378, 596, 24, 13, C('#ff9d9d'), 0.75)
    ellipse(534, 590, 24, 13, C('#ff9d9d'), 0.75)
    # chef hat, flopped to one side and dusted white
    blob([(316, 452), (300, 366), (352, 306), (436, 300), (498, 344),
          (506, 424), (438, 458), (358, 464)], FLOUR)
    blob([(354, 324), (436, 312), (486, 352), (424, 378), (360, 368)],
         C('#f1e7d3'), outline=0)
    for hx, hy, hr in ((336, 352, 44), (402, 330, 50), (468, 356, 40)):
        ellipse(hx, hy, hr, hr * 0.82, FLOUR)
    # pleats so the white mass reads as cloth, not a cloud
    stroke(smooth([(344, 392), (340, 344), (358, 312)], closed=False),
           6, C('#e3d2ae'))
    stroke(smooth([(398, 384), (400, 332), (420, 306)], closed=False),
           6, C('#e3d2ae'))
    stroke(smooth([(452, 380), (454, 338), (472, 316)], closed=False),
           6, C('#e3d2ae'))
    blob([(320, 442), (512, 426), (514, 466), (328, 482)], C('#f7ecd8'))
    capsule(336, 460, 498, 444, 6, C('#e3d2ae'))
    # little heart light on the ear dial
    heart(614, 548, 10, C('#e4572e'))


def loaf():
    # hilariously lopsided: a proud balloon dome on the left,
    # a long sad droop sagging away to the right
    pts = [(408, 318), (380, 222), (446, 132), (566, 90), (676, 102),
           (764, 168), (842, 278), (850, 396), (776, 448), (688, 398),
           (586, 352), (468, 344)]
    P = smooth(pts)
    poly(P, C('#d98a3d'))
    # baked shading: darker belly, golden top light
    blob([(430, 322), (560, 344), (710, 356), (820, 330), (780, 286),
          (600, 306), (470, 292)], C('#b96a28'), outline=0, a=0.55)
    blob([(448, 150), (560, 104), (668, 116), (620, 168), (500, 186),
          (448, 186)], C('#f2b25c'), outline=0, a=0.8)
    ellipse(520, 150, 92, 34, C('#ffd08a'), 0.75, rot=-0.18)
    stroke(P, 10, INK, closed=True)
    # the proud "ear" where the crust split open along the dome
    blob([(478, 146), (566, 116), (648, 128), (596, 154), (516, 162)],
         C('#f7d9a0'), outline=0)
    # a stray dough bubble knobbing out of the left side
    ellipse(392, 262, 34, 42, C('#e09a48'))
    stroke(smooth([(398, 230), (376, 262), (398, 296)], closed=False),
           6, C('#a85a20'), a=0.7)
    # scoring slashes marching down the droop, getting sadder
    for (sx, sy, ln, ang) in ((486, 224, 52, 0.5), (592, 208, 50, 0.55),
                               (692, 232, 44, 0.75), (786, 318, 36, 1.05)):
        dx, dy = math.cos(ang) * ln / 2, math.sin(ang) * ln / 2
        # thin dark incision, pale crumb opening just above it
        capsule(sx - dx, sy - dy + 3, sx + dx, sy + dy + 3, 13,
                C('#a85a20'), a=0.85)
        capsule(sx - dx, sy - dy - 2, sx + dx, sy + dy - 2, 9,
                C('#f7d9a0'))
    # wrinkle folds where the droop bends over
    for fx in (724, 762):
        stroke(smooth([(fx, 268), (fx + 14, 330), (fx + 4, 392)],
                      closed=False), 7, C('#a85a20'), a=0.65)
    # flour dusting on the crust
    for fx, fy, fr in ((452, 262, 24), (640, 150, 19), (742, 300, 16),
                       (540, 286, 20)):
        ellipse(fx, fy, fr, fr * 0.5, FLOUR, 0.35)
    # summit flag planted on the dome: it conquered bread
    capsule(572, 96, 556, 26, 7, C('#8a5a36'))
    blob([(556, 26), (622, 40), (606, 58), (626, 72), (554, 66)],
         C('#e4572e'), outline=6)
    heart(584, 48, 9, CREAM)


def hands():
    # mitten hands pressed up into the underside so the loaf visibly
    # rests on them; short thick fingers, not fork tines
    for hx, hy in ((380, 352), (672, 390)):
        ellipse(hx, hy, 42, 34, INK)
        ellipse(hx, hy, 35, 27, C('#cdeae2'))
        # fingers in front, curled up over the crust edge
        for fi, fx in enumerate((-23, 0, 23)):
            capsule(hx + fx, hy - 14, hx + fx * 1.1, hy - 40, 24, INK)
            capsule(hx + fx, hy - 14, hx + fx * 1.1, hy - 40, 16,
                    C('#cdeae2'))
        ellipse(hx - 10, hy + 10, 14, 8, FLOUR, 0.5)


def flour_everywhere():
    # splotches all over the robot: hat, shell, arms, apron
    spots = [(368, 356, 24), (486, 398, 18), (318, 606, 15),
             (600, 614, 12), (372, 742, 20), (516, 806, 17),
             (440, 822, 14), (300, 540, 14), (650, 548, 14), (404, 646, 12)]
    for fx, fy, fr in spots:
        ellipse(fx, fy, fr, fr * 0.58, FLOUR, 0.58)
        ellipse(fx + fr * 0.55, fy + 5, fr * 0.45, fr * 0.3, FLOUR, 0.5)
        ellipse(fx - fr * 0.5, fy + 7, fr * 0.35, fr * 0.24, FLOUR, 0.45)
    # a flour handprint on the apron
    ellipse(398, 806, 15, 17, FLOUR, 0.95)
    for fx, fy in ((380, 784), (392, 778), (405, 778), (416, 786)):
        capsule(398, 800, fx, fy, 9, FLOUR)
    # dust puffs hanging in the air
    for fx, fy, fr in ((252, 430, 30), (712, 470, 26), (800, 420, 20),
                       (196, 620, 24), (856, 560, 22), (640, 640, 18)):
        ellipse(fx, fy, fr, fr * 0.7, FLOUR, 0.55)
        ellipse(fx + fr * 0.7, fy + 8, fr * 0.6, fr * 0.42, FLOUR, 0.5)
    # footprints trailing away from the sack
    for fx, fy, rot in ((392, 946, 0.3), (452, 966, -0.2), (660, 952, 0.5)):
        ellipse(fx, fy, 19, 9, FLOUR, 0.55, rot=rot)
        ellipse(fx + 16, fy - 8, 8, 6, FLOUR, 0.5, rot=rot)
    # rolling pin dropped on the floor
    capsule(742, 916, 918, 886, 34, INK)
    capsule(742, 916, 918, 886, 24, C('#e5c491'))
    capsule(716, 922, 748, 914, 16, C('#a96a42'))
    capsule(912, 888, 946, 880, 16, C('#a96a42'))
    ellipse(830, 898, 40, 12, FLOUR, 0.8, rot=-0.16)


def sparkles_and_steam():
    for sx, sy, sr in ((330, 150, 26), (896, 150, 30), (922, 330, 22),
                       (262, 282, 18), (760, 66, 20)):
        sparkle(sx, sy, sr, C('#ffb703'))
        sparkle(sx, sy, sr * 0.45, C('#ffe29a'))
    # steam curls rising off the droopy end, turning into hearts
    for sx, sy in ((812, 210), (868, 268)):
        pts = [(sx + 13 * math.sin(t / 22.0), sy - t) for t in range(0, 92, 8)]
        stroke(pts, 7, FLOUR, a=0.55)
    heart(838, 96, 17, C('#ff9d9d'), 0.9)
    heart(902, 210, 13, C('#ff9d9d'), 0.8)


def render():
    background()
    flour_sack()
    robot_body()
    robot_head()
    robot_arms()
    loaf()
    hands()
    flour_everywhere()
    sparkles_and_steam()


def write_png(path):
    # box downsample 2x -> 1024x1024
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        r0 = (2 * y) * CW * 3
        r1 = (2 * y + 1) * CW * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            for k in range(3):
                raw.append((buf[i0 + k] + buf[i0 + 3 + k]
                            + buf[i1 + k] + buf[i1 + 3 + k]) // 4)

    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(bytes(raw), 9))
           + chunk(b'IEND', b''))
    with open(path, 'wb') as f:
        f.write(png)


def main():
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    os.makedirs(out_dir, exist_ok=True)
    render()
    write_png(os.path.join(out_dir, 'entry.png'))


if __name__ == '__main__':
    main()
