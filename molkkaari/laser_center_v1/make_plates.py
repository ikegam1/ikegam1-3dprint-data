"""印刷用3MFを作る (Adventurer 5M 220x220)
plate1_TEST.3mf : 先に試すテスト片
plate2_BARS.3mf : レーザー付き中央バー2本(斜めに平行配置、間隔3mm以上)
"""
import os, sys, math, numpy as np, trimesh
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "laser-gauge-3p5m", "v2.0"))
import make_plates as mp

def centered(f, dx=0.0, dy=0.0):
    m = trimesh.load(os.path.join(HERE, f))
    m.apply_translation(-m.bounds.mean(axis=0) * [1, 1, 0] - [0, 0, m.bounds[0][2]])
    m.apply_translation([110 + dx, 110 + dy, 0])
    return m

s = -15 / math.sqrt(2)
plates = {
    "plate1_TEST.3mf": [("テスト片", centered("TEST_LASER_END_95mm.stl"))],
    "plate2_BARS.3mf": [("中央左(レーザー付き)", centered("LASER_02_CENTER_LEFT_ROOF_DOWN.stl", s, s)),
                        ("中央右(レーザー付き)", centered("LASER_03_CENTER_RIGHT_ROOF_DOWN.stl", -s, -s))],
}
for name, parts in plates.items():
    for _, m in parts:
        assert (m.bounds[0] >= 0).all() and (m.bounds[1] <= 220).all(), name
    if len(parts) == 2:
        assert mp.footprint(parts[0][1]).distance(mp.footprint(parts[1][1])) >= 3.0
    mp.write_3mf(os.path.join(HERE, name), parts)
    print(name, "ok")
