"""モルッカーリ PETG M3 v5 (レーザー内蔵)

tpu95a_m3_v4/model.scad (空洞が下向き・高さ32mm) を Python(manifold3d) に移植し、
1) PETG向けに差し込みピンのTPU用の爪(barb)を外し、すき間を0.3mmにした
2) 中央の板 P03/P06 にレーザー(先端が前へ約20mm突出)と角度調整ネジを追加
3) P03〜P06 の端板の下に配線の通り道、P06 の背面下にケーブル出口を追加

モデル座標(scadと同じ): X=長さ, Y=高さ(-16=地面, +16=天面), Z=奥行き(-13.5=前面, +4.5=背面)
前面(-Z)がスキットル側。投げる人から見て右 = +X 側の板(P05〜P08)。
"""
import math, os, sys
import numpy as np, trimesh
from manifold3d import Manifold, Mesh, CrossSection

HERE = os.path.dirname(os.path.abspath(__file__))
V4 = os.path.join(HERE, "..", "tpu95a_m3_v4")
SEG = 80

# ---- PETG化の設定 ----
BARB = False          # True で TPU v4 と同じ形(検証用)
CLEAR = 0.30          # ソケットのすき間 (TPU v4は0.35)

# ---- レーザー設定 ----
LASER = True
MEASURE = 3500.0      # 前面 → スキットル最前面
TIP_OUT = 20.0        # 前面からの突出
LASER_LEN = 35.0
LASER_R = 6.0
LASER_Y = 0.0         # 光軸の高さ(地面から16mm)
REAR_Z = 1.5          # レーザー後端(背面の内側付近)
JOINT_B, JOINT_C = 263.2, 252.8   # 各ヒンジから中央の合わせ面まで
XL_C = 45.0
XL_B = XL_C + (JOINT_B - JOINT_C)  # 中央に対して左右対称
HALF_BASE = JOINT_C - XL_C
TILT = math.degrees(math.atan(HALF_BASE / (MEASURE + TIP_OUT)))
M3 = 3.3

# ---------- 基本形 ----------
def cube(size, at=(0, 0, 0)):
    return Manifold.cube(list(size)).translate(list(at))

def mx(m):
    return m.mirror([1, 0, 0])

def tm2m(tm):
    tm = tm.copy(); tm.merge_vertices()
    return Manifold(Mesh(vert_properties=np.asarray(tm.vertices, dtype=np.float32),
                         tri_verts=np.asarray(tm.faces, dtype=np.uint32)))

def m2tm(m):
    mm = m.to_mesh()
    return trimesh.Trimesh(np.asarray(mm.vert_properties)[:, :3], np.asarray(mm.tri_verts))

RULER_01 = tm2m(trimesh.load(os.path.join(V4, "RULER_01.stl")))
RULER_02 = tm2m(trimesh.load(os.path.join(V4, "RULER_02.stl")))

def shell(a, b):
    return (cube([b - a, 32, 18], [a, -16, -13.5])
            - cube([b - a - 4.8, 29.7, 13.2], [a + 2.4, -16.1, -11.1]))

def pegbase(x, d=1, c=0.0):
    m = cube([12.2 + c, 18 + 2 * c, 10 + 2 * c], [-.2, -9 - c, -5 - c])
    if d < 0: m = mx(m)
    return m.translate([x, 0, -4.5])

def barb(x, d=1, c=0.0):
    poly = [[6 - c, 0], [11 + c, 0], [9 + c, 1.0 + c], [6 - c, 1.0 + c]]
    prism = Manifold.extrude(CrossSection([poly]), 8 + 2 * c).translate([0, 0, -(8 + 2 * c) / 2])
    one = prism.rotate([90, 0, 0]).translate([0, 0, 4.8])
    m = one + one.mirror([0, 0, 1])
    if d < 0: m = mx(m)
    return m.translate([x, 0, -4.5])

def peg(x, d=1, c=0.0):
    m = pegbase(x, d, c)
    if BARB: m = m + barb(x, d, c)
    return m

def socket(x, d=1):
    return peg(x, d, CLEAR)

def collar(x, d):
    m = cube([14, 24, 15], [0, -12, -12])
    if d < 0: m = mx(m)
    return m.translate([x, 0, 0])

