"""(31 dic) El estante que nadie ha visto, deducido por lo que sostiene: tres botes o más en fila, a la misma altura exacta, a un palmo de la pared y sin nada debajo, están en una balda.
Por la nube casi nunca sale (es una tabla de canto) y el detector la confunde; las cosas, en cambio, se ven en muchas fotos (cosas.seguidas) y se tiraban por estar «en el aire»."""
import math
import numpy as np
from comun import CFG

MUEBLES = ("armario", "mueble_bajo", "estanteria", "mesa", "mesita", "electrodomestico", "lavabo", "escalera", "tele", "banera")
NO = {"marco", "bolso", "paraguas", "tabla", "papel"}                          # esto cuelga


def _pared(paredes, X):
    """la pared que tiene más cerca → (pared, a lo largo, cuánto sale, largo, origen, dirección, hacia dentro) o None"""
    me = None
    for w in paredes:
        a, b = np.array(w["a"][:2], float), np.array(w["b"][:2], float); L = float(np.hypot(*(b - a)))
        if L < 0.3: continue
        e = (b - a) / L; n = np.array([e[1], -e[0]]); u, d = float((X[:2] - a) @ e), float((X[:2] - a) @ n)
        if -0.05 < u < L + 0.05 and (me is None or abs(d) < abs(me[2])): me = (w, u, d, L, a, e, n)
    return me


def _paredes(paredes, X):
    """todas las que tiene a mano, no solo la más cercana: lo de la esquina puede estar en el estante de cualquiera de las dos"""
    return [r for r in (_pared([w], X) for w in paredes) if r is not None and 0.02 <= r[2] < 0.36]


def _ocupado(esc, w, u, z, p):
    """¿hay ya algo ahí que lo sostenga (un mueble, la encimera, el alféizar, la chimenea)?"""
    for o in esc["objetos"]:
        b = o["caja"]
        if o["tipo"] not in MUEBLES or o.get("balda") and o.get("desde_fotos"): continue      # las baldas vistas en la pared se ajustan a sus cosas (poner)
        c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = p - [b["cx"], b["cy"]]
        if abs(d @ [c, s]) < b["sx"] / 2 + 0.06 and abs(d @ [-s, c]) < b["sy"] / 2 + 0.10 and b["z0"] - 0.10 < z < b["z1"] + (0.06 if o["tipo"] == "electrodomestico" else 0.16): return True
    if any(e["pared"] == w["nombre"] and e["u0"] - 0.1 < u < e["u1"] + 0.1 and z < float(e["z"]) + 0.16 for e in esc.get("encimeras") or []): return True
    if any(q["u0"] - 0.1 < u < q["u1"] + 0.1 and abs(z - float(q.get("z0") or 0)) < 0.20 for q in w.get("ventanas") or []): return True
    if any(q["u0"] < u < q["u1"] for k in ("puertas", "vanos") for q in w.get(k) or []): return True
    return any(q["u0"] - 0.25 < u < q["u1"] + 0.25 and z < 1.6 for q in w.get("chimeneas") or [])


def _hay_otra_debajo(esc, r, z, out):
    """¿ya hay una balda en esa pared, entre un palmo y tres cuartos de metro más abajo? Van en juego: la de arriba, que se ve peor (por debajo y de canto), se mide con más margen"""
    if any(q["pared"] == r[0]["nombre"] and 0.20 < z - q["z"] < 0.75 for q in out): return True
    for o in esc["objetos"]:
        if not o.get("balda") or not 0.20 < z - o["caja"]["z1"] < 0.75: continue
        d = np.array([o["caja"]["cx"], o["caja"]["cy"]]) - r[4]
        if 0 < d @ r[6] < 0.35 and -0.1 < d @ r[5] < r[3] + 0.1: return True
    return False


def deducir(esc, aire, minimo=3):
    """aire: lo que cosas.seguidas ha visto sin nada debajo → [dict(pared, u0, u1, z, fondo, cuantas, a, e, n)]"""
    P = {}; cocina = bool(esc.get("encimeras")) or any(o["tipo"] == "electrodomestico" and o.get("estilo") in ("horno", "cocina", "nevera", "lavavajillas") for o in esc["objetos"])
    for q in aire:
        X = np.array(q["X"], float); z = float(X[2] - q["al"] / 2)
        if q["tipo"] in NO or q["veces"] < 3 or not 0.45 < z < 2.2 or cocina and 0.80 < z < 0.98: continue      # a esa altura, en una cocina, lo que hay es encimera
        for r in _paredes(esc["paredes"], X):
            if not _ocupado(esc, r[0], r[1], z, X[:2]): P.setdefault(r[0]["nombre"], []).append((z, r, q))
    out = []
    for L in P.values():
        L.sort(key=lambda p: p[0]); us = set()
        for z, *_ in list(L):
            otra = _hay_otra_debajo(esc, L[0][1], z, out); G = sorted([p for p in L if id(p) not in us and -0.02 <= p[0] - z <= (0.12 if otra else 0.08)], key=lambda p: p[1][1]); T = []; F = []
            for p in G:
                if T and p[1][1] - T[-1][1][1] > (0.75 if otra else 0.55): F.append(T); T = []
                T.append(p)
            for T in [t for t in F + [T] if len(t) >= minimo]:
                r = T[0][1]; u0 = max(0.0, min(p[1][1] - p[2]["an"] / 2 for p in T) - 0.03); u1 = min(r[3], max(p[1][1] + p[2]["an"] / 2 for p in T) + 0.03); zt = float(np.median([p[0] for p in T]))
                if u1 - u0 < 0.25: continue
                for p in L:                                                   # lo que se apila encima de lo de este estante no es otro estante
                    if u0 - 0.05 < p[1][1] < u1 + 0.05 and zt - 0.05 < p[0] < zt + 0.24: us.add(id(p))
                out.append(dict(pared=r[0]["nombre"], u0=u0, u1=u1, z=zt, fondo=float(np.clip(max(p[1][2] + 0.4 * min(p[2]["an"], 0.16) for p in T), 0.12, 0.32)), cuantas=len(T), a=r[4], e=r[5], n=r[6], _q={id(p[2]) for p in T}))
    out.sort(key=lambda r: -r["cuantas"]); B = []                             # las mismas cosas, un solo estante: el de la pared donde hay más
    for r in out:
        if not any(len(r["_q"] & b["_q"]) >= 0.5 * len(r["_q"]) for b in B): B.append(r)
    for r in B: r.pop("_q")
    return B


