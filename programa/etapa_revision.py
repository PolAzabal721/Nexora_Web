# Etapa 6: revisar mueble a mueble. Compara la silueta del modelo de Blender con la silueta real (puntos del vídeo)
# en varias fotos; si no cuadra, lo reajusta solo; si sigue sin cuadrar usa la malla real; y si faltan vistas,
# pide exactamente qué grabar.
import os, json, math
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from comun import CFG
import geometria as g

ESC = 0.25   # las siluetas se comparan a 1/4 de resolución


def mascara_real(cam, P):
    w, h = int(cam.w * ESC), int(cam.h * ESC)
    u, v, z = cam.proyectar(P); ok = z > 0
    m = np.zeros((h, w), bool)
    iu = np.clip((u[ok] * ESC).astype(int), 0, w - 1); iv = np.clip((v[ok] * ESC).astype(int), 0, h - 1)
    m[iv, iu] = True
    m = ndimage.binary_dilation(m, iterations=2); m = ndimage.binary_closing(m, iterations=3); m = ndimage.binary_fill_holes(m)
    return ndimage.binary_erosion(m, iterations=1)


def mascara_modelo(cam, V, F):
    w, h = int(cam.w * ESC), int(cam.h * ESC)
    u, v, z = cam.proyectar(V)
    im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im)
    ok = z > 0
    for a, b, c in F:
        if ok[a] and ok[b] and ok[c]:
            d.polygon([(u[a] * ESC, v[a] * ESC), (u[b] * ESC, v[b] * ESC), (u[c] * ESC, v[c] * ESC)], fill=255)
    return np.asarray(im) > 0


def iou(a, b):
    i = (a & b).sum(); u = (a | b).sum()
    return i / u if u else 0.0


def transformar(V, b, aj):
    """aplica un ajuste (desplazamiento, escala en ejes del mueble, giro) a los vértices del modelo"""
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"])
    C = np.array([b["cx"], b["cy"]])
    loc = V[:, :2] - C; lx = loc @ np.array([c, s]); ly = loc @ np.array([-s, c])
    lx *= aj.get("esx", 1); ly *= aj.get("esy", 1)
    yaw = b["yaw"] + aj.get("dyaw", 0); c2, s2 = math.cos(yaw), math.sin(yaw)
    out = V.copy()
    out[:, 0] = C[0] + aj.get("dx", 0) + lx * c2 - ly * s2
    out[:, 1] = C[1] + aj.get("dy", 0) + lx * s2 + ly * c2
    out[:, 2] = V[:, 2] * aj.get("esz", 1)
    return out


def puntuar(vistas, V, F, b, aj):
    Vt = transformar(V, b, aj)
    return float(np.mean([iou(mr, mascara_modelo(c, Vt, F)) for c, mr in vistas]))


def optimizar(vistas, V, F, b, aj0):
    aj = dict(aj0); mejor = puntuar(vistas, V, F, b, aj)
    pasos = {"dx": 0.06, "dy": 0.06, "esx": 0.08, "esy": 0.08, "esz": 0.06, "dyaw": math.radians(6)}
    for _ in range(4):
        mejoro = False
        for k, p in pasos.items():
            for sg in (1, -1):
                prueba = dict(aj); prueba[k] = prueba.get(k, 1 if k.startswith("es") else 0) + sg * p
                sc = puntuar(vistas, V, F, b, prueba)
                if sc > mejor + 0.005:
                    aj, mejor, mejoro = prueba, sc, True
        if not mejoro:
            pasos = {k: v / 2 for k, v in pasos.items()}
    return aj, mejor


def malla_desde_puntos(t, o, P, N, C):
    """plan B: malla Poisson de COLMAP con los puntos reales del mueble"""
    d = t.ruta("mallas"); os.makedirs(d, exist_ok=True)
    pin = os.path.join(d, f"obj{o['id']}_puntos.ply"); pout = os.path.join(d, f"obj{o['id']}_malla.ply")
    with open(pin, "w") as f:
        f.write(f"ply\nformat ascii 1.0\nelement vertex {len(P)}\nproperty float x\nproperty float y\nproperty float z\nproperty float nx\nproperty float ny\nproperty float nz\nproperty uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n")
        for p, n, c in zip(P, N, C):
            f.write(f"{p[0]:.4f} {p[1]:.4f} {p[2]:.4f} {n[0]:.3f} {n[1]:.3f} {n[2]:.3f} {c[0]} {c[1]} {c[2]}\n")
    t.run(CFG["colmap"], "poisson_mesher", "--input_path", pin, "--output_path", pout, "--PoissonMeshing.depth", "9", "--PoissonMeshing.trim", "7")
    return pout if os.path.exists(pout) else None


