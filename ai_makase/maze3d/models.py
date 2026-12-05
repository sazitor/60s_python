# マカセの3D迷路：Blenderのコードだけでモデルを作って、ゲーム用に書き出す
import bpy, math
bpy.ops.wm.read_factory_settings(use_empty=True)

def mat(name, col, rough=0.5, metal=0.0, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*col, 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if emit:
        p.inputs['Emission Color'].default_value = (*col, 1)
        p.inputs['Emission Strength'].default_value = emit
    return m

def only(obj):
    bpy.ops.object.select_all(action='DESELECT'); obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

def export(objs, path):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format='GLB')

# 玉（銀色のボール）
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, segments=48, ring_count=24)
ball = bpy.context.object; ball.name = 'ball'; bpy.ops.object.shade_smooth()
ball.data.materials.append(mat('ball', (0.85, 0.88, 0.95), 0.15, 1.0))
export([ball], 'assets/ball.glb')

# 壁ブロック（オレンジ、角を少し丸く）
bpy.ops.mesh.primitive_cube_add(size=1)
wall = bpy.context.object; wall.name = 'wall'
bev = wall.modifiers.new('bevel', 'BEVEL'); bev.width = 0.06; bev.segments = 3
only(wall); bpy.ops.object.modifier_apply(modifier='bevel')
wall.data.materials.append(mat('wall', (1.0, 0.22, 0.06), 0.45))
export([wall], 'assets/wall.glb')

# ゴール（光るリング＋旗）
bpy.ops.mesh.primitive_torus_add(major_radius=0.45, minor_radius=0.07)
ring = bpy.context.object; ring.name = 'goal_ring'
ring.data.materials.append(mat('goal', (0.3, 1.0, 0.6), 0.3, 0, 3.0))
bpy.ops.mesh.primitive_cylinder_add(radius=0.03, depth=1.2, location=(0, 0, 0.6))
pole = bpy.context.object; pole.name = 'goal_pole'
pole.data.materials.append(mat('pole', (0.9, 0.9, 0.9), 0.3))
bpy.ops.mesh.primitive_plane_add(size=0.4, location=(0.2, 0, 1.0))
flag = bpy.context.object; flag.name = 'goal_flag'; flag.rotation_euler = (math.radians(90), 0, 0)
flag.data.materials.append(mat('flag', (0.3, 1.0, 0.6), 0.5, 0, 1.0))
export([ring, pole, flag], 'assets/goal.glb')

# マカセ（テレビ型のマスコット）：箱の体、画面、アンテナ2本
tv = []
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.5))
body = bpy.context.object; body.scale = (1.0, 0.6, 0.8)
b2 = body.modifiers.new('bevel', 'BEVEL'); b2.width = 0.08; b2.segments = 4
only(body); bpy.ops.object.modifier_apply(modifier='bevel')
body.data.materials.append(mat('tv', (1.0, 0.25, 0.1), 0.5)); tv.append(body)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -0.31, 0.52))
scr = bpy.context.object; scr.scale = (0.78, 0.58, 1); scr.rotation_euler = (math.radians(90), 0, 0)
scr.data.materials.append(mat('screen', (0.05, 0.08, 0.12), 0.2, 0, 0.5)); tv.append(scr)
for sx in (-1, 1):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.025, depth=0.5, location=(0.18 * sx, 0, 1.05))
    an = bpy.context.object; an.rotation_euler = (0, math.radians(-25 * sx), 0)
    an.data.materials.append(mat('ant', (0.2, 0.2, 0.25), 0.4)); tv.append(an)
export(tv, 'assets/makase.glb')
print('exported')
