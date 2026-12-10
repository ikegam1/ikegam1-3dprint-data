"""モルッカーリ PETG M3 v5 ミラー版（比較用試作）

petg_m3_v5_laser と同じ本体(v4のPETG化、配線は右翼の先端から)で、
レーザーを空洞の中に長手方向に寝かせ、回転する「ミラー台」で前へ90°曲げる。
本体から前に飛び出すものがない代わりに、ミラー(小片)が必要。

角度調整: ミラー台は天面からのM3ネジを軸に回り、下側のレバー先端を
前後の壁を貫く2本のM3ネジで挟んで調整する(外側から回せる)。
ミラーが1°回ると光は2°回るため、レバーを長め(55mm)にしている。

モデル座標(scadと同じ): X=長さ, Y=高さ(-16=地面), Z=奥行き(-13.5=前面=スキットル側)
hinge(False)の座標で作り、P06は左右反転。中央は +X。
"""
import math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
import importlib.util
_spec = importlib.util.spec_from_file_location("v5base", os.path.join(HERE, "..", "petg_m3_v5_laser", "build.py"))
base = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(base)
cube, mx, part, print_orient, save = base.cube, base.mx, base.part, base.print_orient, base.save
wire_open, back_notch, Y_PEG_END, Y_SOCKET_END = base.wire_open, base.back_notch, base.Y_PEG_END, base.Y_SOCKET_END
from manifold3d import Manifold

SEG = 80
M3 = 3.3
NUT_R = 5.8 / math.sqrt(3)

# ---- 配置 ----
MEASURE = 3500.0
Z_AX = -4.5                # 空洞の奥行き中心
Y_AX = 0.0                 # 光軸の高さ(地面から16mm)
XM_C = 40.0                # ミラー軸(ヒンジから)
XM_B = XM_C + (base.JOINT_B - base.JOINT_C)
HALF_BASE = base.JOINT_C - XM_C
DIST = MEASURE + (13.5 + Z_AX)            # ミラー軸 → 交点
TILT = math.degrees(math.atan(HALF_BASE / DIST))
GAP_LENS = 8.0             # ミラー軸からレーザー先端まで
LASER_LEN, LASER_R = 35.0, 6.0
CAR_R = 6.3                # ミラー台の半径(空洞幅13.2に対し片側0.3)
LEVER = 55.0
MIRROR_T = 2.2             # ミラー厚(2mm以下)

def ycyl_at(r, y0, y1, x, z, seg=SEG):
    return Manifold.cylinder(y1 - y0, r, r, seg).rotate([-90, 0, 0]).translate([x, y0, z])

def xcyl(r, x0, x1, y, z):
    return Manifold.cylinder(x1 - x0, r, r, SEG).rotate([0, 90, 0]).translate([x0, y, z])

def zcyl(r, z0, z1, x, y):
    return Manifold.cylinder(z1 - z0, r, r, SEG).translate([x, y, z0])

def mirror_normal():
    t = math.radians(TILT)
    d_in = np.array([-1.0, 0.0])                       # (x,z) レーザーは外側(-X)へ発光
    d_out = np.array([math.sin(t), -math.cos(t)])      # 前(-Z)へ、中央(+X)寄り
    n = d_out - d_in
    return n / np.linalg.norm(n)

# ---------- 本体側の追加 ----------
def body_feats(xm, exit_cable=False):
    add, cut = [], []
    x_tip = xm + GAP_LENS
    # レーザーの受け(2枚のリング。天井から下がる)
    for x0 in (x_tip + 2, x_tip + LASER_LEN - 7):
        add.append(cube([5, 13.6 - (Y_AX - LASER_R - 2.2) + 0.1, 13.4], [x0, Y_AX - LASER_R - 2.2, -11.2]))
    cut.append(xcyl(LASER_R + 0.2, x_tip - 1, x_tip + LASER_LEN + 1, Y_AX, Z_AX))
    # 後ろのリングに上からの固定ネジ(ナットは横から)
    xr = x_tip + LASER_LEN - 4.5
    cut.append(ycyl_at(M3 / 2, Y_AX, 17, xr, Z_AX))
    cut.append(cube([x_tip + LASER_LEN - 2 + 1 - (xr - 1.35), 2.7, 5.8], [xr - 1.35, 9.0, Z_AX - 2.9]))  # +X側の面から差し込み
    # 光の出口(前面のスリット)
    cut.append(cube([7, 19, 4], [xm - 3.5, -9.0, -14.5]))
    # ミラー台の軸(天面から)と回転のすき間
    cut.append(ycyl_at(M3 / 2, 8, 17, xm, Z_AX))
    # レバー先端を挟む調整ネジ(前後の壁を貫通)とナット用の外側ボス
    xs = xm + LEVER
    ys = -11.5
    for zs, zo in ((-13.5, -17.5), (4.5, 8.5)):
        z0, z1 = sorted([zs, zo])
        add.append(cube([12, 10, z1 - z0 + 0.1], [xs - 6, ys - 4.5, z0 - (0.05 if zo < zs else 0)]))
        zn = (zs + zo) / 2
        cut.append(cube([5.8, ys + 2.9 + 16.5, 2.7], [xs - 2.9, -16.5, zn - 1.35]))   # ナット溝(地面側から)
    cut.append(zcyl(M3 / 2, -19, 10, xs, ys))
    return add, cut

