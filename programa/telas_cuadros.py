"""(31 dic) Un sofá con una manta (o una tapicería) de cuadros salía de un color liso: el dibujo mide más que los trozos que mira telas.py. Se endereza el asiento, se mide cada cuánto se repite a lo ancho y a lo hondo, y se teje con la media de todas las repeticiones"""
import numpy as np
from scipy import ndimage
from PIL import Image

QUE = {"cuadros": ["a sofa covered with a plaid tartan blanket", "a checkered plaid couch"], "lisa": ["a plain solid colour sofa", "a sofa in plain fabric"], "rayas": ["a striped sofa"], "flores": ["a floral patterned sofa"]}


def periodo(s, px, a=0.07, b=0.36):
    """cada cuánto se repite una línea de valores → (pasos, parecido consigo misma 0–1)"""
    s = s - s.mean(); n = len(s); k = np.correlate(s, s, "full")[n - 1:] / np.arange(n, 0, -1); k = k / max(1e-9, k[0]); i0, i1 = int(a * px), min(int(b * px), int(n * 0.7)); C = [i for i in range(i0 + 1, i1 - 1) if k[i] >= k[i - 1] and k[i] >= k[i + 1]]
    m = max([k[i] for i in C] or [0])
    if m <= 0: return 0, 0.0
    i = next(i for i in C if k[i] > 0.8 * m); return i, float(min(1.0, k[i]))


def buscar(im, v, px):
    """el trozo del asiento donde mejor se repite en los dos sentidos → (nota, y, x, alto, ancho, paso a lo ancho, paso a lo hondo)"""
    a = im.astype(np.float32).mean(2); z = a / np.maximum(ndimage.gaussian_filter(a, 0.18 * px), 8) - 1; H, W = a.shape; me = (0.0,)
    for w in (int(0.8 * px), int(0.55 * px)):
        for h in (int(0.5 * px), int(0.36 * px)):
            for y in range(0, H - h + 1, max(1, int(0.05 * px))):
                for x in range(0, W - w + 1, max(1, int(0.06 * px))):
                    if v is not None and v[y:y + h, x:x + w].mean() < 0.97: continue
                    q = z[y:y + h, x:x + w]; pu, su = periodo(q.mean(0), px); pv, sv = periodo(q.mean(1), px); s = min(su, sv) * min(1, q.mean(0).std() / 0.05) * min(1, q.mean(1).std() / 0.05)
                    if s > me[0]: me = (s, y, x, h, w, pu, pv)
    return me


def tejer(im, q, px, salida=512):
    """→ (muestra cuadrada que se repite sin junta, metros que mide)"""
    _, y, x, h, w, pu, pv = q; a = im[y:y + h, x:x + w].astype(np.float32); lu = a.mean(2); lz = ndimage.gaussian_filter(lu, 0.5 * max(pu, pv)); a = a * (np.median(lz) / np.maximum(lz, 8))[..., None]; ref = None; C = []
    pd = np.pad(a, ((pv // 8, pv // 8), (pu // 8, pu // 8), (0, 0)), mode="edge"); dy, dx = pv // 8, pu // 8
    for j in range(h // pv):
        for i in range(w // pu):
            y0, x0 = dy + j * pv, dx + i * pu
            if ref is None: ref = pd[y0:y0 + pv, x0:x0 + pu]; C.append(ref); continue
            me = min(((np.abs(pd[y0 + b:y0 + b + pv, x0 + c:x0 + c + pu] - ref).mean(), b, c) for b in range(-dy, dy + 1, 2) for c in range(-dx, dx + 1, 2) if pd[y0 + b:y0 + b + pv, x0 + c:x0 + c + pu].shape == ref.shape), default=None)      # la tela no está tirante: cada cuadro, a su sitio
            if me: C.append(pd[y0 + me[1]:y0 + me[1] + pv, x0 + me[2]:x0 + me[2] + pu])
    c = np.median(np.stack(C), 0); m = max(3, round(0.55 * px / pu)) * pu / px; n = max(1, round(m * px / pv)); k = round(m * px / pu); T = np.tile(c, (n, k, 1)); return np.asarray(Image.fromarray(np.clip(T, 0, 255).astype(np.uint8)).resize((salida, salida), Image.LANCZOS)), float(m)


def poner(t, objs, cams, X, px=250):
    import plantas, verificador, geometria as g
    n = 0
    for o in objs:
        if o["tipo"] not in ("sofa", "sillon") or o.get("tela") or o.get("material") == "piel": continue
        F = [f[0] for f in verificador.recortes(cams, o, X, n=5)]; v = plantas._notas(verificador._siglip(), F, QUE) if F else None
        if not v or v["cuadros"] < 0.8 or v["lisa"] > 0.05: continue          # (de 50 asientos en 27 casas, tres: el de la manta, una cama plegable y una butaca con ropa encima; a los otros dos los descarta la repetición)
        b = o["caja"]; e = np.array([np.cos(b["yaw"]), np.sin(b["yaw"])]); p = np.array([-e[1], e[0]]); a0 = np.array([b["cx"], b["cy"]]) - e * b["sx"] / 2 - p * b["sy"] / 2; za = b["z0"] + (o.get("sofa") or {}).get("alto_asiento", 0.42)
        im, co = g.textura_nitida(cams, np.array([*a0, za]), np.array([*e, 0.0]), np.array([*p, 0.0]), b["sx"], b["sy"], normal=np.array([0, 0, 1.0]), px_m=px, max_cams=10); q = buscar(im, g.ULTIMA_MASCARA.copy(), px)
        if q[0] < 0.75: t.log(f"{o.get('nombre')}: parece de cuadros ({v['cuadros']:.2f}), pero no se repiten claro ({q[0]:.2f}): como estaba"); continue
        G, m = tejer(im, q, px); c = [int(k) for k in np.median(G.reshape(-1, 3), 0)]; nom = f"obj{o['id']}_tela.png"; Image.fromarray(G).save(t.ruta("texturas", nom)); o["tela"] = dict(img=nom, m=m, color=c, nitidez=0.05, cuadros=True); o.update(color=list(c), colores=[list(c)] + (o.get("colores") or [])[1:]); n += 1
        t.log(f"{o.get('nombre')}: tela de cuadros ({v['cuadros']:.2f}) de {100 * q[5] / px:.0f} × {100 * q[6] / px:.0f} cm, se repiten {q[0]:.2f}, color {c}")
    return n
