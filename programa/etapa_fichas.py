# Fichas de revisión mueble a mueble: la foto real del mueble al lado del modelo de Blender visto desde la MISMA cámara.
# Sirve para ver de un vistazo (y comparar con números) qué mueble no se parece todavía.
import os, json, math
import numpy as np
from PIL import Image, ImageDraw
import geometria as g


def esquinas(b):
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); out = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for z in (b["z0"], b["z1"]):
                out.append([b["cx"] + sx * b["sx"] / 2 * c - sy * b["sy"] / 2 * s, b["cy"] + sx * b["sx"] / 2 * s + sy * b["sy"] / 2 * c, z])
    return np.array(out)


def _bordes(I, sigma=1.0):
    from scipy import ndimage
    a = ndimage.gaussian_filter(I.astype(np.float32), sigma); gx, gy = ndimage.sobel(a, 1), ndimage.sobel(a, 0); return gx, gy


def diferencia(a, b, m=None, lado=192):
    """0 = idénticas. Mezcla color (por zonas), forma (dónde está lo claro y lo oscuro) y DIBUJO (juntas, patas, cojines, pliegues).
    (23 dic) antes se comparaba a 64 × 64 y sin mirar los bordes: una caja lisa del mismo color aprobaba aunque a ojo no se pareciera.
    Con máscara m solo cuenta el mueble. La luz no cuenta en el dibujo: se compara la dirección de los bordes, no su fuerza."""
    from scipy import ndimage
    A = np.asarray(a.resize((lado, lado), Image.LANCZOS)).astype(np.float32); B = np.asarray(b.resize((lado, lado), Image.LANCZOS)).astype(np.float32)
    M = np.ones((lado, lado), bool) if m is None else (np.asarray(Image.fromarray(m.astype(np.uint8) * 255).resize((lado, lado))) > 127)
    if M.sum() < 360: M = np.ones((lado, lado), bool)
    dif = []; z = lado // 8
    for i in range(0, lado, z):
        for j in range(0, lado, z):
            mm = M[i:i + z, j:j + z]
            if mm.mean() > 0.3: dif.append(np.abs(A[i:i + z, j:j + z][mm].mean(0) - B[i:i + z, j:j + z][mm].mean(0)).mean())
    color = float(np.mean(dif)) if dif else float(np.abs(A - B).mean())
    ga, gb = ndimage.gaussian_filter(A.mean(2), 2), ndimage.gaussian_filter(B.mean(2), 2); na, nb = (x[M] - x[M].mean() for x in (ga, gb)); na /= na.std() + 1e-3; nb /= nb.std() + 1e-3
    forma = float((1 - np.clip((na * nb).mean(), -1, 1)) * 50)
    (ax, ay), (bx, by) = _bordes(A.mean(2), 1.2), _bordes(B.mean(2), 1.2); ma, mb = np.hypot(ax, ay), np.hypot(bx, by); ta, tb = max(12.0, np.percentile(ma[M], 75)), max(12.0, np.percentile(mb[M], 75))
    ea, eb = (ma > ta) & M, (mb > tb) & M; ha, hb = ndimage.binary_dilation(ea, iterations=4), ndimage.binary_dilation(eb, iterations=4)
    if ea.sum() < 40 and eb.sum() < 40: dibujo = 0.0                          # los dos lisos
    else: dibujo = 100 * (1 - 2 * (ea & hb).sum() * (eb & ha).sum() / max(1.0, (ea & hb).sum() * eb.sum() + (eb & ha).sum() * ea.sum()))
    return round(0.4 * color + 0.25 * forma + 0.35 * float(dibujo), 1), round(color, 1), round(forma, 1), A[M].mean(), B[M].mean()


