# (25 dic) El baño que hay, no siempre el mismo (lo carga constructor_blender.py con exec; de qué clase es cada pieza lo mira banos.py): inodoro con la cisterna a la vista o metida en la pared, lavabo con pedestal, colgado, en su mueble o de cuenco,
# bañera empotrada con su faldón o exenta, con mampara, con cortina o sola, su grifo y su ducha, y el plato de ducha con sus cristales. Marco propio de cada pieza: el frente mira a −y, la pared está en +y.
def _cromo(): return mat("cromo", (220, 220, 222), metal=1.0, rough=0.15)


def _cristal(): return vidrio_fino("cristal_mampara", (250, 253, 252), refleja=1.5)


def tubo_por(n, pts, r, m, seg=10): q = _Mata(); q.tallo(pts, r, r, seg); return q.malla(n, m)


def _cuelga(a, b, baja, n=16):
    """los puntos de una manguera de a hasta b que cae «baja» metros por debajo de la recta"""
    return [tuple(a[k] + (b[k] - a[k]) * t - (baja * 4 * t * (1 - t) if k == 2 else 0) for k in range(3)) for t in [i / n for i in range(n + 1)]]


def inodoro_segun(o, ex, ey, z0, z1):
    """con la cisterna metida en la pared (y, si va colgado, sin tocar el suelo): la taza sale de la pared y encima está la placa del pulsador"""
    if "tapa_wc" in o or "forma_wc" in o: return inodoro_de(o, ex, ey, z0, z1)      # (25 dic) con su tapa abierta o cerrada y su forma (modelos_aseo.py)
    if o.get("estilo") != "oculta": return inodoro_pro(o, ex, ey, z0, z1)
    nm = f"obj{o['id']}"; fr = o.get("frente", "y0"); W, F = medidas_frente(fr, ex, ey); LO = loza(); CR = _cromo(); L = 0.54; w = 0.182; cy = F - L / 2; ry = L / 2; ha = 0.40; zb = 0.10 if o.get("colgado", True) else 0.0
    P = [loft(nm + "_taza", [(zb, 0, cy + 0.055, w * 0.66, ry - 0.075, 2.8), (zb + 0.05, 0, cy + 0.045, w * 0.76, ry - 0.055, 2.7), (0.26, 0, cy + 0.012, w * 0.94, ry - 0.016, 2.5), (ha - 0.03, 0, cy, w, ry, 2.4), (ha - 0.010, 0, cy, w, ry, 2.4), (ha, 0, cy, w - 0.006, ry - 0.006, 2.4)], LO, seg=56, sub=1),
         caja(nm + "_union", -w * 0.93, w * 0.93, F - 0.22, F, zb + 0.015, ha - 0.006, LO, bev=0.025)]
    for k, (a, b, d) in enumerate(((0.002, 0.020, 0.004), (0.023, 0.046, 0.002))): yb = cy - 0.012; r_ = ry - 0.014; P.append(loft(nm + ("_asiento", "_tapa")[k], [(ha + a, 0, yb, w - 0.002, r_, 2.5), (ha + a + 0.004, 0, yb, w + d, r_ + d, 2.5), (ha + b - 0.004, 0, yb, w + d, r_ + d, 2.5), (ha + b, 0, yb, w - 0.012, r_ - 0.012, 2.5)], LO, seg=56))
    P.append(cil(nm + "_bisagra", (-0.10, F - 0.055, ha + 0.028), (0.10, F - 0.055, ha + 0.028), 0.009, CR)); PL = mat("placa_pulsador_" + (o.get("pulsador") or ""), **({"cromo": dict(color=(214, 215, 217), metal=1.0, rough=0.10), "negro": dict(color=(28, 28, 30), rough=0.3, coat=0.3)}.get(o.get("pulsador")) or dict(color=(236, 236, 234), rough=0.25, coat=0.4))); P.append(caja(nm + "_placa", -0.123, 0.123, F - 0.010, F - 0.001, 0.98, 1.145, PL, bev=0.003))
    for a, b in ((-0.105, -0.004), (0.004, 0.105)): P.append(caja(nm + "_pulsador", a, b, F - 0.0135, F - 0.009, 1.025, 1.10, PL, bev=0.002))
    return enmarcar(P, fr)


