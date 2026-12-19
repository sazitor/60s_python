# 機体テスト：2機に同じテストをかけて、数字を results_tests.json に書く
#   python tests.py            → 2機とも
#   python tests.py rival      → 1機だけ
# テスト：1 静止（5秒立っていられるか）/ 2 直進（最高速・3m までの時間・まっすぐ進むか）/ 3 その場旋回 / 4 急停止 / 5 壁押し（押す力）
import sys, json, math, os
import numpy as np
import mujoco
from sim import build, Robot, settle, load_proxy, DT, G, MU_WHEEL, MU_BODY, DRIVE_G, HERE

def run(m, d, sec, fn=None):
    n = int(sec / DT)
    for i in range(n):
        if fn: fn(i * DT)
        mujoco.mj_step(m, d)

def new(P, wall_y=None, y0=0.0):
    m, d, _ = build([('A', P, (0, y0), 0)], wall_y=wall_y)
    mujoco.mj_forward(m, d)
    r = Robot(m, d, 'A', P); return m, d, r

def t1_static(P):
    m, d, r = new(P); settle(m, d, [r], 0.5)
    p0 = r.pos; tmax = 0; fell = False
    def f(t):
        nonlocal tmax, fell
        tmax = max(tmax, r.tilt_deg); fell |= r.fallen()
    run(m, d, 5.0, f)
    moved = float(np.linalg.norm((r.pos - p0)[:2]))
    return {'pass': (not fell) and tmax < 2 and moved < 0.02, 'max_tilt_deg': round(tmax, 2), 'moved_m': round(moved, 4)}

def t2_dash(P):
    m, d, r = new(P); settle(m, d, [r], 0.5)
    p0 = r.pos; t3 = None; vmax = 0; tmax = 0; fell = False; h0 = r.heading_deg
    def f(t):
        nonlocal t3, vmax, tmax, fell
        r.drive(1, 1)
        dist = float(np.dot((r.pos - p0)[:2], [0, -1]))
        if t3 is None and dist >= 3.0: t3 = t
        vmax = max(vmax, float(-r.vel[1])); tmax = max(tmax, r.tilt_deg); fell |= r.fallen()
    run(m, d, 4.0, f)
    side = abs(float(r.pos[0] - p0[0]))
    return {'pass': (not fell) and t3 is not None, 'time_to_3m_s': None if t3 is None else round(t3, 2), 'top_speed_mps': round(vmax, 2),
            'top_speed_kmh': round(vmax * 3.6, 1), 'max_tilt_deg': round(tmax, 2), 'side_drift_m': round(side, 3),
            'heading_change_deg': round(abs(r.heading_deg - h0), 2)}

def t3_turn(P):
    m, d, r = new(P); settle(m, d, [r], 0.5)
    tmax = 0; fell = False; acc = 0.0; last = r.heading_deg
    def f(t):
        nonlocal tmax, fell, acc, last
        r.drive(1, -1)             # 左を前・右を後ろ → 右回り
        h = r.heading_deg; dh = (h - last + 180) % 360 - 180; acc += dh; last = h
        tmax = max(tmax, r.tilt_deg); fell |= r.fallen()
    p0 = r.pos
    run(m, d, 3.0, f)
    return {'pass': not fell, 'turned_deg_in_3s': round(abs(acc), 1), 'deg_per_s': round(abs(acc) / 3, 1), 'max_tilt_deg': round(tmax, 2),
            'center_drift_m': round(float(np.linalg.norm((r.pos - p0)[:2])), 3)}

def t4_stop(P):
    m, d, r = new(P); settle(m, d, [r], 0.5)
    run(m, d, 3.0, lambda t: r.drive(1, 1))
    v0 = float(-r.vel[1]); p0 = r.pos; tmax = 0; fell = False
    def f(t):
        nonlocal tmax, fell
        r.drive(0, 0); tmax = max(tmax, r.tilt_deg); fell |= r.fallen()
    run(m, d, 3.0, f)
    return {'pass': not fell, 'speed_before_mps': round(v0, 2), 'stop_distance_m': round(float(-(r.pos - p0)[1]), 2), 'max_tilt_deg': round(tmax, 2)}

def t5_push(P):
    # 機体の一番前（-Y 側）から 0.3m 先に、動かない壁を置いて、全力で押す
    front = min(b['pos'][1] - max(b['half']) for b in P['boxes'] if b['pos'][2] > 0.6)
    wall_y = front - 0.3 - 0.2
    m, d, r = new(P, wall_y=wall_y); settle(m, d, [r], 0.5)
    wid = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, 'wall')
    fs = []; tmax = 0; fell = False
    def f(t):
        nonlocal tmax, fell
        r.drive(1, 1); tmax = max(tmax, r.tilt_deg); fell |= r.fallen()
        if t > 2.0:
            tot = 0.0
            for i, c in enumerate(d.contact[:d.ncon]):
                if wid in (c.geom1, c.geom2):
                    f6 = np.zeros(6); mujoco.mj_contactForce(m, d, i, f6)
                    n = c.frame[:3]; tot += abs(f6[0] * n[1])          # 壁に垂直（Y方向）の成分
            fs.append(tot)
    run(m, d, 3.0, f)
    F = float(np.mean(fs)) if fs else 0.0
    return {'pass': not fell and F > 0, 'push_force_N': round(F), 'push_force_per_weight': round(F / (P['mass'] * G), 3), 'max_tilt_deg': round(tmax, 2)}

TESTS = [('1_静止', t1_static), ('2_直進', t2_dash), ('3_旋回', t3_turn), ('4_急停止', t4_stop), ('5_壁押し', t5_push)]

def main(names):
    out = {'settings': {'dt_s': DT, 'mu_wheel': MU_WHEEL, 'mu_body': MU_BODY, 'drive_force_limit': '%.1f × 重さ × g' % DRIVE_G, 'engine': 'MuJoCo %s' % mujoco.__version__}}
    for nm in names:
        P = load_proxy(nm)
        res = {'mass_kg': round(P['mass']), 'com_height_m': round(P['com'][2], 2), 'height_m': round(P['height'], 2), 'vmax_setting_mps': P['drive']['vmax']}
        for k, fn in TESTS:
            res[k] = fn(P); print(P['title'], k, res[k], flush=True)
        res['all_pass'] = all(res[k]['pass'] for k, _ in TESTS)
        out[nm] = res
    path = os.path.join(HERE, 'results_tests.json')
    old = json.load(open(path)) if os.path.exists(path) else {}
    old.update(out); json.dump(old, open(path, 'w'), ensure_ascii=False, indent=1)

if __name__ == '__main__':
    main(sys.argv[1:] or ['heavy', 'rival'])
