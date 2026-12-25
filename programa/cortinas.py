"""(25 dic) La tela de cada cortina. Se les sacaba un color contando también la ventana y la pared que asoman por los lados (una pareja amarilla con hojas salía una rosa y otra marrón; una gris oscura, blanca) y
el dibujo se perdía. Ahora: su silueta, qué clase de tela es (lisa, de rayas o cuadros, estampada, visillo) y, si tiene dibujo, el trozo más grande y limpio sin la sombra de los pliegues."""
import math, os
import numpy as np
from PIL import Image
from comun import CFG

TELA = {"lisa": ["a plain solid color curtain", "an opaque curtain in one single color"], "rayas": ["a curtain with horizontal stripes", "a plaid checkered curtain"], "estampada": ["a curtain with a floral pattern", "a curtain with a leaf print pattern"],
        "visillo": ["a sheer white translucent curtain", "a thin net curtain"], "persiana": ["venetian blinds on a window", "a roller blind"], "otro": ["a wall next to a window", "an open window", "a towel"]}


def sin_pliegues(im, M, px):
    """la tela sin las sombras de los pliegues, que van de arriba abajo: cada columna se iguala con las de al lado por tramos largos"""
    from scipy import ndimage
    A = np.log(im.astype(np.float32) + 8); L = A.mean(-1); m = M.astype(np.float32); s = (0.17 * px, 0.006 * px); S = ndimage.gaussian_filter(L * m, s) / np.maximum(ndimage.gaussian_filter(m, s), 1e-3); return A - np.where(M, S, 0)[..., None] + np.median(S[M])


def rayas(A, M, px):
    """cuánto cambia la claridad de una altura a otra, lo mismo a lo ancho de toda la cortina: 0,29 en las de cuadros; 0,05-0,11 en las lisas"""
    b = max(2, int(.025 * px)); R = [float(np.median(A[i:i + b].mean(-1)[M[i:i + b]])) for i in range(0, A.shape[0] - b, b) if M[i:i + b].mean() > 0.4]; return float(np.std(R)) if len(R) > 8 else 0.0


def mirar(im, vista, px, notas=None, silueta=None):
    """im: la cortina de frente (con lo que asoma alrededor); vista: lo que se ve de verdad → dict(clase, notas, color, cubre, foto, trozo) o None. foto y trozo [u0, z0, ancho, alto], solo si tiene dibujo"""
    from camas import mayor_rectangulo
    from scipy import ndimage
    im = np.ascontiguousarray(im); h, w = im.shape[:2]
    if min(h, w) < 12 or vista.mean() < 0.2: return None
    if notas is None:
        import plantas, verificador
        notas = plantas._notas(verificador._siglip(), [Image.fromarray(im)], TELA)
    if silueta is None:
        import telas
        silueta = lambda z: telas.silueta(z, (1, 1, z.shape[1] - 2, z.shape[0] - 2))
    try: M = silueta(im) & vista
    except Exception: M = vista
    if M.mean() < 0.25 * vista.mean() or M.sum() < 200: M = vista.copy()
    if M.sum() < 200: return None
    A = sin_pliegues(im, M, px); ra = rayas(A, M, px); k = "rayas" if notas["rayas"] > 0.6 and ra > 0.15 else "estampada" if notas["estampada"] > 0.5 else "visillo" if notas["visillo"] > 0.6 else "persiana" if notas["persiana"] > 0.55 else "otro" if notas["otro"] > 0.75 else "lisa"
    q = im[M].astype(float); c = q / np.maximum(1, q.sum(1, keepdims=True)); md = np.median(c, 0); z = np.abs(c - md).max(1) < 0.045; q = q[z] if z.sum() > 0.3 * len(z) else q; out = dict(clase=k, notas={a: round(float(b), 2) for a, b in notas.items()}, rayas=round(ra, 2), color=[int(v) for v in np.percentile(q, 66, axis=0)], cubre=float(M.mean()))
    if k in ("rayas", "estampada"):
        n = max(1, int(.012 * px)); f0, f1, c0, c1 = mayor_rectangulo(ndimage.binary_erosion(ndimage.binary_closing(M, iterations=2), iterations=2)[::n, ::n]); f0, f1, c0, c1 = f0 * n, f1 * n, c0 * n, c1 * n
        if c1 - c0 < .10 * px or f1 - f0 < .35 * px: out["clase"] = "lisa"; return out
        T = A[f0:f1, c0:c1]
        if k == "rayas": T = np.repeat(np.median(T, 1, keepdims=True), max(8, int(.05 * px)), 1)      # las rayas, rectas: en los pliegues van dobladas
        out["foto"] = np.clip(np.exp(T) - 8, 0, 255).astype(np.uint8); out["trozo"] = [round(c0 / px, 3), round((h - f1) / px, 3), round((c1 - c0) / px, 3), round((f1 - f0) / px, 3)]; out["color"] = [int(v) for v in np.percentile(out["foto"].reshape(-1, 3), 60, axis=0)]
    return out


def _tono(c):
    x = np.log(np.maximum(np.array(c, float), 8)); return x - x.mean()


def misma_tela(t, N):
    """si alguna tiene dibujo, la que mejor se ve hace de muestra para las que son de la misma tela: mismo dibujo y a la misma altura. N: las cortinas, con lo que dijo mirar() en "_tela" → cuántas van con dibujo"""
    D = [o for o in N if (o.get("_tela") or {}).get("foto") is not None]
    if not D: return 0
    m = max(D, key=lambda o: o["_tela"]["trozo"][2] * o["_tela"]["trozo"][3]); q = m["_tela"]; al = m["caja"]["z1"] - m["caja"]["z0"]; f = "cortina_tela.png"; Image.fromarray(q["foto"]).save(t.ruta("texturas", f)); n = 0; u0, z0, an, h = q["trozo"]
    for o in N:
        k = (o.get("_tela") or {}).get("clase")
        if o is m or k in ("rayas", "estampada") or k != "visillo" and np.abs(_tono(o["color"]) - _tono(q["color"])).max() < 0.28: o.setdefault("texturas", {})["tela_cortina"] = f; o["tela_m"] = [round(float(v), 3) for v in (u0, an, al - z0 - h, h)]; o["color"] = list(q["color"]); o["opaca"] = True; o["tela_clase"] = q["clase"]; n += 1      # [desde la izquierda, ancho, desde arriba, alto] del trozo de muestra
    t.log(f"cortinas con dibujo ({q['clase']}): {n}, con un trozo de {an:.2f} × {h:.2f} m"); return n
