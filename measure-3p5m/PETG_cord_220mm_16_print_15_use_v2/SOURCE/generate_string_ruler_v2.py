#!/usr/bin/env python3
"""Cord-connected Mölkky measure v2.
Print 15 plain + 1 arrow plates, each EXACTLY 220mm.
Use 14 plain + 1 arrow = 15 plates; 1 plain spare.
15 * 220mm = 3300mm rigid; adjust 14 string gaps to total 200mm.
Gap average 200/14 = 14.285714mm is guidance only, NOT fixed by CAD.
Actual length after tying must be verified at 3500mm on a tape.
"""
from pathlib import Path
import numpy as np, math, shutil, zipfile, json
import cadquery as cq
from cadquery import exporters
import trimesh
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPLPolygon, Circle

root=Path(__file__).resolve().parents[1]
for folder in ['STL_PRINT','STEP_EDITABLE','SOURCE','PREVIEW','QA']:(root/folder).mkdir(parents=True,exist_ok=True)

PRINT_REGULAR=15
PRINT_ARROW=1
USE_REGULAR=14
USE_ARROW=1
USE_TOTAL=USE_REGULAR+USE_ARROW
CONNECTIONS=USE_TOTAL-1
TOTAL=3500.0
L=220.0
RIGID_TOTAL=USE_TOTAL*L
CORD_GAP_TOTAL=TOTAL-RIGID_TOTAL
GUIDE_GAP=CORD_GAP_TOTAL/CONNECTIONS
assert PRINT_REGULAR+PRINT_ARROW==16 and USE_TOTAL==15 and CORD_GAP_TOTAL==200
MAIN_W=9.0
END_W=10.0
ARROW_W=10.4
BODY_Z=2.0
END_Z=2.8
HOLE_DIAM=3.8
HOLE_X=9.0
ARROW_HOLE_FROM_TIP=21.0

# End is widened slightly in its parent plate, with absolutely no add-on rings.
def outline(arrow=False):
    if not arrow:
        return [(0,-4.0),(2,-5.0),(15,-5.0),(23,-4.5),(L-23,-4.5),
                (L-15,-5.0),(L-2,-5.0),(L,-4.0),
                (L,4.0),(L-2,5.0),(L-15,5.0),(L-23,4.5),(23,4.5),
                (15,5.0),(2,5.0),(0,4.0)]
    # Arrowed LAST plate. Only the final 13mm differs. Shaft width remains <=10mm.
    return [(0,-4.0),(2,-5.0),(15,-5.0),(23,-4.5),(L-29,-4.5),
            (L-17,-4.5),(L-15,-3.4),(L-15.6,-5.2),(L-12.6,-5.2),
            (L,-.5),(L,.5),(L-12.6,5.2),(L-15.6,5.2),(L-15,3.4),
            (L-17,4.5),(L-29,4.5),(23,4.5),(15,5.0),(2,5.0),(0,4.0)]


def make_plate(arrow=False):
    coords=outline(arrow)
    shape=cq.Workplane('XY').polyline(coords).close()
    baseline=shape.extrude(BODY_Z).val()
    envelope=cq.Workplane('XY').polyline(coords).close().extrude(END_Z+.05).val()
    # Continuous thickened parent plate (only z thickness grows near the holes).
    # The ramp avoids a sharp step in the load-bearing region.
    def xzpad(points):
        p=cq.Workplane('XZ',origin=(0,9,0)).polyline(points).close().extrude(18).val()
        return p.intersect(envelope)
    p1=xzpad([(0,BODY_Z),(24,BODY_Z),(17,END_Z),(0,END_Z)])
    p2=xzpad([(L-24,BODY_Z),(L,BODY_Z),(L,END_Z),(L-17,END_Z)])
    body=baseline.fuse(p1).fuse(p2).clean()
    holes=[HOLE_X, L-ARROW_HOLE_FROM_TIP if arrow else L-HOLE_X]
    for x in holes:
        cut=cq.Workplane('XY').center(x,0).circle(HOLE_DIAM/2).extrude(END_Z+2).translate((0,0,-1)).val()
        body=body.cut(cut).clean()
    assert body.isValid() and len(body.Solids())==1
    return body,holes

