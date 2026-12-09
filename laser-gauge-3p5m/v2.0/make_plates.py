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

# (ファイル, 表示名, 候補Z回転[deg]) 大きい順。位置は自動で探す
# バー2本は探索で見つけた並べ方で固定 (ファイル, 表示名, 回転, 中心X, 中心Y)
PRESET = [("bar_right.stl", "バー右", 45, 92, 112), ("bar_left.stl", "バー左", 45, 128, 100)]
PARTS = [
    ("turret_right.stl", "台座 右", (0, 45, 90, 135, 180, 225, 270, 315)),
    ("turret_left.stl", "台座 左", (0, 45, 90, 135, 180, 225, 270, 315)),
    ("center_splice.stl", "連結プレート", (0, 45, 90, 135)),
] + [("cable_clip.stl", "クリップ", (0, 45, 90, 135))] * 4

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

from shapely import affinity

def base_fp(fname):
    m = placed(fname, 0, 0, 0)
    return m, footprint(m).simplify(0.2)

def pack(parts, step=2.0, preset=()):
    """1枚のプレートに順に詰める。入らない部品は返す"""
    bedpoly = sbox(GAP, GAP, BED - GAP, BED - GAP)
    done, left = [], []
    for fname, label, rot, gx, gy in preset:
        m0, f0 = base_fp(fname)
        f = affinity.translate(affinity.rotate(f0, rot, origin=(0, 0)), gx, gy)
        assert bedpoly.contains(f) and all(f.distance(q) >= GAP for _, _, q in done)
        done.append((label, placed(fname, rot, gx, gy), f))
    for fname, label, rots in parts:
        m0, f0 = base_fp(fname)
        hit = None
        for rot in rots:
            fr = affinity.rotate(f0, rot, origin=(0, 0))
            for gx in np.arange(10, 211, step):
                for gy in np.arange(10, 211, step):
                    f = affinity.translate(fr, gx, gy)
                    if bedpoly.contains(f) and all(f.distance(q) >= GAP for _, _, q in done):
                        hit = (rot, gx, gy, f); break
                if hit: break
            if hit: break
        if hit:
            rot, gx, gy, f = hit
            done.append((label, placed(fname, rot, gx, gy), f))
        else:
            left.append((fname, label, rots))
    return done, left

def draw(plate, done, fp):
    fig, ax = plt.subplots(figsize=(5, 5), dpi=120)
    ax.add_patch(plt.Rectangle((0, 0), BED, BED, fill=False, lw=1, ec="#888"))
    for label, _, p in done:
        for g in getattr(p, "geoms", [p]):
            x, y = g.exterior.xy
            ax.fill(x, y, fc="#9FE1CB", ec="#0F6E56", lw=0.8)
        c = p.representative_point()
        ax.text(c.x, c.y, label, ha="center", va="center", fontsize=8, fontproperties=fp)
    ax.set_xlim(-5, BED + 5); ax.set_ylim(-5, BED + 5); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(f"{plate}  (220×220mm)", fontproperties=fp)
    plt.tight_layout(); plt.savefig(os.path.join(HERE, f"{plate}.png")); plt.close()

if __name__ == "__main__":
    fp = jp_font()
    todo, n = PARTS, 0
    while todo:
        n += 1
        done, todo = pack(todo, preset=PRESET if n == 1 else ())
        assert done, "配置できない部品があります"
        plate = f"plate{n}"
        write_3mf(os.path.join(HERE, f"{plate}.3mf"), [(f"{l}", m) for l, m, _ in done])
        draw(plate, done, fp)
        print(plate, [l for l, _, _ in done])
