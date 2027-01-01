"""(25 dic) El cabecero de la cama, como es. Se decidía por los puntos de la nube, y uno tapizado de un metro pegado a la pared no se veía (parecía la pared); los que salían eran siempre una tabla lisa.
Aquí se mira el plano de la cabecera enderezado, cosido de las fotos: si hay cabecero, hasta dónde llega por cada columna (recto, en arco, con hombros), de qué es y si lleva canales, botones, barrotes o rejilla."""
import math, os
import numpy as np
from PIL import Image
import camas
import geometria as g
import verificador as ve
from comun import CFG

TIPO = {"canales": ["a bed headboard upholstered with vertical channels", "a channel tufted velvet headboard behind pillows"], "capitone": ["a bed with a button tufted upholstered headboard", "a diamond tufted headboard with buttons"],
        "liso": ["a bed with a plain padded fabric headboard", "a smooth upholstered headboard behind pillows"], "madera": ["a bed with a solid wooden headboard", "a painted wooden panel headboard"], "barrotes": ["a bed with a headboard made of vertical wooden slats", "a spindle headboard"],
        "rejilla": ["a bed with a lattice headboard", "a white grid headboard"], "metal": ["a bed with a metal bar headboard", "a wrought iron headboard"], "estante": ["a headboard with built-in shelves", "a storage headboard with books on it"],
        "nada": ["pillows against a plain painted wall", "a bed without a headboard", "a bed pushed against a window", "cushions leaning on a wall", "a curtain behind a bed"]}
ALTO = 1.30                                                                   # cuánto se mira por encima del colchón


def marco(o, dentro=0.04):
    """el plano de la cabecera, visto desde los pies: esquina de abajo a la izquierda, eje a lo ancho, normal hacia los pies, ancho y alto que se miran"""
    c0, p, q, L, A = camas.ejes(o); n = np.array([p[0], p[1], 0.0]); up = np.array([0, 0, 1.0]); eu = np.cross(up, n); zc = o["cama"].get("alto_colchon", 0.5); W = 2 * A + 0.60
    return np.array([*(c0 - p * (L - dentro)), zc - 0.10]) - eu * W / 2, eu, n, W, ALTO + 0.10, zc


