"""(24 dic) La tela de verdad de cada asiento: en sus mejores fotos se recorta su silueta exacta (detector + SAM, así no importa que la cámara esté unos centímetros desviada), se buscan dentro
trozos planos, nítidos y sin costuras y, si la tela tiene dibujo (cruces, rayas, terciopelo jaspeado…), se teje con ellos una muestra que se repite sin costuras.
Si es lisa se queda el lino de siempre, con el color medido."""
import os
import numpy as np
from PIL import Image
from scipy import ndimage
import geometria as g
import materiales as ma
from comun import CFG, acelera

_SAM = {}


def silueta(im, caja):
    """im: foto (H × W × 3); caja: (x0, y0, x1, y1) → máscara del mueble con SAM"""
    import torch
    from transformers import SamModel, SamProcessor
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    if not _SAM: n = CFG.get("sam_modelo", "facebook/sam-vit-base"); _SAM.update(p=SamProcessor.from_pretrained(n), m=acelera(SamModel.from_pretrained(n).to(dev).eval()))
    with torch.no_grad():
        e = _SAM["p"](Image.fromarray(im), input_boxes=[[[float(v) for v in caja]]], return_tensors="pt").to(dev); s = _SAM["m"](**{k: (v.float() if v.is_floating_point() else v) for k, v in e.items()})
        M = _SAM["p"].image_processor.post_process_masks(s.pred_masks.cpu(), e["original_sizes"].cpu(), e["reshaped_input_sizes"].cpu())[0][0]
    return M[int(s.iou_scores[0, 0].argmax())].numpy().astype(bool)


