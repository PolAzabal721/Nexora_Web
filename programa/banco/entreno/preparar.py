# Prepara fotos de ENTRENAMIENTO para un detector de muebles propio, a partir de ARKitScenes (Apple).
# Apple da, para miles de habitaciones, el vídeo + la posición del iPad + la profundidad + las cajas 3D de cada mueble
# medidas a mano. Proyectando cada caja 3D en las fotos (y mirando con la profundidad qué parte se ve de verdad) salen
# cajas 2D etiquetadas solas: miles de ejemplos de «esto es un armario / una silla / una cama…» en casas reales.
# - NUNCA usa las 40 casas del banco (lista.json): esas son el examen.
# - Baja solo las fotos que necesita (lectura parcial de los zip de Apple con peticiones HTTP «Range»), no el vídeo entero.
# - Endereza las fotos igual que desde_arkit.py (el detector verá las fotos como las ve el programa).
# - Las fotos son solo para entrenar en el PC de Pol; no se publican ni se suben al repo.
#   python banco/entreno/preparar.py <carpeta_salida> <n_videos> [fotos_por_video] [parte partes]
# Deja <salida>/imgs/*.jpg y <salida>/anotaciones.jsonl (una línea por foto: archivo, ancho, alto, cajas[[x0,y0,x1,y1,clase]]).
# Se puede cortar y volver a lanzar: sigue por donde iba (hecho.txt).
import sys, os, io, json, csv, math, random, zipfile, urllib.request, time
import numpy as np
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__)); BANCO = os.path.dirname(AQUI)
sys.path.insert(0, BANCO)
from desde_arkit import rodrigues, ts_de
URL = "https://docs-assets.developer.apple.com/ml-research/datasets/arkitscenes/v1/raw"
CLASES = ["cabinet", "refrigerator", "shelf", "stove", "bed", "sink", "washer", "toilet", "bathtub", "oven",
          "dishwasher", "fireplace", "stool", "chair", "table", "tv_monitor", "sofa"]


class Rango(io.RawIOBase):
    """archivo remoto que se lee a trozos (HTTP Range): zipfile solo pide el índice y los archivos que se abren"""
    def __init__(self, url):
        self.url, self.pos = url, 0
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=60) as r: self.n = int(r.headers["Content-Length"])
    def seekable(self): return True
    def readable(self): return True
    def tell(self): return self.pos
    def seek(self, off, whence=0):
        self.pos = off if whence == 0 else self.pos + off if whence == 1 else self.n + off; return self.pos
    def readinto(self, b):
        if self.pos >= self.n: return 0
        fin = min(self.n, self.pos + len(b)) - 1
        for k in range(4):
            try:
                with urllib.request.urlopen(urllib.request.Request(self.url, headers={"Range": f"bytes={self.pos}-{fin}"}), timeout=120) as r: d = r.read()
                break
            except Exception:
                if k == 3: raise
                time.sleep(3)
        b[:len(d)] = d; self.pos += len(d); return len(d)


def zip_remoto(url):
    return zipfile.ZipFile(io.BufferedReader(Rango(url), buffer_size=1 << 16))


def leer(url):
    with urllib.request.urlopen(url, timeout=120) as r: return r.read()


def puntos_caja(cen, ejes, lados, n=7):
    """puntos repartidos por las 6 caras de la caja 3D (en el mundo de Apple)"""
    g = (np.arange(n) + 0.5) / n - 0.5; A, B = np.meshgrid(g, g); A, B = A.ravel(), B.ravel(); P = []
    for i in range(3):
        j, k = [x for x in range(3) if x != i]
        for s in (-0.5, 0.5):
            L = np.zeros((len(A), 3)); L[:, i] = s; L[:, j] = A; L[:, k] = B; P.append(L)
    L = np.concatenate(P) * lados
    return cen + L @ ejes   # filas de «ejes» = ejes de la caja


