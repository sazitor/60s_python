# 機体の形から、物理用の「当たり判定の箱」と重さを取り出して JSON に書く（Blender の中で動かす）
#   blender -b -P export_proxy.py -- rival        → proxy_rival.json
#   blender -b -P export_proxy.py -- heavy        → proxy_heavy.json（重作業メカ mecha.py の完成形）
# 重さ：部品ごとの体積（箱・円柱・球の形どおり）× 同じ密度 RHO。2機とも同じ決まりで計算する
import sys, os, json, math, runpy
HERE = os.path.dirname(os.path.abspath(__file__))
ROOTDIR = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOTDIR, 'blender_mecha')); sys.path.insert(0, os.path.join(ROOTDIR, 'blender_rival'))
import bpy
from mathutils import Vector, Matrix

RHO = 600.0   # kg/m3：中が空洞の機械としての平均密度（2機共通の仮定）
which = sys.argv[-1]

def shape_kind(o):
    n = o.data.name.lower()
    if 'cylinder' in n: return 'cyl'
    if 'sphere' in n: return 'sph'
    return 'box'

FILL = {'box': 1.0, 'cyl': math.pi / 4, 'sph': math.pi / 6}

def boxes_of(objs, base_inv, skip=lambda o: False):
    out = []
    for o in objs:
        if o.type != 'MESH' or skip(o): continue
        bb = [Vector(c) for c in o.bound_box]
        lo = Vector((min(c.x for c in bb), min(c.y for c in bb), min(c.z for c in bb)))
        hi = Vector((max(c.x for c in bb), max(c.y for c in bb), max(c.z for c in bb)))
        M = base_inv @ o.matrix_world
        loc, rot, scl = M.decompose()
        half = [(hi[i] - lo[i]) / 2 * abs(scl[i]) for i in range(3)]
        if min(half) < 0.004: continue          # 床の線など、厚みのないもの
        c = M @ ((lo + hi) / 2)
        k = shape_kind(o)
        vol = 8 * half[0] * half[1] * half[2] * FILL[k]
        grp = o.parent.name if o.parent else ''
        out.append({'name': o.name, 'group': grp, 'foot': 'foot' in grp.lower(), 'pos': list(c), 'quat': [rot.w, rot.x, rot.y, rot.z], 'half': half, 'kind': k, 'mass': vol * RHO})
    return out

if which == 'rival':
    from kit import reset
    import rival_model as RM
    reset()
    R = RM.build(); RM.guard_pose(R)
    objs = RM.robot_objects(R)
    base_inv = R.root.matrix_world.inverted()
    is_wheel = lambda o: o.name.startswith('R_wheel')
    boxes = boxes_of(objs, base_inv, skip=is_wheel)
    wheels = [{'pos': [s * RM.FOOT_X, y, RM.WHEEL_R], 'r': RM.WHEEL_R, 'w': RM.WHEEL_W, 'side': 'L' if s > 0 else 'R', 'kind': k}
              for s in (1, -1) for y, k in zip(RM.WHEEL_Y, RM.WHEEL_KIND)]
    drive = {'vmax': RM.VMAX, 'accel_max': RM.ACCEL_MAX}   # 速い：車輪の周速の上限 m/s と加速度の上限
    title = 'ライバル機'
else:
    M = runpy.run_path(os.path.join(ROOTDIR, 'blender_mecha', 'mecha.py'), run_name='mecha_build')
    sc = bpy.context.scene
    sc.frame_set(1245)                   # 組み上がって一歩踏み出した後（41.5秒）
    root = bpy.data.objects['ROOT']
    base_inv = root.matrix_world.inverted()
    objs = M['ROBOT_OBJS']
    boxes = boxes_of(objs, base_inv)
    # 足裏の車輪（後付け）：片足3個。足の箱 (x, -0.15, 0.17) 大きさ (0.82, 1.3, 0.34) の下に埋めて、4cm だけ下に出す
    WR = 0.12
    wheels = [{'pos': [s * 0.78, y, WR - 0.04], 'r': WR, 'w': 0.30, 'side': 'L' if s > 0 else 'R', 'kind': 'drive'} for s in (1, -1) for y in (-0.62, -0.15, 0.32)]
    drive = {'vmax': 2.0, 'accel_max': 1.2}   # 重い：遅いが、全部の車輪にモーター（押す力は摩擦で決まる）
    title = '重作業メカ'

mass = sum(b['mass'] for b in boxes)
com = sum((Vector(b['pos']) * b['mass'] for b in boxes), Vector()) / mass
zmin = min(b['pos'][2] - max(b['half']) for b in boxes)
json.dump({'name': which, 'title': title, 'rho': RHO, 'mass': mass, 'com': list(com), 'boxes': boxes, 'wheels': wheels, 'drive': drive,
           'height': max(b['pos'][2] + max(b['half']) for b in boxes)},
          open(os.path.join(HERE, 'proxy_%s.json' % which), 'w'), ensure_ascii=False, indent=1)
print('PROXY', which, 'boxes', len(boxes), 'mass %.0f kg' % mass, 'com', ['%.2f' % v for v in com])
