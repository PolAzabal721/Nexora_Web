# Etapa 5: texturas reales (paredes, suelo, techo y caras de cada mueble) y escena.json para Blender
import os, math, json
import numpy as np
from PIL import Image
from comun import CFG
import a_salvo
import geometria as g

CAJA = ("mueble_bajo", "armario", "electrodomestico", "otro", "estanteria", "alfombra", "cuadro", "puerta")


def guardar(t, nombre, img):
    os.makedirs(t.ruta("texturas"), exist_ok=True)
    Image.fromarray(img).save(t.ruta("texturas", nombre), quality=90)
    return nombre


def caras_objeto(b):
    """caras de la caja de un mueble en coordenadas del mundo: nombre -> (origen, eje_u, eje_v, ancho, alto, normal)"""
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"])
    ux = np.array([c, s, 0.0]); uy = np.array([-s, c, 0.0]); up = np.array([0, 0, 1.0])
    C = np.array([b["cx"], b["cy"], 0.0]); ex, ey = b["sx"] / 2, b["sy"] / 2; z0, z1 = b["z0"], b["z1"]; al = z1 - z0
    P = lambda a, bb, z: C + a * ux + bb * uy + z * up
    return {
        "y0": (P(-ex, -ey, z0), ux, up, 2 * ex, al, -uy),
        "y1": (P(ex, ey, z0), -ux, up, 2 * ex, al, uy),
        "x0": (P(-ex, ey, z0), -uy, up, 2 * ey, al, -ux),
        "x1": (P(ex, -ey, z0), uy, up, 2 * ey, al, ux),
        "arriba": (P(-ex, -ey, z1), ux, uy, 2 * ex, 2 * ey, up),
    }


def puntos_de_grabacion(t, cams, med):
    CFG.setdefault("punto_alto", 1.5)
    """centros donde se grabó girando: un punto por vídeo si la cámara apenas se movió; si no, hasta 3 por k-medias"""
    from scipy.cluster.vq import kmeans2
    por = {}
    for c in cams:
        por.setdefault(c.nombre.split("/")[0], []).append(c.C)
    pts = []
    for k, L in por.items():
        L = np.array(L)
        if L[:, :2].std(0).max() < 0.4:
            pts.append(L.mean(0))
        else:
            n = int(min(3, max(1, round(np.ptp(L[:, :2], 0).max() / 1.5))))
            cen, _ = kmeans2(L, n, seed=1, minit="++"); pts += list(cen)
    B = med["caja"]; out = []
    for p in pts:
        p = np.array(p, float)
        p[0] = np.clip(p[0], B["x0"] + 0.3, B["x1"] - 0.3); p[1] = np.clip(p[1], B["y0"] + 0.3, B["y1"] - 0.3); p[2] = np.clip(p[2], 1.1, med["alto"] - 0.4)
        # (salón de Pol: «desde una vista la casa parece más pequeña que desde otra») las cámaras iban de 1,39 a 1,70 m de alto;
        # desde más arriba la habitación se ve más pequeña. Todas a la misma altura, la de los ojos
        if CFG.get("punto_alto"): p[2] = min(float(CFG["punto_alto"]), med["alto"] - 0.4)
        if all(np.linalg.norm(p[:2] - q[:2]) > 0.5 for q in out):
            out.append(p)
    return [dict(pos=[float(v) for v in p]) for p in out[:5]]


def sacar_de_la_pared(t, objs, M, tipos, tope):
    """(25 dic, Pol: la mesa de la esquina) los armarios ya se ajustaban a la pared; las mesas, los sillones y las lámparas de pie se quedaban metidos en ella (once de veinte casas): al pupitre no se le veía la repisa de los lápices → cuántos ha movido"""
    import habitacion as hb
    n = 0
    for o in objs:
        if o["tipo"] not in tipos or o["caja"]["z0"] > 0.9 or o.get("en_pared"): continue
        b = dict(o["caja"]); k = hb.meter(b, M)
        if not 0.02 < k: continue
        if k > tope: t.log(f"{o.get('nombre')}: se mete {k:.2f} m en la pared: es demasiado, se deja"); continue
        o["caja"].update(b); n += 1; t.log(f"{o.get('nombre')}: se metía en la pared, {k:.2f} m hacia dentro de la habitación")
    return n


def ordenar_sillas(t, objs, mesas, B):
    meter = float(CFG.get("silla_bajo_mesa", 0.12)); nid = max(o["id"] for o in objs) + 1
    for m_ in mesas:
        mb = m_["caja"]; cm, sm = math.cos(mb["yaw"]), math.sin(mb["yaw"]); ax, ay = np.array([cm, sm]), np.array([-sm, cm])
        ex, ey = mb["sx"] / 2, mb["sy"] / 2; cen = np.array([mb["cx"], mb["cy"]])
        cerca = []
        for o in objs:
            if o["tipo"] != "silla": continue
            d = np.array([o["caja"]["cx"], o["caja"]["cy"]]) - cen; lx, ly = d @ ax, d @ ay
            hueco = max(abs(lx) - ex, abs(ly) - ey, 0.0)   # distancia del centro de la silla al borde de la mesa
            if hueco < float(CFG.get("sillas_ordenar_dist", 1.0)): cerca.append((o, lx, ly))
        if not cerca: continue
        h = float(np.median([max(o["caja"]["sx"], o["caja"]["sy"]) for o, _, _ in cerca])) / 2
        lados = {}   # lado: "+x" "-x" "+y" "-y" (en ejes de la mesa)
        for o, lx, ly in cerca:
            k = ("+x" if lx > 0 else "-x") if abs(lx) - ex > abs(ly) - ey else ("+y" if ly > 0 else "-y")
            lados.setdefault(k, []).append((o, lx, ly))
        # completar hasta 4 (opción): en los lados largos, si cabe
        if CFG.get("sillas_completar", False) and len(cerca) < 4:
            largos = ("+x", "-x") if ey > ex else ("+y", "-y")
            plantilla = cerca[0][0]
            while sum(len(v) for v in lados.values()) < 4:
                lado = min(largos, key=lambda k: len(lados.get(k, [])))
                o2 = json.loads(json.dumps(plantilla)); o2["id"] = nid; nid += 1; o2["clonada"] = True
                lados.setdefault(lado, []).append((o2, 0.0, 0.0))
        quitar = []
        for k, L in lados.items():
            eje_lado, normal = (ay, ax) if k[1] == "x" else (ax, ay)   # a lo largo del lado / hacia fuera
            sg = 1.0 if k[0] == "+" else -1.0
            largo = 2 * (ey if k[1] == "x" else ex); medio = (ex if k[1] == "x" else ey)
            L.sort(key=lambda r: r[2] if k[1] == "x" else r[1])
            n = len(L)
            for i, (o, _, _) in enumerate(L):
                pos = (i + 0.5) / n * largo - largo / 2 if n > 1 or largo > 1.2 else 0.0
                if n == 1: pos = 0.0
                p = cen + normal * sg * (medio + h - meter) + eje_lado * pos
                # ¿cabe? (paredes y otros muebles), sobre todo para las clonadas
                dentro = B["x0"] + h < p[0] < B["x1"] - h and B["y0"] + h < p[1] < B["y1"] - h
                if B.get("muros"):
                    import habitacion as hb
                    dentro = hb.distancia(p, B["muros"]) > h
                choca = any(q is not o and q["tipo"] not in ("silla", "mesa", "mesita", "lampara_techo", "alfombra", "cortina")
                            and abs(q["caja"]["cx"] - p[0]) < q["caja"]["sx"] / 2 + h * 0.6 and abs(q["caja"]["cy"] - p[1]) < q["caja"]["sy"] / 2 + h * 0.6
                            for q in objs)
                if o.get("clonada") and (not dentro or choca): quitar.append(o); continue
                o["caja"]["cx"], o["caja"]["cy"] = float(p[0]), float(p[1])
                if o.get("clonada") and o not in objs: objs.append(o)
        n_cl = sum(1 for o in objs if o.get("clonada"))
        t.log(f"sillas ordenadas alrededor de la mesa: {sum(len(v) for v in lados.values()) - len(quitar)}" + (f" ({n_cl} clonadas)" if n_cl else ""))
    return objs


def respaldo(X, b, centro):
    """hacia dónde cae el respaldo de una silla suelta (vector en planta): por los puntos entre 50 y 95 cm de alto; si no se ven, de espaldas a la pared más cercana al centro"""
    c, s_ = math.cos(b["yaw"]), math.sin(b["yaw"]); d = X[:, :2] - [b["cx"], b["cy"]]; m = (np.abs(d @ [c, s_]) < b["sx"] / 2 + 0.12) & (np.abs(d @ [-s_, c]) < b["sy"] / 2 + 0.12) & (X[:, 2] > 0.5) & (X[:, 2] < 0.95)
    if m.sum() >= 150:
        v = np.median(d[m], 0); n = float(np.hypot(*v))
        if n > 0.10: return v / n
    v = np.array([b["cx"] - centro[0], b["cy"] - centro[1]]); n = float(np.hypot(*v)); return v / n if n > 0.3 and b["z1"] < 0.74 else None


def un_solo_mueble(t, o, corte, L, med):
    """(23 dic noche) ¿hay una puerta o un cajón que cruza el corte (≥ 8 cm a cada lado)? Entonces es un mueble con cosas encima, no dos muebles"""
    try:
        import etapa_detalle as ed
        cams = g.camaras(t); fr = ed.cara_frente(o["caja"], med["caja"]); c = g.cara(o["caja"], fr); img, cob = g.textura_nitida(cams, *c[:5], normal=c[5], px_m=300)
        if cob < 0.4: return False
        W = float(c[3]) if np.isscalar(c[3]) else L; b = o["caja"]; e = np.array([math.cos(b["yaw"]), math.sin(b["yaw"])]) if b["sx"] >= b["sy"] else np.array([-math.sin(b["yaw"]), math.cos(b["yaw"])])
        if abs(W - L) > 0.05: return False                                    # el frente es el lado corto: no se puede comprobar
        u = corte if float(np.array(c[1])[:2] @ e) > 0 else L - corte; m = 0.08
        return any(("drawer" in k or "door" in k) and v > 0.3 and a_ * L < u - m and z_ * L > u + m and (z_ - a_) * L > 0.25 for k, v, a_, z_, _0, _1 in ed.cajas_en_frente(Image.fromarray(img)))
    except Exception as e_:
        t.log(f"corte sin comprobar: {e_}"); return False


