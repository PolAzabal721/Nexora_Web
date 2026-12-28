# (24 dic) EL REVISOR. El detector ve en las fotos muchos muebles que luego se pierden al montar la casa en 3D (sillas pegadas que se quedan en una, la mesa de debajo de la tele,
# el puf de al lado del sofá, la mesita metida en el hueco de un sofá en L…). El revisor cuenta los muebles por su cuenta, solo con los recuadros del detector en todas las fotos:
#   1) junta los recuadros que son el mismo mueble visto desde sitios distintos y busca la caja 3D que, proyectada en cada foto, mejor cae sobre ellos;
#   2) mira cada caja (las suyas y las del programa): en cuántas fotos se ve, en cuántas la reconoce el detector, si los rayos de las fotos la atraviesan, si hay puntos dentro…;
#   3) con lo aprendido en casas con los muebles apuntados por Apple (revisor_modelo.json, banco/entreno/aprender_revisor.py), elige las cajas que explican lo que se ve sin repetir ninguna.
import json, math, os, pickle
import numpy as np
from comun import CFG

ID = {0: "cabinet", 1: "refrigerator", 2: "shelf", 3: "stove", 4: "bed", 5: "sink", 6: "washer", 7: "toilet", 8: "bathtub", 9: "oven", 10: "dishwasher", 11: "fireplace", 12: "stool", 13: "chair", 14: "table", 15: "tv_monitor", 16: "sofa"}
CLS = {"chair": (12, 13), "table": (14,), "sofa": (16,), "cabinet": (0, 2), "bed": (4,), "electro": (1, 3, 6, 9, 10)}
#        medida típica (largo, ancho), cuánto varía (en logaritmo), altura (típica, cuánto varía) y radio para juntar recuadros
MED = {"chair": ((.52, .50), .18, (.85, .25), .36), "table": ((1.05, .65), .45, (.62, .25), .55), "sofa": ((1.55, .88), .38, (.80, .20), .65),
       "cabinet": ((.95, .48), .55, (1.10, .60), .55), "bed": ((1.95, 1.45), .25, (.80, .30), .90), "electro": ((.60, .60), .12, (.95, .40), .42)}
GR = {"silla": "chair", "mesa": "table", "mesita": "table", "sofa": "sofa", "sillon": "sofa", "armario": "cabinet", "mueble_bajo": "cabinet", "estanteria": "cabinet", "cama": "bed", "electrodomestico": "electro"}
CASI = {("chair", "sofa"): .7, ("sofa", "chair"): .7, ("sofa", "bed"): .6, ("bed", "sofa"): .6, ("table", "cabinet"): .6, ("cabinet", "table"): .6, ("cabinet", "electro"): .6, ("electro", "cabinet"): .6}
GRUPO = {l: g for g, L in CLS.items() for l in L}
MED["tv"] = ((.95, .09), .35, (1.35, .45), .5)                               # (24 dic) las teles, con revisor_teles: van aparte porque lo aprendido antes no las conoce
TV = 15


def con_teles():
    """(25 dic) ¿también elige las teles? Si se aprendió con ellas"""
    q = CFG.get("revisor_teles"); return bool((modelo() or {}).get("teles")) if q is None else bool(q)


def grupo(tipo): return "tv" if tipo == "tele" and con_teles() else GR.get(tipo)


# ------------------------------------------------------------------ cámaras y cajas (todo a la vez, con numpy)
class Vistas:
    """las cámaras elegidas, para proyectar de golpe en todas las fotos (en metros)"""
    CAMPOS = ("R", "t", "f", "c", "k", "wh", "C", "esc")

    def __init__(s, cams):
        s.R = np.array([c.R for c in cams]); s.t = np.array([c.t for c in cams]); s.f = np.array([[c.fx, c.fy] for c in cams]); s.c = np.array([[c.cx, c.cy] for c in cams]); s.k = np.array([[c.k1, c.k2, c.p1, c.p2] for c in cams])
        s.wh = np.array([[c.w, c.h] for c in cams], float); s.C = np.array([c.C for c in cams]); s.esc = np.array([float(c.d.get("escala", 1.0)) for c in cams])

    def sub(s, i):
        q = object.__new__(Vistas)
        for a in s.CAMPOS: setattr(q, a, getattr(s, a)[i])
        return q

    def proy(s, X):
        """X (n,3) → en qué punto de cada foto cae (F,n,2) y a cuántos metros (F,n)"""
        Y = np.einsum("fij,nj->fni", s.R, X) + s.t[:, None]; z = Y[..., 2]; zz = np.where(z < 1e-3, 1e-3, z); x, y = Y[..., 0] / zz, Y[..., 1] / zz; r2 = np.minimum(x * x + y * y, 3.0); k1, k2, p1, p2 = (s.k[:, i:i + 1] for i in range(4)); ra = 1 + k1 * r2 + k2 * r2 * r2
        xd = x * ra + 2 * p1 * x * y + p2 * (r2 + 2 * x * x); yd = y * ra + p1 * (r2 + 2 * y * y) + 2 * p2 * x * y
        return np.stack([s.f[:, :1] * xd + s.c[:, :1], s.f[:, 1:] * yd + s.c[:, 1:]], -1), z * s.esc[:, None]


_SX, _SY = np.array([-1, -1, -1, -1, 1, 1, 1, 1]) / 2, np.array([-1, -1, 1, 1, -1, -1, 1, 1]) / 2


def esquinas(b):
    cx, cy, sx, sy, yaw, z0, z1 = b; c, s = math.cos(yaw), math.sin(yaw); x, y = _SX * sx, _SY * sy; return np.stack([cx + c * x - s * y, cy + s * x + c * y, np.array([z0, z1] * 4)], -1)


def recuadros(V, b):
    """la caja b vista en cada foto → recuadro recortado a la foto (F,4), qué parte cae dentro y si está delante"""
    uv, z = V.proy(esquinas(b)); lo, hi = uv.min(1), uv.max(1); L, A = np.clip(lo, 0, V.wh), np.clip(hi, 0, V.wh); return np.c_[L, A], np.maximum(0, A - L).prod(1) / np.maximum(1e-6, (hi - lo).prod(1)), (z > 0.1).all(1)


def iou(a, b):
    i = np.maximum(0, np.minimum(a[..., 2:], b[..., 2:]) - np.maximum(a[..., :2], b[..., :2])).prod(-1); A, B = np.maximum(0, a[..., 2:] - a[..., :2]).prod(-1), np.maximum(0, b[..., 2:] - b[..., :2]).prod(-1); return i / np.maximum(1e-6, A + B - i)


def bx(o): return (o["cx"], o["cy"], o["sx"], o["sy"], o["yaw"], o["z0"], o["z1"])


def _planta(b): c, s = math.cos(b[4]), math.sin(b[4]); return np.array([[b[0] + c * x - s * y, b[1] + s * x + c * y] for x, y in ((-b[2] / 2, -b[3] / 2), (b[2] / 2, -b[3] / 2), (b[2] / 2, b[3] / 2), (-b[2] / 2, b[3] / 2))])


def _comun(P, Q):
    """área común de dos polígonos convexos (P recortado por los lados de Q, los dos antihorarios)"""
    L = [tuple(p) for p in P]
    for i in range(len(Q)):
        a, b = Q[i], Q[(i + 1) % len(Q)]; d = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]); S = []
        for j in range(len(L)):
            p, q = L[j], L[(j + 1) % len(L)]; dp, dq = d(p), d(q)
            if dp >= 0: S.append(p)
            if dp * dq < 0: k = dp / (dp - dq); S.append((p[0] + k * (q[0] - p[0]), p[1] + k * (q[1] - p[1])))
        L = S
        if len(L) < 3: return 0.0
    return abs(sum(L[i][0] * L[(i + 1) % len(L)][1] - L[(i + 1) % len(L)][0] * L[i][1] for i in range(len(L)))) / 2


def pisar(a, b):
    """→ (IoU en planta, parte del pequeño que está dentro del otro); 0 si uno está encima del otro"""
    if min(a[6], b[6]) - max(a[5], b[5]) < 0.25 * min(a[6] - a[5], b[6] - b[5]) or math.hypot(a[0] - b[0], a[1] - b[1]) > (math.hypot(a[2], a[3]) + math.hypot(b[2], b[3])) / 2: return 0.0, 0.0
    i = _comun(_planta(a), _planta(b)); A, B = a[2] * a[3], b[2] * b[3]; return i / max(1e-6, A + B - i), i / max(1e-6, min(A, B))


