"""レーザー照射機能付きモルッカーリ 中央2本 v2 (body_v2.3 互換・鏡なし)

body_v2.3 の中央バー02/03のSTLを読み込み、前向きのレーザー(先端が前面から約20mm出る)、
支えスリーブ、角度調整ネジ、内部配線路を追加する。翼(01/04)とブリッジ(A/B/C)は body_v2.3 を使う。

角度調整: レーザー先端をスリーブ先のリングで受けて回転中心にし、
空洞内の後端を長手方向の2本のM3ネジで左右から押す(1/10回転で交点が約10cm移動)。

座標(バーごと): X=長手 0..240 (0=外側の端), Y=奥行き ±9, Z=高さ 0..33 (0=地面)
"""
import math, os
import numpy as np, trimesh
from manifold3d import Manifold, Mesh

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "body_v2.3", "01_BODY_STL_ONE_EACH")

# ---- body_v2.3 の寸法 ----
L, W, H = 240.0, 18.0, 33.0
WALL, ROOF = 2.2, 2.4
IN_Y = W / 2 - WALL          # 6.8
ROOF_Z = H - ROOF            # 30.6
GAP = 40 / 3

# ---- 設定 ----
FIELD = -1          # スキットル側: -1 = 刻印「Mölkky」の面, +1 = 反対の面
EXIT_BAR = "02"     # バッテリーへのケーブルを出すバー ("02" or "03")
MEASURE = 3500.0
XL = 55.0           # レーザー先端の位置(外側端から)
ZB = 16.0           # 光軸の高さ
LASER_R = 6.0
LASER_LEN = 35.0
TIP_OUT = 20.0      # 前面からの飛び出し
M3 = 3.3
SEG = 64

HALF_BASE = (L + GAP / 2) - XL
DIST = MEASURE + W / 2 + TIP_OUT
TILT = math.degrees(math.atan(HALF_BASE / DIST))

def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])

def zcyl(r, z0, z1, x, y):
    return Manifold.cylinder(z1 - z0, r, r, SEG).translate([x, y, z0])

def axis_cyl(r, p0, p1, z):
    """水平な円柱 p0→p1 (XY)"""
    d = np.array(p1) - np.array(p0)
    ln = float(np.linalg.norm(d))
    ang = math.degrees(math.atan2(d[1], d[0]))
    return (Manifold.cylinder(ln, r, r, SEG).rotate([0, 90, 0])
            .rotate([0, 0, ang]).translate([p0[0], p0[1], z]))

def to_manifold(tm):
    return Manifold(Mesh(vert_properties=np.asarray(tm.vertices, dtype=np.float32),
                         tri_verts=np.asarray(tm.faces, dtype=np.uint32)))

def to_trimesh(m):
    mm = m.to_mesh()
    return trimesh.Trimesh(np.asarray(mm.vert_properties)[:, :3], np.asarray(mm.tri_verts))

def load_bar(name):
    tm = trimesh.load(os.path.join(SRC, name))
    tm.apply_translation(-tm.bounds.mean(axis=0))
    tm.apply_transform(trimesh.transformations.rotation_matrix(math.radians(45), [0, 0, 1]))
    tm.apply_transform(trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0]))
    tm.apply_translation(-tm.bounds[0] + [0, -W / 2, 0])
    return tm

def laser_axis():
    t = math.radians(TILT)
    d = np.array([math.sin(t), FIELD * math.cos(t)])     # 前方・中央寄り
    tip = np.array([XL, FIELD * (W / 2 + TIP_OUT)])
    rear = tip - LASER_LEN * d
    return d, tip, rear