def frente_entero(X, b, corte, L, h1, h2):
    """(30 dic, Pol: «el armario con cristal, con los reflejos, no lo coge bien») En un espejo casi no hay puntos, y un armario de 1,80 con tres puertas de espejo se partía en uno estrecho y alto y otro bajo. Si en la mitad «baja», por encima de donde se corta,
    el frente sigue teniendo puntos como por debajo, es un solo mueble. De los partidos hasta hoy que Apple midió, todos eran de una pieza"""
    c, s_ = math.cos(b["yaw"]), math.sin(b["yaw"]); e = np.array([c, s_]) if b["sx"] >= b["sy"] else np.array([-s_, c]); n = np.array([-e[1], e[0]]); d = X[:, :2] - [b["cx"], b["cy"]]; u, w, F = d @ e + L / 2, d @ n, min(b["sx"], b["sy"]) / 2
    lo, hi = min(h1, h2), max(h1, h2); a0, a1 = (0.0, corte) if h1 < h2 else (corte, L); R = []
    def lleno(sg, z0, z1):
        eu, ez = np.arange(a0, a1 + 0.01, 0.1), np.arange(z0, z1 + 0.01, 0.1)
        if len(eu) < 2 or len(ez) < 2: return 0.0
        m = (np.abs(w * sg - F) < 0.10) & (u > a0) & (u < a1) & (X[:, 2] > z0) & (X[:, 2] < z1); return float((np.histogram2d(X[m, 2], u[m], bins=[ez, eu])[0] >= 6).mean())
    for sg in (1, -1): R.append((lleno(sg, 0.15, max(0.36, lo - 0.04)), lleno(sg, lo + 0.12, hi)))
    ab, ar = max(R); return ab > 0.35 and ar >= 0.30 and ar >= 0.5 * ab      # el lado que se ve por debajo es el frente (el de atrás, contra la pared, lo tapa él mismo)


def partir_escalonados(t, objs, med=None):
    """(11 dic, Pol: «los muebles se ven apilados, con cosas encima raras») un mueble de pared con dos alturas (el de Pol: una
    parte baja de 0,85 m con marcos encima y otra alta de 1,2 m) salía como UNA caja de 1,2 m, y su cara delantera llevaba los
    marcos pintados. Se mide la altura de la tapa (puntos mirando arriba) a tramos de 10 cm a lo largo del mueble; si hay dos
    tramos seguidos con más de 25 cm de diferencia, se parte en dos cajas. Solo para el dibujo: objetos.json no cambia."""
    try:
        cj = np.load(t.ruta("nube.npz")); X = cj["xyz"]; N = cj["n"]; IX = np.load(t.ruta("objetos_idx.npz"))
    except Exception: return objs
    nid = max([o["id"] for o in objs] + [0]) + 1; nuevos = []
    for o in objs:
        b = o["caja"]
        if o["tipo"] not in ("armario", "mueble_bajo") or o.get("colgado") or max(b["sx"], b["sy"]) < 0.8 or str(o["id"]) not in IX.files:
            nuevos.append(o); continue
        P = X[IX[str(o["id"])]]; Nn = N[IX[str(o["id"])]]
        c, s_ = math.cos(b["yaw"]), math.sin(b["yaw"]); eje = np.array([c, s_]) if b["sx"] >= b["sy"] else np.array([-s_, c])
        L = max(b["sx"], b["sy"]); u = (P[:, :2] - [b["cx"], b["cy"]]) @ eje
        arr = Nn[:, 2] > 0.85; tramos = []
        for k in range(int(L / 0.1)):
            q = arr & (u >= -L / 2 + k * 0.1) & (u < -L / 2 + (k + 1) * 0.1) & (P[:, 2] > 0.3)
            tramos.append(float(np.percentile(P[q, 2], 70)) if q.sum() > 15 else np.nan)   # la tapa (lo plano de arriba)
        T_ = np.array(tramos); ok = ~np.isnan(T_)
        if ok.sum() < 5: nuevos.append(o); continue
        # mejor corte: el que separa dos tramos de alturas muy distintas
        mejor = None
        for k in range(2, len(T_) - 2):
            a_, b_ = T_[:k][ok[:k]], T_[k:][ok[k:]]
            if len(a_) < 2 or len(b_) < 2: continue   # (tramos de 20 cm como mínimo)
            dif = abs(np.median(a_) - np.median(b_))
            # (12 dic, prueba sintética) con «la mayor diferencia de medianas» empataban muchos cortes (el lado largo tiene la
            # misma mediana aunque le sobren tramos del otro) y ganaba el primero: el corte salía a 20 cm del borde. Entre los
            # cortes con escalón suficiente gana el que mejor explica las alturas (menor suma de desvíos a cada mediana)
            coste = float(np.abs(a_ - np.median(a_)).sum() + np.abs(b_ - np.median(b_)).sum())
            if dif > float(CFG.get("escalon_min", 0.12)) and (mejor is None or coste < mejor[4] - 1e-9):
                mejor = (k, dif, float(np.median(a_)), float(np.median(b_)), coste)
        if mejor is None: nuevos.append(o); continue
        k, dif, h1, h2, _ = mejor; corte = -L / 2 + k * 0.1
        if CFG.get("frente_entero", True) and frente_entero(X, b, corte + L / 2, L, h1, h2): nuevos.append(o); t.log(f"{o.get('nombre')}: no se parte ({h1:.2f} y {h2:.2f} m): el frente sigue hasta arriba"); continue
        if med and CFG.get("partir_con_foto", True) and un_solo_mueble(t, o, corte + L / 2, L, med):   # lo alto es algo apoyado encima (un equipo de música, cajas…)
            o = json.loads(json.dumps(o)); o["caja"]["z1"] = float(min(b["z1"], min(h1, h2) + 0.02)); nuevos.append(o); t.log(f"{o.get('nombre')}: no se parte, un mismo frente cruza el corte; alto {o['caja']['z1']:.2f} m"); continue
        for (ua, ub, hz, idn) in ((-L / 2, corte, h1, o["id"]), (corte, L / 2, h2, nid)):
            o2 = json.loads(json.dumps(o)); o2["id"] = idn; cb = o2["caja"]; cen = np.array([b["cx"], b["cy"]]) + eje * (ua + ub) / 2
            cb["cx"], cb["cy"] = float(cen[0]), float(cen[1])
            if b["sx"] >= b["sy"]: cb["sx"] = float(ub - ua)
            else: cb["sy"] = float(ub - ua)
            cb["z1"] = float(min(b["z1"], hz + 0.02)); o2["tipo"] = "armario" if hz > 1.0 else "mueble_bajo"
            nuevos.append(o2)
        t.log(f"mueble partido en dos alturas: {h1:.2f} m y {h2:.2f} m (corte a {corte + L / 2:.2f} m)"); nid += 1
    return nuevos


def con_lo_medido(t, objs):
    """(1 ene, Pol) lo que solo se sabe con cada mueble ya en su sitio: el largo de verdad de muebles y sofás → los muebles"""
    try: z_ = np.load(t.ruta("nube.npz")); X = z_["xyz"].astype(float)
    except Exception: return objs
    try: t.escribir("objetos_medio.json", [dict(id=o["id"], tipo=o["tipo"], nombre=o.get("nombre"), estilo=o.get("estilo"), partes=o.get("partes"), caja={k: float(v) for k, v in o["caja"].items()}) for o in objs])      # lo que de verdad entra en estas reglas, para medirlas
    except Exception: pass
    import enteros
    for que, f in (("muebles_enteros", lambda o: enteros.poner(t, o, X, z_["rgb"], z_["n"].astype(float))), ("sofas_enteros", lambda o: enteros.sofas(t, o, X, z_["rgb"]) * 0 or o)):
        if not CFG.get(que, True): continue
        try: objs = f(objs)
        except Exception as e_: t.log(f"{que}: {type(e_).__name__} {e_}")
    return objs


CRUDO = {}
SIN_MURO = {"cortina", "alfombra", "lampara_techo", "lampara_pie", "radiador", "planta", "cuadro", "escalera", "puerta", "otro", "descartar", "silla", "sillon", "mesa", "mesita", "tele"}   # estos no dicen dónde está la pared


