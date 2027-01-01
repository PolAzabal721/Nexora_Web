# Etapa 3: poner la habitación en metros: suelo, techo, paredes (sistema Manhattan) y cámaras
import os, json
import numpy as np
from comun import CFG
import etapa_colmap as ec


def picos(valores, paso, minimo_rel=0.12):
    """picos de un histograma: devuelve lista de (posición, cuenta)"""
    if len(valores) == 0:
        return []
    lo, hi = valores.min(), valores.max()
    n = max(3, int((hi - lo) / paso) + 1)
    h, e = np.histogram(valores, bins=n, range=(lo, lo + n * paso))
    h = np.convolve(h, [1, 2, 1], "same")
    m = h.max()
    out = []
    for i in range(1, len(h) - 1):
        if h[i] >= h[i - 1] and h[i] >= h[i + 1] and h[i] > minimo_rel * m:
            out.append(((e[i] + e[i + 1]) / 2, int(h[i])))
    return out


def vertical(P, N, imgs):
    """Dirección «arriba» de la habitación. Antes se sacaba del «abajo» de las fotos, pero si el vídeo viene girado
    (móvil en horizontal, metadatos de giro) eso apunta a un lado y la habitación sale diminuta o tumbada.
    Ahora: entre las normales de las superficies, la que queda perpendicular al lado horizontal de cada foto;
    el sentido: hacia el lado donde quedan las cámaras respecto al suelo."""
    rng = np.random.default_rng(0)
    if N is None or len(N) < 100:
        up = -np.mean([im["R"][1] for im in imgs], 0); return up / np.linalg.norm(up)
    # Al grabar, el móvil va «nivelado»: uno de los dos lados de la foto (ancho o alto, según cómo se sujete) queda horizontal.
    # La vertical es la dirección perpendicular a ese lado en todas las fotos (y además es la normal del suelo y del techo).
    X0 = np.array([im["R"][0] for im in imgs]); Y0 = np.array([im["R"][1] for im in imgs])
    if (np.linalg.norm(N, axis=1) < 0.5).any():                                  # (2 ene) una normal vacía es «perpendicular» a todo y ganaba siempre
        v_ = np.linalg.norm(N, axis=1) > 0.5
        if v_.sum() < 100: return vertical(P, None, imgs)
        P, N = P[v_], N[v_]
    cand = N[rng.choice(len(N), min(len(N), 3000), replace=False)]
    cand = cand / (np.linalg.norm(cand, axis=1, keepdims=True) + 1e-9)
    nota = np.minimum(np.abs(cand @ X0.T), np.abs(cand @ Y0.T)).mean(1)   # pequeño = perpendicular al lado horizontal de cada foto
    a = cand[np.argmin(nota)]
    for _ in range(3):                                   # afinar con las normales parecidas (suelo, techo, mesas)
        c = N @ a; m = np.abs(c) > np.cos(np.radians(12))
        if m.sum() < 50: break
        a = (N[m] * np.sign(c[m])[:, None]).mean(0); a /= np.linalg.norm(a)
    # sentido: la mayoría de las superficies horizontales grandes (el suelo) quedan por debajo de las cámaras
    h = P @ a; hc = np.median([im["C"] @ a for im in imgs]); hor = np.abs(N @ a) > 0.85
    if (h[hor] > hc).mean() > 0.5: a = -a
    # (banco de casas, ronda PC 28) en una habitación de techo muy alto se ve más techo que suelo y la regla de arriba
    # ponía la casa del revés (comedor 44358368: mesa y sillas pegadas al «techo»). Si las fotos van derechas (su «arriba»
    # coincide claramente con la vertical, |media| > 0,5), manda el «arriba» de las fotos; con el móvil tumbado
    # (media cerca de 0) se queda la regla de antes. Solo cuando la regla de antes iba justa (≥ 40 % de lo horizontal
    # por encima de las cámaras; en las casas normales del banco: 15–37 %), por si un vídeo viniera girado 180°.
    # Config "vertical_por_fotos": false lo apaga.
    if CFG.get("vertical_por_fotos", True) and (P @ a > np.median([im["C"] @ a for im in imgs]))[hor].mean() >= 0.4:
        arriba_fotos = float(np.mean([-im["R"][1] @ a for im in imgs]))
        if arriba_fotos < -0.5:
            print(f"vertical: las fotos dicen que está del revés ({arriba_fotos:.2f}) -> se da la vuelta", flush=True)
            a = -a
    return a


