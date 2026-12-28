"""(26 dic) La hoja de una puerta abierta, en el canto de su paso. El detector casi nunca la marca (de cuarenta casas, veinte la tienen abierta hacia dentro y solo salía en cinco), pero la nube la mide muy bien:
una lámina de pie que sale del canto del hueco, llega a los dos metros justos y ahí se acaba. Una pared sigue hasta el techo.
Marco del paso: u a lo largo de la pared, d hacia dentro de la habitación."""
import math
import numpy as np
from comun import CFG

PASO_A, COL, FIL = 0.10, np.arange(0.05, 1.16, 0.10), np.arange(0.2, 2.01, 0.2)


def _ralos(P, N, c=0.025):
    """un punto por celda: lo que se mide es cuánto se ve, no cuántas veces se vio"""
    _, i = np.unique(np.floor(P / c).astype(np.int64), axis=0, return_index=True); return P[i], N[i]


def _lamina(Q, z, nh, e, n, c, H, g_=0.025):
    """la lámina que pasa a c del canto en la dirección e → (llena, largo, por encima, máscara) o None"""
    dn, al = Q @ n - c, Q @ e; k = (np.abs(dn) < g_) & (al > 0.03) & (al < 1.12) & (nh > 0.75)
    if k.sum() < 120: return None
    G = np.histogram2d(al[k], z[k], bins=[COL, FIL])[0] >= 3; co = G.mean(1); i = 0
    while i < len(co) and co[i] < 0.55 and i < 2: i += 1                      # junto al cerco se ve peor
    j = i
    while j < len(co) and co[j] >= 0.50: j += 1
    if j - i < 4: return None
    ar = np.histogram2d(al[k], z[k], bins=[COL, np.arange(2.2, max(2.41, H - 0.05), 0.1)])[0] >= 2; return float(G[i:j].mean()), PASO_A * j, float(ar[i:j].mean()) if H > 2.3 else 0.0, k & (al < COL[j] + 0.03)


def _hasta(al, z, a0, a1):
    """dónde se acaba la hoja por arriba: la última altura que se ve en más de media hoja, si por debajo está llena → metros, o None"""
    B = np.arange(1.60, 2.24, 0.02); G = np.histogram2d(al, z, bins=[np.arange(a0, a1 + 0.05, 0.1), B])[0] > 0; f = G.mean(0); f = np.maximum(f, np.r_[f[1:], 0]); i = np.flatnonzero(f >= 0.5)
    if not len(i) or B[i[-1]] < 1.76 or f[max(0, i[-1] - 8):i[-1] + 1].mean() < 0.7: return None
    return float(np.clip(B[i[-1] + 1] + 0.005, 1.78, 2.14))


def _pared_igual(p, e, paredes, menos=None):
    """a cuánto está la pared que va en la misma dirección que la hoja y pasa por ahí"""
    me = 9.0
    for w in paredes:
        if w is menos: continue
        a = np.array(w["a"], float); v = np.array(w["b"], float) - a; L = float(np.hypot(*v))
        if L < 0.3: continue
        v = v / L
        if abs(float(v @ e)) > 0.9 and -0.2 < float((p - a) @ v) < L + 0.2: me = min(me, abs(float((p - a) @ np.array([v[1], -v[0]]))))
    return me


