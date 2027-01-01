"""(24 dic) Salientes de la planta que en realidad son muebles. Una columna de cocina o un armario empotrado que llega casi al techo parece pared en la nube de puntos: la planta lo rodeaba y se dibujaba
como un pilar pintado. Se busca cada saliente con medidas de mueble, se mira en las fotos qué es y, si es un mueble, la pared pasa por detrás y el mueble ocupa su sitio.
Un trozo de muro delante o al lado (del color de las paredes) se queda como muro."""
import math
import numpy as np
from PIL import Image
import geometria as g
from comun import CFG

QUE = {"mueble": ["a tall built-in kitchen cabinet", "a built-in wardrobe with doors", "a tall glossy cupboard", "a built-in fridge freezer behind cabinet doors", "a tall cabinet with handles"],
       "pared": ["a plain painted wall", "the corner of a painted wall", "a wall pillar", "a wall with a light switch", "a wall with a picture on it"], "chimenea": ["a fireplace", "a chimney breast"],
       "puerta": ["a closed interior door", "an open door", "a doorway"], "ventana": ["a window", "a radiator under a window"], "otro": ["a mirror on a wall", "a tiled shower wall", "a staircase", "a brick wall"]}


QUE2 = {"armario": ["a wardrobe", "a built-in closet with doors", "a tall kitchen cabinet", "a pantry cupboard"], "puerta": ["an interior door of a room", "a glazed door with glass panes", "an open door leaf", "a doorway to another room"],
        "pared": ["a plain wall", "a wall corner", "a chimney breast"], "otro": ["a window", "a curtain", "a mirror"]}


def _e(w): a, b = np.array(w["a"], float), np.array(w["b"], float); L = float(np.hypot(*(b - a))); return (b - a) / max(1e-9, L), L


def _cruz(a, b): return float(a[0] * b[1] - a[1] * b[0])


def buscar(W, fondo=(0.25, 0.85), ancho=(0.40, 3.2)):
    """W: paredes en sentido horario (la habitación queda del lado (e.y, −e.x)). → [dict(i, k, frente, fondo)]: k paredes seguidas desde la i forman el saliente; «frente» es la pared larga"""
    n, S = len(W), []; E = [_e(w) for w in W]; nor = lambda e: np.array([e[1], -e[0]])
    if n < 6: return S
    usadas = set()
    for i in range(n):                                                        # pilar en medio de una pared: sale, sigue de frente y vuelve
        (a, la), (f, lf), (b, lb) = E[i], E[(i + 1) % n], E[(i + 2) % n]
        if a @ nor(f) > 0.98 and b @ nor(f) < -0.98 and ancho[0] <= lf <= ancho[1] and fondo[0] <= max(la, lb) <= fondo[1] and min(la, lb) > 0.12: S.append(dict(i=i, k=3, frente=(i + 1) % n, fondo=max(la, lb))); usadas |= {i, (i + 1) % n, (i + 2) % n}
    for i in range(n):                                                        # en un rincón: solo dos paredes
        j = (i + 1) % n; (a, la), (b, lb) = E[i], E[j]
        if i in usadas or j in usadas or b @ nor(a) > -0.98: continue          # la esquina tiene que entrar en la habitación
        lar, cor = max(la, lb), min(la, lb)
        if not (fondo[0] <= cor <= fondo[1] and ancho[0] <= lar <= ancho[1]): continue
        S.append(dict(i=i, k=2, frente=i if la >= lb else j, fondo=cor)); usadas |= {i, j}
    return S


def caja_de(W, s, u0=0.0, u1=None, z1=2.2):
    """la caja del mueble: el frente, de u0 a u1, hacia atrás"""
    f = W[s["frente"]]; e, L = _e(f); n = np.array([e[1], -e[0]]); u1 = L if u1 is None else u1; c = np.array(f["a"], float) + e * (u0 + u1) / 2 - n * s["fondo"] / 2
    return dict(cx=float(c[0]), cy=float(c[1]), sx=float(u1 - u0), sy=float(s["fondo"]), yaw=float(math.atan2(e[1], e[0])), z0=0.0, z1=float(z1))


def nombrar(W):
    n = {}
    for w in W: e, L = _e(w); w["L"] = L; w["o"] = "n" if e[0] > 0.5 else "s" if e[0] < -0.5 else "e" if e[1] < 0 else "o"
    for w in sorted(W, key=lambda w: -w["L"]): n[w["o"]] = n.get(w["o"], 0) + 1; w["nombre"] = "pared_" + w["o"] + (str(n[w["o"]]) if n[w["o"]] > 1 else "")
    return W