def _sifon(nm, zt, F, CR):
    """el desagüe a la vista de un lavabo colgado, con su botella"""
    zs = zt - 0.14; return [cil(nm + "_desague", (0, 0.02, zs + 0.03), (0, 0.02, zs - 0.10), 0.016, CR), cil(nm + "_botella", (0, 0.02, zs - 0.10), (0, 0.02, zs - 0.19), 0.028, CR, seg=24), cil(nm + "_salida", (0, 0.02, zs - 0.125), (0, F, zs - 0.125), 0.015, CR), torno(nm + "_florete", [(0.0, 0), (0.030, 0), (0.026, 0.006), (0, 0.006)], CR, c=(0, 0.02, zs - 0.195), seg=24)]


def lavabo_segun(o, ex, ey, z0, z1):
    e = o.get("estilo")
    if o.get("forma_lavabo") and e not in ("cuenco", "fregadero") and not o.get("encastrado"): return lavabo_de(o, ex, ey, z0, z1)      # (25 dic) de loza y de una pieza, recto o con barriga (modelos_aseo.py)
    if e not in ("colgado", "cuenco") or o.get("encastrado"): return lavabo_pro(o, ex, ey, z0, z1)
    nm = f"obj{o['id']}"; fr = o.get("frente", "y0"); W, F = medidas_frente(fr, ex, ey); LO = loza(); CR = _cromo(); W = max(0.20, min(W, 0.45)); F = max(0.17, min(F, 0.26)); zt = max(0.80, min(z1, 0.95))
    if e == "cuenco": zt += 0.0 if not o.get("sobre") else 0.0; z = zt if o.get("sobre") else zt - 0.13; P = [cuenco(nm + "_seno", min(W, 0.27), min(F, 0.21), z, z + 0.135, LO, borde=0.018, e=2.4, fondo=0.016)] + grifo(nm, F - 0.03, z, CR, largo=0.17, alto=0.24); return enmarcar(P, fr)
    P = [cuenco(nm + "_seno", W, F, zt - 0.125, zt, LO, borde=0.030, e=7, fondo=0.02), caja(nm + "_trasera", -W * 0.96, W * 0.96, F - 0.09, F, zt - 0.11, zt - 0.001, LO, bev=0.012)] + grifo(nm, F - 0.055, zt - 0.001, CR)
    P += [loft(nm + "_medio_pedestal", [(zt - 0.42, 0, F - 0.10, 0.060, 0.075, 3.2), (zt - 0.40, 0, F - 0.105, 0.078, 0.090, 3.2), (zt - 0.11, 0, F - 0.125, 0.098, 0.115, 3.2)], LO, seg=48)] if o.get("medio") else _sifon(nm, zt, F, CR); return enmarcar(P, fr)


def ducha_de_pared(nm, x, y, ha, zb, CR, alto=1.95):
    """la barra con su teleducha: ha = hacia dónde sale de la pared (x, y); zb: a qué altura está el grifo del que sale la manguera"""
    d = lambda k, z: (x + ha[0] * k, y + ha[1] * k, z); la = (-ha[1], ha[0]); z0 = max(zb + 0.35, alto - 0.70); P = [cil(nm + "_barra", d(0.05, z0), d(0.05, alto), 0.0095, CR)]
    for z in (z0 + 0.03, alto - 0.03): P.append(cil(nm + "_fija", d(0.0, z), d(0.05, z), 0.013, CR))
    zc = alto - 0.12; P += [cil(nm + "_corredera", d(0.045, zc - 0.02), d(0.045, zc + 0.02), 0.018, CR), cil(nm + "_mango", d(0.075, zc - 0.17), d(0.105, zc + 0.02), 0.011, CR), cil(nm + "_alcachofa", d(0.098, zc + 0.045), d(0.122, zc + 0.012), 0.034, CR, r1=0.052, seg=32), cil(nm + "_brazo", d(0.05, zc), d(0.092, zc - 0.01), 0.010, CR)]
    a, b = d(0.075, zc - 0.17), (x + ha[0] * 0.05 + la[0] * 0.05, y + ha[1] * 0.05 + la[1] * 0.05, zb); P.append(tubo_por(nm + "_manguera", _cuelga(a, b, 0.22), 0.0065, CR)); return P


def grifo_de_banera(nm, x, y, ha, z, CR):
    """el mezclador de la bañera, en el borde: dos pies, el cuerpo, el caño y los mandos"""
    la = (-ha[1], ha[0]); d = lambda k, s, q: (x + ha[0] * k + la[0] * s, y + ha[1] * k + la[1] * s, z + q); P = [cil(nm + "_cuerpo", d(0, -0.085, 0.065), d(0, 0.085, 0.065), 0.019, CR, seg=24), cil(nm + "_cano", d(0, 0, 0.060), d(0.125, 0, 0.050), 0.013, CR), cil(nm + "_boca", d(0.118, 0, 0.052), d(0.118, 0, 0.026), 0.012, CR)]
    for s in (-0.065, 0.065): P += [cil(nm + "_pie", d(0, s, 0), d(0, s, 0.062), 0.012, CR), cil(nm + "_base", d(0, s, 0), d(0, s, 0.008), 0.023, CR, seg=24)]
    for s, t in ((-0.085, -0.122), (0.085, 0.122)): P.append(cil(nm + "_mando", d(0, s, 0.065), d(0, t, 0.065), 0.023, CR, r1=0.019, seg=24))
    return P


