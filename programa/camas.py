"""(24 dic) La cama, como está: cuántas almohadas y cojines tiene, dónde y de qué color (o ninguna, si la colcha la tapa entera), y si de verdad lleva cabecero, piecero o laterales.
Antes se ponían siempre dos almohadas y un cabecero en cuanto había algo alto detrás, aunque fuera la cómoda de al lado."""
import math, os
import numpy as np
from PIL import Image
import geometria as g
import verificador as ve
from cojines import desgirar
from comun import CFG


def completar(t, objs, X, dentro=None, dist=None):
    """(24 dic) una cama de un metro por metro cuarenta no existe: solo se vio un trozo (desde la puerta, o tapada). Se alarga hasta los 1,95-2,05 m hacia donde la nube tiene puntos a la altura de la colcha o hacia la pared
    más cercana, sin pisar otro mueble. dentro(p): ¿está en la habitación?; dist(p): metros a la pared. → cuántas se han completado"""
    n = 0
    for o in objs:
        b = o["caja"]
        if o["tipo"] != "cama" or o.get("cuna") or max(b["sx"], b["sy"]) >= 1.72 or abs(math.remainder(b["yaw"], math.pi / 2)) > 0.09: continue
        k = int(round(b["yaw"] / (math.pi / 2))) % 2; hx, hy = (b["sx"] / 2, b["sy"] / 2) if k == 0 else (b["sy"] / 2, b["sx"] / 2); c = np.array([b["cx"], b["cy"]]); z1 = b["z1"]; T = X[(X[:, 2] > max(0.22, z1 - 0.30)) & (X[:, 2] < z1 + 0.22)][:, :2] - c; me = None
        for eje, sg in ((0, 1), (0, -1), (1, 1), (1, -1)):
            lar, an = (hx, hy) if eje == 0 else (hy, hx)
            if not 0.38 <= an <= 1.05: continue                               # el ancho que quedaría no es de cama
            for total in (1.95, 2.05, 1.85):
                falta = total - 2 * lar; m = c.copy(); m[eje] += sg * (lar + falta / 2); q = T - (m - c); d = (np.abs(q[:, eje]) < falta / 2) & (np.abs(q[:, 1 - eje]) < an * 0.9); cel = len(np.unique(np.floor(q[d] / 0.1).astype(int), axis=0)) / max(1.0, falta * 2 * an * 0.9 / 0.01)
                pt = [m + np.array([u * falta / 2, v * an * 0.8] if eje == 0 else [v * an * 0.8, u * falta / 2]) for u in (-0.9, 0, 0.9) for v in (-1, 0, 1)]
                if dentro and not all(dentro(p) for p in pt): continue
                if any(p_ is not o and p_["tipo"] not in ("alfombra", "lampara_techo", "cuadro", "cortina", "lampara_pie", "cama") and p_["caja"]["z1"] > 0.35 and any(_en(p, p_["caja"]) for p in pt) for p_ in objs): continue
                fin = m.copy(); fin[eje] += sg * falta / 2; pa = float(dist(fin)) if dist else 9.0; s = min(1.0, cel / 0.5) + (0.45 if pa < 0.12 else 0.2 if pa < 0.3 else 0.0) + (0.05 if total == 1.95 else 0.0)
                if (cel > 0.18 or pa < 0.15) and (me is None or s > me[0]): me = (s, eje, sg, total, cel, pa)
        if me is None: continue
        _, eje, sg, total, cel, pa = me; lar = hx if eje == 0 else hy; c[eje] += sg * (total / 2 - lar); q = [2 * hx, 2 * hy]; antes = tuple(q); q[eje] = total; b.update(cx=float(c[0]), cy=float(c[1]), sx=float(q[0] if k == 0 else q[1]), sy=float(q[1] if k == 0 else q[0])); o["completada"] = True; n += 1
        t.log(f"{o.get('nombre', 'cama')}: solo se vio un trozo ({antes[0]:.2f} × {antes[1]:.2f} m): {q[0]:.2f} × {q[1]:.2f} (puntos {cel:.0%}, a {pa:.2f} m de la pared)")
    return n


def _en(p, b, m=0.0): c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = np.asarray(p, float) - [b["cx"], b["cy"]]; return abs(d @ [c, s]) < b["sx"] / 2 + m and abs(d @ [-s, c]) < b["sy"] / 2 + m


def tapadas(c):
    """(30 dic, Pol: «la cama está con un montículo, con almohadas dentro, y no lo simula») La colcha sube por encima de las almohadas, pero un cojín puesto encima, a un tercio de la cama, pasaba por ser la almohada y la cama salía abierta, con la sábana al aire.
    Con bulto en la cabecera y ninguna almohada junto a ella, van debajo; lo que se vio es un cojín y se queda encima → si lo ha cambiado"""
    L = c.get("almohadas") or []
    if not c.get("bulto") or not L or min(q["u"] for q in L) < -0.42: return False
    c["cojines_encima"] = [q for q in L if q["w"] < 0.62]; c["almohadas"] = []; return True


def ejes(o):
    """centro en planta, eje de los pies (de la cabecera a los pies), eje a lo ancho, medio largo y medio ancho"""
    b = o["caja"]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); n = {"x0": (-1, 0), "x1": (1, 0), "y0": (0, -1), "y1": (0, 1)}[o["frente"]]; p = np.array([c * n[0] - s * n[1], s * n[0] + c * n[1]]); L, A = (b["sx"] / 2, b["sy"] / 2) if n[0] else (b["sy"] / 2, b["sx"] / 2)
    return np.array([b["cx"], b["cy"]]), p, np.array([-p[1], p[0]]), L, A


