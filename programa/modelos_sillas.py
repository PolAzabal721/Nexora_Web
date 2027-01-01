# (24 dic) Más sillas (lo carga constructor_blender.py con exec): de respaldo alto tapizado, de patín, modernas de tela con patas finas, de palillos, de chapa y de concha lisa.
# Antes todas las tapizadas eran la misma silla de madera con dos cojines: las de piel con pie de metal, que hay en media España, no se parecían. +y = respaldo, como en modelos_pro
def lamina(n, cara, nu, nv, grosor, m, uv=(0.5, 0.5), sub=2, fino=0.25):
    """panel blando curvado: cara(u, v) con u de −1 a 1 y v de 0 a 1 da la superficie de delante; por detrás va la misma, hacia dentro, con los cantos cerrados"""
    vs, fs, I = [], [], lambda l_, i, j: l_ * (nu + 1) * (nv + 1) + j * (nu + 1) + i; e = 0.02
    def nor(u, v): a, b = cara(min(1, u + e), v) - cara(max(-1, u - e), v), cara(u, min(1, v + e)) - cara(u, max(0, v - e)); return a.cross(b).normalized()
    for l_ in (0, 1):
        for j in range(nv + 1):
            for i in range(nu + 1): u, v = -1 + 2 * i / nu, j / nv; p = cara(u, v); q = p if l_ == 0 else p - nor(u, v) * (grosor(u, v) if callable(grosor) else grosor * (1 - fino * v)); vs.append(tuple(q))
    for j in range(nv):
        for i in range(nu): fs += [(I(0, i, j), I(0, i + 1, j), I(0, i + 1, j + 1), I(0, i, j + 1)), (I(1, i, j + 1), I(1, i + 1, j + 1), I(1, i + 1, j), I(1, i, j))]
    for i in range(nu): fs += [(I(0, i, nv), I(0, i + 1, nv), I(1, i + 1, nv), I(1, i, nv)), (I(0, i + 1, 0), I(0, i, 0), I(1, i, 0), I(1, i + 1, 0))]
    for j in range(nv): fs += [(I(0, 0, j + 1), I(1, 0, j + 1), I(1, 0, j), I(0, 0, j)), (I(0, nu, j), I(1, nu, j), I(1, nu, j + 1), I(0, nu, j + 1))]
    ob = malla(n, vs, fs, [m], suave=True); bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()
    if sub: s = ob.modifiers.new("s", "SUBSURF"); s.levels = sub; s.render_levels = sub
    return ob


def _curva(P, t):
    """Catmull-Rom por los puntos P, t de 0 a 1"""
    f = t * (len(P) - 1); i = min(int(f), len(P) - 2); r = f - i; p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
    return tuple(0.5 * (2 * p1[k] + (p2[k] - p0[k]) * r + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * r * r + (3 * p1[k] - p0[k] - 3 * p2[k] + p3[k]) * r ** 3) for k in range(len(p1)))


def _doblado(P, r=0.05, paso=6):
    """polilínea con las esquinas redondeadas (tubo doblado)"""
    out = [Vector(P[0])]
    for a, b, c in zip(P, P[1:], P[2:]):
        a, b, c = Vector(a), Vector(b), Vector(c); u, v = (a - b), (c - b); k = min(r, 0.49 * u.length, 0.49 * v.length); p, q = b + u.normalized() * k, b + v.normalized() * k
        out += [p.lerp(b, t).lerp(b.lerp(q, t), t) for t in [i / paso for i in range(paso + 1)]]
    return [tuple(p) for p in out + [Vector(P[-1])]]


def metal_silla(o, nm):
    c = o.get("color_patas"); q = o.get("patas_que")
    if q == "negras" or (c and sum(c[:3]) < 200 and q != "metal"): return mat("metal_negro_silla", (24, 24, 26), rough=0.42, coat=0.2)
    if q == "blancas": return mat("metal_blanco_silla", (232, 231, 228), rough=0.35, coat=0.3)
    return mat("cromo_silla", (214, 215, 217), metal=1.0, rough=0.13)


def silla_alta(o, ex, ey, z0, z1):
    """tapizada entera, de respaldo alto y recto (tipo parsons), con cuatro patas cuadradas"""
    nm = f"obj{o['id']}"; TE = tejido(o, nm, o["color"]); c = o.get("color_patas"); MA = metal_silla(o, nm) if o.get("patas_que") in ("metal", "negras", "blancas") else acabado(nm + "_patas", c if c and (es_madera(c) or sum(c[:3]) < 240 or o.get("lacada")) else (74, 50, 34), madera=False if o.get("lacada") else None)
    w, f = min(0.245, max(0.20, ex)), min(0.27, max(0.22, ey)); hs = z0 + 0.47; z1 = min(z0 + 1.10, max(z1, z0 + 0.90)); A = z1 - hs + 0.09; P = []
    P += cojin_cosido(nm + "_asiento", -w, w, -f, f - 0.055, hs - 0.105, hs - 0.012, TE, 0.030, 0.020, 0.006, None, 0.002, o["id"])
    def cara(u, v): k = abs(u); return Vector((u * w * (1 - 0.05 * v * v), f - 0.075 + 0.085 * v ** 1.5 + 0.012 * (1 - k * k) - 0.010 * math.sin(math.pi * v), hs - 0.09 + A * v - 0.022 * k ** 6 * v ** 8))
    P.append(lamina(nm + "_respaldo", cara, 14, 14, 0.062, TE, fino=0.35, sub=2))
    for sx in (-1, 1): P += [caja(nm + "_pata", sx * (w - 0.026) - 0.019, sx * (w - 0.026) + 0.019, -f + 0.012, -f + 0.05, z0, hs - 0.10, MA, bev=0.003), cil(nm + "_pata", (sx * (w - 0.026), f - 0.075, hs - 0.09), (sx * (w - 0.022), f - 0.01, z0), 0.024, MA, r1=0.018, seg=20)]
    return P