def cortina_de_ducha(nm, x0, x1, y, zb, zt, c, foto=None, recogida=0.62, lado=1, foto_m=None):
    """cuelga de su barra, algo recogida hacia un lado; foto: su dibujo (a su tamaño)"""
    CR = _cromo(); L = (x1 - x0) * recogida; a0 = x1 - L if lado > 0 else x0; n = max(5, int(L / 0.085)); R_ = 10; nz = 14; rnd = random.Random(len(nm) + 5); V, F, U = [], [], []; am = [rnd.uniform(0.020, 0.036) for _ in range(n + 1)]; N_ = n * R_
    m = mat(nm + "_tela", c, img=foto, uv=bool(foto), rough=0.7, sheen=0.15, ext="MIRROR") if foto else mat(nm + "_tela", c, rough=0.7, sheen=0.15); largo = L * 1.35
    for k in range(nz + 1):
        s = k / nz; z = zt + (zb - zt) * s
        for i in range(N_ + 1): w = i / R_; q = am[min(n, int(w))] * (0.45 + 0.55 * min(1.0, 3 * s)); V.append((a0 + L * i / N_ + 0.010 * math.sin(2 * math.pi * w * 2), y + q * math.sin(2 * math.pi * w) + 0.008 * math.sin(2.3 * s + w), z))
    w1 = N_ + 1
    for k in range(nz):
        for i in range(N_):
            f = (k * w1 + i, k * w1 + i + 1, (k + 1) * w1 + i + 1, (k + 1) * w1 + i); F.append(f)
            for j in f: a, b = j % w1, j // w1; U.append((largo * a / N_ / (foto_m or [largo, 1])[0], 1 - (zt - zb) * b / nz / (foto_m or [1, zt - zb])[1]))
    t = malla(nm + "_cortina", V, F, [m], uvs=U if foto else None, suave=True); g = t.modifiers.new("g", "SOLIDIFY"); g.thickness = 0.0012; P = [t, cil(nm + "_barra", (x0 - 0.02, y, zt + 0.035), (x1 + 0.02, y, zt + 0.035), 0.0125, CR)]
    for i in range(n + 1): x = a0 + L * i / n; P.append(torno(nm + "_anilla", [(0.014, -0.0016), (0.0172, -0.0016), (0.0172, 0.0016), (0.014, 0.0016), (0.014, -0.0016)], CR, c=(0, 0, 0), seg=20)); P[-1].matrix_world = Matrix.Translation((x, y, zt + 0.030)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
    return P


def vaso_de_banera(n, W, F, zt, m, b=0.055):
    """la bañera de obra: el borde vuela un centímetro por encima del faldón y el vaso queda detrás, sin asomar"""
    e = 11; return loft(n, [(0.06, 0, 0, W * 0.78, F * 0.68, 5), (zt - 0.10, 0, 0, W - 0.075, F - 0.070, 8), (zt - 0.036, 0, 0, W - 0.055, F - 0.050, e), (zt - 0.034, 0, 0, W - 0.001, F - 0.001, 40), (zt - 0.006, 0, 0, W, F, 40), (zt, 0, 0, W - 0.006, F - 0.006, 36), (zt, 0, 0, W - b, F - b, e), (zt - 0.010, 0, 0, W - b - 0.008, F - b - 0.008, e),
                            (0.24, 0, 0, W * 0.86 - b, F * 0.90 - b, 7), (0.135, 0, 0, W * 0.80 - b, F * 0.80 - b, 5), (0.12, 0, 0, W * 0.68 - b, F * 0.62 - b, 3.5)], m, seg=96)


def banera_segun(o, ex, ey, z0, z1):
    """o: estilo («exenta», «ducha» o empotrada), tapa («mampara», «cortina»), grifo (−1, 1: el lado de los pies; 0: en medio), ducha (hay barra), faldon (color) o faldon_img, cortina_color"""
    e = o.get("estilo"); nm = f"obj{o['id']}"; LO = loza(); CR = _cromo(); fr = o.get("frente") or ("y0" if ex >= ey else "x0"); W, F = medidas_frente(fr, ex, ey); zt = max(0.45, min(z1, 0.62)); s = o.get("grifo", -1)
    if e == "ducha": return plato_de_ducha(o, nm, fr, W, F)
    if e == "exenta":
        W, F = max(0.70, min(W, 0.92)), max(0.34, min(F, 0.42)); zt = max(0.52, min(z1, 0.62)); q = 2.5
        P = [loft(nm + "_vaso", [(0, 0, 0, W * 0.70, F * 0.62, q), (0.05, 0, 0, W * 0.735, F * 0.66, q), (0.22, 0, 0, W * 0.835, F * 0.80, q), (zt - 0.12, 0, 0, W * 0.955, F * 0.945, q), (zt - 0.012, 0, 0, W, F, q), (zt, 0, 0, W - 0.006, F - 0.006, q), (zt, 0, 0, W - 0.022, F - 0.022, q), (zt - 0.014, 0, 0, W - 0.030, F - 0.030, q),
                                 (zt - 0.18, 0, 0, W * 0.89, F * 0.84, q), (0.20, 0, 0, W * 0.72, F * 0.62, q), (0.155, 0, 0, W * 0.62, F * 0.50, q)], LO, seg=96), torno(nm + "_desague", [(0, 0), (0.030, 0), (0.026, 0.004), (0, 0.004)], CR, c=(0, 0, 0.156), seg=28)]
        y = F + 0.04; P += [cil(nm + "_tubo", (d, y, 0), (d, y, zt + 0.16), 0.011, CR) for d in (-0.075, 0.075)] + grifo_de_banera(nm, 0, y, (0, -1), zt + 0.13, CR); return enmarcar(P, fr)
    FA = LO
    if o.get("faldon_img"): FA = mat(nm + "_faldon", img=o["faldon_img"], uv=False, tile=tuple(o.get("faldon_m", (0.6, 0.6))), rough=0.2, coat=0.4)
    elif o.get("faldon"): FA = acabado(nm + "_faldon", tuple(o["faldon"])) if es_madera(o["faldon"]) else mat(nm + "_faldon", tuple(o["faldon"]), rough=0.25, coat=0.3)
    P = [caja(nm + "_faldon", -W + 0.004, W - 0.004, -F + 0.010, -F + 0.026, 0.0, zt - 0.034, FA, bev=0.0015)] + [caja(nm + "_testero", *sorted((q * (W - 0.010), q * (W - 0.026))), -F + 0.026, F, 0.0, zt - 0.034, FA, bev=0.0015) for q in (-1, 1)] + [vaso_de_banera(nm + "_vaso", W, F, zt, LO), torno(nm + "_desague", [(0, 0), (0.032, 0), (0.028, 0.004), (0, 0.004)], CR, c=(s * W * 0.52 if s else 0, 0, 0.121), seg=28)]
    if o.get("repisa"):                                                       # (31 dic) metida en obra: la piedra sigue en las puntas hasta la pared, y sube por ella un par de palmos
        r = o["repisa"]; PI = FA if o.get("faldon_img") else mat(nm + "_piedra", tuple(r["color"]), rough=0.35, coat=0.15); xa, xb = -W - r["izq"], W + r["der"]
        if r["izq"] > 0.05: P.append(caja(nm + "_repisa", xa, -W + 0.004, -F + 0.010, F, 0.0, zt - 0.006, PI, bev=0.002))
        if r["der"] > 0.05: P.append(caja(nm + "_repisa", W - 0.004, xb, -F + 0.010, F, 0.0, zt - 0.006, PI, bev=0.002))
        if r.get("murete"):
            zm = zt + r["murete"]; P.append(caja(nm + "_murete", xa, xb, F - 0.002, F + 0.010, zt - 0.01, zm, PI, bev=0.0015))
            if r["izq"] > 0.05: P.append(caja(nm + "_murete", xa, xa + 0.012, -F + 0.010, F, zt - 0.01, zm, PI, bev=0.0015))
            if r["der"] > 0.05: P.append(caja(nm + "_murete", xb - 0.012, xb, -F + 0.010, F, zt - 0.01, zm, PI, bev=0.0015))
    if s: P += grifo_de_banera(nm, s * (W - 0.035), 0, (-s, 0), zt, CR)
    else: P += grifo_de_banera(nm, 0, F - 0.035, (0, -1), zt, CR)
    if o.get("ducha"): P += ducha_de_pared(nm, s * W if s else 0.16, 0.10 if s else F, (-s, 0) if s else (0, -1), zt + 0.065, CR, alto=max(1.85, zt + 1.35))
    if o.get("tapa") == "mampara":
        l_ = s or 1; an = min(0.85, 1.05 * W); xa, xb = sorted((l_ * W, l_ * (W - an))); P += [caja(nm + "_mampara", xa + 0.006, xb - 0.006, -F + 0.014, -F + 0.020, zt + 0.006, zt + 1.42, _cristal(), bev=0.001), caja(nm + "_perfil", *sorted((l_ * W, l_ * (W - 0.024))), -F + 0.006, -F + 0.028, zt, zt + 1.425, CR, bev=0.002)]
    elif o.get("tapa") == "cortina": P += cortina_de_ducha(nm, -W, W, -F - 0.02, zt - 0.22, 1.93, tuple(o.get("cortina_color", (236, 236, 232))), o.get("cortina_img"), lado=-s or 1, foto_m=o.get("cortina_m"))
    return enmarcar(P, fr)


def plato_de_ducha(o, nm, fr, W, F):
    """el plato, los cristales por los lados que no son pared (o["lados"]: −1, 1), la puerta con su tirador y la ducha en la pared del fondo"""
    LO = loza(); CR = _cromo(); V = _cristal(); W, F = max(0.36, min(W, 0.95)), max(0.34, min(F, 0.55)); zp = 0.075; zt = 1.98; lados = [q for q in o.get("lados", []) if q in (-1, 1)]
    P = [cuenco(nm + "_plato", W, F, 0, zp, LO, borde=0.045, e=14, fondo=0.030), torno(nm + "_desague", [(0, 0), (0.045, 0), (0.040, 0.005), (0, 0.005)], CR, c=(0, 0, 0.034), seg=32)]; po = 0.62 * W if W > 0.5 else W - 0.03; xp = W - 2 * po if W > 0.5 else -W + 0.022      # la puerta, a un lado; lo demás, fijo
    if xp > -W + 0.10: P.append(caja(nm + "_fijo", -W + 0.022, xp - 0.004, -F + 0.016, -F + 0.022, zp + 0.012, zt - 0.03, V, bev=0.001)); P.append(caja(nm + "_montante", xp - 0.014, xp + 0.006, -F + 0.008, -F + 0.030, zp, zt, CR, bev=0.002))
    P.append(caja(nm + "_puerta", max(xp + 0.008, -W + 0.022), W - 0.022, -F + 0.012, -F + 0.018, zp + 0.014, zt - 0.034, V, bev=0.001)); xt = max(xp, -W) + 0.055; P += [cil(nm + "_tirador", (xt, -F - 0.022, 0.92), (xt, -F - 0.022, 1.24), 0.0085, CR)] + [cil(nm + "_tirador", (xt, -F - 0.022, z), (xt, -F + 0.014, z), 0.006, CR) for z in (0.94, 1.22)]
    for x in (-W, W - 0.022): P.append(caja(nm + "_poste", x, x + 0.022, -F + 0.004, -F + 0.030, zp, zt, CR, bev=0.002))
    P += [caja(nm + "_guia", -W + 0.0225, W - 0.0225, -F + 0.004, -F + 0.030, zt - 0.03, zt, CR, bev=0.002), caja(nm + "_umbral", -W + 0.0225, W - 0.0225, -F + 0.004, -F + 0.030, zp - 0.002, zp + 0.012, CR, bev=0.002)]
    for l_ in lados:
        xa, xb = sorted((l_ * W, l_ * (W - 0.022))); x = l_ * (W - 0.011); P += [caja(nm + "_lateral", x - 0.003, x + 0.003, -F + 0.030, F - 0.018, zp + 0.012, zt - 0.03, V, bev=0.001), caja(nm + "_perfil", xa, xb, F - 0.022, F, zp, zt, CR, bev=0.002), caja(nm + "_guia", xa, xb, -F + 0.031, F - 0.023, zt - 0.03, zt, CR, bev=0.002), caja(nm + "_umbral", xa, xb, -F + 0.031, F - 0.023, zp - 0.002, zp + 0.012, CR, bev=0.002)]
    zm = 1.12; P += [cil(nm + "_termostato", (-0.13, F - 0.045, zm), (0.13, F - 0.045, zm), 0.021, CR, seg=24)] + [cil(nm + "_toma", (d, F, zm), (d, F - 0.045, zm), 0.014, CR) for d in (-0.075, 0.075)] + ducha_de_pared(nm, 0.0, F, (0, -1), zm, CR, alto=2.05); return enmarcar(P, fr)
