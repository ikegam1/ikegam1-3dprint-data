import sys, math, numpy as np
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build as b
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
fp = [font_manager.FontProperties(fname=f) for f in font_manager.findSystemFonts() if "NotoSansCJK-Regular" in f or "NotoSansCJK-Medium" in f][0]
R = lambda m: m.rotate([90, 0, 0])   # 高さ→Z, 図の上=前(スキットル側)
OFF = 516.0
P = {i: b.build_part(i) for i in range(1, 9)}
B = P[3] + P[4]; C = (P[5] + P[6]).translate([OFF, 0, 0])
LW = (P[1] + P[2]); RW = (P[7] + P[8]).translate([OFF, 0, 0])
d, tb, rb = b.laser_axis(b.XL_B); LB = b.hcyl(6, rb, tb)
d, tc, rc = b.laser_axis(b.XL_C); LC = b.mx(b.hcyl(6, rc, tc)).translate([OFF, 0, 0])
WING = 45
lw = R(LW).rotate([0, 0, WING]); rw = R(RW).translate([-OFF, 0, 0]).rotate([0, 0, -WING]).translate([OFF, 0, 0])
center = R(B) + R(C)
def fill(ax, cs, fc, ec="#444441", lw=0.6, z=1):
    for poly in cs.to_polygons():
        p = np.array(poly)
        ax.fill(p[:, 0], p[:, 1], fc=fc, ec=ec, lw=lw, zorder=z)
fig, (a1, a2) = plt.subplots(2, 1, figsize=(9, 10), dpi=130, gridspec_kw={"height_ratios": [1.25, 1]})
# --- 全体(上から) ---
fill(a1, lw.project(), "#D3D1C7"); fill(a1, rw.project(), "#D3D1C7"); fill(a1, center.project(), "#B4B2A9")
fill(a1, R(LB + LC).project(), "#97C459", "#3B6D11", z=3)
tipB = (tb[0], -tb[1]); tipC = (OFF - tc[0], -tc[1])
cx = OFF / 2 + (b.JOINT_B - b.JOINT_C) / 2 + 0
cross = (b.JOINT_B, 13.5 + 3500)
for t in (tipB, tipC):
    a1.annotate("", xy=(t[0] + (cross[0]-t[0])*0.045, t[1] + 150), xytext=t,
                arrowprops=dict(arrowstyle="->", color="#639922", lw=1.6))
a1.text(b.JOINT_B, 190, "3.5m先で交差（1・2番スキットルの間）", ha="center", fontproperties=fp, fontsize=10, color="#3B6D11")
def wing_pt(xl, yl):
    a = math.radians(-WING); dx, dy = xl, yl
    return (OFF + dx * math.cos(a) - dy * math.sin(a), dx * math.sin(a) + dy * math.cos(a))
route = [(rb[0], 4), (OFF - 21, 4), (OFF - 21, -10), wing_pt(21, -10), wing_pt(21, 2), wing_pt(250, 2), wing_pt(275, 2)]
a1.plot([p[0] for p in route], [p[1] for p in route], color="#1D9E75", lw=2.2, zorder=4)
tipw = wing_pt(275, 2)
a1.annotate("バッテリーへ（右後方）", xy=tipw, xytext=(tipw[0] - 120, tipw[1] - 25), fontproperties=fp, fontsize=9,
            arrowprops=dict(arrowstyle="->", color="#1D9E75", lw=1.4), color="#0F6E56", ha="center")
a1.text(OFF - 30, -68, "ヒンジ部分は背面の外側を回る", fontproperties=fp, fontsize=8, color="#0F6E56", ha="right")
labels = {"P01": (-200, -150), "P02": (-75, -60), "P03": (70, -22), "P04": (195, -22), "P05": (OFF-195, -22), "P06": (OFF-70, -22), "P07": (OFF+75, -60), "P08": (OFF+200, -150)}
for k, (x, y) in labels.items():
    a1.text(x, y - 18, k, ha="center", fontsize=9, fontproperties=fp)
a1.text(b.JOINT_B, -95, "投げる人側（後ろ）", ha="center", fontproperties=fp, fontsize=10)
a1.text(-60, 60, "レーザー", fontproperties=fp, fontsize=9, color="#3B6D11")
a1.set_aspect("equal"); a1.axis("off"); a1.set_ylim(-230, 230)
a1.set_title("全体（上から見た図）  上＝スキットル側", fontproperties=fp, fontsize=12)
# --- 中央部の縦断面(奥行き中央で切って前から見る) ---
VX = 3.0   # 高さ方向の拡大
asm = B + C + LB + LC
import manifold3d
# 奥行き中央(z=-4.5)で切る: モデルZを切断軸にする
cut = (B + C).slice(-4.5)
for poly in cut.to_polygons():
    p = np.array(poly); a2.fill(p[:, 0], (p[:, 1] + 16) * VX, fc="#B4B2A9", ec="#444441", lw=0.6)
for L in (LB, LC):
    for poly in L.slice(-4.5).to_polygons():
        p = np.array(poly); a2.fill(p[:, 0], (p[:, 1] + 16) * VX, fc="#97C459", ec="#3B6D11", lw=0.6, zorder=3)
yw = 2.0 * VX
a2.plot([rb[0], OFF - 21], [yw, yw], color="#1D9E75", lw=2.4, zorder=4)
a2.text(OFF - 18, yw + 8, "→右翼へ", fontproperties=fp, fontsize=9, color="#0F6E56", ha="right")
a2.plot([0, OFF], [0, 0], color="#5F5E5A", lw=0.8)
for xj, t in ((132.8, "連結部"), (b.JOINT_B, "中央の連結部"), (OFF - 132.8, "連結部")):
    a2.annotate(t + "（下の開口を配線が通る）" if t == "中央の連結部" else t, xy=(xj, yw + 4), xytext=(xj, -45), ha="center",
                fontproperties=fp, fontsize=9, arrowprops=dict(arrowstyle="->", color="#5F5E5A", lw=0.8))
a2.text(b.XL_B, 112, "左レーザー", ha="center", fontproperties=fp, fontsize=9, color="#3B6D11")
a2.text(OFF - b.XL_C, 112, "右レーザー", ha="center", fontproperties=fp, fontsize=9, color="#3B6D11")
a2.text(OFF / 2, 125, "緑線＝配線（地面すれすれを左→右へ、右端の背面から右翼へ）", ha="center", fontproperties=fp, fontsize=10, color="#0F6E56")
a2.text(OFF, -12, "地面", ha="right", fontproperties=fp, fontsize=8, color="#5F5E5A")
a2.set_aspect("equal"); a2.axis("off"); a2.set_xlim(0, OFF); a2.set_ylim(-70, 140)
a2.set_title("中央部の縦断面（前から見た図・高さは3倍に拡大）", fontproperties=fp, fontsize=12)
plt.tight_layout(); plt.savefig(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'overview.png'))