# ------------------------------------------------------------------ 1) de los recuadros a las cajas
def lejos(V, X, celda=16):
    """a cuántos metros está lo más cercano en cada casilla de cada foto (inf si no hay nada)"""
    uv, z = V.proy(X); D = []
    for f in range(len(z)):
        n, m = int(V.wh[f, 0] // celda + 1), int(V.wh[f, 1] // celda + 1); q = (z[f] > 0.05) & (uv[f] >= 0).all(1) & (uv[f] < V.wh[f]).all(1); c = (uv[f][q] / celda).astype(int); a = np.full(n * m, np.inf); np.minimum.at(a, c[:, 1] * n + c[:, 0], z[f][q]); D.append(a.reshape(m, n))
    return uv, z, D


def situar(V, X, rec, uv, z, DZ, celda=16):
    """cada recuadro (f, clase, nota, caja) → el punto 3D de lo que se ve en su centro, en primer plano (o None)"""
    out = []; por = {}
    for d in rec: por.setdefault(d[0], []).append(d)
    for f, L in por.items():
        q = np.where((z[f] > 0.05) & (uv[f] >= 0).all(1) & (uv[f] < V.wh[f]).all(1))[0]; c = (uv[f][q] / celda).astype(int); q = q[z[f][q] < DZ[f][c[:, 1], c[:, 0]] * 1.06 + 0.03]; u = uv[f][q]
        for _, l, s, b in L:
            m, h = (b[:2] + b[2:]) / 2, (b[2:] - b[:2]) / 2; j = q[(np.abs(u - m) < h * 0.72).all(1)]
            if len(j) < 8: out.append((f, l, s, b, None)); continue
            d = np.linalg.norm(X[j] - V.C[f], axis=1); o = np.argsort(d); d, j = d[o], j[o]; hi = np.searchsorted(d, d + 0.45); k = np.where(hi - np.arange(len(d)) >= max(6, 0.22 * len(d)))[0]   # primer plano: el tramo más cercano con bastantes puntos
            out.append((f, l, s, b, np.median(X[j[k[0]:hi[k[0]]]], 0) if len(k) else np.median(X[j], 0)))
    return out


def ajustar(V, F, Q, S, p, gr, ini=None, peso=0.35, giros=False):
    """la caja que, vista en las fotos F, mejor cae sobre los recuadros Q (nota S), sin alejarse mucho de lo que mide un mueble así ni del punto p → (caja, IoU de cada foto, coste) o None.
    giros: probar también con el mueble en diagonal (una mesa girada, la tele en una esquina), con el giro libre"""
    from scipy.optimize import least_squares
    (la, an), sg, (hz, shz), _ = MED[gr]; W = V.sub(F); w = np.sqrt(S)[:, None]; esc = np.maximum(20, (Q[:, 2:] - Q[:, :2]).mean(1))[:, None] * 0.12; mu = np.log([la, an]); mejor = None; alto = 2 if gr != "cabinet" else 1

    def caja(x): return (x[0], x[1], math.exp(x[2]), math.exp(x[3]), x[6] if len(x) > 6 else 0.0, x[4], x[4] + math.exp(x[5]))

    def res(x):
        r, _, ok = recuadros(W, caja(x)); e = ((r - Q) / esc) * w; e[~ok] = 3.0; e = e.ravel(); a, b = max(x[2], x[3]), min(x[2], x[3])
        z = (x[4] - 0.9) / 0.6 if gr == "tv" else x[4] / 0.05 if gr != "cabinet" else (x[4] / 0.15 if x[4] < 0.6 else (x[4] - 1.4) / 0.2 + 1 / peso)   # apoyado en el suelo, o colgado
        return np.concatenate([np.sign(e) * np.sqrt(2 * (np.sqrt(1 + e * e) - 1)), peso * np.array([(a - mu[0]) / sg * 2, (b - mu[1]) / sg * 2, z, (x[4] + math.exp(x[5]) - hz) / shz * alto, (x[0] - p[0]) / 0.35, (x[1] - p[1]) / 0.35])])
    if ini is not None: I = [[ini[0], ini[1], math.log(max(0.1, ini[2])), math.log(max(0.1, ini[3])), ini[5], math.log(max(0.1, ini[6] - ini[5]))]]
    else:
        I = [[p[0], p[1], a, b, 0.0, math.log(hz)] for a, b in (((mu[0], mu[1]), (mu[1], mu[0])) if mu[0] - mu[1] > 0.1 else ((mu[0], mu[1]),))]
        if gr == "cabinet" and p[2] > 1.25: I += [[*i[:4], 1.4, math.log(0.75)] for i in I]
    if giros:                                                                 # dos diagonales, con el largo hacia un lado o hacia el otro
        x = I[0]; I = [[*x[:2], a, b, *x[4:6], g_] for g_ in (math.pi / 4, -math.pi / 4) for a, b in ((max(x[2], x[3]), min(x[2], x[3])),)]
    for x0 in I:
        try: r = least_squares(res, x0, method="trf", max_nfev=40, x_scale=[0.2, 0.2, 0.2, 0.2, 0.1, 0.2] + [0.3] * (len(x0) - 6))
        except Exception: continue
        if mejor is None or r.cost < mejor[1]: mejor = (caja(r.x), r.cost)
    return None if mejor is None else (mejor[0], iou(recuadros(W, mejor[0])[0], Q), float(mejor[1]))


def cajas(V, dets, B, gr, smin=0.35, nmin=2, vueltas=2):
    """los muebles de un grupo que explican sus recuadros → [dict(b, iou, n, s, vis)]"""
    from scipy.optimize import linear_sum_assignment
    r = MED[gr][3]; K = sorted((d for d in dets if d[1] in CLS[gr] and d[2] >= smin and d[4] is not None and B["x0"] - 0.6 < d[4][0] < B["x1"] + 0.6 and B["y0"] - 0.6 < d[4][1] < B["y1"] + 0.6), key=lambda d: -d[2]); U = []
    for d in K:                                                               # el mismo mueble dos veces en la misma foto
        if not any(q[0] == d[0] and iou(q[3][None], d[3][None])[0] > 0.6 for q in U): U.append(d)
    K = U; cen, mi = [], []
    for k, d in enumerate(K):                                                 # cada recuadro, con el grupo que tiene al lado (dos de la misma foto son dos muebles)
        for j in sorted(range(len(cen)), key=lambda j: np.hypot(*(cen[j][:2] - d[4][:2])))[:4]:
            if np.hypot(*(cen[j][:2] - d[4][:2])) > r: j = None; break
            if any(K[m][0] == d[0] for m in mi[j]): continue
            mi[j].append(k); cen[j] = np.median([K[m][4] for m in mi[j]], 0); break
        else: j = None
        if j is None: cen.append(np.array(d[4])); mi.append([k])
    otra = True
    while otra:                                                               # grupos vecinos que nunca salen juntos: el mismo
        otra = False
        for a in range(len(mi)):
            for b in range(a + 1, len(mi)):
                if mi[a] and mi[b] and np.hypot(*(cen[a][:2] - cen[b][:2])) < 0.8 * r:
                    fa, fb = {K[m][0] for m in mi[a]}, {K[m][0] for m in mi[b]}
                    if len(fa & fb) <= 0.1 * min(len(fa), len(fb)): mi[a] += mi[b]; mi[b] = []; cen[a] = np.median([K[m][4] for m in mi[a]], 0); otra = True
    FF, QQ, SS = np.array([d[0] for d in K], int), np.array([d[3] for d in K]).reshape(-1, 4), np.array([d[2] for d in K]); E = []
    for j in range(len(mi)):
        if len({K[m][0] for m in mi[j]}) < nmin: continue
        k = np.array(mi[j][:40]); a = ajustar(V, FF[k], QQ[k], SS[k], cen[j], gr)
        if a: E.append(dict(b=a[0]))
    for _ in range(vueltas):                                                  # reparto de los recuadros entre las cajas y otra vez a ajustar
        if not E: break
        R = [recuadros(V, e["b"]) for e in E]; suyos = [[] for _ in E]; N = []
        for f in np.unique(FF):
            i = np.where(FF == f)[0]; M = np.array([iou(R[a][0][f][None], QQ[i]) if R[a][2][f] and R[a][1][f] > 0.15 else np.zeros(len(i)) for a in range(len(E))])
            for a, b in zip(*linear_sum_assignment(-M)):
                if M[a, b] > 0.3: suyos[a].append(i[b])
        for e, k, q in zip(E, suyos, R):
            if len(k) < nmin: continue
            k = np.array(k); k = k[np.argsort(-SS[k])][:40]; a = ajustar(V, FF[k], QQ[k], SS[k], e["b"][:2], gr, ini=e["b"])
            if a and _ == vueltas - 1 and CFG.get("revisor_giros", False) and len(k) >= 5 and np.average(a[1], weights=SS[k]) < 0.86:      # (24 dic) ¿encaja mejor en diagonal? Tiene que notarse: menos error y mejor caída sobre los recuadros
                g_ = ajustar(V, FF[k], QQ[k], SS[k], a[0][:2], gr, ini=a[0], giros=True)
                if g_ and g_[2] < 0.80 * a[2] and np.average(g_[1], weights=SS[k]) > np.average(a[1], weights=SS[k]) + 0.03 and 8 < abs(math.degrees(math.remainder(g_[0][4], math.pi / 2))): a = g_
            if a: N.append(dict(b=a[0], iou=float(np.average(a[1], weights=SS[k])), n=int((a[1] > 0.45).sum()), s=float(SS[k].mean()), ns=float(SS[k][a[1] > 0.45].sum()), k=k, coste=a[2]))
        E = []
        for e in sorted(N, key=lambda e: -e["ns"]):
            if not any(pisar(e["b"], q["b"])[0] > 0.45 for q in E): E.append(e)
    if CFG.get("revisor_uniones", False) and len(E) > 1: E += uniones(V, E, FF, QQ, SS, gr)
    for e in E: e.pop("k", None); e.pop("coste", None)
    return E


def uniones(V, E, FF, QQ, SS, gr, tope=8):
    """(24 dic) un mueble largo visto de cerca sale a trozos: cada foto coge una parte y salen varias cajas en fila. Si dos cajas vecinas casi nunca salen a la vez en la misma foto, se prueba con una sola
    que explique los recuadros de las dos; se añade como otra candidata (las partes se quedan: ya elegirá el que decide)"""
    lar = {"chair": 0.75, "table": 3.0, "sofa": 3.6, "cabinet": 4.0, "bed": 2.3, "electro": 0.8}[gr]; L = list(E); U = []; prob = set()
    for _ in range(2):
        P = []
        for i, a in enumerate(L):
            for j in range(i):
                b = L[j]; c = tuple(sorted((id(a), id(b))))
                if c in prob or "k" not in a or "k" not in b: continue
                d = math.hypot(a["b"][0] - b["b"][0], a["b"][1] - b["b"][1]); m = (max(a["b"][2:4]) + max(b["b"][2:4])) / 2
                if d > m + 0.35 or min(a["b"][6], b["b"][6]) - max(a["b"][5], b["b"][5]) < 0.4 * min(a["b"][6] - a["b"][5], b["b"][6] - b["b"][5]): continue
                fa, fb = set(FF[a["k"]].tolist()), set(FF[b["k"]].tolist())
                if len(fa & fb) > 0.2 * min(len(fa), len(fb)): continue        # salen juntas: son dos
                P.append((d, a, b)); prob.add(c)
        N = []
        for d, a, b in sorted(P, key=lambda q: q[0])[:tope]:
            k = np.array(sorted(set(a["k"].tolist()) | set(b["k"].tolist()))); q = np.concatenate([_planta(a["b"]), _planta(b["b"])]); x0, y0, x1, y1 = *q.min(0), *q.max(0)
            if max(x1 - x0, y1 - y0) > lar: continue
            k = k[np.argsort(-SS[k])][:50]; r = ajustar(V, FF[k], QQ[k], SS[k], ((x0 + x1) / 2, (y0 + y1) / 2), gr, ini=((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, 0.0, min(a["b"][5], b["b"][5]), max(a["b"][6], b["b"][6])))
            if not r or np.average(r[1], weights=SS[k]) < 0.5: continue
            if any(pisar(r[0], e["b"])[0] > 0.82 for e in L + N): continue
            N.append(dict(b=r[0], iou=float(np.average(r[1], weights=SS[k])), n=int((r[1] > 0.45).sum()), s=float(SS[k].mean()), ns=float(SS[k][r[1] > 0.45].sum()), k=k, coste=r[2]))
        U += N; L += N
        if not N: break
    return U


# ------------------------------------------------------------------ 2) qué se sabe de cada caja
NOMBRES = ["del_programa", *CLS, "fuerza", "l_fuerza", "fotos", "l_fotos", "visible", "razon", "me_max", "me_3", "me_media", "angulo", "distancia", "da", "pasa", "rayos", "relleno", "tapa", "encima", "otro_igual", "otro_distinto", "clase", "otra_clase",
           "t_largo", "t_ancho", "l_largo", "l_ancho", "z0", "z1", "alto", "a_la_pared", "fuera", "iou", "nota", "n", "candidatas",
           "a_mesa", "a_sofa", "sillas_cerca", "a_silla", "peso"]
# preguntas de la mirada de cerca (SigLIP2): lo que puede ser un recorte
PREGUNTAS = {"chair": ["a chair", "an office chair", "a stool", "a bar stool", "an armchair"], "table": ["a dining table", "a coffee table", "a side table", "a desk", "a glass table"], "sofa": ["a sofa", "a corner sofa", "an ottoman or footstool"],
             "cabinet": ["a cabinet", "a wardrobe with doors", "kitchen base cabinets with a countertop", "wall-mounted kitchen cupboards", "a chest of drawers", "a sideboard", "a built-in closet", "a kitchen island"], "shelf": ["a bookcase full of things", "a wall shelf"],
             "bed": ["a bed"], "electro": ["a refrigerator", "an oven", "a stove", "a washing machine", "a dishwasher", "a kitchen range hood", "a microwave"], "puerta": ["an open door", "a closed interior door", "a doorway with a door frame", "a shower door"],
             "pared": ["a plain painted wall", "the corner of a wall", "a tiled wall", "a ceiling", "the floor of a room"], "espejo": ["a mirror on the wall"], "ventana": ["a window", "a curtain", "a window blind"], "bano": ["a bathroom sink", "a toilet", "a bathtub"],
             "tele": ["a television", "a computer monitor"], "otro": ["a radiator", "a fireplace", "a piano", "a staircase", "a plant in a pot", "a lamp", "a cardboard box", "a pile of clothes", "a rug", "a picture on the wall", "boxes and clutter"]}
MIRADA = list(PREGUNTAS)


def vale(gr, l): return float(l == TV) if gr == "tv" else 1.0 if l in CLS[gr] else CASI.get((gr, GRUPO.get(l)), 0.0)


def mirar(V, dets, X, B, K, uv, z, DZ, celda=16):
    """K: cajas candidatas (dict con tipo, medidas y «de»: P del programa, U del revisor) → dict con lo que explica cada una (G), cómo se pisan (O) y sus rasgos (F)"""
    n, nf = len(K), len(DZ); ff, ll, ss = np.array([d[0] for d in dets], int), np.array([d[1] for d in dets], int), np.array([d[2] for d in dets], float); bb = np.array([d[3] for d in dets], float).reshape(-1, 4); gr = [grupo(o["tipo"]) for o in K]
    T = {h: np.array([vale(h, l) for l in range(len(ID))]) for h in (*CLS, "tv")}; Q, VIS, F = np.zeros((n, len(dets)), np.float32), np.zeros((n, nf), np.float32), []; b_ = [bx(o) for o in K]; REC = []
    for a, b in enumerate(b_):
        r, fr, ok = recuadros(V, b); REC.append((r, ok))
        if len(dets): Q[a] = np.where(ok[ff], iou(r[ff], bb), 0)
        zz = V.proy(esquinas(b))[1]
        for f in np.where(ok & (fr > 0.3))[0]:
            x0, y0, x1, y1 = (r[f] / celda).astype(int); w = DZ[f][y0:y1 + 1, x0:x1 + 1]; w = w[np.isfinite(w)]; VIS[a, f] = fr[f] * (float((w > zz[f].min() * 0.92 - 0.1).mean()) if len(w) > 3 else 0.5)
    G = np.stack([ss * T[h][ll] * np.clip((Q[a] - 0.35) / 0.4, 0, 1) for a, h in enumerate(gr)]) if n and len(dets) else np.zeros((n, len(dets))); me = np.zeros((n, nf)); O, I = np.zeros((n, n)), np.zeros((n, n))
    for f in range(nf):
        i = ff == f
        if i.any() and n: me[:, f] = G[:, i].max(1)
    for a in range(n):
        for c in range(a + 1, n):
            u, m = pisar(b_[a], b_[c]); I[a, c] = I[c, a] = u
            if {gr[a], gr[c]} != {"chair", "table"}: O[a, c] = O[c, a] = m     # (una silla metida bajo la mesa es lo normal)
    for a, (o, b, h) in enumerate(zip(K, b_, gr)):
        v = VIS[a]; ok = np.where(me[a] > 0.25)[0]; cen = np.array([b[0], b[1], (b[5] + b[6]) / 2]); d = cen - V.C[ok]; l = np.maximum(1e-6, np.linalg.norm(d, axis=1)); d = d / l[:, None]; ang = float(np.degrees(np.arccos(np.clip((d @ d.T).min(), -1, 1)))) if len(ok) > 1 else 0.0; dist = float(np.median(l)) if len(ok) else 9.0
        zz = V.proy(esquinas(b))[1]; H = [0.0, 0.0, 0.0]
        for f in np.argsort(-v)[:24]:                                         # ¿las miradas dan en la caja, o la atraviesan y siguen?
            if v[f] < 0.15 or not REC[a][1][f]: continue
            x0, y0, x1, y1 = REC[a][0][f]; mx, my = (x1 - x0) * 0.18, (y1 - y0) * 0.18; w = DZ[f][int((y0 + my) / celda):int((y1 - my) / celda) + 1, int((x0 + mx) / celda):int((x1 - mx) / celda) + 1]; w = w[np.isfinite(w)]
            if len(w) < 4: continue
            lo, hi = zz[f].min(), zz[f].max(); H[0] += float(((w > lo * 0.95 - 0.08) & (w < hi * 1.03 + 0.1)).mean()); H[1] += float((w >= hi * 1.03 + 0.1).mean()); H[2] += 1
        c, s = math.cos(b[4]), math.sin(b[4]); p = X[(np.abs(X[:, 0] - b[0]) < 0.6 * (b[2] + b[3]) + 0.1) & (np.abs(X[:, 1] - b[1]) < 0.6 * (b[2] + b[3]) + 0.1)] - cen; lx, ly = c * p[:, 0] + s * p[:, 1], -s * p[:, 0] + c * p[:, 1]; q = (np.abs(lx) < b[2] / 2 + 0.04) & (np.abs(ly) < b[3] / 2 + 0.04); lx, ly, zq = lx[q], ly[q], p[q, 2] + cen[2]
        ncel = max(1.0, (b[2] / 0.08 + 1) * (b[3] / 0.08 + 1)); cel = lambda m_: len(np.unique(np.floor(np.c_[lx[m_], ly[m_]] / 0.08).astype(int), axis=0)) / ncel if m_.any() else 0.0; m1 = (zq > b[5] + 0.08) & (zq < b[6] + 0.06)
        ot = [I[a, k] for k in range(n) if K[k]["de"] != o["de"] and gr[k] == h] + [0.0]; od = [I[a, k] for k in range(n) if K[k]["de"] != o["de"] and gr[k] != h] + [0.0]; Gx = {g_: float((ss * np.isin(ll, CLS[g_]) * np.clip((Q[a] - 0.35) / 0.4, 0, 1)).sum()) for g_ in CLS}; mio, otra = Gx.get(h, float(G[a].sum())), max(x for g_, x in Gx.items() if g_ != h)
        (la, an), sg = MED[h][:2]; l1, l2 = math.log(max(0.05, b[2], b[3])), math.log(max(0.05, min(b[2], b[3]))); sup, nfo, nv = float(G[a].sum()), int(len(ok)), float(v.sum()); nn = max(1.0, H[2]); me_ = np.sort(me[a])
        F.append([o["de"] == "P", *(h == g_ for g_ in CLS), sup, math.log1p(sup), nfo, math.log1p(nfo), nv, nfo / max(1.0, nv), float(me_[-1]) if nf else 0.0, float(me_[-3:].mean()) if nf else 0.0, float((me[a] * v).sum() / max(0.5, nv)), ang, dist, H[0] / nn, H[1] / nn, H[2],
                  cel(m1), cel(np.abs(zq - b[6]) < 0.06), min(3.0, float(((zq > b[6] + 0.12) & (zq < b[6] + 0.5)).sum()) / max(1, m1.sum())), max(ot), max(od), mio / (mio + otra + 0.3), otra, (l1 - math.log(la)) / sg, (l2 - math.log(an)) / sg, l1, l2, b[5], b[6], max(0.05, b[6] - b[5]),
                  min(abs(b[0] - B["x0"]), abs(B["x1"] - b[0]), abs(b[1] - B["y0"]), abs(B["y1"] - b[1])), max(0, B["x0"] - b[0], b[0] - B["x1"], B["y0"] - b[1], b[1] - B["y1"]), o.get("iou", 0.5), o.get("s", 0.5), o.get("n", 0), n])
    F = np.array(F, float).reshape(n, len(NOMBRES) - 5); F = np.c_[F, vecinos(K, gr, G), relacion(K, gr, G, O)]
    return dict(K=K, gr=gr, G=G, O=O, I=I, F=F, VIS=VIS, me=me, ll=ll, ss=ss, ff=ff, Q=Q)


def vecinos(K, gr, G):
    """las sillas van con una mesa, la mesita con el sofá…: a qué distancia está lo que suele ir al lado, y cuánto se ve esta caja comparada con las más vistas de la casa"""
    n = len(K); gr = np.array(gr); sup = G.sum(1); xy = np.array([[o["cx"], o["cy"]] for o in K]).reshape(n, 2); C = np.zeros((n, 5)); alto = np.sort(sup)[-3:].mean() if n else 1.0
    for a in range(n):
        d = np.hypot(*(xy - xy[a]).T); d[a] = 99; me, so, si = ((gr == h) & (sup > 2) for h in ("table", "sofa", "chair")); C[a] = [d[me].min() if me.any() else 9.0, d[so].min() if so.any() else 9.0, (d[si] < 1.3).sum(), d[si].min() if si.any() else 9.0, sup[a] / max(1.0, alto)]
    return C


RELACION = ["de_votos", "tele", "propio", "propio_clase", "gana", "gana_clase", "dentro_de", "tiene_dentro", "el_grande", "llena_de", "pisadas", "pisadas_mejores", "pisada_max", "clase_cerca", "puesto", "de_su_clase"]


def relacion(K, gr, G, O):
    """(24 dic) cada caja frente a las demás: cuánto de lo que explica no lo explica otra, si es un trozo de una más grande, cuántas la pisan y si esas se ven más"""
    n = len(K); E = np.zeros((n, len(RELACION))); gr = np.array(gr)
    if not n: return E
    tot = G.sum(1) + 1e-6; A = np.array([o["sx"] * o["sy"] for o in K]); xy = np.array([[o["cx"], o["cy"]] for o in K]); cero = np.zeros(G.shape[1])
    for a in range(n):
        ot = np.arange(n) != a; ms = ot & (gr == gr[a]); mg = G[ot].max(0) if ot.any() else cero; m1 = G[ms].max(0) if ms.any() else cero; usa = G[a] > 0.02; inter = O[a] * np.minimum(A[a], A); big, small = ms & (A > A[a] * 1.15), ms & (A < A[a] / 1.15)
        e = [K[a]["de"] == "V", gr[a] == "tv", np.maximum(0, G[a] - mg).sum() / tot[a], np.maximum(0, G[a] - m1).sum() / tot[a], (G[a][usa] >= mg[usa] - 1e-6).mean() if usa.any() else 0, (G[a][usa] >= m1[usa] - 1e-6).mean() if usa.any() else 0]
        den = inter[big] / A[a] if big.any() else np.zeros(1); e += [den.max(), (inter[small] / A[small]).max() if small.any() else 0, np.log1p(tot[np.where(big)[0][den.argmax()]]) - np.log1p(tot[a]) if den.max() > 0.4 else 0, min(3.0, inter[small].sum() / A[a]) if small.any() else 0]
        ov = ot & (O[a] > 0.25); d = np.hypot(*(xy - xy[a]).T); E[a] = e + [ov.sum(), (tot[ov] > tot[a]).sum(), min(10.0, (tot[ov] / tot[a]).max()) if ov.any() else 0, d[ms].min() if ms.any() else 9.0, (tot[ot] > tot[a]).mean() if ot.any() else 0, (gr == gr[a]).sum()]
    return E


def miradas(t, cams, r, cuales=None, n=2):
    """cada caja, recortada en sus dos mejores fotos y puesta derecha: ¿a qué se parece? → (cajas, MIRADA) con la probabilidad de cada cosa (−1 si no se ha mirado)"""
    import torch, verificador as ve
    from PIL import Image
    V = r["V"]; M = ve._siglip(); L = [q for k in MIRADA for q in PREGUNTAS[k]]; I, de = [], []; S = np.full((len(r["K"]), len(MIRADA)), -1.0)
    if "stx_revisor" not in M: M["stx_revisor"] = M["sp"](text=["This is a photo of " + q + "." for q in L], return_tensors="pt", padding="max_length", max_length=64)["input_ids"].to(M["sdev"])
    for a in (range(len(r["K"])) if cuales is None else cuales):
        q, _, _ = recuadros(V, bx(r["K"][a])); ar = (q[:, 2:] - q[:, :2]).prod(1) / V.wh.prod(1); v = r["VIS"][a] * np.sqrt(np.minimum(ar, 0.45)) * (1 + 0.5 * np.minimum(1, r["me"][a])); E = []
        for f in np.argsort(-v):
            if v[f] <= 0 or len(E) == n: break
            if all(abs(f - e) > 3 for e in E): E.append(int(f))
        for f in E:
            c = cams[f]; k = ve.giro(c); im = np.rot90(np.asarray(Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("RGB")), k); p = ve.girar_caja(tuple(q[f]), c.w, c.h, k); H, W = im.shape[:2]; m = 0.15 * max(p[2] - p[0], p[3] - p[1]); x = [int(max(0, p[0] - m)), int(max(0, p[1] - m)), int(min(W, p[2] + m)), int(min(H, p[3] + m))]
            if min(x[2] - x[0], x[3] - x[1]) >= 16: I.append(Image.fromarray(im[x[1]:x[3], x[0]:x[2]].copy())); de.append(a)
    P = []
    for i in range(0, len(I), 16):
        with torch.no_grad(): P.append(M["sm"](input_ids=M["stx_revisor"], **M["sp"](images=I[i:i + 16], return_tensors="pt").to(M["sdev"])).logits_per_image.softmax(-1).cpu().numpy())
    if not P: return S
    P = np.concatenate(P); de = np.array(de); i0 = 0; T = np.zeros((len(P), len(MIRADA)))
    for j, k in enumerate(MIRADA): T[:, j] = P[:, i0:i0 + len(PREGUNTAS[k])].sum(1); i0 += len(PREGUNTAS[k])
    for a in np.unique(de): S[a] = T[de == a].mean(0)
    return S


# ------------------------------------------------------------------ 3) elegir
_MOD = {}


def modelo(ruta=None):
    ruta = ruta or os.path.join(os.path.dirname(os.path.abspath(__file__)), "revisor_modelo.json")
    if ruta not in _MOD: _MOD[ruta] = json.load(open(ruta, encoding="utf8")) if os.path.exists(ruta) else None
    return _MOD[ruta]


def seguridad(m, F):
    """probabilidad de que cada caja sea un mueble de verdad: suma de árboles pequeños (nodo: rasgo, corte, izquierda, derecha, valor); si hay varias partes, la media de sus probabilidades"""
    if m.get("partes"): return np.mean([seguridad(q, F) for q in m["partes"]], 0)
    z = np.full(len(F), float(m["base"]))
    for A in m["arboles"]:
        f, t, i, d, v = (np.array(A[k]) for k in ("f", "t", "i", "d", "v")); n = np.zeros(len(F), int)
        while True:
            h = f[n] >= 0
            if not h.any(): break
            n = np.where(h, np.where(F[np.arange(len(F)), np.maximum(f[n], 0)] <= t[n], i[n], d[n]), n)
        z += float(m["paso"]) * v[n]
    return 1 / (1 + np.exp(-z))


def nota_de(m, r):
    """la seguridad de cada caja con lo aprendido en m, que puede no conocer los rasgos más nuevos (van siempre al final), ni la mirada de cerca, ni las cajas levantadas"""
    if m.get("ojos") and any(r.get(k) is None for k in ("D", "L", "S")): m = m["sin_ojos"]      # (25 dic) si falta algo, lo aprendido sin el segundo detector
    L_ = np.c_[r["L"], r["D"]] if m.get("ojos") else r.get("L")
    if m.get("levantadas") and r.get("L") is None: m = m["sin_levantar"]
    if m.get("mirada") and r.get("S") is None: m = m["sin_mirada"]
    q = m.get("rasgos", len(NOMBRES)); q = q if isinstance(q, int) else len(q) - (len(MIRADA) if m.get("mirada") else 0) - (L_.shape[1] if m.get("levantadas") else 0)
    return seguridad(m, np.concatenate([r["F"][:, :q]] + ([L_] if m.get("levantadas") else []) + ([r["S"]] if m.get("mirada") else []), 1))


def contexto(r, p, **reglas):
    """(26 dic) cada caja, sabiendo ya cómo de seguras son las demás: si hay otra mejor que explica lo mismo, si se queda sola, qué tiene cerca y a qué altura está la de su clase más próxima → rasgos para la segunda vuelta"""
    n = len(p); gr = np.asarray(r["gr"]); O, G, K = r["O"], r["G"], r["K"]; xy = np.array([[o["cx"], o["cy"]] for o in K]).reshape(n, 2); A = np.array([o["sx"] * o["sy"] for o in K]); z1 = np.array([o["z1"] for o in K]); tot = G.sum(1) + 1e-6; F = []; L = elegir(r, p, **reglas); en = np.zeros(n, bool); en[L] = True; cero = np.zeros(G.shape[1])
    for a in range(n):
        ot = np.arange(n) != a; mi = ot & (gr == gr[a]); s = ot & en; ov = O[a] * ot; d = np.hypot(*(xy - xy[a]).T); ce = O[a] > 0.2; m1, m2 = mi & ce, ot & ~mi & ce; may = ot & (p > p[a]); mg = G[may].max(0) if may.any() else cero
        f = [p[a], en[a], max((ov * p * mi).max(), 0), max((ov * p * (ot & ~mi)).max(), 0), (p[m1] > p[a]).sum(), (p[m2] > p[a]).sum(), p[m1].max() if m1.any() else 0, p[m2].max() if m2.any() else 0, np.maximum(0, G[a] - mg).sum() / tot[a], np.maximum(0, G[a] - (G[s].max(0) if s.any() else 0)).sum() / tot[a]]
        for g in ("chair", "table", "sofa", "cabinet", "bed", "electro"): q = s & (gr == g); f += [(p[q] * np.exp(-(d[q] / 1.5) ** 2)).sum(), d[q].min() if q.any() else 9.0]
        f += [(en & (gr == gr[a])).sum(), en.sum(), p[mi].max() if mi.any() else 0]; q = s & (gr == gr[a]) & (O[a] < 0.2)
        if q.any(): j = np.where(q)[0][np.argmin(d[q])]; f += [abs(z1[j] - z1[a]), abs(math.sin(K[j]["yaw"] - K[a]["yaw"]) * math.cos(K[j]["yaw"] - K[a]["yaw"])), math.log(A[a] / max(0.01, A[j]))]
        else: f += [9, 1, 0]
        F.append(f)
    return np.array(F, float).reshape(n, -1)


def con_segunda(m, r, pr):
    """(26 dic) la segunda vuelta: 122 casas por turnos, 77,4 → 78,2 (y con las reglas elegidas sin mirar, 76,5 → 77,7) → (seguridad, reglas para elegir)"""
    q = m.get("segunda")
    if not q or not CFG.get("revisor_segunda_vuelta", True) or any(r.get(k) is None for k in ("D", "L", "S")) or not len(pr): return pr, m["elegir"]
    X = np.concatenate([r["F"], r["L"], r["D"], r["S"], contexto(r, pr, **q["reglas"])], 1)
    if X.shape[1] != q["rasgos"]: return pr, m["elegir"]
    return (pr + seguridad(q, X)) / 2, q["elegir"]


def elegir(r, pr, corte=0.45, repetir=0.9, pisado=0.3):
    """de más segura a menos, sin pisarse y restando lo que ya explican las elegidas"""
    n = len(pr); G, O = r["G"], r["O"]
    if CFG.get("revisor_encastrados", True) and r.get("gr") is not None and n:      # (24 dic) el horno, la placa o el lavavajillas van metidos en el mueble de la cocina: no se quitan el sitio (174 casas: 73,4 → 73,8)
        g_ = np.asarray(r["gr"]); m_ = (g_[:, None] == "cabinet") & (g_[None] == "electro"); O = np.where(m_ | m_.T, 0.0, O)
    tot = G.sum(1); cur = np.zeros(G.shape[1]); S = []; libre = np.ones(n, bool)
    while libre.any():
        nuevo = np.where(tot < 0.5, 1.0, np.maximum(G - cur[None], 0).sum(1) / np.maximum(1e-6, tot)); v = pr * (1 - repetir * (1 - nuevo)); v[~libre] = -1; a = int(v.argmax())
        if v[a] < corte: break
        S.append(a); libre[a] = False; cur = np.maximum(cur, G[a]); libre &= O[a] < pisado
    return S


TIPO = {"chair": "silla", "table": "mesa", "sofa": "sofa", "cabinet": "armario", "bed": "cama", "electro": "electrodomestico", "tv": "tele"}


def candidatas(V, rec, X, B, objetos, lev=None):
    """cajas del programa (P) + cajas del revisor (U, juntando recuadros por la nube) + cajas por votación (V, votar.py) + cajas levantadas foto a foto y juntadas (B, levantar.py). rec: recuadros (f, clase, nota, caja); lev: lo que da levantar.levantar"""
    uv, z, DZ = lejos(V, X); dets = situar(V, X, rec, uv, z, DZ); K = [dict(tipo=o["tipo"], **{k: float(o["caja"][k]) for k in ("cx", "cy", "sx", "sy", "yaw", "z0", "z1")}, de="P", obj=o) for o in objetos if grupo(o["tipo"])]
    def pon(gr, e, de): b = e["b"]; K.append(dict(tipo=TIPO[gr], cx=float(b[0]), cy=float(b[1]), sx=float(b[2]), sy=float(b[3]), yaw=float(b[4]), z0=float(b[5]), z1=float(b[6]), de=de, iou=e["iou"], n=e["n"], s=e["s"]))
    for gr in CLS:
        for e in cajas(V, dets, B, gr): pon(gr, e, "U")
    if CFG.get("revisor_votar", False):
        import votar as vo
        for gr in (*CLS, *(["tv"] if con_teles() else [])):
            ya = [bx(o) for o in K if grupo(o["tipo"]) == gr]
            for e in vo.votar(V, dets, B, gr):
                if not any(vo.repetida(e["b"], q) for q in ya): pon(gr, e, "V")
    if lev:
        import levantar as lv
        for e in [e for e in lv.fundir(lev) if e["n"] > 1 or e["peso"] > 0.25][:int(CFG.get("levantadas_max", 70))]:
            if not any(grupo(o["tipo"]) == e["gr"] and lv.pisan(bx(o), e["b"])[0] > 0.88 for o in K): pon(e["gr"], dict(b=e["b"], iou=e["acuerdo"], n=e["n"], s=e["s"]), "B")
    r = dict(mirar(V, dets, X, B, K, uv, z, DZ), V=V)
    if lev is not None:
        import levantar as lv
        r["L"] = lv.rasgos(K, r["gr"], lev, sorted({q["f"] for q in lev}), r["VIS"])
    return r


# ------------------------------------------------------------------ dentro del programa
def recuadros_de(t, cams, minimo=0.1, volteada=False):
    """el detector propio, sin máscaras y con exigencia muy baja, en todas las fotos elegidas (con caché) → [(nº de foto, clase, nota, caja en píxeles de la foto)]. volteada: mirando cada foto en un espejo (lo que falla
    por casualidad falla en otro sitio)"""
    import torch
    from PIL import Image
    import etapa_objetos as eo
    from comun import CFG
    from transformers import RTDetrImageProcessor, RTDetrV2ForObjectDetection
    ruta = str(CFG.get("modelo_propio", "")); fi = f"{os.path.basename(ruta)}|{len(cams)}|{cams[0].nombre}|{cams[-1].nombre}"; ca = t.ruta("recuadros_rv.pkl" if volteada else "recuadros_rt.pkl"); D = pickle.load(open(ca, "rb")) if os.path.exists(ca) else {}
    if D.get("firma") != fi:
        dev = "cuda" if torch.cuda.is_available() else "cpu"
        if "rtdetr" in eo._MODELOS: pr, m = eo._MODELOS["rtdetr"][:2]
        else: pr, m = RTDetrImageProcessor.from_pretrained(ruta), RTDetrV2ForObjectDetection.from_pretrained(ruta).to(dev).eval()
        L = []
        for i in range(0, len(cams), 4):
            im = [Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("RGB") for c in cams[i:i + 4]]
            if volteada: im = [q.transpose(Image.FLIP_LEFT_RIGHT) for q in im]
            with torch.no_grad(): R = pr.post_process_object_detection(m(**pr(images=im, return_tensors="pt").to(dev)), threshold=minimo, target_sizes=torch.tensor([[c.h, c.w] for c in cams[i:i + 4]]))
            L += [[(int(l), round(float(s), 3), [round(float(x), 1) for x in b]) for l, s, b in zip(q["labels"], q["scores"], q["boxes"])] for q in R]
        if volteada: L = [[(l, s, [round(c.w - b[2], 1), b[1], round(c.w - b[0], 1), b[3]]) for l, s, b in q] for q, c in zip(L, cams)]
        D = dict(firma=fi, L=L); pickle.dump(D, open(ca, "wb"))
    return [(f, l, s, np.array(b, float)) for f, L in enumerate(D["L"]) for l, s, b in L if s >= 0.2]


DINO = "chair. stool. table. desk. sofa. armchair. cabinet. wardrobe. shelf. bed. refrigerator. oven. stove. dishwasher. washing machine. television. monitor."
DE_DINO = {"chair": 13, "stool": 12, "table": 14, "desk": 14, "sofa": 16, "armchair": 16, "cabinet": 0, "wardrobe": 0, "shelf": 2, "bed": 4, "refrigerator": 1, "oven": 9, "stove": 3, "dishwasher": 10, "washing machine": 6, "television": 15, "monitor": 15}


def desgirar(b, W, H, k):
    """una caja de la foto ya girada k cuartos (W × H) → la misma en la foto como estaba"""
    u0, v0, u1, v1 = b
    for _ in range(k): u0, v0, u1, v1 = H - v1, u0, H - v0, u1; W, H = H, W
    return u0, v0, u1, v1


def recuadros_dino(t, cams, fotos=45):
    """(24 dic) otro detector (GroundingDINO), que se equivoca en otras cosas, en unas cuantas fotos puestas derechas → (recuadros como los de recuadros_de, qué fotos se han mirado)"""
    import torch, verificador as ve, etapa_detalle as ed
    from PIL import Image
    from transformers import AutoProcessor, AutoModelForZeroShotObjectDetection
    sel = sorted(set(np.linspace(0, len(cams) - 1, min(fotos, len(cams))).round().astype(int).tolist())); fi = f"{len(cams)}|{cams[0].nombre}|{cams[-1].nombre}|{fotos}"; ca = t.ruta("recuadros_gd.pkl"); D = pickle.load(open(ca, "rb")) if os.path.exists(ca) else {}
    if D.get("firma") != fi:
        dev = "cuda" if torch.cuda.is_available() else "cpu"; G = "IDEA-Research/grounding-dino-base"; L = []
        if not ed._GD: ed._GD.update(p=AutoProcessor.from_pretrained(G), m=ed.acelera(AutoModelForZeroShotObjectDetection.from_pretrained(G).to(dev).eval()))
        for f in sel:
            c = cams[f]; k = ve.giro(c); im = Image.fromarray(np.ascontiguousarray(np.rot90(np.asarray(Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("RGB")), k))); W, H = im.size
            with torch.no_grad(): e = ed._GD["p"](images=im, text=DINO, return_tensors="pt", size=dict(shortest_edge=480, longest_edge=800)).to(dev); q = ed._GD["p"].post_process_grounded_object_detection(ed._GD["m"](**e), e.input_ids, threshold=0.15, text_threshold=0.15, target_sizes=[(H, W)])[0]
            for b, l, s in zip(q["boxes"].tolist(), q.get("text_labels", q.get("labels")), q["scores"].tolist()):
                n = next((v for z, v in DE_DINO.items() if str(l).startswith(z)), None); n = next((v for z, v in DE_DINO.items() if z in str(l)), None) if n is None else n
                if n is not None: L.append((f, n, round(float(s), 3), [round(float(x), 1) for x in desgirar(b, W, H, k)]))
        D = dict(firma=fi, L=L); pickle.dump(D, open(ca, "wb"))
    return [(f, l, s, np.array(b, float)) for f, l, s, b in D["L"]], sel


def recto(o): return abs(math.remainder(o["yaw"], math.pi / 2)) < 0.09


def _aabb(o):
    c, s = abs(math.cos(o["yaw"])), abs(math.sin(o["yaw"])); hx, hy = (o["sx"] * c + o["sy"] * s) / 2, (o["sx"] * s + o["sy"] * c) / 2; return np.array([o["cx"] - hx, o["cx"] + hx, o["cy"] - hy, o["cy"] + hy, o["z0"], o["z1"]])


def mezclar(p, u, gr):
    """el mismo mueble medido con la nube (p) y con los recuadros de las fotos (u): la media de las dos medidas se parece más a la real que cualquiera de ellas (81 casas de Apple)"""
    k = {"sofa": 0.75, "chair": 0.25}.get(gr, 0.5)
    if not recto(p):                                                          # girado: se queda con su giro y se centra un poco
        d = {k_: float(p[k_]) for k_ in ("cx", "cy", "sx", "sy", "yaw", "z0", "z1")}; d["cx"] += 0.5 * (u["cx"] - p["cx"]); d["cy"] += 0.5 * (u["cy"] - p["cy"])
        if gr == "chair": m = (u["sx"] + u["sy"]) / 2; d["sx"], d["sy"] = 0.4 * p["sx"] + 0.6 * m, 0.4 * p["sy"] + 0.6 * m
        d["z1"] = 0.5 * (p["z1"] + u["z1"]); return d
    a = k * _aabb(p) + (1 - k) * _aabb(u); lado = abs(math.sin(p["yaw"])) > 0.5; sx, sy = a[1] - a[0], a[3] - a[2]
    return dict(cx=float(a[0] + a[1]) / 2, cy=float(a[2] + a[3]) / 2, sx=float(sy if lado else sx), sy=float(sx if lado else sy), yaw=float(p["yaw"]), z0=float(a[4]), z1=float(a[5]))


def afinar_tapa(b, X, N, margen=0.10):
    """la altura de la tapa (mesa, mueble bajo) es la de su plano de puntos horizontales, si se ve: las fotos solas la dejan 2-3 cm arriba o abajo"""
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); p = X - [b["cx"], b["cy"], 0]; q = (np.abs(c * p[:, 0] + s * p[:, 1]) < b["sx"] / 2 - 0.03) & (np.abs(-s * p[:, 0] + c * p[:, 1]) < b["sy"] / 2 - 0.03) & (np.abs(X[:, 2] - b["z1"]) < margen) & (np.abs(N[:, 2]) > 0.8)
    if q.sum() < 60: return False
    z = X[q, 2]; h, e = np.histogram(z, bins=np.arange(b["z1"] - margen, b["z1"] + margen + 0.011, 0.01)); h = np.convolve(h, [1, 1, 1], "same"); k = np.where(h > 0.45 * h.max())[0].max(); m = np.abs(z - (e[k] + 0.005)) < 0.02; P = p[q][m]
    cel = len(np.unique(np.floor(np.c_[c * P[:, 0] + s * P[:, 1], -s * P[:, 0] + c * P[:, 1]] / 0.06).astype(int), axis=0)) / max(1.0, b["sx"] * b["sy"] / 0.0036)
    if cel < 0.12: return False
    b["z1"] = float(np.median(z[m])); return True


def dar_fondo(o, C):
    """un armario del que solo se midió el frente sale fino como un papel: se le da su fondo hacia atrás (al lado contrario de donde estaban las cámaras C), sin mover el frente"""
    b = o["caja"]; f = {"estanteria": 0.24, "electrodomestico": 0.55}.get(o["tipo"], 0.30 if b["z0"] > 0.9 else 0.42); k = "sy" if b["sy"] <= b["sx"] else "sx"
    if b[k] >= 0.55 * f: return False
    e = np.array([-math.sin(b["yaw"]), math.cos(b["yaw"])]) if k == "sy" else np.array([math.cos(b["yaw"]), math.sin(b["yaw"])]); s = -1.0 if float(np.median((C[:, :2] - [b["cx"], b["cy"]]) @ e)) > 0 else 1.0; d = (f - b[k]) / 2 * s; b["cx"] = float(b["cx"] + e[0] * d); b["cy"] = float(b["cy"] + e[1] * d); b[k] = f; return True


def afinar_caras(o, X, N, C, margen=0.13):
    """las caras de un armario o un aparato que miran a las cámaras son planos con miles de puntos: la cara va exactamente ahí (los recuadros de las fotos la dejan unos centímetros dentro o fuera). La de detrás no se toca"""
    b = o["caja"]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); ex, ey = np.array([c, s]), np.array([-s, c]); q = (np.hypot(X[:, 0] - b["cx"], X[:, 1] - b["cy"]) < 0.6 * math.hypot(b["sx"], b["sy"]) + 0.3) & (X[:, 2] > b["z0"] + 0.05) & (X[:, 2] < b["z1"] - 0.03); P, M = X[q], N[q]; hechas = 0
    for e, f, k, l in ((ex, ey, "sx", "sy"), (ey, ex, "sy", "sx")):
        for sg in (1.0, -1.0):
            n = e * sg; d0 = b[k] / 2; cen = np.array([b["cx"], b["cy"]])
            if float(np.median((C[:, :2] - cen) @ n)) < d0 + 0.1: continue     # esa cara no se ve
            t = (P[:, :2] - cen) @ n; u = (P[:, :2] - cen) @ f; m = (np.abs(M[:, :2] @ n) > 0.8) & (np.abs(u) < b[l] / 2 - 0.02) & (np.abs(t - d0) < margen)
            if m.sum() < 80: continue
            H, E = np.histogram(t[m], bins=np.arange(d0 - margen, d0 + margen + 0.011, 0.01)); H = np.convolve(H, [1, 1, 1], "same"); area = max(1.0, b[l] * (b["z1"] - b["z0"]) / 0.0049); mejor = None
            for i in np.argsort(-H)[:12]:                                     # el plano que más cara cubre; entre dos parecidos, el de fuera
                if H[i] < 0.25 * H.max(): break
                w = m & (np.abs(t - (E[i] + 0.005)) < 0.015); cub = len(np.unique(np.floor(np.c_[u[w], P[w, 2]] / 0.07).astype(int), axis=0)) / area
                if cub > 0.15 and (mejor is None or cub > 1.25 * mejor[0] or cub > 0.8 * mejor[0] and E[i] > mejor[1] + 0.012): mejor = (cub, E[i], float(np.median(t[w])))
            if mejor is None: continue
            d = mejor[2] - d0
            if b[k] + d < 0.12: continue
            b[k] = float(b[k] + d); b["cx"] = float(b["cx"] + n[0] * d / 2); b["cy"] = float(b["cy"] + n[1] * d / 2); hechas += 1
    return hechas