def original(left):
    if left:
        return RULER_01.translate([-187.5, 0, 0]) ^ cube([34, 22, 25], [-28, -11, -10])
    return RULER_02 ^ cube([34, 22, 25], [-6, -11, -10])

def sector(a, b):
    pts = [[18 * math.cos(math.radians(t)), 18 * math.sin(math.radians(t))] for t in range(a, b + 1)]
    pts += [[10 * math.cos(math.radians(t)), 10 * math.sin(math.radians(t))] for t in range(b, a - 1, -1)]
    return Manifold.extrude(CrossSection([pts]), 5).rotate([90, 0, 0]).translate([0, 11, 8])

def stop(left):
    return (sector(-150, -45) if left else sector(-90, -35)).translate([0, 5, 0])

def hinge(left):
    u = original(left)
    if left:
        u = u + shell(-132.8, -12.8) + cube([15.3, 20, 4.7], [-28, -10, -.2])
    else:
        u = u + shell(12.8, 132.8) + cube([15.3, 20, 4.7], [12.7, -10, -.2])
    u = u + stop(left) + stop(left).mirror([0, 1, 0])
    u = u + (collar(-132.8, 1) if left else collar(132.8, -1))
    return u - (socket(-132.8, 1) if left else socket(132.8, -1))

def tail(left, central=False, male=False):
    if left:
        u = shell(-252.8, -132.8) + peg(-132.8, 1)
    else:
        u = shell(132.8, 252.8) + peg(132.8, -1)
    if central and not male:
        u = u + collar(-252.8 if left else 252.8, 1 if left else -1)
    if central and male:
        u = u + cube([10.4, 32, 18], [-263, -16, -13.5]) + peg(-263, -1)
    if central and male:
        u = u - Manifold.cylinder(40, 2.5, 2.5, SEG).translate([0, 0, -20]).rotate([-90, 0, 0]).translate([-257.8, 0, -4.5])
    if central and not male:
        u = u - socket(-252.8 if left else 252.8, 1 if left else -1)
    return u

def part(i):
    return {1: lambda: tail(True), 2: lambda: hinge(True), 3: lambda: hinge(False),
            4: lambda: mx(tail(True, True, True)), 5: lambda: tail(True, True, False),
            6: lambda: mx(hinge(False)), 7: lambda: mx(hinge(True)), 8: lambda: mx(tail(True))}[i]()

# ---------- レーザー部 (hinge(False) の座標: ヒンジ x=0、中央は +X) ----------
def hcyl(r, p0, p1):
    """水平(XZ面)の円柱 p0→p1, 高さ LASER_Y"""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    d = p1 - p0; ln = float(np.linalg.norm(d))
    yaw = math.degrees(math.atan2(-d[1], d[0]))   # (x,z) → Y軸回りの回転
    return (Manifold.cylinder(ln, r, r, SEG).rotate([0, 90, 0]).rotate([0, yaw, 0])
            .translate([p0[0], LASER_Y, p0[1]]))

def laser_axis(xl):
    t = math.radians(TILT)
    d = np.array([math.sin(t), -math.cos(t)])           # (x,z): 前方(-Z)・中央寄り(+X)
    tip = np.array([xl, -13.5 - TIP_OUT])
    rear = tip - LASER_LEN * d
    return d, tip, rear

def laser_feats(xl, exit_cable=False):
    add, cut = [], []
    d, tip, rear = laser_axis(xl)
    wall_pt = tip - d * ((tip[1] + 13.5) / d[1])
    s0 = wall_pt - d * 1.0
    sl = hcyl(8.5, s0, tip)
    add.append(Manifold.batch_hull([sl, sl.translate([0, 16 - LASER_Y - 8.5, 0])]))  # 天面まで(印刷時ベッド側)
    cut.append(hcyl(7.2, s0 - d * 3, tip - d * 6))       # 逃げ
    cut.append(hcyl(6.2, tip - d * 6.5, tip + d * 1))    # 先端リング(回転中心)
    cut.append(hcyl(7.2, wall_pt - d * 4, wall_pt + d * 4))
    # 後端を乗せる棚(前後の壁をつなぐ)
    add.append(cube([16, 3, 13.4], [rear[0] - 6, LASER_Y - LASER_R - 3.2, -11.2]))
    # 後端を左右から押すネジのボス(天井から)・ナット溝(下から)
    cz = rear[1] - 4.0
    cx = tip[0] + (cz - tip[1]) * d[0] / d[1]
    for s in (-1, 1):
        x_in = cx + s * (LASER_R + 4.0)
        x0, x1 = sorted([x_in, x_in + s * 8.0])
        add.append(cube([x1 - x0, 13.6 - (LASER_Y - 6) + 0.1, 2.2 - (cz - 4.5)],
                        [x0, LASER_Y - 6, cz - 4.5]))
        cut.append(hcyl(M3 / 2, (x0 - 1, cz), (x1 + 1, cz)))
        xn = (x0 + x1) / 2
        cut.append(cube([2.7, 2.9 + 7 + 0, 5.8], [xn - 1.35, LASER_Y - 7, cz - 2.9]))
    if exit_cable:
        cut.append(cube([8, 6, 4], [xl + 25, -16.5, 1.5]))   # 背面下のケーブル出口
    return add, cut