regular,rholes=make_plate(False)
arrow,aholes=make_plate(True)

# CAD STEP shapes remain unrotated for editing.
for name,shape in [('regular_exact_220mm.step',regular),('arrow_exact_220mm.step',arrow)]:
    exporters.export(shape,str(root/'STEP_EDITABLE'/name),exportType='STEP')

# 45 degree build layout for stable margins on a 220 x 220mm bed.
def placed(shape,shift=0):
    # local perpendicular displacement before applying common 45 degree rotation
    return shape.translate((0,shift,0)).rotate((0,0,0),(0,0,1),45)

def centered(items):
    compound=cq.Compound.makeCompound(items)
    box=compound.BoundingBox()
    return compound.translate((110-(box.xmin+box.xmax)/2,110-(box.ymin+box.ymax)/2,-box.zmin))

# Four parallel strips separated by a 20 mm pitch (>=10 mm edge-to-edge).
PITCH=20.0
batch4=centered([placed(regular,i*PITCH) for i in range(4)])
lastbatch=centered([placed(regular,i*PITCH) for i in range(3)]+[placed(arrow,3*PITCH)])
regular_single=centered([placed(regular)])
arrow_single=centered([placed(arrow)])
model_list=[
 ('01_regular_ONE_print_ready.stl', regular_single,1),
 ('02_arrow_ONE_print_ready.stl', arrow_single,1),
 ('03_BUNDLE_4_REGULAR_print_3_times.stl',batch4,4),
 ('04_FINAL_3_REGULAR_1_ARROW_print_once.stl',lastbatch,4),
]
qa=[]
for filename,model,expected in model_list:
    path=root/'STL_PRINT'/filename
    exporters.export(model,str(path),tolerance=.03,angularTolerance=.1)
    mesh=trimesh.load_mesh(path,force='mesh')
    pieces=mesh.split(only_watertight=False)
    assert len(pieces)==expected,(filename,len(pieces),expected)
    assert all(p.is_watertight for p in pieces)
    assert all(abs(float(p.bounds[0,2]))<0.02 for p in pieces)
    assert mesh.bounds[0,0]>5 and mesh.bounds[1,0]<215 and mesh.bounds[0,1]>5 and mesh.bounds[1,1]<215
    min_margin=min(float(mesh.bounds[0,0]), float(mesh.bounds[0,1]),220-float(mesh.bounds[1,0]),220-float(mesh.bounds[1,1]))
    qa.append({'file':filename,'separate_plates':len(pieces),'xyz_size_mm':[round(float(t),3) for t in mesh.extents],
               'min_bed_edge_margin_mm':round(min_margin,2),'watertight':True,'all_on_build_plate':True,
               'bytes':path.stat().st_size,'parts_volumes_mm3':[round(float(p.volume),2) for p in pieces]})

# Through-hole geometric validation in the original solids: full Z ray at x,hole cuts should miss geometry.
for part,centers in [(regular,rholes),(arrow,aholes)]:
    for x in centers:
        probe=cq.Workplane('XY').center(x,0).circle(1.55).extrude(4).translate((0,0,-.5)).val()
        assert part.intersect(probe).Volume()<1e-6

# Preview from actual STL exported print geometry and native exact outline profiles.
fig,axs=plt.subplots(1,2,figsize=(14,5.8),layout='constrained')
for ax,(name,coords,holes) in zip(axs,[('Standard plate (15 copies)',outline(False),rholes),('Arrow plate (1 copy)',outline(True),aholes)]):
    # Long strip full-length preview with inset close-ups below in second figure
    ax.add_patch(MPLPolygon(coords,facecolor='#7caabd',edgecolor='#19445b',lw=1.0))
    for x in holes:ax.add_patch(Circle((x,0),HOLE_DIAM/2,facecolor='white',edgecolor='#19445b',lw=.7))
    ax.set_xlim(-3,L+3);ax.set_ylim(-13,13);ax.set_aspect('equal', adjustable='box')
    ax.set_title(name,fontsize=15);ax.set_xlabel('mm');ax.set_yticks([])
