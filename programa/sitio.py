"""(29 dic) ¿Está cada cosa donde la vio la cámara? De cada foto se sabe a qué distancia estaba lo que se veía en cada punto. Si una línea de vista llega hasta la pared del fondo, por el camino no puede haber nada: un armario, una cortina cerrada
o una mesa dibujados ahí están mal puestos o no existen. Es una regla de medir que no depende de reconocer nada."""
import math
import numpy as np


def rayos(cams, n=60, nx=44, ny=33):
    """→ (desde dónde, hasta dónde, qué foto): una rejilla de líneas de vista de n fotos, en metros"""
    C, P, N = [], [], []
    for i in np.unique(np.linspace(0, len(cams) - 1, min(n, len(cams))).astype(int)):
        c = cams[i]; z = c.profundidad(); c._prof = None
        if z is None: continue
        a, b = (q.ravel() for q in np.meshgrid(np.linspace(0.03, 0.97, nx), np.linspace(0.03, 0.97, ny))); d = z[(b * z.shape[0]).astype(int), (a * z.shape[1]).astype(int)]; k = d > 0; a, b, d = a[k], b[k], d[k]
        X = np.stack([(a * c.w - c.cx) / c.fx * d, (b * c.h - c.cy) / c.fy * d, d], 1); X = np.linalg.solve(c.R, (X - c.t).T).T; C.append(np.repeat(c.C[None], len(X), 0)); P.append(X); N.append(np.full(len(X), i))
    return (np.concatenate(C), np.concatenate(P), np.concatenate(N)) if C else (np.zeros((0, 3)), np.zeros((0, 3)), np.zeros(0, int))


def en_caja(R, b, crece=0.0):
    """en el marco de la caja (x a lo ancho, y a lo hondo, z desde abajo) → (desde, hasta, por dónde entra y por dónde sale cada línea, de 0 a 1 y más allá si no llega, cuáles la cruzan)"""
    C, P, _ = R; cs, sn = math.cos(b["yaw"]), math.sin(b["yaw"]); M = np.array([[cs, sn, 0], [-sn, cs, 0], [0, 0, 1.0]]); o = np.array([b["cx"], b["cy"], (b["z0"] + b["z1"]) / 2]); h = np.array([b["sx"] / 2, b["sy"] / 2, (b["z1"] - b["z0"]) / 2]) + crece; h = np.maximum(h, 0.01)
    c, p = (C - o) @ M.T, (P - o) @ M.T; d = p - c; d = np.where(np.abs(d) < 1e-9, 1e-9, d); a, z = (-h - c) / d, (h - c) / d; t0, t1 = np.minimum(a, z).max(1), np.maximum(a, z).min(1); return c, p, t0, t1, (t1 > t0) & (t1 > 0)


def cruzan(R, b, dentro=0.0):
    """→ (qué parte de las líneas que llegan hasta la caja la atraviesan de lado a lado, cuántas llegan, desde cuántas fotos la atraviesan). dentro: cuánto se encoge la caja, para no contar las que rozan el canto"""
    c, p, t0, t1, k = en_caja(R, b, -dentro); L = np.linalg.norm(p - c, axis=1); fuera = np.abs(c / np.maximum(0.02, np.array([b["sx"] / 2, b["sy"] / 2, (b["z1"] - b["z0"]) / 2]) + 0.10)).max(1) > 1; ll = k & fuera & (t0 > 0) & (L * (1 - t0) > -0.12); x = ll & (L * (1 - t1) > np.maximum(0.15, 0.06 * L)); return (float(x.sum() / max(1, ll.sum())), int(ll.sum()), len(np.unique(R[2][x])))


def tela(R, b, paso=0.08):
    """una cortina: en cada columna, qué parte de las líneas la atraviesan → (centros a lo ancho, parte, cuántas)"""
    c, p, t0, t1, k = en_caja(R, dict(b, sy=0.02)); L = np.linalg.norm(p - c, axis=1); t = np.where(np.abs(p[:, 1] - c[:, 1]) > 1e-6, -c[:, 1] / (p[:, 1] - c[:, 1]), 9); q = c + (p - c) * t[:, None]; m = (np.abs(q[:, 0]) < b["sx"] / 2) & (np.abs(q[:, 2]) < (b["z1"] - b["z0"]) / 2 - 0.10) & (t > 0) & (L * (1 - t) > -0.15) & (np.abs(c[:, 1]) > 0.15)
    x = m & (np.abs(p[:, 1]) > 0.32)            # bastante más allá: una cortina de verdad puesta un palmo corrida no es un hueco
    n = max(1, int(round(b["sx"] / paso))); i = np.clip(((q[:, 0] / b["sx"] + 0.5) * n).astype(int), 0, n - 1); to, si = np.bincount(i[m], minlength=n), np.bincount(i[x], minlength=n); return (np.arange(n) + 0.5) / n * b["sx"] - b["sx"] / 2, si / np.maximum(1, to), to


