"""(24 dic, Pol: «papeleras atravesando objetos») Nada atraviesa nada. Al final de la escena se mira cada pareja que comparte sitio y altura; lo que pesa menos se aparta lo justo (la papelera, la lámpara o la silla,
no la cocina), sin salirse de la habitación ni meterse en otra cosa. Si una cosa pequeña no cabe en ningún sitio cerca de donde se vio, se hace algo más estrecha o no se pone. Las medidas de los muebles no cambian."""
import math
import numpy as np

PESO = dict(escalera=10, armario=9, electrodomestico=9, mueble_bajo=8, estanteria=8, cama=7, sofa=6, mesa=5, sillon=4, mesita=3, silla=3, lampara_pie=2, planta=2)
NO = {"alfombra", "lampara_techo", "cuadro", "cortina", "puerta", "radiador", "lavabo", "inodoro", "banera", "tele", "columna", "otro"}
HOLGURA = 0.008


def rectangulo(cx, cy, sx, sy, yaw):
    c, s = math.cos(yaw), math.sin(yaw); return np.array([[cx + c * x - s * y, cy + s * x + c * y] for x, y in ((-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2))])


def redondo(cx, cy, r, n=12): a = np.arange(n) * 2 * math.pi / n; return np.c_[cx + r * np.cos(a), cy + r * np.sin(a)]


def volumenes(o):
    """[(contorno en planta, desde qué altura, hasta cuál)]: de una mesa solo el tablero, de una lámpara de pie el palo y la pantalla, de un sofá en L sus dos partes"""
    if "caja" not in o:                                                      # una cosa de pie en el suelo (cosas.py)
        if o["tipo"] in ("caja", "cesta", "marco"): return [(rectangulo(o["x"], o["y"], o["an"], o["fo"], o.get("yaw", 0.0)), o["z"], o["z"] + o["al"])]
        if o["tipo"] == "planta": return [(redondo(o["x"], o["y"], 0.5 * min(0.45 * o["an"], o.get("an_maceta") or 9)), o["z"], o["z"] + 0.4 * o["al"])]      # las hojas pueden rozar
        return [(redondo(o["x"], o["y"], o["an"] / 2), o["z"], o["z"] + o["al"])]
    b = o["caja"]; t = o["tipo"]; R = lambda k=1.0: rectangulo(b["cx"], b["cy"], b["sx"] * k, b["sy"] * k, b["yaw"])
    if t in ("mesa", "mesita"): return [(redondo(b["cx"], b["cy"], (b["sx"] + b["sy"]) / 4, 20) if o.get("redonda") or o.get("forma") == "redonda" else R(), b["z1"] - 0.07, b["z1"])]
    if t == "lampara_pie": h = b["z1"] - b["z0"]; r = max(b["sx"], b["sy"]) / 2; return [(redondo(b["cx"], b["cy"], min(0.14, r)), b["z0"], b["z1"]), (redondo(b["cx"], b["cy"], r), b["z0"] + 0.72 * h, b["z1"])]
    if t == "planta": return [(redondo(b["cx"], b["cy"], 0.22 * max(b["sx"], b["sy"])), b["z0"], b["z0"] + 0.4 * (b["z1"] - b["z0"]))]
    if t in ("sofa", "sillon") and len(o.get("partes") or []) > 1:
        c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); return [(np.array([[b["cx"] + c * x - s * y, b["cy"] + s * x + c * y] for x, y in ((p[0], p[2]), (p[1], p[2]), (p[1], p[3]), (p[0], p[3]))]), b["z0"], b["z1"] if i == 0 else min(b["z1"], 0.5)) for i, p in enumerate(o["partes"][:2])]
    return [(R(0.94 if t == "silla" else 1.0), b["z0"], b["z1"])]


def _ejes(P): e = np.roll(P, -1, 0) - P; n = np.c_[e[:, 1], -e[:, 0]]; return n / np.maximum(1e-9, np.linalg.norm(n, axis=1))[:, None]


def hundido(P, Q, u=None):
    """cuánto hay que mover P para sacarlo de Q: en la dirección u o, sin ella, en la mejor → (metros, dirección); (0, None) si no se tocan"""
    best = (9.0, None)
    for a in np.r_[_ejes(P), _ejes(Q)]:
        p, q = P @ a, Q @ a; mas, menos = q.max() - p.min(), p.max() - q.min()      # moviendo P hacia +a o hacia −a
        if min(mas, menos) <= 1e-6: return 0.0, None
        if u is None:
            if mas < best[0]: best = (mas, a)
            if menos < best[0]: best = (menos, -a)
        else:
            k = float(u @ a); d = mas / k if k > 1e-3 else menos / -k if k < -1e-3 else 9.0
            if d < best[0]: best = (d, u)
    return float(best[0]), best[1]


def choque(A, B, u=None):
    """el peor hundimiento entre los volúmenes de dos cosas que coinciden en altura"""
    r = (0.0, None)
    for P, a0, a1 in A:
        for Q, b0, b1 in B:
            if min(a1, b1) - max(a0, b0) < 0.03: continue
            d = hundido(P, Q, u)
            if d[0] > r[0]: r = d
    return r


