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


def puertas_atravesadas(t, objs, R):
    """(31 dic) una puerta abierta en medio de la habitación a través de la que se ve la ventana del fondo: las primeras fotos del vídeo estaban mal colocadas y la puerta con ellas (44796291). La atraviesan el 77 % de las miradas; a las quince de verdad de otras tantas casas, el 24 % como mucho → cuántas se quitan"""
    n = 0
    for o in [o for o in objs if o["tipo"] == "puerta" and not o.get("de_paso")]:
        r, m, k = cruzan(R, o["caja"], 0.0)
        if r > 0.5 and m >= 200 and k >= 6: objs[:] = [q for q in objs if q is not o]; n += 1; t.log(f"{o.get('nombre')}: la vista la atraviesa ({r:.0%} de {m} líneas, {k} fotos): no está ahí, fuera")
    return n


def desde_detras(t, objs, cams):
    """(31 dic) una cortina de tres metros en medio de un dormitorio (43828463): catorce fotos estaban hechas desde detrás, y media habitación se veía a través de la tela. Nadie graba metido entre la cortina y la pared
    → cuántas se quitan. De 60 casas, solo esa; la siguiente, una de 21 cm con cinco fotos"""
    C = np.array([c.C for c in cams]); me = np.median(C[:, :2], 0); n = 0
    for o in [o for o in objs if o["tipo"] == "cortina"]:
        b = o["caja"]; e = np.array([math.cos(b["yaw"]), math.sin(b["yaw"])]); f = np.array([-e[1], e[0]]); L = b["sx"]
        if b["sy"] > b["sx"]: e, f, L = f, e, b["sy"]
        q = C[:, :2] - [b["cx"], b["cy"]]; v = (q @ f) * np.sign((me - [b["cx"], b["cy"]]) @ f); k = (np.abs(q @ e) < L / 2) & (C[:, 2] > b["z0"]) & (C[:, 2] < b["z1"]) & (v < -0.04) & (v > -1.2)
        if k.sum() >= 8 and L > 0.5: objs[:] = [x for x in objs if x is not o]; n += 1; t.log(f"{o.get('nombre')}: {int(k.sum())} fotos están hechas desde detrás ({L:.2f} m de ancho): no está ahí, fuera")
    return n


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


def huecos(R, a, b, H, paso=0.10, hondo=0.35):
    """por dónde pasa la vista una pared (de a hasta b): trozos donde casi todas las líneas siguen bastante más allá → [dict(u0, u1, z0, z1, lleno, fotos, detras)]"""
    from scipy import ndimage
    C, P, N = R; a = np.asarray(a, float); d = np.asarray(b, float) - a; L = float(np.hypot(*d)); d = d / max(L, 1e-6); n = np.array([-d[1], d[0]]); c, p = (C[:, :2] - a) @ n, (P[:, :2] - a) @ n; k = np.abs(c - p) > 1e-6; t = np.where(k, c / np.where(k, c - p, 1.0), -1.0); q = C + (P - C) * t[:, None]; u, z = (q[:, :2] - a) @ d, q[:, 2]; ln = np.linalg.norm(P - C, axis=1)
    ll = (t > 0) & (np.abs(c) > 0.10) & (ln * (1 - t) > -0.12) & (u > 0) & (u < L) & (z > 0) & (z < H); x = ll & (t < 1) & (np.abs(p) > hondo); nu, nz = int(np.ceil(L / paso)), int(np.ceil(H / paso)); i, j = (np.minimum((v / paso).astype(int), m - 1) for v, m in ((np.clip(z, 0, H), nz), (np.clip(u, 0, L), nu))); G = np.zeros((2, nz, nu)); np.add.at(G[0], (i[ll], j[ll]), 1); np.add.at(G[1], (i[x], j[x]), 1)
    r = np.where(G[0] >= 3, G[1] / np.maximum(1, G[0]), 0) > 0.6; r = ndimage.binary_closing(np.pad(r, 2), np.ones((3, 3)))[2:-2, 2:-2]; l, m = ndimage.label(r); S = []
    for k in range(1, m + 1):
        M = l == k; zz, uu = np.nonzero(M); s = x & M[i, j]
        if s.sum() < 20: continue
        S.append(dict(u0=float(uu.min() * paso), u1=float(min(L, (uu.max() + 1) * paso)), z0=float(zz.min() * paso), z1=float((zz.max() + 1) * paso), lleno=float(M.sum() / ((np.ptp(uu) + 1) * (np.ptp(zz) + 1))), fotos=len(np.unique(N[s])), detras=float(np.median(np.abs(p[s])))))
    return S