MACIZOS = ("armario", "estanteria", "mueble_bajo", "electrodomestico", "sofa", "cama", "radiador", "tele")


def partir_cortina(x, q, n, an, paso=None, hueco=0.24, minimo=0.14):
    """→ [(centro, ancho)] de cada hoja de tela que hay de verdad, o None si no hay nada que partir. Lo que no se vio, como lo de al lado"""
    p = an / len(x); v = np.asarray(n) >= 12
    if v.mean() < 0.5: return None
    f = np.interp(np.arange(len(x)), np.flatnonzero(v), np.asarray(q)[v]); a = f > 0.45; T = []
    def corridas(b): k = np.flatnonzero(np.diff(np.r_[0, b.astype(int), 0])); return list(zip(k[::2], k[1::2]))
    for i, j in corridas(a):
        if (j - i) * p < hueco or np.mean(f[i:j]) < 0.55: a[i:j] = False      # un hueco de verdad es ancho y se pasa casi siempre
    if not a.any(): return None
    for i, j in corridas(~a):
        if (j - i) * p >= minimo: T.append((float((i + j) / 2 * p - an / 2), float((j - i) * p)))
    return T


def cortinas(t, objs, R):
    """una cortina recogida a los lados salía cerrada, tapando la ventana (o la tarima de delante): donde la vista pasa, no hay tela → la lista nueva"""
    S, nid = [], max([o.get("id", -1) for o in objs] + [-1]) + 1
    for o in objs:
        b = o["caja"]; T = None
        if o["tipo"] == "cortina" and b["sx"] >= 0.45 and b["sx"] >= b["sy"]: x, q, n = tela(R, b); T = partir_cortina(x, q, n, b["sx"])
        if T is None: S.append(o); continue
        if not T:                                                             # no queda ninguna hoja: mejor no inventar; se deja como estaba
            S.append(o); continue
        for k, (u, w) in enumerate(T):
            z = dict(o, caja=dict(b, cx=b["cx"] + u * math.cos(b["yaw"]), cy=b["cy"] + u * math.sin(b["yaw"]), sx=w), partida=True)
            if k: z["id"] = nid; nid += 1
            S.append(z)
        t.log(f"{o.get('nombre', 'cortina')} de {b['sx']:.2f} m: la vista pasa por en medio, no estaba cerrada → " + " y ".join(f"{w:.2f} m" for _, w in T))
    return S


def a_su_sitio(t, objs, R, espejos=None, minimo=0.80):
    """muebles macizos que la vista cruza de lado a lado desde varias fotos: o están más atrás o no están. Si todas esas líneas topan en un mismo plano, ahí está su frente y se llevan allí; si no, se dejan (borrarlos sería adivinar: un armario colgado
    que sí estaba salía 59 cm por delante de su sitio). Uno de puertas de espejo está donde está: lo que se mide es lo que se refleja"""
    for o in objs:
        if o["tipo"] not in MACIZOS or o.get("_hojas_espejo") or "espejo" in str(o.get("paneles")): continue
        b = o["caja"]
        if espejos and any(abs((b["cx"], b["cy"])[e["eje"]] - e["d"]) < 0.9 for e in espejos): continue
        r, n, k = cruzan(R, b, min(0.06, 0.2 * min(b["sx"], b["sy"])))
        if n < 200 or k < 5 or r < minimo: continue
        c, p, t0, t1, q = en_caja(R, b); L = np.linalg.norm(p - c, axis=1); q &= (t0 > 0) & (L * (1 - t1) > 0.10) & (np.abs(p[:, 2]) < (b["z1"] - b["z0"]) / 2 + 0.10); fr = str(o.get("frente") or "y0"); e = 0 if fr[0] == "x" else 1; sg = -1 if fr[1] == "0" else 1; h = (b["sx"], b["sy"])[e] / 2; v = p[q, e] * sg      # hacia fuera del frente, positivo; se busca detrás
        v = v[(v < h - 0.12) & (v > h - 1.2)]
        if len(v) < 120: continue
        hi, bo = np.histogram(v, bins=np.arange(h - 1.25, h, 0.04)); j = int(np.argmax(np.convolve(hi, np.ones(3), "same"))); m = np.abs(v - (bo[j] + 0.02)) < 0.07
        if m.sum() < 0.5 * q.sum(): t.log(f"{o.get('nombre', o['tipo'])}: la vista lo atraviesa en el {r:.0%} de {n} líneas, pero no se ve dónde está su frente: se queda"); continue
        d = float(np.median(v[m]) - h) * sg; cs, sn = math.cos(b["yaw"]), math.sin(b["yaw"]); b["cx"] += d * (cs if e == 0 else -sn); b["cy"] += d * (sn if e == 0 else cs); o["movido"] = True; t.log(f"{o.get('nombre', o['tipo'])}: la vista lo atravesaba en el {r:.0%} de {n} líneas, desde {k} fotos; su frente está {abs(d):.2f} m más atrás: a su sitio")
    return objs
