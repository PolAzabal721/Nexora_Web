"""(24 dic) La tela de verdad de cada asiento: en sus mejores fotos se recorta su silueta exacta (detector + SAM, así no importa que la cámara esté unos centímetros desviada), se buscan dentro
trozos planos, nítidos y sin costuras y, si la tela tiene dibujo (cruces, rayas, terciopelo jaspeado…), se teje con ellos una muestra que se repite sin costuras.
Si es lisa se queda el lino de siempre, con el color medido."""
import math, os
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


GRANDE = {"dibujo": ["a close-up of floral upholstery fabric", "a close-up of patterned tapestry fabric", "a close-up of a printed fabric with flowers and leaves", "a close-up of checked fabric"], "lisa": ["a close-up of plain upholstery fabric", "a plain cushion", "a plain wall", "a knitted blanket"], "otro": ["a carpet", "a wooden floor", "furniture in a room", "a blurry photo", "the edge of a sofa"]}


def _pliegue(z):
    """cuánto cambia la tela de un lado a otro del trozo (un pliegue, una costura o el canto de otro cojín): el mayor salto entre franjas seguidas, de arriba abajo o de lado a lado"""
    a = np.asarray(z.resize((64, 64), Image.BILINEAR)).astype(float); m = max(20.0, a.mean()); r = 0.0
    for k in (0, 1): f = np.stack([a.take(range(i, i + 8), axis=k).mean((0, 1)) for i in range(0, 57, 4)]); r = max(r, float(np.abs(f[2:] - f[:-2]).max(1).max()) / m)
    return r


