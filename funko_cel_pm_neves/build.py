"""Funko-style figure "CEL PM NEVES" — multi-part model for Bambu Lab (3MF).
Units: mm. Z up, -Y = front of the figure.
"""
import math, numpy as np
from manifold3d import Manifold as M, CrossSection as CS
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties

Q = 64  # circle segments

# ---------------------------------------------------------------- helpers
def sph(r, c=(0, 0, 0), s=(1, 1, 1), q=Q):
    return M.sphere(r, q).scale(s).translate(c)

def box(sz, c):
    return M.cube(sz, True).translate(c)

def rbox(sx, sy, sz, r, c):
    """rounded box via hull of 8 spheres"""
    hx, hy, hz = sx / 2 - r, sy / 2 - r, sz / 2 - r
    pts = [M.sphere(r, 32).translate((x, y, z)) for x in (-hx, hx) for y in (-hy, hy) for z in (-hz, hz)]
    return M.batch_hull(pts).translate(c)

def capsule(p1, p2, r1, r2=None):
    r2 = r1 if r2 is None else r2
    return M.batch_hull([M.sphere(r1, 40).translate(p1), M.sphere(r2, 40).translate(p2)])

def cyl_between(p1, p2, r, q=Q):
    p1, p2 = np.array(p1, float), np.array(p2, float)
    v = p2 - p1; L = np.linalg.norm(v); v /= L
    c = M.cylinder(L, r, r, q)
    # rotate z-axis onto v
    ax = np.cross([0, 0, 1], v); s = np.linalg.norm(ax); cth = v[2]
    if s < 1e-9:
        R = np.eye(3) if cth > 0 else np.diag([1, -1, -1])
    else:
        ax /= s; K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
        R = np.eye(3) + s * K + (1 - cth) * K @ K
    T = np.hstack([R, p1.reshape(3, 1)])
    return c.transform(T)

def ecyl(rx, ry, z0, z1, q=Q):
    return M.cylinder(z1 - z0, 1, 1, q).scale((rx, ry, 1)).translate((0, 0, z0))

def poly_prism(pts2d, thick):
    return CS(pts2d).extrude(thick)

def star_pts(n, ro, ri, rot=90):
    pts = []
    for i in range(2 * n):
        a = math.radians(rot + i * 180 / n)
        r = ro if i % 2 == 0 else ri
        pts.append((r * math.cos(a), r * math.sin(a)))
    return pts

def face_front(m2d_extruded, center, y_back):
    """take an XY-built, Z-extruded solid and stand it up facing -Y.
    local x -> world x, local y -> world z, local z (extrusion) -> -y."""
    return m2d_extruded.rotate((90, 0, 0)).translate((center[0], y_back, center[1]))

FONT = FontProperties(fname="/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf")

def text_cs(s, height, max_w=None):
    tp = TextPath((0, 0), s, size=1.0, prop=FONT)
    polys = [np.array(p) for p in tp.to_polygons() if len(p) >= 3]
    cs = CS.even_odd(polys)
    (x0, y0, x1, y1) = cs.bounds()
    cap_h = 0.73  # approx cap height for size 1
    k = height / cap_h
    cs = cs.translate((-(x0 + x1) / 2, 0)).scale((k, k))
    (x0, y0, x1, y1) = cs.bounds()
    if max_w and (x1 - x0) > max_w:
        cs = cs.scale((max_w / (x1 - x0), 1))
    return cs

# ---------------------------------------------------------------- parts list
# (color, solid) in painting order: later parts win where they overlap.
parts = []
def add(color, solid):
    parts.append((color, solid))

TEAL, BLACK, SKIN, GOLD, LBLUE, RED, WHITE = "teal", "black", "skin", "gold", "lblue", "red", "white"

# ================================================================ BASE
R = 31.5
H_BASE = 19.0
base = (M.cylinder(3, R + 1.5, R + 1.5, 128)                       # foot ring
        + M.cylinder(H_BASE - 3 - 2.5, R, R, 128).translate((0, 0, 3))
        + M.cylinder(2.5, R, R - 2.5, 128).translate((0, 0, H_BASE - 2.5)))  # top bevel
