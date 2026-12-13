# Una casa del banco de principio a fin en Colab (con gráfica): muebles, texturas y render 360 de vista previa.
#   python programa/banco/colab_render.py [video_id] [Training|Validation]
# Las fotos de Apple y los renders se quedan en la máquina de Colab: NUNCA se suben al repositorio (es público).
import sys, os, json, glob, subprocess, tarfile, urllib.request, zipfile, time
AQUI = os.path.dirname(os.path.abspath(__file__)); PROG = os.path.dirname(AQUI); REPO = os.path.dirname(PROG)
VID = sys.argv[1] if len(sys.argv) > 1 else "41254555"; FOLD = sys.argv[2] if len(sys.argv) > 2 else "Training"
BASE = "/content" if os.path.isdir("/content") else os.path.expanduser("~")
BLENDER_URL = "https://download.blender.org/release/Blender5.3/blender-5.3.1-linux-x64.tar.xz"


def sh(*a, **k):
    print("$", " ".join(a), flush=True); subprocess.run(a, check=True, **k)


t0 = time.time()
GPU = subprocess.run("nvidia-smi -L", shell=True, capture_output=True).returncode == 0   # sin gráfica: render más pequeño
print("GPU" if GPU else "SIN GPU", flush=True)
sh(sys.executable, "-m", "pip", "install", "-q", "transformers>=4.44", "scipy", "pillow", "imageio", "imageio-ffmpeg")
# Blender (el mismo 5.3 que en el PC)
dirb = os.path.join(BASE, "blender-5.3.1-linux-x64")
if not os.path.exists(os.path.join(dirb, "blender")):
    f = os.path.join(BASE, "blender.tar.xz"); urllib.request.urlretrieve(BLENDER_URL, f); tarfile.open(f).extractall(BASE); os.remove(f)
# detector nuevo, guardado a trozos en la rama «modelos»
mod = os.path.join(BASE, "rtdetr_u15")
if not os.path.exists(os.path.join(mod, "model.safetensors")):
    sh("git", "-C", REPO, "fetch", "-q", "--depth", "1", "origin", "modelos"); os.makedirs(mod, exist_ok=True)
    def blob(n): return subprocess.run(["git", "-C", REPO, "show", "FETCH_HEAD:modelos/rtdetr_u15/" + n], check=True, capture_output=True).stdout
    for n in ("config.json", "preprocessor_config.json"): open(os.path.join(mod, n), "wb").write(blob(n))
    with open(os.path.join(mod, "model.safetensors.tmp"), "wb") as s:
        for i in range(4): s.write(blob(f"model.safetensors.part{i:02d}"))
    os.replace(os.path.join(mod, "model.safetensors.tmp"), os.path.join(mod, "model.safetensors"))
# ajustes de esta máquina (config.json no se sube)
c = json.load(open(os.path.join(PROG, "config.ejemplo.json"), encoding="utf8"))
c.update(blender=os.path.join(dirb, "blender"), trabajos=os.path.join(BASE, "trabajos"), modelo_propio=mod, ancho_render=2048 if GPU else 1024, muestras_render=64 if GPU else 16)
json.dump(c, open(os.path.join(PROG, "config.json"), "w"), indent=1)
# la casa de Apple
sys.path.insert(0, PROG); sys.path.insert(0, AQUI)
from nube import bajar, URL
H = os.path.join(BASE, "arkit", VID)
for f in (f"{VID}_3dod_annotation.json", "lowres_wide.traj"): bajar(f"{URL}/{FOLD}/{VID}/{f}", os.path.join(H, f))
for z in ("vga_wide", "vga_wide_intrinsics", "lowres_depth", "lowres_wide_intrinsics"):
    if not os.path.isdir(os.path.join(H, z)):
        bajar(f"{URL}/{FOLD}/{VID}/{z}.zip", os.path.join(H, z + ".zip"))
        zipfile.ZipFile(os.path.join(H, z + ".zip")).extractall(H); os.remove(os.path.join(H, z + ".zip"))
import desde_arkit, tuberia, etapa_medidas, etapa_objetos, etapa_escala, etapa_escena
from comun import Trabajo
tid = "arkit-" + VID; desde_arkit.main(H, tid); t = Trabajo(tid)


def paso(nombre, f):
    a = time.time(); print("==", nombre, flush=True); r = f(); print("==", nombre, round(time.time() - a), "s", flush=True); return r


paso("medidas", lambda: etapa_medidas.ejecutar(t))
obj = paso("muebles", lambda: etapa_objetos.ejecutar(t))
if etapa_escala.ejecutar(t, obj): etapa_medidas.ejecutar(t); etapa_objetos.ejecutar(t)
paso("texturas", lambda: etapa_escena.ejecutar(t))
paso("render", lambda: tuberia.blender(t, "previa"))
for r in sorted(glob.glob(t.ruta("resultado", "p*.jpg"))): print("RENDER", r)
print("TOTAL", round((time.time() - t0) / 60, 1), "min", flush=True)
