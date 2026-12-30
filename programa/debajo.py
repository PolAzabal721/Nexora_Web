"""(30 dic, Pol: «no estamos pintando las patas» y «hay mesas que tienen cosas por abajo, conexiones entre ellas») Lo que hay debajo de los muebles.
  - A qué altura empieza el frente de un mueble bajo: donde la nube se llena. Si empieza a un palmo del suelo, va sobre patas; de qué forma son (de bola, curvas, torneadas o rectas) lo dicen las fotos.
  - Las baldas entre las patas de una mesa: lo que mira hacia arriba por debajo del tablero, de lado a lado.
  - Los travesaños que unen las patas: por las fotos, si no hay balda."""
import math
import numpy as np

PATA = {"suelo": ["furniture that goes straight down to the floor without legs", "a cabinet on a flat plinth base"], "rectas": ["furniture with straight square legs"], "finas": ["furniture with thin tapered legs"], "torneadas": ["furniture with turned wooden legs", "a table with rounded lathe turned legs"],
        "curvas": ["antique furniture with curved cabriole legs", "furniture on short curved feet"], "bola": ["a chest of drawers on bun feet", "furniture on small round feet"]}
UNION = {"nada": ["a table with nothing between its legs", "an empty space under the table"], "balda": ["a table with a lower shelf between its legs", "a side table with shelves"], "travesano": ["a table with wooden stretcher bars connecting the legs near the floor", "a table with crossbars between the legs"]}

PIE = {"garras": ["a pedestal table with curved splayed claw feet", "an antique drop leaf table on a central pedestal with four curved legs", "a tripod table with three curved feet"], "cuatro": ["a table with four legs, one at each corner"], "columna": ["a table with one column and a round flat base"], "otro": ["a desk with drawers", "a cabinet"]}
SILLA = {"curvas": ["an antique chair with curved cabriole front legs", "a chair with ball and claw feet"], "rectas": ["a chair with straight square legs"], "torneadas": ["a chair with turned rounded wooden legs"]}


def _local(b, X):
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = X[:, :2] - [b["cx"], b["cy"]]; return d @ [c, s], d @ [-s, c]


def empieza(o, X, N, paso=0.03):
    """a qué altura del suelo empieza el frente, por donde la nube se llena → metros, o None si no se ve bastante"""
    b = o["caja"]; fr = o.get("frente") or "y0"; u, v = _local(b, X); g = -1 if fr[1] == "0" else 1; l, t, L, F = (u, g * v, b["sx"], b["sy"]) if fr[0] == "y" else (v, g * u, b["sy"], b["sx"])
    h = b["z1"] - b["z0"]; m = (np.abs(l) < 0.30 * L) & (np.abs(t - F / 2) < 0.09) & (N[:, 2] < 0.5) & (X[:, 2] > b["z0"] + 0.02) & (X[:, 2] < b["z0"] + min(0.75, 0.85 * h)); z = X[m][:, 2] - b["z0"]
    if len(z) < 250: return None                                              # solo la parte de en medio: en las puntas están las patas
    H = np.histogram(z, np.arange(0, min(0.75, 0.85 * h) + paso, paso))[0].astype(float); k0 = int(0.24 / paso)
    if len(H) < k0 + 4: return None
    m_ = float(np.median(H[k0:-1])); H = np.convolve(H, [0.25, 0.5, 0.25], "same")
    if m_ < 6: return None
    i = next((i for i in range(len(H)) if H[i] >= 0.36 * m_ and H[min(i + 1, len(H) - 1)] >= 0.36 * m_), None)
    return None if i is None else round(i * paso + 0.5 * paso * (i > 0), 3)


def baldas(o, X, N, objs=(), lleno=0.34):
    """→ [altura] de lo que hay de lado a lado por debajo del tablero"""
    b = o["caja"]; u, v = _local(b, X); a, g = b["sx"] / 2, b["sy"] / 2; h = b["z1"]; up = (N[:, 2] > 0.8) & (np.abs(u) < a - 0.03) & (np.abs(v) < g - 0.03) & (X[:, 2] > 0.10) & (X[:, 2] < h - 0.12); S = []; c = 0.06; n = max(1.0, (2 * a / c) * (2 * g / c)); Z = np.arange(0.11, h - 0.13, 0.02)
    if up.sum() < 40 or not len(Z): return []
    A = []
    for z in Z: q = up & (np.abs(X[:, 2] - z) < 0.022); A.append(len(np.unique(np.c_[((u[q] + a) / c).astype(int), ((v[q] + g) / c).astype(int)], axis=0)) / n)
    A = np.array(A)
    while len(A) and A.max() >= lleno and len(S) < 3: i = int(A.argmax()); S.append((float(Z[i]), float(A[i]))); A[np.abs(Z - Z[i]) < 0.13] = 0
    silla = any(q["tipo"] in ("silla", "sillon") and math.hypot(q["caja"]["cx"] - b["cx"], q["caja"]["cy"] - b["cy"]) < max(a, g) + 0.30 for q in objs)
    return sorted(z for z, r in S if not silla or r > 0.50 and not 0.36 < z < 0.56)          # el asiento de una silla metida debajo no es una balda