add(BLACK, base)

def wrap(solid, back=False):
    """solid built flat: x=arc length, z=height, y=-outward offset from cylinder surface"""
    solid = solid.refine_to_length(0.6)
    def f(P):
        u, y, z = P[:, 0], P[:, 1], P[:, 2]
        w = -y
        th = u / R
        rr = R + w
        X = rr * np.sin(th); Y = -rr * np.cos(th)
        if back:
            X, Y = -X, -Y
        return np.stack([X, Y, z], 1)
    return solid.warp_batch(f)

def plaque_frame(w, h, zc, t=0.7, raise_=0.7):
    outer = CS.square((w, h), True)
    inner = CS.square((w - 2 * t, h - 2 * t), True)
    ring = outer - inner
    inner2 = CS.square((w - 2 * t - 1.6, h - 2 * t - 1.6), True) - CS.square((w - 2 * t - 2.2, h - 2 * t - 2.2), True)
    return face_front((ring + inner2).extrude(raise_ + 0.6), (0, zc), raise_)

def raised_text(cs, zc, raise_=0.8):
    return face_front(cs.extrude(raise_ + 0.6), (0, zc), raise_)

def laurel(side, zc, length=7.0):
    """small laurel branch made of leaves (gold), flat; side=-1 left, +1 right"""
    out = []
    for i in range(5):
        t = i / 4
        ang = math.radians(-60 + 120 * t)
        x = side * (2.2 * math.cos(ang))
        z = zc + length / 2 * math.sin(ang)
        for s2 in (-1, 1):
            leaf = CS.circle(1, 16).scale((0.55, 1.1)).rotate(s2 * 35 - side * 20).translate((x + side * 0.0 + s2 * 0.7, z))
            out.append(leaf)
    stem = CS.circle(1, 24).scale((2.6, length / 2 + 0.3)) - CS.circle(1, 24).scale((2.0, length / 2 - 0.3))
    stem = stem ^ CS.square((10, 20), True).translate((side * 5, zc))
    cs = CS.batch_hull([]) if False else stem
    for l in out:
        cs = cs + l
    return cs

# front plaque
FW, FH, FZ = 50, 12.5, 9.8
front_txt = text_cs("CEL PM NEVES", 5.6, max_w=34)
front = plaque_frame(FW, FH, FZ) + raised_text(front_txt, FZ - 2.8)
for side in (-1, 1):
    lc = laurel(side, 0)
    front = front + face_front(lc.extrude(1.4), (side * 20.8, FZ), 0.8)
add(GOLD, wrap(front))

# back plaque (two lines)
BW, BH, BZ = 52, 13.5, 9.8
l1 = text_cs("2º NÚCLEO DE BANDA DE", 3.6, max_w=47)
l2 = text_cs("MÚSICA - CPR I", 3.6, max_w=47)
back = plaque_frame(BW, BH, BZ) + raised_text(l1, BZ + 0.9) + raised_text(l2, BZ - 4.4)
add(GOLD, wrap(back, back=True))

# ================================================================ SHOES / LEGS
LX = 11.0
for sx in (-1, 1):
    shoe = M.batch_hull([
        sph(7.6, (sx * LX, -10, H_BASE + 4.2), (1, 1.15, 0.62)),
        sph(7.2, (sx * LX, 3, H_BASE + 4.2), (1, 1, 0.62)),
        box((15, 24, 1), (sx * LX, -4, H_BASE + 0.5)),
    ])
    add(BLACK, shoe)
    # pants leg (slight taper)
    leg = M.batch_hull([
        M.cylinder(1, 8.4, 8.4, Q).translate((sx * LX, -1, H_BASE + 5.5)),
        M.cylinder(1, 8.8, 8.8, Q).translate((sx * LX, 0, 68)),
    ])
    add(TEAL, leg)

