"""モルック用 3.5m レーザーゲージ v2 (スリム版) 3Dプリント部品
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

# ---- v2: 細いレール + 両端のレーザーボックス ----
POD_X0 = 145.0          # レーザーボックス開始位置(中央から)
RAIL_Y = 8.0            # レール奥行き ±8 → 16mm
RAIL_W = 2.5            # レール壁厚
RAIL_H = 18.0           # レール高さ

# ---- バー(右半分) ----
def bar_half():
    # レール
    rail = box(0, POD_X0 + WALL, -RAIL_Y, RAIL_Y, 0, RAIL_H)
    rail -= box(-1, POD_X0 + WALL + 1, -RAIL_Y + RAIL_W, RAIL_Y - RAIL_W, FLOOR, RAIL_H + 1)
    # レーザーボックス
    pod = box(POD_X0, HALF_LEN, Y0, Y1, 0, H)
    pod -= box(POD_X0 + WALL, HALF_LEN - WALL, Y0 + WALL, Y1 - WALL, FLOOR, H + 1)
    pod -= box(180, HALF_LEN - WALL, Y1 - WALL - 0.1, Y1 + 1, FLOOR, H + 1)   # 前面の光の出口
    body = rail + pod
    body -= box(POD_X0 - 1, POD_X0 + WALL + 1, -RAIL_Y + RAIL_W, RAIL_Y - RAIL_W, FLOOR, RAIL_H + 1)  # 配線の通り道
    # 調整ネジ用ボス(前・後)
    sx = PIVOT_X - LEVER
    body += box(sx - 6, sx + 6, 8, Y1 - WALL + 0.1, FLOOR - 0.1, 22)
    body += box(sx - 6, sx + 6, Y0 + WALL - 0.1, -13, FLOOR - 0.1, 22)
    body -= ycyl(M3 / 2, Y0 - 1, Y1 + 1, sx, 14)
    body -= box(sx - 2.9, sx + 2.9, 12.0, 14.7, 14 - 2.9, 23)
    body -= box(sx - 2.9, sx + 2.9, -16.3, -13.6, 14 - 2.9, 23)
    # 回転軸
    body -= zcyl(M3 / 2, -1, FLOOR + 1, PIVOT_X, PIVOT_Y)
    body -= hexz(-1, 3.0, PIVOT_X, PIVOT_Y)
    # 中央連結の穴
    for x in SPLICE_X:
        body -= zcyl(M3 / 2, -1, FLOOR + 1, x, 0)
        body -= hexz(-1, 3.0, x, 0)
    # USBケーブル出口(レール後壁の中央)
    body -= box(-1, 5, -RAIL_Y - 1, -RAIL_Y + RAIL_W + 1, 10, RAIL_H + 1)
    # クリップ受け
    for x in (55, 105):
        body -= box(x - 3, x + 3, -RAIL_Y + RAIL_W - 0.8, -RAIL_Y + RAIL_W + 0.1, RAIL_H - 3, RAIL_H + 1)
        body -= box(x - 3, x + 3, RAIL_Y - RAIL_W - 0.1, RAIL_Y - RAIL_W + 0.8, RAIL_H - 3, RAIL_H + 1)
    return body

SPLICE_X = (9.0, 22.0)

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
    w = RAIL_Y - RAIL_W - 0.3
    p = box(-30, 30, -w, w, 0, 3)
    for x in SPLICE_X:
        for sgn in (-1, 1):
            p -= zcyl(M3 / 2, -1, 4, sgn * x, 0)
    return p

def cable_clip():
    # レール上端の溝にはめて配線を押さえる
    return box(-3, 3, -RAIL_Y + RAIL_W - 0.6, RAIL_Y - RAIL_W + 0.6, 0, 2)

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
        + cable_clip().translate([55, 0, RAIL_H - 2]) + cable_clip().translate([-55, 0, RAIL_H - 2]) \
        + cable_clip().translate([105, 0, RAIL_H - 2]) + cable_clip().translate([-105, 0, RAIL_H - 2])
    save(asm, "assembly_preview.stl")
