# 二足メカ組み上げ（42秒・1080x1920・30fps）。Workbenchで描き、格納庫の雰囲気は後処理（post.py）で足す
import sys, json, math, random
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Euler, Matrix
from bpy_extras.object_utils import world_to_camera_view
from kit import reset, mat, hexc, box, cyl, sph

FPS = 30; N = 42 * FPS
OUT = os.path.dirname(os.path.abspath(__file__))
random.seed(7)
sc = reset()
sh = sc.display.shading
sh.light = 'STUDIO'; sh.studio_light = 'rim.sl'; sh.studiolight_rotate_z = math.radians(-30)
sh.show_specular_highlight = False
sh.shadow_intensity = 0.55; sh.cavity_ridge_factor = 1.0; sh.cavity_valley_factor = 1.2
sc.world.color = hexc('#0A0D12')
sc.frame_start, sc.frame_end = 0, N - 1

FRAME, SILV, ARM, ORG, CAB = '#1C1E22', '#AEB6C0', '#C3C8CE', '#E2601A', '#26282C'
VIS_ON, CORE_ON, OFF = '#FFC266', '#8FEAFF', '#2A2622'

# ---------- 発光する部品（色をキーフレームで切り替える）----------
def lamp(name):
    m = bpy.data.materials.new(name); m.diffuse_color = (*hexc(OFF), 1); return m
M_VIS, M_CORE, M_WARN = lamp('vis'), lamp('core'), lamp('warn')
def lamp_key(m, f, on, col):
    m.diffuse_color = (*(hexc(col) if on else hexc(OFF)), 1); m.keyframe_insert('diffuse_color', frame=f)

def with_mat(o, m):
    o.data.materials.clear(); o.data.materials.append(m); return o

def seg(p1, p2, w, d, col):
    p1, p2 = Vector(p1), Vector(p2); v = p2 - p1
    o = box((p1 + p2) / 2, (w, d, v.length), col, 0.02)
    o.rotation_euler = Vector((0, 0, 1)).rotation_difference(v.normalized()).to_euler(); return o
def rod(p1, p2, r, col, verts=16):
    p1, p2 = Vector(p1), Vector(p2); v = p2 - p1
    o = cyl((p1 + p2) / 2, r, v.length, col, verts)
    o.rotation_euler = Vector((0, 0, 1)).rotation_difference(v.normalized()).to_euler(); return o
def pin(p, r, d, col):   # 横向き（X軸）の関節ピン
    return cyl(p, r, d, col, 20, rot=(0, math.radians(90), 0))