def pasos(t, VA, W, R, H, espejos=None):
    """una pared entera donde la cámara veía la habitación de al lado: un hueco con forma de puerta que ni la planta ni el camino de la cámara habían dicho → cuántos añade a VA"""
    n = 0
    for w in W:
        a, b = np.asarray(w["a"], float), np.asarray(w["b"], float); L = float(np.hypot(*(b - a)))
        if L < 0.7 or any(abs(a[e["eje"]] - e["d"]) < 0.4 and abs(b[e["eje"]] - e["d"]) < 0.4 for e in espejos or []): continue
        for h in huecos(R, a, b, H):
            an = h["u1"] - h["u0"]; V = VA.get(w["nombre"], [])
            if not (0.45 <= an <= 1.25 and h["z0"] <= 0.45 and 1.5 <= h["z1"] <= 2.35 and h["lleno"] >= 0.70 and h["fotos"] >= 5 and h["detras"] >= 0.9): continue
            if any(min(h["u1"], q["u1"]) - max(h["u0"], q["u0"]) > 0.15 for q in V): continue
            c = (h["u0"] + h["u1"]) / 2; an = min(max(an, 0.72), L - 0.06); u0 = float(np.clip(c - an / 2, 0.03, L - an - 0.03)); VA.setdefault(w["nombre"], []).append(dict(u0=round(u0, 3), u1=round(u0 + an, 3), z1=round(min(2.05, H - 0.1), 3), vista=True)); n += 1; t.log(f"paso en {w['nombre']}, de {u0:.2f} a {u0 + an:.2f} m: {h['fotos']} fotos ven por ahí lo que hay {h['detras']:.1f} m más allá")
    return n


def puertas_de_mueble(t, objs):
    """(29 dic) una hoja «abierta» paralela al frente de una estantería o un armario y pegada a él es ese frente: en 47331091 tapaba los juguetes (la peor toma, 7,1) → la lista sin ellas"""
    F = []
    for o in objs:
        if o["tipo"] != "puerta" or o.get("de_paso"): continue
        b = o["caja"]; an = max(b["sx"], b["sy"]); y = b["yaw"] + (0 if b["sx"] >= b["sy"] else math.pi / 2); e = np.array([math.cos(y), math.sin(y)]); n = np.array([-e[1], e[0]]); c = np.array([b["cx"], b["cy"]]); I = []; q_ = None
        for m in objs:
            if m["tipo"] not in ("estanteria", "armario", "mueble_bajo"): continue
            k = m["caja"]; d = np.array([k["cx"], k["cy"]]) - c; g = abs(math.remainder(k["yaw"] - y, math.pi / 2)); cs, sn = abs(math.cos(k["yaw"] - y)), abs(math.sin(k["yaw"] - y)); la, ho = (k["sx"] * cs + k["sy"] * sn) / 2, (k["sx"] * sn + k["sy"] * cs) / 2
            if g > 0.20 or not -0.10 < ho - abs(d @ n) < ho + 0.06: continue       # el frente del mueble, a un palmo de la hoja o la hoja dentro de él
            I.append((float(d @ e) - la, float(d @ e) + la, min(k["z1"], 2.0) - max(k["z0"], 0.0))); q_ = m
        w = np.linspace(-an / 2, an / 2, 24); z = np.mean([min(1.0, sum(h for a, b_, h in I if a - 0.03 <= x <= b_ + 0.03) / 1.3) for x in w]) if I else 0.0
        if z > 0.55: F.append(o); t.log(f"{o.get('nombre', 'puerta')} de {an:.2f} m: es el frente de {q_.get('nombre', q_['tipo'])} ({z:.0%}), fuera")
    return [o for o in objs if not any(o is q for q in F)]


def _tira(b, ex, s, w, z0, z1, ho=0.6, d=0.0, corre=0.0):
    """una tira de w metros en un extremo (s = ±1) de la caja, a lo largo de ex (0: x, 1: y); ho: qué parte del fondo coge; d: corrida hacia un lado del fondo; corre: metros hacia dentro"""
    L, F = (b["sx"], b["sy"]) if ex == 0 else (b["sy"], b["sx"]); u, v = s * (L / 2 - w / 2 - corre), d * F; x, y = (u, v) if ex == 0 else (v, u); c, n = math.cos(b["yaw"]), math.sin(b["yaw"]); a, h = w, ho * F
    return dict(cx=b["cx"] + x * c - y * n, cy=b["cy"] + x * n + y * c, sx=a if ex == 0 else h, sy=h if ex == 0 else a, yaw=b["yaw"], z0=z0, z1=z1)