def quitar(W, s, u0=0.0, u1=None):
    """la planta sin el saliente s. u0, u1: el trozo del frente que es mueble; lo de antes y lo de después se queda como muro"""
    n = len(W); I = [(s["i"] + q) % n for q in range(s["k"])]; f = W[s["frente"]]; e, L = _e(f); nf = np.array([e[1], -e[0]]); u1 = L if u1 is None else u1; A, F = np.array(W[I[0]]["a"], float), np.array(f["a"], float); Z = np.array(W[I[-1]]["b"], float)
    def atras(p, q): return p + nf * float((q - p) @ nf)                      # el punto p llevado, en perpendicular al frente, hasta la línea de pared que pasa por q
    if s["k"] == 3:
        M = [A]
        if u0 > 0.03: M += [F, F + e * u0, atras(F + e * u0, Z)]
        elif abs(float((Z - A) @ nf)) > 0.02: M += [atras(A, Z)]
        if u1 < L - 0.03: p = F + e * u1; M += [atras(p, Z), p, F + e * L]
        M += [Z]
    elif s["frente"] == I[0]:                                                 # rincón: primero el frente y luego vuelve
        B0 = atras(F, Z); M = [A]
        if u0 > 0.03: M += [F + e * u0, atras(F + e * u0, Z)]
        else: M[0] = B0
        if u1 < L - 0.03: p = F + e * u1; M += [atras(p, Z), p, F + e * L]
        M += [Z]
    else:                                                                     # rincón: sale y luego el frente hasta la otra pared
        M = [A]
        if u0 > 0.03: M += [F, F + e * u0, atras(F + e * u0, A)]
        p = F + e * u1
        if u1 < L - 0.03: M += [atras(p, A), p, F + e * L]
        else: M += [atras(F + e * L, A)]
    P = [np.array(w["a"], float) for k, w in enumerate(W) if k not in I]; k0 = next((k for k, w in enumerate(w_ for j, w_ in enumerate(W) if j not in I) if np.allclose(w["a"], Z)), 0)
    if s["k"] == 2 and s["frente"] == I[0] and u0 <= 0.03:                     # la pared de antes se alarga hasta el fondo
        pass
    if np.allclose(M[-1], Z): M = M[:-1]
    P = P[k0:] + P[:k0]; V = P + M; Q = []
    for v in V:
        if not Q or np.hypot(*(v - Q[-1])) > 0.015: Q.append(v)
    if np.hypot(*(Q[0] - Q[-1])) <= 0.015: Q.pop()
    while True:                                                               # fuera los vértices que ya no doblan
        m = len(Q); R = [k for k in range(m) if abs(_cruz(Q[k] - Q[k - 1], Q[(k + 1) % m] - Q[k])) < 1e-4 * max(1e-3, np.hypot(*(Q[k] - Q[k - 1])) * np.hypot(*(Q[(k + 1) % m] - Q[k])))]
        if not R: break
        Q.pop(R[0])
    return nombrar([dict(a=[float(x) for x in p], b=[float(x) for x in q]) for p, q in zip(Q, Q[1:] + Q[:1])])


def _lab(c): import alfombras; return alfombras._lab(np.asarray(c, float).reshape(-1, 3))


