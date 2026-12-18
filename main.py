import os, math, zlib, struct, binascii
S = 2
W = H = 2048
buf = bytearray(W * H * 3)

INK = (8, 20, 38)
TEAL_D = (13, 58, 77)
TEAL = (31, 138, 140)
CREAM = (244, 232, 200)
ORANGE = (232, 106, 51)
MUSTARD = (242, 179, 61)
RED = (214, 48, 49)
CYAN = (110, 231, 240)

def fill(c):
    b = bytes(c) * (W * H)
    buf[:] = b

def rect(x0, y0, x1, y1, c):
    for y in range(max(0, int(y0 * S)), min(H, int(y1 * S + 0.9999))):
        i = (y * W + int(x0 * S)) * 3
        j = (y * W + min(W, int(x1 * S + 0.9999))) * 3
        buf[i:j] = bytes(c) * (j // 3 - i // 3)

def _in(px, py, cx, cy, rx, ry):
    dx = (px - cx) / rx if rx else 0
    dy = (py - cy) / ry if ry else 0
    return dx * dx + dy * dy <= 1

def ellipse(cx, cy, rx, ry, c):
    for y in range(max(0, int((cy - ry) * S)), min(H, int((cy + ry) * S + 1))):
        py = (y + 0.5) / S
        t = 1 - ((py - cy) / ry) ** 2
        if t < 0:
            continue
        dx = math.sqrt(t) * rx
        x0 = max(0, int((cx - dx) * S))
        x1 = min(W, int((cx + dx) * S + 1))
        i = (y * W + x0) * 3
        j = (y * W + x1) * 3
        buf[i:j] = bytes(c) * (j // 3 - i // 3)

def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)

def ring(cx, cy, ro, ri, c):
    for y in range(max(0, int((cy - ro) * S)), min(H, int((cy + ro) * S + 1))):
        py = (y + 0.5) / S
        dy2 = (py - cy) ** 2
        t = ro * ro - dy2
        if t < 0:
            continue
        dxo = math.sqrt(t)
        t = ri * ri - dy2
        dxi = math.sqrt(t) if t > 0 else -1
        a = max(0, int((cx - dxo) * S))
        b = min(W, int((cx + dxo) * S + 1))
        px0 = (cx - dxi) if dxi > 0 else -1
        px1 = (cx + dxi) if dxi > 0 else -1
        for x in range(a, b):
            px = (x + 0.5) / S
            if not (px0 <= px <= px1):
                i = (y * W + x) * 3
                buf[i:i + 3] = bytes(c)

def rrect(x0, y0, x1, y1, r, c):
    rect(x0 + r, y0, x1 - r, y1, c)
    rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, c)

def _scan(pts, c):
    ys = [p[1] * S for p in pts]
    y0, y1 = int(min(ys)), int(max(ys)) + 1
    n = len(pts)
    for y in range(max(0, y0), min(H, y1)):
        py = (y + 0.5) / S
        xs = []
        for k in range(n):
            ax, ay = pts[k]
            bx, by = pts[(k + 1) % n]
            if (ay <= py < by) or (by <= py < ay):
                xs.append(ax + (py - ay) * (bx - ax) / (by - ay))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            a = max(0, int(xs[k] * S))
            b = min(W, int(xs[k + 1] * S + 1))
            if b > a:
                i = (y * W + a) * 3
                j = (y * W + b) * 3
                buf[i:j] = bytes(c) * (j // 3 - i // 3)

def poly(pts, c):
    _scan(pts, c)

def line(x0, y0, x1, y1, c, t=4):
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1
    n = int(L * S * 2) + 1
    for k in range(n + 1):
        u = k / n
        circle(x0 + dx * u, y0 + dy * u, t / 2, c)

def arc(cx, cy, r, a0, a1, c, t=4):
    n = max(2, int(abs(a1 - a0) * S * 2))
    for k in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * k / n)
        circle(cx + r * math.cos(a), cy + r * math.sin(a), t / 2, c)

def star4(cx, cy, r, c):
    pts = []
    for k in range(8):
        a = math.radians(k * 45 - 90)
        rr = r if k % 2 == 0 else r * 0.32
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    poly(pts, c)

