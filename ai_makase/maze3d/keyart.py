# ゲームの迷路（ステージ3）をBlenderで組んで、きれいな1枚絵にする（サムネ・紹介用）
import bpy, json, math
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
sc.eevee.taa_render_samples = 32
G = json.load(open('assets/grids.json'))[2]
H, W = len(G), len(G[0])

def mat(name, col, rough=0.5, metal=0.0, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*col, 1)
    p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
    if emit:
        p.inputs['Emission Color'].default_value = (*col, 1); p.inputs['Emission Strength'].default_value = emit
    return m

wood = bpy.data.materials.new('wood'); wood.use_nodes = True
nt = wood.node_tree; tex = nt.nodes.new('ShaderNodeTexImage')
tex.image = bpy.data.images.load(__import__('os').path.abspath('assets/wood.jpg'))
nt.links.new(tex.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color'])

bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -0.15)); fl = bpy.context.object
fl.scale = (W, H, 0.3); fl.data.materials.append(wood)
wall_m = mat('wall', (1.0, 0.25, 0.07), 0.45)
hole_m = mat('hole', (0, 0, 0), 1.0)
for r in range(H):
    for c in range(W):
        x, y = c - (W - 1) / 2, -(r - (H - 1) / 2)
        ch = G[r][c]
        if ch == '#':
            bpy.ops.mesh.primitive_cube_add(size=0.98, location=(x, y, 0.5)); o = bpy.context.object
            bv = o.modifiers.new('b', 'BEVEL'); bv.width = 0.06; bv.segments = 3
            o.data.materials.append(wall_m)
        elif ch == 'O':
            bpy.ops.mesh.primitive_cylinder_add(radius=0.42, depth=0.02, location=(x, y, 0.005)); bpy.context.object.data.materials.append(hole_m)
        elif ch == 'G':
            bpy.ops.mesh.primitive_torus_add(major_radius=0.42, minor_radius=0.07, location=(x, y, 0.1)); bpy.context.object.data.materials.append(mat('goal', (0.2, 1.0, 0.5), 0.3, 0, 4))
        elif ch == 'S':
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.35, location=(x + 0.25, y, 0.35), segments=48, ring_count=24)
            bpy.ops.object.shade_smooth(); bpy.context.object.data.materials.append(mat('ball', (0.9, 0.92, 0.97), 0.12, 1.0))

bpy.ops.object.light_add(type='SUN'); sun = bpy.context.object; sun.data.energy = 3.5
sun.rotation_euler = (math.radians(35), math.radians(-25), math.radians(20))
bpy.ops.object.light_add(type='AREA', location=(0, -6, 8)); a = bpy.context.object; a.data.energy = 600; a.data.size = 8
a.rotation_euler = (math.radians(35), 0, 0)
bpy.ops.object.camera_add(location=(0, -17, 25)); cam = bpy.context.object
cam.rotation_euler = (math.radians(33), 0, 0); cam.data.lens = 46; sc.camera = cam  # 1回目は近すぎて迷路が切れた
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.012, 0.016, 0.04, 1)
import os; sc.render.filepath = os.path.abspath('keyart.png')  # 「//」の書き方は .blend ファイルがないと使えない
bpy.ops.render.render(write_still=True)
print('rendered')