def trozo_de_mueble(cams, W, s, muro=None, px=110):
    """qué parte del frente es mueble: las columnas de los extremos que son del color de las paredes (y distintas del resto) son un trozo de muro → (u0, u1, color del frente)"""
    f = W[s["frente"]]; e, L = _e(f); n = np.array([e[1], -e[0]]); im, cob = g.textura_nitida(cams, np.array([*f["a"], 0.35]), np.array([*e, 0.0]), np.array([0, 0, 1.0]), L, 1.5, normal=np.array([*n, 0.0]), px_m=px, max_cams=8)
    if cob < 0.25: return 0.0, L, None
    v = g.ULTIMA_MASCARA; k = max(3, int(0.05 * px)); m = im.shape[1] // k; C = np.array([np.median(im[:, i * k:(i + 1) * k][v[:, i * k:(i + 1) * k]], 0) if v[:, i * k:(i + 1) * k].mean() > 0.2 else [np.nan] * 3 for i in range(m)]); ok = ~np.isnan(C[:, 0])
    if ok.sum() < 4: return 0.0, L, None
    Q = np.full((m, 3), np.nan); Q[ok] = _lab(C[ok]) * [0.7, 1, 1]; cen = np.nanmedian(Q[m // 4:m - m // 4] if ok[m // 4:m - m // 4].any() else Q, 0); d = np.sqrt(np.nansum((Q - cen) ** 2, 1)); d[~ok] = 0; a = b = 0
    while a < 0.4 * m and d[a] > 22: a += 1
    while b < 0.4 * m and d[m - 1 - b] > 22: b += 1
    return a * k / px if a else 0.0, L - b * k / px if b else L, [int(x) for x in np.nanmedian(C[a:m - b], 0)]


def altura(X, W, s, u0, u1, H):
    """hasta dónde sube el frente: donde dejan de verse puntos en su plano y empiezan a verse detrás (la tapa, o la pared del fondo)"""
    f = W[s["frente"]]; e, L = _e(f); n = np.array([e[1], -e[0]]); q = X[:, :2] - np.array(f["a"], float); u, d = q @ e, q @ n; m = (u > u0 + 0.05) & (u < u1 - 0.05) & (d < 0.12) & (d > -s["fondo"] - 0.1); d, z = d[m], X[m, 2]; k = np.floor(z / 0.1).astype(int); nb = int(H / 0.1) + 1
    fr, de = np.bincount(np.clip(k[np.abs(d) < 0.05], 0, nb), minlength=nb + 1), np.bincount(np.clip(k[d < -0.05], 0, nb), minlength=nb + 1)
    if fr[11:18].sum() < 60: return min(H, 2.2)
    for i in range(15, nb):
        if fr[i] < 0.25 * np.median(fr[11:i]) or de[i] > fr[i]: break
    else: return float(H)
    if i * 0.1 > H - 0.25: return float(H)
    t_ = z[(z > i * 0.1 - 0.05) & (z < i * 0.1 + 0.2) & (d < -0.05)]          # la tapa: muchos puntos a la misma altura
    if len(t_) > 60: h, b = np.histogram(t_, bins=np.arange(i * 0.1 - 0.05, i * 0.1 + 0.21, 0.02)); j = int(h.argmax()); h2 = h[max(0, j - 1):j + 2].sum(); return float(b[j] + 0.01) if h2 > 0.45 * len(t_) else i * 0.1 + 0.02
    return float(i * 0.1 + 0.02)


def que_es(cams, X, W, s, u0, u1, H):
    """→ (probabilidad de que sea un mueble, detalle, el frente enderezado, qué parte se ve). Con el frente enderezado y con las dos fotos que más claro lo enseñan. Una puerta en un saliente tan poco hondo no da a otra habitación: es la de un armario"""
    import plantas, verificador
    f = W[s["frente"]]; e, L = _e(f); n = np.array([e[1], -e[0]]); im, cob = g.textura_nitida(cams, np.array([*(np.array(f["a"], float) + e * u0), 0.0]), np.array([*e, 0.0]), np.array([0, 0, 1.0]), u1 - u0, min(H, 2.4), normal=np.array([*n, 0.0]), px_m=150, max_cams=8)
    F = [q[0] for q in verificador.recortes(cams, dict(caja=caja_de(W, s, u0, u1)), X, n=5, sin_puntos=True)]; M = verificador._siglip(); N = [plantas._notas(M, [q], QUE) for q in ([Image.fromarray(im)] if cob > 0.5 else []) + F]
    if not N: return 0.0, "no se ve", None, cob, None
    p = [d["mueble"] + 0.8 * d["puerta"] for d in N]; fo = sorted(p[1:] if cob > 0.5 else p)[::-1][:2]; fr = p[0] if cob > 0.5 else None; P = float(np.mean([fr, *fo])) if fr is not None else 0.9 * float(np.mean(fo))
    d = N[0]; return P, ", ".join(f"{k} {v:.2f}" for k, v in sorted(d.items(), key=lambda q: -q[1])[:2]) + (" de frente" if cob > 0.5 else "") + "; en las fotos " + " ".join(f"{q:.2f}" for q in fo), im if cob > 0.5 else None, cob, plantas._notas(M, F, QUE2) if F else None


def costados(X, W, s):
    """(25 dic) cuánto se ve de los lados del saliente. Un trozo de muro los tiene; la hoja de una puerta abierta es solo una lámina: por detrás no hay nada → la parte vista del mejor de los dos"""
    me = 0.0
    for k in range(s["k"]):
        j = (s["i"] + k) % len(W)
        if j == s["frente"]: continue
        w = W[j]; e, L = _e(w); q = X[:, :2] - np.array(w["a"], float); u, d = q @ e, q @ np.array([e[1], -e[0]]); m = (np.abs(d) < 0.04) & (u > 0.04) & (u < L - 0.04) & (X[:, 2] > 0.3) & (X[:, 2] < 2.0); nu = max(1, int(round((L - 0.08) / 0.1)))
        me = max(me, len(np.unique(np.minimum(((u[m] - 0.04) / 0.1).astype(int), nu - 1) * 100 + ((X[m, 2] - 0.3) / 0.1).astype(int))) / (nu * 17))
    return me


def entra_por_ahi(W, cams, b, cerca=1.2):
    """(25 dic) la hoja de una puerta abierta está junto a la puerta: quien graba entra o sale por allí → ¿hay cámaras fuera de la habitación a menos de «cerca» de esa caja?"""
    import habitacion as hb
    M = [[*w["a"], *w["b"]] for w in W]; r = max(b["sx"], b["sy"]) / 2; return sum(math.hypot(c.C[0] - b["cx"], c.C[1] - b["cy"]) < cerca + r and hb.distancia(c.C, M) < -0.03 for c in cams) >= 2


def por_sus_puertas(im, ancho, detectar):
    """en el frente enderezado, de dónde a dónde van las puertas del mueble (metros desde la izquierda) o None: al lado puede haber un trozo de muro del mismo color"""
    D = [q for q in detectar(Image.fromarray(im), ("cabinet door. wardrobe door. cupboard door. closet door.",)) if q[1] > 0.3 and (q[3] - q[2]) * ancho > 0.22 and (q[5] - q[4]) * im.shape[0] / 150 > 0.45]
    if not D: return None
    a, b = min(q[2] for q in D) * ancho, max(q[3] for q in D) * ancho; return (a, b) if b - a > 0.35 else None


def del_vecino(b, objs, margen=0.15):
    """(31 dic) ¿ese saliente es un trozo del armario de al lado, que ya está puesto? → el armario o None"""
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); P = [np.array([b["cx"] + c * x * b["sx"] - s * y * b["sy"], b["cy"] + s * x * b["sx"] + c * y * b["sy"]]) for x in np.linspace(-0.45, 0.45, 7) for y in np.linspace(-0.45, 0.45, 5)]
    V = [(sum(g_dentro(p, o["caja"], margen) for p in P) / len(P), k) for k, o in enumerate(objs) if o["tipo"] in ("armario", "electrodomestico", "estanteria") and o["caja"]["z1"] > 1.45 and o["caja"]["z0"] < 0.6 and not o.get("saliente")]
    m = max(V, default=(0, 0)); return objs[m[1]] if m[0] >= 0.35 else None


def tratar(t, W, objs, cams, X, H, detectar=None, macizos=()):
    """→ (paredes nuevas, [muebles nuevos o cambiados]). Los que ya había dado el detector en ese sitio se quedan, con su caja puesta en el saliente"""
    nuevos = []; hechos = set()
    for _ in range(4):
        S = [s for s in buscar(W) if tuple(np.round(W[s["frente"]]["a"], 2)) not in hechos]
        if not S: break
        s = S[0]; hechos.add(tuple(np.round(W[s["frente"]]["a"], 2))); f = W[s["frente"]]; m_ = (np.array(f["a"], float) + np.array(f["b"], float)) / 2
        if any(q[0] - 0.15 < m_[0] < q[1] + 0.15 and q[2] - 0.15 < m_[1] < q[3] + 0.15 for q in macizos): continue      # (1 ene) el bloque macizo entre salón y cocina es pared aunque lleve una puerta en un lado
        e, L = _e(f); u0, u1, col = trozo_de_mueble(cams, W, s); p, d, im, cob, D2 = que_es(cams, X, W, s, u0, u1, H); inf = f"saliente de {L:.2f} × {s['fondo']:.2f} m en {f['nombre']}: {p:.2f} de que sea un mueble ({d})"
        b = caja_de(W, s, u0, u1); c = np.array([b["cx"], b["cy"]]); ya = [o for o in objs if o["tipo"] in ("armario", "electrodomestico", "estanteria", "mueble_bajo") and o["caja"]["z1"] > 1.45 and g_dentro(c, o["caja"], 0.1) and max(o["caja"]["sx"], o["caja"]["sy"]) < 1.7 * max(b["sx"], b["sy"])]
        if p >= (0.45 if ya else 0.60) and not ya and D2 and (D2["puerta"] > 0.7 and D2["armario"] < 0.25 or D2["otro"] > 0.5 and D2["armario"] < 0.35):      # (25 dic) la puerta de la habitación, abierta contra la pared, salía como un armario
            c_ = costados(X, W, s); hoja = D2["puerta"] > 0.7 and L < 1.05 and (c_ < 0.25 or c_ < 0.45 and entra_por_ahi(W, cams, b)); t.log(inf + f"; pero de cerca es {'una puerta' if D2['puerta'] > 0.7 else 'una ventana, una cortina o un espejo'} ({max(D2['puerta'], D2['otro']):.2f}; costados vistos {c_:.2f}) → " + ("la hoja de una puerta abierta: la pared pasa por detrás" if hoja else "pared"))
            if hoja:
                W = quitar(W, s)
                try:                                                          # y se dibuja abierta, donde está
                    import verificador
                    q_ = np.abs((X[:, :2] - [b["cx"], b["cy"]]) @ [math.cos(b["yaw"]), math.sin(b["yaw"])]) < b["sx"] / 2 + 0.12; q_ &= np.abs((X[:, :2] - [b["cx"], b["cy"]]) @ [-math.sin(b["yaw"]), math.cos(b["yaw"])]) < b["sy"] / 2 + 0.12; h_ = verificador.hoja_de_puerta(X[q_], H)
                    if h_ and not any(o["tipo"] == "puerta" and math.hypot(o["caja"]["cx"] - h_["cx"], o["caja"]["cy"] - h_["cy"]) < 0.5 for o in objs + nuevos): nuevos.append(dict(id=max([q["id"] for q in objs + nuevos] + [-1]) + 1, tipo="puerta", nombre="puerta abierta", abierta=True, confianza=round(D2["puerta"], 2), detecciones=1, puntos=0, sin_puntos=True, desde_fotos=True, color=col or [226, 224, 218], texturas={}, caja=h_)); t.log(f"  puerta abierta: hoja de {h_['sx']:.2f} m, a {math.degrees(h_['yaw']):.0f}°")
                except Exception as e_: t.log(f"  hoja de la puerta: {type(e_).__name__} {e_}")
            continue
        if p < (0.45 if ya else 0.60): t.log(inf + " → pared"); continue
        if not ya and s["fondo"] < 0.40 and u1 - u0 < 1.10 and CFG.get("saliente_poco_hondo", True):      # (31 dic) de 28 armarios deducidos, 19 no estaban: con menos de 40 cm de fondo eran un tabique, la puerta abierta o una rodaja del armario de al lado. Un ropero tiene 50-65
            v_ = del_vecino(b, objs)
            if v_: W = quitar(W, s); t.log(inf + f" → es un trozo de {v_.get('nombre')}, que ya está"); continue
            t.log(inf + f"; pero {s['fondo']:.2f} m de fondo es poco para un armario → pared"); continue
        q = por_sus_puertas(im, u1 - u0, detectar) if im is not None and detectar else None
        if q and q[1] - q[0] < 0.88 * (u1 - u0): u0, u1 = u0 + (q[0] if q[0] > 0.08 else 0.0), u0 + (q[1] if q[1] < u1 - u0 - 0.08 else u1 - u0); b = caja_de(W, s, u0, u1)
        b["z1"] = altura(X, W, s, u0, u1, H); b["sy"] = b["sy"] - 0.004
        if ya: o = max(ya, key=lambda o: o.get("confianza", 0)); o["caja"] = b
        else: o = dict(id=max([q["id"] for q in objs + nuevos] + [-1]) + 1, tipo="armario", nombre="armario alto", confianza=round(p, 2), detecciones=1, puntos=0, sin_puntos=True, desde_fotos=True, color=col or [170, 165, 158], texturas={}, caja=b)
        o["saliente"] = True; o["caja_vista"] = dict(b); nuevos.append(o); W = quitar(W, s, u0, u1); t.log(inf + f" → mueble de {u1 - u0:.2f} m y {b['z1']:.2f} de alto" + (" (el del detector)" if ya else "") + (f", con {max(u0, L - u1):.2f} m de muro al lado" if max(u0, L - u1) > 0.03 else ""))
    return W, nuevos


def g_dentro(p, b, m=0.0):
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = np.asarray(p, float) - [b["cx"], b["cy"]]; return abs(d @ [c, s]) < b["sx"] / 2 + m and abs(d @ [-s, c]) < b["sy"] / 2 + m