def flores(cams, P, px=300, lados=(0.45, 0.32, 0.22), n=8, notas=None):
    """(29 dic) la tela de flores grandes: el dibujo mide más que los trozos de siempre y no es «pareja», así que se escogía el cojín liso y el sofá salía gris. Trozos grandes alrededor de los puntos del mueble que se ven en cada foto (sin silueta: la de SAM se quedaba en un cojín),
    y de ellos los que de cerca son tela con dibujo → [recortes a px puntos por metro]"""
    import plantas, verificador
    R, az = [], np.random.default_rng(0); P = np.asarray(P, float); P = P[az.choice(len(P), min(2500, len(P)), replace=False)]; V = []
    for i, c in enumerate(cams):
        u, v, z = c.proyectar(P); d = (z > 0.3) & (u > 0) & (v > 0) & (u < c.w) & (v < c.h)
        if d.mean() > 0.08: V.append((d.mean() * min(3.0, c.fx / float(np.median(z[d])) / 150), i))
    E = []
    for s, i in sorted(V, reverse=True):
        if all(abs(i - j) >= max(3, len(cams) // 45) for j in E): E.append(i)
        if len(E) == 12: break
    I = {}
    for i in E:
        c = cams[i]; ok, u, v, z = g.visibles(c, P, margen=0.02, tol=0.07); D = c.profundidad(); q = np.flatnonzero(ok); I[i] = np.asarray(Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("RGB")); L = []
        for j in az.permutation(q)[:160]:
            for lado in lados:
                t = int(lado * c.fx / z[j]); x, y = int(u[j] - t / 2), int(v[j] - t / 2)
                if t < 40 or x < 0 or y < 0 or x + t > c.w or y + t > c.h: continue
                if D is not None:
                    k = D[int(y * D.shape[0] / c.h):int((y + t) * D.shape[0] / c.h), int(x * D.shape[1] / c.w):int((x + t) * D.shape[1] / c.w)]; k = k[k > 0]
                    if len(k) > 20 and (np.abs(k - z[j]) > 0.22).mean() > 0.08: continue      # asoma el suelo o la pared
                L.append((i, lado, x, y, t))
        R += L[:: max(1, len(L) // 40)]; c.libre()
    if not R: return []
    corte = lambda q: Image.fromarray(I[q[0]][q[3]:q[3] + q[4], q[2]:q[2] + q[4]]); F = [corte(q).resize((224, 224), Image.BICUBIC) for q in R]
    c = np.asarray((notas or (lambda I, D: plantas._por_foto(verificador._siglip(), I, D)))(F, GRANDE))[:, 0]; E = []
    for i in np.argsort(-c * np.array([q[1] * math.exp(-1.8 * _pliegue(f_)) * (0.4 + min(1.0, q[4] / (q[1] * px))) for q, f_ in zip(R, F)])):
        q = R[i]
        if c[i] < 0.6: continue
        if all(q[0] != e[0] or abs(q[2] + q[4] / 2 - e[2] - e[4] / 2) > 0.5 * max(q[4], e[4]) or abs(q[3] + q[4] / 2 - e[3] - e[4] / 2) > 0.5 * max(q[4], e[4]) for e in E): E.append(q)
        if len(E) == n: break
    return [np.clip(np.asarray(corte(q).resize((int(q[1] * px),) * 2, Image.LANCZOS)).astype(np.float32) * np.array(getattr(cams[q[0]], "gan", np.ones(3)), np.float32), 0, 255).astype(np.uint8) for q in E]


def tejida_grande(E, px, lado=1.0):
    """los trozos de flores, cosidos por donde casan, en un paño de 1 m → (textura, color) o (None, porqué)"""
    N = [ma.sin_luz(z, px, 0.22) for z in E]; m = np.median([np.median(z.reshape(-1, 3), 0) for z in N], 0); N = [z * (m / np.maximum(np.median(z.reshape(-1, 3), 0), 8)) for z in N]
    if sum(z.shape[0] * z.shape[1] for z in N) < 0.10 * px * px: return None, "poco a la vista"
    T = ma.tejer(N, px, lado, bloque=0.18, solape=0.055, intentos=500); return (T, [int(v) for v in m]) if T is not None else (None, "trozos pequeños")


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
        if G is not None:
            v_ = estampada(o, cams, X)                                        # (26 dic) con poco dibujo también se pregunta, con menos exigencia: las arrugas de la funda de un sofá granate liso salían como rayitas rosas por todo él (0,02)
            if v_ < (0.35 if d > 0.06 else 0.10): t.log(f"{o.get('nombre')}: lo que parece dibujo son brillos y arrugas ({v_:.2f}): tela lisa"); G = None
        g_ = 0
        if CFG.get("tela_de_flores", True) and o["tipo"] != "silla" and (v_ := estampada(o, cams, X)) > 0.8:      # (29 dic) en 37 asientos, uno de flores (0,97); el siguiente, a rayas (0,71)
            b = o["caja"]; c0, s0 = math.cos(b["yaw"]), math.sin(b["yaw"]); D_ = X[:, :2] - [b["cx"], b["cy"]]; en_ = (np.abs(D_ @ [c0, s0]) < b["sx"] / 2 + 0.1) & (np.abs(D_ @ [-s0, c0]) < b["sy"] / 2 + 0.05) & (X[:, 2] > b["z0"] + 0.12) & (X[:, 2] < b["z1"] + 0.02)
            F = flores(cams, X[en_] if en_.sum() > 400 else P); G2, c2 = tejida_grande(F, 300) if F else (None, "ningún trozo con dibujo"); t.log(f"{o.get('nombre')}: tela de dibujo grande ({v_:.2f}): {len(F)} trozos" + (f", no sale: {c2}" if G2 is None else ""))
            if G2 is not None: G, c_, ni_, g_ = G2, c2, 0.04, 1
        t.log(f"{o.get('nombre')}: {len(V)} siluetas, {len(T)} trozos de tela, dibujo {100 * d:.1f} %" + (" → tejida" if G is not None else ""))
        if G is not None: G, c_ = a_su_color(G, c_, c_ if g_ else (o.get("colores") or [o["color"]])[0]); n_ = f"obj{o['id']}_tela.png"; Image.fromarray(G).save(t.ruta("texturas", n_)); o["tela"] = dict(img=n_, m=1.0 if g_ else 0.5, color=c_, nitidez=round(ni_, 4)); o.update(color=list(c_), colores=[list(c_)] + (o.get("colores") or [])[1:]) if g_ else None      # (29 dic) su color medido era el de la manta gris que tenía encima, y teñía las flores
    for o in objs:                                                            # dos sillas iguales: la misma tela (la que se vio mejor)
        if o["tipo"] != "silla" or not o.get("estilo") or o.get("material") == "piel": continue
        q = next((q for q in objs if q is not o and q.get("tela") and q["tela"].get("nitidez", 1) > (o.get("tela") or {}).get("nitidez", 0) and q["tipo"] == "silla" and q.get("estilo") == o["estilo"] and max(abs(q["caja"][k] - o["caja"][k]) for k in ("sx", "sy", "z1")) < 0.16 and max(abs(a - b) for a, b in zip(q["color"], o["color"])) < 90), None)
        if q: o["tela"] = dict(q["tela"]); t.log(f"{o.get('nombre')}: la misma tela que {q.get('nombre')}")


# ------------------------------------------------------------------ (25 dic) sillas de madera con el asiento tapizado
QUE_ASIENTO = {"dibujo": ["a close-up of striped upholstery fabric", "a close-up of floral upholstery fabric", "a close-up of checked fabric", "a close-up of patterned tapestry fabric"], "lisa": ["a close-up of plain upholstery fabric", "a close-up of plain leather"],
               "madera": ["a close-up of varnished wood", "wooden slats of a chair back"], "otro": ["a tablecloth", "a carpet", "a wooden floor", "a blurry photo", "the edge of a table"]}


QUE_SILLA = {"dibujo": ["a wooden chair with a striped upholstered seat", "a wooden chair with a floral patterned seat cushion", "a dining chair with a checked fabric seat"], "liso": ["a wooden chair with a plain fabric seat", "a wooden chair with a leather seat"], "madera": ["a wooden chair with a solid wood seat", "a wooden chair with a rush woven seat"]}


def trozos_de_asiento(cams, L, tapan=None, px=400, formas=((0.20, 0.10), (0.10, 0.20), (0.14, 0.14)), fotos=6):
    """L: [(centro x, y, giro, medio ancho, medio fondo)] de las sillas del juego, donde se vieron → [(imagen, nitidez, silla, foto)], derechos: de abajo arriba va hacia el respaldo"""
    R = []
    for j, (x, y, gi, ex, ey) in enumerate(L):
        c, s = np.cos(gi), np.sin(gi); eu, ev = np.array([c, s, 0.0]), np.array([-s, c, 0.0]); C = np.array([x, y, 0.47]); V = []
        for i, k in enumerate(cams):
            d = k.C - C; r = float(np.linalg.norm(d)); e = np.array([C + a * eu + b * ev for a in (-ex, ex) for b in (-ey, ey)]); u, v, z = k.proyectar(e)
            if d[2] / r > 0.34 and ((z > 0.3) & (u > 0) & (u < k.w) & (v > 0) & (v < k.h)).mean() > 0.7: V.append((d[2] / r * k.fx / r, i))
        E = []
        for _, i in sorted(V, reverse=True):
            if all(abs(i - q) > 3 for q in E): E.append(i)
            if len(E) == fotos: break
        for i in E:
            im, cob = g.textura_nitida([cams[i]], C - ex * eu - ey * ev, eu, ev, 2 * ex, 2 * ey, normal=np.array([0, 0, 1.0]), px_m=px, max_cams=1, tapan=tapan)
            if cob < 0.05: continue
            M = ndimage.binary_erosion(g.ULTIMA_MASCARA, iterations=2); D = cams[i].profundidad() if CFG.get("asiento_medido", True) else None
            if D is not None:                                                 # (25 dic) lo que se coge tiene que estar a la altura del asiento: se colaban el palo de la silla, la alfombra y la pared, y de esos cantos salían «rayas» en unas sillas granate
                k_, h, w = cams[i], *M.shape; gx, gy = np.meshgrid(np.arange(3, w, 6), np.arange(3, h, 6)); P_ = (C - ex * eu - ey * ev)[None] + ((gx.ravel() + 0.5) / px)[:, None] * eu + ((h - gy.ravel() - 0.5) / px)[:, None] * ev; u, v, z = k_.proyectar(P_); d_ = D[np.clip((v * D.shape[0] / k_.h).astype(int), 0, D.shape[0] - 1), np.clip((u * D.shape[1] / k_.w).astype(int), 0, D.shape[1] - 1)]
                ok = ((d_ > 0) & (np.abs(d_ - z) < 0.055 + 0.015 * z)).reshape(gx.shape); M &= np.kron(ok, np.ones((6, 6), bool))[:h, :w] if min(ok.shape) * 6 >= 6 and np.kron(ok, np.ones((6, 6), bool)).shape[0] >= h and np.kron(ok, np.ones((6, 6), bool)).shape[1] >= w else np.pad(np.kron(ok, np.ones((6, 6), bool)), ((0, 6), (0, 6)), mode="edge")[:h, :w]
            cams[i].libre(); S = np.pad(M.astype(np.int64).cumsum(0).cumsum(1), ((1, 0), (1, 0))); h, w = M.shape
            for lw, lh in formas:                                             # anchos, altos y cuadrados: con uno pequeño no cabe una vuelta entera de las rayas
                lw, lh = int(lw * px), int(lh * px); C_, T = [], []
                for a in range(0, h - lh + 1, max(3, lh // 6)):
                    for b in range(0, w - lw + 1, max(3, lw // 6)):
                        if S[a + lh, b + lw] - S[a, b + lw] - S[a + lh, b] + S[a, b] < 0.97 * lh * lw: continue
                        q = im[a:a + lh, b:b + lw]; f = q.reshape(-1, 3).astype(float); ma_ = (f[:, 0] > f[:, 1]) & (f[:, 1] > f[:, 2]) & (f[:, 0] - f[:, 2] > 0.55 * f[:, 0])
                        if ma_.mean() < 0.30 and 35 < f.mean() < 235: C_.append((ma.nitidez(q), a, b))
                for n_, a, b in sorted(C_, reverse=True):
                    if all(abs(a - p) > 0.6 * lh or abs(b - q) > 0.6 * lw for _, p, q in T): T.append((n_, a, b))
                    if len(T) == 2: break
                R += [(im[a:a + lh, b:b + lw].copy(), n_, j, i) for n_, a, b in T]
    return sorted(R, key=lambda q: -q[1])


def rayada(T, px, dmin=0.022, dmax=0.125):
    """¿los trozos son de una tela a rayas (de delante atrás o de lado a lado)? Rosa y crema tienen la misma claridad: se mira sobre todo el tono, que además no cambia con las sombras → (cada cuántos metros se repite, en qué sentido, [(cuál, cada cuánto en él)] de los que lo enseñan, los mejores primero) o None"""
    R = []
    for t, z in enumerate(T):
        l = np.log(np.asarray(z).astype(np.float32) + 8); Q = [100 * (l[..., 1] - l[..., 0]), 100 * (l[..., 2] - l[..., 0]) * 0.8, 35 * ma._luz(l)]; m = max(2, min(z.shape[:2]) // 10)
        for eje in (0, 1):                                                   # 0: rayas de delante atrás (el tono cambia de lado a lado)
            me = None
            for q in Q:
                q = ndimage.gaussian_filter(q, 0.8)[m:-m, m:-m]; p, o = q.mean(eje), q.mean(1 - eje); n = len(p); p, o = p - ndimage.gaussian_filter1d(p, 0.05 * px), o - ndimage.gaussian_filter1d(o, 0.05 * px); k = float(p.std() / (q.std() + 1.5)) * float(np.clip(1.6 - 0.6 * o.std() / max(1e-3, p.std()), 0, 1))
                if k < 0.15: continue
                f = np.array([float(np.corrcoef(p[:n - d], p[d:])[0, 1]) if n - d > 0.36 * n else -1.0 for d in range(n)])
                for i in range(int(dmin * px), min(int(dmax * px), int(n / 1.8) + 1, n - 2)):      # tienen que verse casi dos vueltas: con una, dos cantos cualesquiera parecen rayas
                    if f[i] > 0.6 and f[i] >= f[i - 1] and f[i] >= f[i + 1] and f[i + 1] > -1 and f[max(2, i // 3):i].min() < 0.25 and (me is None or k * f[i] > 1.15 * me[2]): me = (eje, i / px, k * f[i], t)      # (entre una vuelta y la siguiente tiene que dejar de casar)
            if me: R.append(me)
    def grupo(e):                                                             # los que dicen lo mismo en ese sentido
        L = [q for q in R if q[0] == e]; ce = lambda q: [k for k in L if abs(k[1] - q[1]) < 0.17 * q[1]]; return max((ce(q) for q in L), key=lambda G: sum(k[2] for k in G), default=[])
    G = [grupo(0), grupo(1)]; W = [sum(k[2] for k in g_) for g_ in G]; e = max((0, 1), key=lambda e: (len(G[e]) > 1, W[e])); Q = G[e]
    if len(Q) < 2 or W[e] < 1.25 * W[1 - e] or len(Q) < 0.4 * sum(q[0] == e for q in R): return None
    return float(np.average([k[1] for k in Q], weights=[k[2] for k in Q])), e, [(k[3], k[1]) for k in sorted(Q, key=lambda k: -k[2])]


def muestra_a_rayas(T, px, pasos, eje, veces=4):
    """T: los trozos que enseñan las rayas, el mejor primero; pasos: cada cuánto se repiten en cada uno (la silla se midió algo más cerca o más lejos) → (muestra que se repite, sin costura por ningún lado y con el color de todos, color, metros de lado a lado y de arriba abajo)"""
    def plegada(z, paso):                                                     # sin la sombra de arriba abajo, y una vuelta entera de rayas: la media de las que caben
        z = (np.rot90(z) if eje else z).astype(np.float64); l = ndimage.gaussian_filter1d(z.mean(1), 1.5, axis=0); z = z * (l.mean(0) / np.maximum(4, l))[:, None]; h, w = z.shape[:2]; p = int(round(paso * px))
        if w < p: return None
        x = np.arange(w) % p; A = np.zeros((h, p, 3)); np.add.at(A.transpose(1, 0, 2), x, z.transpose(1, 0, 2)); A = A / np.bincount(x, minlength=p)[None, :, None]; return np.stack([np.asarray(Image.fromarray(A[..., k].astype(np.float32)).resize((P_, h), Image.BILINEAR)) for k in range(3)], -1)
    paso = float(np.median(pasos)); P_ = max(4, int(round(paso * px))); F = [f for f in (plegada(z, q) for z, q in zip(T, pasos)) if f is not None]
    if not F: return None
    b = F[0]; c = np.median([f.mean((0, 1)) for f in F], 0); pr = b.mean(0); med = [pr / pr.mean(0)]
    for f in F[1:6]: q = f.mean(0) / f.mean((0, 1)); s_ = max(range(P_), key=lambda d: float((np.roll(np.log(q), d, 0) * (np.log(med[0]) - np.log(med[0]).mean(0))).sum())); med.append(np.roll(q, s_, 0))
    b = b / pr[None] * np.mean(med, 0)[None] * c; h = b.shape[0]; e = max(4, h // 4); w = np.linspace(0, 1, e)[:, None, None]; y = b[:h - e].copy(); y[:e] = b[:e] * w + b[h - e:] * (1 - w)      # de arriba abajo, el final se funde con el principio
    G = np.tile(y, (1, veces, 1)); al, an = y.shape[0] / px, veces * paso; G = np.rot90(G, -1) if eje else G; return np.ascontiguousarray(np.clip(G, 0, 255).astype(np.uint8)), [int(v) for v in np.median(G.reshape(-1, 3), 0)], (al if eje else an), (an if eje else al)


def con_su_luz(G, c, color):
    """la misma tela con la luz que ya se le quitó al asiento: canal a canal (el rosa y el crema de las rayas siguen siendo rosa y crema) y un poco solo por lo claro y lo oscuro"""
    li = lambda v: np.where(np.asarray(v, float) / 255 > 0.04045, ((np.asarray(v, float) / 255 + 0.055) / 1.055) ** 2.4, np.asarray(v, float) / 255 / 12.92); a, m, d = li(G), np.maximum(li(c), 2e-3), np.maximum(li(color), 2e-3); lu = np.array([0.2126, 0.7152, 0.0722]); k = d / m; k = np.clip(k, 0.5 * (k @ lu), 1.9 * (k @ lu))
    o = np.clip(0.75 * a * k + 0.25 * ((a @ lu) / (m @ lu))[..., None] * d, 0, 1); o = np.where(o > 0.0031308, 1.055 * o ** (1 / 2.4) - 0.055, 12.92 * o); G2 = (np.clip(o, 0, 1) * 255).astype(np.uint8); return G2, [int(v) for v in np.median(G2.reshape(-1, 3), 0)]


def asiento_mas_claro(T, color):
    """(30 dic) unas sillas de caoba con el asiento crema salían con el asiento casi negro: su color se tomaba de los puntos, mezclado con la madera y la sombra. Si los trozos de asiento de tres fotos o más dicen el mismo tono y es mucho más claro, es ese → color o None"""
    F = {}
    for q in T: F.setdefault(q[3], []).append(np.median(np.asarray(q[0]).reshape(-1, 3), 0))
    if len(T) < 8 or len(F) < 3: return None
    A = np.array([np.median(v, 0) for v in F.values()]); m = np.median(A, 0); c = A / np.maximum(1, A.sum(1, keepdims=True)); l = np.log(np.maximum(1, A.sum(1)) / max(1, m.sum()))
    if np.median(np.abs(c - np.median(c, 0)).max(1)) > 0.02 or np.median(np.abs(l)) > 0.15 or m.sum() < 1.5 * max(30, float(np.sum(color))): return None
    return [int(v) for v in m]


def asientos(t, objs, cams, X=None, px=400, estilos=("clasica", "madera", "palillos", "cruz", "rejilla"), notas=None, mirar_silla=None):
    """(25 dic) la tela de las sillas de madera con el asiento tapizado (de comedor, a rayas o con flores): el asiento se ve desde arriba y casi siempre a trozos, entre la mesa y el respaldo; se juntan los de todas las sillas del juego → cuántas sillas"""
    J = {}; hechas = 0
    for o in objs:
        if o["tipo"] == "silla" and o.get("estilo") in estilos and not o.get("tela") and o.get("material") != "piel" and not o.get("talla") and (o["estilo"] == "clasica" or o.get("tapizada")): J.setdefault(o.get("_juego") if o.get("_juego") is not None else ("s", o["id"]), []).append(o)
    for G in J.values():
        L = []
        for o in G: v = o.get("caja_vista") or o["caja"]; L.append((v["cx"], v["cy"], o["caja"]["yaw"], 0.23, 0.23))
        T = trozos_de_asiento(cams, L, g.estorban([q for q in objs if q["tipo"] in ("mesa", "mesita", "mueble_bajo", "armario")]), px)[:36]
        if len(T) < 3: continue
        if notas is None:
            import plantas, verificador
            M_ = verificador._siglip(); notas = lambda I: plantas._por_foto(M_, [Image.fromarray(np.ascontiguousarray(z)) for z in I], QUE_ASIENTO)
        P = np.asarray(notas([q[0] for q in T])); B = [q for q, p in zip(T, P) if p[0] > 0.55]; li = sum(p[1] > 0.55 for p in P); no = G[0].get("nombre")
        t.log(f"asientos de {len(G)} silla(s) como {no}: {len(T)} trozos, {len(B)} con dibujo, {li} lisos")
        cl = asiento_mas_claro(T, G[0]["color"][:3]) if CFG.get("asiento_mas_claro", True) else None
        if cl:
            t.log(f"  el asiento se ve mucho más claro que {G[0]['color'][:3]}: {cl}")
            for o in G: o["color"] = list(cl); hechas += 1
        if len(B) < 3 or len({q[3] for q in B}) < 2 or li > 1.5 * len(B):      # los trozos son pequeños y salen movidos: por sí solos no parecen nada. Vale si las rayas se repiten igual en dos fotos o más y las sillas enteras parecen tapizadas con dibujo
            r = rayada([q[0] for q in T], px)
            if li > 1.5 * len(B) + 2 or not r or len({T[k][3] for k, _ in r[2]}) < 2 or len(r[2]) < CFG.get("rayas_trozos", 3): continue      # (30 dic) con dos trozos de diez, unos asientos granates de lunares salían a rayas verdes
            if mirar_silla is None:
                import plantas, verificador
                v_ = [plantas._notas(verificador._siglip(), F, QUE_SILLA)["dibujo"] for F in ([f[0] for f in verificador.recortes(cams, dict(o, caja=o.get("caja_vista") or o["caja"]), X, n=3)] for o in G[:5]) if F]
            else: v_ = [mirar_silla(o) for o in G[:5]]
            t.log(f"  rayas cada {100 * r[0]:.1f} cm en {len(r[2])} trozos; las sillas parecen de tela con dibujo: {np.round(v_, 2).tolist()}")
            if not v_ or np.mean(v_) < 0.42: continue
            B = T
        I = [q[0] for q in B[:36]]; r = rayada(I, px); q = muestra_a_rayas([I[k] for k, _ in r[2]], px, [p for _, p in r[2]], r[1]) if r else None
        if q: G_, c, an, al = q; que = f"a rayas, cada {100 * r[0]:.1f} cm"
        else:
            I = [z for z in I if z.shape[0] == z.shape[1]]
            if len(I) < 2: continue
            if B is T: continue
            G_, c, ni = tejida(I, px)
            if G_ is None: continue
            an = al = G_.shape[0] / px; que = "con dibujo"
        co = np.median([o["color"][:3] for o in G], 0); G_, c = con_su_luz(G_, c, co) if co.sum() > 200 else (G_, c)
        n_ = f"asiento_{G[0]['id']}.png"; Image.fromarray(np.ascontiguousarray(G_)).save(t.ruta("texturas", n_)); t.log(f"  tela {que}, color {c}")
        for o in G: o["tela"] = dict(img=n_, m=round(an, 4), al=round(al, 4), color=c, nitidez=1.0, asiento=True); o["color"] = list(c); hechas += 1
    return hechas
