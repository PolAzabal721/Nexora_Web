# blender -b escena.blend -P dibujar_blender.py -- plan.json   → dibuja las vistas generales y las mismas que las fotos (la exposición es la que calculó el programa)
import bpy, sys, json, os
from mathutils import Matrix, Vector
P = json.load(open(sys.argv[sys.argv.index("--") + 1])); sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = P.get("muestras", 24); sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True; sc.cycles.max_bounces = 6
sc.render.use_persistent_data = True; sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 92
import math
exec(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "revelado.py"), encoding="utf8").read()); EV = sc.view_settings.exposure      # (26 dic) cada toma con la exposición que pondría el móvil; la de la casa entera es la de la que se parte


def toma(): (como_el_movil(EV) if P.get("como_el_movil", True) and sc.view_settings.use_curve_mapping else None); bpy.ops.render.render(write_still=True)


for i, v in enumerate(P["generales"]):
    c = bpy.data.cameras.new("v"); c.lens = v.get("lente", 16); o = bpy.data.objects.new("v", c); sc.collection.objects.link(o); f, t = Vector(v["desde"]), Vector(v["hacia"]); o.location = f; o.rotation_euler = (t - f).to_track_quat("-Z", "Y").to_euler(); sc.camera = o
    sc.render.resolution_x, sc.render.resolution_y = 900, 630; sc.render.filepath = os.path.join(P["salida"], f"general_{i}.jpg"); toma()
for c in P["fotos"]:                                                          # la misma cámara que la foto real
    R = Matrix([list(r) for r in c["R"]]) * c["escala"]; M = R.transposed() @ Matrix(((1, 0, 0), (0, -1, 0), (0, 0, -1))); d = bpy.data.cameras.new("m"); d.sensor_fit = "HORIZONTAL"; d.sensor_width = 36; d.lens = c["fx"] * 36 / c["w"]; d.shift_x = -(c["cx"] - c["w"] / 2) / c["w"]; d.shift_y = (c["cy"] - c["h"] / 2) / c["w"]; d.clip_start = 0.02
    o = bpy.data.objects.new("m", d); sc.collection.objects.link(o); o.matrix_world = Matrix.Translation(Vector(c["C"])) @ M.normalized().to_4x4(); sc.camera = o; sc.render.resolution_x, sc.render.resolution_y = c["w"], c["h"]; sc.render.filepath = os.path.join(P["salida"], "dibujo_" + os.path.basename(c["nombre"])); toma()