def cable(pts, r=0.06):
    cu = bpy.data.curves.new('c', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 3
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    o = bpy.data.objects.new('cable', cu); bpy.context.collection.objects.link(o); o.data.materials.append(mat(hexc(CAB))); return o

# ---------- 部品グループ（空のオブジェクトを親にして、まとめて動かす）----------
ROOT = bpy.data.objects.new('ROOT', None); bpy.context.collection.objects.link(ROOT)
UPPER = bpy.data.objects.new('UPPER', None); bpy.context.collection.objects.link(UPPER); UPPER.parent = ROOT
G = {}; ORDER = []
def group(name, objs, pivot=None, parent=None, t=None, label=None):
    e = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(e)
    if pivot is None:
        pivot = sum((o.location for o in objs), Vector()) / len(objs)
    e.location = pivot; e.parent = parent or ROOT
    bpy.context.view_layer.update()
    for o in objs:
        mw = o.matrix_world.copy(); o.parent = e; o.matrix_world = mw
    G[name] = {'e': e, 'objs': objs, 't': t, 'home': e.location.copy(), 'rot': e.rotation_euler.copy()}
    if t is not None: ORDER.append(name)
    return e

S = 1   # 左右：+1＝ロボットの左手側（画面では右）
def leg(s):
    x = 0.78 * s
    A, K, H = Vector((x, 0.0, 0.42)), Vector((x, -0.32, 1.38)), Vector((x, 0.08, 2.22))
    foot = [box((x, -0.15, 0.17), (0.82, 1.3, 0.34), FRAME, 0.04), box((x, -0.72, 0.2), (0.86, 0.22, 0.3), ORG, 0.03),
            box((x, 0.42, 0.14), (0.7, 0.32, 0.26), FRAME, 0.03), pin(A, 0.2, 0.6, SILV)]
    shin = [seg(A, K, 0.36, 0.42, FRAME)]
    knee = [pin(K, 0.26, 0.66, SILV), sph(K + Vector((0, -0.12, 0)), 0.2, FRAME, 16)]
    thigh = [seg(K, H, 0.42, 0.5, FRAME)]
    hyd_s = [rod(A + Vector((0, 0.36, 0.08)), A + Vector((0, 0.25, 0.62)), 0.11, SILV), rod(A + Vector((0, 0.25, 0.6)), K + Vector((0, 0.3, -0.05)), 0.06, '#E4E8EC')]
    hyd_t = [rod(K + Vector((0, 0.32, 0.05)), K + Vector((0, 0.38, 0.5)), 0.1, SILV), rod(K + Vector((0, 0.38, 0.48)), H + Vector((0, 0.35, -0.12)), 0.055, '#E4E8EC')]
    shin_arm = [seg(A + Vector((0, -0.28, 0.25)), K + Vector((0, -0.3, -0.12)), 0.5, 0.12, ARM), seg(A + Vector((0, -0.36, 0.42)), A + Vector((0, -0.38, 0.72)), 0.52, 0.06, ORG)]
    thigh_arm = [seg(K + Vector((0.12 * s, -0.12, 0.2)), H + Vector((0.12 * s, -0.12, -0.15)), 0.18, 0.56, ARM)]
    return dict(foot=foot, shin=shin, knee=knee, thigh=thigh, hyd_s=hyd_s, hyd_t=hyd_t, shin_arm=shin_arm, thigh_arm=thigh_arm, K=K, H=H)

L, R = leg(1), leg(-1)
def T(s): return int(round(s * FPS))
# 足と脚（4〜8秒）
group('foot_L', L['foot'], t=4.2); group('foot_R', R['foot'], t=4.55)
group('shin_L', L['shin'], t=5.0); group('shin_R', R['shin'], t=5.35)
group('knee_L', L['knee'], t=5.8); group('knee_R', R['knee'], t=6.1)
hip = [box((0, 0.08, 2.28), (1.45, 0.85, 0.5), FRAME, 0.04), pin((0, 0.08, 2.22), 0.22, 1.9, SILV)]
group('thigh_L', L['thigh'], parent=UPPER, t=6.6); group('thigh_R', R['thigh'], parent=UPPER, t=6.95)
group('hip', hip, parent=UPPER, t=7.45)
# 油圧（8〜12秒）
group('hyd_sL', L['hyd_s'], t=8.3); group('hyd_sR', R['hyd_s'], t=8.7)
group('hyd_tL', L['hyd_t'], parent=UPPER, t=9.15); group('hyd_tR', R['hyd_t'], parent=UPPER, t=9.55)
# 腰・背骨・コア（12〜16秒）
spine = [seg((0, 0.22, 2.4), (0, 0.05, 2.95), 0.5, 0.45, FRAME), seg((0, 0.05, 2.9), (0, -0.05, 3.2), 0.42, 0.4, FRAME)]
group('spine', spine, parent=UPPER, t=12.4)
chest = [box((0, -0.12, 3.1), (1.6, 1.05, 0.9), ARM, 0.06, rot=(math.radians(20), 0, 0)), box((0, -0.05, 3.55), (1.9, 0.9, 0.22), ARM, 0.05, rot=(math.radians(26), 0, 0)),
         box((-0.86, -0.18, 3.0), (0.16, 0.8, 0.6), ORG, 0.03, rot=(math.radians(20), 0, 0)), box((0.86, -0.18, 3.0), (0.16, 0.8, 0.6), ORG, 0.03, rot=(math.radians(20), 0, 0)),
         box((0, 0.1, 2.72), (1.3, 0.8, 0.3), FRAME, 0.03), box((0, 0.35, 3.0), (1.2, 0.3, 0.7), FRAME, 0.03)] + [box((sx, -0.66 + 0.035 * k, 3.18 - 0.1 * k), (0.42, 0.06, 0.05), FRAME, 0.0, rot=(math.radians(20), 0, 0)) for sx in (-0.52, 0.52) for k in range(3)]
group('chest', chest, parent=UPPER, t=13.3)
core = [with_mat(cyl((0, -0.72, 2.98), 0.2, 0.14, '#FFFFFF', 32, rot=(math.radians(90 - 20), 0, 0)), M_CORE),
        cyl((0, -0.69, 2.98), 0.27, 0.1, FRAME, 32, rot=(math.radians(90 - 20), 0, 0))]
group('core', core, parent=UPPER, t=15.0)
# 腕（16〜21秒）：長い剛腕。右（画面左）はクランプ、左（画面右）は3本指
def arm(s):
    x = 1.28 * s
    Sh, E, W = Vector((x, -0.18, 3.2)), Vector((x + 0.08 * s, -0.42, 2.15)), Vector((x + 0.02 * s, -0.72, 1.25))
    shoulder = [box(Sh + Vector((0.05 * s, 0, 0.1)), (0.62, 0.78, 0.62), FRAME, 0.05), pin(Sh, 0.24, 0.8, SILV)]
    upper = [seg(Sh, E, 0.34, 0.38, FRAME), pin(E, 0.2, 0.5, SILV), rod(Sh + Vector((0, 0.3, -0.15)), E + Vector((0, 0.28, 0.15)), 0.08, SILV)]
    fore = [seg(E, W, 0.42, 0.46, FRAME)]
    sh_arm = [box(Sh + Vector((0.12 * s, -0.02, 0.48)), (0.82, 0.92, 0.2), ORG, 0.04, rot=(0, math.radians(-12 * s), 0))]
    fore_arm = [seg(E + Vector((0.04 * s, -0.22, -0.12)), W + Vector((0.04 * s, -0.22, 0.2)), 0.5, 0.12, ORG)]
    return dict(shoulder=shoulder, upper=upper, fore=fore, sh_arm=sh_arm, fore_arm=fore_arm, W=W)
AL, AR = arm(1), arm(-1)
group('shoulder_R', AR['shoulder'], parent=UPPER, t=16.3); group('shoulder_L', AL['shoulder'], parent=UPPER, t=16.65)
group('upper_R', AR['upper'], parent=UPPER, t=17.1); group('upper_L', AL['upper'], parent=UPPER, t=17.45)
group('fore_R', AR['fore'], parent=UPPER, t=17.9); group('fore_L', AL['fore'], parent=UPPER, t=18.25)
# 右手：2本爪の油圧クランプ
W = AR['W']
clamp_body = [box(W + Vector((0, 0, -0.12)), (0.5, 0.5, 0.32), FRAME, 0.04), rod(W + Vector((0.05, 0.22, 0.1)), W + Vector((0.05, 0.22, -0.3)), 0.07, SILV)]
ce = group('clamp', clamp_body, parent=UPPER, t=18.9)
JAW = []
for k, dx in enumerate((-0.2, 0.2)):
    jp = W + Vector((dx, 0, -0.25))
    j = [box(jp + Vector((dx * 0.25, 0, -0.32)), (0.14, 0.4, 0.62), SILV, 0.03), box(jp + Vector((-dx * 0.25, 0, -0.66)), (0.24, 0.4, 0.14), ORG, 0.02)]
    JAW.append(group('jaw%d' % k, j, pivot=jp, parent=ce))
# 左手：3本指のマニピュレーター
W2 = AL['W']
palm = [box(W2 + Vector((0, -0.02, -0.12)), (0.44, 0.42, 0.3), FRAME, 0.04)]
pe = group('hand', palm, parent=UPPER, t=20.35)
FING = []
for k, (dx, dy) in enumerate(((-0.13, -0.12), (0.13, -0.12), (0, 0.16))):
    fp = W2 + Vector((dx, dy, -0.28))
    f = [seg(fp, fp + Vector((0, -0.05, -0.32)), 0.1, 0.1, SILV), seg(fp + Vector((0, -0.05, -0.32)), fp + Vector((0, -0.16, -0.5)), 0.09, 0.09, SILV)]
    FING.append(group('fing%d' % k, f, pivot=fp, parent=pe))
# 頭・背中・ケーブル（21〜25秒）
NECK = Vector((0, -0.62, 3.42))
head = [box((0, -0.98, 3.5), (0.7, 0.56, 0.34), ARM, 0.05), box((0, -0.72, 3.42), (0.34, 0.34, 0.2), FRAME, 0.02),
        box((-0.38, -0.95, 3.5), (0.08, 0.34, 0.22), FRAME, 0.02), box((0.38, -0.95, 3.5), (0.08, 0.34, 0.22), FRAME, 0.02),
        with_mat(box((0, -1.265, 3.52), (0.56, 0.03, 0.09), '#FFFFFF'), M_VIS)]
he = group('head', head, pivot=NECK, parent=UPPER, t=21.5)
backs = []
for k, s in enumerate((-1, 1)):
    bx = 0.48 * s
    u = [cyl((bx, 0.62, 3.32), 0.27, 0.95, FRAME, 24), cyl((bx, 0.62, 3.84), 0.2, 0.18, SILV, 24), cyl((bx, 0.62, 3.2), 0.285, 0.12, ORG, 24),
         cyl((bx, 0.62, 3.95), 0.14, 0.08, '#111111', 20)]
    group('back%d' % k, u, parent=UPPER, t=22.3 + 0.45 * k); backs.append((bx, 0.62, 4.0))
c1 = cable([(-0.48, 0.66, 2.9), (-0.9, 0.55, 2.65), (-1.25, 0.15, 2.95)], 0.07)
c2 = cable([(0.48, 0.66, 2.9), (0.9, 0.55, 2.65), (1.25, 0.15, 2.95)], 0.07)
c3 = cable([(-0.25, 0.5, 2.75), (0, 0.62, 2.35), (0.25, 0.5, 2.75)], 0.06)
group('cableR', [c1], parent=UPPER, t=23.5); group('cableL', [c2], parent=UPPER, t=23.85); group('cableC', [c3], parent=UPPER, t=24.2)
# 装甲（25〜30秒）
group('sh_arm_R', AR['sh_arm'], parent=UPPER, t=25.3); group('sh_arm_L', AL['sh_arm'], parent=UPPER, t=25.6)
group('fore_arm_R', AR['fore_arm'], parent=UPPER, t=26.0); group('fore_arm_L', AL['fore_arm'], parent=UPPER, t=26.3)
group('thigh_arm_L', L['thigh_arm'], parent=UPPER, t=26.8); group('thigh_arm_R', R['thigh_arm'], parent=UPPER, t=27.1)
group('shin_arm_L', L['shin_arm'], t=27.5); group('shin_arm_R', R['shin_arm'], t=27.8)
BOLT_T = 28.7
bolts = []
for p in [(-1.33, -0.2, 3.98), (-1.1, -0.42, 3.95), (1.33, -0.2, 3.98), (1.1, -0.42, 3.95), (-0.5, -0.69, 3.35), (0.5, -0.69, 3.35)]:
    b = cyl(p, 0.07, 0.1, SILV, 6, rot=(math.radians(14) if p[1] < -0.6 else 0, 0, 0))
    bolts.append(group('bolt%d' % len(bolts), [b], parent=UPPER))
# 警告灯
warn = [with_mat(sph((-1.4, -0.05, 4.02), 0.09, '#FFFFFF', 12), M_WARN), with_mat(sph((1.4, -0.05, 4.02), 0.09, '#FFFFFF', 12), M_WARN)]
group('warn', warn, parent=UPPER)

ROBOT_OBJS = [o for o in bpy.data.objects if o.type in ('MESH', 'CURVE')]
PARTS = len(ROBOT_OBJS)

# ---------- 格納庫 ----------
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0)); bpy.context.object.data.materials.append(mat(hexc('#1D2126')))
for i in range(-8, 9):
    box((i * 1.5, 4, 0.004), (0.03, 30, 0.006), '#2B3138'); box((0, i * 1.5 + 4, 0.004), (30, 0.03, 0.006), '#2B3138')
