# #27 ライバル機の組み上げ（42秒・1080x1920・30fps・Workbench）。型は重作業メカの mecha.py と同じ
# 最後の滑走（37秒〜）だけは物理シミュレーション（MuJoCo）の計算結果を貼り付ける：../sumo_phys/traj_rival_dash.json
#   blender -b -P rival.py -- still             ← 確認用の静止画（still フォルダ）
#   blender -b -P rival.py -- stills:40,600,1200
#   blender -b -P rival.py -- range0-1260       ← 本番のコマ（rival_f フォルダ。途中から再開できる）
import sys, os, json, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'blender_mecha'))
import bpy
from mathutils import Vector, Euler, Quaternion
from bpy_extras.object_utils import world_to_camera_view
from kit import reset, mat, hexc, box, cyl, sph
import rival_model as RM

FPS = 30; N = 42 * FPS
OUT = HERE
def T(s): return int(round(s * FPS))
random.seed(11)
sc = reset()
sh = sc.display.shading
sh.light = 'STUDIO'; sh.studio_light = 'rim.sl'; sh.studiolight_rotate_z = math.radians(-30)
sh.show_specular_highlight = False
sh.shadow_intensity = 0.55; sh.cavity_ridge_factor = 1.0; sh.cavity_valley_factor = 1.2
sc.world.color = hexc('#0A0D12')
sc.frame_start, sc.frame_end = 0, N - 1

R = RM.build()
G, ORDER, ROOT, UPPER = R.G, R.ORDER, R.root, R.upper
ROBOT_OBJS = RM.robot_objects(R)
PARTS = len(ROBOT_OBJS)

# ---------- 格納庫（重作業メカと同じ）----------
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0)); bpy.context.object.data.materials.append(mat(hexc('#1D2126')))
for i in range(-8, 9):
    box((i * 1.5, 4, 0.004), (0.03, 30, 0.006), '#2B3138'); box((0, i * 1.5 + 4, 0.004), (30, 0.03, 0.006), '#2B3138')
for i in range(12):
    box((-4.2 + i * 0.75, -2.6, 0.008), (0.36, 0.25, 0.01), '#C9A227' if i % 2 else '#111111')
box((0, 9, 4), (30, 0.4, 8), '#151A20')
for x in (-6, -3, 0, 3, 6):
    box((x, 8.6, 4), (0.5, 0.5, 8), '#0F1318')
for x in (-4.5, -1.5, 1.5, 4.5):
    box((x, 8.7, 6.2), (2.0, 0.1, 0.12), '#F4F1E8'); box((x, 8.7, 1.2), (2.2, 0.1, 0.5), '#232A33')
box((-5.5, 2.0, 0.6), (1.2, 1.2, 1.2), '#2E3540', 0.03); box((-5.3, 3.2, 0.45), (0.9, 0.9, 0.9), '#3A2F25', 0.03)
box((5.6, 3.0, 0.7), (1.0, 1.6, 1.4), '#2E3540', 0.03)

# ---------- アニメーション ----------
def key(e, f, loc=None, rot=None):
    if loc is not None: e.location = loc; e.keyframe_insert('location', frame=f)
    if rot is not None: e.rotation_euler = rot; e.keyframe_insert('rotation_euler', frame=f)
CENTER = Vector((0, 0, 1.8))
EXP0, EXP1 = T(2.0), T(2.55)
events = []
for name in ORDER:
    g = G[name]; e = g['e']
    c = sum((o.matrix_world.translation for o in g['objs']), Vector()) / len(g['objs'])
    d = c - CENTER; d.z *= 0.6; d.x *= 1.3
    if d.length < 0.3: d = Vector((random.uniform(-1, 1), -0.6, 0.4))
    off = d.normalized() * random.uniform(0.9, 1.4) + Vector((0, 0, 0.3 + random.uniform(-0.2, 0.25)))
    jr = Euler((random.uniform(-0.6, 0.6), random.uniform(-0.6, 0.6), random.uniform(-0.8, 0.8)))
    home, hr = g['home'], g['rot']
    ex = home + off; exr = Euler((hr.x + jr.x, hr.y + jr.y, hr.z + jr.z))
    land = T(g['t'])
    key(e, 0, home, hr); key(e, EXP0, home, hr); key(e, EXP1, ex, exr)
    key(e, land - 11, ex + off * 0.08, exr); key(e, land, home, hr)
    g['land'] = land
    events.append((land, 'armor' if 'arm_' in name else ('hyd' if 'hyd' in name else 'part'), list(c)))

def fcurves(idb):
    ad = idb.animation_data
    if not ad or not ad.action: return []
    fcs = getattr(ad.action, 'fcurves', None)
    if fcs is None:
        fcs = [fc for layer in ad.action.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]
    return fcs
def set_interp():
    byname = {G[n]['e'].name: G[n] for n in ORDER}
    for o in bpy.data.objects:
        for fc in fcurves(o):
            kps = fc.keyframe_points
            for i, kp in enumerate(kps):
                kp.interpolation = 'BEZIER'
                g = byname.get(o.name)
                if g and i + 1 < len(kps) and int(kps[i + 1].co.x) == g['land']:
                    kp.interpolation = 'QUAD'; kp.easing = 'EASE_IN'
                if g and int(kp.co.x) == EXP0:
                    kp.interpolation = 'EXPO'; kp.easing = 'EASE_OUT'