@a_salvo.pasos
def ejecutar(t):
    CRUDO.clear()
    med = t.leer("medidas.json"); objs = t.leer("objetos.json", [])
    if CFG.get("partir_escalonados", True): objs = partir_escalonados(t, objs, med)
    if CFG.get("alturas_medidas", True):                                      # (24 dic, Pol) dónde empieza y dónde acaba de verdad cada mueble: la caja del detector se lleva lo que hay encima
        try:
            import alturas
            z_ = np.load(t.ruta("nube.npz")); alturas.corregir(t, objs, z_["xyz"], z_["n"] if "n" in z_.files else None, med["alto"])
        except Exception as e_: t.log(f"alturas: {e_}")
    if CFG.get("sofa_en_ele", True):                                          # (1 ene, Pol) el sofá en L salía en tres piezas
        try:
            import enteros, sofas
            z_ = np.load(t.ruta("nube.npz")); objs = sofas.salientes_pronto(t, enteros.asientos_en_linea(t, objs, z_["xyz"].astype(float), z_["rgb"]), z_["xyz"].astype(float))
        except Exception as e_: t.log(f"sofá en L: {type(e_).__name__} {e_}")
    if CFG.get("mesas_de_comer", True):
        try:
            import sillas
            sillas.mesas_de_comer(t, objs)
        except Exception as e_: t.log(f"mesas de comer: {type(e_).__name__} {e_}")
    for o in objs: o["caja_vista"] = dict(o["caja"])                          # (24 dic) dónde se vio: luego las sillas se ordenan alrededor de la mesa y sus fotos ya no caerían en su sitio
    B = med["caja"]; H = med["alto"]; cams = g.camaras(t); MU = None; VA = {}; RI_ = []; LUZ_ = None
    if CFG.get("luz_de_la_casa", True):                                       # (25 dic) un dormitorio de noche salía entero naranja: las fotos se corrigen antes de mirar ningún color
        try:
            import luz
            LUZ_ = luz.poner(t, objs, cams, H)
        except Exception as e_:
            import traceback; t.log("luz de la casa: " + traceback.format_exc())
    if CFG.get("segunda_opinion", True) and CFG.get("menudo", True):         # (25 dic) sillas y armarios que no están
        try:
            import segunda_opinion
            f_ = segunda_opinion.inventados(t, objs, cams)
            if f_: objs = [o for o in objs if not any(o is q for q in f_)]
        except Exception as e_: t.log(f"segunda opinión: {type(e_).__name__} {e_}")
    if CFG.get("planta_real", True):                                         # (24 dic) la forma y el tamaño de verdad; la caja de medidas.json es más grande a propósito (para detectar)
        try:
            import habitacion as hb
            z_ = np.load(t.ruta("nube.npz"))
            if CFG.get("cortar_por_la_pared", True):                          # (24 dic) sofás, camas y mesas medidos de más, que atraviesan la pared que se ve por encima de ellos: 7 de 7 quedan más cerca de lo que midió Apple. Con los armarios no: el plano de encima es el armario alto
                for o in objs:
                    if o["tipo"] not in ("sofa", "sillon", "cama", "mesa", "mesita"): continue
                    q_ = hb.tras_la_pared(z_["xyz"].astype(float), z_["n"] if "n" in z_.files else None, o["caja"], [c.C for c in cams], H)
                    if q_: t.log(f"{o.get('nombre')}: atravesaba la pared, {o['caja']['sx']:.2f} × {o['caja']['sy']:.2f} → {q_['sx']:.2f} × {q_['sy']:.2f} m"); o["caja"].update(q_)
            if CFG.get("rincones", True):
                import cocina
                RI_ = cocina.rincones(objs, z_["xyz"], z_["n"])
                if RI_: t.log("rincones de cocina: " + ", ".join(f"{q['sx']:.2f} × {q['sy']:.2f} m (encimera vista {q['visto']:.0%})" for q in RI_))
            PL = hb.planta(z_["xyz"], z_["n"], cams, B, H, [o["caja"] for o in objs if o["tipo"] not in SIN_MURO] + RI_)
            if PL and CFG.get("bloques_de_pared", True):                     # (1 ene, Pol) el bloque macizo entre el salón y la cocina: salía suelta su puerta, como una nevera
                try: PL = hb.bloques(PL, [o["caja"] for o in objs if o["tipo"] not in SIN_MURO], dice=t.log)
                except Exception as e_: t.log(f"bloques de pared: {type(e_).__name__} {e_}")
            if PL and PL["calidad"]["area"] > 1.5 and PL["calidad"]["camara"] > 0.3:
                W_ = hb.muros(PL); NU_ = []
                if CFG.get("salientes_mueble", True):                         # (24 dic) una columna de cocina o un armario empotrado no son un pilar
                    try:
                        import salientes, etapa_detalle
                        W_, NU_ = salientes.tratar(t, W_, objs, cams, z_["xyz"], H, etapa_detalle.cajas_en_frente, PL.get("macizos") or ())
                    except Exception as e_:
                        import traceback; t.log("salientes: " + traceback.format_exc())
                if CFG.get("paredes_diagonales", True):                      # (29 dic) chaflanes y habitaciones torcidas
                    try:
                        import diagonales
                        Q_ = diagonales.planta([w["a"] for w in W_], z_["xyz"].astype(float), z_["n"].astype(float), H, np.array([c.C for c in cams]), t.log)
                        if Q_: W_ = hb.muros_de(Q_); PL["calidad"]["area"] = abs(diagonales.area(Q_))
                    except Exception as e_:
                        import traceback; t.log("diagonales: " + traceback.format_exc())
                if CFG.get("miradores", True):                                # (1 ene, Pol) la ventana que sale con los lados inclinados
                    try:
                        import miradores, diagonales
                        Q_ = miradores.planta([w["a"] for w in W_], z_["xyz"].astype(float), z_["n"].astype(float), H, t.log)
                        if Q_: W_ = hb.muros_de(Q_); PL["calidad"]["area"] = abs(diagonales.area(Q_))
                    except Exception as e_: t.log(f"miradores: {type(e_).__name__} {e_}")
                if CFG.get("detras_del_mueble", True):                        # (29 dic) una esquina en mitad de la tele y de su mesa
                    try:
                        import detras_del_mueble, diagonales
                        Q_ = detras_del_mueble.planta([w["a"] for w in W_], objs, z_["xyz"].astype(float), z_["n"].astype(float), H, t.log)
                        if Q_: W_ = hb.muros_de(Q_); PL["calidad"]["area"] = abs(diagonales.area(Q_))
                    except Exception as e_: t.log(f"detrás del mueble: {type(e_).__name__} {e_}")
                MU = [[*w["a"], *w["b"]] for w in W_]; VA = hb.vanos(PL, [w for w in W_ if not w.get("torcida")], H); por_ = hb.por_donde_entra(VA, W_, cams, H) if CFG.get("puerta_por_camara", True) else 0; vieja = dict(B)
                if CFG.get("pasos_a_la_vista", True):                         # (29 dic) y por donde la vista pasa
                    try:
                        import sitio
                        por_ += sitio.pasos(t, VA, W_, sitio.rayos(cams, 120), H, med.get("espejos"))
                    except Exception as e_: t.log(f"pasos a la vista: {type(e_).__name__} {e_}")
                xs, ys = [w["a"][0] for w in W_], [w["a"][1] for w in W_]
                B = dict(x0=min(xs), x1=max(xs), y0=min(ys), y1=max(ys), muros=MU); med = dict(med, caja=B, caja_deteccion=vieja, planta=[w["a"] for w in W_], ancho=B["x1"] - B["x0"], fondo=B["y1"] - B["y0"], area=PL["calidad"]["area"])
                fuera = [o for o in objs if hb._toca(PL, o["caja"], 0.15) < 0.35]; objs = [o for o in objs if not any(o is q for q in fuera)]
                fuera = [o for o in fuera if not any(o is q for q in NU_)]; objs += [o for o in NU_ if not any(o is q for q in objs)]
                t.mensaje(f"Planta real: {med['area']:.1f} m², {len(W_)} paredes, {sum(len(v) for v in VA.values())} pasos abiertos" + (f" ({por_} por donde entra o ve la cámara)" if por_ else "") + (f"; {len(fuera)} mueble(s) de otra habitación" if fuera else ""))
        except Exception as e_:
            import traceback; MU = None; B = med["caja"]; t.log("planta: " + traceback.format_exc())
    if CFG.get("hasta_el_suelo", True):                                       # (29 dic) antes de buscar bultos sin dueño: la mitad de abajo de un armario no es otro mueble
        try:
            import hasta_el_suelo, etapa_detalle as ed_
            z_ = np.load(t.ruta("nube.npz")); hasta_el_suelo.bajar(t, objs, z_["xyz"], z_["n"], lambda b: ed_.cara_frente(b, B))
        except Exception as e_: t.log(f"hasta el suelo: {type(e_).__name__} {e_}")
    if CFG.get("encimeras_vistas", True):                                     # (29 dic) la península o la vuelta de la cocina que ningún detector dijo
        try:
            import encimeras_vistas
            z_ = np.load(t.ruta("nube.npz")); encimeras_vistas.poner(t, objs, z_["xyz"], z_["n"], z_["rgb"])
        except Exception as e_: t.log(f"encimeras vistas: {type(e_).__name__} {e_}")
    if CFG.get("sin_dueno", True):                                            # (29 dic) los bultos que la cámara vio y ningún detector dijo
        try:
            import sitio, sin_dueno
            R_ = sitio.rayos(cams, 90)
            if CFG.get("puerta_atravesada", True) and len(R_[0]) > 5000: sitio.puertas_atravesadas(t, objs, R_)
            if CFG.get("cortina_detras", True): sitio.desde_detras(t, objs, cams)
            if len(R_[0]) > 5000: sitio.largo_de_sofa(t, objs, sitio.rayos(cams, 90, 60, 45)); sin_dueno.poner(t, objs, R_, cams, [((m_[0], m_[1]), (m_[2], m_[3])) for m_ in MU] if MU else [((B["x0"], B["y1"]), (B["x1"], B["y1"])), ((B["x1"], B["y1"]), (B["x1"], B["y0"])), ((B["x1"], B["y0"]), (B["x0"], B["y0"])), ((B["x0"], B["y0"]), (B["x0"], B["y1"]))], med.get("planta"), H, sin_dueno.PRONTO)
        except Exception as e_:
            import traceback; t.log("sin dueño: " + traceback.format_exc())
    if CFG.get("barras", True) and any(o["tipo"] == "mesa" and o["caja"]["z1"] > 0.92 for o in objs):      # (29 dic) la barra de un bar
        try:
            import barras
            z_ = np.load(t.ruta("nube.npz")); barras.poner(t, objs, z_["xyz"], z_["n"], z_["rgb"])
        except Exception as e_: t.log(f"barras: {type(e_).__name__} {e_}")
    if any(o["tipo"] == "inodoro" for o in objs):
        import etapa_objetos
        objs = etapa_objetos.arrimar_inodoros(t, objs, MU or [[B["x0"], B["y1"], B["x1"], B["y1"]], [B["x1"], B["y1"], B["x1"], B["y0"]], [B["x1"], B["y0"], B["x0"], B["y0"]], [B["x0"], B["y0"], B["x0"], B["y1"]]])
    if CFG.get("comprobar", True):                                            # (24 dic) escaleras, lámparas, radiadores y cortinas que las fotos dicen que no están
        try:
            import comprobar
            comprobar.objetos(t, objs, cams, menos=("lampara_pie",))          # (las lámparas de pie aún no tienen su medida buena)
        except Exception as e_: t.log(f"comprobar: {e_}")
    if CFG.get("cama_entera", True) and any(o["tipo"] == "cama" for o in objs):
        if CFG.get("cunas", True):                                            # (30 dic) una de 1,20 × 0,60 está entera: es una cuna
            try:
                import cunas
                cunas.marcar(t, objs, cams, np.load(t.ruta("nube.npz"))["xyz"])
            except Exception as e_: t.log(f"cunas: {type(e_).__name__} {e_}")
        try:
            import camas
            camas.completar(t, objs, np.load(t.ruta("nube.npz"))["xyz"], (lambda p: hb.distancia(p, MU) > 0.0) if MU else (lambda p: B["x0"] < p[0] < B["x1"] and B["y0"] < p[1] < B["y1"]), (lambda p: abs(hb.distancia(p, MU))) if MU else (lambda p: min(abs(p[0] - B["x0"]), abs(B["x1"] - p[0]), abs(p[1] - B["y0"]), abs(B["y1"] - p[1]))))
        except Exception as e_: t.log(f"cama entera: {e_}")
    X0, X1, Y0, Y1 = B["x0"], B["x1"], B["y0"], B["y1"]; dpared = (lambda q: hb.distancia(q, MU)) if MU else (lambda q: min(q[0] - X0, X1 - q[0], q[1] - Y0, Y1 - q[1]))
    up = np.array([0, 0, 1.0])
    # paredes (u de izquierda a derecha mirando desde dentro)
    defs = [("pared_n", (X0, Y1), (X1, Y1)), ("pared_e", (X1, Y1), (X1, Y0)), ("pared_s", (X1, Y0), (X0, Y0)), ("pared_o", (X0, Y0), (X0, Y1))]
    if MU: defs = [(w["nombre"], tuple(w["a"]), tuple(w["b"])) for w in W_]
    paredes = []
    for n, a, b in defs:
        a3 = np.array([a[0], a[1], 0.0]); b3 = np.array([b[0], b[1], 0.0]); L = np.linalg.norm(b3 - a3); eu = (b3 - a3) / L
        normal = np.cross(up, eu)   # (hacia fuera; textura_plano usa el valor absoluto)
        img, cob = g.textura_plano(cams, a3, eu, up, L, H, px_m=220, normal=normal)
        CRUDO[n + ".jpg"] = img.copy()   # sin limpiar: para medir la tele en la pared (refinar_tele)
        img = limpiar_detras(img, tapado_en_pared(objs + [dict(tipo="estorbo", caja=dict(e_, yaw=e_.get("yaw", 0.0))) for e_ in t.leer("estorbos.json", [])
                                                         if CFG.get("limpiar_estorbos", True) and e_["z1"] < 1.3], a, b, L), H, 220)   # quitar los "fantasmas" de los muebles en la foto de la pared
        if CFG.get("limpiar_escalera", True): img = limpiar_escalera(img, objs, a, b, L, 220)   # (el ladrillo ya sale como columna 3D; la barandilla y el pasamanos pintados salían dobles)
        paredes.append(dict(nombre=n, a=list(a), b=list(b), textura=guardar(t, n + ".jpg", img), cobertura=cob, vanos=VA.get(n, [])))
        t.mensaje(f"Textura {n}: {cob * 100:.0f} % vista")
    img, cob = g.textura_plano(cams, np.array([X0, Y0, 0.0]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), X1 - X0, Y1 - Y0, px_m=220, normal=up, solo_frontal=0.15)
    suelo = dict(textura=guardar(t, "suelo.jpg", img), cobertura=cob)
    # parche repetible del suelo: el trozo de 60 cm más visto, sin muebles encima y de color más uniforme
    parche = parche_suelo(img, g.ULTIMA_MASCARA, objs, X0, Y0, 220)
    if parche is not None:
        suelo["parche"] = guardar(t, "suelo_parche.jpg", parche); suelo["parche_m"] = 0.6
        # tarima de verdad (Poly Haven) con el color del suelo de las fotos. «auto» (por defecto): salvo que parezca baldosa
        color_ = [int(c) for c in np.median(parche.reshape(-1, 3), 0)]; modo_ = CFG.get("suelo_biblioteca", "auto")
        if modo_ is True or (modo_ == "auto" and parece_madera(color_)):
            suelo["color_biblioteca"] = color_
    img, cob = g.textura_plano(cams, np.array([X0, Y0, H]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), X1 - X0, Y1 - Y0, px_m=120, normal=-up, solo_frontal=0.1)
    techo = dict(textura=guardar(t, "techo.jpg", img) if cob > 0.4 else None, cobertura=cob)
    t.mensaje(f"Suelo {suelo['cobertura'] * 100:.0f} % visto, techo {cob * 100:.0f} %")
    # la tele: pantalla negra = sin puntos 3D. Se busca como rectángulo oscuro en la foto de la pared encima de cada mueble bajo
    for o in objs:   # (11 dic) la tele que sí sale del detector suele salir estrecha (solo el marco tiene puntos): se mide en la pared
        if o["tipo"] == "tele" and not o.get("desde_fotos") and CFG.get("refinar_tele", True):
            if (o.get("tele_levantada") or not refinar_tele(t, o, paredes, H)) and CFG.get("limpiar_tele", True): limpiar_tele_pared(t, o, paredes, H)
    if not any(o["tipo"] == "tele" for o in objs):
        try: teles = buscar_teles(t, objs, paredes, H)
        except Exception as e_: teles = []; t.log(f"teles en la pared: {type(e_).__name__} {e_}")      # (una casa no se queda sin dibujar por esto)
        for tv in teles:
            tv["id"] = max([o["id"] for o in objs] + [-1]) + 1; objs.append(tv)
            t.mensaje(f"Tele encontrada encima del mueble: {tv['caja']['sx']:.2f} m de ancho")
    # cortinas: del vídeo solo salen trozos (tela clara y translúcida). Se extienden por la pared mientras siga la tela
    # (a contraluz es mucho más clara que la pared) y van del suelo a la barra
    for o in objs:
        if o["tipo"] != "cortina": continue
        ampliar_cortina(t, o, paredes, H)
    if CFG.get("cortinas_unidas", True):
        n_ = unir_cortinas(objs)
        if n_: t.mensaje(f"Cortinas repetidas quitadas: {n_}")
    if CFG.get("fuera_de_la_pared", True) and MU: sacar_de_la_pared(t, objs, MU, ("mesa", "mesita", "sillon", "lampara_pie"), 0.45)      # (25 dic) antes de colocar las sillas
    # sillas: el respaldo (lado +y local de la plantilla) mirando hacia fuera de la mesa más cercana
    mesas = [o for o in objs if o["tipo"] in ("mesa", "mesita") and o["caja"]["z1"] >= 0.6 and max(o["caja"]["sx"], o["caja"]["sy"]) >= 0.6]   # (23 dic) solo mesas donde uno se sienta: las butacas junto a un velador o una mesa de centro no se arriman
    for o in objs:
        if o["tipo"] != "silla" or not mesas: continue
        b = o["caja"]; p = np.array([b["cx"], b["cy"]])
        m = min(mesas, key=lambda q: np.hypot(q["caja"]["cx"] - p[0], q["caja"]["cy"] - p[1]))["caja"]
        v = np.array([m["cx"], m["cy"]]) - p
        if abs(v[0]) > abs(v[1]): yaw = 0.0 if v[0] < 0 else math.pi   # +y local = lejos de la mesa
        else: yaw = -math.pi / 2 if v[1] < 0 else math.pi / 2
        uy = np.array([-math.sin(yaw), math.cos(yaw)])
        if uy @ v > 0: yaw += math.pi
        b["yaw"] = yaw; b["sx"] = b["sy"] = float(np.clip(max(b["sx"], b["sy"]), 0.42, 0.5))   # asiento cuadrado de silla
    # (salón de Pol: en la misma mesa salían sillas de dos tamaños y colores) las sillas de una mesa son del mismo juego:
    # mismo tamaño, alto y color (la mediana de todas)
    if CFG.get("sillas_iguales", True) and mesas:
        juegos = {}
        for o in objs:
            if o["tipo"] != "silla": continue
            b = o["caja"]; k = min(range(len(mesas)), key=lambda i: np.hypot(mesas[i]["caja"]["cx"] - b["cx"], mesas[i]["caja"]["cy"] - b["cy"]))
            if np.hypot(mesas[k]["caja"]["cx"] - b["cx"], mesas[k]["caja"]["cy"] - b["cy"]) < 1.6: juegos.setdefault(k, []).append(o)
        for js in juegos.values():
            if len(js) < 2: continue
            lado = float(np.median([o["caja"]["sx"] for o in js])); z1m = float(np.median([o["caja"]["z1"] for o in js]))
            colm = [int(v) for v in np.median([o["color"][:3] for o in js], 0)]
            for o in js:
                o["caja"]["sx"] = o["caja"]["sy"] = lado; o["caja"]["z0"] = 0.0; o["caja"]["z1"] = z1m; o["color"] = colm
    # (salón de Pol: «hay sillas que se meten dentro de la mesa») una silla no puede estar metida en el tablero: se saca hacia
    # fuera por el lado más cercano hasta que el asiento solo entre unos centímetros bajo la mesa
    if CFG.get("sillas_fuera_mesa", True) and mesas:
        meter = float(CFG.get("silla_bajo_mesa", 0.12))
        for o in objs:
            if o["tipo"] != "silla": continue
            b = o["caja"]; h = max(b["sx"], b["sy"]) / 2
            for m_ in mesas:
                mb = m_["caja"]; cm, sm = math.cos(mb["yaw"]), math.sin(mb["yaw"])
                d = np.array([b["cx"] - mb["cx"], b["cy"] - mb["cy"]]); lx, ly = d @ np.array([cm, sm]), d @ np.array([-sm, cm])
                ex, ey = mb["sx"] / 2, mb["sy"] / 2
                px, py = ex + h - meter - abs(lx), ey + h - meter - abs(ly)   # cuánto se mete por cada eje
                if px <= 0 or py <= 0: continue
                if px < py: lx = math.copysign(ex + h - meter, lx if lx else 1.0)
                else: ly = math.copysign(ey + h - meter, ly if ly else 1.0)
                b["cx"] = float(mb["cx"] + lx * cm - ly * sm); b["cy"] = float(mb["cy"] + lx * sm + ly * cm)
                t.log(f"silla sacada de debajo de la mesa: ({b['cx']:.2f}, {b['cy']:.2f})")
    # (Pol, 11 dic 23:48) las sillas a menos de 1 m de una mesa se ORDENAN alrededor: cada una en el lado de la mesa donde
    # está, repartidas por igual a lo largo de ese lado. Se ponen las que hay (3 → 3); con «sillas_completar» y solo 1-2
    # sillas, se clonan hasta 4 si el espacio hasta las paredes y los otros muebles lo permite.
    if CFG.get("sillas_ordenar", True) and mesas:
        objs[:] = ordenar_sillas(t, objs, mesas, B)
    # (Pol: «las sillas siguen») el respaldo se orienta con la MESA, no con la línea entre centros: si la silla está en un
    # lado largo de una mesa alargada, esa línea sale casi en diagonal y la silla quedaba mirando de lado (respaldo dentro)
    if mesas:
        for o in objs:
            if o["tipo"] != "silla": continue
            b = o["caja"]; p = np.array([b["cx"], b["cy"]])
            mb = min(mesas, key=lambda q: np.hypot(q["caja"]["cx"] - p[0], q["caja"]["cy"] - p[1]))["caja"]
            cm, sm = math.cos(mb["yaw"]), math.sin(mb["yaw"]); ax, ay = np.array([cm, sm]), np.array([-sm, cm])
            d = p - [mb["cx"], mb["cy"]]; lx, ly = d @ ax, d @ ay
            if max(abs(lx) - mb["sx"] / 2, abs(ly) - mb["sy"] / 2) > 1.0: continue   # lejos de la mesa: se orienta sola, abajo
            o["_en_mesa"] = True; fuera = ax * math.copysign(1, lx) if abs(lx) - mb["sx"] / 2 > abs(ly) - mb["sy"] / 2 else ay * math.copysign(1, ly)
            b["yaw"] = float(math.atan2(-fuera[0], fuera[1]))   # +y local (respaldo) = hacia fuera de la mesa
    sueltas = [o for o in objs if o["tipo"] == "silla" and not o.pop("_en_mesa", None)]
    if sueltas and CFG.get("respaldo_por_puntos", True):                      # (23 dic noche) butacas y sillas sueltas: el respaldo está donde hay puntos por encima del asiento
        Xs = np.load(t.ruta("nube.npz"))["xyz"]
        for o in sueltas:
            v = respaldo(Xs, o["caja"], (0.5 * (X0 + X1), 0.5 * (Y0 + Y1)))
            if v is not None:
                b = o["caja"]; L = float(np.clip((b["sx"] + b["sy"]) / 2, 0.42, 0.75)); b["sx"] = b["sy"] = L; b["yaw"] = float(math.atan2(-v[0], v[1])); o["_resp"] = True
    if CFG.get("rumbos", True):                                               # (24 dic) hacia dónde mira cada mueble, según sus fotos
        try:
            import orientacion
            n_ = orientacion.poner(t, objs, cams, np.load(t.ruta("nube.npz"))["xyz"]); t.log(f"rumbos por las fotos: {n_} muebles")
            if CFG.get("sillas_de_verdad", True): orientacion.sillas_de_verdad(t, objs, mesas)
            if CFG.get("meter_bien", True): orientacion.meter_bien(t, objs, dpared, np.load(t.ruta("nube.npz"))["xyz"])
        except Exception as e_:
            import traceback; t.log("rumbos: " + traceback.format_exc())
    if CFG.get("fuera_de_la_pared", True) and MU: sacar_de_la_pared(t, objs, MU, ("silla",), 0.25)
    objs[:] = con_lo_medido(t, objs)
    # lado de la pared de cada mueble (+1 = su +y local mira a la pared más cercana)
    for o in objs:
        b = o["caja"]; c, s_ = math.cos(b["yaw"]), math.sin(b["yaw"]); uy = np.array([-s_, c]); p = np.array([b["cx"], b["cy"]])
        o["detras"] = 1 if dpared(p + uy * (b["sy"] / 2 + 0.05)) < dpared(p - uy * (b["sy"] / 2 + 0.05)) else -1
        if o.pop("_resp", None): o["detras"] = 1
        ux = np.array([c, s_]); corto, med_ = (uy, b["sy"]) if b["sx"] >= b["sy"] else (ux, b["sx"])
        o["detras_corto"] = 1 if dpared(p + corto * (med_ / 2 + 0.05)) < dpared(p - corto * (med_ / 2 + 0.05)) else -1
    # escalera: la barandilla va en el lado que no toca pared
    for o in objs:
        if o["tipo"] != "escalera": continue
        b = o["caja"]; c, s_ = math.cos(b["yaw"]), math.sin(b["yaw"])
        corto = np.array([-s_, c]) if b["sx"] >= b["sy"] else np.array([c, s_])
        p = np.array([b["cx"], b["cy"]]); an = min(b["sx"], b["sy"]) / 2
        def libre(sg):
            return dpared(p + sg * corto * (an + 0.1))
        o["barandilla"] = 1 if libre(1) > libre(-1) else -1
    # muebles: caras con fotos reales
    for o in objs:
        b = o["caja"]; tx = {}
        caras = caras_objeto(b)
        quiero = list(caras) if o["tipo"] in CAJA else (["arriba"] if o["tipo"] in ("mesa", "mesita", "escalera", "cama") else [])
        if o["tipo"] in ("sofa", "sillon"):
            quiero = ["arriba"]
        for k in quiero:
            org, eu, ev, an, al, nor = caras[k]
            if an < 0.05 or al < 0.03:
                continue
            img, cob = g.textura_plano(cams, org, eu, ev, an, al, px_m=400, normal=nor, max_cams=8)
            if cob > 0.25:
                tx[k] = guardar(t, f"obj{o['id']}_{k}.jpg", img)
        if o["tipo"] == "escalera" and "arriba" in tx:
            im = Image.open(t.ruta("texturas", tx["arriba"])); w, h = im.size
            im.crop((w * 0.4, h * 0.4, w * 0.6, h * 0.6)).save(t.ruta("texturas", f"obj{o['id']}_parche.jpg"), quality=90)
            tx["parche"] = f"obj{o['id']}_parche.jpg"
        if o["tipo"] in ("sofa", "sillon") and "arriba" in tx:
            # parche central como tela que se repite
            im = Image.open(t.ruta("texturas", tx["arriba"])); w, h = im.size
            im.crop((w * 0.35, h * 0.35, w * 0.65, h * 0.65)).save(t.ruta("texturas", f"obj{o['id']}_tela.jpg"), quality=90)
            tx["tela"] = f"obj{o['id']}_tela.jpg"
            a_ = np.asarray(Image.open(t.ruta("texturas", tx["tela"])).convert("RGB")).astype(np.float32)
            o["tela_uniforme"] = bool(a_.std(axis=(0, 1)).mean() < 14)   # si salen cojines o mantas, mejor color liso
        if o["tipo"] in CAJA and "arriba" in tx:
            # la tapa vista desde arriba suele tener cosas encima (o el reflejo de la tele): color liso del borde delantero
            # el canto de la tapa se ve en lo alto de la cara delantera (franja de 2-3 cm)
            frente = "y0" if o.get("detras", 1) > 0 else "y1"
            if frente in tx:
                a_ = np.asarray(Image.open(t.ruta("texturas", tx[frente])).convert("RGB")).astype(np.float32)
                fr = a_[1:max(3, int(a_.shape[0] * 0.06))]
            else:
                a_ = np.asarray(Image.open(t.ruta("texturas", tx["arriba"])).convert("RGB")).astype(np.float32); fr = a_
            o["color_tapa"] = [int(v) for v in np.median(fr.reshape(-1, 3), 0)]
            del tx["arriba"]
        if o["tipo"] in ("mueble_bajo", "armario") and CFG.get("lados_lisos", True):
            # (Pol: «se integran mal») los costados casi no se ven en las fotos y salían con trozos estirados de otras cosas:
            # liso, del color del borde de la cara delantera
            frente = "y0" if o.get("detras", 1) > 0 else "y1"
            if frente in tx:
                a_ = np.asarray(Image.open(t.ruta("texturas", tx[frente])).convert("RGB")).astype(np.float32)
                w_ = max(2, int(a_.shape[1] * 0.04)); bor = np.concatenate([a_[:, :w_], a_[:, -w_:]], 1)
                o["color_lados"] = [int(v) for v in np.median(bor.reshape(-1, 3), 0)]
                for k_ in ("x0", "x1"): tx.pop(k_, None)
        if o["tipo"] in ("mueble_bajo", "armario") and o.get("color_lados") and CFG.get("bordes_fundidos", True):
            frente = "y0" if o.get("detras", 1) > 0 else "y1"
            f_ = sin_lo_de_encima(np.asarray(Image.open(t.ruta("texturas", tx[frente])).convert("RGB")))
            tx[frente] = guardar(t, f"obj{o['id']}_{frente}.jpg", f_)
            ct = o.get("color_tapa")
            if ct and max(ct) - min(ct) > 22: ct = None   # madera: la tapa ya lleva veta de roble (constructor)
            det = o.get("detras", 1)
            for k_, im_ in costados_y_tapa(f_, b["sy"], o["color_lados"], ct, det).items():
                tx[k_] = guardar(t, f"obj{o['id']}_{k_}.jpg", im_)
        o["texturas"] = tx
        if o["tipo"] in ("sofa", "sillon") and "respaldo" not in o:
            c, s = math.cos(b["yaw"]), math.sin(b["yaw"])
            uy = np.array([-s, c])
            def dist_pared(d):
                p = np.array([b["cx"], b["cy"]]); best = 9
                if MU: return hb.rayo(p, d, MU)
                for lim, k, sg in ((X0, 0, -1), (X1, 0, 1), (Y0, 1, -1), (Y1, 1, 1)):
                    if abs(d[k]) > 0.5 and np.sign(d[k]) == sg: best = min(best, abs((lim - p[k]) / d[k]))
                return best
            o["respaldo"] = 1 if dist_pared(uy) < dist_pared(-uy) else -1; o["respaldo_por"] = "pared"      # de momento: si está en medio de la sala no vale; lo miran sofas.orientar (los puntos altos) y sofas.por_fotos
    puntos = puntos_de_grabacion(t, cams, med)
    if MU: puntos = [q for q in puntos if hb.distancia(q["pos"], MU) > 0.25] or [dict(pos=[*max(((c.C[0], c.C[1]) for c in cams), key=lambda c: hb.distancia(c, MU)), puntos[0]["pos"][2] if puntos else 1.5])]
    import biblioteca
    try: biblioteca.preparar()
    except Exception as e_: t.log(f"biblioteca: {e_}")
    esc = dict(biblioteca=os.path.join(biblioteca.CARPETA, "indice.json"), medidas=med, paredes=paredes, suelo=suelo, techo=techo, objetos=objs, puntos=puntos,
               render=dict(ancho=int(CFG.get("ancho_render", 8192)), muestras=int(CFG.get("muestras_render", 64)), exposicion=-1.0))
    if LUZ_: esc["luz_fotos"] = LUZ_
    if CFG.get("techo_inclinado", True):                                      # (25 dic) buhardillas y techos a dos aguas: se dibujaban planos
        try:
            import buhardilla
            z_ = np.load(t.ruta("nube.npz")); buhardilla.poner(t, esc, z_["xyz"], z_["n"], z_["rgb"])
            for q in puntos:                                                  # las cámaras de 360, por debajo del techo
                h_ = buhardilla.alto_en(esc["techo_inclinado"], *q["pos"][:2]) if esc.get("techo_inclinado") else None
                if h_: q["pos"][2] = float(min(q["pos"][2], max(1.0, h_ - 0.25)))
        except Exception as e_: t.log(f"techo inclinado: {e_}")
    if CFG.get("detalle", True):   # (23 dic) juntas, estilos, camas, ventanas, puertas, cuadros y paredes lisas
        import etapa_detalle
        if RI_: esc["_rincones"] = RI_
        try: etapa_detalle.ejecutar(t, esc, cams, CRUDO)
        except Exception as e_:
            import traceback; t.log("detalle: " + traceback.format_exc())
            esc.pop("_luz", None); esc["techo"].pop("_medido", None); esc.pop("_rincones", None)
            for o in objs: o.pop("_gan", None)   # si algo falla, la escena se guarda igual
    if CFG.get("fantasmas", True):                                            # (1 ene, Pol) la silla que se movió mientras se grababa salía dos veces. Aquí, con cada silla en su sitio final: con las cajas del detector quitaba cuatro buenas
        try: import fantasmas; objs[:] = fantasmas.quitar(t, objs, np.load(t.ruta("nube.npz"))["xyz"].astype(float)); esc["objetos"] = objs
        except Exception as e_: t.log(f"fantasmas: {type(e_).__name__} {e_}")
    t.escribir("escena.json", esc); t.escribir("objetos.json", objs)
    t.mensaje(f"Escena lista: {len(objs)} muebles, {len(puntos)} puntos de vista 360")
    return esc

