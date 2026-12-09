"""レーザー照射機能付きモルッカーリ 中央2本 (body_v2.3 互換)

body_v2.3 の中央バー02/03のSTLを読み込み、内部にレーザー・ミラー・配線路を追加する。
外側の翼(01/04)と連結ブリッジ(A/B/C)は body_v2.3 のものをそのまま使う。

仕組み: レーザーはバー内部の空洞に長手方向に寝かせ、外側端の45°付近のミラーで
前方(スキットル側)へ曲げる。ミラー角で内向き約3.5°を作り込み、
レーザー後端を左右2本のM3ネジで押して ±1.2° 微調整する。

座標(バーごとのローカル): X=長手 0..240 (0=外側の端), Y=奥行き ±9, Z=高さ 0..33 (0=地面)
"""
import math, os
import numpy as np, trimesh
from manifold3d import Manifold, Mesh

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "body_v2.3", "01_BODY_STL_ONE_EACH")

# ---- body_v2.3 の寸法 ----
L, W, H = 240.0, 18.0, 33.0
WALL, ROOF = 2.2, 2.4
IN_Y = W / 2 - WALL          # 6.8 空洞の内側半幅
ROOF_Z = H - ROOF            # 30.6 天井の内面
GAP = 40 / 3                 # 中央2本の間隔

# ---- 設定 ----
FIELD = -1                   # スキットル側: -1 = 刻印のある前面(-Y)側, +1 = 反対側
MEASURE = 3500.0             # モルッカーリ前縁 → スキットル最前面
XM = 36.0                    # ミラー中心(外側端から)
ZB = 18.0                    # 光軸の高さ(地面から)
LASER_D = 12.4               # レーザー径12mm + 遊び(微調整で傾けるぶん)
LASER_X0 = 44.0              # レーザー先端の位置
LASER_LEN = 35.0
SCREW_X = LASER_X0 + LASER_LEN - 5   # 後端を押すネジ
M3 = 3.3
NUT_R = 5.8 / math.sqrt(3)
MIRROR_T = 2.3               # ミラー溝の幅(厚さ2mmまで)
SEG = 64

# 交点の半基線と作り込み角
HALF_BASE = (L + GAP / 2) - XM            # 中央からミラーまで
DIST = MEASURE + W / 2                     # ミラー(バー中心線)から交点まで
TILT = math.degrees(math.atan(HALF_BASE / DIST))

def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])

def xcyl(r, x0, x1, y, z):
    return Manifold.cylinder(x1 - x0, r, r, SEG).rotate([0, 90, 0]).translate([x0, y, z])

def ycyl(r, y0, y1, x, z):
    return Manifold.cylinder(y1 - y0, r, r, SEG).rotate([-90, 0, 0]).translate([x, y0, z])

def to_manifold(tm):
    return Manifold(Mesh(vert_properties=np.asarray(tm.vertices, dtype=np.float32),
                         tri_verts=np.asarray(tm.faces, dtype=np.uint32)))

def to_trimesh(m):
    mm = m.to_mesh()
    return trimesh.Trimesh(np.asarray(mm.vert_properties)[:, :3], np.asarray(mm.tri_verts))

def load_bar(name):
    """印刷向き(天面下・45°)のSTLをローカル座標(X0..240, Y±9, Z0..33)に戻す"""
    tm = trimesh.load(os.path.join(SRC, name))
    tm.apply_translation(-tm.bounds.mean(axis=0))
    tm.apply_transform(trimesh.transformations.rotation_matrix(math.radians(45), [0, 0, 1]))
    tm.apply_transform(trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0]))
    tm.apply_translation(-tm.bounds[0] + [0, -W / 2, 0])
    return tm

def mirror_dir():
    """ミラー面の向き(面内の水平方向ベクトル)"""
    t = math.radians(TILT)
    d_in = np.array([-1.0, 0.0])                    # レーザーは外側(-X)へ向けて発光
    d_out = np.array([math.sin(t), FIELD * math.cos(t)])   # 前方へ、中央(+X)寄りに TILT
    n = d_out - d_in; n /= np.linalg.norm(n)
    return np.array([-n[1], n[0]]), n

def slab(center, along, normal, half_len, half_thk, z0, z1):
    """水平方向 along に長い板(垂直)"""
    ang = math.degrees(math.atan2(along[1], along[0]))
    b = box(-half_len, half_len, -half_thk, half_thk, z0, z1)
    return b.rotate([0, 0, ang]).translate([center[0], center[1], 0])