for i in range(12):   # 黄黒の床ライン
    box((-4.2 + i * 0.75, -2.6, 0.008), (0.36, 0.25, 0.01), '#C9A227' if i % 2 else '#111111')
box((0, 9, 4), (30, 0.4, 8), '#151A20')
for x in (-6, -3, 0, 3, 6):
    box((x, 8.6, 4), (0.5, 0.5, 8), '#0F1318')
for x in (-4.5, -1.5, 1.5, 4.5):
    box((x, 8.7, 6.2), (2.0, 0.1, 0.12), '#F4F1E8')   # 奥の天井灯（後で光らせる）
    box((x, 8.7, 1.2), (2.2, 0.1, 0.5), '#232A33')
box((-5.5, 2.0, 0.6), (1.2, 1.2, 1.2), '#2E3540', 0.03); box((-5.3, 3.2, 0.45), (0.9, 0.9, 0.9), '#3A2F25', 0.03)
box((5.6, 3.0, 0.7), (1.0, 1.6, 1.4), '#2E3540', 0.03)

# ---------- アニメーション ----------
def key(e, f, loc=None, rot=None, interp=None):
    if loc is not None: e.location = loc; e.keyframe_insert('location', frame=f)
    if rot is not None: e.rotation_euler = rot; e.keyframe_insert('rotation_euler', frame=f)