# 頭：組み付け時はうつむき、起動で上がる
he = G['head']['e']; hr0 = G['head']['rot']; down = Euler((math.radians(-22), 0, 0))
key(he, T(2.6), rot=down); key(he, T(32.6), rot=down); key(he, T(33.4), rot=hr0)
# 冒頭：完成した機体が少し滑ってきて止まる（ここはキーフレームの動き）
key(ROOT, 0, Vector((0, 0.6, 0)), Euler((math.radians(-1.5), 0, 0)))
key(ROOT, T(0.7), Vector((0, 0, 0)), Euler((0, 0, 0)))
events.append((T(0.7), 'stop', [0, -0.2, 0.05]))
# 油圧のテスト：膝を一度沈めて戻す
key(UPPER, 0, Vector((0, 0, 0))); key(UPPER, T(9.8), Vector((0, 0, 0)))
key(UPPER, T(10.2), Vector((0, 0.04, -0.10))); key(UPPER, T(10.8), Vector((0, 0, 0)))
events.append((T(10.2), 'dip', [0, 0, 1.2]))
# 手の押し板：組み付け直後に一度、前に押し出す
for sd in ('R', 'L'):
    hg = G['hand_' + sd]['e']; h0 = hg.location.copy()
    t0 = G['hand_' + sd]['t'] + 0.5
    key(hg, T(t0), h0); key(hg, T(t0 + 0.2), h0 + Vector((0, -0.12, 0))); key(hg, T(t0 + 0.5), h0)
    events.append((T(t0 + 0.2), 'hand', list(R.W[sd])))
# 発光：冒頭は点灯、分解で消灯、30秒から コア→バイザー の順に点く
def lamp_key(m, f, on):
    m.diffuse_color = (*(hexc(RM.LAMP_ON) if on else hexc(RM.OFF)), 1); m.keyframe_insert('diffuse_color', frame=f)
for m, t_on in ((R.M_CORE, 30.8), (R.M_VIS, 31.8)):
    lamp_key(m, 0, True); lamp_key(m, EXP0, True); lamp_key(m, EXP0 + 4, False)
    lamp_key(m, T(t_on) - 1, False); lamp_key(m, T(t_on), True)
events += [(T(30.8), 'core', [0, -0.43, 2.8]), (T(31.8), 'visor', [0, -0.62, 3.13])]
# 構え：34〜35.5秒で腕を前へ（キーフレームの動き）
for piv in R.SHP.values():
    key(piv, 0, rot=Euler((0, 0, 0))); key(piv, T(34.2), rot=Euler((0, 0, 0)))
    key(piv, T(35.4), rot=Euler((math.radians(-RM.GUARD_DEG), 0, 0)))
events.append((T(35.4), 'guard', [0, -0.9, 2.3]))
set_interp()
# 滑走（37秒〜）：物理シミュレーションの結果をそのまま貼る。補間はしない（1コマずつ）
DASH0 = T(37.0)
traj = json.load(open(os.path.join(HERE, '..', 'sumo_phys', 'traj_rival_dash.json')))
ROOT.rotation_mode = 'QUATERNION'
ROOT.location = (0, 0, 0); ROOT.rotation_quaternion = (1, 0, 0, 0)
# 冒頭のキー（オイラー）を四元数に置き換える
ROOT.animation_data_clear()
for f, p, rx in ((0, (0, 0.6, 0), -1.5), (T(0.7), (0, 0, 0), 0.0), (DASH0 - 1, (0, 0, 0), 0.0)):
    ROOT.location = p; ROOT.keyframe_insert('location', frame=f)
    ROOT.rotation_quaternion = Euler((math.radians(rx), 0, 0)).to_quaternion(); ROOT.keyframe_insert('rotation_quaternion', frame=f)
q0 = Quaternion(traj['frames'][0]['q']).inverted()
for k, fr in enumerate(traj['frames']):
    f = DASH0 + k
    if f >= N: break
    ROOT.location = fr['p']; ROOT.keyframe_insert('location', frame=f)
    ROOT.rotation_quaternion = q0 @ Quaternion(fr['q']); ROOT.keyframe_insert('rotation_quaternion', frame=f)
for fc in fcurves(ROOT):
    for kp in fc.keyframe_points:
        kp.interpolation = 'CONSTANT' if kp.co.x >= DASH0 else 'BEZIER'
events.append((DASH0, 'dash', [0, 0, 0.1]))
DASH_END = DASH0 + len(traj['frames']) - 1

