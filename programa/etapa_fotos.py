# Etapa 1: sacar fotogramas nítidos de cada vídeo (ffmpeg incluido en imageio-ffmpeg)
import os, glob, shutil, subprocess
import numpy as np
from PIL import Image
from comun import CFG


def nitidez(ruta):
    """varianza del laplaciano en gris (cuanto más alta, más nítida)"""
    a = np.asarray(Image.open(ruta).convert("L").resize((480, 270)), dtype=np.float32)
    lap = a[1:-1, 1:-1] * 4 - a[:-2, 1:-1] - a[2:, 1:-1] - a[1:-1, :-2] - a[1:-1, 2:]
    return float(lap.var())


def ejecutar(t):
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    videos = sorted(glob.glob(t.ruta("videos", "*")))
    if not videos:
        raise RuntimeError("No hay vídeos en el trabajo")
    total = 0
    for i, v in enumerate(videos):
        dest = t.ruta("fotos", "v%02d" % i)
        if os.path.isdir(dest) and len(os.listdir(dest)) > 10:
            total += len(os.listdir(dest)); continue
        tmp = t.ruta("tmp_fotos", "v%02d" % i); os.makedirs(tmp, exist_ok=True); os.makedirs(dest, exist_ok=True)
        fps = CFG.get("fotogramas_por_segundo", 3) * 2   # sacamos el doble y nos quedamos con el más nítido de cada pareja
        t.run(ff, "-hide_banner", "-loglevel", "error", "-i", v, "-vf", f"fps={fps},scale='if(gt(iw,ih),1920,-2)':'if(gt(iw,ih),-2,1920)'",
              "-q:v", "2", os.path.join(tmp, "f%05d.jpg"))
        fs = sorted(glob.glob(os.path.join(tmp, "*.jpg")))
        elegidas = []
        for k in range(0, len(fs), 2):
            par = fs[k:k + 2]
            elegidas.append(max(par, key=nitidez))
        # quitar las más borrosas (por debajo del 35 % de la mediana) y limitar el número
        nit = {f: nitidez(f) for f in elegidas}
        med = np.median(list(nit.values())) if nit else 0
        elegidas = [f for f in elegidas if nit[f] > 0.35 * med]
        mx = CFG.get("max_fotogramas_por_video", 180)
        if len(elegidas) > mx:
            idx = np.linspace(0, len(elegidas) - 1, mx).round().astype(int)
            elegidas = [elegidas[j] for j in idx]
        tiempos = {}
        for j, f in enumerate(elegidas):
            nombre = "v%02d_%04d.jpg" % (i, j); shutil.copy(f, os.path.join(dest, nombre))
            tiempos[f"v{i:02d}/{nombre}"] = (int(os.path.basename(f)[1:6]) - 1) / fps   # segundo del vídeo (para el banco de pruebas)
        import json
        json.dump(tiempos, open(t.ruta(f"tiempos_v{i:02d}.json"), "w"))
        shutil.rmtree(tmp, ignore_errors=True)
        total += len(elegidas)
        t.mensaje(f"Vídeo {i + 1}: {len(elegidas)} fotogramas nítidos")
    if total < 40:
        t.guardar_estado(peticiones=[{"tipo": "video", "texto": "El vídeo es muy corto: graba al menos 30 segundos girando despacio sobre ti mismo en el centro de la habitación, y luego recorre las paredes."}])
    return total