CENTER = Vector((0, 0, 2.1))
EXP0, EXP1 = T(2.0), T(2.55)
events = []   # (frame, kind, world_pos)
for name in ORDER:
    g = G[name]; e = g['e']
    c = sum((o.matrix_world.translation for o in g['objs']), Vector()) / len(g['objs'])
    d = c - CENTER; d.z *= 0.6; d.x *= 1.25
    if d.length < 0.3: d = Vector((random.uniform(-1, 1), -0.6, 0.4))
    off = d.normalized() * random.uniform(1.0, 1.6) + Vector((0, 0, 0.3 + random.uniform(-0.2, 0.25)))
    jr = Euler((random.uniform(-0.6, 0.6), random.uniform(-0.6, 0.6), random.uniform(-0.8, 0.8)))
    home, hr = g['home'], g['rot']
    ex = home + off; exr = Euler((hr.x + jr.x, hr.y + jr.y, hr.z + jr.z))
    land = T(g['t'])
    key(e, 0, home, hr); key(e, EXP0, home, hr)
    key(e, EXP1, ex, exr)
    key(e, land - 11, ex + off * 0.08, exr); key(e, land, home, hr)
    g['land'] = land; g['ex'] = ex
    events.append((land, 'armor' if 'arm_' in name else ('hyd' if 'hyd' in name else 'part'), list(c)))
