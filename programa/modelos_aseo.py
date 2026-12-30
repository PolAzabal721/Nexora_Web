# (25 dic) Inodoros y lavabos con su forma. En las 128 casas, uno de cada cinco inodoros tiene la tapa levantada y se dibujaban todos cerrados y redondos; y de cada diez lavabos sobre mueble, ocho son una pieza de loza que tapa el mueble
# entero (de frente recto o con barriga): se dibujaba un cuenco posado en una encimera de madera. Qué es cada uno lo dice banos.py. Lo de delante, hacia −y; la pared, en +F.
def _anillo(z, a, yf, yb, ef=2.2, eb=3.0, n=72, x0=0.0):
    """un contorno cerrado a la altura z: a = medio ancho, de yf (delante) a yb (detrás); ef y eb, lo cuadrado que es cada lado (2 = redondo, 8 = casi recto)"""
    cy = (yf + yb) / 2; r = (yb - yf) / 2; P = []
    for k in range(n):
        t = 2 * math.pi * k / n; c, s = math.cos(t), math.sin(t); e = eb if s > 0 else ef; P.append((x0 + a * math.copysign(abs(c) ** (2 / e), c), cy + r * math.copysign(abs(s) ** (2 / e), s), z))
    return P


def _de_anillos(nm, R, m, abajo=True, arriba=False):
    """la piel que pasa por esos contornos, uno detrás de otro"""
    n = len(R[0]); vs = [p for r in R for p in r]; fs = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(R) - 1) for i in range(n)]; k = (len(R) - 1) * n
    if abajo: fs.append(tuple(range(n))[::-1])
    if arriba: fs.append(tuple(k + i for i in range(n)))
    o = malla(nm, vs, fs, [m]); [setattr(p, "use_smooth", len(p.vertices) == 4) for p in o.data.polygons]; return o


def _aro_wc(nm, w, yf, yb, ef, eb, z0, z1, m, hueco=None):
    """el asiento (con hueco) o la tapa (sin él): cantos matados y la cara de arriba apenas abombada"""
    e = 0.005; f = lambda z, d: _anillo(z, w - d, yf + d, yb - d, ef, eb); R = [f(z0, e), f(z0 + e, 0.0), f(z1 - e, 0.0), f(z1 - 0.0015, 0.4 * e), f(z1, 1.6 * e)]
    if not hueco: return _de_anillos(nm, R + [f(z1 + 0.003, 0.05), f(z1 + 0.0045, 0.12)], m, True, True)
    a, y0, y1 = hueco; g_ = lambda z, d: _anillo(z, a + d, y0 - d, y1 + d, 2.2, 2.6); R += [g_(z1, 1.6 * e), g_(z1 - 0.0015, 0.4 * e), g_(z1 - e, 0.0), g_(z0 + e, 0.0), g_(z0, e), f(z0, e)]; return _de_anillos(nm, R, m, False, False)