def buscar_teles(t, objs, paredes, H, px_m=220):
    from scipy import ndimage
    out = []
    for o in objs:
        if o["tipo"] not in ("mueble_bajo", "mesita") or o["caja"]["z1"] > 1.0: continue
        b = o["caja"]; p = np.array([b["cx"], b["cy"]])
        mejor = None
        for w in paredes:
            a = np.array(w["a"]); e = np.array(w["b"]) - a; L = np.linalg.norm(e); eu = e / L; nor = np.array([eu[1], -eu[0]])   # hacia dentro (las paredes van en sentido horario)
            d = float((p - a) @ nor)
            if 0 < d < 0.9 and (mejor is None or d < mejor[0]): mejor = (d, w, a, eu, nor, L)
        if mejor is None: continue
        d, w, a, eu, nor, L = mejor
        img = np.asarray(Image.open(t.ruta("texturas", w["textura"])).convert("L")).astype(np.float32)
        hh = img.shape[0]
        c, s_ = math.cos(b["yaw"]), math.sin(b["yaw"]); ex, ey = b["sx"] / 2, b["sy"] / 2
        us = [float((np.array([b["cx"], b["cy"]]) + sx * ex * np.array([c, s_]) + sy * ey * np.array([-s_, c]) - a) @ eu) for sx in (-1, 1) for sy in (-1, 1)]
        u0, u1 = max(0, min(us)), min(L, max(us)); z0, z1 = max(0.05, b["z1"] - 0.15), min(H - 0.1, b["z1"] + 1.4)
        c0, c1 = int(u0 * px_m), int(u1 * px_m); r0, r1 = int((H - z1) * px_m), int((H - z0) * px_m)
        if c1 - c0 < 40 or r1 - r0 < 40: continue
        reg = img[r0:r1, c0:c1]
        osc = (reg < 0.65 * np.median(img[img > 1])) & (reg > 1)   # (0 = nunca visto, no es negro)  # la pantalla refleja la habitación: oscura respecto a la pared, no negra del todo
        osc = ndimage.binary_opening(osc, iterations=2)
        lab, n = ndimage.label(osc)
        if n == 0: continue
        k = np.argmax(ndimage.sum(osc, lab, range(1, n + 1))) + 1
        mk = ndimage.binary_fill_holes(ndimage.binary_closing(np.pad(lab == k, 10), iterations=8))[10:-10, 10:-10]      # (26 dic) con su margen: pegada al borde de la foto se quedaba en nada, y sin un solo píxel se caía la casa entera (44796311)
        ys, xs = np.where(mk)
        if len(xs) < 50: continue
        x0_, x1_ = np.percentile(xs, 0.5), np.percentile(xs, 99.5); y0_, y1_ = np.percentile(ys, 0.5), np.percentile(ys, 99.5)
        ancho = (x1_ - x0_) / px_m; alto = (y1_ - y0_) / px_m
        lleno = mk.sum() / max(1, (x1_ - x0_) * (y1_ - y0_))
        if ancho < 0.45 or not (1.3 < ancho / max(alto, 1e-3) < 2.4) or lleno < 0.55: continue
        uc = (c0 + (x0_ + x1_) / 2) / px_m
        zt0 = max(H - (r0 + y1_) / px_m, b["z1"] + 0.03); zt1 = zt0 + alto   # proyectada en la pared sale algo más baja (está delante)
        cen = a + uc * eu + nor * 0.06
        yaw = math.atan2(eu[1], eu[0])   # y local = -normal: la pantalla (lado -y local) mira hacia dentro
        caja = dict(cx=float(cen[0]), cy=float(cen[1]), sx=float(ancho), sy=0.06, z0=float(zt0), z1=float(zt1), yaw=yaw)
        out.append(dict(tipo="tele", nombre="tele", confianza=1.0, detecciones=0, puntos=0, caja=caja, color=[15, 15, 16], desde_fotos=True))
    return out



