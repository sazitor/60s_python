# 物理シミュレーション本体（MuJoCo）。機体は「当たり判定の箱をまとめた1つの剛体」＋「足裏の車輪（モーター付き）」
# 進む・曲がる・押す力は、車輪と地面の摩擦だけで生まれる（外から機体を押す力は使わない）
import json, math, os
import numpy as np
import mujoco

HERE = os.path.dirname(os.path.abspath(__file__))
G = 9.81
DT = 0.002            # 1ステップ 2ms（500Hz）
MU_WHEEL = 0.9        # 車輪と床の摩擦係数
MU_BODY = 0.5         # 機体どうし・機体と床の摩擦係数
DRIVE_G = 1.0         # モーターが出せる駆動力の合計 = DRIVE_G × 重さ × g（摩擦の上限 MU_WHEEL より少し大きい＝空転もできる）

def load_proxy(name):
    return json.load(open(os.path.join(HERE, 'proxy_%s.json' % name)))

def _robot_xml(tag, P, pos, yaw_deg, rgba):
    x, y = pos
    lines = ['<body name="%s" pos="%g %g 0" euler="0 0 %g">' % (tag, x, y, yaw_deg), '<freejoint name="%s_free"/>' % tag]
    for i, b in enumerate(P['boxes']):
        lines.append('<geom name="%s_b%d" type="box" pos="%g %g %g" quat="%g %g %g %g" size="%g %g %g" mass="%g" rgba="%s" '
                     'friction="%g 0.005 0.0001" class="body"/>' % (tag, i, *b['pos'], *b['quat'], *[max(h, 0.005) for h in b['half']], b['mass'], rgba, MU_BODY))
    drv = [w for w in P['wheels'] if w.get('kind', 'drive') == 'drive']
    n = len(drv)
    tau = DRIVE_G * P['mass'] * G * drv[0]['r'] / n          # モーター付き車輪1個あたりの最大トルク
    for i, w in enumerate(P['wheels']):
        if w.get('kind', 'drive') == 'ball':     # ボール車輪：球の関節で自由に転がる（モーター無し）
            lines.append('<body name="%s_w%d" pos="%g %g %g"><joint name="%s_wj%d" type="ball" damping="0.2"/>'
                         '<geom type="sphere" size="%g" mass="15" friction="%g 0.005 0.0001" rgba="0.1 0.1 0.1 1" class="wheel"/></body>'
                         % (tag, i, *w['pos'], tag, i, w['r'], MU_WHEEL))
            continue
        lines.append('<body name="%s_w%d" pos="%g %g %g"><joint name="%s_wj%d" type="hinge" axis="1 0 0" damping="0.5"/>'
                     '<geom type="cylinder" size="%g %g" euler="0 90 0" mass="25" friction="%g 0.005 0.0001" rgba="0.1 0.1 0.1 1" class="wheel"/></body>'
                     % (tag, i, *w['pos'], tag, i, w['r'], w['w'] / 2, MU_WHEEL))
    lines.append('</body>')
    acts = ['<velocity name="%s_m%d" joint="%s_wj%d" kv="%g" forcerange="%g %g" ctrlrange="-200 200"/>'
            % (tag, i, tag, i, tau * 8, -tau, tau) for i, w in enumerate(P['wheels']) if w.get('kind', 'drive') == 'drive']
    return '\n'.join(lines), '\n'.join(acts)