def _tapado(o, objs):
    """¿hay una silla o una mesa delante del frente? Entonces lo que no se ve de abajo no es que falte"""
    b = o["caja"]; fr = o.get("frente") or "y0"; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); g = -1 if fr[1] == "0" else 1; n = (np.array([-s, c]) if fr[0] == "y" else np.array([c, s])) * g; h = (b["sy"] if fr[0] == "y" else b["sx"]) / 2; L = (b["sx"] if fr[0] == "y" else b["sy"]) / 2
    for q in objs:
        if q is o or q["tipo"] not in ("silla", "sillon", "sofa", "mesa", "cama", "planta"): continue
        d = np.array([q["caja"]["cx"] - b["cx"], q["caja"]["cy"] - b["cy"]]); r = min(q["caja"]["sx"], q["caja"]["sy"]) / 2; a = float(d @ n) - h - r; l = abs(float(d @ np.array([-n[1], n[0]])))
        if -0.2 < a < 0.35 and l < 0.75 * L: return True
    return False

CRUCE = {"equis": ["a table with an X shaped crossed stretcher joining its legs", "a table with diagonal crossbars between the legs"], "hache": ["a table with an H shaped stretcher between its legs", "a table with straight parallel bars between the legs"], "nada": ["a table with nothing between its legs"]}


VISTO = {"mesa": ["a wooden table", "a small side table", "a dining table with a tablecloth"], "mueble": ["a wooden cabinet", "a chest of drawers", "a sideboard"], "silla": ["a chair"], "tapado": ["a closed white door", "a plain wall", "a door panel close up", "a curtain", "a carpet"]}


def se_ve(o, F, nota):
    """(30 dic) las fotos donde el mueble sale de verdad: la puerta del comedor de 41392198, cerrada delante de la mesita, ponía la mitad de las fotos y la mitad de los votos. Si no queda ninguna, todas"""
    k = {"mesa": "mesa", "mesita": "mesa", "silla": "silla"}.get(o["tipo"], "mueble"); N = [nota(f, VISTO) for f in F]; S = [f for f, n in zip(F, N) if max(n[k], n["mueble"] if k == "mesa" else 0, n["mesa"] if k == "mueble" else 0) > n["tapado"]]; return S or F


def _notas(cams, o, X, C, abajo=False):
    """las notas de cada cosa en las fotos: del mueble entero y de su mitad de abajo"""
    import plantas, verificador
    F = [f[0].convert("RGB") for f in verificador.recortes(cams, o, X, n=6)]; F = se_ve(o, F, lambda f, C_: plantas._notas(verificador._siglip(), [f], C_))[:4]
    if not F: return None
    G = [f.crop((0, int(0.45 * f.height), f.width, f.height)) for f in F if f.height > 40]; a, b = plantas._notas(verificador._siglip(), F, C), plantas._notas(verificador._siglip(), G or F, C); return b if abajo else {k: (a[k] + b[k]) / 2 for k in C}


def forma(n):
    """la forma de la pata, si está clara"""
    k = max((k for k in n if k != "suelo"), key=n.get); return k if n[k] > 0.50 and n["suelo"] < 0.35 else None