# 補間：分解は急に止まる、戻りは加速してハマる
for name in ORDER:
    e = G[name]['e']
    for fc in e.animation_data.action.fcurves if hasattr(e.animation_data.action, 'fcurves') else []:
        pass
def set_interp():
    for o in bpy.data.objects:
        ad = o.animation_data
        if not ad or not ad.action: continue
        fcs = getattr(ad.action, 'fcurves', None)
        if fcs is None:
            fcs = [fc for layer in ad.action.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]
        for fc in fcs:
            kps = fc.keyframe_points
            for i, kp in enumerate(kps):
                kp.interpolation = 'BEZIER'
                if o.name in G and i + 1 < len(kps) and int(kps[i + 1].co.x) == G[o.name].get('land'):
                    kp.interpolation = 'QUAD'; kp.easing = 'EASE_IN'
                if o.name in G and int(kp.co.x) == EXP0:
                    kp.interpolation = 'EXPO'; kp.easing = 'EASE_OUT'
# ボルト：一斉に締まる（回転しながら沈む）
for b in bolts:
    h = b.location.copy(); r = b.rotation_euler.copy()
    key(b, 0, h, r); key(b, EXP0, h, r)
    key(b, EXP1, h + Vector((random.uniform(-1, 1), -1.2, 1.0)), r)
    key(b, T(BOLT_T) - 12, h + Vector((0, -0.12, 0.16)), r)
    key(b, T(BOLT_T) - 2, h + Vector((0, -0.12, 0.16)), r)
    key(b, T(BOLT_T) + 6, h, Euler((r.x, r.y, r.z + math.radians(240))))
