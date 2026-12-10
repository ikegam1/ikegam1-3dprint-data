"""P08 電池区画の図"""
import os, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import build_mirror as m
HERE = os.path.dirname(os.path.abspath(__file__))
fp = [font_manager.FontProperties(fname=f) for f in font_manager.findSystemFonts() if "NotoSansCJK-Regular" in f][0]
P8 = m.build_part(8)
fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4.6), dpi=120, gridspec_kw={"width_ratios": [3, 1.2]})
from matplotlib.path import Path
from matplotlib.patches import PathPatch
def fill(ax, cs, fc, ec="#444441", z=1):
    verts, codes = [], []
    for poly in cs.to_polygons():
        p = np.array(poly); verts += list(p) + [p[0]]
        codes += [Path.MOVETO] + [Path.LINETO] * (len(p) - 1) + [Path.CLOSEPOLY]
    ax.add_patch(PathPatch(Path(verts, codes), fc=fc, ec=ec, lw=0.6, zorder=z))
# 上から(電池の高さで水平に切る) 上=スキットル側
fill(a1, P8.rotate([90, 0, 0]).slice(m.BAT_Y), "#D3D1C7")
a1.add_patch(plt.Rectangle((178, -m.BAT_Z - 7), 50, 14, fc="#85B7EB", ec="#185FA5", lw=0.8, zorder=0))
a1.text(203, -m.BAT_Z, "14500電池", ha="center", va="center", fontproperties=fp, fontsize=9, color="#0C447C")
a1.add_patch(plt.Rectangle((152, -m.BAT_Z - 4.25), 13.5, 8.5, fc="none", ec="#E24B4A", lw=1.2, ls="--"))
a1.text(158.7, 17, "スイッチ（天面）", ha="center", fontproperties=fp, fontsize=9, color="#A32D2D")
a1.annotate("前面へ1.2mmふくらむ", (210, 14.8), (205, 24), ha="center", fontproperties=fp, fontsize=9, arrowprops=dict(arrowstyle="->", lw=0.8))
a1.text(140, -14, "←P07側（配線が来る）", fontproperties=fp, fontsize=8)
a1.text(252, -14, "先端→", ha="right", fontproperties=fp, fontsize=8)
a1.set_aspect("equal"); a1.axis("off"); a1.set_xlim(130, 255); a1.set_ylim(-18, 28)
a1.set_title("P08を電池の高さで切って上から見た図（上＝スキットル側）", fontproperties=fp, fontsize=10)
# 断面(クリップ位置) 左=スキットル側
fill(a2, P8.rotate([0, 90, 0]).slice(-183.0), "#D3D1C7")
a2.add_patch(plt.Circle((m.BAT_Z, m.BAT_Y), 7.0, fc="#85B7EB", ec="#185FA5", lw=0.8, zorder=0))
a2.plot([-18, 7], [-16, -16], color="#5F5E5A", lw=0.8)
a2.text(-5, -20, "地面（下から電池をはめる）", ha="center", fontproperties=fp, fontsize=8)
a2.set_aspect("equal"); a2.axis("off"); a2.set_xlim(-19, 8); a2.set_ylim(-23, 19)
a2.text(-16, 17, "←スキットル側", fontproperties=fp, fontsize=8)
a2.set_title("クリップ部の断面", fontproperties=fp, fontsize=10)
plt.tight_layout(); plt.savefig(os.path.join(HERE, "battery_bay.png"))