def inodoro_de(o, ex, ey, z0, z1):
    """con cisterna o sin ella (metida en la pared), la tapa como esté y de forma redonda o cuadrada"""
    nm = f"obj{o['id']}"; fr = o.get("frente", "y0"); W, F = medidas_frente(fr, ex, ey); LO = loza(); CR = mat("cromo", (220, 220, 222), metal=1.0, rough=0.15); oc = o.get("estilo") == "oculta"; cu = o.get("forma_wc") == "cuadrada"; ab = o.get("tapa_wc") == "abierta"
    F = max(0.255, min(F, 0.29)) if oc else max(0.31, min(F, 0.36)); w = 0.180; ha = 0.405; yt = F - (0.045 if oc else 0.175); ef, eb = (4.6, 9.0) if cu else (2.15, 4.2); q = lambda z, a, df, db, e1=ef, e2=eb: _anillo(z, a, -F + df, yt - db, e1, e2); P = []; zb = 0.10 if oc and o.get("colgado", True) else 0.0
    if zb: R = [q(zb, w * 0.62, 0.11, -0.03), q(zb + 0.035, w * 0.78, 0.075, -0.04), q(0.24, w * 0.93, 0.03, -0.044), q(0.33, w * 0.985, 0.008, -0.044)]      # colgado: el casco sale de la pared
    else: R = [q(0.0, 0.108, 0.135, -0.05, 2.8, 5), q(0.02, 0.112, 0.130, -0.05, 2.8, 5), q(0.09, 0.104, 0.140, -0.05, 2.7, 5), q(0.17, 0.112, 0.125, -0.04, 2.5, 5), q(0.25, 0.140, 0.075, -0.02), q(0.32, w * 0.94, 0.024, 0.0), q(0.36, w * 0.985, 0.007, 0.004)]
    R += [q(ha - 0.012, w - 0.001, 0.004, 0.006), q(ha - 0.004, w - 0.003, 0.006, 0.008), q(ha, w - 0.009, 0.012, 0.014)]
    if ab: R += [q(ha, w - 0.036, 0.040, 0.060, 2.3, 3), q(ha - 0.012, w - 0.042, 0.046, 0.066, 2.3, 3), q(ha - 0.055, w - 0.054, 0.062, 0.085, 2.2, 2.8), q(ha - 0.115, w - 0.078, 0.095, 0.115, 2.2, 2.5), q(ha - 0.165, w - 0.108, 0.140, 0.150, 2.1, 2.2), q(ha - 0.195, w - 0.128, 0.170, 0.175, 2, 2)]
    P.append(_de_anillos(nm + "_taza", R, LO, True, not ab or True)); hu = (0.114, -F + 0.075, yt - 0.095); P.append(_aro_wc(nm + "_asiento", w + 0.004, -F - 0.004, yt - 0.010, ef, eb, ha + 0.002, ha + 0.021, LO, hu))
    ta = _aro_wc(nm + "_tapa", w + 0.005, -F - 0.006, yt - 0.008, ef, eb, ha + 0.023, ha + 0.038, LO); P.append(ta)
    if ab:
        P.append(_de_anillos(nm + "_agua", [q(ha - 0.150, w - 0.100, 0.130, 0.143, 2.1, 2.2)], mat("agua_wc", (206, 219, 222), rough=0.03, coat=0.5), False, True)); yh, zh = yt - 0.016, ha + 0.028; ta.matrix_world = Matrix.Translation((0, yh, zh)) @ Matrix.Rotation(-math.radians(97 if oc else 90.4), 4, "X") @ Matrix.Translation((0, -yh, -zh))
    P += [cil(nm + "_bisagra", (s * 0.076 - 0.022, yt - 0.016, ha + 0.026), (s * 0.076 + 0.022, yt - 0.016, ha + 0.026), 0.0085, LO if not cu else CR, seg=20) for s in (-1, 1)]
    if oc:
        zp = max(0.98, min(1.12, z1 + 0.10)); return enmarcar(P + [caja(nm + "_placa", -0.122, 0.122, F - 0.007, F + 0.002, zp - 0.08, zp + 0.08, mat("placa_wc_" + (o.get("pulsador") or ""), **({"cromo": dict(color=(214, 215, 217), metal=1.0, rough=0.10), "negro": dict(color=(28, 28, 30), rough=0.3, coat=0.3)}.get(o.get("pulsador")) or dict(color=(236, 236, 234), rough=0.25, coat=0.3))), bev=0.003), caja(nm + "_pulsa", -0.100, -0.006, F - 0.0095, F - 0.006, zp - 0.052, zp + 0.052, (CR if o.get("pulsador") == "cromo" else LO), bev=0.002), caja(nm + "_pulsa2", 0.006, 0.100, F - 0.0095, F - 0.006, zp - 0.052, zp + 0.052, (CR if o.get("pulsador") == "cromo" else LO), bev=0.002)], fr)
    ht = max(0.74, min(z1, 0.86)); e = 9 if cu else 5.5; a0 = 0.178 if cu else 0.172; c = lambda z, a, d: _anillo(z, a, yt + 0.002 + d, F - 0.003, e, 9)
    P += [_de_anillos(nm + "_cisterna", [c(ha - 0.02, a0 - 0.012, 0.008), c(ha + 0.02, a0, 0.0), c(ht - 0.045, a0 + (0.0 if cu else 0.010), -0.004), c(ht - 0.040, a0, 0.0)], LO), _de_anillos(nm + "_tapacisterna", [c(ht - 0.041, a0 + 0.010, -0.010), c(ht - 0.036, a0 + 0.015, -0.014), c(ht - 0.010, a0 + 0.015, -0.014), c(ht - 0.002, a0 + 0.010, -0.009), c(ht, a0 + 0.002, -0.001)], LO, True, True), torno(nm + "_pulsador", [(0, 0), (0.024, 0), (0.024, 0.004), (0, 0.005)], CR, c=(0, F - 0.088, ht), seg=32)]
    if not zb: P.append(_de_anillos(nm + "_union", [_anillo(0.14, 0.100, yt - 0.02, F - 0.02, 6, 9), _anillo(0.30, 0.135, yt - 0.03, F - 0.01, 6, 9), _anillo(ha - 0.012, 0.160, yt - 0.03, F - 0.006, 6, 9)], LO, True, True))
    return enmarcar(P, fr)


