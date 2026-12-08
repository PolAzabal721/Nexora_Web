# Etapa 5: texturas reales (paredes, suelo, techo y caras de cada mueble) y escena.json para Blender
import os, math
import numpy as np
from PIL import Image
from comun import CFG
import geometria as g

CAJA = ("mueble_bajo", "armario", "electrodomestico", "otro", "estanteria", "alfombra", "cuadro", "puerta")


def guardar(t, nombre, img):
    os.makedirs(t.ruta("texturas"), exist_ok=True)
    Image.fromarray(img).save(t.ruta("texturas", nombre), quality=90)
    return nombre


def caras_objeto(b):
    """caras de la caja de un mueble en coordenadas del mundo: nombre -> (origen, eje_u, eje_v, ancho, alto, normal)"""
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"])
    ux = np.array([c, s, 0.0]); uy = np.array([-s, c, 0.0]); up = np.array([0, 0, 1.0])
    C = np.array([b["cx"], b["cy"], 0.0]); ex, ey = b["sx"] / 2, b["sy"] / 2; z0, z1 = b["z0"], b["z1"]; al = z1 - z0
    P = lambda a, bb, z: C + a * ux + bb * uy + z * up
    return {
        "y0": (P(-ex, -ey, z0), ux, up, 2 * ex, al, -uy),
        "y1": (P(ex, ey, z0), -ux, up, 2 * ex, al, uy),
        "x0": (P(-ex, ey, z0), -uy, up, 2 * ey, al, -ux),
        "x1": (P(ex, -ey, z0), uy, up, 2 * ey, al, ux),
        "arriba": (P(-ex, -ey, z1), ux, uy, 2 * ex, 2 * ey, up),
    }


def puntos_de_grabacion(t, cams, med):
    """centros donde se grabó girando: un punto por vídeo si la cámara apenas se movió; si no, hasta 3 por k-medias"""
    from scipy.cluster.vq import kmeans2
    por = {}
    for c in cams:
        por.setdefault(c.nombre.split("/")[0], []).append(c.C)
    pts = []
    for k, L in por.items():
        L = np.array(L)
        if L[:, :2].std(0).max() < 0.4:
            pts.append(L.mean(0))
        else:
            n = int(min(3, max(1, round(np.ptp(L[:, :2], 0).max() / 1.5))))
            cen, _ = kmeans2(L, n, seed=1, minit="++"); pts += list(cen)
    B = med["caja"]; out = []
    for p in pts:
        p = np.array(p, float)
        p[0] = np.clip(p[0], B["x0"] + 0.3, B["x1"] - 0.3); p[1] = np.clip(p[1], B["y0"] + 0.3, B["y1"] - 0.3); p[2] = np.clip(p[2], 1.1, med["alto"] - 0.4)
        if all(np.linalg.norm(p[:2] - q[:2]) > 0.5 for q in out):
            out.append(p)
    return [dict(pos=[float(v) for v in p]) for p in out[:5]]


