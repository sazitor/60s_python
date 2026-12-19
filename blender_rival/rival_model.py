# ライバル機：軽くて速い細身の二足メカ。足裏の車輪で滑って進む（ローラーダッシュ）
# build(pose) で機体を作り、部品グループの辞書を返す。組み上げ動画（rival.py）と物理テスト（../sumo_phys）の両方から使う
# 向き：前は -Y、上は +Z、地面は Z=0（重作業メカ mecha.py と同じ）
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'blender_mecha'))
import bpy
from mathutils import Vector, Euler
from kit import mat, hexc, box, cyl, sph

FRAME, SILV, ARMOR, TEAL, CAB, TIRE = '#1C1E22', '#AEB6C0', '#E6EAEE', '#14AFC0', '#26282C', '#16181B'
LAMP_ON, OFF = '#7FF6FF', '#22282A'

def lamp(name):
    m = bpy.data.materials.new(name); m.diffuse_color = (*hexc(OFF), 1); return m

def with_mat(o, m):
    o.data.materials.clear(); o.data.materials.append(m); return o

def seg(p1, p2, w, d, col, bevel=0.02):
    p1, p2 = Vector(p1), Vector(p2); v = p2 - p1
    o = box((p1 + p2) / 2, (w, d, v.length), col, bevel)
    o.rotation_euler = Vector((0, 0, 1)).rotation_difference(v.normalized()).to_euler(); return o

def rod(p1, p2, r, col, verts=16):
    p1, p2 = Vector(p1), Vector(p2); v = p2 - p1
    o = cyl((p1 + p2) / 2, r, v.length, col, verts)
    o.rotation_euler = Vector((0, 0, 1)).rotation_difference(v.normalized()).to_euler(); return o

def pin(p, r, d, col):   # 横向き（X軸）の関節ピン
    return cyl(p, r, d, col, 20, rot=(0, math.radians(90), 0))

# 足裏の車輪（片足4個）。物理テストでも同じ位置・半径を使う
WHEEL_R = 0.10
WHEEL_W = 0.12
WHEEL_Y = (-0.58, -0.22, 0.14, 0.46)
WHEEL_KIND = ('ball', 'drive', 'drive', 'ball')   # 前後はどの向きにも転がるボール車輪（モーター無し）、真ん中2個がモーター付き
FOOT_X = 0.42
ACCEL_MAX = 2.0      # 加速度の上限 m/s2（指令を少しずつ上げ下げする）
VMAX = 4.5           # 車輪の周速の上限 m/s


class Rival:
    def __init__(self):
        self.G = {}          # name -> {'e','objs','t','home','rot'}
        self.ORDER = []      # 組み上げ順（t があるものだけ）
        self.root = bpy.data.objects.new('R_ROOT', None); bpy.context.collection.objects.link(self.root)
        self.upper = bpy.data.objects.new('R_UPPER', None); bpy.context.collection.objects.link(self.upper)
        self.upper.parent = self.root
        self.M_VIS, self.M_CORE = lamp('r_vis'), lamp('r_core')

    def group(self, name, objs, pivot=None, parent=None, t=None):
        e = bpy.data.objects.new('R_' + name, None); bpy.context.collection.objects.link(e)
        if pivot is None:
            pivot = sum((o.location for o in objs), Vector()) / len(objs)
        e.location = pivot; e.parent = parent or self.root
        bpy.context.view_layer.update()
        for o in objs:
            mw = o.matrix_world.copy(); o.parent = e; o.matrix_world = mw
        self.G[name] = {'e': e, 'objs': objs, 't': t, 'home': e.location.copy(), 'rot': e.rotation_euler.copy()}
        if t is not None: self.ORDER.append(name)
        return e