def seno_de_loza(nm, W, F, zt, forma, alto, LO, CR, borde=0.030, repisa=0.105, hondo=0.115):
    """la pieza de loza del lavabo: por fuera, recta o con barriga; por dentro, el seno, con su desagüe y su rebosadero. alto: lo que se le ve por delante; repisa: donde va el grifo"""
    # (30 dic) si por fuera se ve menos de lo que baja el seno, sin fondo: lo cruzaba y salía un lavabo macizo
    re = forma == "recto"; ef, eb = (16.0, 16.0) if re else (2.35, 14.0); f = lambda z, d, k=1.0: _anillo(z, (W - d) * k, -F + d, F - d * (0.0 if d > 0.02 else 1.0), ef, eb); R = [f(zt - alto, 0.016 if re else 0.075), f(zt - alto + 0.012, 0.004 if re else 0.050)] + ([] if re else [f(zt - 0.62 * alto, 0.018), f(zt - 0.30 * alto, 0.003)]) + [f(zt - 0.009, 0.0), f(zt - 0.003, 0.002), f(zt, 0.008)]
    yb = F - repisa; e1, e2 = (6.0, 6.0) if re else (2.3, 3.2); b = borde if re else borde * 0.85; g_ = lambda z, d, h=1.0: _anillo(z, W - b - d, -F + b + d * h, yb - d * 0.7, e1, e2)
    R += [g_(zt, 0.0), g_(zt - 0.006, 0.005), g_(zt - 0.35 * hondo, 0.014), g_(zt - 0.70 * hondo, 0.030 if re else 0.045), g_(zt - 0.93 * hondo, 0.060 if re else 0.080), g_(zt - hondo, min(0.11, 0.42 * (W - b)))]; P = [_de_anillos(nm + "_seno", R, LO, alto > hondo + 0.01, True)]; ym = (-F + b + yb) / 2 + 0.012
    P += [torno(nm + "_desague", [(0, 0), (0.021, 0), (0.021, 0.003), (0.015, 0.0045), (0, 0.0045)], CR, c=(0, ym, zt - hondo), seg=32), torno(nm + "_tapon", [(0, 0), (0.0135, 0), (0.012, 0.0035), (0, 0.004)], CR, c=(0, ym, zt - hondo + 0.0045), seg=32), cil(nm + "_rebosadero", (0, yb - 0.012, zt - 0.042), (0, yb - 0.0165, zt - 0.0415), 0.0105, CR, seg=24)]
    return P + grifo(nm, F - 0.055, zt - 0.001, CR, largo=min(0.135, 0.36 * F + 0.05), alto=0.125)


