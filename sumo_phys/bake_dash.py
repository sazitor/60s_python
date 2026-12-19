# 組み上げ動画の最後に使う「滑走」を物理シミュレーションで計算し、30fps の位置と向きを traj_<機体>_dash.json に書く
# 指令（操縦）：GO 秒だけ全力で前へ → 止まれ。動きはすべて MuJoCo の計算結果（キーフレームで作った動きではない）
#   python bake_dash.py rival 1.5
import sys, json, os
import numpy as np
import mujoco
from sim import build, Robot, settle, load_proxy, DT, HERE

name = sys.argv[1] if len(sys.argv) > 1 else 'rival'
GO = float(sys.argv[2]) if len(sys.argv) > 2 else 1.5
SEC = 5.0
P = load_proxy(name)
m, d, _ = build([('A', P, (0, 0), 0)])
r = Robot(m, d, 'A', P)
settle(m, d, [r], 0.5)
p0 = r.pos.copy()
per = int(round(1 / 30 / DT))
frames = []; vmax = 0; tmax = 0; fell = False
for i in range(int(SEC / DT)):
    t = i * DT
    r.drive(1, 1) if t < GO else r.drive(0, 0)
    mujoco.mj_step(m, d)
    vmax = max(vmax, float(-r.vel[1])); tmax = max(tmax, r.tilt_deg); fell |= r.fallen()
    if i % per == 0:
        q = d.xquat[r.bid]
        frames.append({'p': [float(v) for v in (r.pos - p0)], 'q': [float(v) for v in q]})
out = {'name': name, 'go_s': GO, 'fps': 30, 'frames': frames, 'top_speed_mps': round(vmax, 2), 'distance_m': round(float(-(r.pos - p0)[1]), 2),
       'max_tilt_deg': round(tmax, 2), 'fell': fell, 'engine': 'MuJoCo %s' % mujoco.__version__}
json.dump(out, open(os.path.join(HERE, 'traj_%s_dash.json' % name), 'w'))
print('DASH', name, 'top %.2f m/s' % vmax, 'dist %.2f m' % out['distance_m'], 'tilt %.2f' % tmax, 'fell', fell, 'frames', len(frames))
