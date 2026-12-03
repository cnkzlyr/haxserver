#!/usr/bin/env python3
"""
Köfteci Yusuf Futsal harita üreticisi.

1v1 - 5v5 arası 5 farklı boyutta stadyum üretir ve
  - scaled_maps.json dosyasına yazar
  - bot_script.js içindeki `var MAP_POOLS = ...;` satırını günceller.

Disk sırası (bot_script.js bu sıraya güveniyor, DEĞİŞTİRMEYİN):
  0          : top
  1..4       : direkler  (-W,-G) (-W,G) (W,-G) (W,G)
  5..5+FX-1  : konfeti / havai fişek efekt diskleri (sahanın dışında park halinde)
  sonraki 4  : top izi (trail) diskleri

Kullanım:  python tools/build_maps.py
"""
import json
import math
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FX_COUNT = 16
TRAIL_COUNT = 4
PARK_Y = 4000  # efekt disklerinin park edildiği nokta (kamera hiçbir zaman buraya gelmez)

LINE = "C7E6BD"
RED = "E8473C"
RED_DARK = "8E2A24"
BLUE = "3C7BE8"
BLUE_DARK = "24488E"
BOARD = "15181C"
GOLD = "FACC15"
WHITE = "FFFFFF"

# (yarı genişlik W, yarı yükseklik H, kale yarı ağzı G, kale derinliği D, santra yarıçapı K)
TIERS = {
    1: (340, 155, 55, 26, 55),
    2: (450, 205, 65, 30, 70),
    3: (560, 250, 75, 32, 80),
    4: (660, 295, 82, 35, 88),
    5: (760, 340, 90, 38, 95),
}

FORMATIONS = {
    1: [(-0.50, 0.00)],
    2: [(-0.45, -0.35), (-0.45, 0.35)],
    3: [(-0.35, 0.00), (-0.60, -0.45), (-0.60, 0.45)],
    4: [(-0.30, -0.30), (-0.30, 0.30), (-0.62, -0.50), (-0.62, 0.50)],
    5: [(-0.25, 0.00), (-0.45, -0.50), (-0.45, 0.50), (-0.70, -0.25), (-0.70, 0.25)],
}

# ---------------------------------------------------------------------------
# Çizgi fontu: 4 birim genişlik, 6 birim yükseklik (y aşağı doğru)
# ---------------------------------------------------------------------------
_O = [(0, 0), (4, 0), (4, 6), (0, 6), (0, 0)]
_C = [(4, 0), (0, 0), (0, 6), (4, 6)]
_S = [(4, 0), (0, 0), (0, 3), (4, 3), (4, 6), (0, 6)]
_G = [(4, 0), (0, 0), (0, 6), (4, 6), (4, 3.2), (2.2, 3.2)]
_U = [(0, 0), (0, 6), (4, 6), (4, 0)]
_DOT1 = [[(2, -1.8), (2, -0.8)]]
_DOT2 = [[(1.1, -1.8), (1.1, -0.8)], [(2.9, -1.8), (2.9, -0.8)]]
_CED = [[(2, 6), (1.2, 7.8)]]
_BREVE = [[(1, -1.8), (2, -1.0), (3, -1.8)]]

