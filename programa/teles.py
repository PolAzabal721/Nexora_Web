# (24 dic) LA TELE, MEDIDA EN LAS FOTOS. La pantalla negra casi no tiene puntos en la nube: salía de 2,12 m de ancho (es de 0,98), medio metro más allá o más baja de lo que está. El detector sí la ve entera en muchas
# fotos: se busca la caja que mejor cae sobre todos esos recuadros a la vez, sin tocar hacia dónde mira ni la pared en la que está.
import math
import numpy as np
import revisor as rv


def levantadas(t, objs, S, flojo=0.5, fuerte=1.8):
    """(24 dic) cada tele, con la caja que le dan las fotos en las que se ha levantado (levantar.teles): su sitio, su ancho y su alto de verdad. Y las que el programa no había visto (la pantalla de detrás del sillón), si salen en tres fotos o más → cuántas"""
    import levantar as lv
    from comun import CFG
    L = [e for e in lv.teles(S) if e["n"] >= 2 and e["peso"] >= flojo and 0.28 < max(e["b"][2:4]) < 2.3 and 0.16 < e["b"][6] - e["b"][5] < 1.4]; T = [o for o in objs if o["tipo"] == "tele"]; n = 0
    lejos = lambda c, b: math.hypot(c["cx"] - b[0], c["cy"] - b[1]) if min(c["z1"], b[6]) - max(c["z0"], b[5]) > 0.3 * min(c["z1"] - c["z0"], b[6] - b[5]) else 9.0

    def poner(c, e):
        x, y, a, f, yaw, z0, z1 = e["b"]
        if a < f: a, f, yaw = f, a, yaw + math.pi / 2
        c.update(cx=float(x), cy=float(y), sx=float(a), sy=float(min(0.08, max(0.04, f))), yaw=float(math.remainder(yaw, 2 * math.pi)), z0=float(z0), z1=float(z1))
    P = sorted((lejos(o["caja"], e["b"]) / (0.3 + e["peso"]), i, j) for i, o in enumerate(T) for j, e in enumerate(L) if lejos(o["caja"], e["b"]) < 0.7); ui, uj = set(), set()
    for _, i, j in P:
        if i in ui or j in uj: continue
        b = T[i]["caja"]; v = (max(b["sx"], b["sy"]), b["z1"] - b["z0"], b["z0"]); an_ = max(L[j]["b"][2:4])
        if CFG.get("tele_no_encoge", True) and L[j]["n"] <= 3 and an_ < 0.85 * v[0] and 0.45 < v[0] < 1.9:      # (1 ene, Pol) una de 1,19 m se quedaba en 0,60 por dos fotos en las que solo asomaba un trozo
            ui.add(i); uj.add(j); t.log(f"{T[i].get('nombre', 'tele')}: {L[j]['n']} fotos dicen que mide {an_:.2f} m y no {v[0]:.2f}: son pocas para encogerla, se queda"); continue
        ui.add(i); uj.add(j); poner(b, L[j]); T[i]["tele_levantada"] = L[j]["n"]; n += 1
        t.log(f"{T[i].get('nombre', 'tele')}: {v[0]:.2f} × {v[1]:.2f} m a {v[2]:.2f} del suelo → {b['sx']:.2f} × {b['z1'] - b['z0']:.2f} a {b['z0']:.2f} (levantada en {L[j]['n']} fotos, acuerdo {L[j]['acuerdo']:.2f})")
    for j, e in enumerate(L) if CFG.get("teles_nuevas", True) else []:
        if j in uj or e["n"] < 3 or e["peso"] < fuerte or e["s"] < 0.55: continue
        c = {}; poner(c, e)
        if any(o["tipo"] == "tele" and lejos(o["caja"], e["b"]) < 0.5 or o["tipo"] == "electrodomestico" and rv.pisar(rv.bx(c), rv.bx(o["caja"]))[1] > 0.3 for o in objs): continue
        o = dict(id=max([o["id"] for o in objs] + [-1]) + 1, tipo="tele", nombre="tele", fuentes=["levantada"], confianza=round(e["s"], 2), detecciones=e["n"], puntos=0, caja=c, color=[15, 15, 16], tele_levantada=e["n"]); objs.append(o); n += 1
        t.log(f"tele que faltaba: {c['sx']:.2f} × {c['z1'] - c['z0']:.2f} m a {c['z0']:.2f} del suelo (en {e['n']} fotos)")
    return n


def medir(t, objs, V, rec, B):
    """las teles de la casa, a su sitio y a su medida → cuántas se han corregido"""
    import votar
    T = [o for o in objs if o["tipo"] == "tele" and not o.get("tele_levantada")]
    if not T: return 0
    D = [(f, l, s, np.asarray(b, float), None) for f, l, s, b in rec if l == rv.TV]; E = votar.votar(V, D, B, "tv", minimo=3.0) if len(D) > 5 else []; n = 0
    for o, d in zip(T, reparto(V, [o["caja"] for o in T], D)):
        c = afinar(o["caja"], V, d, E)
        if not c: continue
        b = o["caja"]; t.log(f"{o.get('nombre', 'tele')}: {max(b['sx'], b['sy']):.2f} × {b['z1'] - b['z0']:.2f} m a {b['z0']:.2f} del suelo → {c['sx']:.2f} × {c['z1'] - c['z0']:.2f} a {c['z0']:.2f} ({c.pop('fotos')} fotos; encaja {' → '.join(str(q) for q in c.pop('encaje'))})"); b.update(c); o["medida_en_fotos"] = True; n += 1
    return n


