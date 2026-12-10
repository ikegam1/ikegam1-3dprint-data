"""印刷プレート(3MF): plate1=中央4部品+ミラー台2個, plate2=翼4部品 (AD5M 220x220, 部品間6mm以上)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "laser-gauge-3p5m", "v2.0"))
import make_plates as mp
mp.HERE = HERE; mp.GAP = 6.0
ROTS = (0, 90, 45, 135, 180, 270, 225, 315)
GROUPS = {
    "plate1_CENTER_MIRROR": [("P04.stl", "P04"), ("P03.stl", "P03"), ("P06.stl", "P06"), ("P05.stl", "P05"),
                             ("CARRIER_B_for_P03.stl", "ミラー台B"), ("CARRIER_C_for_P06.stl", "ミラー台C")],
    "plate2_WINGS": [("P02.stl", "P02"), ("P07.stl", "P07"), ("P01.stl", "P01"), ("P08.stl", "P08")],
}
fp = mp.jp_font()
for plate, items in GROUPS.items():
    done, todo = mp.pack([(f, l, ROTS) for f, l in items], step=3.0)
    assert done and not todo, (plate, todo)
    mp.write_3mf(os.path.join(HERE, f"{plate}.3mf"), [(l, m) for l, m, _ in done])
    mp.draw(plate, done, fp)
    print(plate, [l for l, _, _ in done])
