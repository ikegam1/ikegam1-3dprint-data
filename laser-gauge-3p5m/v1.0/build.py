"""モルック用 3.5m レーザーゲージ 3Dプリント部品
座標: X=バー長手方向(0=中央), Y=前方(スキットル方向), Z=上
"""
import math, os
from manifold3d import Manifold, Mesh
import numpy as np, trimesh

OUT = os.path.dirname(os.path.abspath(__file__))

# ---- パラメータ ----
HALF_LEN = 225.0      # 半分の長さ (全長450)
Y0, Y1 = -20.0, 20.0  # バー奥行き 40mm
WALL = 3.0
FLOOR = 5.0
H = 28.0              # 全高 (30mm以下)
PIVOT_X, PIVOT_Y = 205.0, -5.0
LEVER = 50.0          # 回転中心から調整ネジまで
TARGET_DIST = 3470.0  # 発光点から交点まで (3.5m - 本体前端までの距離ぶん)
ANGLE = math.degrees(math.atan(PIVOT_X / TARGET_DIST))  # 約3.4°
LASER_D = 12.0 + 0.3  # レーザー直径12mm + クリアランス
LASER_Z = 15.0        # 光軸の高さ
M3 = 3.3              # M3 通し穴
NUT_R = 5.8 / math.sqrt(3)  # M3ナット(対辺5.5+0.3)の外接半径
SEG = 64

def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])

def zcyl(r, z0, z1, x, y, seg=SEG):
    return Manifold.cylinder(z1 - z0, r, r, seg).translate([x, y, z0])

def ycyl(r, y0, y1, x, z, seg=SEG):
    return Manifold.cylinder(y1 - y0, r, r, seg).rotate([-90, 0, 0]).translate([x, y0, z])

def xcyl(r, x0, x1, y, z, seg=SEG):
    return Manifold.cylinder(x1 - x0, r, r, seg).rotate([0, 90, 0]).translate([x0, y, z])

def hexz(z0, z1, x, y):
    return zcyl(NUT_R, z0, z1, x, y, 6)

# ---- バー(右半分) ----
def bar_half():
    body = box(0, HALF_LEN, Y0, Y1, 0, H)
    body += box(180, HALF_LEN, Y1 - 1, 34, 0, FLOOR)            # 先端の床を前へ延長
    inner = box(-1, HALF_LEN - WALL, Y0 + WALL, Y1 - WALL, FLOOR, H + 1)
    body -= inner
    body -= box(180, HALF_LEN - WALL, Y1 - WALL - 0.1, 40, FLOOR, H + 1)  # 先端の前壁を開放
    # 調整ネジ用ボス(前・後)
    sx = PIVOT_X - LEVER
    front = box(sx - 6, sx + 6, 8, Y1 - WALL + 0.1, FLOOR - 0.1, 22)
    back = box(sx - 6, sx + 6, Y0 + WALL - 0.1, -13, FLOOR - 0.1, 22)
    body += front + back
    # ネジ穴(Y方向)とナット溝(上から差し込み)
    body -= ycyl(M3 / 2, Y0 - 1, Y1 + 1, sx, 14)
    body -= box(sx - 2.9, sx + 2.9, 12.0, 14.7, 14 - 2.9, 23)    # 前ナット
    body -= box(sx - 2.9, sx + 2.9, -16.3, -13.6, 14 - 2.9, 23)  # 後ナット
    # 回転軸の穴と底面ナット凹み
    body -= zcyl(M3 / 2, -1, FLOOR + 1, PIVOT_X, PIVOT_Y)
    body -= hexz(-1, 3.0, PIVOT_X, PIVOT_Y)
    # 中央連結プレート用の穴と底面ナット凹み
    for x in (12, 28):
        for y in (-8, 8):
            body -= zcyl(M3 / 2, -1, FLOOR + 1, x, y)
            body -= hexz(-1, 3.0, x, y)
    # USBケーブルの出口(後壁中央)
    body -= box(-1, 6, Y0 - 1, Y0 + WALL + 1, 12, H + 1)
    # 配線を押さえるクリップ受け(内壁の小さな切り欠き)
    for x in (60, 110):
        body -= box(x - 3, x + 3, Y0 + WALL - 1, Y0 + WALL + 0.8, H - 4, H + 1)
        body -= box(x - 3, x + 3, Y1 - WALL - 0.8, Y1 - WALL + 1, H - 4, H + 1)
    return body