def ejecutar(t):
    med = t.leer("medidas.json"); objs = t.leer("objetos.json", [])
    B = med["caja"]; H = med["alto"]; X0, X1, Y0, Y1 = B["x0"], B["x1"], B["y0"], B["y1"]
    cams = g.camaras(t)
    up = np.array([0, 0, 1.0])
    # paredes (u de izquierda a derecha mirando desde dentro)
    defs = [("pared_n", (X0, Y1), (X1, Y1)), ("pared_e", (X1, Y1), (X1, Y0)), ("pared_s", (X1, Y0), (X0, Y0)), ("pared_o", (X0, Y0), (X0, Y1))]
    paredes = []
    for n, a, b in defs:
        a3 = np.array([a[0], a[1], 0.0]); b3 = np.array([b[0], b[1], 0.0]); L = np.linalg.norm(b3 - a3); eu = (b3 - a3) / L
        normal = np.cross(up, eu)   # (hacia fuera; textura_plano usa el valor absoluto)
        img, cob = g.textura_plano(cams, a3, eu, up, L, H, px_m=220, normal=normal)
        paredes.append(dict(nombre=n, a=list(a), b=list(b), textura=guardar(t, n + ".jpg", img), cobertura=cob))
        t.mensaje(f"Textura {n}: {cob * 100:.0f} % vista")
    img, cob = g.textura_plano(cams, np.array([X0, Y0, 0.0]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), X1 - X0, Y1 - Y0, px_m=220, normal=up, solo_frontal=0.15)
    suelo = dict(textura=guardar(t, "suelo.jpg", img), cobertura=cob)
    img, cob = g.textura_plano(cams, np.array([X0, Y0, H]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), X1 - X0, Y1 - Y0, px_m=120, normal=-up, solo_frontal=0.1)
    techo = dict(textura=guardar(t, "techo.jpg", img) if cob > 0.4 else None, cobertura=cob)
    t.mensaje(f"Suelo {suelo['cobertura'] * 100:.0f} % visto, techo {cob * 100:.0f} %")
    # la tele: pantalla negra = sin puntos 3D. Se busca como rectángulo oscuro en la foto de la pared encima de cada mueble bajo
    if not any(o["tipo"] == "tele" for o in objs):
        teles = buscar_teles(t, objs, paredes, H)
        for tv in teles:
            tv["id"] = max([o["id"] for o in objs] + [-1]) + 1; objs.append(tv)
            t.mensaje(f"Tele encontrada encima del mueble: {tv['caja']['sx']:.2f} m de ancho")
    # muebles: caras con fotos reales
    for o in objs:
        b = o["caja"]; tx = {}
        caras = caras_objeto(b)
        quiero = list(caras) if o["tipo"] in CAJA else (["arriba"] if o["tipo"] in ("mesa", "mesita", "escalera", "cama") else [])
        if o["tipo"] in ("sofa", "sillon"):
            quiero = ["arriba"]
        for k in quiero:
            org, eu, ev, an, al, nor = caras[k]
            if an < 0.05 or al < 0.03:
                continue
            img, cob = g.textura_plano(cams, org, eu, ev, an, al, px_m=400, normal=nor, max_cams=8)
            if cob > 0.25:
                tx[k] = guardar(t, f"obj{o['id']}_{k}.jpg", img)
        if o["tipo"] == "escalera" and "arriba" in tx:
            im = Image.open(t.ruta("texturas", tx["arriba"])); w, h = im.size
            im.crop((w * 0.4, h * 0.4, w * 0.6, h * 0.6)).save(t.ruta("texturas", f"obj{o['id']}_parche.jpg"), quality=90)
            tx["parche"] = f"obj{o['id']}_parche.jpg"
        if o["tipo"] in ("sofa", "sillon") and "arriba" in tx:
            # parche central como tela que se repite
            im = Image.open(t.ruta("texturas", tx["arriba"])); w, h = im.size
            im.crop((w * 0.35, h * 0.35, w * 0.65, h * 0.65)).save(t.ruta("texturas", f"obj{o['id']}_tela.jpg"), quality=90)
            tx["tela"] = f"obj{o['id']}_tela.jpg"
        o["texturas"] = tx
        if o["tipo"] in ("sofa", "sillon") and "respaldo" not in o:
            c, s = math.cos(b["yaw"]), math.sin(b["yaw"])
            uy = np.array([-s, c])
            def dist_pared(d):
                p = np.array([b["cx"], b["cy"]]); best = 9
                for lim, k, sg in ((X0, 0, -1), (X1, 0, 1), (Y0, 1, -1), (Y1, 1, 1)):
                    if abs(d[k]) > 0.5 and np.sign(d[k]) == sg: best = min(best, abs((lim - p[k]) / d[k]))
                return best
            o["respaldo"] = 1 if dist_pared(uy) < dist_pared(-uy) else -1
    puntos = puntos_de_grabacion(t, cams, med)
    esc = dict(medidas=med, paredes=paredes, suelo=suelo, techo=techo, objetos=objs, puntos=puntos,
               render=dict(ancho=int(CFG.get("ancho_render", 8192)), muestras=int(CFG.get("muestras_render", 64)), exposicion=-0.9))
    t.escribir("escena.json", esc); t.escribir("objetos.json", objs)
    t.mensaje(f"Escena lista: {len(objs)} muebles, {len(puntos)} puntos de vista 360")
    return esc