def unir_mesas(t, objs, hueco=0.12, lleno=0.75, dz=0.10):
    """(24 dic) una mesa larga llena de cosas salía partida en dos o tres, una al lado de otra o medio pisadas: si tienen la misma altura y juntas hacen un rectángulo, son la misma"""
    n = 0
    while True:
        me = None; M = [o for o in objs if o["tipo"] == "mesa" and o["caja"]["z1"] > 0.55 and recto(o["caja"])]
        for i, a in enumerate(M):
            for b in M[i + 1:]:
                if abs(a["caja"]["z1"] - b["caja"]["z1"]) > dz: continue
                A, B = _aabb(a["caja"]), _aabb(b["caja"]); gx, gy = max(A[0], B[0]) - min(A[1], B[1]), max(A[2], B[2]) - min(A[3], B[3])
                if max(gx, gy) > hueco: continue
                if CFG.get("mesas_de_verdad_dos", True) and all((o.get("levantado") or 0) >= 6 and (o.get("levantado_acuerdo") or 0) >= 0.7 for o in (a, b)) and max(0, -gx) * max(0, -gy) < 0.25 * min((A[1] - A[0]) * (A[3] - A[2]), (B[1] - B[0]) * (B[3] - B[2])): continue      # (25 dic) la mesa de despacho y la consola de cristal de al lado: cada una se ve entera, por su cuenta, en seis fotos o más. De una partida, unas fotos ven la mitad y otras la mesa entera
                U = (min(A[0], B[0]), max(A[1], B[1]), min(A[2], B[2]), max(A[3], B[3])); w, h = U[1] - U[0], U[3] - U[2]; f = ((A[1] - A[0]) * (A[3] - A[2]) + (B[1] - B[0]) * (B[3] - B[2]) - max(0, -gx) * max(0, -gy)) / (w * h)
                if f >= lleno and max(w, h) < 4.2 and min(w, h) < 1.6 and (me is None or f > me[0]): me = (f, a, b, U)
        if me is None: return n
        _, a, b, U = me; a, b = (a, b) if a["caja"]["sx"] * a["caja"]["sy"] >= b["caja"]["sx"] * b["caja"]["sy"] else (b, a); a["caja"].update(cx=(U[0] + U[1]) / 2, cy=(U[2] + U[3]) / 2, sx=U[1] - U[0], sy=U[3] - U[2], yaw=0.0, z0=min(a["caja"]["z0"], b["caja"]["z0"]), z1=max(a["caja"]["z1"], b["caja"]["z1"]))
        if a.get("idx") is not None and b.get("idx") is not None: a["idx"] = sorted(set(a["idx"]) | set(b["idx"]))
        objs[:] = [o for o in objs if o is not b]; n += 1; t.log(f"{a.get('nombre', 'mesa')} y {b.get('nombre', 'mesa')} son la misma: {U[1] - U[0]:.2f} × {U[3] - U[2]:.2f} m")