events.append((T(BOLT_T) + 6, 'bolts', [0, -0.6, 3.6]))
# 警告灯は装甲と一緒に飛ぶ
wg = G['warn']['e']; key(wg, 0, wg.location.copy()); key(wg, EXP0, wg.location.copy()); key(wg, EXP1, wg.location + Vector((0, -0.4, 1.4)))
key(wg, T(25.3) - 11, wg.location.copy());
wg.location = G['warn']['home']; wg.keyframe_insert('location', frame=T(25.3))
# 頭：組み付け時はうつむき、起動で上がる
hr0 = G['head']['rot']; down = Euler((math.radians(-22), 0, 0))
key(he, T(2.6), rot=down)
key(he, T(33.0), rot=down); key(he, T(33.9), rot=hr0)
# 冒頭：重い一歩（全身が少し浮いて傾き、ドンと着地）
key(ROOT, 0, Vector((0, 0.35, 0.14)), Euler((0, math.radians(2.2), 0)))
key(ROOT, T(0.55), Vector((0, 0, 0)), Euler((0, 0, 0)))
events.append((T(0.55), 'step', [0, -0.2, 0.05]))
# 油圧のテスト：膝を一度沈めて戻す
key(UPPER, 0, Vector((0, 0, 0))); key(UPPER, T(10.2), Vector((0, 0, 0)))
key(UPPER, T(10.6), Vector((0, 0.05, -0.14))); key(UPPER, T(11.2), Vector((0, 0, 0)))
events.append((T(10.6), 'dip', [0, 0, 1.4]))
# 起動：膝が沈んでから立ち上がり、一歩
key(UPPER, T(34.6), Vector((0, 0, 0))); key(UPPER, T(35.1), Vector((0, 0.06, -0.16)))
key(UPPER, T(35.7), Vector((0, -0.04, 0.05))); key(UPPER, T(36.1), Vector((0, 0, 0)))
key(ROOT, T(36.2), Vector((0, 0, 0)), Euler((0, 0, 0)))
key(ROOT, T(36.6), Vector((0, -0.18, 0.16)), Euler((0, math.radians(-2.4), 0)))
key(ROOT, T(36.95), Vector((0, -0.42, 0)), Euler((0, 0, 0)))
events.append((T(36.95), 'step', [0, -0.6, 0.05]))
# 右クランプ：組み付け直後に一度、最後の決めポーズでもう一度閉じる
for (j, sgn) in zip(JAW, (1, -1)):
    r0 = j.rotation_euler.copy(); op = Euler((0, math.radians(18 * sgn), 0)); cl = Euler((0, math.radians(-10 * sgn), 0))
    for f, r in ((0, r0), (T(19.3), op), (T(19.75), cl), (T(20.3), r0), (T(37.4), r0), (T(37.65), op), (T(38.0), cl), (T(41.9), cl)):
        key(j, f, rot=r)
events += [(T(19.75), 'clamp', list(AR['W'])), (T(38.0), 'clamp', list(AR['W']))]
for k, fg in enumerate(FING):
    r0 = fg.rotation_euler.copy(); bend = Euler((math.radians(35 if k < 2 else -35), 0, 0))
    for f, r in ((0, r0), (T(20.7), r0), (T(20.95), bend), (T(21.25), r0)):
        key(fg, f, rot=r)
events.append((T(20.95), 'fingers', list(AL['W'])))
# 発光：冒頭は点灯、分解で消灯、30秒から 警告灯→コア→バイザー の順に点く
for m, col, t_on in ((M_WARN, '#FFB43C', 30.8), (M_CORE, CORE_ON, 31.8), (M_VIS, VIS_ON, 32.8)):
    lamp_key(m, 0, True, col); lamp_key(m, EXP0, True, col); lamp_key(m, EXP0 + 4, False, col)
    lamp_key(m, T(t_on) - 1, False, col); lamp_key(m, T(t_on), True, col)
events += [(T(30.8), 'warn', [0, -0.05, 4.02]), (T(31.8), 'core', [0, -0.72, 2.98]), (T(32.8), 'visor', [0, -1.27, 3.52]), (T(34.2), 'exhaust', [0, 0.62, 4.0])]
set_interp()

