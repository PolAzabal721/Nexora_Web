# (1 ene) el suelo salía girado 90 grados: las tablas atravesadas y las baldosas que no son cuadradas, estiradas
import os, sys, json, shutil, subprocess
import pytest
AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BL = os.environ.get("BLENDER") or shutil.which("blender") or next((p for p in ("/home/claude/w/blender-5.3.1-linux-x64/blender",) if os.path.exists(p)), None)
GUION = """
import sys, json, os, bpy
import numpy as np
P, D = sys.argv[sys.argv.index("--") + 1:][:2]
s = open(P + "/constructor_blender.py", encoding="utf8").read(); i = s.index('exec(open(os.path.join(AQUI_PROG, "modelos_grandes.py")'); i = s.index("\\n", i); __file__ = P + "/constructor_blender.py"; sys.argv = ["b", "--", D, "solo_escena"]; exec(compile(s[:i], "c", "exec"))
w, h, nx, ny = 48, 96, 10, 4; T = np.zeros((h * ny, w * nx, 4), np.float32); T[..., 3] = 1      # baldosas de 12 x 24 cm
for j in range(ny):
    for i in range(nx): T[j * h:(j + 1) * h, i * w:(i + 1) * w, :3] = (i + j) % 2
im = bpy.data.images.new("b", T.shape[1], T.shape[0]); im.pixels.foreach_set(T.ravel()); im.filepath_raw = D + "/b.png"; im.file_format = "PNG"; im.save(); R = {}
for g_ in (0, 90):
    for ob in list(bpy.data.objects): bpy.data.objects.remove(ob)
    m = mat(f"m_suelo{g_}", img=D + "/b.png", tile=(1.2, 0.96), rough=1.0); mapa_de_suelo(m, g_); ob = malla("s", [(0, 0, 0), (1.2, 0, 0), (1.2, 1.2, 0), (0, 1.2, 0)], [(0, 1, 2, 3)], [m])
    c = bpy.data.cameras.new("c"); c.type = "ORTHO"; c.ortho_scale = 1.2; co = bpy.data.objects.new("c", c); sc.collection.objects.link(co); co.location = (.6, .6, 2); sc.camera = co; l = bpy.data.lights.new("l", "SUN"); l.energy = 3; lo = bpy.data.objects.new("l", l); sc.collection.objects.link(lo)
    sc.render.engine = "CYCLES"; sc.cycles.samples = 4; sc.render.resolution_x = sc.render.resolution_y = 240; sc.render.resolution_percentage = 100; sc.render.image_settings.file_format = "PNG"; sc.render.filepath = D + f"/r{g_}.png"; bpy.ops.render.render(write_still=True)
"""


@pytest.mark.skipif(not BL, reason="sin Blender")
def test_la_baldosa_mide_lo_que_mide(tmp_path):
    import numpy as np
    from PIL import Image
    os.makedirs(tmp_path / "texturas"); json.dump(dict(medidas=dict(caja=dict(x0=0, x1=4, y0=0, y1=4), alto=2.5), paredes=[], suelo={}, techo={}, objetos=[], puntos=[], render={}), open(tmp_path / "escena.json", "w"))
    (tmp_path / "g.py").write_text(GUION); r = subprocess.run([BL, "-b", "-P", str(tmp_path / "g.py"), "--", AQUI, str(tmp_path)], capture_output=True, text=True, timeout=600)
    for g_, an, al in ((0, 12, 24), (90, 24, 12)):
        assert (tmp_path / f"r{g_}.png").exists(), r.stdout[-1500:] + r.stderr[-1500:]
        a = np.asarray(Image.open(tmp_path / f"r{g_}.png").convert("L")).astype(float); b = a > (a.max() + a.min()) / 2
        for L, q in ((b, an), (b.T, al)):                                     # a lo largo de x, y a lo largo de y
            t = [np.diff(k) for k in (np.flatnonzero(np.diff(f.astype(int))) for f in L[10:-10:7]) if len(k) > 2]; assert abs(float(np.median(np.concatenate(t))) * 120 / 240 - q) < 1.0
