"""(25 dic, Pol: «la mesa de la esquina, ¿qué le pasa?») Muebles con la tapa inclinada: el pupitre de colegio (tapa con su poyete para los lápices) y el secreter (frente que cae sobre los cajones). Se dibujaban como una mesa y una cómoda de tapa plana.
Cuánto se inclina y hacia qué lado lo dicen los puntos de la nube; qué es, las fotos."""
import math, os
import numpy as np
from PIL import Image
from comun import CFG

QUE = {"pupitre": ["an old wooden school desk with a slanted lid", "a small wooden child's desk with a sloping top"], "secreter": ["an antique writing bureau with a slanted drop front above drawers", "a wooden secretary desk with a sloping front"],
       "mesa": ["a small wooden table with a flat top", "a writing desk with a flat top", "a side table", "a modern white desk with a drawer", "a desk covered with papers, frames and other things", "a computer desk"], "comoda": ["a chest of drawers with a flat top", "a wooden sideboard", "a display cabinet"], "otro": ["a chair", "a sofa", "a cardboard box", "a bookcase", "a kitchen counter"]}


def rampa(X, N, b, gmin=5.0, gmax=68.0, px=0.03, margen=0.10, tol=0.013):
    """la superficie inclinada más grande de lo alto de un mueble → dict(grados, sube="x1"…, d0, d1 (metros desde el centro hacia donde sube), z0, z1, parte) o None"""
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = X[:, :2] - [b["cx"], b["cy"]]; l = np.stack([d @ [c, s], d @ [-s, c]], 1); ex, ey = b["sx"] / 2, b["sy"] / 2; A = b["z1"] - b["z0"]
    m = (np.abs(l[:, 0]) < ex + margen) & (np.abs(l[:, 1]) < ey + margen) & (X[:, 2] > b["z0"] + 0.45 * A) & (X[:, 2] < b["z1"] + 0.14) & (np.abs(N[:, 2]) > 0.30)
    if m.sum() < 150: return None
    P, n = np.column_stack([l[m], X[m, 2]]), N[m]; nx, ny = n[:, :2] @ [c, s], n[:, :2] @ [-s, c]; sg = np.sign(n[:, 2]); nx, ny, nz = nx * sg, ny * sg, n[:, 2] * sg; g = np.degrees(np.arccos(np.clip(nz, -1, 1))); me = None; rng = np.random.default_rng(0)
    for k, eje, signo in (("x1", 0, 1), ("x0", 0, -1), ("y1", 1, 1), ("y0", 1, -1)):                                                  # hacia dónde sube
        u = P[:, eje] * signo; mira = -(nx if eje == 0 else ny) * signo; lado = np.abs(ny if eje == 0 else nx); q = (g > gmin - 3) & (g < gmax + 6) & (mira > 0.6 * np.sin(np.radians(g))) & (lado < 0.30)
        if q.sum() < 80: continue
        Q = P[q]; uq = u[q]
        for _ in range(160):
            i, j = rng.integers(0, len(Q), 2)
            if abs(uq[i] - uq[j]) < 0.08: continue
            t = (Q[j, 2] - Q[i, 2]) / (uq[j] - uq[i])
            if not math.tan(math.radians(gmin)) < t < math.tan(math.radians(gmax)): continue
            h = math.cos(math.atan(t)); de = np.abs(Q[:, 2] - Q[i, 2] - t * (uq - uq[i])) * h < tol; v = Q[de]; ce = len(np.unique((v[:, 0] // px).astype(int) * 1000 + (v[:, 1] // px).astype(int))) * px * px / h
            if me is None or ce > me[0]: me = (ce, k, t, Q[i, 2] - t * uq[i], np.sort(uq[de]), eje, v)
        if me is not None and me[1] == k:                                     # y con todos sus puntos, la recta de verdad (la mejor de dos puntos cualesquiera se va dos o tres grados)
            t, z_ = me[2], me[3]
            for _ in range(4):
                de = np.abs(Q[:, 2] - z_ - t * uq) * math.cos(math.atan(t)) < 1.3 * tol
                if de.sum() < 40: break
                t, z_ = (float(q) for q in np.polyfit(uq[de], Q[de, 2], 1))
            me = (me[0], k, t, z_, np.sort(uq[de]), eje, Q[de])
    if me is None: return None
    ce, k, t, a, us, eje, v = me; d0, d1 = float(np.percentile(us, 2)), float(np.percentile(us, 98)); otro = v[:, 1 - eje]; an = float(np.percentile(otro, 98) - np.percentile(otro, 2)); W = b["sy"] if eje == 0 else b["sx"]; g_ = math.degrees(math.atan(t))
    if ce < 0.07 or d1 - d0 < 0.12 or an < 0.55 * W or g_ < gmin: return None
    return dict(grados=round(g_, 1), sube=k, d0=round(d0, 3), d1=round(d1, 3), z0=round(float(a + t * d0), 3), z1=round(float(a + t * d1), 3), area=round(float(ce), 3), ancho=round(an, 3), centro=round(float((np.percentile(otro, 98) + np.percentile(otro, 2)) / 2), 3), parte=round(float(ce / max(0.01, (d1 - d0) / math.cos(math.radians(g_)) * W)), 2))


def fotos(t, o, cams, X, n=3):
    """las mejores fotos de un mueble; si no hay, su recorte"""
    import verificador
    I = []
    try: I = [f[0] for f in verificador.recortes(cams, o, X, n=n)]
    except Exception: pass
    r = t.ruta("recortes", "obj%02d.jpg" % o["id"])
    return I or ([Image.open(r).convert("RGB")] if os.path.exists(r) else [])


def decidir(d, r, b):
    """d: lo que dicen las fotos; r: la rampa medida (o None) → "pupitre", "secreter" o None"""
    if d["pupitre"] > (0.45 if r and 2.8 <= r["grados"] <= 32 else 0.80) and 0.45 < b["z1"] < 1.0 and max(b["sx"], b["sy"]) < 1.25: return "pupitre"
    if d["secreter"] > 0.50 and r and 28 <= r["grados"] <= 68 and r["z1"] > 0.8 and r["parte"] > 0.45: return "secreter"
    return None


def poner(t, objs, cams, X, N):
    """→ cuántos. Pone o["estilo"], o["frente"] (el lado bajo de la tapa) y o["rampa"] = dict(grados, z0, z1: alto de la tapa por delante y por detrás, d0, d1: dónde empieza y dónde acaba, en metros desde el centro hacia el fondo)"""
    import plantas, verificador
    M = None; n = 0
    for o in objs:
        b = o["caja"]
        if o["tipo"] not in ("mesa", "mesita", "mueble_bajo", "armario") or o.get("estilo") or o.get("colgado") or not 0.38 < max(b["sx"], b["sy"]) < 1.35 or b["z1"] > 1.45 or b["z0"] > 0.40: continue
        r = rampa(X, N, b, gmin=2.8 if o["tipo"] in ("mesa", "mesita") else 5.0)      # (la nube redondea los cantos: un pupitre de ocho grados se mide de cuatro o cinco)
        if r is None and o["tipo"] not in ("mesa", "mesita"): continue
        I = fotos(t, o, cams, X)
        if not I: continue
        M = M or verificador._siglip(); d = plantas._notas(M, I, QUE); q = decidir(d, r, b)
        if d["pupitre"] + d["secreter"] > 0.3: t.log(f"{o.get('nombre')}: ¿tapa inclinada? pupitre {d['pupitre']:.2f}, secreter {d['secreter']:.2f}; rampa {r}")
        if not q: continue
        CON = {"x1": "x0", "x0": "x1", "y1": "y0", "y0": "y1"}
        if r is None:                                                         # no se ha podido medir: sube hacia la pared, unos diez grados
            fr = o.get("frente") or "y0"; k = 0.5 * (b["sy"] if fr[0] == "y" else b["sx"]); r = dict(grados=10.0, sube=CON[fr], d0=-k, d1=0.7 * k, z0=b["z1"] - 1.7 * k * math.tan(math.radians(10)), z1=b["z1"])
        if q == "pupitre":                                                    # con el poyete y el canto de atrás planos, la recta sale más tumbada de lo que está la tapa
            g = min(20.0, max(8.0, r["grados"])); m = 0.5 * (r["z0"] + r["z1"]); h = 0.5 * (r["d1"] - r["d0"]) * math.tan(math.radians(g)); r = dict(r, grados=g, z0=round(m - h, 3), z1=round(m + h, 3)); o["tipo"] = "mesa"
        else: o["tipo"] = "mueble_bajo"
        o["estilo"] = q; o["frente"] = CON[r["sube"]]; o["rampa"] = {k: r[k] for k in ("grados", "z0", "z1", "d0", "d1")}; b["z1"] = float(max(b["z1"], r["z1"]) if q == "pupitre" else r["z1"]); n += 1; t.log(f"{o.get('nombre')}: es un {q}, la tapa sube {o['rampa']['grados']:.0f}° ({r['z0']:.2f} → {r['z1']:.2f} m), de frente a {o['frente']}")
    return n