# ================================================================ TORSO / JACKET
Z_HEM, Z_SH = 63.0, 113.0
jacket = M.batch_hull([
    rbox(41, 26, 12, 5, (0, 0, Z_HEM + 6)),
    rbox(43, 25, 12, 6, (0, 0, Z_SH - 6)),
])
add(TEAL, jacket)
# neck
add(SKIN, M.cylinder(8, 8.5, 8.5, Q).translate((0, -1, 109)))
# shirt collar
add(LBLUE, M.cylinder(4.5, 10.5, 10, Q).scale((1, 0.95, 1)).translate((0, -1, 110)))
# shirt V on chest
JF = -13.0  # jacket front plane
shirt_v = poly_prism([(-8.5, 113.5), (8.5, 113.5), (0, 95.5)], 3.0)
add(LBLUE, face_front(shirt_v.translate((0, 0, 0)), (0, 0), JF + 1.4))
# lapels (teal ridges framing the V)
for sx in (-1, 1):
    lap = poly_prism([(sx * 8.5, 113.5), (sx * 12.5, 113.5), (sx * 2.5, 92.5), (sx * 0.0, 95.5)], 2.0)
    add(TEAL, face_front(lap, (0, 0), JF + 0.6))
# tie
knot = poly_prism([(-2.2, 111.5), (2.2, 111.5), (1.4, 108), (-1.4, 108)], 2.6)
tie = poly_prism([(-1.4, 108.2), (1.4, 108.2), (2.3, 99), (0, 96.6), (-2.3, 99)], 2.2)
add(BLACK, face_front(knot, (0, 0), JF + 1.0))
add(BLACK, face_front(tie, (0, 0), JF + 1.0))

# buttons (gold domes)
for z in (95.5, 88.5, 81.5):
    add(GOLD, sph(2.1, (4.6, JF + 0.4, z), (1, 0.6, 1), 32))

# collar insignia (gold discs with star)
for sx in (-1, 1):
    add(GOLD, face_front(CS.circle(2.6, 32).extrude(1.6), (sx * 11.0, 108.2), JF + 0.9))
    add(GOLD, face_front(CS(star_pts(5, 2.2, 0.9)).extrude(2.0), (sx * 11.0, 108.2), JF - 0.0 + 0.9))

# left chest (viewer's left = -x): round medal, nameplate, diamond badge
add(GOLD, face_front(CS.circle(3.2, 40).extrude(1.6), (-11.5, 102.5), JF + 0.9))
add(WHITE, face_front(CS.circle(2.3, 40).extrude(1.9), (-11.5, 102.5), JF + 0.9))
add(GOLD, face_front(CS(star_pts(5, 1.9, 0.8)).extrude(2.2), (-11.5, 102.5), JF + 0.9))
# nameplate
add(GOLD, face_front(CS.square((15.5, 4.0), True).extrude(1.6), (-11.5, 96.5), JF + 0.9))
add(BLACK, face_front(text_cs("CEL PM NEVES", 2.0, max_w=13.8).translate((0, -1.0)).extrude(1.9), (-11.5, 96.5), JF + 0.9))
# diamond badge
add(GOLD, face_front(CS([(0, 3), (3, 0), (0, -3), (-3, 0)]).extrude(1.6), (-11.5, 88.5), JF + 0.9))
add(GOLD, face_front(CS(star_pts(4, 1.6, 0.6, 0)).extrude(2.1), (-11.5, 88.5), JF + 0.9))

# right chest (+x): ribbon rack 4 x 3
cols = [RED, GOLD, LBLUE, WHITE, RED, LBLUE, GOLD, RED, WHITE, LBLUE, RED, GOLD]
add(GOLD, face_front(CS.square((15.6, 7.6), True).extrude(1.4), (11.5, 99.5), JF + 0.9))
k = 0
for row in range(3):
    for col in range(4):
        cx = 11.5 - 5.4 + col * 3.6
        cz = 99.5 + 2.4 - row * 2.4
        add(cols[k], face_front(CS.square((3.3, 2.1), True).extrude(1.7), (cx, cz), JF + 0.9)); k += 1