def ejecutar(t, ronda):
    esc = t.leer("escena.json"); objs = esc["objetos"]
    mallas = json.load(open(t.ruta("mallas", "mallas.json")))
    idx = np.load(t.ruta("objetos_idx.npz")); nube = np.load(t.ruta("nube.npz"))
    X, N, Cc = nube["xyz"].astype(np.float64), nube["n"], nube["rgb"]
    cams = {c.nombre: c for c in g.camaras(t)}
    umbral = CFG.get("revision_iou_minimo", 0.72)
    informe, peticiones, cambios = [], [], 0
    for o in objs:
        if str(o["id"]) not in idx.files:   # muebles sacados de las fotos sin puntos 3D (la tele negra): no se pueden medir con la nube
            informe.append(dict(id=o["id"], nombre=o.get("nombre"), estado="bien (desde las fotos)", nota=1)); continue
        P = X[idx[str(o["id"])]]
        if str(o["id"]) not in mallas:
            informe.append(dict(id=o["id"], nombre=o.get("nombre"), estado="sin modelo", nota=0)); continue
        V = np.array(mallas[str(o["id"])]["v"]); F = np.array(mallas[str(o["id"])]["f"])
        if len(F) > 6000:
            F = F[np.random.default_rng(0).choice(len(F), 6000, replace=False)]
        vistas = []
        for nombre in o.get("vistas", [])[:6]:
            c = cams.get(nombre)
            if c: vistas.append((c, mascara_real(c, P)))
        if not vistas:
            informe.append(dict(id=o["id"], nombre=o.get("nombre"), estado="sin vistas", nota=0)); continue
        nota = puntuar(vistas, V, F, o["caja"], {})
        estado = "bien"
        if nota < umbral and not o.get("malla"):
            aj, nota2 = optimizar(vistas, V, F, o["caja"], o.get("ajuste", {}))
            t.log(f"{o.get('nombre')}: {nota:.2f} -> {nota2:.2f} tras reajustar")
            if nota2 > nota + 0.02:
                prev = o.get("ajuste", {})
                o["ajuste"] = {k: (prev.get(k, 1 if k.startswith("es") else 0) * v if k.startswith("es") else prev.get(k, 0) + v)
                               for k, v in aj.items()}
                cambios += 1; estado = "reajustado"; nota = nota2
            if nota2 < umbral - 0.15 and ronda >= 1:
                ruta = malla_desde_puntos(t, o, P, N[idx[str(o["id"])]], Cc[idx[str(o["id"])]])
                if ruta:
                    o["malla"] = ruta; cambios += 1; estado = "malla real"
        # ¿se ve lo suficiente?
        dirs = []
        cen = np.array([o["caja"]["cx"], o["caja"]["cy"], (o["caja"]["z0"] + o["caja"]["z1"]) / 2])
        for c, _ in vistas:
            d = cen - c.C; dirs.append(math.atan2(d[1], d[0]))
        abanico = math.degrees(np.ptp(np.unwrap(dirs))) if len(dirs) > 1 else 0
        falta = o.get("n_vistas", 0) < 4 or abanico < 25 or o["puntos"] < 1200
        if falta or nota < umbral - 0.2:
            peticiones.append(dict(tipo="objeto", id=o["id"], imagen=f"recortes/obj{o['id']:02d}.jpg",
                                   texto=f"Necesito ver mejor «{o.get('nombre', 'este objeto')}» (foto): grábalo de cerca, a 1 metro, dando media vuelta a su alrededor despacio, unos 10 segundos."))
        informe.append(dict(id=o["id"], nombre=o.get("nombre"), tipo=o["tipo"], estado=estado if nota >= umbral else ("dudoso" if estado == "bien" else estado),
                            nota=round(nota, 3), vistas=len(vistas), abanico=round(abanico)))
        for c, _ in vistas: c.libre()
    t.escribir("escena.json", esc); t.escribir("objetos.json", objs)
    t.escribir("revision.json", informe)
    e = t.estado()
    viejas = [p for p in (e.get("peticiones") or []) if p.get("tipo") != "objeto"]
    t.guardar_estado(objetos=informe, peticiones=viejas + peticiones)
    bien = sum(1 for i in informe if i["estado"] in ("bien", "reajustado", "malla real") and i["nota"] >= umbral)
    t.mensaje(f"Revisión {ronda + 1}: {bien}/{len(informe)} muebles cuadran con las fotos, {cambios} corregidos")
    return cambios
