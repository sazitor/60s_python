# 昭和ジオラマ共通：草の島の上に、部品を1ステップずつ「上から落としてハメる」
# Workbench（速い）で 1080x1920。着地フレームを landings.json に書き出し、ハマる音をそこに置く
import bpy, math, json, os, random

FPS = 30
FALL = 9          # 落ちてくるフレーム数（0.3秒）
SETTLE = 4        # 着地後に少し沈んで戻る

def reset(res=(1080, 1920)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.fps = FPS
    sh = sc.display.shading
    sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'
    sh.show_shadows = True; sh.shadow_intensity = 0.35
    sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.cavity_ridge_factor = 0.6; sh.cavity_valley_factor = 0.8
    sh.show_specular_highlight = True
    sc.display.shadow_focus = 0.3
    sc.display.render_aa = '8'
    sc.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new('w'); sc.world = w; w.color = hexc('#9FD3F0')
    sh.background_type = 'WORLD'
    return sc

_mats = {}
def mat(col):
    key = tuple(round(c, 3) for c in col)
    if key not in _mats:
        m = bpy.data.materials.new('m%d' % len(_mats)); m.diffuse_color = (*col, 1); m.roughness = 0.6
        _mats[key] = m
    return _mats[key]

def hexc(h):
    # 画面で見える色（sRGB）を、Blenderの色（リニア）に直す。直さないと白っぽく色あせる
    h = h.lstrip('#'); return tuple(((int(h[i:i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in (0, 2, 4))

def box(loc, size, col, bevel=0.0, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.scale = size
    if bevel:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 2
    o.data.materials.append(mat(hexc(col) if isinstance(col, str) else col)); return o

def cyl(loc, r, d, col, verts=16, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=d, location=loc, rotation=rot); o = bpy.context.object
    o.data.materials.append(mat(hexc(col) if isinstance(col, str) else col)); return o

def sph(loc, r, col, seg=12):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=loc); o = bpy.context.object
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat(hexc(col) if isinstance(col, str) else col)); return o

def text(s, loc, size, col, rot=(math.radians(90), 0, 0), font='/root/.fonts/DelaGothicOne-Regular.ttf', depth=0.02):
    bpy.ops.object.text_add(location=loc, rotation=rot); o = bpy.context.object
    o.data.body = s; o.data.size = size; o.data.extrude = depth; o.data.align_x = 'CENTER'; o.data.align_y = 'CENTER'
    o.data.font = bpy.data.fonts.load(font)
    o.data.materials.append(mat(hexc(col) if isinstance(col, str) else col)); return o

def island(w=9, d=9, seed=3):
    """草の島：土の厚みと、まわりに低ポリの木"""
    random.seed(seed)
    box((0, 0, -0.55), (w, d, 1.0), '#8A5A3B', 0.15)
    box((0, 0, 0.0), (w, d, 0.12), '#7DBF6A', 0.12)
    trees = []
    for i in range(14):
        a = random.uniform(0, math.tau); rr = random.uniform(0.40, 0.48)
        x, y = math.cos(a) * w * rr, math.sin(a) * d * rr
        if y < -d * 0.25 and abs(x) < w * 0.3: continue   # 手前の真ん中は空ける（店が見えるように）
        h = random.uniform(0.5, 0.9)
        bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=h * 0.45, depth=h * 1.4, location=(x, y, 0.06 + h * 0.7))
        c = bpy.context.object; c.data.materials.append(mat(hexc('#3E9B5A'))); trees.append(c)
    return trees

def group(objs):
    """部品をまとめて1つの親（空）にぶら下げる。落とすのは親だけ"""
    e = bpy.data.objects.new('g', None); bpy.context.scene.collection.objects.link(e)
    bpy.context.view_layer.update()
    for o in objs:
        mw = o.matrix_world.copy(); o.parent = e; o.matrix_world = mw
    return e

def drop(e, f_land, h=3.5):
    """f_land で着地。その前は上空（見えない）。着地で少しつぶれて戻る"""
    z0 = e.location.z
    e.scale = (1, 1, 1)
    e.location.z = z0 + 60; e.keyframe_insert('location', frame=0)
    e.location.z = z0 + 60; e.keyframe_insert('location', frame=max(0, f_land - FALL - 1))
    e.location.z = z0 + h; e.keyframe_insert('location', frame=f_land - FALL)
    e.location.z = z0; e.keyframe_insert('location', frame=f_land)
    for f, s in ((f_land, (1.06, 1.06, 0.9)), (f_land + SETTLE, (0.98, 0.98, 1.03)), (f_land + SETTLE * 2, (1, 1, 1))):
        e.scale = s; e.keyframe_insert('scale', frame=f)
    e.scale = (1, 1, 1); e.keyframe_insert('scale', frame=f_land - 1)
    fc = e.animation_data.action.fcurves if hasattr(e.animation_data.action, 'fcurves') else []
    for c in fc:
        for k in c.keyframe_points: k.interpolation = 'LINEAR'

def camera(target=(0, 0, 1.0), dist=17, el=34, az0=-28, az1=-18, frames=720, lens=50):
    bpy.ops.object.camera_add(); cam = bpy.context.object; cam.data.lens = lens; bpy.context.scene.camera = cam
    tgt = bpy.data.objects.new('tgt', None); bpy.context.scene.collection.objects.link(tgt); tgt.location = target
    c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    for f, az in ((0, az0), (frames, az1)):
        a = math.radians(az); e = math.radians(el)
        cam.location = (math.sin(a) * dist * math.cos(e), -math.cos(a) * dist * math.cos(e), target[2] + dist * math.sin(e))
        cam.keyframe_insert('location', frame=f)
    return cam

def render(out_dir, frames, stills=None):
    sc = bpy.context.scene; os.makedirs(out_dir, exist_ok=True)
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
    for f in (stills or range(frames[0], frames[1] + 1)):
        sc.frame_set(f); sc.render.filepath = os.path.join(out_dir, '%04d.jpg' % f)
        bpy.ops.render.render(write_still=True)
