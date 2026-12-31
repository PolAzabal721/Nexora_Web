# blender -b escena.blend -P misma.py -- camaras.json salida muestras foto1 foto2 ...   (la misma cámara que la foto real)
import bpy,sys,json,os
from mathutils import Matrix,Vector
a_=sys.argv[sys.argv.index("-P")+1]; a=sys.argv[sys.argv.index("--")+1:]; C={c["nombre"]:c for c in json.load(open(a[0]))}; sc=bpy.context.scene; sc.render.engine="CYCLES"; sc.cycles.device="CPU"; sc.cycles.samples=int(a[2]); sc.cycles.use_denoising=True; sc.cycles.max_bounces=6
exec("sc.view_settings.view_transform=os.environ[\"VT\"]" if "VT" in os.environ else ""); sc.view_settings.exposure=sc.view_settings.exposure if os.environ.get("EXPO")=="auto" else float(os.environ.get("EXPO","-1.0")); sc.render.image_settings.file_format="JPEG"; sc.render.image_settings.quality=93
import math
exec(open(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(a_)))), "revelado.py"), encoding="utf8").read()); EV=sc.view_settings.exposure
for n in a[3:]:
    c=C["v00/v00_%04d.jpg"%int(n)]; s=c["escala"]; R=Matrix([list(r) for r in c["R"]])*s
    M=R.transposed()@Matrix(((1,0,0),(0,-1,0),(0,0,-1))); d=bpy.data.cameras.new("m"); d.sensor_fit="HORIZONTAL"; d.sensor_width=36; d.lens=c["fx"]*36/c["w"]; d.shift_x=-(c["cx"]-c["w"]/2)/c["w"]; d.shift_y=(c["cy"]-c["h"]/2)/c["w"]; d.clip_start=.02
    o=bpy.data.objects.new("m",d); sc.collection.objects.link(o); o.matrix_world=Matrix.Translation(Vector(c["C"]))@M.normalized().to_4x4(); sc.camera=o; sc.render.resolution_x=c["w"]; sc.render.resolution_y=c["h"]; sc.render.resolution_percentage=int(os.environ.get("PCT","100")); sc.render.filepath=f"{a[1]}_{n}.jpg"; (como_el_movil(EV) if os.environ.get("MOVIL","1")=="1" and sc.view_settings.use_curve_mapping else None); bpy.ops.render.render(write_still=True)