def laser_features():
    """外側端=X0 の座標系で、追加する形(add)と削る形(cut)を返す"""
    add, cut = [], []
    along, n = mirror_dir()
    c = np.array([XM, 0.0])
    half = IN_Y / abs(along[1]) + 1.0           # 両側の壁まで届く長さ
    # ミラー溝: 天井から下がる2枚のレール(溝幅 MIRROR_T)
    for s in (-1, 1):
        off = c + n * s * (MIRROR_T / 2 + 0.9)
        add.append(slab(off, along, n, half, 0.9, ROOF_Z - 7, ROOF_Z + 0.5))
    # 壁側の縦ガイド(ミラーの裏側のみ。表側は光の通り道)
    for s in (-1,):
        off = c + n * s * (MIRROR_T / 2 + 1.0)
        g = slab(off, along, n, half, 1.0, 3, ROOF_Z + 0.5)
        add.append(g ^ (box(0, 80, -IN_Y - 1, -IN_Y + 2.0, 0, H) + box(0, 80, IN_Y - 2.0, IN_Y + 1, 0, H)))
    # 光の出口(前面または背面のスリット)
    wy0, wy1 = (-W / 2 - 1, -IN_Y + 0.1) if FIELD < 0 else (IN_Y - 0.1, W / 2 + 1)
    cut.append(box(XM - 2.5, XM + 2.5, wy0, wy1, 4, ROOF_Z - 1))
    # レーザー先端の支え(回転中心)
    ring = box(LASER_X0 + 1, LASER_X0 + 6, -IN_Y - 0.1, IN_Y + 0.1, ZB - LASER_D / 2 - 2.5, ROOF_Z + 0.5)
    add.append(ring - xcyl(LASER_D / 2, LASER_X0, LASER_X0 + 7, 0, ZB))
    # 後端の微調整ネジ用ボス(両側の外壁)とナット溝(下から差し込み)
    for s in (-1, 1):
        y_in, y_out = s * (W / 2 - 0.1), s * (W / 2 + 4.0)
        add.append(box(SCREW_X - 6, SCREW_X + 6, min(y_in, y_out), max(y_in, y_out), 6, ROOF_Z))
        cut.append(ycyl(M3 / 2, -W / 2 - 5, W / 2 + 5, SCREW_X, ZB))
        yn = s * (W / 2 + 1.8)
        cut.append(box(SCREW_X - 2.9, SCREW_X + 2.9, yn - 1.35, yn + 1.35, 5, ZB + 2.9))
    # 配線: 内側端の壁の下に通り道
    cut.append(box(L - 30, L + 1, -3, 3, -1, 4.5))
    return add, cut

def apply(bar, add, cut):
    for a in add:
        bar = bar + a
    for c in cut:
        bar = bar - c
    return bar

def flipx(m):
    return m.mirror([1, 0, 0]).translate([L, 0, 0])

def print_orient(m):
    """天面を下に、45°に回してベッド中央(110,110)へ"""
    m = m.rotate([180, 0, 0]).rotate([0, 0, -45])
    b = m.bounding_box()
    return m.translate([110 - (b[0] + b[3]) / 2, 110 - (b[1] + b[4]) / 2, -b[2]])

def save(m, name):
    tm = to_trimesh(m)
    tm.export(os.path.join(HERE, name))
    ext = tm.extents
    print(f"{name}: {np.round(ext, 1)} watertight={tm.is_watertight} fits={bool((tm.bounds[1] <= 220.01).all() and (tm.bounds[0] >= -0.01).all())}")

if __name__ == "__main__":
    print(f"tilt = {TILT:.2f} deg, half base = {HALF_BASE:.1f} mm")
    add, cut = laser_features()
    # 02 中央左: 外側端が X=0
    b02 = apply(to_manifold(load_bar("AD5M_02_CENTER_LEFT_ROOF_DOWN.stl")), add, cut)
    # 03 中央右: 外側端が X=240 → 形を左右反転して追加 (刻印は反転しない)
    b03 = apply(to_manifold(load_bar("AD5M_03_CENTER_RIGHT_ROOF_DOWN.stl")),
                [flipx(a) for a in add], [flipx(c) for c in cut])
    save(print_orient(b02), "LASER_02_CENTER_LEFT_ROOF_DOWN.stl")
    save(print_orient(b03), "LASER_03_CENTER_RIGHT_ROOF_DOWN.stl")
    # 先に試す短いテスト片(外側端から95mm、ミラー・レーザー・ネジ部)
    test = b02 ^ box(-1, 95, -20, 20, -1, H + 1)
    save(print_orient(test), "TEST_LASER_END_95mm.stl")
    # 組立確認用: 中央2本を並べる
    asm = b02.translate([-L - GAP / 2, 0, 0]) + b03.translate([GAP / 2, 0, 0])
    save(asm, "assembly_center_preview.stl")
