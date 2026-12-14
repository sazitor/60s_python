# 二足メカを Eevee（本物の光・発光・反射・ボケ）で描く。mecha.py で機体と動きを作り、材質と照明だけ差し替える
# 使い方（Windows の例）:
#   "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe" -b -P mecha_eevee.py -- test     ← 冒頭2秒（60コマ）
#   "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe" -b -P mecha_eevee.py -- full     ← 全1260コマ（途中から再開できる）
#   オプション: -- full 0 630（範囲指定）, -- still 40,95,960（静止画だけ）
import sys, os, math, time, runpy
HERE = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['test']
M = runpy.run_path(os.path.join(HERE, 'mecha.py'), run_name='mecha_build')   # 機体・アニメ・カメラを作る
import bpy
from mathutils import Vector
hexc = M['hexc']; sc = bpy.context.scene; cam = M['cam']

# ---------- 描画設定 ----------
sc.render.engine = 'BLENDER_EEVEE'
ee = sc.eevee
for k, v in (('taa_render_samples', 32), ('use_shadows', True), ('shadow_ray_count', 1), ('shadow_step_count', 6)):
    try: setattr(ee, k, v)
    except Exception: pass
try: ee.use_raytracing = False
except Exception: pass
sc.render.use_motion_blur = True
try: sc.render.motion_blur_shutter = 0.35
except Exception: pass
try:
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    sc.view_settings.view_transform = 'Filmic'
sc.view_settings.exposure = 0.0

# ---------- 材質：色はそのまま、金属・塗装・発光を分ける ----------
SILV = [hexc('#AEB6C0'), hexc('#E4E8EC')]
def near(a, b, tol=0.02): return all(abs(x - y) < tol for x, y in zip(a, b))
LAMPS = {'vis': '#FFC266', 'core': '#8FEAFF', 'warn': '#FFB43C'}
def fcurves_of(idblock):
    ad = idblock.animation_data
    if not ad or not ad.action: return []
    fcs = getattr(ad.action, 'fcurves', None)
    if fcs is None:
        fcs = [fc for layer in ad.action.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]
    return list(fcs)
for m in bpy.data.materials:
    col = tuple(m.diffuse_color[:3])
    lamp_keys = []
    if m.name in LAMPS:   # 元のアニメ（色の点灯・消灯）を読んでおく
        fc0 = [fc for fc in fcurves_of(m) if fc.data_path == 'diffuse_color' and fc.array_index == 0]
        if fc0: lamp_keys = [(int(k.co.x), k.co.y) for k in fc0[0].keyframe_points]
        if m.animation_data: m.animation_data_clear()
    m.use_nodes = True
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if b is None: continue
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = 0.5; b.inputs['Metallic'].default_value = 0.0
    if any(near(col, s) for s in SILV):
        b.inputs['Metallic'].default_value = 0.95; b.inputs['Roughness'].default_value = 0.28
    elif sum(col) < 0.05:                        # 黒い骨格：少しつやのある黒
        b.inputs['Roughness'].default_value = 0.42
    elif col[0] > 0.6 and col[2] < 0.05:         # オレンジ塗装
        b.inputs['Roughness'].default_value = 0.38
    if near(col, hexc('#C3C8CE')):               # グレーの装甲：暖色の光で黄ばまないよう少し青寄りに
        b.inputs['Base Color'].default_value = (0.42, 0.47, 0.54, 1); b.inputs['Roughness'].default_value = 0.4
    if near(col, hexc('#F4F1E8')):               # 奥の天井灯
        b.inputs['Emission Color'].default_value = (1, 0.95, 0.85, 1); b.inputs['Emission Strength'].default_value = 8
    if m.name in LAMPS:
        on = hexc(LAMPS[m.name])
        b.inputs['Base Color'].default_value = (0.05, 0.05, 0.05, 1)
        b.inputs['Emission Color'].default_value = (*on, 1)
        es = b.inputs['Emission Strength']
        for f, v in lamp_keys:
            es.default_value = 6.0 if v > 0.1 else 0.0
            es.keyframe_insert('default_value', frame=f)
        for fc in fcurves_of(m.node_tree):
            for k in fc.keyframe_points: k.interpolation = 'CONSTANT'

# ---------- 照明：暗い格納庫。青いリム・オレンジの作業灯・弱い天井光 ----------
def light(kind, loc, energy, col, size=1.0, target=(0, 0, 2.0), spot=None):
    d = bpy.data.lights.new(kind, kind); d.energy = energy; d.color = col
    if kind == 'AREA': d.size = size
    if spot: d.spot_size = math.radians(spot); d.spot_blend = 0.4
    o = bpy.data.objects.new(kind, d); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
