# (24 dic) La chimenea de obra: el hueco en el muro con su ladrillo, la viga encima, la losa y la estufa de hierro. Marco: x a lo largo de la pared, −y hacia la habitación, z hacia arriba (como en en_pared).
def _arco_malla(n, r0, r1, a0, a1, z0, z1, m, seg=40):
    """un trozo de tubo grueso (de r0 a r1), entre dos ángulos y dos alturas"""
    vs, fs = [], []
    for i in range(seg + 1):
        a = a0 + (a1 - a0) * i / seg; c, s = math.cos(a), math.sin(a); vs += [(r0 * c, r0 * s, z0), (r1 * c, r1 * s, z0), (r1 * c, r1 * s, z1), (r0 * c, r0 * s, z1)]
    for i in range(seg):
        k = 4 * i
        for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)): fs.append((k + a, k + b, k + 4 + b, k + 4 + a))
    fs += [(0, 3, 2, 1), (4 * seg, 4 * seg + 1, 4 * seg + 2, 4 * seg + 3)]; return malla(n, vs, fs, [m], suave=False)


def estufa(n, e, zt, f):
    """estufa de leña de hierro negro, redonda o de caja, con su cristal, su tirador y el tubo"""
    HI = mat("hierro_estufa", (34, 35, 38), rough=0.55, coat=0.05); H2 = mat("hierro_estufa2", (24, 25, 27), rough=0.5); CR = mat("cristal_estufa", (30, 19, 12), rough=0.05, coat=1.0); AC = mat("acero_pulido", (206, 206, 208), metal=1.0, rough=0.16); w, h = e["an"] / 2, e["al"]; P = []
    if e.get("forma") == "redonda":
        r = min(w, 0.25); P += [torno(n + "_zocalo", [(0, 0), (0.97 * r, 0), (0.97 * r, 0.018), (0, 0.018)], H2, seg=72), torno(n + "_cuerpo", [(0, 0.018), (0.985 * r, 0.018), (0.985 * r, 0.245 * h), (0.965 * r, 0.25 * h), (0.985 * r, 0.255 * h), (0.985 * r, 0.90 * h), (0, 0.90 * h)], HI, seg=72), torno(n + "_tapa", [(0, 0.905 * h), (1.0 * r, 0.905 * h), (1.02 * r, 0.915 * h), (1.02 * r, 0.94 * h), (0.99 * r, 0.952 * h), (0, 0.955 * h)], HI, seg=72)]
        a0, a1 = math.radians(-90 - 52), math.radians(-90 + 52); P += [_arco_malla(n + "_puerta", 0.97 * r, 1.012 * r, a0, a1, 0.275 * h, 0.885 * h, HI), _arco_malla(n + "_cristal", 0.98 * r, 1.016 * r, math.radians(-90 - 34), math.radians(-90 + 34), 0.40 * h, 0.80 * h, CR)]
        q = math.radians(-90 + 45); P += [cil(n + "_tirador", (1.10 * r * math.cos(q), 1.10 * r * math.sin(q), 0.46 * h), (1.10 * r * math.cos(q), 1.10 * r * math.sin(q), 0.68 * h), 0.0065, AC, seg=16)] + [cil(n + "_anclaje", (1.0 * r * math.cos(q), 1.0 * r * math.sin(q), z * h), (1.10 * r * math.cos(q), 1.10 * r * math.sin(q), z * h), 0.004, AC, seg=10) for z in (0.49, 0.65)]
    else:
        d = min(0.19, 0.42 * f + 0.03); lg = 0.075 if h > 0.5 else 0.05; P += [cil(n + "_pata", (sx * (w - 0.05), sy * (d - 0.045), 0), (sx * (w - 0.045), sy * (d - 0.04), lg), 0.014, HI, r1=0.022, seg=20) for sx in (-1, 1) for sy in (-1, 1)]
        P += [caja(n + "_cuerpo", -w + 0.012, w - 0.012, -d + 0.012, d, lg, 0.94 * h, HI, bev=0.006), caja(n + "_tapa", -w, w, -d - 0.004, d + 0.004, 0.94 * h, 0.97 * h, HI, bev=0.006), caja(n + "_bandeja", -w + 0.02, w - 0.02, -d - 0.035, -d + 0.014, lg + 0.004, lg + 0.018, HI, bev=0.004)]
        zp0, zp1 = lg + 0.055, 0.90 * h; P += [caja(n + "_puerta", -w + 0.045, w - 0.045, -d - 0.006, -d + 0.014, zp0, zp1, H2, bev=0.005), caja(n + "_cristal", -w + 0.085, w - 0.085, -d - 0.0085, -d - 0.004, zp0 + 0.055, zp1 - 0.045, CR, bev=0.002), cil(n + "_tirador", (w - 0.060, -d - 0.004, (zp0 + zp1) / 2), (w - 0.060, -d - 0.045, (zp0 + zp1) / 2), 0.006, AC, seg=14), cil(n + "_pomo", (w - 0.060, -d - 0.045, (zp0 + zp1) / 2 - 0.035), (w - 0.060, -d - 0.045, (zp0 + zp1) / 2 + 0.035), 0.0085, AC, seg=16)]
        P += [caja(n + "_aire", x - 0.012, x + 0.012, -d - 0.0085, -d - 0.004, zp0 + 0.018, zp0 + 0.024, mat("hueco_negro", (6, 6, 7), rough=0.9)) for x in np.linspace(-w + 0.11, w - 0.11, 5)]
    P.append(cil(n + "_tubo", (0, 0.03, 0.95 * h), (0, 0.03, zt + 0.25), 0.062, HI, seg=40)); P.append(cil(n + "_collar", (0, 0.03, 0.95 * h), (0, 0.03, 0.95 * h + 0.035), 0.072, H2, seg=40)); return P