def mascara_mueble(c, P, box, size):
    """silueta del mueble real en la foto (sus puntos 3D que se ven desde esa cámara), recortada como la ficha"""
    from scipy import ndimage
    ok, u, v, z = g.visibles(c, P); c.libre()
    if ok.sum() < 30: return None
    E = 0.25; w, h = int(c.w * E), int(c.h * E); m = np.zeros((h, w), bool)
    m[np.clip((v[ok] * E).astype(int), 0, h - 1), np.clip((u[ok] * E).astype(int), 0, w - 1)] = True
    m = ndimage.binary_fill_holes(ndimage.binary_closing(ndimage.binary_dilation(m, iterations=2), iterations=3))
    im = Image.fromarray(m.astype(np.uint8) * 255).resize((c.w, c.h)).crop(tuple(int(x) for x in box)).resize(size)
    return np.asarray(im) > 127


def ejecutar(t, ajustar_luz=True):
    esc = t.leer("escena.json"); usadas = json.load(open(t.ruta("fichas", "camaras.json")))
    cams = {c.nombre: c for c in g.camaras(t)}
    try:
        idx = np.load(t.ruta("objetos_idx.npz")); X = np.load(t.ruta("nube.npz"))["xyz"].astype(np.float64)
    except Exception: idx = X = None
    RL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "liston.json")
    liston = json.load(open(RL)) if os.path.exists(RL) else {}
    filas = []; notas = {}; colores = {}; lum_f = []; lum_m = []; estandar = {}
    margen = 1.15   # el programa puede quedar como mucho un 15 % por debajo del salón hecho a mano
    for o in esc["objetos"]:
        nombre = usadas.get(str(o["id"]))
        r = t.ruta("fichas", f"obj{o['id']:02d}.jpg"); rr = t.ruta("fichas_ref", f"obj{o['id']:02d}.jpg")
        if not nombre or nombre not in cams or not os.path.exists(r): continue
        c = cams[nombre]; foto = Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("RGB"); ren = Image.open(r).convert("RGB")
        u, v, z = c.proyectar(esquinas(o["caja"])); ok = z > 0
        if ok.sum() < 2: continue
        pad = 0.15 * max(np.ptp(u[ok]), np.ptp(v[ok]))
        box = (max(0, u[ok].min() - pad), max(0, v[ok].min() - pad), min(c.w, u[ok].max() + pad), min(c.h, v[ok].max() + pad))
        if box[2] - box[0] < 10 or box[3] - box[1] < 10: continue
        sf = foto.width / c.w; sr = ren.width / c.w
        a = foto.crop(tuple(x * sf for x in box)); b = ren.crop(tuple(x * sr for x in box))
        h = 260; a = a.resize((max(1, int(a.width * h / a.height)), h)); b = b.resize(a.size)
        msk = mascara_mueble(c, X[idx[str(o["id"])]], box, a.size) if idx is not None and str(o["id"]) in idx.files else None
        dif, dc, dfo, la, lb = diferencia(a, b, msk); notas[o["id"]] = dif
        lum_f.append(la); lum_m.append(lb)
        if msk is not None and msk.sum() > 200:   # color medio del mueble en la foto y en el modelo, para corregirlo mueble a mueble
            colores[o["id"]] = (np.asarray(a.resize(msk.shape[::-1]))[msk].mean(0), np.asarray(b.resize(msk.shape[::-1]))[msk].mean(0))
        if msk is not None:   # contorno del mueble real dibujado en la foto, para ver qué se compara
            from scipy import ndimage
            borde = msk & ~ndimage.binary_erosion(msk, iterations=2); aa = np.asarray(a).copy(); aa[borde] = (255, 40, 40); a = Image.fromarray(aa)
        piezas = [a, b]; txt = f"{o['id']} {o.get('nombre', o['tipo'])}  foto | programa {dif:.0f}"
        if os.path.exists(rr):   # el salón hecho a mano desde la misma cámara: es el listón
            ref = Image.open(rr).convert("RGB"); cr = ref.crop(tuple(x * ref.width / c.w for x in box)).resize(a.size)
            dref = diferencia(a, cr, msk)[0]; piezas.append(cr); txt += f" | a mano {dref:.0f}"
            pasa = dif <= dref * margen + 2
            estandar[o["id"]] = dict(nombre=o.get("nombre", o["tipo"]), tipo=o["tipo"], programa=dif, a_mano=dref, pasa=pasa)
            txt += "  OK" if pasa else "  FALTA"
        elif liston:   # habitación nueva: el listón es la nota que sacó el salón hecho a mano en cada tipo de mueble
            ref_ = liston.get(o["tipo"], liston.get("_todos"))
            pasa = dif <= ref_ * margen + 2
            estandar[o["id"]] = dict(nombre=o.get("nombre", o["tipo"]), tipo=o["tipo"], programa=dif, a_mano=ref_, pasa=pasa)
            txt += f" | listón {ref_:.0f}" + ("  OK" if pasa else "  FALTA")
        f = Image.new("RGB", (a.width * len(piezas) + 10 * (len(piezas) - 1), h + 22), "white")
        for k, im in enumerate(piezas): f.paste(im, (k * (a.width + 10), 22))
        ImageDraw.Draw(f).text((4, 4), txt, fill=(160, 0, 0))
        filas.append(f)
    if not filas: return notas
    W = 1600; x = y = 0; alto_fila = 0; pos = []
    for f in filas:
        if x + f.width > W: x = 0; y += alto_fila + 8; alto_fila = 0
        pos.append((x, y)); x += f.width + 8; alto_fila = max(alto_fila, f.height)
    M = Image.new("RGB", (W, y + alto_fila), "white")
    for f, p in zip(filas, pos): M.paste(f, p)
    M.save(t.ruta("fichas", "montaje.jpg"), quality=88)
    if estandar and os.path.isdir(t.ruta("fichas_ref")):   # entrenamiento con el salón a mano: se guarda el listón por tipo de mueble
        por = {}
        for e in estandar.values(): por.setdefault(e["tipo"], []).append(e["a_mano"])
        nuevo = {k: round(float(np.median(v)), 1) for k, v in por.items()}
        nuevo["_todos"] = round(float(np.median([e["a_mano"] for e in estandar.values()])), 1)
        json.dump(nuevo, open(RL, "w"), indent=1)
    if estandar:
        faltan = [e["nombre"] for e in estandar.values() if not e["pasa"]]
        t.escribir("estandar.json", dict(muebles=estandar, faltan=faltan, aprobado=not faltan, margen=margen))
        t.guardar_estado(calidad=dict(aprobado=not faltan, faltan=faltan))
    # ajuste automático de la exposición: que el modelo tenga el mismo brillo medio que las fotos
    if lum_f and ajustar_luz:
        r = float(np.median(np.array(lum_f) / np.maximum(1, np.array(lum_m))))
        corr = float(np.clip(math.log2(max(r, 1e-3)) * 1.6, -1.5, 1.5))   # (AgX comprime: hace falta algo más de corrección)
        esc["render"]["exposicion"] = round(esc["render"].get("exposicion", -0.9) + corr, 2)
        # cada mueble: lo que le falte o le sobre respecto a la media (la media ya la arregla la exposición)
        rs = {k: (f + 4) / (m + 4) for k, (f, m) in colores.items()}
        if rs:
            med = np.median(np.array([v.mean() for v in rs.values()]))
            for o in esc["objetos"]:
                if o["id"] in rs:
                    viejo = np.array(o.get("corr_color", [1, 1, 1]), float)
                    r_ = rs[o["id"]] / med; r_ = r_.mean() + np.clip(r_ - r_.mean(), -0.08, 0.08)   # el tono casi no se toca: solo el brillo (si no, las sillas blancas salen moradas)
                    o["corr_color"] = [round(float(x), 3) for x in np.clip(viejo * r_ ** 0.8, 0.7, 1.4)]
            notas["corr_color"] = {o["id"]: o["corr_color"] for o in esc["objetos"] if "corr_color" in o}
        t.escribir("escena.json", esc); notas["exposicion"] = esc["render"]["exposicion"]; notas["brillo_foto/modelo"] = round(r, 3)
    t.escribir("fichas_notas.json", notas)
    return notas