FONT = {
    "A": [[(0, 6), (0, 2), (2, 0), (4, 2), (4, 6)], [(0, 3.6), (4, 3.6)]],
    "B": [[(0, 0), (0, 6), (3.5, 6), (4, 5.5), (4, 3.5), (3.5, 3), (0, 3)], [(0, 0), (3, 0), (3.5, 0.5), (3.5, 2.5), (3, 3)]],
    "C": [_C],
    "Ç": [_C] + _CED,
    "D": [[(0, 0), (3, 0), (4, 1.5), (4, 4.5), (3, 6), (0, 6), (0, 0)]],
    "E": [[(4, 0), (0, 0), (0, 6), (4, 6)], [(0, 3), (3, 3)]],
    "F": [[(4, 0), (0, 0), (0, 6)], [(0, 3), (3, 3)]],
    "G": [_G],
    "Ğ": [_G] + _BREVE,
    "H": [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
    "I": [[(1, 0), (3, 0)], [(2, 0), (2, 6)], [(1, 6), (3, 6)]],
    "İ": [[(1, 0), (3, 0)], [(2, 0), (2, 6)], [(1, 6), (3, 6)]] + _DOT1,
    "J": [[(4, 0), (4, 5.5), (3.5, 6), (0.5, 6), (0, 5.5), (0, 4.5)]],
    "K": [[(0, 0), (0, 6)], [(4, 0), (0, 3.6)], [(1.4, 2.4), (4, 6)]],
    "L": [[(0, 0), (0, 6), (4, 6)]],
    "M": [[(0, 6), (0, 0), (2, 3), (4, 0), (4, 6)]],
    "N": [[(0, 6), (0, 0), (4, 6), (4, 0)]],
    "O": [_O],
    "Ö": [_O] + _DOT2,
    "P": [[(0, 6), (0, 0), (3.5, 0), (4, 0.5), (4, 2.5), (3.5, 3), (0, 3)]],
    "R": [[(0, 6), (0, 0), (3.5, 0), (4, 0.5), (4, 2.5), (3.5, 3), (0, 3)], [(1.6, 3), (4, 6)]],
    "S": [_S],
    "Ş": [_S] + _CED,
    "T": [[(0, 0), (4, 0)], [(2, 0), (2, 6)]],
    "U": [_U],
    "Ü": [_U] + _DOT2,
    "V": [[(0, 0), (2, 6), (4, 0)]],
    "Y": [[(0, 0), (2, 3)], [(4, 0), (2, 3), (2, 6)]],
    "Z": [[(0, 0), (4, 0), (0, 6), (4, 6)]],
    "0": [_O, [(0.6, 5.2), (3.4, 0.8)]],
    "1": [[(0.8, 1.2), (2, 0), (2, 6)], [(0.8, 6), (3.2, 6)]],
    "2": [[(0, 0.5), (0.5, 0), (3.5, 0), (4, 0.5), (4, 2.5), (0, 6), (4, 6)]],
    "%": [[(0, 6), (4, 0)], [(0.3, 0.3), (1.3, 0.3), (1.3, 1.3), (0.3, 1.3), (0.3, 0.3)], [(2.7, 4.7), (3.7, 4.7), (3.7, 5.7), (2.7, 5.7), (2.7, 4.7)]],
    "!": [[(2, 0), (2, 4.2)], [(2, 5.4), (2, 6)]],
    "-": [[(0.8, 3), (3.2, 3)]],
    "•": [[(1.5, 2.5), (2.5, 2.5), (2.5, 3.5), (1.5, 3.5), (1.5, 2.5)]],
    " ": [],
}
ADV = 5.6  # harf aralığı (font birimi)


class Builder:
    def __init__(self):
        self.vertexes = []
        self.segments = []
        self._vidx = {}

    def v(self, x, y):
        key = (round(x, 2), round(y, 2))
        if key not in self._vidx:
            self._vidx[key] = len(self.vertexes)
            self.vertexes.append({"x": key[0], "y": key[1], "trait": "v"})
        return self._vidx[key]

    def seg(self, a, b, trait="deco", **kw):
        if (round(a[0], 2), round(a[1], 2)) == (round(b[0], 2), round(b[1], 2)):
            return
        s = {"v0": self.v(*a), "v1": self.v(*b), "trait": trait}
        s.update(kw)
        self.segments.append(s)

    def arc(self, cx, cy, r, a0, a1, trait="deco", **kw):
        """a0 -> a1 (derece, ham koordinatlarda artan açı yönü) yayı.
        HaxBall'da curve = süpürme açısı (bkz. klasik stadyum santra yayları)."""
        sweep = a1 - a0
        steps = max(1, int(math.ceil(abs(sweep) / 179.0)))
        for i in range(steps):
            s0 = a0 + sweep * i / steps
            s1 = a0 + sweep * (i + 1) / steps
            p0 = (cx + r * math.cos(math.radians(s0)), cy + r * math.sin(math.radians(s0)))
            p1 = (cx + r * math.cos(math.radians(s1)), cy + r * math.sin(math.radians(s1)))
            self.seg(p0, p1, trait, curve=round(s1 - s0, 3), **kw)

    def circle(self, cx, cy, r, **kw):
        self.arc(cx, cy, r, 0, 180, **kw)
        self.arc(cx, cy, r, 180, 360, **kw)

    def text(self, s, cx, cy, scale, color):
        width = (len(s) - 1) * ADV * scale + 4 * scale
        x0 = cx - width / 2
        y0 = cy - 3 * scale
        for i, ch in enumerate(s):
            for line in FONT.get(ch, []):
                pts = [(x0 + i * ADV * scale + px * scale, y0 + py * scale) for px, py in line]
                for a, b in zip(pts, pts[1:]):
                    self.seg(a, b, "deco", color=color)
        return width


def text_width(s, scale):
    return (len(s) - 1) * ADV * scale + 4 * scale


def build_tier(tier, warmup=False):
    W, H, G, D, K = TIERS[tier]
    b = Builder()
    MX = W + D + 24          # oyuncu sınırı (x)
    MY = H + 34              # oyuncu sınırı (y)
    BOARD_Y = H + 40 + tier * 2         # reklam panosu merkezi
    BOARD_H = 14 + 2 * tier
    cam_w = MX + 30
    cam_h = BOARD_Y + BOARD_H / 2 + 14

    # ---- Reklam panoları (LED) -------------------------------------------------
    for sgn in (-1, 1):
        y_mid = sgn * BOARD_Y
        b.seg((-W - D, y_mid - BOARD_H / 2 - 1), (W + D, y_mid - BOARD_H / 2 - 1), "deco", color=GOLD)
        b.seg((-W - D, y_mid + BOARD_H / 2 + 1), (W + D, y_mid + BOARD_H / 2 + 1), "deco", color=GOLD)

    scale = 1.7 + 0.3 * (tier - 1)
    b.text("ISINMA SAHASI" if warmup else "KÖFTECİ YUSUF", 0, -BOARD_Y, scale, GOLD)
    b.text("HOŞGELDİN GÖT", 0, BOARD_Y, scale, WHITE)

    # ---- Saha çizgileri ---------------------------------------------------------
    # orta nokta
    b.circle(0, 0, 3.0, color=LINE)
    # köşe yayları
    cr = 12
    b.arc(-W, -H, cr, 0, 90, color=LINE)
    b.arc(W, -H, cr, 90, 180, color=LINE)
    b.arc(W, H, cr, 180, 270, color=LINE)
    b.arc(-W, H, cr, 270, 360, color=LINE)

    R = round(G * 1.55)  # ceza sahası yayı
    for side, col, dark in ((-1, RED, RED_DARK), (1, BLUE, BLUE_DARK)):
        gx = side * W
        if warmup and side < 0:
            # tek kale: sol taraf kapalı duvar
            b.seg((gx, -H), (gx, H), "deco", color=RED)
            b.seg((gx + 3, -H), (gx + 3, H), "deco", color=RED_DARK)
            continue
        if side < 0:
            b.arc(gx, -G, R, -90, 0, color=LINE)
            b.seg((gx + R, -G), (gx + R, G), "deco", color=LINE)
            b.arc(gx, G, R, 0, 90, color=LINE)
        else:
            b.arc(gx, -G, R, 270, 180, color=LINE)
            b.seg((gx - R, -G), (gx - R, G), "deco", color=LINE)
            b.arc(gx, G, R, 180, 90, color=LINE)
        # penaltı noktaları
        b.circle(gx - side * round(R * 0.95), 0, 3.0, color=LINE)
        # oyuncu değişim bölgesi çizgileri (alt kenar)
        sx = side * round(W * 0.28)
        b.seg((sx - 8, H), (sx - 8, H + 9), "deco", color=LINE)
        b.seg((sx + 8, H), (sx + 8, H + 9), "deco", color=LINE)
        # kale çizgisi takım rengi
        b.seg((gx, -G), (gx, G), "deco", color=col)

        # ---- Kale ağı (fizik) ----
        back = gx + side * D
        rr = 9
        n_trait = "net"
        b.seg((gx, -G), (back - side * rr, -G), n_trait, color=col)
        if side < 0:
            b.arc(back + rr, -G + rr, rr, 270, 180, trait=n_trait, color=col)
            b.seg((back, -G + rr), (back, G - rr), n_trait, color=col)
            b.arc(back + rr, G - rr, rr, 180, 90, trait=n_trait, color=col)
        else:
            b.arc(back - rr, -G + rr, rr, 270, 360, trait=n_trait, color=col)
            b.seg((back, -G + rr), (back, G - rr), n_trait, color=col)
            b.arc(back - rr, G - rr, rr, 0, 90, trait=n_trait, color=col)
        b.seg((back - side * rr, G), (gx, G), n_trait, color=col)
        # ağ dokusu (dekor)
        x = gx + side * 9
        while abs(x - gx) < D - 2:
            b.seg((x, -G + 1), (x, G - 1), "deco", color=dark)
            x += side * 9
        y = -G + 15
        while y < G - 2:
            b.seg((gx + side * 1, y), (back - side * 1, y), "deco", color=dark)
            y += 15

    # ---- Top sınırları (fizik, görünmez: grass zemini zaten çiziyor) ----
    # Yön önemli: pozitif bias, v0->v1 yönünün (-dy, dx) tarafına (saha DIŞINA) kalın duvar örer,
    # böylece çok sert şutlar bile çizgiden geçemez, çizgiden seker.
    b.seg((W, -H), (-W, -H), "ballArea")
    b.seg((-W, H), (W, H), "ballArea")
    if warmup:
        b.seg((-W, -H), (-W, H), "ballArea")
    else:
        b.seg((-W, -H), (-W, -G), "ballArea")
        b.seg((-W, G), (-W, H), "ballArea")
    b.seg((W, -G), (W, -H), "ballArea")
    b.seg((W, H), (W, G), "ballArea")

    # ---- Santra bariyeri (klasik stadyumdaki gibi) ----
    # Isınmada santra bariyeri yok: gol sonrası santra boş mavi takıma geçer,
    # bariyer olsaydı tek oyuncu topa hiç dokunamazdı.
    if not warmup:
        b.seg((0, MY), (0, K), "kickOffBarrier")
        b.seg((0, K), (0, -K), "kickOffBarrier", curve=180, cGroup=["blueKO"])
        b.seg((0, K), (0, -K), "kickOffBarrier", curve=-180, cGroup=["redKO"])
        b.seg((0, -K), (0, -MY), "kickOffBarrier")

    discs = [
        {"pos": [0, 0], "radius": 6.4, "invMass": 1.5, "bCoef": 0.4, "damping": 0.99,
         "color": "FFEA00", "cGroup": ["ball", "kick", "score"], "cMask": ["all"]},
        {"pos": [-W, -G], "trait": "post", "color": "FFC4C4"},
        {"pos": [-W, G], "trait": "post", "color": "FFC4C4"},
        {"pos": [W, -G], "trait": "post", "color": "C4D8FF"},
        {"pos": [W, G], "trait": "post", "color": "C4D8FF"},
    ]
    for i in range(FX_COUNT):
        discs.append({"pos": [-300 + i * 40, PARK_Y], "trait": "fx", "radius": 3, "color": GOLD})
    for i in range(TRAIL_COUNT):
        discs.append({"pos": [-300 + (FX_COUNT + i) * 40, PARK_Y], "trait": "fx", "radius": 5 - i, "color": "FF8A00"})

    form = FORMATIONS[tier] + [(-0.80, 0.0)]
    red_spawns = [[round(fx * W), round(fy * H)] for fx, fy in form]
    blue_spawns = [[-x, y] for x, y in red_spawns]

    stadium = {
        "name": "🥩 Köfteci Yusuf Isınma (Tek Kale)" if warmup else "🥩 Köfteci Yusuf Arena %dv%d" % (tier, tier),
        "width": round(cam_w),
        "height": round(cam_h),
        "spawnDistance": round(W * 0.5),
        "bg": {"type": "grass", "width": W, "height": H, "kickOffRadius": K, "cornerRadius": 0},
        "canBeStored": True,
        "redSpawnPoints": red_spawns,
        "blueSpawnPoints": blue_spawns,
        "playerPhysics": {"bCoef": 0, "acceleration": 0.11, "kickingAcceleration": 0.083},
        "ballPhysics": "disc0",
        "traits": {
            "v": {"cMask": []},
            "deco": {"vis": True, "cMask": [], "cGroup": []},
            "ballArea": {"vis": False, "bCoef": 1, "cMask": ["ball"], "bias": 40},
            "net": {"vis": True, "bCoef": 0.1, "cMask": ["ball", "red", "blue"], "bias": 0},
            "kickOffBarrier": {"vis": False, "bCoef": 0.1, "cGroup": ["redKO", "blueKO"], "cMask": ["red", "blue"]},
            "post": {"radius": 5.5, "invMass": 0, "bCoef": 0.5, "cMask": ["all"], "cGroup": ["all"]},
            "fx": {"invMass": 1, "damping": 0.96, "bCoef": 0, "cMask": [], "cGroup": []},
            "playerBounds": {"bCoef": 0.1, "cMask": ["red", "blue"]},
        },
        "vertexes": b.vertexes,
        "segments": b.segments,
        "goals": ([] if warmup else [{"p0": [-W - 6, -G], "p1": [-W - 6, G], "team": "red"}]) + [
            {"p0": [W + 6, -G], "p1": [W + 6, G], "team": "blue"},
        ],
        "discs": discs,
        "planes": [
            {"normal": [0, 1], "dist": -MY, "trait": "playerBounds"},
            {"normal": [0, -1], "dist": -MY, "trait": "playerBounds"},
            {"normal": [1, 0], "dist": -MX, "trait": "playerBounds"},
            {"normal": [-1, 0], "dist": -MX, "trait": "playerBounds"},
            # top için güvenlik düzlemleri (top asla sahadan kaçamaz)
            {"normal": [0, 1], "dist": -(H + 2), "bCoef": 1, "cMask": ["ball"]},
            {"normal": [0, -1], "dist": -(H + 2), "bCoef": 1, "cMask": ["ball"]},
            {"normal": [1, 0], "dist": -(W + D + 4), "bCoef": 0.1, "cMask": ["ball"]},
            {"normal": [-1, 0], "dist": -(W + D + 4), "bCoef": 0.1, "cMask": ["ball"]},
        ],
    }
    nv, ns = len(stadium["vertexes"]), len(stadium["segments"])
    if nv > 255 or ns > 255 or len(discs) > 60:
        raise SystemExit("tier %d HaxBall sınırını aşıyor: %d vertex, %d segment (max 255)" % (tier, nv, ns))
    return stadium


def main():
    maps = {str(t): json.dumps(build_tier(t), ensure_ascii=False, separators=(",", ":")) for t in TIERS}
    maps["w"] = json.dumps(build_tier(1, warmup=True), ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(ROOT, "scaled_maps.json"), "w", encoding="utf-8") as f:
        json.dump(maps, f, ensure_ascii=False, indent=1)
    bot_path = os.path.join(ROOT, "bot_script.js")
    with open(bot_path, "r", encoding="utf-8") as f:
        src = f.read()
    line = "    var MAP_POOLS = " + json.dumps(maps, ensure_ascii=False) + ";"
    new_src, n = re.subn(r"^\s*var MAP_POOLS = .*;$", lambda m: line, src, count=1, flags=re.M)
    if n != 1:
        raise SystemExit("bot_script.js içinde 'var MAP_POOLS = ...;' satırı bulunamadı")
    with open(bot_path, "w", encoding="utf-8") as f:
        f.write(new_src)
    for t in maps:
        d = json.loads(maps[t])
        print("harita %s: %d vertex, %d segment, %d disk" % (t, len(d["vertexes"]), len(d["segments"]), len(d["discs"])))


if __name__ == "__main__":
    main()