Y_PEG_END = -9.6     # ピン側の端板: ピン(下端-9)より下を開ける
Y_SOCKET_END = -10.8 # ソケット側の端板とカラー: ソケット(下端-9.3)の下に1.5mm残して開ける

def wire_open(x0, x1, ytop):
    """端板(とカラー)の下側を前後の壁の内側いっぱいまで開けて配線を通す"""
    return cube([x1 - x0, ytop + 16.5, 13.2], [x0, -16.5, -11.1])

def back_notch(x0, x1):
    """背面(+Z)の壁の下に配線の出入口 (地面から5mm)"""
    return cube([x1 - x0, 5.5, 4.0], [x0, -16.5, 1.5])

def build_part(i):
    m = part(i)
    if not LASER:
        return m
    if i == 3:
        a, c = laser_feats(XL_B)
        for f in a: m = m + f
        for f in c: m = m - f
        m = m - wire_open(116, 134, Y_SOCKET_END)
    elif i == 6:
        a, c = laser_feats(XL_C)
        a = [mx(f) for f in a]; c = [mx(f) for f in c]
        for f in a: m = m + f
        for f in c: m = m - f
        m = m - wire_open(-134, -116, Y_SOCKET_END)
        m = m - back_notch(-26, -17)          # ヒンジ手前で背面から外へ(ヒンジは外側を回る)
    elif i == 7:
        m = m - back_notch(17, 26)            # ヒンジの先で背面から中へ
        m = m - wire_open(116, 134, Y_SOCKET_END)
    elif i == 8:
        m = m - wire_open(131, 136, Y_PEG_END)
        m = m - wire_open(248, 254, Y_PEG_END)   # 翼の先端からバッテリーへ(右後方)
    elif i == 4:
        m = m - wire_open(131, 136, Y_PEG_END) - wire_open(249, 264, Y_PEG_END)   # 端板と中央ブロックのトンネル
    elif i == 5:
        m = m - wire_open(-254, -236, Y_SOCKET_END) - wire_open(-136, -131, Y_PEG_END)
    return m

def print_orient(m):
    """空洞を上、天面をベッドに(v4と同じ)"""
    m = m.rotate([-90, 0, 0])
    b = m.bounding_box()
    return m.translate([-b[0], -b[1], -b[2]])

def save(m, name):
    tm = m2tm(m)
    tm.export(os.path.join(HERE, name))
    print(f"{name}: {np.round(tm.extents, 1)} watertight={tm.is_watertight} vol={tm.volume / 1000:.1f}cm3")
    return tm

if __name__ == "__main__":
    if "--check-v4" in sys.argv:
        BARB, CLEAR, LASER = True, 0.35, False
        for i in range(1, 9):
            mine = m2tm(print_orient(part(i)))
            ref = trimesh.load(os.path.join(V4, f"TPU_P0{i}.stl"))
            print(i, "vol mine/ref", round(mine.volume / 1000, 2), round(ref.volume / 1000, 2),
                  "ext", np.round(mine.extents, 1), np.round(ref.extents, 1))
        sys.exit()
    print(f"tilt={TILT:.2f} deg  half_base={HALF_BASE:.1f}  XL_B={XL_B:.1f} XL_C={XL_C:.1f}")
    for i in range(1, 9):
        save(print_orient(build_part(i)), f"P0{i}.stl")