def largo_de_sofa(t, objs, R):
    """un sofá medido de más: si por su extremo la vista pasa de lado a lado, a ras de suelo y a la altura del brazo, ahí ya no hay sofá → cuántos recorta (antes de saber hacia dónde mira)"""
    n = 0
    for o in objs:
        b = o["caja"]
        if o["tipo"] != "sofa" or o.get("partes") or max(b["sx"], b["sy"]) < 1.45: continue
        ex = 0 if b["sx"] >= b["sy"] else 1; K = ("sx", "sy")[ex]
        for s in (-1, 1):
            pasa = lambda c, q: all((lambda r: r[1] >= 80 and r[2] >= 6 and r[0] >= q)(cruzan(R, _tira(b, ex, s, 0.12, z0, z1, corre=c))) for z0, z1 in ((0.14, 0.38), (0.44, 0.58)))
            if not pasa(0.0, 0.65): continue
            c = 0.0
            while c < 0.9 and pasa(c, 0.60): c += 0.05
            if c < 0.12 or c >= 0.9 or b[K] - c < 1.2: continue
            u = -s * c / 2; x, y = (u, 0) if ex == 0 else (0, u); cs, sn = math.cos(b["yaw"]), math.sin(b["yaw"]); b[K] -= c; b["cx"] += x * cs - y * sn; b["cy"] += x * sn + y * cs; n += 1; t.log(f"{o.get('nombre', 'sofá')}: por un extremo la vista pasa entera, {b[K] + c:.2f} → {b[K]:.2f} m de largo")
    return n


def brazos(t, objs, R):
    """el brazo que no está: en un rinconero de varios módulos cada trozo salía con los dos. Si a la altura del brazo la vista pasa y debajo hay asiento, ese lado va sin brazo, y el asiento llega hasta el final → cuántos"""
    n = 0
    for o in objs:
        b = o["caja"]; fr = str(o.get("frente") or "")
        if o["tipo"] not in ("sofa", "sillon") or fr[:1] not in ("x", "y") or o.get("partes") or b["z1"] < 0.64: continue
        ex = 0 if fr[0] == "y" else 1; d = -0.16 if fr[1] == "0" else 0.16; K = ("sx", "sy")[ex]; S = []
        for s in (-1, 1):
            a = cruzan(R, _tira(b, ex, s, 0.14, 0.49, 0.62, 0.50, d)); q = cruzan(R, _tira(b, ex, s, 0.14, 0.14, 0.36, 0.50, d))
            if a[1] >= 90 and a[2] >= 7 and a[0] >= 0.85 and (q[1] < 60 or q[0] < 0.5): S.append(s)
        if not S or len(S) == 2 and o["tipo"] == "sillon": continue
        o["sin_brazo"] = S; g = 0.20
        for s in S: u = s * g / 2; x, y = (u, 0) if ex == 0 else (0, u); cs, sn = math.cos(b["yaw"]), math.sin(b["yaw"]); b[K] += g; b["cx"] += x * cs - y * sn; b["cy"] += x * sn + y * cs
        n += 1; t.log(f"{o.get('nombre', o['tipo'])}: sin brazo {'a ningún lado' if len(S) == 2 else 'a un lado'} (la vista pasa por donde iría)")
    return n


def cortina_delante(t, objs, tope=0.22):
    """(29 dic) una cortina que baja más que el radiador y ocupa el mismo trozo de pared cuelga por delante de él. Se cruzaban los dos, y el radiador salía por delante de la tela → cuántas se han apartado"""
    n = 0
    for c in objs:
        if c["tipo"] != "cortina": continue
        b = c["caja"]; f = 1 if b["sx"] >= b["sy"] else 0; a = b["yaw"] + (math.pi / 2 if f else 0); nx, ny = math.cos(a), math.sin(a); g = (b["sy"] if f else b["sx"]) / 2; la = (b["sx"] if f else b["sy"]) / 2; mas = 0.0      # n: el eje delgado
        for r in objs:
            k = r["caja"]
            if r["tipo"] != "radiador" or b["z0"] > k["z1"] - 0.10: continue
            cs, sn = math.cos(k["yaw"]), math.sin(k["yaw"]); h = lambda u, v: abs(u * cs + v * sn) * k["sx"] / 2 + abs(-u * sn + v * cs) * k["sy"] / 2; dx, dy = k["cx"] - b["cx"], k["cy"] - b["cy"]; al, no = abs(-dx * ny + dy * nx), dx * nx + dy * ny; gr = h(nx, ny); lr = h(-ny, nx)
            if gr > 0.12 or min(la, lr) + min(la, al * -1 + max(la, lr)) < 0.15 or al > la + lr - 0.10 or abs(no) > 0.25: continue      # otro trozo de pared, u otra pared
            fr = str(r.get("frente") or ""); s_ = {"x1": (1, 0), "x0": (-1, 0), "y1": (0, 1), "y0": (0, -1)}.get(fr)
            if not s_: continue
            sg = (s_[0] * cs - s_[1] * sn) * nx + (s_[0] * sn + s_[1] * cs) * ny
            if abs(sg) < 0.9: continue
            sg = 1 if sg > 0 else -1; fa = sg * no + gr + g + 0.012             # hasta dónde tiene que salir el centro de la tela
            if 0.005 < fa <= tope and fa > abs(mas): mas = sg * fa
        if mas: b["cx"] += nx * mas; b["cy"] += ny * mas; n += 1; t.log(f"{c.get('nombre')}: cuelga por delante del radiador, {100 * abs(mas):.0f} cm hacia fuera")
    return n
