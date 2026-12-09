"""STLを印刷プレートごとの3MFにまとめる (Adventurer 5M: 220x220mm)
使い方: python3 make_plates.py  (同じフォルダのSTLを読み込み)
"""
import os, zipfile, math
import numpy as np, trimesh
from shapely.geometry import Polygon, box as sbox
from shapely.ops import unary_union
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

HERE = os.path.dirname(os.path.abspath(__file__))
BED = 220.0
GAP = 5.0  # 部品どうし・端との最小間隔

# (ファイル, 表示名, Z回転[deg], 中心X, 中心Y)
PLATES = {
    "plate1_right": [
        ("bar_right.stl", "バー右", 45, 110, 110),
        ("turret_right.stl", "台座 右", 45, 56, 168),
        ("center_splice.stl", "連結プレート", 45, 168, 52),
        ("cable_clip.stl", "クリップ", 45, None, None),
        ("cable_clip.stl", "クリップ", 45, None, None),
    ],
    "plate2_left": [
        ("bar_left.stl", "バー左", 45, 110, 110),
        ("turret_left.stl", "台座 左", 45, 56, 168),
        ("cable_clip.stl", "クリップ", 45, None, None),
        ("cable_clip.stl", "クリップ", 45, None, None),
    ],
}

def placed(fname, rot, cx, cy):
    m = trimesh.load(os.path.join(HERE, fname))
    m.apply_translation(-m.bounds.mean(axis=0) * [1, 1, 0] - [0, 0, m.bounds[0][2]])
    m.apply_transform(trimesh.transformations.rotation_matrix(math.radians(rot), [0, 0, 1]))
    m.apply_translation([cx, cy, 0])
    return m

def footprint(m):
    tris = m.vertices[m.faces][:, :, :2]
    polys = [Polygon(t) for t in tris if Polygon(t).area > 1e-6]
    return unary_union(polys)

def write_3mf(path, meshes):
    objs, items = [], []
    for i, (name, m) in enumerate(meshes, start=1):
        v = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in m.vertices)
        t = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in m.faces)
        objs.append(f'<object id="{i}" name="{name}" type="model"><mesh><vertices>{v}</vertices>'
                    f'<triangles>{t}</triangles></mesh></object>')
        items.append(f'<item objectid="{i}"/>')
    model = ('<?xml version="1.0" encoding="UTF-8"?>'
             '<model unit="millimeter" xml:lang="ja-JP" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             '<metadata name="Title">3.5m laser gauge</metadata>'
             f'<resources>{"".join(objs)}</resources><build>{"".join(items)}</build></model>')
    ct = ('<?xml version="1.0" encoding="UTF-8"?>'
          '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
          '</Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
            'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", model)

def jp_font():
    for f in font_manager.findSystemFonts():
        if any(k in f for k in ("NotoSansCJK", "NotoSansJP", "IPAGothic", "TakaoGothic", "ipag")):
            return font_manager.FontProperties(fname=f)
    return None

if __name__ == "__main__":
    fp = jp_font()
    for plate, parts in PLATES.items():
        meshes, fps = [], []
        bedpoly = sbox(GAP, GAP, BED - GAP, BED - GAP)
        for fname, label, rot, cx, cy in parts:
            if cx is None:  # 空いている場所を探して自動配置
                for gx in np.arange(20, 201, 4):
                    for gy in np.arange(20, 201, 4):
                        m = placed(fname, rot, gx, gy); f = footprint(m)
                        if bedpoly.contains(f) and all(f.distance(q) >= GAP for _, q in fps):
                            break
                    else:
                        continue
                    break
            else:
                m = placed(fname, rot, cx, cy)
            meshes.append((f"{label} ({fname})", m))
            fps.append((label, footprint(m)))
        # 検証: 造形範囲内・部品間隔
        bedpoly = sbox(GAP, GAP, BED - GAP, BED - GAP)
        for label, p in fps:
            assert bedpoly.contains(p), f"{plate}: {label} がベッド外"
        for i in range(len(fps)):
            for j in range(i + 1, len(fps)):
                d = fps[i][1].distance(fps[j][1])
                assert d >= GAP, f"{plate}: {fps[i][0]} と {fps[j][0]} の間隔 {d:.1f}mm"
        write_3mf(os.path.join(HERE, f"{plate}.3mf"), meshes)
        # プレビュー
        fig, ax = plt.subplots(figsize=(5, 5), dpi=120)
        ax.add_patch(plt.Rectangle((0, 0), BED, BED, fill=False, lw=1, ec="#888"))
        for label, p in fps:
            geoms = getattr(p, "geoms", [p])
            for g in geoms:
                x, y = g.exterior.xy
                ax.fill(x, y, fc="#9FE1CB", ec="#0F6E56", lw=0.8)
            c = p.centroid
            ax.text(c.x, c.y, label, ha="center", va="center", fontsize=9, fontproperties=fp)
        ax.set_xlim(-5, BED + 5); ax.set_ylim(-5, BED + 5); ax.set_aspect("equal"); ax.axis("off")
        ax.set_title(f"{plate}  (220×220mm)", fontproperties=fp)
        plt.tight_layout(); plt.savefig(os.path.join(HERE, f"{plate}.png")); plt.close()
        print(plate, "ok", len(parts), "parts")