# ---------- カメラ（カットごと）----------
cam_d = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_d); bpy.context.collection.objects.link(cam); sc.camera = cam
cam_d.clip_end = 200
SHOTS = [  # (開始秒, 終了秒, 位置0, 位置1, 注視0, 注視1, レンズ)
    (0, 2, (1.9, -5.0, 0.45), (1.7, -4.6, 0.5), (0, -0.2, 2.4), (0, -0.2, 2.5), 22),
    (2, 4, (0.6, -13.5, 2.6), (1.4, -13.0, 2.8), (0, 0, 2.5), (0, 0, 2.6), 30),
    (4, 8, (1.9, -3.9, 0.45), (2.4, -5.2, 1.7), (0.2, -0.1, 0.35), (0, 0, 1.5), 28),
    (8, 12, (3.7, 2.2, 1.0), (3.2, 1.5, 1.4), (0.4, 0.2, 1.0), (0.3, 0.1, 1.3), 32),
    (12, 16, (1.8, -4.4, 2.4), (0.9, -3.7, 2.9), (0, -0.3, 2.7), (0, -0.5, 3.0), 30),
    (16, 21, (-3.3, -3.6, 1.6), (-2.5, -2.7, 0.95), (-0.9, -0.3, 2.3), (-1.25, -0.7, 1.05), 28),
    (21, 25, (-2.7, 4.8, 4.7), (-1.3, 4.5, 4.4), (0, 0.2, 3.1), (0, 0.1, 3.2), 28),
    (25, 30, (3.8, -5.3, 2.0), (-1.4, -6.1, 1.9), (0, 0, 2.2), (0, 0, 2.2), 28),
    (30, 34, (0.9, -4.4, 2.7), (0.6, -3.8, 2.8), (0, -0.8, 3.1), (0, -0.9, 3.25), 34),
    (34, 39, (1.1, -5.6, 0.45), (0.6, -5.0, 0.4), (0, -0.3, 2.4), (0, -0.5, 2.5), 22),
    (39, 42, (1.8, -6.6, 0.9), (1.5, -6.2, 1.0), (0, -0.4, 2.2), (0, -0.4, 2.2), 24),
]
shakes = [(e[0], 0.09 if e[1] == 'step' else (0.04 if e[1] in ('part', 'armor', 'bolts', 'clamp') else 0.02)) for e in events]
shakes.append((EXP0, 0.07))
def ease(u): return u * u * (3 - 2 * u)
cam_log = []
for f in range(N):
    t = f / FPS
    s = next(s for s in SHOTS if s[0] <= t < s[1] + 1e-9) if t < 42 else SHOTS[-1]
    u = ease((t - s[0]) / (s[1] - s[0]))
    p = Vector(s[2]).lerp(Vector(s[3]), u); tg = Vector(s[4]).lerp(Vector(s[5]), u)
    amp = sum(a * math.exp(-(f - f0) / 4.0) for f0, a in shakes if 0 <= f - f0 < 14)
    if amp:
        p += Vector((math.sin(f * 2.7) * amp, 0, math.cos(f * 3.3) * amp))
    cam.location = p
    cam.rotation_euler = (tg - p).to_track_quat('-Z', 'Y').to_euler()
    cam_d.lens = s[6]
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f); cam_d.keyframe_insert('lens', frame=f)
for fc_owner in (cam, cam_d):
    ad = fc_owner.animation_data
    fcs = getattr(ad.action, 'fcurves', None)
    if fcs is None:
        fcs = [fc for layer in ad.action.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]
    for fc in fcs:
        for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'

# ---------- 後処理用：イベントの画面上の位置 ----------
def proj(f, wp):
    sc.frame_set(f); co = world_to_camera_view(sc, cam, Vector(wp)); return [co.x, 1 - co.y, co.z]
ev_out = []
for f, kind, wp in sorted(events):
    if kind in ('part', 'armor', 'hyd'):
        # その部品の実際の着地位置（組み上がった位置）
        pass
    ev_out.append({'f': f, 'kind': kind, 'xy': proj(f, wp)[:2]})
feet = []
for f0 in (T(0.55), T(36.95)):
    feet.append({'f': f0, 'pts': [proj(f0, (x, -0.15 - (0.42 if f0 > 100 else 0), 0.05))[:2] for x in (-0.78, 0.78)]})
json.dump({'events': ev_out, 'feet': feet, 'parts': PARTS, 'order': [(n, G[n]['land']) for n in ORDER]}, open(OUT + '/events.json', 'w'), ensure_ascii=False)
print('PARTS', PARTS)

def render(stills=None, rng=None):
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
    import os
    if stills:
        for f in stills:
            sc.frame_set(f); sc.render.filepath = f'{OUT}/still/{f:04d}.jpg'; bpy.ops.render.render(write_still=True)
    else:
        os.makedirs(f'{OUT}/frames', exist_ok=True)
        for f in range(*rng):
            p = f'{OUT}/frames/{f:04d}.jpg'
            if os.path.exists(p): continue
            sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)

if __name__ == '__main__':
    m = sys.argv[-1]
    if m == 'still': render(stills=[40, 95, 1240])
    elif m.startswith('stills:'): render(stills=[int(x) for x in m[7:].split(',')])
    elif m.startswith('range'):
        a, b = map(int, m[5:].split('-')); render(rng=(a, b))
