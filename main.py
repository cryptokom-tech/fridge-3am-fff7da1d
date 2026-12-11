W = H = 1024
MILK_W = (245, 248, 252)
BLUE = (52, 110, 190)
RED = (214, 64, 64)

"""Pure-stdlib rasterizer: draws flat-illustration scenes and writes PNG.
Used both for local candidate rendering and (in main.py form) as the entry
program. No third-party imports.
"""
import math
import struct
import zlib


class Canvas:
    def __init__(self, w, h, bg=(13, 21, 38)):
        self.w = w
        self.h = h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def rect(self, x0, y0, x1, y1, c):
        x0 = max(0, int(x0)); y0 = max(0, int(y0))
        x1 = min(self.w, int(x1)); y1 = min(self.h, int(y1))
        for y in range(y0, y1):
            i = (y * self.w + x0) * 3
            self.px[i:(y * self.w + x1) * 3] = bytes(c) * (x1 - x0)

    def vgrad(self, x0, y0, x1, y1, c_top, c_bot):
        for y in range(max(0, int(y0)), min(self.h, int(y1))):
            t = (y - y0) / max(1, (y1 - y0))
            c = tuple(int(c_top[k] + (c_bot[k] - c_top[k]) * t) for k in range(3))
            self.rect(x0, y, x1, y + 1, c)

    def ellipse(self, cx, cy, rx, ry, c):
        cx = int(cx); cy = int(cy); rx = int(rx); ry = int(ry)
        for y in range(cy - ry, cy + ry + 1):
            if y < 0 or y >= self.h:
                continue
            dy = (y - cy) / max(1, ry)
            if abs(dy) > 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            x0 = int(cx - dx); x1 = int(cx + dx)
            self.rect(x0, y, x1 + 1, y + 1, c)

    def circle(self, cx, cy, r, c):
        self.ellipse(cx, cy, r, r, c)

    def ring(self, cx, cy, r0, r1, c):
        for y in range(int(cy - r1), int(cy + r1) + 1):
            for x in range(int(cx - r1), int(cx + r1) + 1):
                d = math.hypot(x - cx, y - cy)
                if r0 <= d <= r1:
                    self.set(x, y, c)

    def poly(self, pts, c):
        # scanline fill
        ys = [p[1] for p in pts]
        for y in range(max(0, int(min(ys))), min(self.h, int(max(ys)) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    t = (y - y0) / (y1 - y0)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.rect(xs[i], y, xs[i + 1] + 1, y + 1, c)

    def line(self, x0, y0, x1, y1, w, c):
        steps = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        r = max(1, w // 2)
        for i in range(steps + 1):
            t = i / steps
            self.circle(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t), r, c)

    def rrect(self, x0, y0, x1, y1, r, c):
        r = min(r, (x1 - x0) // 2, (y1 - y0) // 2)
        self.rect(x0 + r, y0, x1 - r, y1, c)
        self.rect(x0, y0 + r, x1, y1 - r, c)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.ellipse(cx, cy, r, r, c)

    def arc(self, cx, cy, r, a0, a1, w, c):
        steps = int(abs(a1 - a0) * r) + 4
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            self.circle(int(cx + r * math.cos(a)), int(cy + r * math.sin(a)),
                        max(1, w // 2), c)

    def glow(self, cx, cy, r, c, strength=1.0):
        """Soft radial glow: blend toward c, fading with distance."""
        for y in range(int(cy - r), int(cy + r) + 1):
            if y < 0 or y >= self.h:
                continue
            for x in range(int(cx - r), int(cx + r) + 1):
                if x < 0 or x >= self.w:
                    continue
                d = math.hypot(x - cx, y - cy) / r
                if d >= 1:
                    continue
                a = (1 - d) * 0.55 * strength
                i = (y * self.w + x) * 3
                for k in range(3):
                    self.px[i + k] = int(self.px[i + k] * (1 - a) + c[k] * a)

    def png_bytes(self):
        raw = b"".join(b"\x00" + bytes(self.px[y * self.w * 3:(y + 1) * self.w * 3])
                       for y in range(self.h))
        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)

        def chunk(tag, data):
            out = struct.pack(">I", len(data)) + tag + data
            return out + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)

        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


# ---------- shared fridge frame ----------
def fridge(cv):
    W, H = cv.w, cv.h
    cv.vgrad(0, 0, W, H, (16, 26, 48), (38, 58, 96))
    # side walls darker
    cv.rect(0, 0, 46, H, (10, 16, 30))
    cv.rect(W - 46, 0, W, H, (10, 16, 30))
    # back wall panel
    cv.rect(70, 60, W - 70, H - 60, (24, 38, 66))
    # shelves
    for y in (380, 700):
        cv.rect(70, y, W - 70, y + 26, (120, 140, 175))
        cv.rect(70, y + 26, W - 70, y + 32, (70, 86, 118))
    # bulb + glow top centre
    cv.glow(512, 90, 420, (255, 214, 130), 0.9)
    cv.glow(512, 90, 200, (255, 236, 180), 0.9)
    cv.ellipse(512, 92, 46, 30, (255, 244, 200))
    cv.ellipse(512, 92, 30, 20, (255, 252, 235))
    # small wall clock showing 3:00
    cv.circle(880, 170, 52, (232, 238, 245))
    cv.ring(880, 170, 46, 52, (40, 52, 74))
    cv.line(880, 170, 880 + 26, 170, 7, (30, 38, 56))   # hour hand -> 3
    cv.line(880, 170, 880, 170 - 34, 7, (30, 38, 56))   # minute hand -> 12
    cv.circle(880, 170, 6, (30, 38, 56))


def eyes(cv, x, y, dx, r=9, look=(0, 0)):
    for s in (-1, 1):
        ex = x + s * dx + look[0]
        ey = y + look[1]
        cv.circle(ex, ey, r, (255, 255, 255))
        cv.circle(ex + 3, ey + 2, r // 2, (20, 24, 34))


def closed_eyes(cv, x, y, dx, r=10):
    for s in (-1, 1):
        cv.arc(x + s * dx, y, r, math.pi * 1.15, math.pi * 1.85, 5, (30, 34, 44))


def smile(cv, x, y, r=16, a0=0.15 * math.pi, a1=0.85 * math.pi):
    cv.arc(x, y, r, a0, a1, 6, (30, 34, 44))


def legs(cv, x, y, spread=26, length=52, c=(30, 34, 44)):
    # two little legs with feet, mid-step
    cv.line(x - spread, y, x - spread - 14, y + length, 9, c)
    cv.line(x + spread, y, x + spread + 16, y + length - 8, 9, c)
    cv.ellipse(x - spread - 16, y + length + 4, 14, 7, c)
    cv.ellipse(x + spread + 18, y + length + 2, 14, 7, c)


def milk_carton(cv, x, y, s=1.0, cap=True):
    """Carton body centred at (x, y); s = scale. Body ~200x300 at s=1."""
    w, h = int(200 * s), int(300 * s)
    x0, y0 = x - w // 2, y - h // 2
    # gable roof
    cv.poly([(x0, y0 + int(60 * s)), (x, y0), (x0 + w, y0 + int(60 * s)),
             (x0 + w, y0 + int(60 * s))], (226, 232, 240))
    cv.poly([(x0, y0 + int(60 * s)), (x, y0), (x0 + w, y0 + int(60 * s))],
            (232, 238, 245))
    cv.rect(x0, y0 + int(60 * s), x0 + w, y0 + h, MILK_W)
    cv.rect(x0, y0 + int(60 * s), x0 + w, y0 + int(74 * s), (200, 208, 220))
    # label band
    cv.rect(x0, y0 + int(150 * s), x0 + w, y0 + int(215 * s), BLUE)
    cv.ellipse(x, y0 + int(182 * s), int(34 * s), int(34 * s), (255, 255, 255))
    cv.ellipse(x, y0 + int(182 * s), int(20 * s), int(20 * s), BLUE)
    # cow spots
    cv.ellipse(x0 + int(40 * s), y0 + int(110 * s), int(22 * s), int(14 * s), (40, 44, 54))
    cv.ellipse(x0 + w - int(36 * s), y0 + int(250 * s), int(18 * s), int(12 * s), (40, 44, 54))
    return x0, y0, w, h




def cake_slice(cv, x, y, s=1.0, tilt=0):
    """A pink-frosted cake slice (triangle) centred at (x, y)."""
    w, h = int(190 * s), int(150 * s)
    pts = [(x - w // 2, y + h // 2), (x + w // 2, y + h // 2), (x + w // 2, y - h // 2)]
    cv.poly(pts, (244, 196, 205))          # sponge side
    cv.poly([(x - w // 2, y + h // 2), (x + w // 2, y + h // 2),
             (x + w // 2, y - h // 2 + int(26 * s))], (250, 222, 228))
    cv.poly([(x - w // 2, y - h // 2 + int(30 * s)), (x + w // 2, y - h // 2),
             (x + w // 2, y - h // 2 + int(30 * s))], (226, 92, 130))  # frosting top
    # cherry
    cv.circle(x + w // 2 - int(24 * s), y - h // 2 - int(6 * s), int(20 * s), RED)
    cv.line(x + w // 2 - int(24 * s), y - h // 2 - int(22 * s),
            x + w // 2 - int(8 * s), y - h // 2 - int(38 * s), 5, (60, 140, 70))
    # cream layers
    cv.line(x - w // 2 + int(20 * s), y + int(10 * s), x + w // 2 - int(16 * s), y - int(28 * s), 8, (255, 255, 255))
    return x, y, w, h




def egg(cv, x, y, s=1.0, asleep=False):
    r = int(52 * s)
    cv.ellipse(x, y, r, int(r * 1.25), (252, 244, 226))
    cv.ellipse(x - int(10 * s), y - int(14 * s), int(r * 0.55), int(r * 0.6), (255, 250, 238))
    if asleep:
        closed_eyes(cv, x, y - int(6 * s), int(20 * s), int(9 * s))
    else:
        eyes(cv, x, y - int(6 * s), int(20 * s), r=8)
    return r


# ---------------- A: Milk on guard, cake sneaking ----------------


def scene_a2():
    cv = Canvas(W, H)
    fridge(cv)
    # two sleeping eggs, clear of the milk
    egg(cv, 170, 640, 0.9, asleep=True)
    egg(cv, 280, 640, 0.9, asleep=True)
    # flashlight beam (widened so the caught cake sits fully in the spotlight)
    cv.poly([(560, 560), (940, 450), (940, 660)], (255, 226, 140))
    cv.glow(760, 555, 220, (255, 226, 140), 0.35)
    # milk carton standing guard
    milk_carton(cv, 430, 560, 1.15)
    # police cap sitting on the carton roof (roof top ~y388, shelf band 380-406:
    # cap drawn over the shelf reads as the hat; keep it compact)
    cv.poly([(336, 404), (524, 404), (496, 356), (364, 356)], (30, 44, 78))
    cv.ellipse(430, 402, 100, 15, (30, 44, 78))
    cv.ellipse(430, 368, 26, 10, (255, 214, 90))
    eyes(cv, 430, 500, 42, r=13, look=(10, 0))
    cv.arc(430, 545, 26, 0.2 * math.pi, 0.8 * math.pi, 7, (30, 34, 44))
    # flashlight
    cv.rrect(520, 560, 580, 600, 8, (60, 66, 80))
    cv.circle(580, 580, 16, (255, 240, 170))
    # cake slice caught mid-sneak: bigger eyes looking back at the milk,
    # round "o" mouth, sweat drop — readable at thumbnail size
    cake_slice(cv, 830, 620, 0.95)
    eyes(cv, 838, 596, 24, r=11, look=(-10, -2))
    cv.circle(838, 636, 13, (30, 34, 44))
    cv.circle(838, 636, 5, (244, 196, 205))
    # sweat drop
    cv.ellipse(880, 560, 11, 16, (190, 225, 245))
    legs(cv, 830, 690, spread=30, length=46)
    return cv




def main():
    import os
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "entry.png")
    cv = scene_a2()
    data = cv.png_bytes()
    with open(path, "wb") as f:
        f.write(data)
    # read-back validation: whole PNG, 1024x1024, <= 1 MiB
    with open(path, "rb") as f:
        back = f.read()
    assert back == data, "read-back mismatch"
    assert back[:8] == b"\x89PNG\r\n\x1a\n", "bad PNG signature"
    assert len(back) <= 1048576, "over 1 MiB"
    print("wrote %s (%d bytes)" % (path, len(back)))


if __name__ == "__main__":
    main()