# small badge below ribbons
add(WHITE, face_front(CS.circle(2.6, 32).extrude(1.6), (11.5, 90.5), JF + 0.9))
add(RED, face_front(CS.circle(1.6, 32).extrude(1.9), (11.5, 90.5), JF + 0.9))

# jacket pocket flaps (teal ridges)
for sx in (-1, 1):
    add(TEAL, face_front(CS.square((12, 2.2), True).extrude(1.0), (sx * 11.5, 92.8 if sx > 0 else 92.6), JF + 0.5))
    add(TEAL, face_front(CS.square((13, 2.4), True).extrude(1.0), (sx * 12.0, 72.0), JF + 0.5))

# back: center seam/vent (small ridge) + belt line
add(TEAL, box((1.2, 1.2, 40), (0, 13.2, 85)))

# ================================================================ ARMS
for sx in (-1, 1):
    sh = (sx * 21.5, 0, 104.5)
    el = (sx * 23.5, -3.0, 86.0)
    wr = (sx * 9.0, -16.0, 78.5)
    add(TEAL, M.sphere(7.8, 48).translate(sh))
    add(TEAL, capsule(sh, el, 7.0, 6.5))
    add(TEAL, capsule(el, wr, 6.5, 6.0))
    # gold cuff band + shirt cuff
    d = np.array(wr) - np.array(el); d /= np.linalg.norm(d)
    c0 = np.array(wr) - d * 5.5
    add(GOLD, cyl_between(c0, c0 + d * 3.4, 6.4))
    add(LBLUE, cyl_between(np.array(wr) - d * 0.6, np.array(wr) + d * 1.6, 5.6))
    # epaulette: gold board, teal inset, three stars
    ep_c = (sx * 18.5, 0, 112.3)
    ep = rbox(13, 9.0, 2.0, 0.9, (0, 0, 0)).rotate((0, sx * 12, 0)).translate(ep_c)
    add(GOLD, ep)
    inset = rbox(10.4, 6.2, 2.0, 0.6, (0, 0, 0.35)).rotate((0, sx * 12, 0)).translate(ep_c)
    add(TEAL, inset)
    for i in range(3):
        lx = -3.0 + i * 3.0
        st = CS(star_pts(5, 1.35, 0.55)).extrude(0.9).translate((lx, 0, 0.9)).rotate((0, sx * 12, 0)).translate(ep_c)
        add(WHITE, st)

# Pará flag patch on viewer-left sleeve (upper arm)
flag_bg = CS.square((8, 5.5), True)
band = CS([(-4, -1.6), (-4, 0.2), (4, 2.75), (4, 0.95)])  # white diagonal band
flag_red = (flag_bg - band)
flag_white = band ^ flag_bg
def on_arm(cs, h, extra=0.0):
    s = cs.extrude(1.6 + extra).rotate((90, 0, 0))  # faces -y
    s = s.rotate((0, 0, -50))                        # turn towards outer-left
    return s.translate((-26.6, -4.6, 98.5))
add(RED, on_arm(flag_red, 0))
add(WHITE, on_arm(flag_white, 0, 0.15))
add(LBLUE, on_arm(CS(star_pts(5, 0.9, 0.4)).translate((1.5, 1.4)), 0, 0.3))

# ================================================================ HANDS (clasped)
hands = (sph(1, (0, -20.5, 77.5), (11.5, 7.2, 7.0))
         + sph(1, (-3, -22.0, 78.5), (8.0, 6.0, 6.0)))
add(SKIN, hands)
for i in range(4):  # finger ridges of the top hand
    add(SKIN, capsule((-7 + i * 3.2, -26.5, 80.5), (-6 + i * 3.2, -26.8, 75.0), 1.4))

