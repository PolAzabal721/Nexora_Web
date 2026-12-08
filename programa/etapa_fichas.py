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


def ejecutar(t):
    esc = t.leer("escena.json"); usadas = json.load(open(t.ruta("fichas", "camaras.json")))
    cams = {c.nombre: c for c in g.camaras(t)}
    filas = []; notas = {}
    for o in esc["objetos"]:
        nombre = usadas.get(str(o["id"]))
        r = t.ruta("fichas", f"obj{o['id']:02d}.jpg")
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
        # parecido de color (media por zonas) como pista numérica
        A = np.asarray(a.resize((16, 16))).astype(float); Bm = np.asarray(b.resize((16, 16))).astype(float)
        dif = float(np.abs(A - Bm).mean()); notas[o["id"]] = round(dif, 1)
        f = Image.new("RGB", (a.width * 2 + 10, h + 22), "white"); f.paste(a, (0, 22)); f.paste(b, (a.width + 10, 22))
        ImageDraw.Draw(f).text((4, 4), f"{o['id']} {o.get('nombre', o['tipo'])}  foto | modelo   dif color {dif:.0f}", fill=(160, 0, 0))
        filas.append(f)
    if not filas: return notas
    W = 1600; x = y = 0; alto_fila = 0; pos = []
    for f in filas:
        if x + f.width > W: x = 0; y += alto_fila + 8; alto_fila = 0
        pos.append((x, y)); x += f.width + 8; alto_fila = max(alto_fila, f.height)
    M = Image.new("RGB", (W, y + alto_fila), "white")
    for f, p in zip(filas, pos): M.paste(f, p)
    M.save(t.ruta("fichas", "montaje.jpg"), quality=88)
    t.escribir("fichas_notas.json", notas)
    return notas
