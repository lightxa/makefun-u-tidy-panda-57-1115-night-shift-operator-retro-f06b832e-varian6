#!/usr/bin/env python3
"""The Night Owl Operator - retro-futuristic mission patch.

Pure stdlib, deterministic, no network. Draws one 1024x1024 PNG:
a bold geometric owl on night watch, its amber radar eyes wide open,
a small chest screen reading 03:00, gripping an orange power cable,
ringed by crisp NIGHT SHIFT / OPERATOR arc lettering.
Rendered at 2x and box-downsampled for clean edges.
Output: /output/entry.png, falling back to ./entry.png.
"""
import math
import os
import struct
import zlib

S = 2
W = H = 1024
IW, IH = W * S, H * S

NAVY = (9, 27, 58)
NAVY2 = (16, 44, 88)
CREAM = (244, 231, 199)
TEAL = (14, 138, 148)
TEAL_D = (8, 92, 104)
ORANGE = (240, 116, 36)
AMBER = (255, 184, 64)
INK = (6, 18, 40)

buf = bytearray(IW * IH * 3)


def put(x, y, c):
    if 0 <= x < IW and 0 <= y < IH:
        i = (y * IW + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = c


def fill_rect(x0, y0, x1, y1, c):
    x0, y0 = max(0, int(x0 * S)), max(0, int(y0 * S))
    x1, y1 = min(IW, int(x1 * S)), min(IH, int(y1 * S))
    row = bytes(c) * max(0, x1 - x0)
    for y in range(y0, y1):
        i = (y * IW + x0) * 3
        buf[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, c):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    for y in range(max(0, int(cy - ry)), min(IH, int(cy + ry) + 1)):
        t = (y - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        x0, x1 = max(0, int(cx - dx)), min(IW, int(cx + dx) + 1)
        row = bytes(c) * (x1 - x0)
        i = (y * IW + x0) * 3
        buf[i:i + len(row)] = row


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def ring(cx, cy, r_out, r_in, c):
    cx, cy = cx * S, cy * S
    ro, ri = r_out * S, r_in * S
    for y in range(max(0, int(cy - ro)), min(IH, int(cy + ro) + 1)):
        dy = y - cy
        if abs(dy) >= ro:
            continue
        dxo = math.sqrt(ro * ro - dy * dy)
        spans = [(cx - dxo, cx + dxo)]
        if abs(dy) < ri:
            dxi = math.sqrt(ri * ri - dy * dy)
            spans = [(cx - dxo, cx - dxi), (cx + dxi, cx + dxo)]
        for a, b in spans:
            x0, x1 = max(0, int(a)), min(IW, int(b) + 1)
            if x1 > x0:
                row = bytes(c) * (x1 - x0)
                i = (y * IW + x0) * 3
                buf[i:i + len(row)] = row


def polygon(pts, c):
    pts = [(x * S, y * S) for x, y in pts]
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(IH, int(max(ys)) + 1)):
        nodes = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for k in range(0, len(nodes) - 1, 2):
            x0 = max(0, int(nodes[k]))
            x1 = min(IW, int(nodes[k + 1]) + 1)
            if x1 > x0:
                row = bytes(c) * (x1 - x0)
                i = (y * IW + x0) * 3
                buf[i:i + len(row)] = row


def thick_line(x1, y1, x2, y2, w, c):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * S))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, c)


def rounded_rect(x0, y0, x1, y1, r, c):
    fill_rect(x0 + r, y0, x1 - r, y1, c)
    fill_rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, c)