fig.suptitle(f'Print 16 x {L:.0f} mm; use 15 plates (3300 mm) + 14 adjustable cord gaps (200 mm total) = 3500 mm',fontsize=12)
fig.savefig(root/'PREVIEW'/'01_two_shapes_top.png',dpi=180,bbox_inches='tight');plt.close(fig)

fig,axs=plt.subplots(1,2,figsize=(12,5.2),layout='constrained')
for ax,(type_name,coords,holes) in zip(axs,[('Standard end',outline(False),rholes),('Arrow end',outline(True),aholes)]):
    ax.add_patch(MPLPolygon(coords,facecolor='#6cabc3',edgecolor='#224f63',lw=1.5))
    for x in holes:ax.add_patch(Circle((x,0),HOLE_DIAM/2,facecolor='white',edgecolor='#224f63',lw=.9))
    ax.set(xlim=(L-32,L+2),ylim=(-11,11),title=type_name);ax.set_aspect('equal');ax.grid(alpha=.15)
    ax.set_xlabel('mm')
fig.savefig(root/'PREVIEW'/'02_end_hole_and_arrow_detail.png',dpi=170,bbox_inches='tight');plt.close(fig)

# Actual 4-per-bed print layout from triangle mesh XY projections.
from matplotlib.collections import PolyCollection
fig,axs=plt.subplots(1,2,figsize=(12,6),layout='constrained')
for ax,(filename,title) in zip(axs,[(model_list[2][0],'Print 3 times: 4 plain'),(model_list[3][0],'Print once: 3 plain + 1 arrow')]):
    mesh=trimesh.load_mesh(root/'STL_PRINT'/filename,force='mesh')
    top=mesh.face_normals[:,2]>0.3
    triangles=mesh.triangles[top][:,:,:2]
    col=PolyCollection(triangles,facecolors='#80b2ca',edgecolors='none',alpha=.9)
    ax.add_collection(col)
    ax.set_xlim(0,220);ax.set_ylim(0,220);ax.set_aspect('equal');ax.grid(alpha=.15)
    ax.set_title(title,fontsize=13)
    ax.set_xlabel('X, mm');ax.set_ylabel('Y, mm')
fig.suptitle('Adventurer 5M bed layout, 220 × 220 mm',fontsize=15)
fig.savefig(root/'PREVIEW'/'03_four_per_bed_stl_layout.png',dpi=165,bbox_inches='tight');plt.close(fig)

report={'device':'Flashforge Adventurer 5M','material':'PETG','nozzle_mm':.4,
        'plate_count_regular_printed':PRINT_REGULAR,'plate_count_arrow_printed':PRINT_ARROW,'plates_total_printed':16,
        'plate_count_regular_used':USE_REGULAR,'plate_count_arrow_used':USE_ARROW,'plates_total_used':USE_TOTAL,
        'spare_regular_plates':PRINT_REGULAR-USE_REGULAR,'part_length_mm':L,
        'rigid_material_total_used_mm':RIGID_TOTAL,'cord_gap_total_target_mm':CORD_GAP_TOTAL,
        'cord_connections':CONNECTIONS,'average_gap_guide_mm':GUIDE_GAP,
        'gap_in_STL_is_fixed':False,'straight_assy_target_length_mm':TOTAL,
        'string_gap_cannot_be_guaranteed_from_STL':True,'physical_calibration_required':True,
        'body_width_mm':MAIN_W,'end_max_width_mm':END_W,'arrow_max_width_mm':ARROW_W,
        'main_thickness_mm':BODY_Z,'hole_end_thickness_mm':END_Z,
        'hole_diameter_mm':HOLE_DIAM,'typical_cord_diameter_mm':'1.5–2.0',
        'first_hole_offset_mm':HOLE_X,'second_hole_offset_regular_mm':HOLE_X,
        'second_hole_offset_arrow_mm':ARROW_HOLE_FROM_TIP,
        'support':'OFF; none modeled','build_plate_mm':[220,220],
        'large_models':qa,'mechanical_strength_tested':False,
        'main_warning':'Print 16 exact 220mm plates, use 15 including arrow. Cord gaps adjustable: total 200mm over 14 gaps. Actual 3500mm requires tape calibration after tying.'}
(root/'QA'/'dimensions_and_geometry.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')

