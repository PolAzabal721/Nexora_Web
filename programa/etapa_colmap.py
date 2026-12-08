# Etapa 2: cámaras y nube densa con COLMAP (GPU). Lee el resultado a matrices numpy.
import os, shutil
import numpy as np
from comun import CFG


def ejecutar(t):
    W = t.ruta("colmap"); os.makedirs(W, exist_ok=True)
    img = t.ruta("fotos")
    fused = os.path.join(W, "dense", "0", "fused.ply")
    if not os.path.exists(fused):
        t.mensaje("COLMAP: calculando cámaras y profundidad (puede tardar bastante)…")
        t.run(CFG["colmap"], "automatic_reconstructor", "--workspace_path", W, "--image_path", img,
              "--dense", "1", "--quality", "high", "--single_camera_per_folder", "1",
              "--data_type", "video", "--camera_model", "OPENCV", "--use_gpu", "1")
    sp = os.path.join(W, "sparse")
    modelos = sorted([d for d in os.listdir(sp)] if os.path.isdir(sp) else [])
    if not modelos:
        raise RuntimeError("COLMAP no pudo reconstruir la habitación: graba más despacio, con buena luz y sin tapar la cámara.")
    # el modelo con más imágenes es el bueno
    mejor, n_mejor = None, -1
    for m in modelos:
        txt = os.path.join(sp, m, "txt"); os.makedirs(txt, exist_ok=True)
        if not os.path.exists(os.path.join(txt, "images.txt")):
            t.run(CFG["colmap"], "model_converter", "--input_path", os.path.join(sp, m), "--output_path", txt, "--output_type", "TXT")
        n = sum(1 for _ in leer_imagenes(txt))
        if n > n_mejor:
            mejor, n_mejor = m, n
    total = len([1 for _, _, fs in os.walk(img) for f in fs if f.endswith(".jpg")])
    t.mensaje(f"COLMAP colocó {n_mejor} de {total} fotogramas")
    if n_mejor < 0.5 * total:
        t.guardar_estado(peticiones=(t.estado().get("peticiones") or []) + [{"tipo": "video", "texto":
            f"Solo pude situar {n_mejor} de {total} fotogramas. Graba otra vez más despacio, sin movimientos bruscos y con la luz encendida."}])
    t.escribir("colmap.json", {"modelo": os.path.join(sp, mejor), "txt": os.path.join(sp, mejor, "txt"), "fused": fused,
                               "dense": os.path.join(W, "dense", "0"), "imagenes": n_mejor, "total": total})


# ---------- lectura del modelo en texto ----------
def leer_camaras(txt):
    cams = {}
    for l in open(os.path.join(txt, "cameras.txt"), encoding="utf8"):
        if l.startswith("#") or not l.strip():
            continue
        p = l.split(); cid = int(p[0]); modelo = p[1]; w, h = int(p[2]), int(p[3]); par = list(map(float, p[4:]))
        if modelo in ("PINHOLE",):
            fx, fy, cx, cy = par[:4]; dist = [0, 0, 0, 0]
        elif modelo in ("SIMPLE_PINHOLE", "SIMPLE_RADIAL", "RADIAL"):
            fx = fy = par[0]; cx, cy = par[1], par[2]; dist = [par[3] if len(par) > 3 else 0, par[4] if len(par) > 4 else 0, 0, 0]
        else:  # OPENCV y parecidos
            fx, fy, cx, cy = par[:4]; dist = (par[4:8] + [0, 0, 0, 0])[:4]
        cams[cid] = dict(w=w, h=h, fx=fx, fy=fy, cx=cx, cy=cy, dist=dist)
    return cams


def q2r(q):
    w, x, y, z = q
    return np.array([[1 - 2 * y * y - 2 * z * z, 2 * x * y - 2 * w * z, 2 * x * z + 2 * w * y],
                     [2 * x * y + 2 * w * z, 1 - 2 * x * x - 2 * z * z, 2 * y * z - 2 * w * x],
                     [2 * x * z - 2 * w * y, 2 * y * z + 2 * w * x, 1 - 2 * x * x - 2 * y * y]])


def leer_imagenes(txt):
    lineas = [l for l in open(os.path.join(txt, "images.txt"), encoding="utf8") if not l.startswith("#")]
    for k in range(0, len(lineas) - 1, 2):
        p = lineas[k].split()
        if len(p) < 10:
            continue
        q = list(map(float, p[1:5])); tv = np.array(list(map(float, p[5:8])))
        R = q2r(q)
        yield dict(id=int(p[0]), nombre=p[9], cam=int(p[8]), R=R, t=tv, C=-R.T @ tv)


def leer_ply(ruta, normales=True):
    with open(ruta, "rb") as f:
        cab = b""
        while True:
            l = f.readline(); cab += l
            if l.strip() == b"end_header" or not l:
                break
        h = cab.decode(errors="ignore")
        n = int([l for l in h.splitlines() if l.startswith("element vertex")][0].split()[-1])
        props = [l.split() for l in h.splitlines() if l.startswith("property")]
        tipos = {"float": "<f4", "uchar": "u1", "double": "<f8", "int": "<i4"}
        dt = np.dtype([(p[2], tipos[p[1]]) for p in props])
        a = np.frombuffer(f.read(n * dt.itemsize), dt, count=n)
    P = np.stack([a["x"], a["y"], a["z"]], 1).astype(np.float64)
    C = np.stack([a["red"], a["green"], a["blue"]], 1).astype(np.uint8)
    N = np.stack([a["nx"], a["ny"], a["nz"]], 1).astype(np.float64) if normales and "nx" in a.dtype.names else None
    return P, C, N


def leer_profundidad(ruta):
    """mapas .bin de COLMAP (geométricos): cabecera 'w&h&c&' y floats"""
    with open(ruta, "rb") as f:
        cab = b""; amp = 0
        while amp < 3:
            c = f.read(1); cab += c
            if c == b"&":
                amp += 1
        w, h, ch = map(int, cab.decode().strip("&").split("&"))
        d = np.fromfile(f, np.float32)
    return d.reshape((ch, h, w)).transpose(1, 2, 0).squeeze()
