"""P01〜P08 を印刷プレート(3MF)に自動配置 (Adventurer 5M 220x220, 部品間6mm以上)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "laser-gauge-3p5m", "v2.0"))
import make_plates as mp
mp.HERE = HERE
mp.GAP = 6.0
ROTS = (0, 90, 45, 135, 180, 270, 225, 315)
NAMES = {1: "P01 左翼外", 2: "P02 左翼ヒンジ", 3: "P03 中央左(レーザー)", 4: "P04 中央左(連結)",
         5: "P05 中央右(連結)", 6: "P06 中央右(レーザー・ケーブル)", 7: "P07 右翼ヒンジ", 8: "P08 右翼外"}
GROUPS = {"plate1_CENTER_LASER": (4, 3, 6, 5), "plate2_WINGS": (2, 7, 1, 8)}
fp = mp.jp_font()
for plate, ids in GROUPS.items():
    done, todo = mp.pack([(f"P0{i}.stl", NAMES[i], ROTS) for i in ids], step=3.0)
    assert done and not todo, plate
    mp.write_3mf(os.path.join(HERE, f"{plate}.3mf"), [(l, m) for l, m, _ in done])
    mp.draw(plate, [(l.split(" ")[0], m, f) for l, m, f in done], fp)
    print(plate, [l for l, _, _ in done])