def features(exit_cable):
    add, cut = [], []
    d, tip, rear = laser_axis()
    fy = FIELD * W / 2                       # 前面のY
    wall_pt = tip - d * ((tip[1] - fy) / d[1])   # 光軸が前面を通る点
    # スリーブ(前面から先端まで) と先端リング
    s0 = wall_pt - d * 1.0
    sl = axis_cyl(8.5, s0, tip, ZB)
    add.append(Manifold.batch_hull([sl, sl.translate([0, 0, H - ZB - 8.5])]))   # 上は天面まで(印刷時に床に接する)
    cut.append(axis_cyl(7.2, s0 - d * 3, tip - d * 5, ZB))        # 逃げ(回転できる)
    cut.append(axis_cyl(6.2, tip - d * 6, tip + d * 1, ZB))       # 先端リング=回転中心
    cut.append(axis_cyl(7.2, wall_pt - d * 4, wall_pt + d * 4, ZB))  # 前壁の穴
    # 先端リングの固定ネジ(天面から下へ、ナットは横から差し込む)
    sp = tip - d * 3
    cut.append(zcyl(M3 / 2, ZB, H + 1, sp[0], sp[1]))
    cut.append(box(sp[0] - 2.9, sp[0] + 9, sp[1] - 1.35, sp[1] + 1.35, H - 7, H - 4.3))
    # 後端を受ける棚(両壁をつなぐ)
    add.append(box(rear[0] - 6, rear[0] + 10, -IN_Y - 0.1, IN_Y + 0.1, ZB - LASER_R - 3.2, ZB - LASER_R - 0.2))
    # 後端を左右から押すネジのボス(天井から下がる)とナット溝(下から)
    cy = rear[1] + FIELD * 4.0               # 押す位置(後端より少し前)
    cx = XL + (cy - tip[1]) * d[0] / d[1]    # その高さでの軸のX
    for s in (-1, 1):
        x_in = cx + s * (LASER_R + 4.0)      # レーザー側の面(4mmの可動域)
        x_out = x_in + s * 8.0
        x0, x1 = min(x_in, x_out), max(x_in, x_out)
        add.append(box(x0, x1, cy - 4.5, IN_Y + 0.1 if FIELD < 0 else cy + 4.5, ZB - 6, ROOF_Z + 0.1)
                   if FIELD < 0 else box(x0, x1, -IN_Y - 0.1, cy + 4.5, ZB - 6, ROOF_Z + 0.1))
        cut.append(axis_cyl(M3 / 2, (x_out + s * 1, cy), (x_in - s * 1, cy), ZB))
        xn = (x0 + x1) / 2
        cut.append(box(xn - 1.35, xn + 1.35, cy - 2.9, cy + 2.9, ZB - 7, ZB + 2.9))
    # 配線: 内側端の壁の下
    cut.append(box(L - 30, L + 1, -3, 3, -1, 4.5))
    # バッテリーへのケーブル出口(背面の下)
    if exit_cable:
        by = -FIELD * W / 2
        cut.append(box(XL + 25, XL + 33, by - 3, by + 3, -1, 6))
    return add, cut

def apply(bar, add, cut):
    for a in add:
        bar = bar + a
    for c in cut:
        bar = bar - c
    return bar

def flipx(m):
    return m.mirror([1, 0, 0]).translate([L, 0, 0])

def laser_dummy():
    d, tip, rear = laser_axis()
    return axis_cyl(LASER_R, rear, tip, ZB)

def print_orient(m):
    m = m.rotate([180, 0, 0]).rotate([0, 0, -45])
    b = m.bounding_box()
    return m.translate([110 - (b[0] + b[3]) / 2, 110 - (b[1] + b[4]) / 2, -b[2]])

def save(m, name):
    tm = to_trimesh(m)
    tm.export(os.path.join(HERE, name))
    ok = bool((tm.bounds[1] <= 220.01).all() and (tm.bounds[0] >= -0.01).all())
    print(f"{name}: {np.round(tm.extents, 1)} watertight={tm.is_watertight} fits={ok}")

def build():
    a2, c2 = features(EXIT_BAR == "02")
    a3, c3 = features(EXIT_BAR == "03")
    b02 = apply(to_manifold(load_bar("AD5M_02_CENTER_LEFT_ROOF_DOWN.stl")), a2, c2)
    b03 = apply(to_manifold(load_bar("AD5M_03_CENTER_RIGHT_ROOF_DOWN.stl")),
                [flipx(a) for a in a3], [flipx(c) for c in c3])
    return b02, b03

if __name__ == "__main__":
    print(f"tilt = {TILT:.2f} deg, half base = {HALF_BASE:.1f} mm")
    b02, b03 = build()
    save(print_orient(b02), "LASER_02_CENTER_LEFT_ROOF_DOWN.stl")
    save(print_orient(b03), "LASER_03_CENTER_RIGHT_ROOF_DOWN.stl")
    test = b02 ^ box(-1, 100, -40, 20, -1, H + 1)
    save(print_orient(test), "TEST_LASER_END_100mm.stl")
    asm = b02.translate([-L - GAP / 2, 0, 0]) + b03.translate([GAP / 2, 0, 0])
    save(asm, "assembly_center_preview.stl")
    lz = laser_dummy()
    save(asm + lz.translate([-L - GAP / 2, 0, 0]) + flipx(lz).translate([GAP / 2, 0, 0]),
         "assembly_with_lasers_preview.stl")