# ================================================================ HEAD
HZ0, HZ1 = 114.0, 160.0
HW, HD = 57.0, 50.0
HCY = -1.0
HCZ = (HZ0 + HZ1) / 2
head = rbox(HW, HD, HZ1 - HZ0, 13.5, (0, HCY, HCZ))
add(SKIN, head)
FF = HCY - HD / 2  # face front y (-26)

# hair: shell over back/sides
hair_shell = rbox(HW + 2.4, HD + 2.4, HZ1 - HZ0 + 2.4, 14.7, (0, HCY, HCZ))
hair = (hair_shell ^ box((80, 60, 60), (0, -6 + 30, 119 + 30)))            # y > -6, z > 124
hair = hair + (hair_shell ^ box((80, 30, 40), (0, FF + 15 + 3, 138 + 20)) ^ (box((20, 80, 80), (-HW / 2 + 5 - 10, 0, 150)) + box((20, 80, 80), (HW / 2 - 5 + 10, 0, 150))))
# sideburns
for sx in (-1, 1):
    hair = hair + (hair_shell ^ box((6, 16, 14), (sx * (HW / 2 - 1), FF + 13, 135)))
add(BLACK, hair)
# curls on the back of the head
rng = np.random.default_rng(7)
curls = []
for z in np.arange(120.5, 158, 3.6):
    for x in np.arange(-24, 24.1, 3.6):
        jx, jz = rng.uniform(-0.8, 0.8, 2)
        xx, zz = x + jx + (1.8 if int((z - 120.5) / 3.6) % 2 else 0), z + jz
        if abs(xx) > 26: continue
        # back surface y approx (flat region) with rounding near edges
        yb = HCY + HD / 2 + 1.2
        ex = max(0, abs(xx) - (HW / 2 - 14.7)); ez = max(0, zz - (HZ1 - 14.7)) if zz > HCZ else 0
        dd = math.hypot(ex, ez)
        yb -= 14.7 - math.sqrt(max(0, 14.7 ** 2 - min(dd, 14.7) ** 2))
        curls.append(M.sphere(2.1, 16).translate((xx, yb - 0.3, zz)))
add(BLACK, M.batch_boolean(curls, __import__('manifold3d').OpType.Add))

# ears
for sx in (-1, 1):
    add(SKIN, sph(1, (sx * (HW / 2 + 0.2), HCY + 1, 133), (3.6, 6.0, 7.5)))
    add(SKIN, sph(1, (sx * (HW / 2 + 1.0), HCY + 1, 133), (2.0, 4.5, 6.0)))

# eyes (big glossy black domes)
for sx in (-1, 1):
    add(BLACK, sph(1, (sx * 12.5, FF + 1.6, 133.0), (5.7, 3.2, 5.9)))
# eyebrows (thick, slightly angry slant)
for sx in (-1, 1):
    add(BLACK, capsule((sx * 5.5, FF + 0.4, 141.3), (sx * 19.5, FF + 1.4, 143.2), 1.9, 1.5))
# nose
add(SKIN, sph(1, (0, FF - 0.4, 127.5), (2.6, 2.0, 2.4)))
# subtle mouth line (shallow ridge)
add(SKIN, capsule((-3.5, FF - 0.05, 121.6), (3.5, FF - 0.05, 121.6), 0.55))

# ================================================================ CAP
# band
def bandbox(grow, z0, z1):
    return rbox(HW + 2 * grow, HD + 2 * grow, z1 - z0, min(14.5 + grow, (z1 - z0) / 2 - 0.01) if False else 1, (0, HCY, 0))
def band_ring(grow, z0, z1):
    # rounded-rectangle prism following the head outline
    cs = CS.square((HW + 2 * grow - 2 * (13.5 + grow), HD + 2 * grow - 2 * (13.5 + grow)), True).offset(13.5 + grow, __import__('manifold3d').JoinType.Round, 2, 96)
    return cs.extrude(z1 - z0).translate((0, HCY, z0))