def un_video(vid, fold, salida, n_fotos):
    base = f"{URL}/{fold}/{vid}"
    ann = json.loads(leer(f"{base}/{vid}_3dod_annotation.json"))["data"]
    cajas = []
    for d in ann:
        if d["label"] not in CLASES: continue
        sg = d.get("segments", {}); ob = sg.get("obbAligned") or sg.get("obb") or d
        cajas.append((CLASES.index(d["label"]), puntos_caja(np.array(ob["centroid"]), np.array(ob["normalizedAxes"]).reshape(3, 3), np.array(ob["axesLengths"]))))
    if not cajas: return 0
    traj = []
    for l in leer(f"{base}/lowres_wide.traj").decode().splitlines():
        v = [float(x) for x in l.split()]
        if len(v) == 7: traj.append((v[0], rodrigues(np.array(v[1:4])), np.array(v[4:7])))
    TT = np.array([x[0] for x in traj])
    zf, zi = zip_remoto(f"{base}/vga_wide.zip"), zip_remoto(f"{base}/vga_wide_intrinsics.zip")
    zd, zdi = zip_remoto(f"{base}/lowres_depth.zip"), zip_remoto(f"{base}/lowres_wide_intrinsics.zip")
    fotos = sorted([n for n in zf.namelist() if n.endswith(".png")], key=ts_de)
    fotos = [f for f in fotos if TT[0] <= ts_de(f) <= TT[-1]]
    intr = {os.path.basename(n).rsplit(".", 1)[0]: n for n in zi.namelist() if n.endswith(".pincam")}
    profs = sorted([n for n in zd.namelist() if n.endswith(".png")], key=ts_de); TP = np.array([ts_de(p) for p in profs])
    dintr = {os.path.basename(n).rsplit(".", 1)[0]: n for n in zdi.namelist() if n.endswith(".pincam")}
    if len(fotos) < 10 or len(profs) < 10: return 0
    # giro de las fotos (igual que desde_arkit.py)
    GIROS = {0: np.eye(3), 90: np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1.]]), 180: np.diag([-1, -1, 1.]), 270: np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.]])}
    votos = {g_: 0 for g_ in GIROS}
    for f in fotos[::10]:
        uc = traj[int(np.argmin(np.abs(TT - ts_de(f))))][1] @ np.array([0, 0, 1.0])
        votos[min(GIROS, key=lambda g_: (GIROS[g_] @ uc)[1])] += 1
    giro = max(votos, key=votos.get)
    PIL_GIRO = {0: None, 90: Image.ROTATE_90, 180: Image.ROTATE_180, 270: Image.ROTATE_270}[giro]
    hechas = 0
    with open(os.path.join(salida, "anotaciones.jsonl"), "a") as fa:
        for f in [fotos[i] for i in np.linspace(0, len(fotos) - 1, n_fotos).round().astype(int)]:
            ts = ts_de(f); b_ = os.path.basename(f).rsplit(".", 1)[0]
            if b_ not in intr: continue
            j = int(np.argmin(np.abs(TP - ts)))
            if abs(TP[j] - ts) > 0.06: continue
            _, R, tv = traj[int(np.argmin(np.abs(TT - ts)))]
            w, h, fx, fy, cx, cy = map(float, zi.read(intr[b_]).decode().split())
            D = np.asarray(Image.open(io.BytesIO(zd.read(profs[j])))).astype(np.float32) / 1000.0
            db = os.path.basename(profs[j]).rsplit(".", 1)[0]
            if db in dintr: dw, dh, dfx, dfy, dcx, dcy = map(float, zdi.read(dintr[db]).decode().split())
            else: dfx, dfy, dcx, dcy = fx * D.shape[1] / w, fy * D.shape[0] / h, cx * D.shape[1] / w, cy * D.shape[0] / h
            lista = []
            for cl, Pw in cajas:
                Pc = Pw @ R.T + tv; z = Pc[:, 2]; ok = z > 0.1
                if ok.sum() < 5: continue
                u = fx * Pc[:, 0] / np.maximum(z, 1e-3) + cx; v = fy * Pc[:, 1] / np.maximum(z, 1e-3) + cy
                ok &= (u >= 0) & (u < w) & (v >= 0) & (v < h)
                if ok.sum() < 5: continue
                # ¿se ve de verdad? (la profundidad medida en ese píxel no está claramente por delante del punto)
                du = np.clip(((Pc[:, 0] / np.maximum(z, 1e-3)) * dfx + dcx).astype(int), 0, D.shape[1] - 1)
                dv = np.clip(((Pc[:, 1] / np.maximum(z, 1e-3)) * dfy + dcy).astype(int), 0, D.shape[0] - 1)
                dm = D[dv, du]; vis = ok & (dm > 0) & (dm > z - 0.15 - 0.05 * z)
                if vis.sum() < max(6, 0.12 * ok.sum()): continue
                x0, x1, y0, y1 = u[vis].min(), u[vis].max(), v[vis].min(), v[vis].max()
                if (x1 - x0) < 20 or (y1 - y0) < 20: continue
                lista.append([float(x0), float(y0), float(x1), float(y1), cl])
            if not lista: continue
            im = Image.open(io.BytesIO(zf.read(f))).convert("RGB")
            # girar foto y cajas
            W, Hh = im.size
            def gb(b):
                x0, y0, x1, y1, c = b
                if giro == 0: return b
                if giro == 180: return [W - x1, Hh - y1, W - x0, Hh - y0, c]
                if giro == 90: return [y0, W - x1, y1, W - x0, c]   # PIL ROTATE_90 = antihorario
                return [Hh - y1, x0, Hh - y0, x1, c]
            if PIL_GIRO is not None: im = im.transpose(PIL_GIRO)
            nombre = f"{vid}_{hechas:03d}.jpg"; im.save(os.path.join(salida, "imgs", nombre), quality=90)
            fa.write(json.dumps(dict(archivo=nombre, video=vid, ancho=im.size[0], alto=im.size[1], cajas=[[round(x, 1) for x in gb(b)[:4]] + [b[4]] for b in lista])) + "\n")
            hechas += 1
    return hechas


def main(salida, n_videos, n_fotos=30, parte=0, partes=1):
    os.makedirs(os.path.join(salida, "imgs"), exist_ok=True)
    examen = {h["video_id"] for h in json.load(open(os.path.join(BANCO, "lista.json")))}
    filas = [f for f in csv.DictReader(open(os.path.join(BANCO, "raw_train_val_splits.csv"))) if f["fold"] == "Training" and f["video_id"] not in examen]
    random.Random(5).shuffle(filas)
    hecho_f = os.path.join(salida, "hecho.txt"); hecho = set(open(hecho_f).read().split()) if os.path.exists(hecho_f) else set()
    total = 0
    for f in filas[:n_videos][parte::partes]:   # varias a la vez: cada una su trozo y su carpeta
        if f["video_id"] in hecho: continue
        t0 = time.time()
        try: n = un_video(f["video_id"], f["fold"], salida, n_fotos)
        except Exception as e: print("fallo", f["video_id"], e, flush=True); n = 0
        open(hecho_f, "a").write(f["video_id"] + "\n"); total += n
        print(time.strftime("%H:%M:%S"), f["video_id"], n, "fotos", round(time.time() - t0), "s; total", total, flush=True)
    print("PREPARADO", total, flush=True)


if __name__ == "__main__":
    a = sys.argv
    main(a[1], int(a[2]), int(a[3]) if len(a) > 3 else 30, int(a[4]) if len(a) > 4 else 0, int(a[5]) if len(a) > 5 else 1)