def poner(t, objs, cams, X, N, notas=None):
    X, N = X.astype(float), N.astype(float); notas = notas or (lambda o, C, abajo=False: _notas(cams, o, X, C, abajo)); n = 0
    for o in objs:
        b = o["caja"]; no = o.get("nombre", o["tipo"])
        if b["z0"] > 0.20 or o.get("bajo_encimera") or o.get("de_cocina") or o.get("isla") or o.get("mostrador") or o.get("encastrado"): continue
        if o["tipo"] in ("mueble_bajo", "armario", "mesita") and b["z1"] < 1.45 and o.get("estilo") not in ("arcon",) and not o.get("patas") and (o.get("base") or {}).get("tipo") in (None, "suelo"):
            z = empieza(o, X, N)
            if z is None or not 0.085 <= z <= 0.36 or _tapado(o, objs): continue
            q = notas(o, PATA)
            if not q: continue
            k = forma(q) or ("rectas" if q["suelo"] < 0.20 else None); hu = [p for p in o.get("paneles") or [] if p["tipo"] == "hueco" and p["v0"] < 0.06]
            if k == "bola" and z > 0.18: k = "curvas" if q["curvas"] >= q["torneadas"] else "torneadas"      # una bola de más de un palmo no existe
            if hu and (k in (None, "rectas") or max(p["v1"] for p in hu) * (b["z1"] - b["z0"]) > z + 0.12): continue      # con libros abajo, lo que hay es un estante
            t.log(f"{no}: su frente empieza a {100 * z:.0f} cm del suelo; patas {', '.join(f'{a} {v:.2f}' for a, v in sorted(q.items(), key=lambda p: -p[1])[:3])}" + (f": de {100 * z:.0f} cm, {k}" if k else ""))
            if k: o["base"] = dict(tipo="pies", forma=k, alto=float(min(z, 0.30)), pie=0.05, por="nube"); n += 1
            if k and hu:                                                      # ese «estante abierto» era el aire entre las patas
                c_ = max(p["v1"] for p in hu); o["paneles"] = [dict(p, v0=max(0.0, (p["v0"] - c_) / (1 - c_)), v1=(p["v1"] - c_) / (1 - c_)) for p in o["paneles"] if p["v1"] > c_ + 0.02]
        elif o["tipo"] in ("mesa", "mesita") and o.get("estilo") in (None, "patas", "redonda", "cristal", "escritorio") and not o.get("cajones"):
            q = notas(o, PIE) if o.get("patas_que") in ("madera", "blancas", None) and o.get("estilo") in (None, "patas", "redonda") and o.get("tablero_que") != "mantel" and b["z1"] > 0.45 else None
            if q and q["garras"] > 0.85:
                if o.get("patas_que") != "madera": o["color_patas"] = [int(0.8 * v) for v in (o.get("color_tablero") or o["color"])[:3]]      # por el brillo del barniz las daba por blancas
                o["patas_forma"], o["patas_que"] = "garras", "madera"; o.pop("patas_estilo", None); n += 1; t.log(f"{no}: un pie en el centro con garras ({q['garras']:.2f})"); continue      # las de patas curvas se quedan en 0,72
            S = baldas(o, X, N, objs)
            if S and (o.get("estilo") == "redonda" or b["z1"] - b["z0"] < 0.3): S = []
            if S:
                q = notas(o, UNION); S = S if q and q["balda"] > 0.30 else []      # un cajón de plástico ahí debajo también mira hacia arriba
            if S: o["baldas"] = S; n += 1; t.log(f"{no}: con {len(S)} balda(s) debajo, a {', '.join(format(z, '.2f') for z in S)} m")
            if o.get("patas_que") in ("madera", "blancas", None) and o.get("patas_forma") in (None, "cuatro") and o.get("estilo") not in ("redonda", "escritorio"):
                q = notas(o, PATA); k = forma(q) if q else None
                if k in ("torneadas", "finas") or k in ("curvas",) and q[k] > 0.62 and o.get("tablero_que") != "mantel": o["patas_estilo"] = k; n += 1; t.log(f"{no}: patas {k} ({q[k]:.2f})")
                if not S and o.get("tablero_que") != "mantel" and o.get("patas_que") in ("madera", "blancas") and o.get("estilo") != "cristal":
                    q = notas(o, UNION)
                    if o.get("patas_estilo") == "torneadas": q = notas(o, UNION, True) or q      # las de alas, con sus patas torneadas, casi siempre los llevan
                    if q and q["travesano"] > 0.40 and q["travesano"] > q["balda"]: 
                        e_ = notas(o, CRUCE, True) or {}; o["patas_travesano"] = "aspa" if e_.get("equis", 0) > e_.get("hache", 0) + 0.05 else "todo"; n += 1; t.log(f"{no}: con travesaños entre las patas ({q['travesano']:.2f}), {'en aspa' if o['patas_travesano'] == 'aspa' else 'en hache'} ({e_.get('equis', 0):.2f} y {e_.get('hache', 0):.2f})")
    G = {}                                                                    # las sillas del mismo juego votan juntas: a una suelta la tapa la mesa
    for o in objs:
        if o["tipo"] == "silla" and o.get("estilo") == "clasica": q = notas(o, SILLA, True); G.setdefault(o["estilo"], []).append((o, q)) if q else None
    for S in G.values():
        m = float(np.mean([q["curvas"] for _, q in S]))
        if m > 0.75:
            for o, _ in S: o["patas_estilo"] = "curvas"
            n += len(S); t.log(f"{len(S)} sillas con las patas de delante curvas ({m:.2f})")
    return n