def sin_lo_de_encima(a, max_frac=0.08, dif=30.0):
    """(13 dic, punto 6) el canto superior de la cara delantera a veces trae lo que hay ENCIMA del mueble (la tele, un bote):
    si las filas de arriba cambian mucho de color respecto a lo de justo debajo, se rellenan repitiendo la primera fila buena.
    a: imagen de la cara (fila 0 = arriba). Solo mira la franja de arriba (max_frac del alto), columna a columna."""
    from scipy import ndimage
    h = a.shape[0]; n = max(2, int(h * max_frac))
    if h < 4 * n: return a
    ref = np.median(a[n:2 * n].astype(np.float32), 0)                       # color de justo debajo de la franja, por columna
    mal = np.abs(a[:n].astype(np.float32) - ref[None]).mean(2) > dif        # (n, ancho)
    mal = ndimage.uniform_filter1d(mal.astype(np.float32), 5, axis=1) > 0.5
    hasta = np.where(mal.any(0), n - np.argmax(mal[::-1], 0), 0)            # filas a tapar en cada columna
    out = a.copy()
    for u in np.nonzero(hasta)[0]: out[:hasta[u], u] = a[hasta[u], u]
    return out


def borde_fundido(borde, largo_px, fondo_px, color):
    """(13 dic, punto 6) costados y tapa sin «color liso de golpe»: la tira del borde de la cara delantera (n x 3) se estira
    fondo_px hacia atrás y se funde poco a poco (largo_px) con el color liso. Devuelve n x fondo_px x 3; la columna 0 toca
    la cara delantera."""
    w = np.clip(1 - np.arange(fondo_px, dtype=np.float32) / max(1, largo_px), 0, 1)
    w = (w * w * (3 - 2 * w))[None, :, None]
    b = np.asarray(borde, np.float32)[:, None, :]; c = np.asarray(color, np.float32)[None, None, :]
    return np.clip(b * w + c * (1 - w), 0, 255).round().astype(np.uint8)