def silla_patin(o, ex, ey, z0, z1):
    """asiento y respaldo alto de una pieza, acolchados, sobre un tubo cromado que hace de muelle (cantilever)"""
    nm = f"obj{o['id']}"; TE = tejido(o, nm, o["color"]); CR = metal_silla(o, nm); w, f = min(0.235, max(0.20, ex)), min(0.29, max(0.24, ey)); hs = z0 + 0.46; z1 = min(z0 + 1.12, max(z1, z0 + 0.88)); al = z1 - hs
    pf = [(-f + 0.02, hs - 0.030), (-f + 0.045, hs - 0.004), (-0.10, hs + 0.004), (f - 0.20, hs - 0.012), (f - 0.105, hs + 0.012), (f - 0.062, hs + 0.10), (f - 0.050, hs + 0.40 * al), (f - 0.022, hs + 0.72 * al), (f + 0.030, z1)]
    L = [0.0]
    for i in range(1, 81): a, b = _curva(pf, (i - 1) / 80), _curva(pf, i / 80); L.append(L[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    def por_largo(v):                                                         # el mismo paso de tela en el asiento y en el respaldo
        s = v * L[-1]; i = min(79, max(0, next((k for k, x in enumerate(L) if x >= s), 80) - 1)); r = (s - L[i]) / max(1e-6, L[i + 1] - L[i]); return _curva(pf, (i + r) / 80)
    def cara(u, v):
        y, z = por_largo(v); k = abs(u); an = w * (1 - 0.10 * math.exp(-((v - 0.47) / 0.10) ** 2) - 0.10 * max(0, v - 0.72)); s = max(0.0, min(1.0, (v - 0.40) / 0.15))
        return Vector((u * an, y - 0.016 * k ** 2.5 * s, z + 0.012 * k ** 3 * (1 - s) - 0.030 * k ** 5 * max(0, (v - 0.86) / 0.14)))
    P = [lamina(nm + "_asiento", cara, 14, 34, lambda u, v: 0.052 if v < 0.42 else 0.052 - 0.020 * min(1, (v - 0.42) / 0.25), TE, sub=2)]
    x = w - 0.020; r = 0.0125; yb, yd = f - 0.03, -f + 0.03; h = hs - 0.075
    if o.get("patin") == "pletina":                                           # de pletina ancha
        for sx in (-1, 1): P.append(caja(nm + "_pletina", sx * x - 0.022, sx * x + 0.022, yd, yb, z0, z0 + 0.009, CR, bev=0.002))
    P.append(_tubo(nm + "_tubo", _doblado([(-x, 0.05, h), (-x, yd, h), (-x, yd + 0.012, z0 + r), (-x, yb, z0 + r), (x, yb, z0 + r), (x, yd + 0.012, z0 + r), (x, yd, h), (x, 0.05, h)], 0.062), r, CR, cerrado=False, seg=16)); P.append(caja(nm + "_base", -x - 0.008, x + 0.008, -f + 0.07, 0.10, h + 0.006, h + 0.020, mat("negro_mate", (22, 22, 23), rough=0.7), bev=0.003))
    return P


def silla_moderna(o, ex, ey, z0, z1):
    """de tela o terciopelo, respaldo envolvente y cuatro patas finas de metal"""
    nm = f"obj{o['id']}"; TE = tejido(o, nm, o["color"]); q = o.get("patas_que"); c = o.get("color_patas"); MA = acabado(nm + "_patas", c if c and es_madera(c) else (168, 124, 82)) if q == "madera" else metal_silla(o if q else {**o, "patas_que": "negras"}, nm)
    w, f = min(0.27, max(0.22, ex)), min(0.28, max(0.23, ey)); hs = z0 + 0.47; z1 = min(z0 + 0.98, max(z1, z0 + 0.78)); al = z1 - hs; P = []
    P.append(loft(nm + "_asiento", [(hs - 0.085, 0, -0.01, w * 0.86, f * 0.86, 3.2), (hs - 0.075, 0, -0.01, w * 0.94, f * 0.94, 3.2), (hs - 0.045, 0, -0.01, w, f, 3.2), (hs - 0.012, 0, -0.01, w * 0.985, f * 0.985, 3.2), (hs + 0.012, 0, -0.01, w * 0.90, f * 0.90, 3.2), (hs + 0.022, 0, -0.01, w * 0.6, f * 0.6, 3.2), (hs + 0.024, 0, -0.01, w * 0.2, f * 0.2, 3.2)], TE, seg=48, exp=3.2, sub=1))
    B = math.radians(82)
    def cara(u, v):                                                           # abraza por los lados y sube por detrás
        a = u * B; k = abs(u); r1, r2 = (w + 0.012 + 0.020 * v), (f + 0.005 + 0.045 * v); return Vector((math.sin(a) * r1 * 0.985, math.cos(a) * r2 - 0.02, hs - 0.055 + (al + 0.055) * v * (1 - 0.62 * max(0, (k - 0.30) / 0.70) ** 1.7)))
    P.append(lamina(nm + "_respaldo", cara, 26, 10, -0.045, TE, fino=0.30, sub=2))
    for sx in (-1, 1):
        for sy in (-1, 1): P.append(cil(nm + "_pata", (sx * (w - 0.055), sy * (f - 0.07), hs - 0.08), (sx * (w - 0.012), sy * (f - 0.015), z0), 0.0105 if q != "madera" else 0.017, MA, r1=0.0085 if q != "madera" else 0.011, seg=16))
        P.append(cil(nm + "_barra", (sx * (w - 0.06), -f + 0.075, hs - 0.088), (sx * (w - 0.06), f - 0.075, hs - 0.088), 0.008, MA, seg=12))
    return P


def silla_palillos(o, ex, ey, z0, z1):
    """de madera, con el asiento vaciado, palillos en el respaldo y patas torneadas (Windsor)"""
    nm = f"obj{o['id']}"; MA = acabado(nm + "_m", o["color"], madera=False if o.get("lacada") else None); w, f = min(0.235, max(0.19, ex)), min(0.235, max(0.19, ey)); hs = z0 + 0.45; z1 = min(z0 + 1.05, max(z1, z0 + 0.80)); P = []
    P.append(loft(nm + "_asiento", [(hs - 0.034, 0, 0, w * 0.90, f * 0.90, 2.8), (hs - 0.022, 0, 0, w * 0.985, f * 0.985, 2.8), (hs - 0.006, 0, 0, w, f, 2.8), (hs + 0.002, 0, 0, w * 0.97, f * 0.97, 2.8), (hs - 0.004, 0, 0, w * 0.80, f * 0.80, 2.6), (hs - 0.008, 0, 0, w * 0.4, f * 0.4, 2.4), (hs - 0.008, 0, 0, w * 0.1, f * 0.1, 2.4)], MA, seg=48, exp=2.8, sub=1))
    al = z1 - hs; ly = lambda x, z: f - 0.045 + 0.10 * (z - hs) / al - 0.06 * (x / w) ** 2; T_ = [(0, 0), (0.0095, 0), (0.0095, 0.12), (0.013, 0.34), (0.0125, 0.52), (0.0085, 0.80), (0.0075, 1.0), (0, 1.0)]
    n_ = 7
    for k in range(n_):
        x0 = -w * 0.76 + 1.52 * w * k / (n_ - 1); x1 = x0 * 1.10; g_ = k in (0, n_ - 1); a, b = Vector((x0, ly(x0, hs) - 0.005, hs - 0.012)), Vector((x1, ly(x1, z1 - 0.05), z1 - 0.045)); L = (b - a).length; q = torno(nm + "_palillo", [(r * (1.45 if g_ else 0.85), z * L) for r, z in T_], MA, seg=14); q.rotation_mode = "QUATERNION"; q.rotation_quaternion = Vector((0, 0, 1)).rotation_difference((b - a).normalized()); q.location = a; P.append(q)
    def cara(u, v): x = u * w * 0.95; return Vector((x, ly(x, z1 - 0.035) - 0.010, z1 - 0.078 + 0.078 * v * (1 - 0.10 * u * u)))
    P.append(lamina(nm + "_copete", cara, 16, 4, -0.018, MA, fino=0.1, sub=1)); pt = [(0, 0), (0.0095, 0), (0.012, 0.10), (0.0165, 0.36), (0.0125, 0.46), (0.0185, 0.52), (0.0175, 0.72), (0.0125, 0.94), (0.012, 1.0), (0, 1.0)]
    for sx in (-1, 1):
        for sy in (-1, 1): a, b = Vector((sx * (w + 0.012), sy * (f + 0.018), z0)), Vector((sx * w * 0.66, sy * f * 0.66, hs - 0.02)); L = (b - a).length; q = torno(nm + "_pata", [(r, z * L) for r, z in pt], MA, seg=18); q.rotation_mode = "QUATERNION"; q.rotation_quaternion = Vector((0, 0, 1)).rotation_difference((b - a).normalized()); q.location = a; P.append(q)
        k = 0.40; x = sx * (w + 0.012 + (0.66 * w - w - 0.012) * k); y = f + 0.018 + (0.66 * f - f - 0.018) * k; P.append(cil(nm + "_trav", (x, -y, z0 + k * (hs - z0)), (x, y, z0 + k * (hs - z0)), 0.009, MA, seg=14))
    P.append(cil(nm + "_trav", (-(w + 0.012 + (0.66 * w - w - 0.012) * 0.4), 0, z0 + 0.4 * (hs - z0)), ((w + 0.012 + (0.66 * w - w - 0.012) * 0.4), 0, z0 + 0.4 * (hs - z0)), 0.009, MA, seg=14)); return P


def silla_chapa(o, ex, ey, z0, z1):
    """de chapa pintada, tipo taller (Tolix): asiento con el canto doblado, pala ancha en el respaldo y patas abiertas"""
    nm = f"obj{o['id']}"; c = o["color"]; MA = mat(nm + "_chapa", c, metal=1.0, rough=0.34) if max(c[:3]) - min(c[:3]) < 24 and 130 < sum(c[:3]) / 3 < 205 else mat(nm + "_chapa", c, rough=0.32, coat=0.45); w, f = min(0.22, max(0.18, ex)), min(0.22, max(0.18, ey)); hs = z0 + 0.45; z1 = min(z0 + 0.90, max(z1, z0 + 0.80)); al = z1 - hs; P = []
    P.append(loft(nm + "_asiento", [(hs - 0.038, 0, 0, w, f, 6.0), (hs - 0.006, 0, 0, w, f, 6.0), (hs, 0, 0, w * 0.985, f * 0.985, 6.0), (hs - 0.002, 0, 0, w * 0.90, f * 0.90, 6.0), (hs - 0.006, 0, 0, w * 0.5, f * 0.5, 5.0), (hs - 0.006, 0, 0, w * 0.1, f * 0.1, 4.0)], MA, seg=56, exp=6.0, tapa_abajo=False, sub=1))
    for sx in (-1, 1):
        for sy in (-1, 1): a, b = (sx * (w - 0.026), sy * (f - 0.026), hs - 0.02), (sx * (w + 0.022), sy * (f + 0.022), z0); P.append(cil(nm + "_pata", a, b, 0.024, MA, r1=0.013, seg=6))
    y = lambda z: f - 0.012 + 0.075 * (z - hs) / al
    P.append(_tubo(nm + "_arco", _doblado([(-w + 0.012, y(hs) - 0.01, hs - 0.02), (-w + 0.022, y(hs + 0.5 * al), hs + 0.5 * al), (-w * 0.80, y(z1), z1 - 0.012), (w * 0.80, y(z1), z1 - 0.012), (w - 0.022, y(hs + 0.5 * al), hs + 0.5 * al), (w - 0.012, y(hs) - 0.01, hs - 0.02)], 0.10, 8), 0.0125, MA, cerrado=False, seg=14))
    def cara(u, v): z = hs - 0.012 + (al + 0.002) * v; an = 0.060 + 0.020 * math.cos(math.pi * (v - 0.15)); return Vector((u * an, y(z) - 0.002 + 0.006 * (1 - u * u), z))
    P.append(lamina(nm + "_pala", cara, 8, 12, -0.004, MA, fino=0.0, sub=1)); return P


def silla_concha(o, ex, ey, z0, z1):
    """la concha de plástico de siempre: lisa si no se ve acolchada, con patas de madera o de varilla"""
    if o.get("tapizada") is None: o["tapizada"] = False
    return silla_pro(o, ex, ey, z0, z1)


SILLAS.update(alta=silla_alta, patin=silla_patin, moderna=silla_moderna, palillos=silla_palillos, chapa=silla_chapa, concha=silla_concha)


def silla_barra(o, ex, ey, z0, z1):
    """(24 dic) taburete de barra con respaldo: asiento acolchado sobre una columna cromada con su reposapiés y base redonda, o con cuatro patas altas (o["barra"] = "patas")"""
    nm = f"obj{o['id']}"; TE = tejido(o, nm, o["color"]); CR = metal_silla(o, nm); w, f = min(0.235, max(0.19, ex)), min(0.235, max(0.19, ey)); hs = z0 + min(0.80, max(0.62, o.get("z_asiento", 0.68))); z1 = min(hs + 0.46, max(z1, hs + 0.26)); al = z1 - hs; P = []
    P += cojin_cosido(nm + "_asiento", -w, w, -f, f - 0.02, hs - 0.075, hs - 0.008, TE, 0.045, 0.016, 0.008, None, 0.002, o["id"])
    def cara(u, v): k = abs(u); return Vector((u * w * (0.97 - 0.05 * v), f - 0.055 + 0.075 * v - 0.030 * k ** 2.2, hs - 0.03 + (al + 0.03) * v - 0.020 * k ** 6 * v ** 6))
    P.append(lamina(nm + "_respaldo", cara, 14, 10, 0.050, TE, fino=0.30, sub=2))
    if o.get("barra") == "patas":
        MA = acabado(nm + "_patas", o["color_patas"]) if o.get("color_patas") and es_madera(o["color_patas"]) else CR if o.get("patas_que") == "metal" else metal_silla({**o, "patas_que": o.get("patas_que") or "negras"}, nm); r = 0.016 if MA.name.endswith("_mad") else 0.0115
        for sx in (-1, 1):
            for sy in (-1, 1): P.append(cil(nm + "_pata", (sx * (w - 0.045), sy * (f - 0.045), hs - 0.07), (sx * (w + 0.012), sy * (f + 0.012), z0), r, MA, r1=0.8 * r, seg=18))
        k = 0.30; q = lambda a: a + 0.012 - (0.057) * k; z = z0 + k * (hs - 0.07 - z0)
        for a, b in (((-q(w), -q(f)), (q(w), -q(f))), ((-q(w), q(f)), (q(w), q(f))), ((-q(w), -q(f)), (-q(w), q(f))), ((q(w), -q(f)), (q(w), q(f)))): P.append(cil(nm + "_trav", (*a, z), (*b, z), 0.7 * r, MA, seg=14))
        return P
    P += [torno(nm + "_base", [(0, 0), (0.205, 0), (0.205, 0.006), (0.196, 0.011), (0.06, 0.020), (0.032, 0.040), (0.0, 0.040)], CR, c=(0, 0, z0), seg=72), cil(nm + "_columna", (0, 0, z0 + 0.03), (0, 0, z0 + 0.42), 0.027, CR, seg=36), cil(nm + "_piston", (0, 0, z0 + 0.42), (0, 0, hs - 0.085), 0.019, CR, seg=32), torno(nm + "_campana", [(0, 0), (0.028, 0), (0.090, 0.028), (0.090, 0.034), (0, 0.034)], CR, c=(0, 0, hs - 0.112), seg=40)]
    aro = [(0.155 * math.cos(a), -0.055 + 0.125 * math.sin(a), z0 + 0.30) for a in [math.radians(200 + 140 * k / 20) for k in range(21)]]; P.append(_tubo(nm + "_reposapies", [(-0.024, 0.0, z0 + 0.30)] + aro + [(0.024, 0.0, z0 + 0.30)], 0.0095, CR, cerrado=False, seg=14)); P.append(cil(nm + "_palanca", (0.03, 0, hs - 0.095), (w + 0.01, -0.02, hs - 0.10), 0.005, CR, seg=12)); return P


def _listones(nm, pts, an, gr, MA, eje=(0, 1, 0)):
    """una tabla que sigue unos puntos: an de alto, gr de grueso"""
    vs, fs = [], []; n = len(pts)
    for i, p in enumerate(pts):
        p = Vector(p); d = (Vector(pts[min(n - 1, i + 1)]) - Vector(pts[max(0, i - 1)])).normalized(); e = Vector(eje); e = (e - d * e.dot(d)).normalized(); a = d.cross(e)
        for s, q in ((-1, -1), (1, -1), (1, 1), (-1, 1)): vs.append(tuple(p + e * (s * gr / 2) + a * (q * an / 2)))
    for i in range(n - 1): fs += [(4 * i + r, 4 * i + (r + 1) % 4, 4 * i + 4 + (r + 1) % 4, 4 * i + 4 + r) for r in range(4)]
    ob = malla(nm, vs, fs + [(3, 2, 1, 0), tuple(4 * (n - 1) + r for r in range(4))], [MA], suave=False); b = ob.modifiers.new("b", "BEVEL"); b.width = min(0.003, gr * 0.2); b.segments = 2; return ob


def silla_alta_madera(o, ex, ey, z0, z1):
    """(30 dic) la silla alta de cocina de madera: patas cuadradas que siguen hacia arriba, faldón, travesaños abajo, copete curvado y aspa (o tablas, o barrotes); y su cojín atado"""
    nm = f"obj{o['id']}"; c = o.get("color_patas") or o["color"]; MA = acabado(nm + "_m", c); w, f = min(0.22, max(0.185, ex)), min(0.225, max(0.185, ey)); hs = z0 + min(0.76, max(0.60, o.get("z_asiento", 0.64))); z1 = min(hs + 0.40, max(z1, hs + 0.27)); al = z1 - hs; P = []; g = 0.017
    ly = lambda z: f - g + 0.055 * max(0.0, (z - hs) / al) ** 1.2 + 0.035 * max(0.0, (hs - z) / (hs - z0)) ** 2
    for s in (-1, 1):
        P.append(_listones(nm + "_pata", [(s * (w - g), -f + g, hs - 0.02), (s * (w - g + 0.008), -f + g - 0.004, z0)], 0.036, 0.036, MA)); P.append(_listones(nm + "_larguero", [(s * (w - g + 0.006 * max(0, (hs - z) / (hs - z0))), ly(z), z) for z in [z0 + (z1 - 0.055 - z0) * k / 16 for k in range(17)]], 0.034, 0.030, MA))
        P.append(caja(nm + "_faldon", *sorted((s * (w - 0.008), s * (w - 0.028))), -f + 0.03, f - 0.03, hs - 0.085, hs - 0.018, MA, bev=0.002)); P.append(caja(nm + "_trav", *sorted((s * (w - 0.002), s * (w - 0.022))), -f + 0.03, f, z0 + 0.20, z0 + 0.235, MA, bev=0.002))
    P += [caja(nm + "_faldon", -w + 0.03, w - 0.03, -f + 0.008, -f + 0.028, hs - 0.085, hs - 0.018, MA, bev=0.002), caja(nm + "_faldon", -w + 0.03, w - 0.03, f - 0.028, f - 0.008, hs - 0.085, hs - 0.018, MA, bev=0.002), caja(nm + "_trav", -w + 0.02, w - 0.02, -f + 0.004, -f + 0.026, z0 + 0.255, z0 + 0.29, MA, bev=0.002), caja(nm + "_trav", -w + 0.02, w - 0.02, f + 0.004, f + 0.024, z0 + 0.255, z0 + 0.29, MA, bev=0.002), caja(nm + "_asiento", -w - 0.004, w + 0.004, -f - 0.008, f - 0.034, hs - 0.018, hs, MA, bev=0.005)]
    cu = lambda u, z, k=0.022: (u * (w + 0.004), ly(z) + k * (1 - u * u), z); zc = z1 - 0.036; P.append(_listones(nm + "_copete", [cu(-1.04 + 2.08 * i / 16, zc) for i in range(17)], 0.075, 0.020, MA)); zb = hs + 0.055; zt = zc - 0.032
    if o["alta_madera"] == "aspa":
        for s in (-1, 1): P.append(_listones(nm + "_aspa", [cu(s * (-0.90 + 1.80 * i / 12), zb + (zt - zb) * i / 12, 0.012 + 0.006 * s) for i in range(13)], 0.030, 0.012, MA))
    elif o["alta_madera"] == "barrotes": P += [_listones(nm + "_barrote", [cu(u, hs - 0.01, 0.0), cu(u, zt + 0.01)], 0.020, 0.012, MA, eje=(1, 0, 0)) for u in (-0.60, -0.30, 0.0, 0.30, 0.60)]
    else: P += [_listones(nm + "_tabla", [cu(-0.95 + 1.90 * i / 14, zb + (zt - zb) * k, 0.018) for i in range(15)], 0.045, 0.014, MA) for k in (0.12, 0.60)]
    if o.get("cojin_atado"): P += cojin_cosido(nm + "_cojin", -w + 0.004, w - 0.004, -f - 0.002, f - 0.045, hs + 0.001, hs + 0.050, tejido(o, nm, o["color"]), 0.030, 0.012, 0.006, None, 0.002, o["id"])
    return P


_silla_barra_forrada = silla_barra


def silla_barra(o, ex, ey, z0, z1): return silla_alta_madera(o, ex, ey, z0, z1) if o.get("alta_madera") else _silla_barra_forrada(o, ex, ey, z0, z1)


SILLAS.update(barra=silla_barra)


def silla_tubo(o, ex, ey, z0, z1):
    """(25 dic) la de colegio, de oficina antigua o apilable: armazón de tubo de hierro (verde, gris, negro o cromado) con el asiento y el respaldo de contrachapado, cada uno en su plancha curvada"""
    nm = f"obj{o['id']}"; ch = o["color"] if es_madera(o["color"]) else (214, 174, 122); MA = acabado(nm + "_chapa", ch, rough=0.32); c = o.get("color_patas") or (92, 96, 98); TU = metal_silla(o, nm) if o.get("patas_que") in ("metal", "negras") else mat(nm + "_tubo", c, rough=0.42, coat=0.35)
    w, f = min(0.205, max(0.175, ex - 0.015)), min(0.215, max(0.185, ey)); hs = z0 + 0.45; z1 = min(z0 + 0.88, max(z1, z0 + 0.74)); r = 0.0105; x = w - 0.008; ya = f + 0.055; P = []
    inc = (ya - (f - 0.045)) / max(0.1, z1 - hs)                              # el respaldo se echa un poco atrás
    for sx in (-1, 1):                                                        # pata de delante, larguero bajo el asiento y montante del respaldo: el mismo tubo
        P.append(_tubo(nm + "_tubo", _doblado([(sx * (x + 0.012), -f - 0.012, z0 + 0.004), (sx * x, -f + 0.03, hs - 0.020), (sx * x, f - 0.045, hs - 0.020), (sx * x, ya, z1 - 0.025)], 0.035), r, TU, cerrado=False, seg=14))
        P.append(_tubo(nm + "_tubo", _doblado([(sx * x, f - 0.10, hs - 0.024), (sx * (x + 0.012), f + 0.075, z0 + 0.004)], 0.01), r, TU, cerrado=False, seg=14))
        for y in (-f - 0.012, f + 0.075): P.append(cil(nm + "_taco", (sx * (x + 0.012), y, z0), (sx * (x + 0.012), y, z0 + 0.022), 0.0135, mat("goma", (28, 28, 29), rough=0.8), seg=14))
    for y, z in ((-f + 0.05, hs - 0.024), (f - 0.07, hs - 0.024)): P.append(cil(nm + "_travesano", (-x, y, z), (x, y, z), r * 0.9, TU, seg=12))
    def asiento(u, v):
        y = -f + 0.004 + 2 * (f - 0.012) * v; k = abs(u); an = w * (1.02 - 0.05 * v - 0.10 * max(0.0, abs(v - 0.5) - 0.40) * 6 * k ** 6); return Vector((u * an, y, hs + 0.004 - 0.010 * (1 - k ** 2) * math.sin(math.pi * min(1, v * 1.15)) - 0.016 * max(0.0, 0.16 - v) / 0.16 * (1 if v < 0.16 else 0) + 0.010 * max(0.0, v - 0.80) / 0.20))
    def respaldo(u, v):
        z = z1 - 0.185 + 0.185 * v; k = abs(u); y = f - 0.045 + inc * (z - hs) + 0.012 - 0.026 * (1 - k ** 2) * -1 - 0.030; an = w * (0.985 - 0.06 * max(0.0, abs(v - 0.5) - 0.36) * 7 * k ** 5); return Vector((u * an, y, z))
    P += [lamina(nm + "_asiento", asiento, 14, 14, lambda u, v: 0.011, MA, sub=2, fino=0.8), lamina(nm + "_respaldo", respaldo, 14, 10, lambda u, v: 0.010, MA, sub=2, fino=0.8)]
    for sx in (-1, 1):
        for z in (z1 - 0.055, z1 - 0.135): P.append(cil(nm + "_remache", (sx * (x - 0.004), f - 0.045 + inc * (z - hs) - 0.026, z), (sx * (x - 0.004), f - 0.045 + inc * (z - hs) + 0.004, z), 0.006, mat("remache", (188, 188, 190), metal=1.0, rough=0.3), seg=12))
    return P


SILLAS.update(tubo=silla_tubo)


def respaldo_de_pie(nm, w, ly, hs, alto, MA):
    """(25 dic) el respaldo de tablas de pie: un copete curvo arriba, un travesaño abajo y las tablas entre los dos, algo abiertas. ly(z): por dónde va el respaldo a esa altura"""
    P = []; zc, zb = hs + 0.93 * alto, hs + 0.24 * alto; n_ = 16
    for z, h, e, cu in ((zc, 0.075, 0.010, 0.026), (zb, 0.036, 0.009, 0.014)):
        vs, fs = [], []
        for i in range(n_ + 1): u = -1 + 2 * i / n_; x = u * (w - 0.016); y = ly(z) + cu * (1 - u * u); s_ = 0.010 * (1 - u * u) if h > 0.05 else 0.0; vs += [(x, y - e, z - h / 2), (x, y + e, z - h / 2), (x, y + e, z + h / 2 + s_), (x, y - e, z + h / 2 + s_)]
        for i in range(n_): a = 4 * i; fs += [(a + r, a + (r + 1) % 4, a + 4 + (r + 1) % 4, a + 4 + r) for r in range(4)]
        fs += [(3, 2, 1, 0), tuple(4 * n_ + r for r in range(4))]; ob = malla(nm + "_trav", vs, fs, [MA], suave=False); bv = ob.modifiers.new("b", "BEVEL"); bv.width = 0.004; bv.segments = 2; P.append(ob)
    n = 5
    for k in range(n):
        u = -0.72 + 1.44 * k / (n - 1); vs, fs = [], []; m = 6
        for i in range(m + 1):
            q = i / m; z = zb + (zc - zb) * q; x = u * (w - 0.02) * (0.90 + 0.10 * q); y = ly(z) + (0.014 + 0.012 * q) * (1 - u * u); an = 0.0145 + 0.002 * q; vs += [(x - an, y - 0.0055, z), (x + an, y - 0.0055, z), (x + an, y + 0.0055, z), (x - an, y + 0.0055, z)]
        for i in range(m): a = 4 * i; fs += [(a + r, a + (r + 1) % 4, a + 4 + (r + 1) % 4, a + 4 + r) for r in range(4)]
        ob = malla(nm + "_tablilla", vs, fs, [MA], suave=False); bv = ob.modifiers.new("b", "BEVEL"); bv.width = 0.0025; bv.segments = 2; P.append(ob)
    return P


def asiento_de_enea(n, w, f, z, m, paso=0.0075, alto=0.0030):
    """(26 dic) la trama en sobre: cada cordón sale de su larguero hacia dentro y dobla en la diagonal; se ven cuatro triángulos con los cordones cruzados"""
    N = max(24, int(2 * max(w, f) / paso * 3)); nx, ny = max(24, int(N * w / max(w, f))), max(24, int(N * f / max(w, f))); vs, fs = [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, v = 2 * i / nx - 1, 2 * j / ny - 1; x, y = u * w, v * f; c = x if abs(v) > abs(u) else y; b = max(abs(u), abs(v)); d = min(1.0, (1 - b) * min(w, f) / 0.014); vs.append((x, y, z + 0.006 - 0.010 * (1 - d) ** 2 - 0.006 * (1 - b) + alto * abs(math.sin(math.pi * c / paso)) - 0.003 * math.exp(-((abs(u) - abs(v)) / 0.035) ** 2)))
    for j in range(ny):
        for i in range(nx): a = j * (nx + 1) + i; fs.append((a, a + 1, a + nx + 2, a + nx + 1))
    P = [malla(n + "_trama", vs, fs, [m], suave=True)]
    for sx, sy, L in ((0, 1, w), (0, -1, w), (1, 0, f), (-1, 0, f)):          # y por los lados, los mismos cordones enrollados en el larguero
        k = int(2 * L / paso); vs, fs = [], []
        for i in range(3 * k + 1):
            t_ = -L + 2 * L * i / (3 * k); r = alto * abs(math.sin(math.pi * t_ / paso))
            for h in (0.004, -0.008, -0.020, -0.032): e = 0.004 * (1 - ((h + 0.014) / 0.018) ** 2) + r; vs.append((t_, sy * (f + e), z + h) if sy else (sx * (w + e), t_, z + h))
        for i in range(3 * k):
            for q in range(3): a = 4 * i + q; fs.append((a, a + 1, a + 5, a + 4) if (sy > 0 or sx < 0) else (a, a + 4, a + 5, a + 1))
        P.append(malla(n + "_canto", vs, fs, [m], suave=True))
    return P


def taburete_segun(o, ex, ey, z0, z1):
    """(26 dic) el taburete que es: de enea o tapizado, cuadrado o redondo, con sus patas de su color; el de madera redondo, el de siempre"""
    q = o.get("asiento")
    if q not in ("enea", "acolchado") and (o.get("redonda") or q is None): return taburete_pro(o, ex, ey, z0, z1)
    nm = f"obj{o['id']}"; cp = o.get("patas_vistas") or o.get("color_patas") or o["color"]; MA = acabado(nm + "_patas", cp, madera=True if max(cp[:3]) < 90 or es_madera(cp) else None); w, f = min(0.26, max(0.13, ex)), min(0.26, max(0.13, ey)); al = z1 - z0; P = []; r = 0.0165 if al < 0.5 else 0.018; ab = 0.0 if al < 0.5 else 0.05
    if o.get("redonda"):                                                      # redondo y tapizado: el cojín, su aro de madera y las cuatro patas abiertas
        R = min(0.22, max(0.14, (ex + ey) / 2)); TE = tejido(o, nm, o["color"]); P = [torno(nm + "_cojin", [(0.001, 0.052), (R * 0.55, 0.050), (R * 0.88, 0.040), (R, 0.020), (R * 0.985, 0.002), (R * 0.94, -0.004), (0.001, -0.004)], TE, c=(0, 0, z1 - 0.052), seg=64), torno(nm + "_aro", [(R * 0.93, 0), (R * 0.93, -0.030), (R * 0.80, -0.030), (R * 0.80, 0)], MA, c=(0, 0, z1 - 0.055), seg=64)]
        for k in range(4):
            a = math.pi / 4 + k * math.pi / 2; c, s = math.cos(a), math.sin(a); P.append(cil(nm + "_pata", (c * R * 0.74, s * R * 0.74, z1 - 0.06), (c * R * 1.05, s * R * 1.05, z0), r, MA, r1=0.8 * r, seg=20)); b = a + math.pi / 2; h = z0 + al * (0.30 if k % 2 else 0.42); g = R * (1.05 - 0.31 * (h - z0) / al); P.append(cil(nm + "_trav", (c * g, s * g, h), (math.cos(b) * g, math.sin(b) * g, h), 0.010, MA, seg=14))
        return P
    zs = z1 - (0.012 if q == "enea" else 0.050)
    for sx in (-1, 1):                                                        # patas en las esquinas; en el de enea asoman, con la punta redondeada
        for sy in (-1, 1):
            x, y = sx * (w - r), sy * (f - r); P.append(cil(nm + "_pata", (x, y, z1 - 0.010 if q == "enea" else zs), (x + sx * ab, y + sy * ab, z0), r, MA, r1=0.82 * r if ab else 0.92 * r, seg=24))
            if q == "enea": P.append(esferas(nm + "_punta", [(x, y, z1 - 0.010, 1.0)], r, MA, seg=16))
    for sx, sy in ((0, -1), (0, 1), (-1, 0), (1, 0)):                         # dos travesaños por lado, a distinta altura
        for h in ((0.30, 0.58) if al > 0.30 else (0.36,)):
            h += 0.05 * abs(sx); z = z0 + h * al; e = ab * (1 - h); P.append(cil(nm + "_trav", (-(w - r) - e, sy * (f - r + e), z), ((w - r) + e, sy * (f - r + e), z), 0.0085, MA, seg=14) if sy else cil(nm + "_trav", (sx * (w - r + e), -(f - r) - e, z), (sx * (w - r + e), (f - r) + e, z), 0.0085, MA, seg=14))
    if q == "enea": P += asiento_de_enea(nm, w - 0.4 * r, f - 0.4 * r, zs, mat(nm + "_enea", o["color"], rough=0.85))
    else:
        P += [caja(nm + "_faldon", -(w - r), w - r, -(f - r), f - r, zs - 0.045, zs, MA, bev=0.003)]; TE = tejido(o, nm, o["color"]) if q == "acolchado" else None
        P += cojin_cosido(nm + "_asiento", -w, w, -f, f, zs, z1 - 0.012, TE, 0.030, 0.014, 0.006, None, 0.0015, o["id"]) if TE else [caja(nm + "_asiento", -w - 0.006, w + 0.006, -f - 0.006, f + 0.006, zs, z1, MA, bev=0.006)]
    return P


SILLAS.update(taburete=taburete_segun)


def cesto_ropa(o, ex, ey, z0, z1):
    """(31 dic) el cesto de la ropa: una bolsa de tela colgada de dos marcos de madera cruzados en tijera"""
    nm = f"obj{o['id']}"; T_ = tejido(o, nm + "_bolsa", o["color"], rough=0.95, pbr_normal=0.6); MA = acabado(nm + "_m", (176, 128, 78), madera=True); w, f = min(ex, 0.32), min(ey, 0.26); h = z1 - z0; P = []
    zf, zb = z0 + 0.14 * h, z0 + 0.90 * h; n = 28; V, C = [], []
    for j, (q, z) in enumerate(((0.62, zf), (0.72, zf + 0.25 * h), (0.90, zf + 0.55 * h), (0.99, zb), (0.95, zb), (0.86, zf + 0.55 * h), (0.60, zf + 0.10 * h))):      # por fuera hacia arriba y por dentro hacia abajo
        for i in range(n): a = 2 * math.pi * i / n; k = (abs(math.cos(a)) ** 5 + abs(math.sin(a)) ** 5) ** (-1 / 5); V.append(((w - 0.018) * k * math.cos(a), (f * q - 0.008) * k * math.sin(a), z + (0.006 * math.sin(3 * a + j) if 0 < j < 5 else 0)))
    for j in range(6):
        for i in range(n): C.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
    C += [tuple(range(n))[::-1], tuple(6 * n + i for i in range(n))]; P.append(malla(nm + "_bolsa", V, C, [T_], suave=True))
    for sx in (-1, 1):
        for s in (-1, 1): P.append(cil(nm + "_pata", (sx * (w - 0.004 - 0.016 * (s > 0)), s * f * 0.95, z0), (sx * (w - 0.004 - 0.016 * (s > 0)), -s * f, zb + 0.02), 0.011, MA, seg=12))
    for s in (-1, 1): P += [cil(nm + "_barra", (-w, s * f, zb + 0.012), (w, s * f, zb + 0.012), 0.012, MA, seg=12), cil(nm + "_barra", (-w + 0.01, s * f * 0.80, z0 + 0.09 * h), (w - 0.01, s * f * 0.80, z0 + 0.09 * h), 0.009, MA, seg=12)]
    return P