def buscar(X, N, w, q, H, paredes=()):
    """→ la hoja de ese paso: dict(cx, cy, sx, sy, yaw, z0, z1, lado, angulo, llena, arriba, pared) o None"""
    a = np.array(w["a"], float); eu = np.array(w["b"], float) - a; eu = eu / max(1e-6, float(np.hypot(*eu))); nor = np.array([eu[1], -eu[0]]); an = q["u1"] - q["u0"]; P = X[:, :2] - a; u, d, z = P @ eu, P @ nor, X[:, 2]
    m = (u > q["u0"] - 1.15) & (u < q["u1"] + 1.15) & (d > 0.04) & (d < 1.15) & (z > 0.10) & (z < H + 0.05) & (np.abs(N[:, 2]) < 0.45); me = None
    if m.sum() < 400: return None
    anchos = [float(np.clip(an, 0.66, 0.95))] + ([an / 2] if an > 1.25 else [])      # el hueco puede estar medido estrecho; una hoja de menos de dos palmos y medio, no la hay
    T, M = _ralos(np.c_[u[m], d[m], z[m]], np.c_[N[m][:, :2] @ eu, N[m][:, :2] @ nor])
    for lado, ub in (("izq", q["u0"]), ("der", q["u1"])):
        r = np.hypot(T[:, 0] - ub, T[:, 1]) < 1.25; Q, zz, NN = np.c_[T[r, 0] - ub, T[r, 1]], T[r, 2], M[r]
        if r.sum() < 200: continue
        def prueba(g, c):
            th = math.radians(g); e, n = np.array([math.cos(th), math.sin(th)]), np.array([-math.sin(th), math.cos(th)]); s = _lamina(Q, zz, np.abs(NN @ n), e, n, c, H)
            if s is None: return None
            ap = float((np.abs(Q[s[3]] @ n - c) < 0.012).mean()); return max(s[0] * min(1.0, s[1] / x) - 0.5 * max(0.0, s[1] - x - 0.12) for x in anchos) - 0.6 * s[2] + 0.25 * ap, g, c, s, e, n
        R = [x for g in range(10, 171, 4) for c in np.arange(-0.12, 0.121, 0.03) if (x := prueba(g, float(c)))]
        if not R: continue
        b = max(R, key=lambda x: x[0]); b = max([b] + [x for g in range(b[1] - 4, b[1] + 5) for c in np.arange(b[2] - 0.03, b[2] + 0.031, 0.01) if (x := prueba(g, float(c)))], key=lambda x: x[0])
        if me is None or b[0] > me[0][0]: me = (b, lado, ub, Q, zz, NN)
    if me is None: return None
    (_, ang, c, (ll, lar, ar, k), e, n), lado, ub, Q, zz, NN = me; dn, al = Q @ n, Q @ e; k = (np.abs(dn - c) < 0.05) & (al > 0.0) & (al < lar + 0.08) & (np.abs(NN @ n) > 0.75) & (zz < 2.12); ma, mn = k & (NN @ n > 0), k & (NN @ n < 0)
    caras = [float(np.median(dn[x])) if x.sum() > 0.15 * k.sum() else None for x in (ma, mn)]      # las dos caras, si se vieron; si no, la que se vio y dos centímetros hacia el otro lado
    cen = (caras[0] + caras[1]) / 2 if None not in caras and 0.015 < caras[0] - caras[1] < 0.07 else caras[0] - 0.02 if caras[0] is not None and (caras[1] is None or ma.sum() >= mn.sum()) else caras[1] + 0.02
    k = (np.abs(dn - cen) < 0.035) & (al > -0.02) & (al < lar + 0.08) & (np.abs(NN @ n) > 0.75); a0, a1 = float(np.percentile(al[k], 1)), float(np.percentile(al[k], 98.5)); a0 = min(a0, 0.04) if a0 < 0.16 else a0; z1 = _hasta(al[k], zz[k], a0, a1); z1 = z1 if z1 else float(np.clip(q["z1"] - 0.01, 1.85, 2.10))      # lo alto, el de la hoja; si no se le vio la punta, lo que mida el hueco
    if a1 - a0 < 0.45: return None
    k = (np.abs(dn - cen) < 0.07) & (al > a0) & (al < a1) & (np.abs(NN @ n) > 0.75) & (zz > 2.2); G = np.histogram2d(al[k], zz[k], bins=[np.arange(a0, a1 + 0.02, 0.1), np.arange(2.2, max(2.41, H - 0.05), 0.1)])[0]; ar = float((G >= 2).mean()) if H > 2.3 and G.size else 0.0      # lo de encima, con más holgura: una pared mal aplomada también cuenta
    f = lambda v: eu * v[0] + nor * v[1]; E, p = f(e), a + eu * ub + f(e * (a0 + a1) / 2 + n * cen); return dict(cx=float(p[0]), cy=float(p[1]), sx=round(a1 - a0, 3), sy=0.042, yaw=float(math.atan2(E[1], E[0])), z0=0.0, z1=round(z1, 3), lado=lado, angulo=int(ang), llena=round(ll, 2), arriba=round(ar, 2), pared=round(_pared_igual(p, E, paredes, w), 2))


def de_frente(cams, b, px=200, margen=0.12):
    """la foto de la lámina, de frente, por la cara que mejor se ve → (imagen, qué parte se vio)"""
    import geometria as g
    e = np.array([math.cos(b["yaw"]), math.sin(b["yaw"])]); W, H = float(b["sx"]) + 2 * margen, float(b["z1"]) + 0.12; me = None
    for sg in (1, -1):
        eu = sg * e; no = np.array([eu[1], -eu[0]]); a = np.array([b["cx"], b["cy"]]) - eu * W / 2 + no * (b["sy"] / 2); im, cb = g.textura_nitida(cams, np.array([*a, 0.0]), np.array([*eu, 0.0]), np.array([0, 0, 1.0]), W, H, normal=np.array([*no, 0.0]), px_m=px, max_cams=6); v = float(g.ULTIMA_MASCARA.mean()) if cb else 0.0
        if me is None or v > me[1]: me = (im, v)
    return me