def _mover(o, v, cosas):
    if "caja" not in o: o["x"], o["y"] = round(o["x"] + float(v[0]), 3), round(o["y"] + float(v[1]), 3); return
    b = o["caja"]; b["cx"] += float(v[0]); b["cy"] += float(v[1])
    for q in cosas:
        if q.get("de") == o["id"]: q["x"], q["y"] = round(q["x"] + float(v[0]), 3), round(q["y"] + float(v[1]), 3)      # lo que lleva encima va con ella


def _no_cuenta(a, b):
    """parejas que es normal que se toquen: la silla y su mesa, el aparato en su mueble, dos muebles fijos (la cocina se encaja en cocina.py)"""
    ta, tb = a["tipo"], b["tipo"]; f = lambda o: PESO.get(o["tipo"], 1) if "caja" in o else 1
    if any(o["tipo"] in ("lampara_pie", "planta") and "caja" in o and o["caja"]["z0"] > 0.25 for o in (a, b)): return True      # una lámpara de mesa o una maceta encima de algo
    return {ta, tb} <= {"silla", "mesa", "mesita"} and ta != tb or min(f(a), f(b)) >= 7


def separar(t, esc, dentro=None, tope=0.45):
    """dentro(x, y): ¿cae dentro de la habitación? → cuántas cosas ha movido, estrechado o quitado"""
    cosas = esc.get("cosas") or []; peso = lambda o: PESO.get(o["tipo"], 1) if "caja" in o else 1; tam = lambda o: o["caja"]["sx"] * o["caja"]["sy"] if "caja" in o else o["an"] * o["fo"]; nom = lambda o: (o.get("nombre") or o["tipo"]) if "caja" in o else o["tipo"]; dentro = dentro or (lambda x, y: True)
    L = [o for o in esc["objetos"] if o["tipo"] not in NO] + [q for q in cosas if q.get("de") == "suelo"]; de = {id(o): np.array([o["caja"]["cx"], o["caja"]["cy"]] if "caja" in o else [o["x"], o["y"]]) for o in L}; W = {id(o): o.get("an") for o in L}; hechos = {}; mal = set()
    sitio = lambda o: np.array([o["caja"]["cx"], o["caja"]["cy"]] if "caja" in o else [o["x"], o["y"]])
    en_casa = lambda o, v: all(dentro(x + v[0], y + v[1]) for P, z0, z1 in volumenes(o) for x, y in P * 0.96 + P.mean(0) * 0.04) if "caja" not in o or o["tipo"] in ("silla", "lampara_pie", "sillon", "mesita") else True
    for _ in range(80):
        V = {id(o): volumenes(o) for o in L}; peor = None
        for i, a in enumerate(L):
            for b in L[i + 1:]:
                if _no_cuenta(a, b) or (id(a), id(b)) in mal: continue
                d, _u = choque(V[id(a)], V[id(b)])
                if d > (0.05 if {a["tipo"], b["tipo"]} == {"silla"} else 0.012) and (peor is None or d > peor[0]): peor = (d, a, b)
        if peor is None: break
        d, a, b = peor; m, f = (a, b) if (peso(a), tam(a)) <= (peso(b), tam(b)) else (b, a); Vm, Vf = V[id(m)], V[id(f)]; otros = [o for o in L if o is not m and o is not f and not _no_cuenta(m, o)]; antes = sum(choque(Vm, V[id(o)])[0] for o in otros); E = [choque(Vm, Vf)[1]]
        for o in (m, f):
            y = o["caja"]["yaw"] if "caja" in o else o.get("yaw", 0.0); E += [np.array([math.cos(y + k * math.pi / 2), math.sin(y + k * math.pi / 2)]) for k in range(4)]
        op = []; estaba = m["tipo"] == "silla" and not en_casa(m, (0, 0))
        for k, u in enumerate(E):
            if u is None: continue
            s = choque(Vm, Vf, u)[0] + HOLGURA; v = np.asarray(u) * s
            if np.hypot(*(sitio(m) + v - de[id(m)])) > tope: continue
            if not en_casa(m, v) and not estaba: continue
            M = [(P + v, z0, z1) for P, z0, z1 in Vm]; de_mas = sum(choque(M, V[id(o)])[0] for o in otros) - antes
            if de_mas < 0.6 * s: op.append((s + 1.5 * max(0, de_mas), k, v))
        if op:
            v = min(op, key=lambda q: q[:2])[2]; _mover(m, v, cosas); hechos.setdefault(id(m), [m, f, None])[2] = float(np.hypot(*(sitio(m) - de[id(m)]))); continue
        if "caja" not in m and m["an"] > 0.72 * W[id(m)]: k = 0.9; m["an"], m["fo"] = round(m["an"] * k, 3), round(m["fo"] * k, 3); hechos.setdefault(id(m), [m, f, 0.0]); continue
        if "caja" not in m or m["tipo"] == "silla" and f["tipo"] == "silla" and d > 0.22 or m["tipo"] in ("lampara_pie", "planta") and d > 0.08:
            (cosas if "caja" not in m else esc["objetos"]).remove(m); L = [o for o in L if o is not m]; hechos[id(m)] = [m, f, None]; continue      # no cabe: era la misma cosa contada dos veces, o está mal medida
        mal.add((id(a), id(b)))
    for m, f, d in hechos.values(): t.log(f"{nom(m)}: atravesaba {nom(f)}, " + ("no cabe y no se pone" if d is None else f"apartada {100 * d:.0f} cm"))
    if mal: t.log(f"choques sin arreglar: {len(mal)}")
    return len(hechos)