def costados_y_tapa(frente, fondo_m, color_lados, color_tapa, detras, px_m=400, fundido_m=0.08):
    """texturas de los dos costados (x0, x1) y de la tapa (arriba) a partir de la cara delantera, con la orientación de
    constructor_blender.mueble_caja. detras > 0: la delantera es y0; si no, y1. color_tapa None: no se hace la tapa."""
    f = np.asarray(frente, np.uint8)[..., :3]
    h, an = f.shape[:2]
    n = max(2, int(an * 0.04)); fp = max(4, int(fondo_m * px_m)); lp = int(fundido_m * px_m)
    izq = np.median(f[:, :n], 1); der = np.median(f[:, -n:], 1)            # tiras verticales de los dos bordes
    de_x0, de_x1 = (izq, der) if detras > 0 else (der, izq)
    s0 = borde_fundido(de_x0, lp, fp, color_lados); s1 = borde_fundido(de_x1, lp, fp, color_lados)
    # x0 se ve con u = -y y x1 con u = +y (columna 0 de la imagen = u 0)
    out = dict(x0=s0[:, ::-1], x1=s1) if detras > 0 else dict(x0=s0, x1=s1[:, ::-1])
    if color_tapa is not None:
        arr = np.median(f[1:max(3, int(h * 0.04))], 0)                    # canto de arriba, columna a columna
        t_ = borde_fundido(arr, lp, fp, color_tapa).transpose(1, 0, 2)    # fila 0 = junto a la delantera
        # arriba: u = x, v = y (la fila de abajo de la imagen es y = -ey)
        out["arriba"] = t_[::-1] if detras > 0 else t_[:, ::-1]
    return out