def crescent(cx, cy, r, c, tilt_deg=0):
    pts = []
    for k in range(41):
        a = -1.22 + (-5.06 + 1.22) * k / 40
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    r2 = 0.86 * r
    for k in range(41):
        a = 1.0 + (5.28 - 1.0) * k / 40
        pts.append((cx + 0.38 * r + r2 * math.cos(a), cy + r2 * math.sin(a)))
    t = math.radians(tilt_deg)
    ct, st = math.cos(t), math.sin(t)
    poly([(cx + (px - cx) * ct - (py - cy) * st,
           cy + (px - cx) * st + (py - cy) * ct) for px, py in pts], c)

GLYPH = {
 'A': [[(0, 6), (2, 0), (4, 6)], [(1, 4), (3, 4)]],
 'E': [[(4, 0), (0, 0), (0, 6), (4, 6)], [(0, 3), (3, 3)]],
 'F': [[(4, 0), (0, 0), (0, 6)], [(0, 3), (3, 3)]],
 'G': [[(4, 1.5), (2.8, 0.3), (1.2, 0.3), (0, 1.8), (0, 4.2), (1.2, 5.7), (2.8, 5.7), (4, 4.8), (4, 3.4), (2.4, 3.4)]],
 'H': [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
 'I': [[(2, 0), (2, 6)], [(0.8, 0), (3.2, 0)], [(0.8, 6), (3.2, 6)]],
 'N': [[(0, 6), (0, 0), (4, 6), (4, 0)]],
 'O': [[(1, 0), (3, 0), (4, 1.2), (4, 4.8), (3, 6), (1, 6), (0, 4.8), (0, 1.2), (1, 0)]],
 'P': [[(0, 6), (0, 0), (3, 0), (4, 1), (4, 2.6), (3, 3.4), (0, 3.4)]],
 'R': [[(0, 6), (0, 0), (3, 0), (4, 1), (4, 2.6), (3, 3.4), (0, 3.4)], [(2.2, 3.4), (4, 6)]],
 'S': [[(3.8, 1.2), (2.8, 0.2), (1.2, 0.2), (0.2, 1.4), (0.6, 2.8), (3.4, 3.4), (3.8, 4.8), (2.8, 5.8), (1.2, 5.8), (0.2, 4.8)]],
 'T': [[(0, 0), (4, 0)], [(2, 0), (2, 6)]],
}

def _glyph(ch, gx, gy, hgt):
    sc = hgt / 6.0
    for seg in GLYPH[ch]:
        for k in range(len(seg) - 1):
            ax, ay = seg[k]
            bx, by = seg[k + 1]
            line(gx + ax * sc, gy + ay * sc, gx + bx * sc, gy + by * sc, CREAM, 11)

def arc_text(text, cx, cy, radius, top):
    n = len(text)
    hgt, adv = 52, 46
    if top:
        total = adv * (n - 1)
        a0 = -90 - (total / 2) / radius * 57.29578
        for k, ch in enumerate(text):
            if ch != ' ':
                a = math.radians(a0 + k * adv / radius * 57.29578)
                gx = cx + radius * math.cos(a) - 2 * hgt / 6
                gy = cy + radius * math.sin(a) - hgt / 2
                _glyph(ch, gx, gy, hgt)
    else:
        total = adv * (n - 1)
        a0 = 90 + (total / 2) / radius * 57.29578
        for k, ch in enumerate(text):
            if ch != ' ':
                a = math.radians(a0 - k * adv / radius * 57.29578)
                gx = cx + radius * math.cos(a) - 2 * hgt / 6
                gy = cy + radius * math.sin(a) - hgt / 2
                _glyph(ch, gx, gy, hgt)

def scene():
    fill(INK)
    for (x, y, r, c) in ((88, 120, 3, CREAM), (180, 62, 2, CREAM), (962, 150, 3, CREAM),
                         (910, 72, 2, CREAM), (70, 300, 2, CREAM), (960, 420, 2, CREAM),
                         (130, 880, 3, CREAM), (930, 940, 2, CREAM), (60, 640, 2, CREAM)):
        circle(x, y, r, c)
    for (x, y, r) in ((150, 90, 16), (900, 110, 14), (80, 540, 12), (950, 350, 15), (110, 940, 13)):
        star4(x, y, r, CREAM)
    circle(512, 512, 352, TEAL_D)
    for k in range(24):
        if k % 2:
            a0 = k * 15 - 90
            poly([(512, 470),
                  (512 + 360 * math.cos(math.radians(a0)), 470 + 360 * math.sin(math.radians(a0))),
                  (512 + 360 * math.cos(math.radians(a0 + 15)), 470 + 360 * math.sin(math.radians(a0 + 15)))],
                 (18, 74, 92))
    crescent(688, 330, 105, MUSTARD, 35)
    for (x, y, r) in ((250, 260, 14), (770, 200, 12), (300, 700, 0)):
        if r:
            star4(x, y, r, CREAM)
    for (y, c) in ((700, ORANGE), (728, MUSTARD), (756, TEAL)):
        rect(220, y, 804, y + 14, c)
    rrect(280, 678, 744, 912, 96, INK)
    rrect(292, 690, 732, 900, 90, ORANGE)
    rrect(404, 702, 620, 854, 40, INK)
    rrect(416, 718, 608, 838, 34, CREAM)
    for (x, c) in ((462, RED), (512, MUSTARD), (562, TEAL)):
        circle(x, 764, 21, INK)
        circle(x, 764, 17, c)
    circle(512, 810, 18, INK)
    crescent(512, 810, 16, TEAL, 0)
    rrect(444, 632, 580, 714, 16, INK)
    circle(512, 478, 206, INK)
    circle(512, 478, 196, CREAM)
    arc(512, 478, 178, 180, 360, TEAL, 14)
    circle(316, 512, 46, INK)
    ellipse(316, 512, 42, 72, ORANGE)
    ellipse(316, 512, 26, 52, TEAL)
    circle(708, 512, 46, INK)
    ellipse(708, 512, 42, 72, ORANGE)
    ellipse(708, 512, 26, 52, TEAL)
    rrect(372, 438, 652, 612, 84, INK)
    for x in (452, 572):
        ellipse(x, 516, 30, 44, CYAN)
        ellipse(x, 506, 10, 13, INK)
    arc(512, 520, 34, 30, 150, CYAN, 8)
    for k in range(3):
        line(492 + k * 20, 592, 492 + k * 20, 604, CYAN, 5)
    line(402, 350, 348, 272, INK, 10)
    circle(342, 262, 24, INK)
    circle(342, 262, 20, RED)
    circle(337, 257, 4, CREAM)
    line(700, 560, 624, 606, INK, 9)
    circle(618, 608, 15, RED)
    circle(615, 604, 4, CREAM)
    crescent(512, 356, 30, MUSTARD, 0)

scene()

def ring_and_text():
    ring(512, 512, 438, 348, INK)
    ring(512, 512, 450, 438, ORANGE)
    ring(512, 512, 472, 450, CREAM)
    ring(512, 512, 356, 348, CREAM)
    arc_text("NIGHT SHIFT", 512, 512, 393, True)
    arc_text("OPERATOR", 512, 512, 393, False)
    star4(119, 512, 26, MUSTARD)
    star4(905, 512, 26, MUSTARD)

def main():
    scene()
    ring_and_text()
    out = bytearray(W * H * 3 // 4)
    for y in range(1024):
        for x in range(1024):
            i = ((y * 2) * W + (x * 2)) * 3
            for k in range(3):
                out[(y * 1024 + x) * 3 + k] = (buf[i + k] + buf[i + 3 + k] +
                                               buf[i + W * 3 + k] + buf[i + W * 3 + 3 + k]) // 4
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        raw += out[(y * 1024) * 3:(y + 1) * 1024 * 3]
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF)
    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    d = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "entry.png")
    with open(p, "wb") as f:
        f.write(png)
    print(len(png), "bytes")

if __name__ == "__main__":
    main()