def _la_que_ya_esta(esc, r, alto=0.20):
    """la balda que otro paso ya puso en ese trozo de pared, a menos de dos palmos → o None"""
    p = r["a"] + r["e"] * (r["u0"] + r["u1"]) / 2 + r["n"] * r["fondo"] / 2; me = None
    for o in esc["objetos"]:
        b = o["caja"]
        if not (o.get("balda") and o.get("desde_fotos")) or abs(b["z1"] - r["z"]) > alto: continue
        c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = p - [b["cx"], b["cy"]]
        if abs(d @ [c, s]) < b["sx"] / 2 + 0.15 and abs(d @ [-s, c]) < b["sy"] / 2 + 0.20 and (me is None or abs(b["z1"] - r["z"]) < abs(me["caja"]["z1"] - r["z"])): me = o
    return me


def color(cams, r):
    """el canto de la tabla, en las fotos que mejor lo ven → [r, g, b]"""
    U = np.linspace(r["u0"] + 0.03, r["u1"] - 0.03, 40); X = np.array([[*(r["a"] + r["e"] * u + r["n"] * r["fondo"]), r["z"] - 0.014] for u in U]); V = []
    for c in cams:
        if (c.C[:2] - r["a"]) @ r["n"] < r["fondo"] + 0.3: continue
        u, v, z = c.proyectar(X); k = (z > 0.3) & (z < 4) & (u > 2) & (v > 2) & (u < c.w - 3) & (v < c.h - 3)
        if k.sum() >= 20: V.append((float(k.mean() / np.median(z[k])), len(V), c, u[k], v[k]))
    P = []
    for _, _, c, u, v in sorted(V, key=lambda q: -q[0])[:6]: im = c.imagen(); f = im.shape[1] / c.w; P.append(np.median(im[(v * f).astype(int), (u * f).astype(int)], 0)); c.libre()
    return [int(x) for x in np.median(P, 0)] if P else [190, 170, 145]


def poner(t, esc, cams, aire):
    """→ cuántos estantes se han puesto (como las baldas de baldas.py)"""
    if not CFG.get("estantes_deducidos", True): return 0
    R = deducir(esc, aire); n0 = sum(bool(o.get("balda")) for o in esc["objetos"])
    n = 0
    for r in R:
        v = _la_que_ya_esta(esc, r)
        if v is not None:                                                     # (31 dic) 47334148: la balda, vista de canto, se había puesto 13 cm por debajo de las cajas que sostiene, y salía vacía
            b = v["caja"]; d = r["z"] - b["z1"]
            if abs(d) > 0.03: b["z0"] = round(b["z0"] + d, 3); b["z1"] = round(b["z1"] + d, 3); n += 1; t.log(f"{v.get('nombre')}: {100 * abs(d):.0f} cm {'más arriba' if d > 0 else 'más abajo'}, a la altura de las {r['cuantas']} cosas que tiene encima")
            continue
        i = n
        co = color(cams, r); an, f = r["u1"] - r["u0"], r["fondo"]; c = r["a"] + r["e"] * (r["u0"] + r["u1"]) / 2 + r["n"] * (f / 2 + 0.004)
        esc["objetos"].append(dict(id=max([o["id"] for o in esc["objetos"]] + [-1]) + 1, tipo="estanteria", nombre=f"balda {n0 + i + 1}", confianza=0.5, detecciones=1, puntos=0, sin_puntos=True, desde_fotos=True, balda=True, deducida=True, detras=1, frente="y0", color=co, color_tapa=list(co), texturas={},
                                   caja=dict(cx=float(c[0]), cy=float(c[1]), sx=float(an), sy=float(f), yaw=float(math.atan2(r["e"][1], r["e"][0])), z0=round(r["z"] - 0.03, 3), z1=round(r["z"], 3))))
        n += 1; t.log(f"estante deducido por {r['cuantas']} cosas en fila: {an:.2f} × {f:.2f} m en {r['pared']}, a {r['z']:.2f} m del suelo, color {co}")
    return n