def sin_manchas(p, sigma):
    """quita del parche las manchas grandes de luz (reflejos, sombras): al repetirlo dibujaban remolinos por todo el suelo.
    Se queda el dibujo fino (vetas, juntas) sobre el color medio"""
    from scipy import ndimage
    fondo = ndimage.gaussian_filter(p, (sigma, sigma, 0), mode="reflect")
    return np.clip(p - fondo + p.reshape(-1, 3).mean(0), 0, 255)


def parece_madera(color):
    """por el color: ni azulado ni un gris/blanco muy claro y neutro (eso suele ser baldosa o microcemento)"""
    r, g_, b = [float(c) for c in color]
    if b > r + 8: return False
    return not ((r + g_ + b) / 3 > 165 and r - b < 20)


def parche_suelo(img, vista, objs, X0, Y0, px_m, lado_m=0.6):
    if vista is None: return None
    H_, W_ = vista.shape; libre = vista.copy()
    for o in objs:   # quitar lo que tapan los muebles
        b = o["caja"]; r = max(b["sx"], b["sy"]) / 2 + 0.1
        c0 = int((b["cx"] - r - X0) * px_m); c1 = int((b["cx"] + r - X0) * px_m)
        r0 = int((b["cy"] - r - Y0) * px_m); r1 = int((b["cy"] + r - Y0) * px_m)
        # la imagen tiene la fila 0 arriba (y máxima)
        libre[max(0, H_ - r1):max(0, H_ - r0), max(0, c0):max(0, c1)] = False
    n = int(lado_m * px_m); cands = []
    lum = img.astype(np.float32).mean(2)
    for r in range(0, H_ - n, n // 4):
        for c in range(0, W_ - n, n // 4):
            f = libre[r:r + n, c:c + n].mean()
            if f < 0.97: continue
            cands.append((float(lum[r:r + n, c:c + n].std()), r, c, img[r:r + n, c:c + n].reshape(-1, 3).mean(0)))
    if not cands: return None
    if CFG.get("parche_tipico", True):
        # (13 dic) el trozo «más liso» podía ser una mancha borrosa que ni es suelo: ahora, el de color y veta más corrientes
        col = np.median([k[3] for k in cands], 0); veta = np.median([k[0] for k in cands])
        mejor = min(cands, key=lambda k: float(np.linalg.norm(k[3] - col)) + abs(k[0] - veta))[:3]
    else:
        mejor = min(cands, key=lambda k: k[0])[:3]
    _, r, c = mejor; p = img[r:r + n, c:c + n].astype(np.float32)
    if CFG.get("suelo_plano", True): p = sin_manchas(p, n / 8)
    # hacerlo repetible sin costuras: mezclar con su copia desplazada media vuelta en los bordes
    q = np.roll(np.roll(p, n // 2, 0), n // 2, 1)
    w1 = np.minimum(np.arange(n), np.arange(n)[::-1]) / (n / 2)
    w = np.clip(np.minimum(w1[:, None], w1[None, :]) * 2, 0, 1)[..., None]
    return np.clip(p * w + q * (1 - w), 0, 255).astype(np.uint8)



def refinar_tele(t, o, paredes, H, px_m=220):
    """tele detectada pero estrecha: se busca el rectángulo oscuro de la pantalla en la foto de la pared que tiene detrás,
    alrededor de donde está, y si es más ancho (y con forma de tele) se usa ese"""
    from scipy import ndimage
    b = o["caja"]; p = np.array([b["cx"], b["cy"]]); mejor = None
    for w in paredes:
        a = np.array(w["a"]); e = np.array(w["b"]) - a; L = np.linalg.norm(e); eu = e / L; nor = np.array([eu[1], -eu[0]])
        d = float((p - a) @ nor)
        if -0.1 < d < 0.6 and (mejor is None or d < mejor[0]): mejor = (d, w, a, eu, nor, L)
    if mejor is None: return
    d, w, a, eu, nor, L = mejor
    img = (np.asarray(Image.fromarray(CRUDO[w["textura"]]).convert("L")) if w["textura"] in CRUDO else np.asarray(Image.open(t.ruta("texturas", w["textura"])).convert("L"))).astype(np.float32)
    uc = float((p - a) @ eu); ancho0 = max(b["sx"], b["sy"])
    u0, u1 = max(0, uc - 1.1), min(L, uc + 1.1); z0, z1 = max(0.05, b["z0"] - 0.25), min(H - 0.05, b["z1"] + 0.35)
    c0, c1 = int(u0 * px_m), int(u1 * px_m); r0, r1 = int((H - z1) * px_m), int((H - z0) * px_m)
    if c1 - c0 < 40 or r1 - r0 < 40: return
    reg = img[r0:r1, c0:c1]
    osc = ndimage.binary_opening((reg < 0.65 * np.median(img[img > 1])) & (reg > 1), iterations=2)   # (0 = nunca visto)
    lab, n = ndimage.label(osc)
    if n == 0: return
    cc = int((uc - u0) * px_m)   # el trozo oscuro que pasa por donde está la tele
    cand = [k for k in range(1, n + 1) if np.any(lab[:, max(0, cc - 20):cc + 20] == k)]
    if not cand: return
    k = max(cand, key=lambda k_: (lab == k_).sum())
    mk = ndimage.binary_fill_holes(ndimage.binary_closing(lab == k, iterations=8))
    ys, xs = np.where(mk)
    x0_, x1_ = np.percentile(xs, 0.5), np.percentile(xs, 99.5); y0_, y1_ = np.percentile(ys, 0.5), np.percentile(ys, 99.5)
    ancho = (x1_ - x0_) / px_m; alto = (y1_ - y0_) / px_m; lleno = mk.sum() / max(1, (x1_ - x0_) * (y1_ - y0_))
    if ancho <= ancho0 * 1.15 or ancho > 2.6 or not (1.3 < ancho / max(alto, 1e-3) < 2.4) or lleno < float(CFG.get("tele_lleno", 0.78)): return   # (23 dic) 0,55 → 0,78: una pantalla llena su rectángulo; una mancha oscura no
    um = u0 + (x0_ + x1_) / 2 / px_m; cen = a + um * eu + nor * max(d, 0.06)
    b.update(cx=float(cen[0]), cy=float(cen[1]), sx=float(ancho), sy=0.06, yaw=math.atan2(eu[1], eu[0]))
    zt0 = max(H - (r0 + y1_) / px_m, b["z0"] - 0.1)   # proyectada en la pared sale algo más baja (está delante)
    b["z0"], b["z1"] = float(zt0), float(zt0 + alto)
    t.mensaje(f"Tele medida en la pared: {ancho0:.2f} → {ancho:.2f} m de ancho")
    # (Pol: «la tele se ve rara», salía doble) la tele de la foto sigue pintada en la pared: se limpia con la medida nueva
    if CFG.get("limpiar_tele", True):
        im_ = np.asarray(Image.open(t.ruta("texturas", w["textura"])).convert("RGB"))
        ua_ = u0 + x0_ / px_m - 0.12; ub_ = u0 + x1_ / px_m + 0.12
        im_ = limpiar_detras(im_, [(max(0.0, ua_), min(L, ub_), b["z1"] + 0.05, "tele")], H, px_m)
        Image.fromarray(im_).save(t.ruta("texturas", w["textura"]), quality=92)
    return True


def limpiar_tele_pared(t, o, paredes, H, px_m=220):
    """la tele no se pudo medir en la pared: se limpia la pared detrás con la caja que tiene (+15 cm a cada lado)"""
    b = o["caja"]; p = np.array([b["cx"], b["cy"]])
    for w in paredes:
        a = np.array(w["a"]); e = np.array(w["b"]) - a; L = np.linalg.norm(e); eu = e / L; nor = np.array([eu[1], -eu[0]])
        if not -0.1 < float((p - a) @ nor) < 0.6: continue
        uc = float((p - a) @ eu); an = max(b["sx"], b["sy"]) / 2 + 0.15
        im_ = np.asarray(Image.open(t.ruta("texturas", w["textura"])).convert("RGB"))
        im_ = limpiar_detras(im_, [(max(0.0, uc - an), min(L, uc + an), b["z1"] + 0.05, "tele")], H, px_m)
        Image.fromarray(im_).save(t.ruta("texturas", w["textura"]), quality=92); return


def unir_cortinas(objs):
    """Cada trozo de cortina se amplía por la misma tela y quedan dos o tres una encima de otra: se deja la más ancha."""
    def tramo(o):
        b = o["caja"]; y = b.get("yaw", 0.0)
        eje = np.array([math.cos(y), math.sin(y)]) if b["sx"] >= b["sy"] else np.array([-math.sin(y), math.cos(y)])
        return np.array([b["cx"], b["cy"]]), eje, max(b["sx"], b["sy"])
    quedan, fuera = [], []
    for o in sorted((o for o in objs if o["tipo"] == "cortina"), key=lambda o: -max(o["caja"]["sx"], o["caja"]["sy"])):
        c, _, L = tramo(o)
        for q in quedan:
            cq, eq, Lq = tramo(q); d = c - cq
            u = float(d @ eq); lejos = abs(float(d[0] * eq[1] - d[1] * eq[0]))
            comun = min(Lq / 2, u + L / 2) - max(-Lq / 2, u - L / 2)
            if lejos < 0.4 and comun > 0.6 * L:
                fuera.append(o); break
        else:
            quedan.append(o)
    objs[:] = [o for o in objs if not any(o is f for f in fuera)]
    return len(fuera)


def ampliar_cortina(t, o, paredes, H, px_m=220):
    from scipy import ndimage
    b = o["caja"]; p = np.array([b["cx"], b["cy"]]); mejor = None
    for w in paredes:
        a = np.array(w["a"]); e = np.array(w["b"]) - a; L = np.linalg.norm(e); eu = e / L; nor = np.array([eu[1], -eu[0]])
        d = float((p - a) @ nor)
        if -0.1 < d < 0.6 and (mejor is None or d < mejor[0]): mejor = (d, w, a, eu, L)
    if mejor is None: return
    d, w, a, eu, L = mejor
    img = np.asarray(Image.open(t.ruta("texturas", w["textura"])).convert("L")).astype(np.float32)
    banda = img[int((H - 2.0) * px_m):int((H - 0.6) * px_m)].mean(0)
    banda = ndimage.uniform_filter1d(banda, 30)
    uc = float((p - a) @ eu); c = int(np.clip(uc * px_m, 0, len(banda) - 1))
    ref = banda[c]; fondo = np.percentile(banda, 15)   # la pared (la cortina puede ocupar más de media pared)
    if ref < fondo * 1.15: return   # no se distingue de la pared: se deja como está
    lim = fondo + (ref - fondo) * 0.45
    i0 = c
    while i0 > 0 and banda[i0 - 1] > lim: i0 -= 1
    i1 = c
    while i1 < len(banda) - 1 and banda[i1 + 1] > lim: i1 += 1
    u0, u1 = i0 / px_m, (i1 + 1) / px_m
    if u1 - u0 <= max(b["sx"], b["sy"]): return
    # (13 dic) una pared clara entera «parece tela»: salían cortinas de 8 m donde solo había una en la ventana
    if u1 - u0 > float(CFG.get("cortina_ancho_max", 5.0)):
        t.mensaje(f"Cortina sin ampliar: saldría de {u1 - u0:.2f} m"); return
    cen = a + eu * (u0 + u1) / 2 + np.array([eu[1], -eu[0]]) * max(d, 0.08)
    b["cx"], b["cy"] = float(cen[0]), float(cen[1]); b["yaw"] = math.atan2(eu[1], eu[0])
    b["sx"], b["sy"] = float(u1 - u0 + 0.1), 0.06; b["z0"], b["z1"] = 0.01, float(H - 0.06)
    # la tela real (con su caída y lo que transparenta) sacada de la foto de la pared, para vestir los pliegues
    col_img = Image.open(t.ruta("texturas", w["textura"])).convert("RGB")
    rec = col_img.crop((max(0, int((u0 - 0.05) * px_m)), int(0.06 * px_m), min(col_img.width, int((u1 + 0.05) * px_m)), int((H - 0.01) * px_m)))
    nombre = f"obj{o['id']}_tela_cortina.jpg"; rec.save(t.ruta("texturas", nombre), quality=90)
    o.setdefault("texturas", {})["tela"] = nombre
    o["tela_invertida"] = bool(eu @ np.array([math.cos(b["yaw"]), math.sin(b["yaw"])]) < 0)
    t.mensaje(f"Cortina ampliada a {u1 - u0:.2f} m de ancho")



def tapado_en_pared(objs, a, b, L):
    """tramos (u0, u1, z_arriba) de la pared tapados por muebles pegados a ella"""
    a = np.array(a, float); eu = (np.array(b, float) - a) / L; nor = np.array([eu[1], -eu[0]]); out = []
    for o in objs:
        if o["tipo"] in ("lampara_techo", "cortina", "escalera", "tele", "cuadro", "estanteria"): continue   # la tele se limpia DESPUÉS de medirla en la pared (refinar_tele); si se limpia antes, ya no encuentra la pantalla
        bx = o["caja"]; c, s_ = math.cos(bx["yaw"]), math.sin(bx["yaw"])
        P = [np.array([bx["cx"], bx["cy"]]) + sx * bx["sx"] / 2 * np.array([c, s_]) + sy * bx["sy"] / 2 * np.array([-s_, c]) for sx in (-1, 1) for sy in (-1, 1)]
        ds = [float((p - a) @ nor) for p in P]; us = [float((p - a) @ eu) for p in P]
        if min(ds) < 0.6 and max(us) > 0 and min(us) < L:
            out.append((max(0.0, min(us)), min(L, max(us)), bx["z1"], o["tipo"]))
    return out


def limpiar_escalera(img, objs, a, b, L, px_m):
    """(salón de Pol: debajo de la escalera salían cuadros negros y grises pixelados) la pared detrás de una escalera casi no
    se ve en las fotos y trae trozos de la propia escalera y del hueco de debajo: se pinta con el color de la pared de al lado,
    fila a fila (a ambos lados del tramo), en toda la altura"""
    a = np.array(a, float); eu = (np.array(b, float) - a) / L; nor = np.array([eu[1], -eu[0]])
    out = img.astype(np.float32).copy(); w = img.shape[1]
    for o in objs:
        if o["tipo"] != "escalera": continue
        bx = o["caja"]; c, s_ = math.cos(bx["yaw"]), math.sin(bx["yaw"])
        P = [np.array([bx["cx"], bx["cy"]]) + sx * bx["sx"] / 2 * np.array([c, s_]) + sy * bx["sy"] / 2 * np.array([-s_, c]) for sx in (-1, 1) for sy in (-1, 1)]
        ds = [float((p - a) @ nor) for p in P]; us = [float((p - a) @ eu) for p in P]
        if min(ds) > 0.6 or max(us) <= 0 or min(us) >= L: continue
        c0, c1 = int(max(0.0, min(us)) * px_m), int(min(L, max(us)) * px_m) + 1
        # color por fila de TODA la pared (al lado de la escalera puede haber un pilar de ladrillo: salía todo marrón)
        ref = np.median(out, axis=1)
        from scipy import ndimage
        ref = ndimage.uniform_filter1d(ref, 25, axis=0)
        out[:, c0:c1] = ref[:, None]
    return np.clip(out, 0, 255).astype(np.uint8)


def limpiar_detras(img, tapado, H, px_m):
    """detrás de cada mueble, la foto de la pared trae trozos del propio mueble: se rellena con el color de la pared justo encima"""
    from scipy import ndimage
    out = img.astype(np.float32).copy(); h = img.shape[0]
    for u0, u1, zt, tipo in tapado:
        if tipo in ("mueble_bajo", "armario", "estorbo"):   # lo de encima sale desplazado en la pared (está delante de ella)
            mg_ = float(CFG.get("limpiar_margen", 0.2)); u0, u1 = max(0.0, u0 - mg_), u1 + mg_
            # (Pol: figuritas encima del mueble alto) lo de encima puede salir desplazado hasta medio metro: esa franja, más ancha
            if CFG.get("limpiar_encima", 0.4) and zt < H - 0.9:
                mg2 = float(CFG.get("limpiar_encima_margen", 0.6)); ca, cb = int(max(0.0, u0 - mg2) * px_m), min(img.shape[1], int((u1 + mg2) * px_m))
                ra, rb = int(np.clip((H - zt - 0.45) * px_m, 0, img.shape[0])), int(np.clip((H - zt + 0.02) * px_m, 0, img.shape[0]))
                sa, sb = int(np.clip((H - zt - 0.8) * px_m, 0, img.shape[0])), ra
                if rb - ra > 4 and sb - sa > 4 and cb - ca > 4:
                    blo = out[sa:sb, ca:cb]
                    if tipo != "estorbo" and float(np.percentile(blo.mean(2).std(0), 90)) < float(CFG.get("limpiar_textura_max", 14)):
                        rep = np.concatenate([blo[::-1], blo] * 4, 0)[:rb - ra]; out[ra:rb, ca:cb] = rep
        c0, c1 = int(u0 * px_m), min(img.shape[1], int(u1 * px_m) + 1)
        # (11 dic, Pol: «los objetos de encima de los muebles los coge raro, yo los quitaría») también se limpia una franja
        # ENCIMA del mueble (jarrones, marcos, cajas que se quedaban pintados en la pared), con el color de la pared más arriba
        enc = float(CFG.get("limpiar_encima", 0.4)) if zt < H - 0.9 and tipo in ("mueble_bajo", "armario", "estorbo") else 0.0   # (encima del sofá están las baldas: no)
        r_top = int(np.clip((H - zt - 0.03 - enc) * px_m, 0, h - 1))
        r_a, r_b = int(np.clip((H - zt - enc - 0.35) * px_m, 0, h)), int(np.clip((H - zt - enc - 0.06) * px_m, 0, h))
        if r_b - r_a < 5 or c1 - c0 < 5: continue
        liso_ = float(np.percentile(out[r_a:r_b, c0:c1].mean(2).std(0), 90)) if r_b > r_a else 99   # p90: una balda o un cuadro en unas pocas columnas ya cuenta (se copiaban en espejo)
        if CFG.get("limpiar_con_textura", True) and liso_ < float(CFG.get("limpiar_textura_max", 14)):   # si encima hay cuadros, liso
            # (11 dic, Pol: zonas lisas más claras en la pared de madera) se copia la pared de justo encima, en espejo hacia
            # abajo, para que siga la veta; el borde de arriba se funde unos píxeles con lo que había
            blo = out[r_a:r_b, c0:c1].copy(); n_ = h - r_top
            if n_ > 0:
                tiles = []
                while sum(len(x) for x in tiles) < n_:
                    tiles.append(blo[::-1] if len(tiles) % 2 == 0 else blo)
                rel = np.concatenate(tiles, 0)[:n_]
                k_ = min(8, n_); al = np.linspace(0, 1, k_)[:, None, None]
                rel[:k_] = out[r_top:r_top + k_, c0:c1] * (1 - al) + rel[:k_] * al
                out[r_top:, c0:c1] = rel
        else:
            ref = np.median(out[r_a:r_b, c0:c1], axis=0)                      # color de la pared por columna, encima del mueble
            # con cuadros o baldas encima, el color por columna hacía rayas verticales (bajo el cuadro del sofá): muy suavizado
            ref = ndimage.uniform_filter1d(ref, 15 if liso_ < 14 else 81, axis=0, mode="nearest")
            out[r_top:, c0:c1] = ref[None]
    return np.clip(out, 0, 255).astype(np.uint8)