light('AREA', (-4.5, -5.0, 2.2), 650, (1.0, 0.68, 0.45), 3.0, (0, 0, 2.0))     # オレンジの作業灯（左手前・低い）
light('AREA', (4.0, 4.5, 6.0), 3500, (0.35, 0.55, 1.0), 2.5, (0, 0, 2.5))       # 青いリム（右うしろ）
light('AREA', (-4.0, 5.0, 5.0), 2500, (0.35, 0.55, 1.0), 2.5, (0, 0, 2.5))      # 青いリム（左うしろ）
light('AREA', (0.5, -2.5, 9.0), 600, (0.85, 0.9, 1.0), 6.0, (0, 0, 0))          # 天井からの弱い光
light('SPOT', (0, -1.0, 8.5), 1500, (1.0, 0.92, 0.8), target=(0, 0, 0), spot=40)  # 足元のスポット（床の反射）
sc.world.use_nodes = True
bg = sc.world.node_tree.nodes.get('Background')
if bg: bg.inputs['Color'].default_value = (0.006, 0.008, 0.012, 1); bg.inputs['Strength'].default_value = 1.0

# ---------- カメラのボケ：注視点までの距離にピントを合わせる ----------
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 5.6
SHOTS, FPS, N, ease = M['SHOTS'], M['FPS'], M['N'], M['ease']
for f in range(N):
    t = f / FPS
    s = next(s for s in SHOTS if s[0] <= t < s[1] + 1e-9) if t < 42 else SHOTS[-1]
    u = ease((t - s[0]) / (s[1] - s[0]))
    p = Vector(s[2]).lerp(Vector(s[3]), u); tg = Vector(s[4]).lerp(Vector(s[5]), u)
    cam.data.dof.focus_distance = (tg - p).length
    cam.data.dof.keyframe_insert('focus_distance', frame=f)

# ---------- 書き出し ----------
out = os.path.join(HERE, 'frames_eevee'); os.makedirs(out, exist_ok=True)
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
if len(args) > 1 and args[0] == 'res': sc.render.resolution_percentage = int(args[1]); args = args[2:]
log = open(os.path.join(HERE, 'render_log.txt'), 'a', encoding='utf-8')
def render_frames(frames):
    t_all = time.time(); n = 0
    for f in frames:
        p = os.path.join(out, f'{f:04d}.jpg')
        if os.path.exists(p): continue
        t0 = time.time(); sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
        dt = time.time() - t0; n += 1
        print(f'frame {f} {dt:.1f}s'); log.write(f'frame {f} {dt:.2f}s\n'); log.flush()
    if n: log.write(f'TOTAL {n} frames {time.time() - t_all:.0f}s  avg {(time.time() - t_all) / n:.2f}s/frame\n'); log.flush()
mode = args[0]
if mode == 'test': render_frames(range(0, 60))
elif mode == 'full':
    a, b = (int(args[1]), int(args[2])) if len(args) >= 3 else (0, N)
    render_frames(range(a, b))
elif mode == 'still':
    render_frames([int(x) for x in args[1].split(',')])
log.close()

# ---------- 連番画像を mp4 にまとめる（音なし）：-- video ----------
if mode == 'video':
    import glob
    files = sorted(glob.glob(os.path.join(out, '*.jpg')))
    vs = bpy.data.scenes.new('video'); vs.render.resolution_x, vs.render.resolution_y = 1080, 1920
    vs.render.fps = 30; vs.frame_start = 1; vs.frame_end = len(files)
    se = vs.sequence_editor_create()
    coll = se.strips if hasattr(se, 'strips') else se.sequences
    st = coll.new_image('frames', files[0], 1, 1)
    for p in files[1:]: st.elements.append(os.path.basename(p))
    st.frame_final_duration = len(files)
    im = vs.render.image_settings
    try: im.media_type = 'VIDEO'
    except Exception: pass
    im.file_format = 'FFMPEG'
    vs.render.ffmpeg.format = 'MPEG4'; vs.render.ffmpeg.codec = 'H264'
    vs.render.ffmpeg.constant_rate_factor = 'HIGH'; vs.render.ffmpeg.ffmpeg_preset = 'GOOD'
    vs.render.filepath = os.path.join(HERE, 'mecha_eevee.mp4')
    with bpy.context.temp_override(scene=vs):
        bpy.ops.render.render(animation=True)
    print('video ->', vs.render.filepath)
