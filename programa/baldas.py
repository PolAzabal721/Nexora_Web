"""(29 dic) Las baldas colgadas de la pared con sus cosas encima. Por la nube casi nunca salen: están por encima de los ojos y solo se ven por debajo y de canto, y los libros y las cajas se quedaban «sin nada debajo» y no se dibujaban.
Se buscan en la pared enderezada: el detector las señala, la nube dice cuánto sobresalen y SigLIP, si lo que hay es una balda y no un cuadro, un armario o el alféizar."""
import math
import numpy as np
from PIL import Image
import geometria as g
from comun import CFG

TEXTO = ("shelf. floating shelf. wall shelf.",)
QUE = {"balda": ["a floating wall shelf with books and boxes on it", "a wooden shelf mounted on the wall", "wall shelves with ornaments"], "armario": ["a kitchen wall cabinet with doors", "a tall bookcase standing on the floor", "a wardrobe", "a fireplace mantelpiece"],
       "cuadro": ["a framed picture on a wall", "a television on a wall", "a mirror on a wall"], "ventana": ["a window sill", "a curtain rail above a window", "a radiator"], "nada": ["a plain wall", "a ceiling with a cornice", "a door frame"]}


def candidatas(D, L, H):
    """D: [(etiqueta, voto, u0, u1, v0, v1)] en partes de la pared (v desde el suelo) → [dict(u0, u1, z0, z1, voto)] en metros; z0 es la tabla y z1, hasta donde llega lo que tiene encima"""
    R = []
    for q in sorted(D, key=lambda q: -q[1]):
        u0, u1, z0, z1 = q[2] * L, q[3] * L, q[4] * H, q[5] * H
        if q[1] < 0.24 or not 0.30 < u1 - u0 < 2.6 or z1 - z0 > 0.62 or u1 - u0 < 0.9 * (z1 - z0) or not 0.85 < z0 < H - 0.22: continue
        if any(min(u1, r["u1"]) - max(u0, r["u0"]) > 0.5 * min(u1 - u0, r["u1"] - r["u0"]) and abs(z0 - r["z0"]) < 0.13 for r in R): continue
        R.append(dict(u0=float(u0), u1=float(u1), z0=float(z0), z1=float(z1), voto=float(q[1])))
    return R


def saliente(X, a, eu, nor, r, tope=0.42):
    """cuánto se separa de la pared lo que hay en ese sitio → (fondo en metros, qué parte de su largo lo tiene)"""
    p = X[:, :2] - a; u, d = p @ eu, p @ nor; k = (u > r["u0"]) & (u < r["u1"]) & (X[:, 2] > r["z0"] - 0.05) & (X[:, 2] < r["z0"] + 0.16) & (d > 0.055) & (d < tope)
    if k.sum() < 25: return 0.0, 0.0
    n = max(4, int((r["u1"] - r["u0"]) / 0.08)); h = np.bincount(np.clip(((u[k] - r["u0"]) / (r["u1"] - r["u0"]) * n).astype(int), 0, n - 1), minlength=n); return float(np.percentile(d[k], 88)), float((h >= 2).mean())