readme=f'''# モルッカーリ用・紐でつなぐ3.5m計測器 v2（PETG・0.4mm）

## 印刷枚数と使用枚数（重要）
- **1枚の全長は220.000mm、通常板15枚＋矢印板1枚＝16枚を印刷**。
- 実際には**通常板14枚＋矢印板1枚＝15枚を使用**。残りの通常板1枚は予備。
- 全ての板の両端には径3.8mmの穴。紐の結び方や板端の隙間はCADで決めません。

## 3,500mmにする長さの計算
- 板の合計長：**15×220 = 3,300mm**。
- 板同士の結び目：15枚なので**14か所**。
- 全長3,500mmにするため、**14か所の板端間の隙間の合計を200mm**に調整します。
- 均等にする場合の参考値：**200÷14 = {GUIDE_GAP:.3f}mm／か所**。均等である必要はありません。
- 実測は、根元板の端から矢印板の先端まで。弛まず軽く張って巻尺で調整してください。
- 穴と穴の間の紐長は「板端間隔」に穴の位置分が加わります。**紐そのものを14.29mmに切るという意味ではありません。**

## 板形状
- 直線板：全長220mm、中央幅9mm、穴周囲最大幅10mm。
- 矢印板：**先端の矢印を含めて全長220mm**、矢印部最大幅10.4mm。
- 板厚：中央2.0mm、穴のある両端2.8mm。平置きでサポート不要。
- 貫通穴の直径3.8mm。通常板は端から9mm、矢印板は矢印先端から21mm。
- 推奨紐は径1.5～2.0mm。ただし結び方、結び目サイズに合わせて選択してください。

## 印刷順序（全16枚、4回）
1. `STL_PRINT/03_BUNDLE_4_REGULAR_print_3_times.stl` を**3回**印刷して通常板12枚。
2. `STL_PRINT/04_FINAL_3_REGULAR_1_ARROW_print_once.stl` を**1回**印刷して通常板3枚＋矢印板1枚。
3. できた通常板15枚から14枚選び、矢印板1枚を繋ぎます。残る通常板1枚は予備。

STLはすべて**45度斜め配置済み**です。Adventurer 5Mの220×220mmベッド内へ収まるよう検査しています。4枚は互いに離れて印刷します。

## PETG 印刷初期条件
- Flashforge Adventurer 5M／PETG／0.4mmノズル／積層0.20mm。
- 外周3～4周、インフィル40～60%、初層15～20mm/s、外壁30mm/s程度。
- 温度は使用するPETGの実績プロファイル優先、スライサーサポートOFF。
- 100%のまま読み込み。4枚セットを勝手に分離・再配置しないでください。

## 実物での確認
- 板15枚を繋いだら、**板端同士の隙間の合計200mm**となるよう調整。
- 最後に根元の端から矢印先端まで、軽く張った状態で実測3,500mmに合わせてください。
- 紐の結び目が板端から抜けないこと、引っ張ったとき穴が欠けないこと、折り畳み収納できることを現物で確認してください。
- このSTLは寸法とメッシュ検査済みですが、実物PETGの耐久性・収納・計測誤差は未検証です。
'''
(root/'README_印刷と組み立て.md').write_text(readme,encoding='utf-8')

# Save runnable source itself in package.
dest_source=root/'SOURCE'/'generate_string_ruler_v2.py'
if Path(__file__).resolve()!=dest_source.resolve():shutil.copyfile(__file__,dest_source)

for zpath,all_files in [(root.parent/'molkkaari_cord_3500mm_220mm_v2_PRINT_STLs.zip',False),
                        (root.parent/'molkkaari_cord_3500mm_220mm_v2_FULL_CAD.zip',True)]:
    with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED,compresslevel=7) as z:
        for p in sorted(root.rglob('*')):
            if p.is_file() and (all_files or p.relative_to(root).parts[0] in ['STL_PRINT','PREVIEW','QA'] or p.name.startswith('README_')):
                z.write(p,p.relative_to(root))
    with zipfile.ZipFile(zpath) as z:
        assert z.testzip() is None
    print('saved',zpath,zpath.stat().st_size,'bytes')
print('QA',json.dumps(report,ensure_ascii=False,indent=2))