# ---- 回転台座(右) ローカル座標: 回転中心=原点 ----
def turret():
    z0, zb = FLOOR + 0.3, FLOOR + 3.3   # 床との隙間0.3mm、厚さ3mm
    base = zcyl(8, z0, zb, 0, 0)
    base += box(-54, 0, -3, 3, z0, zb)                 # レバー
    base += box(-54, -46, -4, 4, z0, 22)               # ネジが当たるタブ
    holder = box(-9, 9, 4, 36, z0, zb)
    holder += ycyl(9, 4, 36, 0, LASER_Z)
    holder += box(-9, 9, 4, 36, z0, LASER_Z)
    holder += box(9, 15, 14, 26, z0, 22)               # 固定ネジ用ボス
    holder -= ycyl(LASER_D / 2, 3, 37, 0, LASER_Z)     # レーザー穴
    holder -= xcyl(M3 / 2, 4, 16, 20, LASER_Z)         # 固定ネジ穴
    holder -= box(11, 13.7, 20 - 2.9, 20 + 2.9, LASER_Z - 2.9, 23)  # ナット溝
    holder = holder.rotate([0, 0, ANGLE])              # 内向きに約3.4°
    t = base + holder
    t -= zcyl(M3 / 2, 0, 30, 0, 0)                     # 回転軸穴
    return t

def splice():
    p = box(-40, 40, -16.5, 16.5, 0, 3)
    for x in (-28, -12, 12, 28):
        for y in (-8, 8):
            p -= zcyl(M3 / 2, -1, 4, x, y)
    return p

def cable_clip():
    # バー内に渡して配線を押さえるクリップ(内幅34mmに合わせる)
    c = box(-3, 3, Y0 + WALL - 0.6, Y1 - WALL + 0.6, 0, 2)
    return c

def save(m, name):
    mesh = m.to_mesh()
    tm = trimesh.Trimesh(vertices=np.array(mesh.vert_properties)[:, :3],
                         faces=np.array(mesh.tri_verts))
    tm.export(os.path.join(OUT, name))
    b = tm.bounds
    print(f"{name}: {b[1]-b[0]}  watertight={tm.is_watertight}")
    return tm

if __name__ == "__main__":
    print(f"angle = {ANGLE:.2f} deg")
    R = bar_half()
    L = R.mirror([1, 0, 0])
    T = turret()
    TL = T.mirror([1, 0, 0])
    save(R, "bar_right.stl")
    save(L, "bar_left.stl")
    # 台座は印刷向けに底面をZ=0へ
    save(T.translate([0, 0, -(FLOOR + 0.3)]), "turret_right.stl")
    save(TL.translate([0, 0, -(FLOOR + 0.3)]), "turret_left.stl")
    save(splice(), "center_splice.stl")
    save(cable_clip().rotate([0, 0, 90]), "cable_clip.stl")
    # 組立状態
    asm = R + L + T.translate([PIVOT_X, PIVOT_Y, 0]) + TL.translate([-PIVOT_X, PIVOT_Y, 0]) \
        + splice().translate([0, 0, FLOOR]) \
        + cable_clip().translate([60, 0, H - 2]) + cable_clip().translate([-60, 0, H - 2]) \
        + cable_clip().translate([110, 0, H - 2]) + cable_clip().translate([-110, 0, H - 2])
    save(asm, "assembly_preview.stl")