def mejores_vistas(cams, o, zc, n=4):
    """fotos donde la parte de arriba de la cama sale entera, grande y despejada"""
    c0, p, q, L, A = ejes(o); Q = np.array([[*(c0 + p * L * u + q * A * v), zc + 0.04] for u in np.linspace(-0.9, 0.9, 7) for v in np.linspace(-0.85, 0.85, 5)]); V = []
    for i, c in enumerate(cams):
        d = float(np.hypot(*(c.C[:2] - c0))); al = c.C[2] - zc
        if al < 0.35 or d > 5.5: continue
        u, v, z = c.proyectar(Q); k = (z > 0.2) & (u > 3) & (v > 3) & (u < c.w - 3) & (v < c.h - 3)
        if k.mean() < 0.4: continue
        V.append((float(k.mean()) * min(1.0, al / max(0.3, d) * 1.6) * min(1.0, 2.2 / max(0.5, d)), i))
    out = []
    for s, i in sorted(V, reverse=True)[:30]:
        ok = g.visibles(cams[i], Q, margen=0.25, tol=0.15)[0].mean(); cams[i].libre()
        if ok > 0.3 and all(abs(i - j) > max(4, len(cams) // 30) for _, j in out): out.append((s * ok, i))
        if len(out) == n: break
    return [i for _, i in sorted(out, reverse=True)]


def en_plano(c, px, z):
    """el punto de la foto llevado al plano horizontal de altura z"""
    d = np.linalg.inv(np.asarray(c.R)) @ np.array([(px[0] - c.cx) / c.fx, (px[1] - c.cy) / c.fy, 1.0])
    if abs(d[2]) < 1e-6: return None
    t = (z - c.C[2]) / d[2]; return c.C + d * t if t > 0 else None


ALMOHADA_DE = {"blanca": ["a white pillow", "white pillows on a bed"], "color": ["a colored pillow", "a dark pillow"], "dibujo": ["a patterned pillow", "a striped pillow"]}
COLCHA_LISA = {"lisa": ["plain white bedding", "a plain white duvet cover"], "dibujo": ["a duvet cover with a printed pattern", "striped bedding", "floral bedding", "a quilted bedspread", "a knitted blanket"]}
QUE_BULTO = {"almohada": ["a pillow on a bed", "two stacked bed pillows", "a white pillow"], "cojin": ["a decorative cushion on a bed", "a colorful throw pillow"], "toalla": ["folded towels on a bed", "a stack of folded towels"], "ropa": ["folded clothes on a bed", "a folded blanket on a bed", "a pile of laundry"], "cama": ["a duvet on a bed", "a mattress", "the foot of a bed"],
             "otro": ["a stuffed animal", "a bag on a bed", "a book on a bed"]}


def almohadas(o, cams, detectar, zc, pts=None, notas=None):
    """→ lista [dict(u, v, w, voto, color, foto, lado)] (u: de −1 cabecera a 1 pies; v: a lo ancho en metros desde el centro) o None si no se ha podido mirar.
    (25 dic) pts: los puntos de la cama, para saber dónde está cada una (llevando su centro al plano del colchón, dos almohadas apiladas caían fuera de la cama y se perdían). notas(fotos, preguntas): para no tomar por almohada unas toallas dobladas a los pies, que le daban la vuelta a la cama"""
    I = mejores_vistas(cams, o, zc)
    if not I: return None
    c0, p, q, L, A = ejes(o); b = o["caja"]; T = []; z_ = zc + 0.09
    for orden, i in enumerate(I):
        c = cams[i]; E = ve.superficie(dict(b, z1=max(b["z1"], zc + 0.35))); u, v, z = c.proyectar(E); k_ = z > 0.1; k = ve.giro(c); im = np.rot90(np.asarray(Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("RGB")), k); H, W = im.shape[:2]
        r = ve.girar_caja((max(0, u[k_].min()), max(0, v[k_].min()), min(c.w, u[k_].max()), min(c.h, v[k_].max())), c.w, c.h, k); m = 0.05 * max(r[2] - r[0], r[3] - r[1]); r = [int(max(0, r[0] - m)), int(max(0, r[1] - m)), int(min(W, r[2] + m)), int(min(H, r[3] + m))]
        if min(r[2] - r[0], r[3] - r[1]) < 70: continue
        f = Image.fromarray(im[r[1]:r[3], r[0]:r[2]].copy()); w_, h_ = f.size; f2 = f.resize((w_ * 2, h_ * 2), Image.BICUBIC) if max(w_, h_) < 500 else f; D = []
        for et, s, u0, u1, v0, v1 in sorted(detectar(f2, ("pillow. bed.", "cushion. pillow on a bed.")), key=lambda q: -q[1]):
            if "pillow" not in et and "cushion" not in et or "bed" in et and "pillow" not in et: continue
            a = (r[0] + u0 * w_, r[1] + (1 - v1) * h_, r[0] + u1 * w_, r[1] + (1 - v0) * h_); P = [en_plano(c, desgirar(px, c.w, c.h, k), z_) for px in (((a[0] + a[2]) / 2, (a[1] + a[3]) / 2), (a[0], (a[1] + a[3]) / 2), (a[2], (a[1] + a[3]) / 2))]
            if any(x is None for x in P): continue
            alza = None
            if pts is not None and len(pts) > 200:
                e0, e1 = desgirar((a[0], a[1]), c.w, c.h, k), desgirar((a[2], a[3]), c.w, c.h, k); lo, hi = np.minimum(e0, e1), np.maximum(e0, e1); me, me2 = (lo + hi) / 2, (hi - lo) * 0.32; ok_, uu, vv, _ = g.visibles(c, pts, margen=0.10); j = np.flatnonzero(ok_ & (np.abs(uu - me[0]) < me2[0]) & (np.abs(vv - me[1]) < me2[1])); al_ = pts[j][pts[j][:, 2] > zc + 0.03]; c._prof = None
                if len(al_) >= 10: P[0] = np.median(al_, 0); alza = float(np.percentile(al_[:, 2], 85) - zc)
            uc, vc, an = float((P[0][:2] - c0) @ p) / L, float((P[0][:2] - c0) @ q), float(np.hypot(*(P[1][:2] - P[2][:2])))
            if not 0.22 < an < 1.05 or abs(uc) > (1.12 if alza is not None else 1.3) or abs(vc) > A + 0.15: continue
            if any(max(0, min(a[2], z[2]) - max(a[0], z[0])) * max(0, min(a[3], z[3]) - max(a[1], z[1])) > 0.6 * min((a[2] - a[0]) * (a[3] - a[1]), (z[2] - z[0]) * (z[3] - z[1])) for z, *_ in D): continue
            D.append((a, s, uc, vc, an, alza))
        for a, s, uc, vc, an, alza in D:
            t = im[int(a[1] + 0.22 * (a[3] - a[1])):int(a[3] - 0.22 * (a[3] - a[1])), int(a[0] + 0.22 * (a[2] - a[0])):int(a[2] - 0.22 * (a[2] - a[0]))]
            if min(t.shape[:2]) < 8: continue
            ga = np.array(getattr(c, "gan", np.ones(3)), float); q_ = 0.18 * max(a[2] - a[0], a[3] - a[1]); T.append(dict(alza=alza, cerca=Image.fromarray(im[int(max(0, a[1] - q_)):int(a[3] + q_), int(max(0, a[0] - q_)):int(a[2] + q_)].copy()), u=float(np.clip(uc, -1, 1)), v=float(np.clip(vc, -A + 0.2, A - 0.2)), w=an, voto=float(s), vista=orden, foto=t, lado=min(t.shape[:2]), color=[int(x) for x in np.clip(np.median(t.reshape(-1, 3), 0) * ga, 0, 255)]))
    C = []
    for q_ in sorted(T, key=lambda q: -(q["voto"] * (1.0 if q["vista"] == 0 else 0.85))):
        if not any(abs(q_["v"] - z["v"]) < 0.36 and abs(q_["u"] - z["u"]) * L < 0.40 for z in C): C.append(q_)
    d = o["cama"]; viva = lambda c: max(c) - min(c) > 0.4 * max(c); hue = lambda c: math.degrees(math.atan2(math.sqrt(3) * (c[1] - c[2]), 2 * c[0] - c[1] - c[2]))
    for k in ("color_brazos", "color_base"):                                  # del rojo de los brazos: es el brazo, no una almohada. (25 dic) Solo si no se puede preguntar: con luz de bombilla, la almohada blanca sale del mismo naranja que la madera
        c = d.get(k)
        if c and viva(c) and notas is None: C = [q_ for q_ in C if not viva(q_["color"]) or abs((hue(q_["color"]) - hue(c) + 180) % 360 - 180) > 22]
    igual = lambda q_: [z for z in T if abs(z["v"] - q_["v"]) < 0.35 and abs(z["u"] - q_["u"]) * L < 0.45]
    if notas is not None and C:                                               # ¿es una almohada o unas toallas? Se miran todas sus fotos
        E_ = []
        for q_ in C:
            n_ = notas([z["cerca"] for z in sorted(igual(q_), key=lambda z: -z["voto"])[:4]], QUE_BULTO); q_["que"] = max(n_, key=n_.get); s_ = n_["almohada"] + n_["cojin"]; q_["es"] = float(s_); w_ = notas([z["cerca"] for z in sorted(igual(q_), key=lambda z: -z["voto"])[:4]], ALMOHADA_DE) if s_ > 0.3 else {}; q_["blanca"] = bool(w_.get("blanca", 0) > 0.55)
            if s_ > 0.45 or s_ > 0.30 and (q_["alza"] or 0) > 0.13: E_.append(q_)
        almohadas.fuera = [q_ for q_ in C if not any(q_ is z for z in E_)]; C = E_
    if len(I) > 1: C = [q_ for q_ in C if q_["voto"] > 0.60 or q_["voto"] > 0.30 and sum(z["vista"] != q_["vista"] for z in igual(q_)) >= 1 or q_["voto"] > 0.45 and q_.get("es", 0) > 0.5]
    return C


def con_dibujo(foto, blanca=False):
    """(26 dic) ¿la funda de la almohada lleva dibujo? foto: su trozo de en medio → el trozo sin la sombra grande de los pliegues, listo para repetirse en espejo, o None si es lisa. Dos almohadas de flores rojas y amarillas salían de un naranja liso"""
    from scipy import ndimage
    a = np.asarray(foto).astype(np.float32); h, w = a.shape[:2]
    if min(h, w) < 26 or blanca: return None
    l = np.log(a + 10); g_ = l.mean(2); cr = ndimage.median_filter(l - g_[..., None], (3, 3, 1)); L = g_ - ndimage.gaussian_filter(g_, 0.22 * min(h, w)); viva = float(np.sqrt(cr.reshape(-1, 3).var(0).sum())); claro = float(np.std(ndimage.median_filter(L, 3)))
    if viva < 0.15 and claro < 0.17: return None
    b = ndimage.gaussian_filter(g_, 0.35 * min(h, w)); z = np.exp(l - 0.7 * (b - np.median(b))[..., None]) - 10; return np.clip(z, 0, 250).astype(np.uint8)


def poner(t, o, cams, P, C, detectar):
    """P, C: los puntos de la propia cama (no los de alrededor) y su color. Completa o["cama"]"""
    import plantas
    d = o["cama"]; zc = d.get("alto_colchon", 0.5); almohadas.fuera = []; R = almohadas(o, cams, detectar, zc, P, (lambda F, Q: plantas._notas(ve._siglip(), F, Q)) if CFG.get("almohada_o_toalla", True) else None)
    if almohadas.fuera: t.log("cama: lo que parecía una almohada es " + ", ".join(f"{q['que']} ({q['es']:.2f} de almohada, a {q['u']:+.2f})" for q in almohadas.fuera))
    if R is None: t.log("cama: no hay fotos buenas para ver las almohadas"); return
    if R and not (d.get("costado_n") or d.get("costado_p")) and (len(R) > 1 or not d.get("con_cabecero")) and np.mean([q["u"] for q in R]) > 0.25 and sum(q["voto"] for q in R if q["u"] > 0.3) > 1.5 * sum(q["voto"] for q in R if q["u"] < -0.3):      # las almohadas están en la otra punta: la cabecera es esa
        o["frente"] = {"y0": "y1", "y1": "y0", "x0": "x1", "x1": "x0"}[o["frente"]]; t.log(f"cama: las almohadas están al otro lado; pies hacia {o['frente']}")
        for q in R: q["u"], q["v"] = -q["u"], -q["v"]
        a, b = d.pop("costado_n", None), d.pop("costado_p", None); d.pop("piecero", None); d["con_cabecero"] = False
        if a: d["costado_p"] = a
        if b: d["costado_n"] = b
    c0, p, q_, L, A = ejes(o); lista = [q for q in R if q["u"] < 0.2]
    lista = sorted(lista, key=lambda q: (q["u"], q["v"]))[:6]; d["almohadas"] = [dict(v=round(q["v"], 3), u=round(q["u"], 3), w=round(float(np.clip(q["w"], 0.38, 0.75)), 3), color=[238, 235, 228] if q.get("blanca") else q["color"], **(dict(blanca=True) if q.get("blanca") else {})) for q in lista]
    if CFG.get("almohada_con_dibujo", True):
        for j, (q, z) in enumerate(zip(lista, d["almohadas"])):
            im = con_dibujo(q["foto"], q.get("blanca"))
            if im is not None: z["img"] = f"obj{o['id']}_almohada{j}.jpg"; os.makedirs(t.ruta("texturas"), exist_ok=True); k = max(1.0, 220 / min(im.shape[:2])); Image.fromarray(im).resize((int(im.shape[1] * k), int(im.shape[0] * k)), Image.LANCZOS).save(t.ruta("texturas", z["img"]), quality=93)
    if len(P) > 200:                                                          # cabecero y piecero: con los puntos de la cama, y a todo lo ancho
        u, v = ((P[:, :2] - c0) @ p) / L, (P[:, :2] - c0) @ q_
        for nm, k in (("cabecero", u < -0.86), ("piecero", u > 0.86)):
            m = k & (P[:, 2] > zc + 0.13) & (P[:, 2] < zc + 1.1); tr = np.bincount(np.clip(((v[m] / A + 1) / 2 * 10).astype(int), 0, 9), minlength=10) >= 4 if m.sum() else np.zeros(10, bool)
            if tr.mean() >= 0.6: alto = float(np.percentile(P[m][:, 2], 92))
            else: alto = 0.0
            if nm == "cabecero":
                d["con_cabecero"] = bool(alto) or bool(d.get("con_cabecero") and tr.mean() >= 0.4)
                if alto: d["alto_cabecero"] = float(np.clip(alto, zc + 0.15, zc + 0.85)); d["color_cabecero"] = [int(x) for x in np.median(C[m], 0)]
            elif not alto: d.pop("piecero", None)
            else: d["piecero"] = float(np.clip(alto, zc + 0.10, zc + 0.6)); d.setdefault("color_brazos", [int(x) for x in np.median(C[m], 0)])
    t.log(f"cama: {len(d['almohadas'])} almohadas a la vista " + ", ".join(f"({q['u']:+.2f}, {q['v']:+.2f} m) {q['color']}" for q in d["almohadas"]) + f"; cabecero {'de ' + format(d.get('alto_cabecero', 0), '.2f') + ' m' if d.get('con_cabecero') else 'no'}, piecero {format(d['piecero'], '.2f') + ' m' if d.get('piecero') else 'no'}")


def mayor_rectangulo(M):
    """el rectángulo más grande dentro de una máscara (pila de alturas) → (f0, f1, c0, c1), f1 y c1 sin incluir"""
    h, w = M.shape; H = np.zeros(w, int); mej = (0, 0, 0, 0, 0)
    for r in range(h):
        H = np.where(M[r], H + 1, 0); P = []
        for c in range(w + 1):
            a = H[c] if c < w else 0; ini = c
            while P and P[-1][1] >= a:
                i, k = P.pop(); s = k * (c - i)
                if s > mej[0]: mej = (s, r - k + 1, r + 1, i, c)
                ini = i
            P.append((ini, a))
    return mej[1:]


def colcha_limpia(im, ok, px, brazos=None):
    """(24 dic) im: la cama vista desde arriba (la cabecera arriba); ok: lo que se ve de verdad. → (trozo limpio, x0, y0, ancho, alto en metros desde la esquina de abajo a la izquierda) o None.
    Fuera lo que no es colcha: el brazo rojo que asoma, la pata de un mueble o una sombra dura; lo demás de la cama se cubre repitiendo ese trozo en espejo"""
    from scipy import ndimage
    n = max(2, int(0.025 * px)); h, w = im.shape[0] // n, im.shape[1] // n; z = im[:h * n, :w * n].astype(np.float32).reshape(h, n, w, n, 3).transpose(0, 2, 1, 3, 4).reshape(h, w, -1, 3); v = ok[:h * n, :w * n].reshape(h, n, w, n).mean((1, 3)) > 0.98
    if v.sum() < 60: return None
    md, me = np.median(z, 2), z.mean(2); L = ndimage.uniform_filter(me.mean(-1), 3); t = np.median(L[v]); mal = (L < 0.62 * t) | (L > 1.7 * t); s = me.sum(-1); tono = me / np.maximum(1, s[..., None])
    g = ndimage.uniform_filter(tono, (5, 5, 0)); tm = np.median(tono[v], 0); mal |= np.abs(g - tm).max(-1) > 0.10                                              # una zona entera de otro color (los hilos de un cuadro escocés se promedian)
    if brazos is not None and max(brazos) - min(brazos) > 0.4 * max(brazos): b = np.array(brazos, float); b /= b.sum(); mal |= (np.abs(md / np.maximum(1, md.sum(-1, keepdims=True)) - b).max(-1) < 0.13) & (np.median(np.abs(z - md[:, :, None]), 2).max(-1) < 18)
    q = z.max(-1) >= 252; mal |= q.mean(-1) > 0.25                            # (25 dic) lo quemado no es dibujo: una colcha blanca al sol salía a manchas
    M = v & ~ndimage.binary_dilation(mal & v, iterations=1); f0, f1, c0, c1 = mayor_rectangulo(M)
    if min(f1 - f0, c1 - c0) * n < 0.35 * px or (f1 - f0) * (c1 - c0) * n * n < 0.16 * px * px: return None
    r = im[f0 * n:f1 * n, c0 * n:c1 * n]; return np.ascontiguousarray(r), c0 * n / px, (im.shape[0] - f1 * n) / px, (c1 - c0) * n / px, (f1 - f0) * n / px


CLASE = {"tapizada": ["a bed with an upholstered fabric headboard", "a bed with a padded headboard"], "madera": ["a wooden bed with a solid wooden headboard"], "barrotes": ["a wooden bed with a slatted headboard"],
         "metal": ["a metal bed frame with vertical bars", "a white iron bed with brass knobs"], "divan": ["a mattress on a divan base without a headboard", "a box spring bed covered with a duvet"], "sofa_cama": ["a sofa bed with armrests", "a daybed with upholstered sides"]}
PIE = {"si": ["a bed with a footboard at the foot end", "an iron bed with a high foot end"], "no": ["a bed without a footboard"]}
FORJA = {"blanca": ["a white metal bed frame"], "negra": ["a black metal bed frame", "a black iron bed with brass or chrome knobs"], "laton": ["an all brass bed frame"], "gris": ["a silver metal bed frame"]}
COLOR_FORJA = {"blanca": [236, 232, 220], "negra": [28, 28, 30], "laton": [196, 152, 78], "gris": [150, 150, 152]}


TRINEO = {"trineo": ["a sleigh bed with a curved scrolled headboard and footboard", "an antique french bed with a carved curved wooden frame"], "recta": ["a bed with a straight headboard", "a wooden bed with a flat headboard", "a metal bed frame"], "nada": ["a mattress on a divan base", "a bed covered with a duvet", "a pile of pillows"]}
PANEL = {"rejilla": ["a bed headboard with a woven cane panel", "a woven rattan cane panel"], "madera": ["a solid polished wood headboard"], "tela": ["an upholstered headboard"]}
CAOBA = {"oscura": ([96, 52, 32], ["a dark mahogany wooden bed"]), "rojiza": ([134, 74, 40], ["a reddish brown walnut wooden bed", "a cherry wood bed"]), "clara": ([176, 128, 78], ["a light pine wooden bed", "a light oak bed"]), "blanca": ([232, 228, 218], ["a white painted wooden bed"])}


def trineo(t, o, M, F):
    """(29 dic) la cama de trineo, con el cabecero y el piecero enrollados hacia fuera, salía como una caja tapizada. En doce camas, la que lo es da 0,95 y la siguiente, 0,52 → sí o no; lo deja en o["cama"]"""
    import plantas
    d = o["cama"]; p = float(plantas._por_foto(M, F, TRINEO)[:, 0].mean())
    if p < 0.8: return False
    q = plantas._notas(M, F, PANEL); w = plantas._notas(M, F, {k: v[1] for k, v in CAOBA.items()}); k = max(w, key=w.get); pi = d.get("piecero") if isinstance(d.get("piecero"), (int, float)) else None
    d.update(clase="trineo", con_piecero=True, con_cabecero=True, panel=max(q, key=q.get), color_armazon=list(CAOBA[k][0]));
    me = next((d[c_] for c_ in ("color_brazos", "color_base") if d.get(c_) and d[c_][0] > 1.12 * d[c_][1] > 1.2 * d[c_][2]), None)      # lo medido en la nube, si es de madera, sabe más que el nombre
    if me and k != "blanca": d["color_armazon"] = [int(0.9 * me[0]), int(0.75 * me[1]), int(0.68 * me[2])] if k in ("rojiza", "oscura") or sum(me) < 330 else list(me)
    d.pop("costado_n", None); d.pop("costado_p", None)
    if pi: d["alto_piecero"] = float(pi)
    t.log(f"cama: de trineo ({p:.2f}), {k} ({w[k]:.2f}), con {d['panel']} en medio ({q[d['panel']]:.2f}); cabecero {d.get('alto_cabecero')}, piecero {pi}"); return True


def quemada(im, ok):
    """qué parte de la foto de la colcha está quemada (sin dibujo que copiar)"""
    q = im[ok]; return float((q.max(-1) >= 252).mean()) if len(q) else 0.0


BRAZOS = {"brazos": ["a sofa bed with armrests", "a daybed with a back and side arms", "a baby crib with sides"], "cama": ["a double bed with a bedspread", "a bed with pillows", "a mattress on a bed frame", "a bed seen from the side"]}
CABECERO = {"si": ["a bed with a wooden headboard", "a bed with an upholstered headboard", "a bed with a metal headboard"], "no": ["a bed without a headboard against a plain wall", "a bed without a headboard next to a window", "a mattress on the floor"]}


def sin_inventos(t, o, M, F):
    """(25 dic) los «brazos» eran el bulto de las almohadas, y el «cabecero», el alféizar de la ventana de detrás: solo si en las fotos se ven. En cinco camas: brazos 0,43 en la que los tiene y 0,31 como mucho en las demás; cabecero 0,20 y 0,23 en las que lo tienen y 0,09 en las que no"""
    import plantas
    d = o["cama"]; k = d.get("clase")
    if (d.get("costado_n") or d.get("costado_p")) and k != "sofa_cama":
        p = plantas._notas(M, F, BRAZOS)["brazos"]
        if p < 0.37: d.pop("costado_n", None); d.pop("costado_p", None); t.log(f"  brazos: en las fotos no se ven ({p:.2f}), fuera")
    if d.get("con_cabecero") and k in (None, "divan"):
        p = plantas._notas(M, F, CABECERO)["si"]
        if p < 0.12: d["con_cabecero"] = False; d.pop("alto_cabecero", None); d.pop("color_cabecero", None); t.log(f"  cabecero: en las fotos no se ve ({p:.2f}), fuera")


def clase(t, o, cams, X):
    """(24 dic) de qué es la cama: tapizada, de madera, de forja, canapé o sofá cama. Una de forja blanca con bolas de latón se dibujaba como una caja tapizada"""
    import plantas
    F = [f[k] for f in ve.recortes(cams, o, X, n=4) for k in (0, 1)]; d = o.setdefault("cama", {})
    if not F: return
    M = ve._siglip()
    if CFG.get("cama_trineo", True) and trineo(t, o, M, F): return
    c = plantas._notas(M, F, CLASE); k = max(c, key=c.get); t.log(f"cama: {k} ({', '.join(f'{a} {b:.2f}' for a, b in sorted(c.items(), key=lambda z: -z[1])[:3])})")
    if c[k] >= 0.45: d["clase"] = k
    try: sin_inventos(t, o, M, F[::2])
    except Exception as e_: t.log(f"brazos y cabecero: {e_}")
    if c[k] < 0.45: return
    if k in ("metal", "madera", "barrotes"):
        p = plantas._notas(M, F, PIE); d["con_piecero"] = bool(p["si"] > 0.6 or d.get("piecero") and p["si"] > 0.35)
        if k == "metal": q = plantas._notas(M, F, FORJA); e = max(q, key=q.get); d["color_armazon"] = list(COLOR_FORJA[e]); d["bolas"] = "laton" if e in ("blanca", "negra") and q["laton"] > 0.12 else "igual"; t.log(f"  forja {e} ({q[e]:.2f}), {'con' if d['con_piecero'] else 'sin'} piecero ({p['si']:.2f})")
        else: b = d.get("color_cabecero") or d.get("color_base"); d["color_armazon"] = list(b) if b and (b[0] > b[1] > b[2] or min(b) > 170 or max(b) < 80) else [150, 108, 70]
    elif k == "divan" and c[k] > 0.6 and not d.get("alto_cabecero"): d["con_cabecero"] = False


def telas_vistas(o, cams, n=4):
    """trozos de foto llenos de colcha (de media cama hacia los pies, sin las almohadas ni el cuarto de alrededor): con la foto de la cama entera, la pared y la madera también daban su color"""
    d = o["cama"]; z = d.get("alto_colchon", 0.5) + 0.05; F = []
    for i in mejores_vistas(cams, o, d.get("alto_colchon", 0.5), n):
        c = cams[i]; c0, p, q, L, A = ejes(o); Q = np.array([[*(c0 + p * L * u + q * A * v), z] for u in (-0.25, 0.1, 0.45, 0.85) for v in (-0.75, 0.0, 0.75)]); u, v, w = c.proyectar(Q); k = (w > 0.1) & (u > 0) & (v > 0) & (u < c.w) & (v < c.h)
        if k.sum() < 5: continue
        r = [max(0, u[k].min()), max(0, v[k].min()), min(c.w, u[k].max()), min(c.h, v[k].max())]
        if min(r[2] - r[0], r[3] - r[1]) < 40: continue
        g_ = ve.giro(c); F.append(Image.fromarray(np.rot90(np.asarray(Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("RGB"))[int(r[1]):int(r[3]), int(r[0]):int(r[2])], g_).copy()))
    return F


ARRUGAS = {"lisa": ["a neatly made bed with a smooth flat bedspread"], "algo": ["a made bed with a few soft wrinkles in the duvet"], "mucho": ["an unmade bed with a crumpled wrinkled duvet"]}


def arrugada(notas):
    """(28 dic) cuánto de arrugada está la cama, de 0,1 (estirada) a 0,85, por cómo se ve entera en las fotos: en once camas, las tres estiradas dan de 0,27 a 0,31 y las demás, de 0,41 a 0,66"""
    v = 0.15 * notas["lisa"] + 0.5 * notas["algo"] + notas["mucho"]; return round(float(np.clip((v - 0.18) / 0.45, 0.10, 0.85)), 2)


def tono_de_la_colcha(o, cams=None, F=None):
    """(26 dic) una colcha de color vivo sin un trozo limpio que fotografiar se quedaba con el color de la nube, que tira a naranja: una carmesí salía bermellón. Se le da el tono con el que se ve de frente en las fotos, con su misma claridad → el color nuevo, o None"""
    d = o.get("cama") or {}; c = np.maximum(np.array(d.get("color_colcha") or (0, 0, 0), float), 4)
    if c.max() - c.min() < 0.35 * c.max(): return None                        # las claras y las grises, en ropa()
    F = telas_vistas(o, cams) if F is None else F; T, lc = [], np.log(c / c.mean())
    for f in F:
        a = np.maximum(np.asarray(f).reshape(-1, 3).astype(float), 4); m = (a.max(1) < 246) & (a.mean(1) > 14); a = a[m]
        if len(a) < 400: continue
        k = np.abs(np.log(a / a.mean(1, keepdims=True)) - lc).max(1) < 0.55
        if k.mean() > 0.45: z = np.median(a[k], 0); T.append(np.log(z / z.mean()))
    if len(T) < 2: return None
    T = np.array(T); n = np.exp(np.median(T, 0))
    if np.abs(T - np.median(T, 0)).max(1).min() > 0.12 or np.median(np.abs(T - np.median(T, 0)).max(1)) > 0.22: return None      # las fotos no se ponen de acuerdo
    P = np.array([0.30, 0.59, 0.11]); n = n * float(c @ P) / float(n @ P); return None if np.abs(np.log(n / c)).max() < 0.06 else [int(v) for v in np.clip(n, 0, 246)]


def ropa(t, o, cams, X, notas=None):
    """(25 dic) una colcha blanca con la luz de la mesilla sale beige, y a media luz, gris. Si en las fotos se diría que es blanca (o crema, o gris clara), se lleva a ese color: ella, su dibujo y sus almohadas. Una de color se queda con el suyo → por cuánto se multiplica cada canal, o None"""
    import luz
    from colores_vistos import lab
    from cortinas import CLARO
    d = o.get("cama") or {}; c = d.get("color_colcha")
    if not c: return None
    lisa = 0.0
    if notas is None:
        import plantas
        F = telas_vistas(o, cams)
        if not F: return None
        lisa = plantas._notas(ve._siglip(), F, COLCHA_LISA)["lisa"]; notas = plantas._notas(ve._siglip(), F, {k: [f"a bed with {k} bedding", f"a {k} duvet cover"] for k in luz.LAB})
    cl = sum(notas.get(k, 0) for k in ("white", "off-white", "light grey")) + 0.7 * notas.get("cream", 0) + 0.4 * notas.get("beige", 0)
    ot = max(v for k, v in notas.items() if k not in ("white", "off-white", "light grey", "cream", "beige")); s_ = cl / max(1e-6, cl + ot)      # frente al color que más se le parece: las palabras de color se reparten la nota entre muchas
    if cl < 0.40 or s_ < 0.70: return None
    notas = {k: v for k, v in notas.items() if k in ("white", "off-white", "light grey", "cream", "beige")}; ab, f = luz.dicho(notas); w = np.array([notas.get(k, 0.0) for k in luz.LAB]) ** 1.5; Ld = float((w * np.array([CLARO.get(k, 60) for k in luz.LAB])).sum() / max(1e-9, w.sum())); m = lab(np.array(c, float)); q = float(np.interp(s_, (0.70, 0.80), (0.4, 0.93))); L = m[0] + q * max(0.0, min(Ld - 5, m[0] + 24) - m[0])
    k = luz.a_rgb(L, m[1] + q * (ab[0] - m[1]), m[2] + q * (ab[1] - m[2])) / np.maximum(np.array(c, float), 4)
    if np.abs(np.log(k)).max() > 1.1: return None
    o["sin_tono"] = True
    if np.abs(np.log(k)).max() < 0.05: return None
    g_ = lambda v: [int(x) for x in np.clip(np.array(v, float) * k, 0, 248)]; d["color_colcha"] = g_(c)
    if d.get("color_almohada"): d["color_almohada"] = g_(d["color_almohada"])
    for a in d.get("almohadas") or []:
        if a.get("color") and not a.get("blanca"): a["color"] = g_(a["color"])
    r = (o.get("texturas") or {}).get("colcha")
    if r and lisa > 0.55: o["texturas"].pop("colcha"); d.pop("uv", None); d.pop("colcha_m", None); r = None      # blanca y lisa: con la foto de la tela salían dibujadas las toallas de los pies, repetidas
    if r and os.path.exists(t.ruta("texturas", r)):
        T = np.asarray(Image.open(t.ruta("texturas", r)).convert("RGB")).astype(np.float32); fin = np.array(d["color_colcha"], np.float32); l = T.mean(2); s = max(4.0, 0.06 * min(l.shape)); from scipy import ndimage
        lb = ndimage.gaussian_filter(l, s); l2 = float(np.median(lb)) * (np.maximum(lb, 1) / max(1.0, float(np.median(lb)))) ** 0.30 * (l / np.maximum(lb, 1)); T2 = T * k.astype(np.float32); g2 = T2.mean(2, keepdims=True)      # el claroscuro de la lámpara, casi fuera; las arrugas y el bordado, se quedan
        li = (l2 / max(1.0, float(np.median(l))))[..., None] * fin; vi = T2 / np.maximum(g2, 1) / (fin / fin.mean()); dib = np.clip((np.abs(np.log(np.maximum(vi, 0.05))).max(2, keepdims=True) - 0.30) / 0.3, 0, 1)      # donde tiene un dibujo de otro color, se respeta
        Image.fromarray(np.clip(li * (1 - dib) + T2 * dib, 0, 250).astype(np.uint8)).save(t.ruta("texturas", r), quality=92)
    t.log(f"  ropa de cama clara ({cl:.2f}): {[int(v) for v in c]} → {d['color_colcha']}"); return k


def relieve(o, X, paso=0.045, minimo=0.65):
    """(31 dic, Pol: «las camas que están deshechas no las calcula bien») la forma de verdad de la ropa de la cama: cuánto sube o baja sobre el colchón en cada palmo, medido en la nube. Lo que ocupan las almohadas (van aparte) y lo que no se vio se rellenan con lo de al lado
    → dict(paso, nx, ny, z: [filas de los pies a la cabecera, en metros]) en el marco de la cama (x a lo ancho, y hacia la cabecera), o None si se vio poco"""
    from scipy import ndimage
    d = o.get("cama") or {}; zc = d.get("alto_colchon")
    if not zc: return None
    q0, p, a, L, A = ejes(o); D = X[:, :2] - q0; y, x = -(D @ p), D @ a; m = (np.abs(x) < A) & (np.abs(y) < L) & (X[:, 2] > zc - 0.12) & (X[:, 2] < zc + 0.45); nx, ny = max(4, int(round(2 * A / paso))), max(4, int(round(2 * L / paso)))
    i, j = np.clip(((x[m] + A) / (2 * A) * nx).astype(int), 0, nx - 1), np.clip(((y[m] + L) / (2 * L) * ny).astype(int), 0, ny - 1); k = j * nx + i; o_ = np.argsort(k, kind="stable"); k, z = k[o_], X[m, 2][o_] - zc; Z = np.full(nx * ny, np.nan)
    for t_ in np.split(np.arange(len(k)), np.flatnonzero(np.diff(k)) + 1):
        if len(t_) >= 3: Z[k[t_[0]]] = np.percentile(z[t_], 60)
    Z = Z.reshape(ny, nx); xs, ys = (np.arange(nx) + 0.5) / nx * 2 * A - A, (np.arange(ny) + 0.5) / ny * 2 * L - L; GX, GY = np.meshgrid(xs, ys); vale = (A - np.abs(GX) > 0.07) & (L - np.abs(GY) > 0.07)
    for w in d.get("almohadas") or []: vale &= ~((np.abs(GX - w["v"]) < w["w"] / 2 + 0.06) & (np.abs(GY + w["u"] * L) < 0.30))
    if vale.sum() < 20 or np.isfinite(Z[vale]).mean() < minimo: return None
    V = np.where(vale, Z, np.nan); med = ndimage.generic_filter(V, lambda q: np.nanmedian(q) if np.isfinite(q).any() else np.nan, size=3, mode="nearest"); V = np.where(np.abs(V - med) > 0.07, med, V); ok = np.isfinite(V)      # un palmo suelto que salta es ruido o una cosa encima
    hay = ndimage.binary_dilation(ok, iterations=1)
    if d.get("almohadas"): cab = GY > L - 0.62; V = np.where(cab & (V > 0.07), np.nan, V); ok = np.isfinite(V)      # junto al cabecero, lo que sube son las almohadas, que ya se dibujan
    if not ok.any(): return None
    I = ndimage.distance_transform_edt(~ok, return_distances=False, return_indices=True); V = ndimage.gaussian_filter(V[tuple(I)], 0.6, mode="nearest")
    return dict(paso=paso, nx=nx, ny=ny, hay=["".join("1" if v else "0" for v in f) for f in hay], z=[[round(float(v), 3) for v in f] for f in np.clip(V, -0.06, 0.32)])


def a_su_luz(im, color, blanca):
    """la foto de la cama con la luz quitada: lo claro de la tela llega a su color sin quemarse, las sombras se aflojan y, si es blanca, no se tiñen de la bombilla. Lo que es de otro color (una manta) se queda con el suyo"""
    im = np.maximum(np.asarray(im, np.float32), 4); l = im.mean(2); b = im[int(0.3 * len(im)):].reshape(-1, 3); lb = b.mean(1); q = b[(lb >= np.percentile(lb, 55)) & (lb <= np.percentile(lb, 92))]; m = np.median(q, 0); c = np.array(color if color is not None else m, float); lm = float(m.mean())
    f = np.log(im / l[..., None]) - np.log(m / lm); lu = float(np.clip(c.mean() / lm, 0.7, 1.9)); tono = np.log(c / c.mean()) if blanca else np.log(m / lm) + np.clip(np.log(c / c.mean()) - np.log(m / lm), -0.12, 0.12)
    cal = (f[..., 0] > -0.02) & (f[..., 2] < 0.02); w = np.clip((np.where(cal, 0.95, 0.40) - np.abs(f).max(2)) / np.where(cal, 0.30, 0.20), 0, 1)[..., None] * (1.0 if blanca else 0.0);      # la sombra de una tela blanca con una bombilla se va al amarillo
    r_ = l / lm; L = lm * lu * r_ ** (0.68 + 0.32 * np.clip((0.52 - r_) / 0.15, 0, 1)); L = np.where(L > 205, 205 + 45 * (1 - np.exp(-(L - 205) / 45)), L)      # el hombro: nada llega a blanco de golpe
    return np.clip(L[..., None] * np.exp(tono + f * (1 - w)), 0, 250).astype(np.uint8)


def _alturas(r, W, H, base):
    """el relieve, punto a punto de la foto (arriba, la cabecera), sobre la altura del plano"""
    from scipy import ndimage
    Z = np.array(r["z"], float)[::-1]; y, x = np.meshgrid((np.arange(H) + 0.5) / H * Z.shape[0] - 0.5, (np.arange(W) + 0.5) / W * Z.shape[1] - 0.5, indexing="ij"); return ndimage.map_coordinates(Z, [y, x], order=1, mode="nearest") - base


def _sin_lo_de_fuera(im, r, R):
    """donde la nube no tiene cama (la caja se pasa por los pies o por un lado) la foto enseña el suelo o el armario de detrás: se rellena con la tela de al lado"""
    from scipy import ndimage
    G = np.array([[c == "1" for c in f] for f in r["hay"]])[::-1]; h, w = im.shape[:2]; y = np.clip(((R[0] + (np.arange(h) + 0.5) / h * (R[1] - R[0])) * G.shape[0]).astype(int), 0, G.shape[0] - 1); x = np.clip(((R[2] + (np.arange(w) + 0.5) / w * (R[3] - R[2])) * G.shape[1]).astype(int), 0, G.shape[1] - 1); M = G[y][:, x]
    borde = max(2, int(0.10 / r["paso"])); Q = np.zeros_like(G); Q[borde:-borde, borde:-borde] = True; M = M | False
    if M.all() or M.mean() < 0.5: return im
    I = ndimage.distance_transform_edt(~M, return_distances=False, return_indices=True); F = im[tuple(I)]; F = np.stack([ndimage.gaussian_filter(F[..., k], 6) for k in range(3)], -1); return np.where(M[..., None], im, F)


def estampado(im, px):
    """¿la tela lleva dibujo? Un dibujo tiene dos tonos y pocos entre medias; unas arrugas, muchos. En 21 camas: las dos con dibujo (rayas y zigzag) dan 1,98 y 2,21 de curtosis; las demás, 2,6 o más"""
    from scipy import ndimage
    l = np.log(np.maximum(np.asarray(im, np.float32).mean(2), 8)); a = ndimage.gaussian_filter(l, 0.004 * px) - ndimage.gaussian_filter(l, 0.050 * px); k = max(6, int(0.12 * px)); h, w = a.shape[0] // k * k, a.shape[1] // k * k; B = a[:h, :w].reshape(h // k, k, w // k, k).transpose(0, 2, 1, 3).reshape(-1, k * k); s = B.std(1)
    if len(s) < 6 or np.median(s) < 0.03: return False
    q = B[s >= np.median(s)]; q = q - q.mean(1, keepdims=True); return float(np.median((q ** 4).mean(1) / (q ** 2).mean(1) ** 2)) < 2.45


def pliegues(im, px, alto=0.009):
    """la altura de cada arruga (metros), sacada de la propia foto: lo que está más oscuro que lo de su alrededor es el valle entre dos pliegues. El borde de una manta de otro color no es una arruga (se le pone tope), ni un dibujo por toda la tela"""
    from scipy import ndimage
    l = np.log(np.maximum(np.asarray(im, np.float32).mean(2), 8)); a = ndimage.gaussian_filter(l, 0.008 * px) - ndimage.gaussian_filter(l, 0.050 * px); return alto * (0.12 if estampado(im, px) else 1.0) * np.tanh(a / 0.16)


def foto_entera(t, o, cams, objs, px=220, minimo=0.58):
    """(31 dic) la cama vista desde arriba, enderezada y a su altura: el edredón revuelto, la manta de los pies, su dibujo. Se pone entera sobre la forma medida, en vez de un trozo de tela repetido. En 14 camas, 13 se ven lo bastante (siete décimas partes o más) → la parte vista, o None"""
    import asiento_foto
    d = o.get("cama") or {}; r = d.get("relieve")
    if not r: return None
    q0, p, a, L, A = ejes(o); z = d["alto_colchon"] + float(np.median(r["z"])); tapan = g.estorban([q for q in objs if q is not o and q["tipo"] in ("mesa", "mesita", "mueble_bajo", "armario", "silla", "estanteria")])
    im, cob = g.textura_nitida(cams, np.array([*(q0 - a * A + p * L), z]), np.array([*a, 0.0]), np.array([*(-p), 0.0]), 2 * A, 2 * L, normal=np.array([0, 0, 1.0]), px_m=px, max_cams=8, tapan=tapan, cubrir=True, sube=_alturas(r, max(8, int(2 * A * px)), max(8, int(2 * L * px)), z - d["alto_colchon"]))
    for c in cams: c.libre()
    if cob < minimo: t.log(f"colcha: de la cama solo se ve el {cob:.0%}; la foto entera no vale"); return None
    im = np.ascontiguousarray(im); H, W = im.shape[:2]; y0, y1, x0, x1 = asiento_foto.solo_tela(im, 0.86); y0, y1, x0, x1 = max(y0, int(0.02 * H)), min(y1, H - int(0.05 * px)), max(x0, int(0.07 * px)), min(x1, W - int(0.07 * px)); im = im[y0:y1, x0:x1].astype(np.float32)
    im = _sin_lo_de_fuera(im, r, (y0 / H, y1 / H, x0 / W, x1 / W)); bl = bool(o.get("sin_tono")); q = a_su_luz(im, d.get("color_colcha"), bl); im = a_su_luz(im, d.get("color_colcha"), False) if bl and estampado(q, px) else q; P = pliegues(im, px); u_ = np.clip(np.minimum(np.arange(P.shape[1]) + 1, np.arange(P.shape[1], 0, -1)) / (0.08 * px), 0, 1); P = P * u_[None]      # (con la luz ya quitada: antes, un pliegue fuerte parece un dibujo)
    n = f"obj{o['id']}_cama.jpg"; Image.fromarray(im).save(t.ruta("texturas", n), quality=93); o.setdefault("texturas", {})["colcha"] = n; d.pop("colcha_m", None)
    d["uv"] = [round(x0 / W, 3), round(x1 / W, 3), round(1 - y1 / H, 3), round(1 - y0 / H, 3)]; np.savez_compressed(t.ruta("texturas", f"obj{o['id']}_pliegues.npz"), g=P.astype(np.float16)); d["pliegues"] = f"obj{o['id']}_pliegues.npz"; d["foto_entera"] = round(float(cob), 2); return cob