def tipo_de(o, r, a):
    """qué clase de mueble es una caja del revisor"""
    gr = r["gr"][a]; alto, l, w = o["z1"], max(o["sx"], o["sy"]), min(o["sx"], o["sy"])
    if gr == "cabinet":
        s = {c: float((r["ss"] * (r["ll"] == c) * np.clip((r["Q"][a] - 0.35) / 0.4, 0, 1)).sum()) for c in (0, 2)}; return "estanteria" if s[2] > 1.2 * s[0] else ("mueble_bajo" if alto < 1.05 and o["z0"] < 0.4 else "armario")
    if gr == "table": return "mesita" if l < 0.62 and alto < 0.65 else "mesa"
    if gr == "sofa": return "sillon" if l < 1.2 else "sofa"
    return TIPO[gr]


def sin_teles_dobles(t, objs):
    """(25 dic) dos teles en el mismo sitio son una: se queda la más segura"""
    T = sorted((o for o in objs if o["tipo"] == "tele"), key=lambda o: -(o.get("seguridad") or 0) - 0.01 * min(20, o.get("detecciones") or 0)); fu = []
    for i, o in enumerate(T):
        a = o["caja"]; la = max(a["sx"], a["sy"])
        for q in T[:i]:
            b = q["caja"]; lb = max(b["sx"], b["sy"])
            if any(q is f for f in fu): continue
            if math.hypot(a["cx"] - b["cx"], a["cy"] - b["cy"]) < 0.35 * min(la, lb) + 0.05 and min(a["z1"], b["z1"]) - max(a["z0"], b["z0"]) > 0.4 * min(a["z1"] - a["z0"], b["z1"] - b["z0"]): fu.append(o); break
    if fu: t.log(f"{len(fu)} tele(s) dos veces en el mismo sitio: fuera")
    return [o for o in objs if not any(o is f for f in fu)]