def recortes(cams, o, n=5):
    """las fotos donde se ve la cabecera, recortadas y derechas"""
    c, eu, no, W, H, zc = marco(o); up = np.array([0, 0, 1.0]); Q = np.array([c + eu * u * W + up * v * H for u in np.linspace(0.12, 0.88, 7) for v in np.linspace(0.05, 0.75, 5)]); V = []
    for i, k in enumerate(cams):
        d = (k.C - Q.mean(0)); a = float(d @ no); r = float(np.linalg.norm(d))
        if a < 0.35 or a / r < 0.30 or r > 5: continue
        u, v, z = k.proyectar(Q); m = (z > 0.2) & (u > 2) & (v > 2) & (u < k.w - 2) & (v < k.h - 2)
        if m.mean() < 0.62: continue
        V.append((float(m.mean()) * (a / r) * min(1.0, 2.0 / r), i, (float(max(0, u[m].min())), float(max(0, v[m].min())), float(min(k.w, u[m].max())), float(min(k.h, v[m].max())))))
    out = []
    for s, i, b in sorted(V, reverse=True)[:24]:
        ok = g.visibles(cams[i], Q, margen=0.30, tol=0.2)[0].mean(); cams[i].libre()
        if ok < 0.3 or any(abs(i - j) < max(3, len(cams) // 45) for _, j, _ in out): continue
        out.append((s * ok, i, b))
        if len(out) == n: break
    F = []
    for s, i, b in out:
        k = cams[i]; im = np.asarray(Image.open(os.path.join(k.dir_fotos, k.nombre)).convert("RGB")); F.append(Image.fromarray(np.rot90(im[int(b[1]):int(b[3]), int(b[0]):int(b[2])], ve.giro(k)).copy()))
    return F


def de_que(cams, o, F=None):
    import plantas
    F = recortes(cams, o) if F is None else F
    return (plantas._notas(ve._siglip(), F, TIPO), F) if F else ({}, F)


def repeticion(M, px, minimo=0.035, maximo=0.34):
    """M: rayas de arriba abajo (gris, ya enderezado) → (cada cuánto se repiten en metros, cuánto se nota 0-1). Las costuras de los canales y los barrotes son rayas finas a la misma distancia"""
    from scipy import ndimage
    p = M.astype(np.float32); p = p - ndimage.uniform_filter1d(p, max(3, int(0.06 * px)), axis=1); s = np.median(p, 0); s = s - ndimage.uniform_filter1d(s, max(3, int(0.20 * px))); s = np.abs(s) if np.percentile(s, 98) < -1.6 * np.percentile(s, 2) or True else s; s = s - s.mean()
    n = len(s); a = np.correlate(s, s, "full")[n - 1:]; a = a / max(1e-6, a[0]) * n / np.maximum(1, n - np.arange(n)); lo, hi = int(minimo * px), min(int(maximo * px), n // 2)
    if hi - lo < 4: return 0.0, 0.0
    k = [i for i in range(max(lo, 2), hi) if a[i] >= a[i - 1] and a[i] >= a[i + 1]]
    if not k: return 0.0, 0.0
    m = max(a[i] for i in k)
    if m <= 0: return 0.0, 0.0                                                # (1 ene) nada se repite: se quedaba sin elegir y la cama, sin su cabecero
    i = next(i for i in k if a[i] > 0.8 * m); j = max(1, int(0.15 * i))
    for v in (4, 3, 2):                                                       # el paso, afinado con las repeticiones de más lejos
        if v * i + v * j < n * 0.8: t_ = np.arange(v * i - j, v * i + j + 1); i = float(t_[int(np.argmax(a[t_]))]) / v; break
    return float(i / px), float(np.clip(m, 0, 1))


def contorno(M, px, u0, u1):
    """el borde de arriba de la silueta, columna a columna: [(u en metros, alto en metros)] suavizado; una almohada que tapa un trozo no lo baja"""
    from scipy import ndimage
    H, W = M.shape; x0, x1 = int(u0 * px), int(u1 * px); h = np.array([H - np.argmax(M[:, x]) if M[:, x].any() else np.nan for x in range(max(0, x0), min(W, x1))], float); ok = np.isfinite(h)
    if ok.mean() < 0.5: return None
    h = np.interp(np.arange(len(h)), np.flatnonzero(ok), h[ok]); h = ndimage.median_filter(h, max(3, int(0.05 * px)) | 1); k = np.linspace(0, len(h) - 1, 25).astype(int); return [(float((x0 + i) / px), float(h[i] / px)) for i in k]


def borde_de_fabrica(per, recto=0.05):
    """(29 dic) un cabecero es recto o hace un arco igual por los dos lados; lo demás del contorno (los libros y la lámpara de detrás) son ondas que no existen: salía con el canto como una sierra → el contorno limpio, o None si es recto"""
    P = np.array(per, float); x = P[:, 0]; m = (x[0] + x[-1]) / 2; u = (x - m) / max(1e-6, (x[-1] - x[0]) / 2); A = np.c_[np.ones(len(u)), u ** 2, u ** 6]; w = np.ones(len(u))
    for _ in range(12): c = np.linalg.lstsq(A * w[:, None], P[:, 1] * w, rcond=None)[0]; w = 1 / np.sqrt(np.maximum(0.01, np.abs(A @ c - P[:, 1])))
    z = A @ c
    if np.ptp(z) < recto: return None
    return [(float(a), float(b)) for a, b in zip(x, z)]


def mirar(t, o, cams, detectar, X=None):
    """→ dict(tipo, u, an, alto (sobre el suelo), perfil, paso, color, voto) o None si no tiene (o no se ve)"""
    import plantas, siluetas
    from scipy import ndimage
    n, F = de_que(cams, o)
    if not n: return None
    px = 300; c, eu, no, W, H, zc = marco(o, 0.0); im, cob = g.textura_nitida(cams, c, eu, np.array([0, 0, 1.0]), W, H, no, px_m=px, margen=0.11); vis = g.ULTIMA_MASCARA; A2 = W - 0.60; D = []
    if cob < 0.35: return None
    for e, s, u0, u1, v0, v1 in detectar(Image.fromarray(im), ("headboard.", "pillow. headboard. window.")):
        if "head" not in e or (u1 - u0) * W < 0.50 * A2 or (u1 - u0) * W > A2 + 0.55 and v1 > 0.9 or v0 > 0.30 or not 0.18 < v1 * H < 1.32 or v1 > 0.97 or u0 < 0.01 and u1 > 0.99: continue
        D.append((s, u0, u1, v0, v1))
    q = max(D, default=None); no_ = n.get("nada", 0.0); voto = (q[0] if q else 0.0) + 0.5 * (1 - no_); t.log(f"  cabecero en las fotos: {', '.join(f'{k} {x:.2f}' for k, x in sorted(n.items(), key=lambda z: -z[1])[:3])}; señalado {q[0] if q else 0:.2f} → {voto:.2f}")
    if q is None: return dict(voto=voto, hay=False) if voto < 0.20 else None
    if voto < 0.47: return dict(voto=voto, hay=False) if voto < 0.40 else None
    _, u0, u1, v0, v1 = q; h, w = im.shape[:2]; caja = (u0 * w, (1 - v1) * h, u1 * w, h - 1); M = siluetas.mascaras([im], [caja], lado=640, por=1)[0]; M = ndimage.binary_opening(M.astype(bool), np.ones((5, 5))); y = np.arange(h)[:, None]; M &= (y > caja[1] - 0.05 * px); per = contorno(M, px, u0 * W + 0.01, u1 * W - 0.01)
    al = v1 * H; tipo = max((k for k in n if k != "nada"), key=n.get)
    if per:
        a = np.array([z for _, z in per])
        if np.median(np.sort(a)[-8:]) < 0.75 * al: per = None                 # la silueta cogió otra cosa (las almohadas)
        elif a[3:-3].max() - a[3:-3].min() < 0.035 and abs(a[:3].mean() - a[-3:].mean()) < 0.05: al = float(np.median(a)); per = None if min(a[:2].min(), a[-2:].min()) > al - 0.05 else per      # recto
    # el trozo que se ve entero, por encima de las almohadas
    tapa = max([v1_ for e, s, _, _, _, v1_ in detectar(Image.fromarray(im), ("pillow. cushion.",)) if s > 0.3 and v1_ < v1 - 0.02] + [0.10 / H]); ya, yb = int((1 - v1) * h) + int(0.03 * px), int((1 - min(tapa, v1 - 0.35 * v1)) * h); xa, xb = int(u0 * w) + int(0.02 * px), int(u1 * w) - int(0.02 * px); z = im[ya:max(ya + 8, yb), xa:xb]; mz = (M & vis)[ya:max(ya + 8, yb), xa:xb] if vis is not None and vis.shape == M.shape else M[ya:max(ya + 8, yb), xa:xb]
    if mz.mean() < 0.25: mz = np.ones(z.shape[:2], bool)
    col = z[mz].astype(float); l = col.mean(1); col = np.median(col[(l > np.percentile(l, 30)) & (l < np.percentile(l, 92))], 0) if len(col) > 50 else np.median(z.reshape(-1, 3), 0); g_ = z.mean(-1); paso, se = repeticion(g_, px) if z.shape[1] > 60 else (0.0, 0.0)
    pasov, sev = repeticion(g_.T, px, 0.03, 0.20) if z.shape[0] > 60 else (0.0, 0.0)
    r = dict(hay=True, voto=round(voto, 2), tipo=tipo, seguro=round(float(n[tipo] / max(1e-6, 1 - no_)), 2), x=round(((u0 + u1) / 2 - 0.5) * W, 3), an=round((u1 - u0) * W, 3), alto=round(al + zc - 0.10, 3), color=[int(v) for v in col])
    from etapa_detalle import es_de_madera
    fijo = r["seguro"] > 0.60
    if tipo in ("madera", "barrotes", "metal", "rejilla", "liso") and se > 0.45 and sev > 0.50 and 0.05 < paso < 0.22 and 0.06 < pasov < 0.24 and not (fijo and tipo != "rejilla"): r["tipo"] = "rejilla"      # rayas en los dos sentidos
    elif tipo in ("liso", "madera") and not fijo: r["tipo"] = "madera" if es_de_madera(r["color"]) else "liso" if n.get("liso", 0) + n.get("canales", 0) + n.get("capitone", 0) > n.get("madera", 0) else "madera"
    elif tipo == "canales" and se < 0.25: r["tipo"] = "liso"                  # sin costuras a la misma distancia no son canales
    elif tipo == "estante":                                                   # (31 dic, Pol: «es totalmente cuadrado») el que hace de estante es un mueble recto con su tapa; los libros y las lámparas de encima le hacían ondas
        r["tipo"] = "madera"; r["estante"] = True
        if per: al_ = float(np.median([z for _, z in per])); r["alto"] = round(al_ + zc - 0.10, 3); per = None
    if per and CFG.get("cabecero_sin_ondas", True):
        al_ = float(np.median([z for _, z in per])); per = borde_de_fabrica(per); r["alto"] = round((al_ if per is None else max(z for _, z in per)) + zc - 0.10, 3)
    if per: r["perfil"] = [(round(x - W / 2, 3), round(v + zc - 0.10, 3)) for x, v in per]
    if se > 0.25 and paso: r["paso"] = round(paso, 4); r["se"] = round(se, 2)
    if sev > 0.25 and pasov: r["pasov"] = round(pasov, 4); r["sev"] = round(sev, 2)
    mirar.im, mirar.M = im, M; return r


def poner(t, o, cams, detectar):
    d = o["cama"]; r = mirar(t, o, cams, detectar)
    if r is None: return
    if not r["hay"]:
        if d.get("con_cabecero") and d.get("clase") not in ("metal", "madera", "barrotes"): d["con_cabecero"] = False; t.log("  cabecero: en las fotos no está, fuera")
        return
    d["con_cabecero"] = True; d["alto_cabecero"] = r["alto"]; d["color_cabecero"] = r["color"]; de_tela = r["tipo"] in ("canales", "capitone", "liso")
    if d.get("clase") in ("metal", "madera", "barrotes") and not (de_tela and r["seguro"] > 0.60): pass      # la de madera o de forja ya se dibuja con todo su armazón: aquí solo se le da el alto
    else:
        d["cabecero"] = {k: v for k, v in r.items() if k not in ("hay", "voto")}
        if de_tela and d.get("clase") in (None, "metal", "madera", "barrotes", "divan"): d["clase"] = "tapizada"
    t.log(f"  cabecero {r['tipo']} ({r['seguro']:.2f}): {r['an']:.2f} m de ancho, hasta {r['alto']:.2f} m del suelo, color {r['color']}" + (f", cada {100 * r['paso']:.1f} cm ({r['se']:.2f})" if r.get("paso") else "") + (f", de arriba abajo cada {100 * r['pasov']:.1f} ({r['sev']:.2f})" if r.get("pasov") else "") + (", con curva" if r.get("perfil") else ""))