def buscar_teles(t, objs, paredes, H, px_m=220):
    from scipy import ndimage
    out = []
    for o in objs:
        if o["tipo"] not in ("mueble_bajo", "mesita") or o["caja"]["z1"] > 1.0: continue
        b = o["caja"]; p = np.array([b["cx"], b["cy"]])
        mejor = None
        for w in paredes:
            a = np.array(w["a"]); e = np.array(w["b"]) - a; L = np.linalg.norm(e); eu = e / L; nor = np.array([eu[1], -eu[0]])   # hacia dentro (las paredes van en sentido horario)
            d = float((p - a) @ nor)
            if 0 < d < 0.9 and (mejor is None or d < mejor[0]): mejor = (d, w, a, eu, nor, L)
        if mejor is None: continue
        d, w, a, eu, nor, L = mejor
        img = np.asarray(Image.open(t.ruta("texturas", w["textura"])).convert("L")).astype(np.float32)
        hh = img.shape[0]
        c, s_ = math.cos(b["yaw"]), math.sin(b["yaw"]); ex, ey = b["sx"] / 2, b["sy"] / 2
        us = [float((np.array([b["cx"], b["cy"]]) + sx * ex * np.array([c, s_]) + sy * ey * np.array([-s_, c]) - a) @ eu) for sx in (-1, 1) for sy in (-1, 1)]
        u0, u1 = max(0, min(us)), min(L, max(us)); z0, z1 = max(0.05, b["z1"] - 0.15), min(H - 0.1, b["z1"] + 1.4)
        c0, c1 = int(u0 * px_m), int(u1 * px_m); r0, r1 = int((H - z1) * px_m), int((H - z0) * px_m)
        if c1 - c0 < 40 or r1 - r0 < 40: continue
        reg = img[r0:r1, c0:c1]
        osc = reg < 0.65 * np.median(img)   # la pantalla refleja la habitación: oscura respecto a la pared, no negra del todo
        osc = ndimage.binary_opening(osc, iterations=2)
        lab, n = ndimage.label(osc)
        if n == 0: continue
        k = np.argmax(ndimage.sum(osc, lab, range(1, n + 1))) + 1
        mk = ndimage.binary_fill_holes(ndimage.binary_closing(lab == k, iterations=8))
        ys, xs = np.where(mk)
        x0_, x1_ = np.percentile(xs, 0.5), np.percentile(xs, 99.5); y0_, y1_ = np.percentile(ys, 0.5), np.percentile(ys, 99.5)
        ancho = (x1_ - x0_) / px_m; alto = (y1_ - y0_) / px_m
        lleno = mk.sum() / max(1, (x1_ - x0_) * (y1_ - y0_))
        if ancho < 0.45 or not (1.3 < ancho / max(alto, 1e-3) < 2.4) or lleno < 0.55: continue
        uc = (c0 + (x0_ + x1_) / 2) / px_m
        zt0 = max(H - (r0 + y1_) / px_m, b["z1"] + 0.03); zt1 = zt0 + alto   # proyectada en la pared sale algo más baja (está delante)
        cen = a + uc * eu + nor * 0.06
        yaw = math.atan2(eu[1], eu[0])   # y local = -normal: la pantalla (lado -y local) mira hacia dentro
        caja = dict(cx=float(cen[0]), cy=float(cen[1]), sx=float(ancho), sy=0.06, z0=float(zt0), z1=float(zt1), yaw=yaw)
        out.append(dict(tipo="tele", nombre="tele", confianza=1.0, detecciones=0, puntos=0, caja=caja, color=[15, 15, 16], desde_fotos=True))
    return out
