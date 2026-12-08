# Vista rápida de un .blend de modelos (para revisar lo que genera Infinigen): blender -b -P ver_modelos.py -- <in.blend> <out.jpg>
import bpy, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
sc = bpy.context.scene
obs = [o for o in sc.objects if o.type == "MESH"]
x = 0.0
for o in sorted(obs, key=lambda o: o.name):   # en fila, separados
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    mnx = min(v.x for v in bb); mxx = max(v.x for v in bb); mnz = min(v.z for v in bb)
    o.location.x += x - mnx; o.location.z -= mnz; x += (mxx - mnx) + 0.4
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (x / 2, -4.2, 1.8); cam.rotation_euler = (math.radians(72), 0, 0); cam.data.lens = 28
s = bpy.data.lights.new("sol", "SUN"); s.energy = 3; so = bpy.data.objects.new("sol", s); sc.collection.objects.link(so); so.rotation_euler = (0.8, 0.2, 0.6)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
pl = bpy.ops.mesh.primitive_plane_add(size=30)
sc.render.engine = "CYCLES"; sc.cycles.samples = 32
try:
    pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "OPTIX"; pr.get_devices()
    for d in pr.devices: d.use = True
    sc.cycles.device = "GPU"
except Exception: pass
sc.render.resolution_x = 1600; sc.render.resolution_y = 700
sc.render.filepath = a[1]; sc.render.image_settings.file_format = "JPEG"
bpy.ops.render.render(write_still=True)