def girar(V, yaw):
    """las mismas cámaras, con el mundo girado para que lo que tenía ese giro quede recto"""
    c, s = math.cos(yaw), math.sin(yaw); Z = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]]); q = V.sub(np.arange(len(V.C))); q.R = V.R @ Z; q.C = V.C @ Z; return q


def sus_recuadros(V, b, D, minimo=0.3):
    """de cada foto, el recuadro de tele que cae sobre la caja b → (fotos, recuadros, notas)"""
    r, fr, ok = rv.recuadros(V, b); M = {}
    for f, _, s, q, *_r in D:
        if ok[f] and fr[f] > 0.2:
            x = float(rv.iou(r[f], np.asarray(q, float)))
            if x > minimo and (f not in M or x > M[f][0]): M[f] = (x, q, s)
    F = sorted(M); return np.array(F, int), np.array([M[f][1] for f in F], float).reshape(-1, 4), np.array([M[f][2] for f in F], float)


def fuerza(V, b, D):
    F, Q, S = sus_recuadros(V, b, D, 0.0)
    if not len(F): return 0.0, 0, 0.0
    x = rv.iou(rv.recuadros(V, b)[0][F], Q); return float((S * np.clip((x - 0.35) / 0.4, 0, 1)).sum()), int((x > 0.45).sum()), float(np.average(x, weights=S))


def reparto(V, cajas, dets):
    """cada recuadro de tele, con la tele sobre la que mejor cae (en una mesa con dos pantallas, cada una con los suyos)"""
    D = [d for d in dets if d[1] == rv.TV and d[2] >= 0.15]; R = [rv.recuadros(V, rv.bx(c)) for c in cajas]; L = [[] for _ in cajas]
    for d in D:
        x = [float(rv.iou(r[d[0]], np.asarray(d[3], float))) if ok[d[0]] else 0.0 for r, fr, ok in R]; k = int(np.argmax(x)); L[k].append(d)
    return L


def afinar(caja, V, dets, votos=(), minimo=5):
    """caja: la de la tele, como la da el programa → la misma, con su sitio y su medida sacados de las fotos, o None si no se ve bastante. votos: cajas de votar.votar(…, «tv»)"""
    D = [d for d in dets if d[1] == rv.TV and d[2] >= 0.15]
    if len({d[0] for d in D}) < minimo: return None
    yaw = caja["yaw"] + (0 if caja["sx"] >= caja["sy"] else math.pi / 2); W = girar(V, yaw); c, s = math.cos(yaw), math.sin(yaw); al = lambda x, y: (c * x + s * y, -s * x + c * y); an = max(caja["sx"], caja["sy"]); x0, y0 = al(caja["cx"], caja["cy"]); g0 = min(caja["sx"], caja["sy"]); g0 = float(np.clip(g0, 0.05, 0.12)); mia = (x0, y0, an, g0, 0.0, caja["z0"], caja["z1"])
    antes = fuerza(W, mia, D); I = [mia, (x0, y0, min(an, 1.3), g0, 0.0, caja["z0"], caja["z1"])]
    for e in votos:
        b = e["b"]; x, y = al(b[0], b[1])
        if math.hypot(x - x0, y - y0) < 0.75: I.append((x, y0 if abs(y - y0) < 0.35 else y, max(b[2], b[3]), g0, 0.0, b[5], b[6]))
    mejor = None
    for b in I:
        for _ in range(3):
            F, Q, S = sus_recuadros(W, b, D)
            if len(F) < minimo: break
            k = np.argsort(-S)[:40]; g = rv.ajustar(W, F[k], Q[k], S[k], (b[0], y0), "tv", ini=b)
            if g is None: break
            q = g[0]; b = (q[0], q[1], q[2], g0, 0.0, q[5], q[6])
        else:
            f = fuerza(W, b, D)
            if abs(b[1] - y0) < 0.35:                                         # si puede ser, no se despega de la pared donde estaba: se lleva allí y se agranda o encoge lo que toca por la distancia
                L = W.C[F]; e_ = float(np.median(np.abs(L[:, 1] - y0))) / max(0.3, float(np.median(np.abs(L[:, 1] - b[1])))); zc, xc = float(np.median(L[:, 2])), float(np.median(L[:, 0])); p = (xc + (b[0] - xc) * e_, y0, b[2] * e_, g0, 0.0, zc + (b[5] - zc) * e_, zc + (b[6] - zc) * e_); f2 = fuerza(W, p, D)
                if f2[0] > 0.94 * f[0]: f, b = f2, p
            if mejor is None or f[0] > mejor[0][0]: mejor = (f, b)
    if mejor is None or mejor[0][1] < minimo or mejor[0][2] < 0.6 or mejor[0][0] < 1.04 * antes[0]: return None
    b = mejor[1]; mueve = math.hypot(b[0] - x0, b[1] - y0)
    if mueve > 0.12 and mejor[0][2] < 0.70 or mueve > 0.30 and (mejor[0][2] < 0.78 or mejor[0][1] < 9): return None      # para llevársela lejos hay que verlo muy claro
    if b[2] < 1.2 * (b[6] - b[5]): b = (b[0], b[1], 1.68 * (b[6] - b[5]), *b[3:])      # vista solo de lado, el alto se mide bien y el ancho no: una pantalla es apaisada
    if not 0.3 < b[2] < 2.1 or not 0.18 < b[6] - b[5] < 1.3: return None
    return dict(cx=float(c * b[0] - s * b[1]), cy=float(s * b[0] + c * b[1]), sx=float(b[2]), sy=float(g0), yaw=float(yaw), z0=float(b[5]), z1=float(b[6]), fotos=mejor[0][1], encaje=(round(antes[2], 2), round(mejor[0][2], 2)))