def _area(X, N, b, z0, z1, d=0.1):
    """m² de superficie horizontal vista dentro de la caja b entre las alturas z0 y z1"""
    m = (X[:, 2] > z0) & (X[:, 2] < z1) & (np.abs(N[:, 2]) > 0.8) & (X[:, 0] > b["x0"]) & (X[:, 0] < b["x1"]) & (X[:, 1] > b["y0"]) & (X[:, 1] < b["y1"])
    return len(np.unique(np.floor(X[m][:, :2] / d).astype(int), axis=0)) * d * d


def recortar_por_techo(caja, X, N, H, C, picos_, d=0.05):
    """(23 dic) por un ventanal o una puerta abierta se cuelan puntos de fuera (el jardín, el pasillo) y la «habitación» salía de 9 m midiendo 5.
    El techo no engaña: solo está encima de la habitación. Si más allá de donde acaba el techo no hay techo y justo ahí hay una pared, la habitación
    acaba en esa pared. Solo recorta (nunca agranda) y solo si el techo se ve bien. picos_: {"x": [(sitio, fuerza)], "y": …}"""
    from scipy import ndimage
    m = (np.abs(X[:, 2] - H) < 0.18) & (np.abs(N[:, 2]) > 0.8); T_ = X[m][:, :2]
    if len(T_) < 1500: return caja, []
    lo = T_.min(0) - 0.2; ij = np.floor((T_ - lo) / d).astype(int); g = np.zeros(ij.max(0) + 5, np.int32); np.add.at(g, tuple(ij.T), 1)
    oc = ndimage.binary_closing(np.pad(g >= 2, 8), iterations=6)[8:-8, 8:-8]; lab, n = ndimage.label(oc)
    if n == 0: return caja, []
    k = int(np.argmax(ndimage.sum(oc, lab, range(1, n + 1)))) + 1; oc = lab == k
    if oc.sum() * d * d < 3.0: return caja, []                               # poco techo a la vista: no se toca nada
    nuevo = dict(caja); hechos = []
    for eje, q in (("x", 0), ("y", 1)):
        linea = oc.sum(1 - q); util = np.where(linea >= max(4, 0.18 * np.percentile(linea[linea > 0], 90)))[0]; e0, e1 = lo[q] + util.min() * d, lo[q] + (util.max() + 1) * d; mx = max([p[1] for p in picos_[eje]] + [1])
        for lado, borde, sg in (("0", e0, -1), ("1", e1, 1)):
            w = caja[eje + lado]
            if (w - borde) * sg < 0.5: continue                               # ya acaba (casi) donde el techo
            cerca = [p for p in picos_[eje] if abs(p[0] - borde) < 0.45 and p[1] > 0.12 * mx]
            if cerca: v = max(cerca, key=lambda p: p[1])[0]
            elif (w - borde) * sg > 1.2: v = borde                            # mirador o pared en ángulo: sin pared recta, pero el techo acaba ahí
            else: continue
            if ((C[:, q] - v) * sg > 0.1).mean() > 0.3: continue              # se grabó mucho desde ahí: es otra parte de la casa, no se quita
            tira = dict(caja); tira[eje + ("1" if lado == "0" else "0")] = float(v)
            if _area(X, N, tira, -0.1, 0.1) > 2.0 and _area(X, N, tira, 0.25, 1.3) > 2.0: continue   # al otro lado hay suelo Y muebles: es habitación, aunque no se le viera el techo
            nuevo[eje + lado] = float(v); hechos.append(f"{eje}{lado}: {w:.2f} → {v:.2f}")
    if nuevo["x1"] - nuevo["x0"] < 1.2 or nuevo["y1"] - nuevo["y0"] < 1.2: return caja, []
    if hechos and _area(X, N, nuevo, H - 0.18, H + 0.18) < 0.65 * (nuevo["x1"] - nuevo["x0"]) * (nuevo["y1"] - nuevo["y0"]): return caja, []   # techo grabado a medias: no se sabe dónde acaba
    return nuevo, hechos