# ---------- カメラ（カットごと）----------
cam_d = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_d); bpy.context.collection.objects.link(cam); sc.camera = cam
cam_d.clip_end = 200
SHOTS = [  # (開始秒, 終了秒, 位置0, 位置1, 注視0, 注視1, レンズ)
    (0, 2, (1.6, -4.4, 0.40), (1.4, -4.0, 0.45), (0, -0.2, 2.0), (0, -0.2, 2.1), 22),
    (2, 4, (0.5, -11.5, 2.2), (1.2, -11.0, 2.4), (0, 0, 2.0), (0, 0, 2.1), 30),
    (4, 8, (1.6, -3.4, 0.40), (2.0, -4.4, 1.5), (0.2, -0.1, 0.30), (0, 0, 1.3), 28),
    (8, 12, (3.2, 1.9, 0.9), (2.8, 1.3, 1.2), (0.3, 0.2, 0.9), (0.2, 0.1, 1.1), 32),
    (12, 16, (1.5, -3.8, 2.1), (0.8, -3.2, 2.5), (0, -0.2, 2.3), (0, -0.4, 2.6), 30),
    (16, 21, (-2.8, -3.1, 1.4), (-2.1, -2.4, 0.9), (-0.7, -0.2, 2.0), (-0.75, -0.5, 1.2), 28),
    (21, 25, (-2.3, 4.1, 4.0), (-1.1, 3.9, 3.8), (0, 0.2, 2.7), (0, 0.1, 2.8), 28),
    (25, 30, (3.3, -4.6, 1.7), (-1.2, -5.3, 1.6), (0, 0, 1.9), (0, 0, 1.9), 28),
    (30, 34, (0.8, -3.8, 2.4), (0.5, -3.3, 2.5), (0, -0.4, 2.8), (0, -0.5, 2.95), 34),
    (34, 37, (2.2, -4.6, 1.1), (1.9, -4.2, 1.2), (0, -0.3, 2.0), (0, -0.4, 2.1), 26),
    (37, 42, (5.4, -1.2, 1.2), (5.4, -3.6, 1.2), (0, -0.8, 1.6), (0, -4.4, 1.5), 24),   # 横から滑走を見る
]
shakes = [(e[0], 0.05 if e[1] in ('stop', 'dash') else (0.03 if e[1] in ('part', 'armor', 'hand', 'guard') else 0.015)) for e in events]
shakes.append((EXP0, 0.06))
def ease(u): return u * u * (3 - 2 * u)
for f in range(N):
    t = f / FPS
    s = next((s for s in SHOTS if s[0] <= t < s[1] + 1e-9), SHOTS[-1])
    u = ease((t - s[0]) / (s[1] - s[0]))
    p = Vector(s[2]).lerp(Vector(s[3]), u); tg = Vector(s[4]).lerp(Vector(s[5]), u)
    if f >= DASH0:   # 滑走中は、物理で計算した機体の位置をカメラが追う（前後6コマの平均でなめらかに）
        ys = [traj['frames'][min(max(k - DASH0, 0), len(traj['frames']) - 1)]['p'][1] for k in range(f - 6, f + 7)]
        ry = sum(ys) / len(ys)
        p = Vector((5.4, ry - 0.3, 1.2)); tg = Vector((0, ry - 0.5, 1.6))
    amp = sum(a * math.exp(-(f - f0) / 4.0) for f0, a in shakes if 0 <= f - f0 < 14)
    if amp: p += Vector((math.sin(f * 2.7) * amp, 0, math.cos(f * 3.3) * amp))
    cam.location = p; cam.rotation_euler = (tg - p).to_track_quat('-Z', 'Y').to_euler(); cam_d.lens = s[6]
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f); cam_d.keyframe_insert('lens', frame=f)
for o in (cam, cam_d):
    for fc in fcurves(o):
        for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'

# ---------- 効果音・後処理用：イベントの時刻と画面上の位置 ----------
def proj(f, wp):
    sc.frame_set(f); co = world_to_camera_view(sc, cam, Vector(wp)); return [co.x, 1 - co.y]
ev_out = [{'f': f, 'kind': k, 'xy': proj(f, wp)} for f, k, wp in sorted(events)]
json.dump({'events': ev_out, 'parts': PARTS, 'order': [(n, G[n]['land']) for n in ORDER],
           'dash': {'start_f': DASH0, 'end_f': DASH_END, 'top_speed_mps': traj['top_speed_mps'], 'distance_m': traj['distance_m'], 'engine': traj['engine']}},
          open(OUT + '/events.json', 'w'), ensure_ascii=False)
print('PARTS', PARTS, 'GROUPS', len(ORDER))

def render(stills=None, rng=None):
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
    if stills:
        os.makedirs(f'{OUT}/still', exist_ok=True)
        for f in stills:
            sc.frame_set(f); sc.render.filepath = f'{OUT}/still/{f:04d}.jpg'; bpy.ops.render.render(write_still=True)
    else:
        os.makedirs(f'{OUT}/rival_f', exist_ok=True)
        for f in range(*rng):
            p = f'{OUT}/rival_f/{f:04d}.jpg'
            if os.path.exists(p): continue
            sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)

if __name__ == '__main__':
    m = sys.argv[-1]
    if m == 'still': render(stills=[20, 75, 400, 620, 1000, 1080, 1140, 1240])
    elif m.startswith('stills:'): render(stills=[int(x) for x in m[7:].split(',')])
    elif m.startswith('range'):
        a, b = map(int, m[5:].split('-')); render(rng=(a, b))