def build():
    R = Rival(); g = R.group; UP = R.upper
    # ---------- 脚：長い脚、膝は前に出る。足はスケートのように細長い ----------
    def leg(s):
        x = FOOT_X * s
        A, K, H = Vector((x, 0.06, 0.40)), Vector((x, -0.30, 1.22)), Vector((x, 0.06, 1.98))
        foot = [box((x, -0.06, 0.19), (0.30, 1.30, 0.16), FRAME, 0.03),                       # 足の芯（車輪の上の板）
                box((x, -0.66, 0.24), (0.34, 0.26, 0.20), TEAL, 0.03, rot=(math.radians(-12), 0, 0)),   # つま先
                box((x, 0.52, 0.25), (0.32, 0.20, 0.22), FRAME, 0.03),                          # かかと
                box((x + 0.17 * s, -0.06, 0.15), (0.04, 1.18, 0.12), ARMOR, 0.01),               # 外側のカバー
                box((x - 0.17 * s, -0.06, 0.15), (0.04, 1.18, 0.12), ARMOR, 0.01),               # 内側のカバー
                pin(A, 0.14, 0.40, SILV)]
        wheels, hubs = [], []
        for y, kind in zip(WHEEL_Y, WHEEL_KIND):
            if kind == 'drive':
                wheels.append(cyl((x, y, WHEEL_R), WHEEL_R, WHEEL_W, TIRE, 20, rot=(0, math.radians(90), 0)))
                hubs.append(cyl((x, y, WHEEL_R), 0.045, WHEEL_W + 0.02, SILV, 12, rot=(0, math.radians(90), 0)))
            else:
                wheels.append(sph((x, y, WHEEL_R), WHEEL_R, TIRE, 16))
                hubs.append(box((x, y, WHEEL_R + 0.07), (0.20, 0.20, 0.06), SILV, 0.01))   # ボールの受け
        for w in wheels: w.name = 'R_wheel'
        for w in hubs: w.name = 'R_wheelhub'
        shin = [seg(A, K, 0.22, 0.26, FRAME)]
        knee = [pin(K, 0.17, 0.42, SILV), box(K + Vector((0, -0.14, 0.02)), (0.26, 0.16, 0.30), TEAL, 0.03, rot=(math.radians(-20), 0, 0))]
        thigh = [seg(K, H, 0.26, 0.30, FRAME)]
        hyd = [rod(A + Vector((0, 0.22, 0.10)), A + Vector((0, 0.16, 0.52)), 0.065, SILV),
               rod(A + Vector((0, 0.16, 0.50)), K + Vector((0, 0.20, -0.06)), 0.035, '#E4E8EC')]
        shin_arm = [seg(A + Vector((0, -0.18, 0.22)), K + Vector((0, -0.20, -0.16)), 0.30, 0.08, ARMOR)]
        thigh_arm = [seg(K + Vector((0.08 * s, -0.10, 0.18)), H + Vector((0.08 * s, -0.08, -0.12)), 0.12, 0.34, ARMOR),
                     seg(K + Vector((0.15 * s, -0.08, 0.40)), K + Vector((0.15 * s, -0.02, 0.62)), 0.03, 0.30, TEAL, 0.005)]
        return dict(foot=foot + wheels + hubs, shin=shin, knee=knee, thigh=thigh, hyd=hyd, shin_arm=shin_arm, thigh_arm=thigh_arm, H=H)
    L, Rr = leg(1), leg(-1)
    g('foot_L', L['foot'], t=4.2); g('foot_R', Rr['foot'], t=4.5)
    g('shin_L', L['shin'], t=5.0); g('shin_R', Rr['shin'], t=5.3)
    g('knee_L', L['knee'], t=5.7); g('knee_R', Rr['knee'], t=5.95)
    hip = [box((0, 0.06, 2.03), (1.02, 0.50, 0.30), FRAME, 0.04), pin((0, 0.06, 1.98), 0.15, 1.12, SILV)]
    g('thigh_L', L['thigh'], parent=UP, t=6.4); g('thigh_R', Rr['thigh'], parent=UP, t=6.7)
    g('hip', hip, parent=UP, t=7.15)
    g('hyd_L', L['hyd'], t=8.2); g('hyd_R', Rr['hyd'], t=8.55)
    # ---------- 胴：細い腰と、前に傾いた小さな胸 ----------
    spine = [seg((0, 0.12, 2.15), (0, 0.02, 2.55), 0.30, 0.30, FRAME), rod((0, 0.24, 2.2), (0, 0.16, 2.55), 0.05, SILV)]
    g('spine', spine, parent=UP, t=12.3)
    tilt = (math.radians(16), 0, 0)
    chest = [box((0, -0.06, 2.72), (1.04, 0.62, 0.56), ARMOR, 0.06, rot=tilt),
             box((0, -0.38, 2.80), (0.70, 0.10, 0.30), TEAL, 0.03, rot=tilt),
             box((0, 0.22, 2.68), (0.80, 0.30, 0.50), FRAME, 0.03),
             box((-0.50, -0.06, 2.62), (0.10, 0.50, 0.40), TEAL, 0.02, rot=tilt),
             box((0.50, -0.06, 2.62), (0.10, 0.50, 0.40), TEAL, 0.02, rot=tilt)] + \
            [box((sx, -0.40, 2.62 - 0.07 * k), (0.22, 0.05, 0.035), FRAME, 0.0, rot=tilt) for sx in (-0.32, 0.32) for k in range(3)]
    g('chest', chest, parent=UP, t=13.2)
    core = [with_mat(cyl((0, -0.43, 2.80), 0.11, 0.08, '#FFFFFF', 32, rot=(math.radians(90 - 16), 0, 0)), R.M_CORE)]
    g('core', core, parent=UP, t=14.8)
    # ---------- 腕：肩の軸（SH_*）を回すと、腕全体が前に出る（押し合いの構え）----------
    SHP = {}
    def arm(s):
        x = 0.70 * s
        Sh, E, W = Vector((x, -0.04, 2.86)), Vector((x + 0.04 * s, -0.16, 2.12)), Vector((x + 0.02 * s, -0.30, 1.46))
        piv = bpy.data.objects.new('R_SH_%s' % ('L' if s > 0 else 'R'), None); bpy.context.collection.objects.link(piv)
        piv.location = Sh; piv.parent = UP; SHP[s] = piv
        shoulder = [box(Sh + Vector((0.04 * s, 0, 0.06)), (0.34, 0.46, 0.38), FRAME, 0.04), pin(Sh, 0.15, 0.48, SILV)]
        upper = [seg(Sh, E, 0.20, 0.22, FRAME), pin(E, 0.12, 0.30, SILV)]
        fore = [seg(E, W, 0.24, 0.26, FRAME)]
        # 手：押すための平たい板（指は無し）
        hand = [box(W + Vector((0, -0.04, -0.18)), (0.16, 0.40, 0.34), FRAME, 0.03),
                box(W + Vector((0, -0.26, -0.18)), (0.30, 0.06, 0.42), TEAL, 0.02)]
        sh_arm = [box(Sh + Vector((0.08 * s, -0.02, 0.26)), (0.46, 0.56, 0.12), ARMOR, 0.04, rot=(0, math.radians(-14 * s), 0))]
        fore_arm = [seg(E + Vector((0.02 * s, -0.14, -0.08)), W + Vector((0.02 * s, -0.14, 0.12)), 0.28, 0.07, ARMOR)]
        return dict(shoulder=shoulder, upper=upper, fore=fore, hand=hand, sh_arm=sh_arm, fore_arm=fore_arm, W=W, piv=piv)
    AL, AR = arm(1), arm(-1)
    g('shoulder_R', AR['shoulder'], parent=AR['piv'], t=16.2); g('shoulder_L', AL['shoulder'], parent=AL['piv'], t=16.5)
    g('upper_R', AR['upper'], parent=AR['piv'], t=16.95); g('upper_L', AL['upper'], parent=AL['piv'], t=17.25)
    g('fore_R', AR['fore'], parent=AR['piv'], t=17.7); g('fore_L', AL['fore'], parent=AL['piv'], t=18.0)
    g('hand_R', AR['hand'], parent=AR['piv'], t=18.7); g('hand_L', AL['hand'], parent=AL['piv'], t=19.1)
    # ---------- 頭：小さく、V字のアンテナと横一文字のバイザー ----------
    NECK = Vector((0, -0.20, 3.02))
    head = [box((0, -0.40, 3.12), (0.40, 0.42, 0.26), ARMOR, 0.04), box((0, -0.24, 3.02), (0.20, 0.22, 0.14), FRAME, 0.02),
            with_mat(box((0, -0.615, 3.13), (0.34, 0.02, 0.06), '#FFFFFF'), R.M_VIS),
            seg((0, -0.52, 3.24), (-0.20, -0.46, 3.50), 0.04, 0.03, TEAL, 0.005), seg((0, -0.52, 3.24), (0.20, -0.46, 3.50), 0.04, 0.03, TEAL, 0.005)]
    g('head', head, pivot=NECK, parent=UP, t=21.3)
    # ---------- 背中：細いバッテリー（推進器ではない。進むのは足の車輪だけ）----------
    back = [box((0, 0.46, 2.70), (0.46, 0.22, 0.62), FRAME, 0.04), box((0, 0.58, 2.70), (0.38, 0.04, 0.50), TEAL, 0.01),
            box((0, 0.46, 3.03), (0.30, 0.16, 0.05), SILV, 0.01)]
    g('back', back, parent=UP, t=22.2)
    # ---------- 装甲 ----------
    g('sh_arm_R', AR['sh_arm'], parent=AR['piv'], t=25.2); g('sh_arm_L', AL['sh_arm'], parent=AL['piv'], t=25.5)
    g('fore_arm_R', AR['fore_arm'], parent=AR['piv'], t=25.9); g('fore_arm_L', AL['fore_arm'], parent=AL['piv'], t=26.2)
    g('thigh_arm_L', L['thigh_arm'], parent=UP, t=26.7); g('thigh_arm_R', Rr['thigh_arm'], parent=UP, t=27.0)
    g('shin_arm_L', L['shin_arm'], t=27.4); g('shin_arm_R', Rr['shin_arm'], t=27.7)
    R.SHP = SHP; R.W = {'L': AL['W'], 'R': AR['W']}; R.NECK = NECK
    return R


# 押し合いの構え：腕を前へ（肩の軸を X 軸まわりに回す）
GUARD_DEG = 62
def guard_pose(R, deg=GUARD_DEG):
    for piv in R.SHP.values():
        piv.rotation_euler = Euler((math.radians(-deg), 0, 0))   # マイナスで前（-Y）へ
    bpy.context.view_layer.update()


def robot_objects(R):
    out = []
    def walk(o):
        for c in o.children:
            if c.type in ('MESH', 'CURVE'): out.append(c)
            walk(c)
    walk(R.root); return out