def chimenea_obra(n, q, m_pared):
    u0, u1, zt, f = q["u0"], q["u1"], q["z1"], q.get("fondo", 0.38); x = 0.03
    if q.get("ladrillo_img"): D = mat(n + "_ladrillo", img=q["ladrillo_img"]["img"], tile=(q["ladrillo_img"]["ancho"], q["ladrillo_img"]["alto"]), rough=0.92, bump=0.55)
    else: D = mat(n + "_dentro", tuple(q.get("color_dentro") or (120, 110, 100)), rough=0.9)
    NE = mat("hogar_chimenea", (22, 21, 21), rough=0.35, coat=0.3); lo = q.get("losa"); al = lo["alto"] if lo else 0.02; LO = mat(n + "_losa_m", tuple(lo["color"]), rough=0.42, coat=0.15) if lo else NE
    P = [caja(n + "_trasera", u0 - x, u1 + x, f, f + 0.03, 0, zt + 0.3, D), caja(n + "_lado", u0 - 0.03, u0 + 0.0005, 0.0003, f + 0.01, 0, zt + 0.3, D), caja(n + "_lado", u1 - 0.0005, u1 + 0.03, 0.0003, f + 0.01, 0, zt + 0.3, D), caja(n + "_dintel", u0 - x, u1 + x, 0.0003, 0.10, zt - 0.0005, zt + 0.03, m_pared), caja(n + "_techo", u0 - x, u1 + x, 0.10, f + 0.03, zt + 0.28, zt + 0.30, NE),
         caja(n + "_suelo", u0 - x, u1 + x, -0.002, f + 0.01, 0.0, al, LO)]
    if lo: P.append(caja(n + "_losa", u0 - 0.10, u1 + 0.10, -max(0.22, lo["fondo"]), 0.0, 0.0, al, LO, bev=0.004))
    v = q.get("viga")
    if v: P.append(caja(n + "_viga", v["u0"], v["u1"], -0.115, 0.0, v["z0"], v["z1"], acabado(n + "_viga", v["color"], madera=True) if es_madera(v["color"]) else acabado(n + "_viga", v["color"]), bev=0.007))
    if q.get("estufa"):
        e = q["estufa"]; y = f - 0.06 - (min(0.25, e["an"] / 2) if e.get("forma") == "redonda" else 0.17); S = estufa(n + "_estufa", e, zt, f); bpy.context.view_layer.update(); M = Matrix.Translation((e["u"], min(y, f - 0.2), al))
        for p in S: p.matrix_world = M @ p.matrix_world
        P += S
    return P