def ejecutar(t):
    cj = t.leer("colmap.json")
    P, C, N = ec.leer_ply(cj["fused"])
    imgs = list(ec.leer_imagenes(cj["txt"]))
    cams = ec.leer_camaras(cj["txt"])
    t.mensaje(f"Nube densa: {len(P):,} puntos".replace(",", "."))
    # vertical: media del "arriba" de todas las fotos (el móvil va derecho)
    up = vertical(P, N, imgs)
    hor = np.abs(N @ up) > 0.85          # superficies horizontales (suelo, techo, mesas)
    ver = np.abs(N @ up) < 0.2           # superficies verticales (paredes, frentes)
    h = P @ up
    pk = picos(h[hor], paso=(np.percentile(h, 99.5) - np.percentile(h, 0.5)) / 200, minimo_rel=0.02)
    hc = np.median([im["C"] @ up for im in imgs])   # altura de las cámaras (el móvil va a la altura del pecho)
    abajo = [p for p in pk if p[0] < hc]; arriba = [p for p in pk if p[0] > hc]
    if not abajo:
        raise RuntimeError("No encuentro el suelo: graba también apuntando un poco hacia abajo.")
    piso = max(abajo, key=lambda p: p[1])[0]
    pet = []
    if arriba:
        techo = max(arriba, key=lambda p: p[1])[0]
    else:
        techo = hc + (hc - piso) * (2.5 - 1.4) / 1.4
        pet.append({"tipo": "video", "texto": "No veo bien el techo: en el próximo vídeo apunta también hacia arriba al girar."})
    # la mayor cuenta abajo puede ser una mesa: el suelo es el pico fuerte más bajo
    fuertes = [p for p in abajo if p[1] > 0.35 * max(q[1] for q in abajo)]
    piso = min(fuertes, key=lambda p: p[0])[0]
    fuertes_t = [p for p in arriba if p[1] > 0.35 * max(q[1] for q in arriba)] if arriba else []
    if fuertes_t: techo = max(fuertes_t, key=lambda p: p[0])[0]
    H = float(t.estado().get("altura_techo") or CFG.get("altura_techo_m", 2.5)); s = H / (techo - piso)
    # orientación de las paredes: ángulo dominante de las normales verticales (módulo 90°)
    a0 = np.cross(up, [1, 0, 0] if abs(up[0]) < 0.9 else [0, 1, 0]); a0 /= np.linalg.norm(a0); b0 = np.cross(up, a0)
    nv = N[ver]; ang = np.arctan2(nv @ b0, nv @ a0)
    hst, e = np.histogram(np.mod(ang, np.pi / 2), bins=180, range=(0, np.pi / 2))
    hst = np.convolve(np.r_[hst[-3:], hst, hst[:3]], np.ones(5), "same")[3:-3]
    al = e[np.argmax(hst)] + (e[1] - e[0]) / 2
    ex = np.cos(al) * a0 + np.sin(al) * b0; ey = np.cross(up, ex)
    Rw = np.stack([ex, ey, up])
    c = np.mean([im["C"] for im in imgs], 0)
    zf = s * (piso - c @ up)
    Xm = s * (P - c) @ Rw.T; Xm[:, 2] -= zf
    Nm = N @ Rw.T
    # cámaras en metros (para proyectar fotos y revisar)
    camaras = []
    for im in imgs:
        Rm = im["R"] @ Rw.T / s
        tm = im["R"] @ c + im["t"] + Rm @ np.array([0, 0, zf])
        Cm = s * (Rw @ (im["C"] - c)); Cm[2] -= zf
        k = cams[im["cam"]]
        camaras.append(dict(nombre=im["nombre"], R=Rm.tolist(), t=tm.tolist(), C=Cm.tolist(), escala=s, **k))
    t.escribir("camaras.json", camaras); espejos = []
    if CFG.get("espejos_grandes", True):                                      # (25 dic) lo que se ve dentro de un armario de puertas de espejo parecía otra habitación
        try:
            import espejos_grandes
            import geometria
            vale, espejos = espejos_grandes.quitar(t, Xm, C, H, geometria.camaras(t)); Xm, Nm, C = Xm[vale], Nm[vale], C[vale]
        except Exception as e_: t.log(f"espejos grandes: {type(e_).__name__} {e_}")
    # paredes: picos extremos de los puntos con normal en x / en y
    # Las cámaras siempre están DENTRO de la habitación: una pared que deja cámaras fuera está mal elegida (en el banco
    # de Apple, 10 de 13 casas tenían muebles fuera de la habitación medida: camas enteras a 1–3 m). Entonces se busca
    # el siguiente pico más allá de las cámaras, aunque sea más débil (pared vista de lado o a trozos).
    Cxy = (s * (np.array([im["C"] for im in imgs]) - c) @ Rw.T)[:, :2]
    lim = {}; picos_ = {}
    for eje, k in (("x", 0), ("y", 1)):
        m = (np.abs(Nm[:, k]) > 0.8) & (Xm[:, 2] > 0.2) & (Xm[:, 2] < H - 0.2)
        pp = picos(Xm[m, k], 0.02, 0.03)   # 0,03: también paredes débiles (solo se usan si las fuertes dejan cámaras fuera)
        # (banco de casas, ronda PC 1) una pared sube hasta arriba: un pico cuyos puntos se quedan TODOS por debajo de 1 m
        # (el 90 % más bajo que eso) es el frente de un mueble (los pies de la cama en el dormitorio 42898714 hacían de pared
        # a 1,59 m y la cama entera quedaba fuera de la habitación). Si no queda ningún pico así, se usan todos como antes.
        z_min_pared = CFG.get("paredes_altura_min", 1.0)
        if z_min_pared:
            Zm_, Vm_ = Xm[m, 2], Xm[m, k]; altos_ = []
            for p_ in pp:
                sel_ = np.abs(Vm_ - p_[0]) < 0.04
                if sel_.sum() and np.percentile(Zm_[sel_], 90) >= z_min_pared: altos_.append(p_)
            pp = altos_ or pp
        if not pp:
            raise RuntimeError("No encuentro paredes")
        picos_[eje] = pp
        neg = [p for p in pp if p[0] < 0]; pos = [p for p in pp if p[0] > 0]
        mx = max(p[1] for p in pp)
        cmin, cmax = np.percentile(Cxy[:, k], 2) - 0.15, np.percentile(Cxy[:, k], 98) + 0.15
        suelo_k = Xm[(np.abs(Nm[:, 2]) > 0.85) & (np.abs(Xm[:, 2]) < 0.08), k]   # puntos del suelo (para ver si la habitación sigue)
        if CFG.get("paredes_fuera_tipo", "cosas") == "cosas":   # o puntos de muebles (entre 0,3 y 2 m de alto)
            suelo_k = Xm[(Xm[:, 2] > 0.3) & (Xm[:, 2] < min(2.0, H - 0.3)), k]
        def extremo(lista, signo):
            fuertes = [p for p in lista if p[1] > 0.15 * mx] or [p for p in lista if p[1] > 0.08 * mx]   # como antes
            w = min(fuertes, key=lambda p: signo * -p[0])[0] if fuertes else None
            if w is not None and CFG.get("paredes_fuera_de_camaras", True) and (w > cmin if signo < 0 else w < cmax):
                mas_alla = [p for p in lista if (p[0] < cmin if signo < 0 else p[0] > cmax) and p[1] > 0.03 * mx]
                w0 = w
                if mas_alla: w = max(mas_alla, key=lambda p: p[1])[0]   # el más fuerte de los que dejan las cámaras dentro
                else: w = cmin if signo < 0 else cmax                   # sin pico: al menos hasta donde llegaron las cámaras
                print(f"pared {eje}{'0' if signo < 0 else '1'}: {w0:.2f} dejaba cámaras fuera -> {w:.2f}", flush=True)
            # (9 dic, banco de 40 casas: 38 muebles de Apple quedaban fuera de la habitación medida, p. ej. el salón 47204820
            # con el sofá y la cocina abierta a 2–3 m de la «pared») — si más allá de la pared sigue habiendo MUCHO suelo, no es
            # una pared de verdad sino un mueble alto, una columna o el canto de un tabique: la habitación sigue (salón-cocina
            # abiertos). Se lleva la pared hasta donde acaba el suelo (o el pico de pared que haya justo ahí).
            fr = CFG.get("paredes_suelo_fuera", 0.02)   # 14 dic, 5.ª ronda (39 casas): 0,05 → 0,02 sube 61,16 → 62,56 (suben 8, bajan 5)
            if w is not None and fr and len(suelo_k):
                mas = suelo_k > w + 0.15 if signo > 0 else suelo_k < w - 0.15
                if mas.sum() > fr * len(suelo_k):
                    fin = np.percentile(suelo_k[mas], 99 if signo > 0 else 1)
                    cerca = [p for p in lista if abs(p[0] - fin) < 0.4 and (p[0] > w if signo > 0 else p[0] < w)]
                    w1 = max(cerca, key=lambda p: p[1])[0] if cerca else fin + 0.05 * signo
                    print(f"pared {eje}{'0' if signo < 0 else '1'}: {w:.2f} tenía {mas.mean():.0%} del suelo detrás -> {w1:.2f}", flush=True)
                    w = w1
            return w
        lim[eje + "0"] = extremo(neg, -1); lim[eje + "1"] = extremo(pos, 1)
        for lado in ("0", "1"):
            if lim[eje + lado] is None:
                lim[eje + lado] = float(np.percentile(Xm[:, k], 1 if lado == "0" else 99))
                pet.append({"tipo": "video", "texto": f"No veo bien una de las paredes ({'izquierda' if lado == '0' else 'derecha'} según el primer vídeo): grábala de frente entera."})
    caja = {k: float(v) for k, v in lim.items()}
    if CFG.get("paredes_por_techo", False):   # (23 dic noche) APAGADO: en las 16 primeras casas del banco sube 1 y baja 2 (47895739 38,5 → 17,8; 41159586 81,8 → 75,0)
        caja, hechos = recortar_por_techo(caja, Xm, Nm, H, Cxy, picos_)
        if hechos: print("paredes por el techo:", "; ".join(hechos), flush=True); t.log("paredes por el techo: " + "; ".join(hechos))
    mg = float(CFG.get("paredes_margen", 0.0))   # ensancha la habitación medida (metros); 0 = como estaba
    if mg: caja = {k: v + (mg if k.endswith("1") else -mg) for k, v in caja.items()}
    np.savez_compressed(t.ruta("nube.npz"), xyz=Xm.astype(np.float32), rgb=C, n=Nm.astype(np.float32))
    med = dict(up=up.tolist(), ex=ex.tolist(), ey=ey.tolist(), c=c.tolist(), escala=s, zf=zf, alto=H, caja=caja,
               ancho=caja["x1"] - caja["x0"], fondo=caja["y1"] - caja["y0"], **(dict(espejos=espejos) if espejos else {}))
    t.escribir("medidas.json", med)
    if pet:
        t.guardar_estado(peticiones=(t.estado().get("peticiones") or []) + pet)
    t.mensaje(f"Habitación: {med['ancho']:.2f} × {med['fondo']:.2f} m, techo {H:.2f} m")
    return med
