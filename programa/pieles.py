"""(24 dic) El color de lo que brilla (piel, laca oscura). De un sofá de piel la nube y las fotos dan el color con el reflejo de la ventana encima: uno casi negro salía marrón topo.
El reflejo se mueve con quien graba y el color no: cada punto se mira en todas las fotos y vale lo que se ve cuando no brilla."""
import numpy as np
import geometria as g


def sin_brillo(cams, P, n=420, fotos=70, vistas=4, bajo=0.2, semilla=0):
    """→ (color, cuánto más claro sale con brillos) o None. bajo: con qué parte de las vistas (las más oscuras) se queda cada punto"""
    if len(P) < 60: return None
    r = np.random.default_rng(semilla); P = P[r.choice(len(P), min(n, len(P)), replace=False)].astype(np.float64); V = []
    cen = P.mean(0); sel = sorted(cams, key=lambda c: float(np.linalg.norm(np.asarray(c.C) - cen)))[:3 * fotos]; sel = sel[:: max(1, len(sel) // fotos)]
    for c in sel:
        ok, u, v, z = g.visibles(c, P); c._prof = None
        if ok.mean() < 0.06: continue
        q = np.full((len(P), 3), np.nan, np.float32); q[ok] = g.muestrear(c.imagen(), u[ok], v[ok]) * getattr(c, "gan", 1.0); V.append(q); c.libre()
    if len(V) < vistas: return None
    V = np.array(V); L = V.mean(2); k = np.isfinite(L).sum(0); I = np.where(k >= vistas)[0]
    if len(I) < 40: return None
    o = np.argsort(np.where(np.isfinite(L), L, np.inf), 0); C, T = [], []
    for i in I: m = max(1, int(round(bajo * k[i]))); C.append(V[o[:m, i], i].mean(0)); T.append(np.nanmedian(V[:, i], 0))
    C, T = np.array(C), np.array(T); l = C.mean(1); q = (l >= np.percentile(l, 15)) & (l <= np.percentile(l, 85)); return [int(v) for v in np.clip(np.median(C[q], 0), 0, 250)], float(np.median(T.mean(1)) / max(1.0, np.median(l)))


def poner(t, objs, cams, X, IX, tipos=("sofa", "sillon", "silla", "cama")):
    for o in objs:
        if o["tipo"] not in tipos or o.get("material") != "piel" or o.get("_sin_brillo") or IX is None or str(o["id"]) not in IX.files: continue
        P = X[IX[str(o["id"])]]; b = o["caja"]; P = P[P[:, 2] > b["z0"] + 0.3 * (b["z1"] - b["z0"])]; q = sin_brillo(cams, P)
        if q is None: continue
        a = o.get("colores", [o["color"]])[0]; o["color"], o["_sin_brillo"] = q[0], True
        if o.get("colores"): o["colores"] = [q[0]] + o["colores"][1:]
        o["brillo"] = round(float(np.clip((q[1] - 1.15) / 0.7, 0, 1)), 2)      # cuánto brilla: lo que cambia su claridad de una foto a otra
        t.log(f"{o.get('nombre')}: color de la piel sin brillos {a} → {q[0]} (con brillos se ve {q[1]:.2f} veces más clara)")
    J = [o for o in objs if o.get("_sin_brillo") and o["tipo"] in ("sofa", "sillon")]
    if len(J) > 1:                                                            # tresillo a juego: la misma piel; el que más luz coge sale más claro
        f = lambda o: np.array((o.get("colores") or [o["color"]])[0], float); o_ = sorted(J, key=lambda o: f(o).sum()); a = f(o_[0])
        for o in o_[1:]:
            b = f(o)
            if np.abs(a / a.sum() - b / b.sum()).max() < 0.055 and b.sum() < 2.6 * a.sum() and b.max() < 120:
                c = [int(v) for v in np.exp(0.7 * np.log(np.maximum(a, 4)) + 0.3 * np.log(np.maximum(b, 4)))]; t.log(f"{o.get('nombre')}: a juego con {o_[0].get('nombre')}: {c}"); o["color"] = c; o["colores"] = [c] + (o.get("colores") or [c])[1:]
                if o is o_[-1]: o_[0]["color"] = c; o_[0]["colores"] = [c] + (o_[0].get("colores") or [c])[1:]