# ---------- ミラー台(別部品) ローカル: 軸=原点、Y上 ----------
def carrier():
    n = mirror_normal()
    nx, nz = n
    # 円柱(高さ y -13..12)
    body = ycyl_at(CAR_R, -13, 12, 0, 0)
    # ミラー面の裏側半分だけ残す(反射面側と光路を空ける)
    ang = math.degrees(math.atan2(-nz, nx))
    keep_back = cube([30, 40, 30], [-30, -20, -15]).rotate([0, ang, 0])   # 法線の反対側
    core = body ^ keep_back
    caps = ycyl_at(CAR_R, -13, -8.5, 0, 0) + ycyl_at(CAR_R, 9, 12, 0, 0)
    c = core + caps
    # ミラー溝(反射面が軸を通る)
    slot = cube([MIRROR_T, 18.5, 20], [-MIRROR_T, -8.5, -10]).rotate([0, ang, 0])
    c = c - slot
    # レバー(下側、+Xへ)とタブ
    c = c + cube([LEVER, 3, 4], [0, -13, -2]) + cube([6, 3, 8], [LEVER - 3, -13, -4])
    # 軸のネジ穴とナット(上の帽子に横から)
    c = c - ycyl_at(M3 / 2, 5, 13, 0, 0)
    c = c - cube([5.8, 2.7, 10], [-2.9, 9.8, -0.1])
    return c, ang

# ---------- P08: 14500電池の区画とスイッチ ----------
BAT_R = 7.0 + 0.15          # 14500 (直径14mm)
BAT_Y, BAT_Z = 5.9, -5.1     # 電池の中心(天井から吊るす)
BAY_X0, BAY_X1 = 172.0, 249.5
BULGE = 1.2                  # 前面側(スキットル側)へのふくらみ

def battery_bay():
    add, cut = [], []
    # 前面の壁を外へ1.2mmふくらませる(端は斜めにすりつけ)
    add.append(Manifold.batch_hull([cube([252.8 - 2 - (BAY_X0 + 2), 32, BULGE + 0.1], [BAY_X0 + 2, -16, -13.5 - BULGE]),
                                    cube([252.8 - (BAY_X0 - 5), 32, 0.1], [BAY_X0 - 5, -16, -13.55])]))
    cut.append(cube([BAY_X1 - BAY_X0, 30.1, BULGE + 0.1], [BAY_X0, -16.5, -11.1 - BULGE]))   # 内側も広げる(幅14.4)
    # 電池を下からパチンとはめるクリップ2個(天井から)
    for x0 in (180.0, 216.0):
        clip = cube([6, 13.7 - (BAT_Y - BAT_R - 1.4), 14.5], [x0, BAT_Y - BAT_R - 1.4, -12.35])
        clip = clip - xcyl(BAT_R, x0 - 1, x0 + 7, BAT_Y, BAT_Z)
        clip = clip - cube([8, BAT_Y + 17, 12.0], [x0 - 1, -17, BAT_Z - 6.0])   # 下の口(電池より2mm狭い)
        add.append(clip)
    # スイッチ(小型ロッカー KCD11: 取付穴 13.5×8.5mm)を天面に
    sx0 = 152.0
    cut.append(cube([13.5, 4, 8.5], [sx0, 12, BAT_Z - 4.25]))
    cut.append(cube([19.5, 0.8 + 0.1, 13.2], [sx0 - 3, 13.6 - 0.1, -11.1]))         # 天面を内側から1.6mmに
    return add, cut

def build_part(i):
    m = part(i)
    if i in (3, 6):
        xm = XM_B if i == 3 else XM_C
        a, c = body_feats(xm)
        if i == 6:
            a = [mx(f) for f in a]; c = [mx(f) for f in c]
        for f in a: m = m + f
        for f in c: m = m - f
    if i == 3:
        m = m - wire_open(116, 134, Y_SOCKET_END)
    elif i == 6:
        m = m - wire_open(-134, -116, Y_SOCKET_END) - back_notch(-26, -17)
    elif i == 7:
        m = m - back_notch(17, 26) - wire_open(116, 134, Y_SOCKET_END)
    elif i == 8:
        m = m - wire_open(131, 136, Y_PEG_END)
        m = m - wire_open(248, 254, Y_PEG_END)   # 翼の先端のケーブル出口(外部電源用の予備)
        a, c = battery_bay()
        for f in a: m = m + f
        for f in c: m = m - f
    elif i == 4:
        m = m - wire_open(131, 136, Y_PEG_END) - wire_open(249, 264, Y_PEG_END)
    elif i == 5:
        m = m - wire_open(-254, -236, Y_SOCKET_END) - wire_open(-136, -131, Y_PEG_END)
    return m

def placed_carrier(xm, rot=0.0):
    c, _ = carrier()
    c = c.translate([0, 0, 0]).rotate([0, rot, 0])
    return c.translate([xm, 0, Z_AX])

if __name__ == "__main__":
    print(f"tilt={TILT:.2f} deg  half_base={HALF_BASE:.1f}  XM_B={XM_B:.1f} XM_C={XM_C:.1f}")
    for i in range(1, 9):
        save(print_orient(build_part(i)), os.path.join(HERE, f"P0{i}.stl"))
    c, _ = carrier()
    def flat(m):
        m = m.rotate([90, 0, 0]); bb = m.bounding_box()
        return m.translate([-bb[0], -bb[1], -bb[2]])
    save(flat(c), os.path.join(HERE, "CARRIER_B_for_P03.stl"))
    save(flat(mx(c)), os.path.join(HERE, "CARRIER_C_for_P06.stl"))
