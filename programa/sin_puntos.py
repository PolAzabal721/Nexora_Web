"""(23 dic noche) Muebles que se VEN en las fotos pero no dejan puntos 3D: mesas de cristal, patas finas, brillos.
El programa colocaba cada mueble por los puntos que caen dentro de su máscara; en el cristal la medida lo atraviesa y el mueble se perdía aunque el detector
lo señalara en 20 fotos. Aquí se cruza lo señalado: se busca la caja apoyada en el suelo que, proyectada en cada cámara, coincide con el recuadro de cada foto."""
import os, glob, math, pickle, numpy as np
from comun import CFG

MEDIDAS = {"mesa": dict(l=(0.32, 2.3), f=(0.32, 1.3), h=(0.26, 0.95), alturas=(0.32, 0.45, 0.74), lados=(0.4, 0.75, 1.2, 1.6))}
EXPLICA = {"mesa": {"mesa": 0.45, "mesita": 0.45, "mueble_bajo": 0.7, "armario": 0.75, "estanteria": 0.7, "electrodomestico": 0.75}}   # solape con el que un mueble ya colocado explica lo señalado


def recuadros(t, tipo):
    """lo que señaló el detector en cada foto, de las máscaras guardadas → {foto: [(u0, v0, u1, v1) en 0..1]}"""
    out = {}
    for f in glob.glob(t.ruta("mascaras_*.pkl")):
        for n, tp, m, s, no, *_r in pickle.load(open(f, "rb")):
            if tp != tipo or float(no if np.isscalar(no) else 1) < float(CFG.get("sin_puntos_nota", 0.36)): continue
            M = np.unpackbits(m, count=s[0] * s[1]).reshape(s); a, b = M.sum(0), M.sum(1)
            if a.sum() < 0.0008 * s[0] * s[1]: continue
            x, y = np.where(a > 0.02 * a.max())[0], np.where(b > 0.02 * b.max())[0]; q = (x[0] / s[1], y[0] / s[0], (x[-1] + 1) / s[1], (y[-1] + 1) / s[0]); L = out.setdefault(os.path.normpath(n), [])
            if not any(iou2(q, z) > 0.85 for z in L): L.append(q)
    return out