# 5x7 block font, rows top to bottom, '#' is ink.
FONT = {
    'N': (".#..#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    'I': ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    'G': (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    'H': ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'T': ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    'S': (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    'F': ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    'O': (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'P': ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    'E': ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    'R': ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    'A': (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    '0': (".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."),
    '3': ("#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."),
    ':': (".....", "..#..", "..#..", ".....", "..#..", "..#..", "....."),
    ' ': (".....",) * 7,
}


def glyph(cx, cy, ch, unit, c, rot=0.0):
    """Draw one glyph centred at (cx, cy), rotated by rot radians."""
    cosr, sinr = math.cos(rot), math.sin(rot)
    for gy, row in enumerate(FONT[ch]):
        for gx, px in enumerate(row):
            if px != '#':
                continue
            lx = (gx - 2) * unit
            ly = (gy - 3) * unit
            x = cx + lx * cosr - ly * sinr
            y = cy + lx * sinr + ly * cosr
            h = unit * 0.58
            polygon([(x + (dx * cosr - dy * sinr),
                      y + (dx * sinr + dy * cosr))
                     for dx, dy in ((-h, -h), (h, -h), (h, h), (-h, h))], c)


def arc_text(text, cx, cy, radius, unit, c, top=True, spread=None):
    n = len(text)
    if spread is None:
        spread = n * unit * 6.4 / radius
    for i, ch in enumerate(text):
        t = 0.5 if n == 1 else i / (n - 1)
        if top:
            ang = -math.pi / 2 - spread / 2 + spread * t
            rot = ang + math.pi / 2
        else:
            ang = math.pi / 2 + spread / 2 - spread * t
            rot = ang - math.pi / 2
        glyph(cx + radius * math.cos(ang), cy + radius * math.sin(ang),
              ch, unit, c, rot)


def flat_text(text, cx, cy, unit, c):
    width = len(text) * unit * 6 - unit
    x = cx - width / 2 + unit * 2
    for ch in text:
        glyph(x, cy, ch, unit, c)
        x += unit * 6


def star(cx, cy, r, c):
    polygon([(cx, cy - r), (cx + r * 0.28, cy - r * 0.28),
             (cx + r, cy), (cx + r * 0.28, cy + r * 0.28),
             (cx, cy + r), (cx - r * 0.28, cy + r * 0.28),
             (cx - r, cy), (cx - r * 0.28, cy - r * 0.28)], c)


def draw():
    fill_rect(0, 0, W, H, NAVY2)
    # Patch shell: cream rim, navy lettering band, teal inner field.
    circle(512, 512, 498, CREAM)
    circle(512, 512, 474, NAVY)
    ring(512, 512, 474, 462, ORANGE)
    circle(512, 512, 372, TEAL_D)
    ring(512, 512, 372, 360, CREAM)

    # Sparse stars in the inner field, clear of the owl.
    star(232, 392, 20, AMBER)
    star(792, 392, 20, AMBER)
    star(262, 612, 13, CREAM)
    star(762, 612, 13, CREAM)
    star(512, 196, 15, CREAM)

    # Ear tufts behind the head.
    polygon([(338, 392), (300, 238), (438, 322)], CREAM)
    polygon([(686, 392), (724, 238), (586, 322)], CREAM)
    polygon([(352, 368), (330, 282), (420, 330)], ORANGE)
    polygon([(672, 368), (694, 282), (604, 330)], ORANGE)

    # Body: one big cream silhouette readable at sleeve size.
    ellipse(512, 578, 238, 272, CREAM)

    # Wings folded at the sides, with bold cream bars.
    polygon([(300, 520), (368, 478), (392, 700), (348, 806),
             (292, 720), (282, 590)], TEAL)
    polygon([(724, 520), (656, 478), (632, 700), (676, 806),
             (732, 720), (742, 590)], TEAL)
    for i, yy in enumerate((586, 650, 714)):
        thick_line(312, yy, 372, yy + 26, 17, CREAM)
        thick_line(712, yy, 652, yy + 26, 17, CREAM)

    # Brow chevron joining the eyes, screen-print style.
    polygon([(352, 402), (512, 462), (672, 402), (672, 448),
             (512, 508), (352, 448)], TEAL_D)

    # Radar eyes: orange ring, amber iris, ink pupil, cream glint.
    for ex in (416, 608):
        circle(ex, 492, 96, ORANGE)
        circle(ex, 492, 76, AMBER)
        ring(ex, 492, 58, 48, TEAL_D)
        circle(ex, 492, 34, INK)
        circle(ex - 22, 466, 13, CREAM)
        circle(ex + 30, 522, 7, TEAL_D)

    # Beak: a single orange diamond between and below the eyes.
    polygon([(512, 548), (458, 592), (512, 652), (566, 592)], ORANGE)
    polygon([(512, 576), (484, 596), (512, 628), (540, 596)], AMBER)

    # Chest screen: the operator console, reading 03:00.
    rounded_rect(382, 672, 642, 782, 26, TEAL_D)
    rounded_rect(396, 686, 628, 768, 18, NAVY)
    flat_text("03:00", 495, 727, 6.5, AMBER)
    circle(600, 727, 11, ORANGE)
    # Circuit leads from the screen out to the wings.
    thick_line(382, 727, 356, 727, 9, TEAL_D)
    thick_line(642, 727, 668, 727, 9, TEAL_D)
    circle(350, 727, 12, ORANGE)
    circle(674, 727, 12, ORANGE)

    # Power cable perch with a plug, gripped by amber toes.
    thick_line(336, 852, 688, 852, 24, ORANGE)
    for fx in (448, 576):
        for dx in (-30, 0, 30):
            thick_line(fx + dx * 0.4, 824, fx + dx, 862, 17, AMBER)

    # Arc lettering on the navy band, plus side stars as separators.
    arc_text("NIGHT SHIFT", 512, 512, 416, 10.5, CREAM, top=True)
    arc_text("OPERATOR", 512, 512, 416, 10.5, AMBER, top=False)
    star(104, 512, 22, ORANGE)
    star(920, 512, 22, ORANGE)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            r = g = b = 0
            for dy in range(S):
                base = ((y * S + dy) * IW + x * S) * 3
                for dx in range(S):
                    i = base + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            n = S * S
            raw += bytes((r // n, g // n, b // n))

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
    draw()
    out = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
        size = write_png(out)
    except OSError:
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "entry.png")
        size = write_png(out)
    print(f"wrote {out} {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