def vale(r, cams=None):
    """¿es de verdad la hoja de una puerta? Bien vista y separada de las paredes, lo es siempre (las veintidós de cuarenta casas). Pegada a una pared, a medio ver o plegada contra su propia pared, solo si de frente se ve que lo es → (sí o no, por qué)"""
    segura = 25 <= r["angulo"] <= 155 and r["llena"] >= 0.85 and r["arriba"] <= 0.2 and r["pared"] >= 0.12
    if r["arriba"] > 0.5: return False, f"sigue por encima ({r['arriba']:.0%}): es una pared"
    if cams is None: return segura, "por la nube"
    im, vi = de_frente(cams, r)
    if vi < 0.35: return segura, f"casi no se ve en las fotos ({vi:.0%})"
    import puertas
    q = puertas.que_es(im); inf = f"puerta {q['puerta']:.2f}, pared {q['pared']:.2f}, visto {vi:.0%}"; return (q["pared"] < 0.88 if segura else q["puerta"] >= 0.6), inf


def poner(t, esc, cams, X, N, ya=True):
    """a cada paso sin su hoja, la suya → cuántas ha puesto. Si el detector ya la había visto, se queda con la medida de la nube"""
    objs, n = esc["objetos"], 0; H = esc["medidas"]["alto"]
    for w in esc["paredes"]:
        for q in w.get("vanos") or []:
            if q.get("_hoja") is not None: continue
            r = buscar(X, N, w, q, H, esc["paredes"]); q["_hoja"] = False
            if r is None: continue
            si, inf = vale(r, cams); de = f"{w['nombre']}: hoja de {r['sx']:.2f} × {r['z1']:.2f} m a {r['angulo']}° en el canto {'izquierdo' if r['lado'] == 'izq' else 'derecho'} del paso (llena {r['llena']:.2f}, por encima {r['arriba']:.2f}, pared a {r['pared']:.2f}; {inf})"
            if not si: t.log(de + ": no es una puerta"); continue
            caja = {k: r[k] for k in ("cx", "cy", "sx", "sy", "yaw", "z0", "z1")}; P = [o for o in objs if o["tipo"] == "puerta" and (o.get("abierta") or max(o["caja"]["sx"], o["caja"]["sy"]) < 1.2) and math.hypot(o["caja"]["cx"] - r["cx"], o["caja"]["cy"] - r["cy"]) < 0.55]; q["_hoja"] = True
            if any(o.get("de_paso") for o in P): continue                     # el mismo paso, dos veces
            if P: o = P[0]; o["caja"].update(caja); objs[:] = [z for z in objs if not any(z is y for y in P[1:])]
            else: o = dict(id=max([z["id"] for z in objs] + [-1]) + 1, tipo="puerta", confianza=0.9, fuentes=["nube"], caja=caja, color=[225, 220, 212], puntos=0); objs.append(o); n += 1
            o.update(nombre="puerta abierta", abierta=True, de_paso=w["nombre"], bisagra=-1); t.log(de + (": ya estaba, con esta medida" if P else ": puesta"))
    return n


def repetidas(t, esc, lejos=0.32):
    """la hoja abierta contra una pared se veía también como una puerta cerrada en esa pared: esa sobra → cuántas ha quitado"""
    n = 0
    for o in esc["objetos"]:
        if not o.get("de_paso"): continue
        b = o["caja"]; p, e = np.array([b["cx"], b["cy"]]), np.array([math.cos(b["yaw"]), math.sin(b["yaw"])])
        for w in esc["paredes"]:
            a = np.array(w["a"], float); v = np.array(w["b"], float) - a; L = float(np.hypot(*v)); v = v / max(1e-6, L); d, u = float((p - a) @ np.array([v[1], -v[0]])), float((p - a) @ v)
            if not w.get("puertas") or abs(float(v @ e)) < 0.9 or not -0.1 < d < lejos: continue
            S = [q for q in w["puertas"] if min(q["u1"], u + b["sx"] / 2) - max(q["u0"], u - b["sx"] / 2) > 0.5 * min(b["sx"], q["u1"] - q["u0"])]
            if S: w["puertas"] = [q for q in w["puertas"] if not any(q is z for z in S)]; n += len(S); t.log(f"{w['nombre']}: la puerta de {S[0]['u0']:.2f} a {S[0]['u1']:.2f} m es la hoja abierta del paso, apoyada en esta pared: fuera")
    return n