def iou2(a, b):
    i = max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1])); return i / max(1e-9, (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i)


class Camaras:
    def __init__(s, cams):
        s.R = np.stack([np.asarray(c.R) for c in cams]); s.t = np.stack([np.asarray(c.t).reshape(3) for c in cams]); s.k = np.array([[c.fx / c.w, c.fy / c.h, c.cx / c.w, c.cy / c.h] for c in cams]); s.C = -np.einsum("nji,nj->ni", s.R, s.t)

    def ver(s, b):
        """recuadro de la caja en cada cámara (0..1, recortado a la foto) y qué parte entra en la foto"""
        c, si = math.cos(b[5]), math.sin(b[5]); E = np.array([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (0.0, 1.0)]); P = np.c_[b[0] + c * E[:, 0] * b[2] - si * E[:, 1] * b[3], b[1] + si * E[:, 0] * b[2] + c * E[:, 1] * b[3], E[:, 2] * b[4]]
        q = np.einsum("nij,pj->npi", s.R, P) + s.t[:, None]; z = q[..., 2]; ok = z.min(1) > 0.2; z = np.maximum(z, 0.2); u = s.k[:, None, 0] * q[..., 0] / z + s.k[:, None, 2]; v = s.k[:, None, 1] * q[..., 1] / z + s.k[:, None, 3]
        B = np.c_[u.min(1), v.min(1), u.max(1), v.max(1)]; R = np.clip(B, 0, 1); a = np.maximum(1e-9, (B[:, 2] - B[:, 0]) * (B[:, 3] - B[:, 1])); den = np.maximum(0, R[:, 2] - R[:, 0]) * np.maximum(0, R[:, 3] - R[:, 1]) / a; den[~ok] = 0; return R, den

    def rayo(s, i, u, v, z):
        d = s.R[i].T @ np.array([(u - s.k[i, 2]) / s.k[i, 0], (v - s.k[i, 3]) / s.k[i, 1], 1.0])
        if abs(d[2]) < 1e-3: return None
        k = (z - s.C[i, 2]) / d[2]; return s.C[i] + k * d if 0.3 < k < 7 else None


def choca(b, objetos):
    """¿más de un tercio de la planta cae dentro de otro mueble de altura parecida? (un sofá puede asomar bajo el borde)"""
    q = np.linspace(-0.48, 0.48, 12); P = np.array([[b[0] + x * b[2], b[1] + y * b[3]] for x in q for y in q])
    for o in objetos:
        k = o["caja"]
        if o["tipo"] in ("alfombra", "cortina", "cuadro", "lampara_techo", "puerta", "tele") or k["z0"] > b[4] or k["z1"] < 0.12: continue
        d = P - [k["cx"], k["cy"]]; c, s_ = math.cos(k["yaw"]), math.sin(k["yaw"])
        if ((np.abs(d @ [c, s_]) < k["sx"] / 2) & (np.abs(d @ [-s_, c]) < k["sy"] / 2)).mean() > 0.34: return True
    return False


def _iou_n(R, D):
    """R (n, 4), D (n, 4) → IoU por filas"""
    i = np.maximum(0, np.minimum(R[:, 2], D[:, 2]) - np.maximum(R[:, 0], D[:, 0])) * np.maximum(0, np.minimum(R[:, 3], D[:, 3]) - np.maximum(R[:, 1], D[:, 1])); return i / np.maximum(1e-9, (R[:, 2] - R[:, 0]) * (R[:, 3] - R[:, 1]) + (D[:, 2] - D[:, 0]) * (D[:, 3] - D[:, 1]) - i)


def encajar(K, D, foto, B, M, min_fotos=4):
    """K: Camaras; D (n, 4) recuadros; foto (n,) cámara de cada uno; B habitación; M medidas posibles → [(caja, índices de recuadros, encaje medio)]"""
    from scipy.optimize import minimize
    libres = np.ones(len(D), bool); out = []
    def nota(b, detalle=False):
        R, den = K.ver(b); io = _iou_n(R[foto], D) * (den[foto] > 0.15) * libres; mj = np.zeros(len(K.C)); np.maximum.at(mj, foto, io); s = np.where(mj > 0.45, mj - 0.35, 0).sum()
        if detalle: return mj, den, np.where((io > 0.45) & (io >= mj[foto] - 1e-9))[0]
        return s
    while libres.sum() >= min_fotos and len(out) < 5:
        sem = []
        for i in np.where(libres)[0]:
            u, v = (D[i, 0] + D[i, 2]) / 2, (D[i, 1] + D[i, 3]) / 2
            for h in M["alturas"]:
                p = K.rayo(foto[i], u, v, h / 2)
                if p is None or not (B["x0"] - 0.1 < p[0] < B["x1"] + 0.1 and B["y0"] - 0.1 < p[1] < B["y1"] + 0.1): continue
                for l in M["lados"]:
                    for a, f in ((l, l), (l, l * 0.55), (l * 0.55, l)):
                        if min(a, f) >= M["f"][0] - 1e-9: b = np.array([p[0], p[1], a, f, h, 0.0]); sem.append((nota(b), b))
        if not sem: break
        sem.sort(key=lambda x: -x[0]); ele = []
        for s, b in sem:
            if s > 0 and all(np.hypot(*(b[:2] - z[:2])) > 0.2 or abs(b[2] - z[2]) > 0.3 for z in ele): ele.append(b)
            if len(ele) == 8: break
        mejor = None
        for b0 in ele:
            def coste(x):
                b = np.array([x[0], x[1], x[2], x[3], x[4], 0.0]); l, f = max(b[2:4]), min(b[2:4]); pen = sum(max(0, lo - q) + max(0, q - hi) for q, (lo, hi) in ((l, M["l"]), (f, M["f"]), (b[4], M["h"])))
                return -nota(b) + 20 * pen
            r = minimize(coste, b0[:5], method="Nelder-Mead", options=dict(maxiter=260, xatol=0.004, fatol=0.002, initial_simplex=np.vstack([b0[:5]] + [b0[:5] + d for d in np.diag([0.15, 0.15, 0.2, 0.2, 0.08])])))
            if mejor is None or r.fun < mejor[0]: mejor = (r.fun, np.r_[r.x, 0.0])
        if mejor is None: break
        b = mejor[1]; mj, den, ids = nota(b, True); f_ = np.where(mj > 0.45)[0]
        if len(f_) < min_fotos: break
        libres[ids] = False; med = float(np.mean(mj[f_])); dirs = (K.C[f_] - [b[0], b[1], b[4] / 2]); dirs /= np.linalg.norm(dirs, axis=1, keepdims=True); ang = float(np.degrees(np.arccos(np.clip((dirs @ dirs.T).min(), -1, 1))))
        enteras = np.unique(foto[(den[foto] > 0.9)]); out.append(dict(b=b, ids=ids, fotos=len(f_), encaje=med, angulo=ang, se_veria=int((den[np.unique(np.r_[f_, enteras])] > 0.9).sum())))
    return out


def muebles_sin_puntos(t, objetos, cams, med, tipo="mesa"):
    """→ lista de muebles nuevos (dict con caja) que varias fotos señalan y ningún mueble explica"""
    Q = recuadros(t, tipo); idx = {os.path.normpath(c.nombre): i for i, c in enumerate(cams)}; Q = {idx[k]: v for k, v in Q.items() if k in idx}
    if sum(map(len, Q.values())) < 4: return []
    usadas = sorted(Q); K = Camaras([cams[i] for i in usadas]); D, F = [], []
    ex = [(EXPLICA[tipo][o["tipo"]], *K.ver(np.array([o["caja"]["cx"], o["caja"]["cy"], o["caja"]["sx"], o["caja"]["sy"], o["caja"]["z1"], o["caja"]["yaw"]]))) for o in objetos if o["tipo"] in EXPLICA[tipo] and o["caja"]["z0"] < 0.6]
    for j, i in enumerate(usadas):
        for q in Q[i]:
            if any(den[j] > 0.2 and iou2(R[j], q) > co for co, R, den in ex): continue
            D.append(q); F.append(j)
    if CFG.get("chivato"): print(tipo, "señalada", sum(map(len, Q.values())), "sin explicar", len(D), "en", len(set(F)), "fotos")
    if len(D) < 4: return []
    B = med["caja"]; out = []
    for r in encajar(K, np.array(D), np.array(F), B, MEDIDAS[tipo]):
        b = r["b"]; bien = r["fotos"] >= int(CFG.get("sin_puntos_fotos", 4)) and r["encaje"] >= float(CFG.get("sin_puntos_encaje", 0.62)) and r["angulo"] >= 15
        t.log(f"{tipo} por las fotos: {b[2]:.2f} × {b[3]:.2f} × {b[4]:.2f} m en ({b[0]:.2f}, {b[1]:.2f}), {r['fotos']} fotos, encaje {r['encaje']:.2f}, {r['angulo']:.0f}° entre cámaras" + ("" if bien else " → no basta"))
        if bien and choca(b, objetos): t.log("  ya hay un mueble en ese sitio"); continue
        if bien: out.append(dict(tipo=tipo, detecciones=r["fotos"], confianza=round(r["encaje"], 2), caja=dict(cx=float(b[0]), cy=float(b[1]), sx=float(b[2]), sy=float(b[3]), yaw=0.0, z0=0.0, z1=float(b[4])), sin_puntos=True))
    return out