def build(robots, ring_r=None, wall_y=None):
    """robots: [(tag, proxy, (x,y), yaw_deg)]。前は -Y なので yaw=0 で -Y 向き"""
    bodies, acts = [], []
    cols = ['0.9 0.5 0.1 1', '0.1 0.7 0.8 1']
    for k, (tag, P, pos, yaw) in enumerate(robots):
        b, a = _robot_xml(tag, P, pos, yaw, cols[k % 2]); bodies.append(b); acts.append(a)
    wall = ''
    if wall_y is not None:
        wall = '<geom name="wall" type="box" pos="0 %g 2" size="4 0.2 2" rgba="0.5 0.5 0.5 1" friction="%g 0.005 0.0001"/>' % (wall_y, MU_BODY)
    xml = f'''<mujoco model="sumo">
<option timestep="{DT}" gravity="0 0 -{G}" integrator="implicitfast" cone="elliptic" impratio="10"/>
<default><default class="body"><geom contype="1" conaffinity="1" condim="3"/></default>
<default class="wheel"><geom contype="1" conaffinity="1" condim="3"/></default></default>
<worldbody><geom name="floor" type="plane" size="40 40 0.1" friction="{MU_WHEEL} 0.005 0.0001" rgba="0.6 0.5 0.4 1"/>{wall}
{''.join(bodies)}</worldbody><actuator>{''.join(acts)}</actuator></mujoco>'''
    m = mujoco.MjModel.from_xml_string(xml)
    return m, mujoco.MjData(m), xml


class Robot:
    """シミュレーション中の機体1台：位置・向き・傾き・転倒の判定と、左右の車輪への指令"""
    def __init__(self, m, d, tag, P):
        self.m, self.d, self.tag, self.P = m, d, tag, P
        self.bid = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, tag)
        dw = [(i, w) for i, w in enumerate(P['wheels']) if w.get('kind', 'drive') == 'drive']
        self.side = [w['side'] for i, w in dw]
        self.act = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_ACTUATOR, '%s_m%d' % (tag, i)) for i, w in dw]
        self.r = dw[0][1]['r']; self.vmax = P['drive']['vmax']; self.amax = P['drive']['accel_max']
        self.cmd = {'L': 0.0, 'R': 0.0}      # いまモーターに出している周速 m/s（加速度の上限で少しずつ変わる）
        # 足（foot_*）の箱は床に触れてもよい。それ以外の箱が床に触れたら「倒れた」
        self.box_geoms = set(i for i in range(m.ngeom) if m.geom_bodyid[i] == self.bid and not P['boxes'][self._bidx(i)]['foot'])
        self.floor = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, 'floor')
    @property
    def pos(self): return self.d.xpos[self.bid].copy()
    @property
    def com(self): return self.d.xipos[self.bid].copy()
    @property
    def R(self): return self.d.xmat[self.bid].reshape(3, 3)
    @property
    def forward(self):   # 機体の前（ローカル -Y）を水平面に落とした向き
        f = -self.R[:, 1]; f = f[:2]; return f / (np.linalg.norm(f) + 1e-9)
    @property
    def heading_deg(self):
        f = self.forward; return math.degrees(math.atan2(f[1], f[0]))
    @property
    def tilt_deg(self):
        return math.degrees(math.acos(max(-1, min(1, self.R[2, 2]))))
    @property
    def vel(self):
        v = np.zeros(6); mujoco.mj_objectVelocity(self.m, self.d, mujoco.mjtObj.mjOBJ_BODY, self.bid, v, 0); return v[3:]
    def body_on_floor(self):
        for c in self.d.contact[:self.d.ncon]:
            g1, g2 = c.geom1, c.geom2
            if (g1 == self.floor and g2 in self.box_geoms) or (g2 == self.floor and g1 in self.box_geoms): return True
        return False
    def fallen(self):
        return self.body_on_floor() or self.tilt_deg > 45
    def _bidx(self, gid):
        return int(mujoco.mj_id2name(self.m, mujoco.mjtObj.mjOBJ_GEOM, gid).split('_b')[-1])
    def drive(self, left, right):
        """left/right：-1〜1（車輪の周速の上限に対する割合）。1ステップに1回呼ぶ。指令は加速度の上限で少しずつ追いかける"""
        step = self.amax * DT
        for k, u in (('L', left), ('R', right)):
            want = max(-1, min(1, u)) * self.vmax
            self.cmd[k] += max(-step, min(step, want - self.cmd[k]))
        for a, s in zip(self.act, self.side):
            self.d.ctrl[a] = self.cmd[s] / self.r


def settle(m, d, robots, sec=1.0):
    for r in robots: r.drive(0, 0)
    for _ in range(int(sec / DT)): mujoco.mj_step(m, d)