def buscar(esc, cams, X, detectar, notas=None, dice=print, px=260):
    """→ [dict(pared, u0, u1, z0, z1, fondo, voto, es)]"""
    H, out = float(esc["medidas"]["alto"]), []
    for w in esc["paredes"]:
        a = np.array(w["a"], float); b = np.array(w["b"], float); L = float(np.hypot(*(b - a)))
        if L < 0.5: continue
        eu = (b - a) / L; nor = np.array([eu[1], -eu[0]]); im, co = g.textura_nitida(cams, np.array([*a, 0.0]), np.array([*eu, 0.0]), np.array([0.0, 0.0, 1.0]), L, H, normal=np.array([*nor, 0.0]), px_m=px)
        if co < 0.2: continue
        T = [(0.0, L)] if L < 2.8 else [(x, min(L, x + 2.6)) for x in np.arange(0, L - 0.7, 1.9)]; D = []
        for x0, x1 in T:                                                      # a trozos: en una pared larga y estrecha las baldas quedan pequeñas
            z = im[:, int(x0 * px):int(x1 * px)]; D += [(e, s, (x0 + u0 * (x1 - x0)) / L, (x0 + u1 * (x1 - x0)) / L, v0, v1) for e, s, u0, u1, v0, v1 in detectar(Image.fromarray(np.ascontiguousarray(z)), TEXTO)]
        for r in candidatas(D, L, H):
            if any(min(r["u1"], q["u1"]) - max(r["u0"], q["u0"]) > 0.4 * (r["u1"] - r["u0"]) and float(q.get("z0") or 0) < r["z0"] < float(q.get("z1") or 2.0) for k in ("ventanas", "puertas", "vanos") for q in w.get(k) or []): continue
            m = a + eu * (r["u0"] + r["u1"]) / 2 + nor * 0.12
            def dentro(o):
                q = o["caja"]; c, s = math.cos(q["yaw"]), math.sin(q["yaw"]); d = m - [q["cx"], q["cy"]]; return abs(d @ [c, s]) < q["sx"] / 2 + 0.05 and abs(d @ [-s, c]) < q["sy"] / 2 + 0.12 and q["z0"] - 0.12 < r["z0"] < q["z1"] + 0.05
            if any(dentro(o) for o in esc["objetos"] if o["tipo"] in ("armario", "mueble_bajo", "estanteria", "electrodomestico", "escalera", "tele", "cortina", "puerta")): continue
            f, ll = saliente(X, a, eu, nor, r)
            y0, y1 = max(0, int((H - r["z1"] - 0.12) * px)), min(im.shape[0], int((H - r["z0"] + 0.14) * px)); x0, x1 = max(0, int((r["u0"] - 0.1) * px)), min(im.shape[1], int((r["u1"] + 0.1) * px)); r["foto"] = np.ascontiguousarray(im[y0:y1, x0:x1])
            import plantas, verificador
            n = (notas or (lambda F, Q: plantas._notas(verificador._siglip(), F, Q)))([Image.fromarray(r["foto"])], QUE); r.update(pared=w["nombre"], fondo=f, llena=ll, es=float(n["balda"])); dice(f"balda en {w['nombre']}, de {r['u0']:.2f} a {r['u1']:.2f} m, a {r['z0']:.2f} del suelo: {r['voto']:.2f}; balda {r['es']:.2f}; sale {100 * f:.0f} cm en el {100 * ll:.0f} %"); out.append(r)
    return out


def vale(r): return r["es"] >= 0.40 and 0.12 <= r["fondo"] <= 0.40 and r["llena"] >= 0.60 and r["u1"] - r["u0"] >= 0.38


def poner(t, esc, cams, X, detectar):
    """pone las que valen como estanterías de una tabla → cuántas"""
    n = 0; W = {w["nombre"]: w for w in esc["paredes"]}; H = float(esc["medidas"]["alto"])
    for r in buscar(esc, cams, X, detectar, dice=lambda m: t.log("  " + m)):
        if not vale(r): continue
        w = W[r["pared"]]; a = np.array(w["a"], float); e = np.array(w["b"], float) - a; e = e / np.hypot(*e); nor = np.array([e[1], -e[0]]); an, f = r["u1"] - r["u0"], float(np.clip(r["fondo"], 0.15, 0.32)); c = a + e * (r["u0"] + r["u1"]) / 2 + nor * (f / 2 + 0.004)
        im = r["foto"]; h = im.shape[0]; px = h / (min(H, r["z1"] + 0.12) - max(0.0, r["z0"] - 0.14)); y = h - 0.14 * px; z = im[max(0, int(y - 0.035 * px)):int(y + 0.01 * px), int(0.2 * im.shape[1]):int(0.8 * im.shape[1])].reshape(-1, 3); co = [int(v) for v in np.median(z, 0)] if len(z) > 20 else [200, 170, 130]
        esc["objetos"].append(dict(id=max([o["id"] for o in esc["objetos"]] + [-1]) + 1, tipo="estanteria", nombre=f"balda {n + 1}", confianza=round(r["voto"], 2), detecciones=1, puntos=0, sin_puntos=True, desde_fotos=True, balda=True, detras=1, frente="y0", color=co, color_tapa=list(co), texturas={},
                                   caja=dict(cx=float(c[0]), cy=float(c[1]), sx=float(an), sy=f, yaw=float(math.atan2(e[1], e[0])), z0=round(r["z0"], 3), z1=round(r["z0"] + 0.035, 3)))); n += 1; t.log(f"balda de {an:.2f} × {f:.2f} m en {r['pared']}, a {r['z0']:.2f} m del suelo, color {co}")
    return n