def vistas(o, cams, P, n=3):
    """las fotos donde el mueble sale más grande y más entero → [(cámara, recuadro en la foto, distancia, puntos visibles)]"""
    P = np.asarray(P, float); P = P[np.random.default_rng(0).choice(len(P), min(2500, len(P)), replace=False)]; V = []
    for i, c in enumerate(cams):
        u, v, z = c.proyectar(P); d = (z > 0.3) & (u > 0) & (v > 0) & (u < c.w) & (v < c.h)
        if d.mean() > 0.55: V.append((d.mean() ** 2 * min(2.0, c.fx / float(np.median(z[d])) / 200), i))
    out = []
    for s, i in sorted(V, reverse=True)[:40]:
        if any(abs(i - j) < max(4, len(cams) // 30) for _, j, *_ in out): continue
        c = cams[i]; ok, u, v, z = g.visibles(c, P, margen=0.02, tol=0.07); c.libre()
        if ok.mean() < 0.3: continue
        out.append((s * (0.4 + ok.mean()), i, (float(np.percentile(u[ok], 2)), float(np.percentile(v[ok], 2)), float(np.percentile(u[ok], 98)), float(np.percentile(v[ok], 98))), float(np.median(z[ok]))))
        if len(out) >= 2 * n: break
    return [(cams[i], r, z) for _, i, r, z in sorted(out, key=lambda q: -q[0])[:n]]


def recorte_exacto(c, r, detectar, textos):
    """→ (foto, máscara) o None: el mueble de la foto que mejor casa con el recuadro r (que puede ir algo desviado)"""
    I = np.asarray(Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("RGB")); an, al = r[2] - r[0], r[3] - r[1]; m = 0.35 * max(an, al); R = [int(max(0, r[0] - m)), int(max(0, r[1] - m)), int(min(c.w, r[2] + m)), int(min(c.h, r[3] + m))]; f = Image.fromarray(I[R[1]:R[3], R[0]:R[2]]); w, h = f.size; mej = None
    if min(w, h) < 40: return None
    for et, s, u0, u1, v0, v1 in detectar(f, textos):
        b = (R[0] + u0 * w, R[1] + (1 - v1) * h, R[0] + u1 * w, R[1] + (1 - v0) * h); it = max(0, min(b[2], r[2]) - max(b[0], r[0])) * max(0, min(b[3], r[3]) - max(b[1], r[1])); iou = it / max(1.0, (b[2] - b[0]) * (b[3] - b[1]) + an * al - it)
        if s > 0.25 and iou > 0.35 and (mej is None or iou * s > mej[0]): mej = (iou * s, b)
    return None if mej is None else (I, silueta(I, mej[1]))


def trozos(V, px=500, lados=(0.26, 0.205, 0.13), n=7):
    """V: [(foto, máscara, puntos de foto por metro, ganancia)] → recortes cuadrados de la tapicería (uint8, a px puntos por metro), los mejores primero"""
    R = []
    for tope, L_ in ((0.12, lados[:2]), (0.21, lados[:2]), (0.12, lados[2:])):  # grandes y parejos; si no, grandes con dibujo o media luz; y si no, pequeños
        for k, (I, M0, e, ga) in enumerate(V):
            M = ndimage.binary_erosion(M0, iterations=max(2, int(0.018 * e))); S = np.pad(M.astype(np.int64).cumsum(0).cumsum(1), ((1, 0), (1, 0))); ys, xs = np.where(M)
            if len(ys) < 400: continue
            for lado in L_:
                t = int(lado * e); hay = 0
                if t < 26: continue
                for y in range(ys.min(), ys.max() - t + 1, max(3, t // 6)):
                    for x in range(xs.min(), xs.max() - t + 1, max(3, t // 6)):
                        if S[y + t, x + t] - S[y, x + t] - S[y + t, x] + S[y, x] < 0.995 * t * t: continue
                        z = I[y:y + t, x:x + t]; L = int(lado * px); z = np.clip(np.asarray(Image.fromarray(z).resize((L, L), Image.LANCZOS)).astype(np.float32) * ga, 0, 255).astype(np.uint8); p = ma.parejo(z, px, 0.055)
                        if p < tope: R.append((lado ** 0.5 * (1.3 - 4 * p) * (0.5 + 10 * ma.nitidez(z)), z, k, x, y, t)); hay += 1
                if hay >= 4: break
        if len(R) >= 2: break
    R.sort(key=lambda q: -q[0]); E = []
    for q in R:
        if all(q[2] != e[2] or abs(q[3] - e[3]) > 0.55 * e[5] or abs(q[4] - e[4]) > 0.55 * e[5] for e in E): E.append(q)
        if len(E) == n: break
    return [q[1] for q in E]


def dibujo(T, px):
    """cuánto dibujo tiene la tela (0 = lisa): contraste a escala de 0,8 a 5 cm, sin sombras; lo más fino es ruido de la cámara y lo más grueso, arrugas"""
    r = []
    for z in T:
        a = ma._luz(ma.sin_luz(z, px, 0.05)); b = ndimage.gaussian_filter(a, 0.004 * px); r.append(float(b[4:-4, 4:-4].std() / max(20.0, b.mean())) if min(b.shape) > 16 else 0.0)
    return float(np.median(r)) if r else 0.0


def tono_igual(z, px, lado=0.05):
    """un asiento coge a la vez la luz de la ventana y la de la lámpara (medio trozo naranja y medio gris): el fondo de la tela queda de un solo tono y el dibujo, entero. El fondo es lo claro que más se repite alrededor de cada punto"""
    a = np.asarray(z).astype(np.float32); k = max(1, int(0.006 * px)); b = a[::k, ::k]; n = max(3, int(lado * px / k)) | 1
    f = np.stack([ndimage.gaussian_filter(ndimage.percentile_filter(ndimage.gaussian_filter(b[..., c], 0.8), 62, size=n, mode="nearest"), 0.2 * n, mode="nearest") for c in range(3)], -1); f = np.stack([np.asarray(Image.fromarray(f[..., c]).resize((a.shape[1], a.shape[0]), Image.BILINEAR)) for c in range(3)], -1)
    return a / np.maximum(f, 8) * np.median(f.reshape(-1, 3), 0)


def tejida(E, px):
    """la tela, cosida con los trozos más nítidos → (textura, color). Son trozos de la misma tela con distinta luz: antes de elegir se llevan todos al mismo color"""
    N = [tono_igual(z, px) for z in E]; M = [np.maximum(np.median(z.reshape(-1, 3), 0), 6) for z in N]; v = np.array([ma.nitidez(np.clip(z * (120 / m.mean()), 0, 255).astype(np.uint8)) for z, m in zip(N, M)]); r = M[int(v.argmax())]
    G, c = ma.de_fotos([z * (r / m) for z, m, k in zip(N, M, v) if k > 0.6 * v.max()], px, lado=0.5, minimo=0.02, luz=lambda z, p: z, nitidos=0.92); return G, c, float(v.max())


def a_su_color(G, c, color):
    """(24 dic) la tela lleva la luz de donde se fotografió (oscura y de bombilla): se queda con su dibujo y se lleva al color medido del mueble. Teñirla luego en Blender la dejaba verdosa"""
    li = lambda v: np.where(np.asarray(v, float) / 255 > 0.04045, ((np.asarray(v, float) / 255 + 0.055) / 1.055) ** 2.4, np.asarray(v, float) / 255 / 12.92); a, m, d = li(G), np.maximum(li(c), 1e-4), np.maximum(li(color), 1e-3); lu = np.array([0.2126, 0.7152, 0.0722])
    q = float(np.abs(np.log((m / (m @ lu)) / (d / (d @ lu)))).max()); k = float(np.clip((q - 0.15) / 0.5, 0, 1)); r = (1 - k) * a / m + k * ((a @ lu) / (m @ lu))[..., None]      # cuanto más cambia el tono, más se fía solo de lo claro y lo oscuro del dibujo
    o = np.clip(r * d, 0, 1); o = np.where(o > 0.0031308, 1.055 * o ** (1 / 2.4) - 0.055, 12.92 * o); G2 = (np.clip(o, 0, 1) * 255).astype(np.uint8); return G2, [int(v) for v in np.median(G2.reshape(-1, 3), 0)]


def repartido(z, px):
    """¿el dibujo está por toda la muestra (estampado) o es una raya suelta (una costura, el canto del cojín)? 0 = una sola raya; 1 = igual por todas partes"""
    a = ma._luz(ma.sin_luz(z, px, 0.05)); b = ndimage.gaussian_filter(a, 0.004 * px); n = min(b.shape) // 3; e = [b[i * n:(i + 1) * n, j * n:(j + 1) * n].std() for i in range(3) for j in range(3)]
    return float(np.percentile(e, 25) / max(1e-6, max(e)))


DIBUJO = {"estampada": ["a {} with a patterned fabric", "a {} with striped or checked upholstery", "a {} with a floral print"], "lisa": ["a plain single colour {}", "a plain suede {} with creases", "a {} with plain textured fabric", "a {} with a blanket on it"]}


def estampada(o, cams, X):
    """(24 dic) ¿la tela lleva dibujo de verdad? Los brillos del ante y las arrugas también son «dibujo»: un sofá marrón liso salió atigrado → probabilidad"""
    import plantas, verificador
    n = "sofa" if o["tipo"] == "sofa" or max(o["caja"]["sx"], o["caja"]["sy"]) > 1.3 else "armchair" if o["tipo"] == "sillon" else "chair"; F = [f[0] for f in verificador.recortes(cams, dict(o, caja=o.get("caja_vista") or o["caja"]) if o["tipo"] == "silla" else o, X, n=3)]
    return plantas._notas(verificador._siglip(), F, {k: [x.format(n) for x in v] for k, v in DIBUJO.items()})["estampada"] if F else 1.0


def poner(t, objs, cams, X, IX, detectar, px=500):
    """a los asientos con dibujo en la tela: o["tela"] = dict(img, m, color)"""
    for o in objs:
        if o.get("material") == "piel" or o["tipo"] not in ("sofa", "sillon", "silla") or IX is None or str(o["id"]) not in IX.files or o["tipo"] == "silla" and o.get("estilo") not in ("butaca", "tapizada", "alta", "moderna"): continue
        P = X[IX[str(o["id"])]]; V = []
        if len(P) < 200: continue
        for c, r, z in vistas(o, cams, P):
            q = recorte_exacto(c, r, detectar, ("chair. armchair.",) if o["tipo"] == "silla" else ("sofa. armchair. couch.",))
            if q: V.append((*q, c.fx / z, np.array(getattr(c, "gan", np.ones(3)), float)))
        T = trozos(V, px); E = [z for z in T if repartido(z, px) > 0.25 and dibujo([z], px) > 0.045]; d = dibujo(E or T, px); G = None
        if E and len(E) >= 0.34 * len(T): G, c_, ni_ = tejida(E, px)
        if G is not None and d > 0.06:
            v_ = estampada(o, cams, X)
            if v_ < 0.35: t.log(f"{o.get('nombre')}: lo que parece dibujo son brillos y arrugas ({v_:.2f}): tela lisa"); G = None
        t.log(f"{o.get('nombre')}: {len(V)} siluetas, {len(T)} trozos de tela, dibujo {100 * d:.1f} %" + (" → tejida" if G is not None else ""))
        if G is not None: G, c_ = a_su_color(G, c_, (o.get("colores") or [o["color"]])[0]); n_ = f"obj{o['id']}_tela.png"; Image.fromarray(G).save(t.ruta("texturas", n_)); o["tela"] = dict(img=n_, m=0.5, color=c_, nitidez=round(ni_, 4))
    for o in objs:                                                            # dos sillas iguales: la misma tela (la que se vio mejor)
        if o["tipo"] != "silla" or not o.get("estilo") or o.get("material") == "piel": continue
        q = next((q for q in objs if q is not o and q.get("tela") and q["tela"].get("nitidez", 1) > (o.get("tela") or {}).get("nitidez", 0) and q["tipo"] == "silla" and q.get("estilo") == o["estilo"] and max(abs(q["caja"][k] - o["caja"][k]) for k in ("sx", "sy", "z1")) < 0.16 and max(abs(a - b) for a, b in zip(q["color"], o["color"])) < 90), None)
        if q: o["tela"] = dict(q["tela"]); t.log(f"{o.get('nombre')}: la misma tela que {q.get('nombre')}")