band_c = band_ring(1.6, 146.0, 161.0)
add(TEAL, band_c)
# crown (wide flattened top, front raised)
crown = (sph(1, (0, HCY - 1.0, 166.5), (33.5, 32.0, 11.0), 96) ^ box((90, 90, 40), (0, 0, 159 + 20)))
crown = crown + band_ring(1.6, 158.0, 163.0)
crown = crown.translate((0, -HCY, -155)).rotate((-6, 0, 0)).translate((0, HCY, 155))
add(TEAL, crown)
# gold band around the cap
add(GOLD, band_ring(2.4, 149.5, 152.0) - band_ring(1.0, 149.0, 152.5))
add(GOLD, band_ring(2.2, 158.8, 160.0) - band_ring(1.0, 158.5, 160.5))
# visor (black, tilted down)
vis = (ecyl(31.5, 36.0, 0, 2.4, 96) ^ box((80, 40, 10), (0, -20 - 4, 0))) - band_ring(1.0, -1, 4).translate((0, -HCY, 0))
vis = vis.translate((0, 27, 0)).rotate((14, 0, 0)).translate((0, HCY - 27, 145.6))
add(BLACK, vis)
# gold oak-leaf embroidery on the visor
leaves = []
for i in range(13):
    a = math.radians(205 + i * 130 / 12)
    rx, ry = 30.5, 32.5
    x, y = rx * math.cos(a), ry * math.sin(a)
    for s2 in (-1, 1):
        lf = sph(1, (0, 0, 0), (2.6, 1.1, 0.7), 20).rotate((0, 0, math.degrees(a) + 90 + s2 * 35))
        lf = lf.translate((x + s2 * 1.4 * math.cos(a + 1.57), y + s2 * 1.4 * math.sin(a + 1.57), 2.4))
        leaves.append(lf)
emb = M.batch_boolean(leaves, __import__('manifold3d').OpType.Add)
emb = emb ^ (ecyl(33.5, 37.0, -1, 5, 96) - ecyl(29.5, 30.5, -2, 6))
emb = emb.translate((0, 27, 0)).rotate((14, 0, 0)).translate((0, HCY - 27, 145.6))
add(GOLD, emb)
# cap badge (gold sunburst + blue ring + red disc + gold star), on crown front
BY = HCY - 29.0
badge_c = (0, 166.0)
def badge_layer(cs, depth):
    s = face_front(cs.extrude(depth), badge_c, BY)
    return s.translate((0, -HCY, -155)).rotate((-6, 0, 0)).translate((0, HCY, 155))
add(GOLD, badge_layer(CS(star_pts(16, 9.2, 6.4)), 4.0))
add(GOLD, badge_layer(CS.circle(6.7, 48), 4.3))
add(LBLUE, badge_layer(CS.circle(5.4, 48), 4.7))
add(RED, badge_layer(CS.circle(3.7, 48), 5.0))
add(GOLD, badge_layer(CS(star_pts(5, 3.2, 1.3)), 5.4))
# gold chin cord buttons at the sides of the band
for sx in (-1, 1):
    add(GOLD, sph(2.0, (sx * 30.2, HCY - 9.0, 150.8), (1, 1, 1), 24))

# ================================================================ PAINT (later wins)
import manifold3d as m3
colors = [TEAL, SKIN, BLACK, GOLD, LBLUE, RED, WHITE]
solid = {c: M() for c in colors}
for c, s in parts:
    for c2 in colors:
        if c2 != c and not solid[c2].is_empty():
            solid[c2] = solid[c2] - s
    solid[c] = solid[c] + s

import pickle
out = {}
for c in colors:
    mm = solid[c].to_mesh()
    out[c] = (np.array(mm.vert_properties)[:, :3].copy(), np.array(mm.tri_verts).copy())
    print(c, "verts", len(out[c][0]), "vol %.1f" % solid[c].volume())
pickle.dump(out, open("/tmp/claude-0/s/308678219627/scratchpad/funko/meshes.pkl", "wb"))
allm = M.batch_boolean([solid[c] for c in colors], m3.OpType.Add)
print("bbox", allm.bounding_box())