def lavabo_de(o, ex, ey, z0, z1):
    """de loza y de una pieza: sobre su mueble (lo tapa entero), con columna o colgado"""
    nm = f"obj{o['id']}"; fr = o.get("frente", "y0"); W, F = medidas_frente(fr, ex, ey); LO = loza(); CR = mat("cromo", (220, 220, 222), metal=1.0, rough=0.15); fo = o.get("forma_lavabo") or "redondo"; re = fo == "recto"
    if o.get("sobre"): W = max(0.20, min(W, 0.75)); F = max(0.17, min(F, 0.27)); zt = max(0.74, min(z1, 0.98)); return enmarcar(seno_de_loza(nm, W, F, zt, fo, float(o.get("alto_loza") or (0.045 if re else 0.105)), LO, CR, repisa=min(0.105, 0.42 * F), hondo=0.105), fr)
    W = max(0.20, min(W, 0.33)); F = max(0.17, min(F, 0.25)); zt = max(0.78, min(z1, 0.92)); P = seno_de_loza(nm, W, F, zt, fo, 0.150 if re else 0.165, LO, CR, repisa=min(0.10, 0.42 * F), hondo=0.115)
    if o.get("estilo") == "colgado" and not o.get("medio"): return enmarcar(P + _sifon(nm, zt - 0.02, F, CR), fr)
    zp = zt - 0.44 if o.get("medio") else 0.0; yc = F - 0.125; c = lambda z, a, d: _anillo(z, a, yc - d, yc + d * 0.95, 3.0, 4.0)
    P.append(_de_anillos(nm + "_pedestal", [c(zp, 0.052, 0.062), c(zp + 0.02, 0.074, 0.082), c(zp + 0.12, 0.088, 0.098), c(zt - 0.13, 0.105, 0.112)] if o.get("medio") else [c(0.0, 0.098, 0.105), c(0.03, 0.094, 0.100), c(0.10, 0.076, 0.084), c(0.42, 0.070, 0.078), c(zt - 0.26, 0.080, 0.088), c(zt - 0.13, 0.108, 0.114)], LO)); return enmarcar(P, fr)


def lavadora_superior(nm, W, F, z0, z1, CU):
    """la estrecha que se carga por arriba: el frente liso con su relieve redondo, la tapa y, detrás, los mandos"""
    CR = mat("tirador_metal", (186, 184, 180), metal=1.0, rough=0.28); NE = mat("cristal_negro", (12, 12, 14), rough=0.06, coat=1.0); GO = mat("goma", (52, 52, 55), rough=0.6); h = z1 - z0; zt = z1 - 0.028; yp = F - min(0.15, 0.5 * F)
    P = [caja(nm + "_cuerpo", -W, W, -F, F, z0 + 0.018, zt, CU, bev=0.010), caja(nm + "_zocalo", -W + 0.004, W - 0.004, -F - 0.0015, -F + 0.01, z0 + 0.022, z0 + 0.12, CU, bev=0.003), caja(nm + "_tapa", -W + 0.004, W - 0.004, -F + 0.002, yp - 0.003, zt + 0.003, z1, CU, bev=0.009), caja(nm + "_consola", -W + 0.002, W - 0.002, yp, F, zt + 0.002, z1 + 0.012, CU, bev=0.012)]
    for r0, r1 in ((0.135, 0.128), (0.070, 0.064)): q = torno(nm + "_relieve", [(r1 - 0.004, 0), (r1, 0.0022), (r0, 0.0022), (r0 + 0.004, 0)], CU, seg=72); q.rotation_euler = (math.pi / 2, 0, 0); q.location = (0, -F + 0.0005, z0 + 0.52 * h); P.append(q)
    P += [caja(nm + "_pantalla", -W * 0.78, -W * 0.30, yp + 0.030, yp + 0.075, z1 + 0.0115, z1 + 0.0135, NE), torno(nm + "_mando", [(0, 0), (0.026, 0), (0.023, 0.016), (0, 0.017)], CR, c=(W * 0.42, yp + 0.062, z1 + 0.011), seg=40)]
    P += [cil(nm + "_boton", (-W * 0.18 + 0.026 * i, yp + 0.052, z1 + 0.011), (-W * 0.18 + 0.026 * i, yp + 0.052, z1 + 0.0145), 0.0075, CR, seg=20) for i in range(4)]
    return P + [cil(nm + "_pata", (sx * (W - 0.05), sy * (F - 0.05), z0), (sx * (W - 0.05), sy * (F - 0.05), z0 + 0.02), 0.018, GO, seg=20) for sx in (-1, 1) for sy in (-1, 1)]
