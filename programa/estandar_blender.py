# Estándar de calidad: fotografía el salón HECHO A MANO (la referencia) desde las mismas cámaras que las fichas del programa,
# para comparar con la misma regla. Se ejecuta DENTRO de Blender y NUNCA guarda el .blend de referencia.
#   blender -b <salon_a_mano.blend> -P estandar_blender.py -- <trabajo> <a_mano.json>
# a_mano.json: {"A": 3x3, "b": [3]} que pasa coordenadas del trabajo (metros) a las del salón hecho a mano.
import bpy, sys, os, json
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index("--") + 1:]; T = a[0]; tr = json.load(open(a[1]))
A = Matrix(tr["A"]); b = Vector(tr["b"]); Ai = A.inverted()
sc = bpy.context.scene
cams = {c["nombre"]: c for c in json.load(open(os.path.join(T, "camaras.json"), encoding="utf8"))}
usadas = json.load(open(os.path.join(T, "fichas", "camaras.json")))
sc.render.engine = "CYCLES"
try:
    pr = bpy.context.preferences.addons["cycles"].preferences
    for tipo_ in ("OPTIX", "CUDA"):
        try:
            pr.compute_device_type = tipo_; pr.get_devices()
            if any(d.type == tipo_ for d in pr.devices): break
        except Exception: pass
    for d in pr.devices: d.use = d.type != "CPU"
    sc.cycles.device = "GPU"
except Exception as e: print("sin GPU", e)
sc.cycles.samples = 24; sc.cycles.use_denoising = True
sc.render.image_settings.file_format = "JPEG"; sc.render.use_persistent_data = True
os.makedirs(os.path.join(T, "fichas_ref"), exist_ok=True)
for oid, nombre in usadas.items():
    if not nombre or nombre not in cams: continue
    c = cams[nombre]
    R = Matrix([list(r) for r in c["R"]]) @ Ai          # mundo(a mano) -> cámara
    C = A @ Vector(c["C"]) + b
    Mcw = R.inverted().normalized() @ Matrix(((1, 0, 0), (0, -1, 0), (0, 0, -1)))
    cd = bpy.data.cameras.new(f"ref{oid}"); cd.sensor_fit = "HORIZONTAL"; cd.sensor_width = 36
    cd.lens = c["fx"] * 36 / c["w"]; cd.clip_start = 0.02
    cd.shift_x = -(c["cx"] - c["w"] / 2) / c["w"]; cd.shift_y = (c["cy"] - c["h"] / 2) / c["w"]
    cam = bpy.data.objects.new(f"ref{oid}", cd); sc.collection.objects.link(cam)
    cam.matrix_world = Matrix.Translation(C) @ Mcw.to_4x4()
    sc.camera = cam; sc.render.resolution_x = 640; sc.render.resolution_y = int(640 * c["h"] / c["w"]); sc.render.resolution_percentage = 100
    sc.render.filepath = os.path.join(T, "fichas_ref", f"obj{int(oid):02d}.jpg"); bpy.ops.render.render(write_still=True)
    print("REF OK", oid, flush=True)
print("FIN REF")
# sin guardar: el salón a mano no se toca
