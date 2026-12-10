"""ミラー版の仕組み図(レーザー左側、光軸の高さで水平に切った図)"""
import os, math, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import build_mirror as m
HERE = os.path.dirname(os.path.abspath(__file__))
fp = [font_manager.FontProperties(fname=f) for f in font_manager.findSystemFonts() if "NotoSansCJK-Regular" in f][0]
R = lambda x: x.rotate([90, 0, 0])
xm = m.XM_B
P3 = m.build_part(3) + m.build_part(4)
car = m.carrier()[0].translate([xm, 0, m.Z_AX])
las = m.xcyl(6.0, xm + m.GAP_LENS, xm + m.GAP_LENS + 35, 0, m.Z_AX)
n = m.mirror_normal(); along = np.array([-n[1], n[0]])
fig, (a1, a2) = plt.subplots(2, 1, figsize=(9, 9), dpi=120, gridspec_kw={"height_ratios": [1.1, 1]})
def fill(ax, cs, fc, ec="#444441", z=1):
    for poly in cs.to_polygons():
        p = np.array(poly); ax.fill(p[:, 0], p[:, 1], fc=fc, ec=ec, lw=0.6, zorder=z)
for ax, h, title in ((a1, 0.0, "光軸の高さ（地面から16mm）で水平に切った図"), (a2, -11.5, "地面から4.5mmで切った図（ミラー台のレバーと調整ネジ）")):
    fill(ax, R(P3).slice(h), "#D3D1C7")
    fill(ax, R(car).slice(h), "#9FE1CB", z=3)
    if h == 0.0:
        fill(ax, R(las).slice(h), "#97C459", "#3B6D11", z=4)
        c = np.array([xm, -m.Z_AX]); a = np.array([along[0], -along[1]]) * 6
        ax.plot([c[0] - a[0], c[0] + a[0]], [c[1] - a[1], c[1] + a[1]], color="#185FA5", lw=3, zorder=5)
        t = math.radians(m.TILT)
        ax.plot([xm + m.GAP_LENS, xm], [-m.Z_AX, -m.Z_AX], color="#639922", lw=1.5, zorder=6)
        ax.annotate("", (xm + 45 * math.sin(t), -m.Z_AX + 45), (xm, -m.Z_AX), arrowprops=dict(arrowstyle="->", color="#639922", lw=1.8), zorder=6)
        ax.text(xm + 6, 44, "スキットルへ（内向き3.5°）", fontproperties=fp, fontsize=9, color="#3B6D11")
        ax.text(xm + 30, 12, "レーザー（空洞内に横向き）", fontproperties=fp, fontsize=9, color="#3B6D11")
        ax.annotate("ミラー", (xm - 2, -m.Z_AX + 1), (xm - 30, 30), fontproperties=fp, fontsize=9, color="#185FA5", arrowprops=dict(arrowstyle="->", lw=0.8))
    else:
        xs = xm + m.LEVER
        for y0, y1 in ((-30, -14), (30, 14)):
            ax.annotate("", (xs, y1 - (1 if y1 > 0 else -1) * 3), (xs, y0), arrowprops=dict(arrowstyle="-|>", color="#E24B4A", lw=2))
        ax.text(xs + 4, 24, "前からM3ネジ", fontproperties=fp, fontsize=9, color="#A32D2D")
        ax.text(xs + 4, -28, "後ろからM3ネジ", fontproperties=fp, fontsize=9, color="#A32D2D")
        ax.text(xm + 5, 12, "ミラー台のレバー（55mm）", fontproperties=fp, fontsize=9, color="#085041")
    ax.text(120, 44, "上＝スキットル側", fontproperties=fp, fontsize=9)
    ax.set_aspect("equal"); ax.axis("off"); ax.set_xlim(-5, 175); ax.set_ylim(-32, 52)
    ax.set_title(title, fontproperties=fp, fontsize=11)
plt.tight_layout(); plt.savefig(os.path.join(HERE, "mechanism.png"))
