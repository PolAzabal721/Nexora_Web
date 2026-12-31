"""(31 dic) Un «hueco» del frente de un mueble que en la foto es una puerta cerrada: sin junta a la vista ni tirador claro, el lector lo daba por una balda abierta y se dibujaba el mueble sin puerta, enseñando la madera de dentro. De 28 huecos en 17 casas, siete eran puertas."""
import numpy as np
from PIL import Image

QUE = {"puerta": ["a closed cabinet door", "a plain glossy cabinet door with a handle", "a closed drawer front"], "hueco": ["an open shelf with things on it", "an open empty cabinet", "a niche with objects"]}


def lisa(q):
    """qué parte del trozo (sin los bordes) no tiene dibujo ni cantos. Se mira cuánto cambia de un punto al de al lado, no el color: una puerta de brillo con el sol encima va de crema a blanco"""
    from scipy import ndimage
    l = ndimage.gaussian_filter(np.asarray(q, np.float32).mean(2), 2); g = np.hypot(ndimage.sobel(l, 0), ndimage.sobel(l, 1)); h, w = l.shape; g = g[int(0.08 * h):max(1, int(0.92 * h)), int(0.08 * w):max(1, int(0.92 * w))]; return float((g < 14).mean())


def es_puerta(nota, parte, alto, colgado=False):
    """colgado: un armario alto de cocina. Solo en ellos basta con que sea liso: el suelo que se ve por debajo de una mesa también lo es"""
    return alto >= 0.25 and (nota >= 0.86 or colgado and nota >= 0.40 and parte >= 0.80)


def poner(t, objs, leer, notas=None, cocina=False):
    n = 0
    for o in objs:                                                            # el mueble que se puso debajo del fregadero, si de frente no se le leyeron las hojas
        if o.get("nombre") == "mueble del fregadero" and not o.get("paneles"):
            q = next((q for q in objs if q is not o and q["tipo"] in ("armario", "mueble_bajo") and q.get("color_frente")), None); c = list(q["color_frente"]) if q else list(o["color"]); o.update(color_frente=c, color_lados=list(c), madera=bool(q and q.get("madera")), paneles=[dict(tipo="puerta", u0=0.0, u1=1.0, v0=0.0, v1=1.0, color=list(c), madera=bool(q and q.get("madera")))])
    for o in objs:
        if o["tipo"] not in ("armario", "mueble_bajo") or o.get("dos_tonos"): continue
        P = [p for p in o.get("paneles") or [] if p["tipo"] == "hueco"]; f = (o.get("texturas") or {}).get(o.get("frente", "y0")); im = leer(f) if P and f else None
        if im is None: continue
        H, W = im.shape[:2]; al = o["caja"]["z1"] - o["caja"]["z0"]
        for p in P:
            q = im[int((1 - p["v1"]) * H):max(1, int((1 - p["v0"]) * H)), int(p["u0"] * W):int(p["u1"] * W)]
            if min(q.shape[:2]) < 40: continue
            if notas is None:
                import plantas, verificador
                v = plantas._notas(verificador._siglip(), [Image.fromarray(np.ascontiguousarray(q))], QUE)["puerta"]
            else: v = notas(q)
            if not es_puerta(v, lisa(q), al * (p["v1"] - p["v0"]), cocina and o["caja"]["z0"] > 0.6): continue
            c = np.median(q.reshape(-1, 3), 0)
            if len(o["paneles"]) == 1 and float((np.abs(im.reshape(-1, 3).astype(float) - c).max(1) < 50).mean()) > 0.5: p.update(u0=0.0, u1=1.0, v0=0.0, v1=1.0)      # la única hoja que se leyó, y lo demás es igual: es una sola puerta
            p.pop("lleno", None); p.update(tipo="puerta", color=[int(k) for k in c], madera=bool(o.get("madera"))); n += 1; t.log(f"{o.get('nombre')}: lo que parecía un hueco es una puerta cerrada ({v:.2f}, lisa {lisa(q):.0%})")
    return n