def revisar(t, objetos, cams, med, X, C, guardar=False, N=None):
    """→ la lista de muebles revisada: quita los que las fotos no respaldan, añade los que faltaban y afina las medidas de los demás"""
    from comun import CFG
    import etapa_objetos as eo
    m = modelo(); guardar = guardar or CFG.get("revisor_guardar"); Xs = X[::max(1, len(X) // 150000)].astype(float); todas = cams[::max(1, round(len(cams) / int(CFG.get("revisor_fotos", 180))))]; rec = recuadros_de(t, todas)

    LE = None
    if CFG.get("revisor_levantar", True):                                     # (24 dic) cada recuadro, levantado a su caja 3D (levantar.py)
        try:
            import levantar as lv, escala_real
            k_, du_, _ = escala_real.estimar(objetos, [c.C[2] for c in cams], med["alto"]); LE = lv.guardadas(t, todas, rec, k_, int(CFG.get("levantar_fotos", (m or {}).get("levantar_fotos", 60)))); t.log(f"cajas levantadas: {len(LE)} (escala × {k_:.3f} ± {du_:.1%})")
        except Exception as e_: t.log(f"sin levantar cajas: {e_}")

    def datos(paso, mirada):
        sel = todas[::paso]; r = candidatas(Vistas(sel), [(f // paso, l, s, b) for f, l, s, b in rec if f % paso == 0], Xs, med["caja"], objetos, lev=None if LE is None or not (guardar or (m or {}).get("levantadas")) else [dict(q, f=q["f"] // paso) for q in LE if q["f"] % paso == 0]); r["fotos"] = len(sel)
        if mirada and r["K"] and CFG.get("revisor_mirada", True):
            try: r["S"] = miradas(t, sel, r)
            except Exception as e_: t.log(f"revisor sin mirada de cerca: {e_}")
        if (guardar or (m or {}).get("ojos")) and r["K"] and CFG.get("revisor_ojos", True):      # (25 dic) y lo que ve ahí el segundo detector
            try: import segundo; pr_ = lambda i: None if todas[i].profundidad() is None else todas[i].profundidad() * float(todas[i].d.get("escala", 1.0)); Z_ = segundo.mirar(t, todas); r["D"] = segundo.rasgos(Vistas(todas), r["K"], r["gr"], Z_, pr_); t.log(f"segundo detector: {len(Z_)} fotos, {sum(len(q['ve']) for q in Z_.values())} recuadros; ve lo mismo en {int((r['D'][:, 5] > 0.3).sum())} de {len(r['K'])} cajas"); [c.libre() for c in todas]
            except Exception as e_: t.log(f"revisor sin segundo detector: {type(e_).__name__} {e_}")
        return r
    if guardar: q = datos(1, True); pickle.dump({k: ([{a: b for a, b in o.items() if a != "obj"} for o in v] if k == "K" else v) for k, v in q.items() if k != "V"}, open(t.ruta("revisor_datos.pkl"), "wb"))
    if m is None: t.log("revisor: falta revisor_modelo.json"); return objetos
    paso = max(1, round(len(todas) / int(m.get("fotos", 90)))); r = q if guardar and paso == 1 else datos(paso, bool(m.get("mirada"))); K = r["K"]   # tantas fotos como cuando aprendió
    if not K: return objetos
    pr, re_ = con_segunda(m, r, nota_de(m, r)); S = elegir(r, pr, **re_)
    try: t.escribir("candidatos.json", [dict(gr=str(r["gr"][a]), de=K[a]["de"], p=round(float(pr[a]), 3), si=bool(a in S), nombre=(K[a].get("obj") or {}).get("nombre"), **{k: round(float(K[a][k]), 2) for k in ("cx", "cy", "sx", "sy", "yaw", "z0", "z1")}) for a in np.argsort(-pr)[:160]])      # (26 dic) lo que se miró y con cuánta seguridad, elegido o no: para saber por qué falta un mueble
    except Exception as e_: t.log(f"candidatos sin apuntar: {e_}")
    quedan = {id(K[a]["obj"]): a for a in S if K[a]["de"] == "P"}; out = []; fuera = []; nuevos = 0
    pareja = lambda a: max((b for b in range(len(K)) if K[b]["de"] != K[a]["de"] and r["gr"][b] == r["gr"][a] and r["I"][a, b] > 0.25), key=lambda b: r["G"][b].sum(), default=None)
    for o in objetos:
        if grupo(o["tipo"]) is None: out.append(o); continue                  # (25 dic) las teles, si también las elige él, pasan por aquí: se quedaban siempre la del detector y la suya, una encima de otra
        a = quedan.get(id(o))
        if a is None: fuera.append(o); continue
        b = pareja(a)
        if b is not None and CFG.get("revisor_mezcla", True): o["caja"].update(mezclar(K[a], K[b], r["gr"][a]))
        o["seguridad"] = round(float(pr[a]), 2); out.append(o)
    sig = max([o["id"] for o in objetos] + [-1]) + 1
    for a in S:
        if K[a]["de"] == "P": continue
        o = K[a]; q = None; b = max((b for b in range(len(K)) if K[b]["de"] == "P" and r["gr"][b] == r["gr"][a] and any(K[b]["obj"] is f for f in fuera) and (r["I"][a, b] > 0.2 or r["O"][a, b] > 0.45)), key=lambda b: r["I"][a, b], default=None)
        if b is not None and max(K[b]["sx"], K[b]["sy"]) < 1.6 * max(o["sx"], o["sy"]): q = K[b]["obj"]   # es uno que ya estaba, mejor medido: conserva sus puntos, sus fotos y su estilo (si el de antes eran dos juntos, no)
        cj = {k: float(o[k]) for k in ("cx", "cy", "sx", "sy", "yaw", "z0", "z1")}
        if q is not None: q["caja"].update(mezclar(K[b], cj, r["gr"][a]) if r["I"][a, b] > 0.4 and K[a]["de"] != "B" else cj); q["seguridad"] = round(float(pr[a]), 2); out.append(q); fuera = [f for f in fuera if f is not q]; continue
        c, s = math.cos(cj["yaw"]), math.sin(cj["yaw"]); p = X - [cj["cx"], cj["cy"], 0]; den = np.where((np.abs(c * p[:, 0] + s * p[:, 1]) < cj["sx"] / 2 + 0.02) & (np.abs(-s * p[:, 0] + c * p[:, 1]) < cj["sy"] / 2 + 0.02) & (X[:, 2] > max(0.04, cj["z0"] - 0.02)) & (X[:, 2] < cj["z1"] + 0.03))[0]
        tp = tipo_de(o, r, a); n = dict(id=sig, tipo=tp, nombre=eo.NOMBRE_ES.get(tp, tp), fuentes=["revisor"], confianza=round(float(pr[a]), 2), seguridad=round(float(pr[a]), 2), detecciones=int(o["n"]), votos_tipo={}, puntos=int(len(den)), caja=cj, color=[int(v) for v in np.median(C[den], 0)] if len(den) > 20 else [170, 165, 158], idx=den.tolist()); sig += 1; nuevos += 1
        if len(den) > 60:
            try: eo.colores_detalle(n, X, C)
            except Exception: pass
        out.append(n)
    if LE and CFG.get("medidas_levantadas", True):                            # (24 dic) sus medidas, las de en medio de todas las fotos que lo levantan
        import levantar as lv
        for o in out:
            gr_ = grupo(o["tipo"]); q = lv.afinada(bx(o["caja"]), gr_, LE) if gr_ and not o.get("columna") and len(o.get("partes") or []) < 2 else None
            if q is None: continue
            a_ = o["caja"]; b_ = q[0]; t.log(f"{o.get('nombre')}: {a_['sx']:.2f} × {a_['sy']:.2f}, de {a_['z0']:.2f} a {a_['z1']:.2f} → {b_[2]:.2f} × {b_[3]:.2f}, de {b_[5]:.2f} a {b_[6]:.2f} ({q[1]} fotos, acuerdo {q[2]:.2f})"); a_.update(cx=float(b_[0]), cy=float(b_[1]), sx=float(b_[2]), sy=float(b_[3]), yaw=float(math.remainder(b_[4], 2 * math.pi)), z0=float(max(0.0, b_[5]) if b_[5] < 0.12 else b_[5]), z1=float(b_[6])); o["levantado"] = int(q[1]); o["levantado_acuerdo"] = round(float(q[2]), 2)
    for o in out:
        if o.get("levantado"): continue
        if o["tipo"] in ("armario", "mueble_bajo", "estanteria", "electrodomestico") and not o.get("balda") and not o.get("columna"):
            if N is not None: afinar_caras(o, X, N, r["V"].C)
            dar_fondo(o, r["V"].C)
    if N is not None:
        for o in out:
            if o.get("levantado"): continue
            if o["tipo"] in ("mesa", "mesita", "mueble_bajo") or o["tipo"] in ("armario", "estanteria") and o["caja"]["z1"] < 1.35: afinar_tapa(o["caja"], X, N)
    if CFG.get("unir_mesas", True): unir_mesas(t, out)
    if LE and CFG.get("teles_levantadas", True):
        try: import teles; teles.levantadas(t, out, LE)
        except Exception as e_: t.log(f"teles levantadas: {e_}")
    if CFG.get("teles_medidas", True):
        try: import teles; teles.medir(t, out, Vistas(todas), rec, med["caja"])
        except Exception as e_: t.log(f"midiendo la tele: {e_}")
    out = sin_teles_dobles(t, out)
    fa = [o for o in out if o["tipo"] == "puerta" and any(q["tipo"] in ("armario", "estanteria", "mueble_bajo") and q.get("seguridad", 0) > 0.4 and pisar(bx(o["caja"]), bx(q["caja"]))[1] > 0.5 for q in out)]      # (24 dic) lo que parecía una puerta (fino y alto) y el revisor dice que es un armario: uno de los dos
    if fa: t.log(f"{len(fa)} puerta(s) que eran el armario de al lado: fuera"); out = [o for o in out if not any(o is q for q in fa)]
    if fuera or nuevos: t.log(f"revisor: {nuevos} muebles nuevos (" + ", ".join(o["nombre"] for o in out if o.get("fuentes") == ["revisor"]) + f"); quitados {len(fuera)} (" + ", ".join(o.get("nombre", o["tipo"]) for o in fuera) + ")")
    for o in fuera: eo._QUITADOS.append(dict(o["caja"]))
    return out
