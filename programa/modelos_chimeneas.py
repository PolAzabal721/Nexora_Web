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
    if q.get("jambas") and q.get("textura"):                                  # (30 dic) las de piedra vieja: sus jambas, con su foto, salen un dedo del muro
        j0, j1, jz = q["jambas"]; zj = max(zt + 0.02, v["z0"] + 0.01) if v else zt + 0.12; PI = mat(n + "_jamba", img=q["textura"], uv=True, rough=0.9, bump=0.4); f0, f1, fz = q["foto_de"]; uu = lambda x: (x - f0) / (f1 - f0)
        for a, b, c, d in ((j0, u0, 0.0, zj), (u1, j1, 0.0, zj), (u0, u1, zt, zj)):
            if b - a < 0.05 or d - c < 0.03: continue
            y = -0.035; vs = [(a, y, c), (b, y, c), (b, y, d), (a, y, d), (a, 0, c), (b, 0, c), (b, 0, d), (a, 0, d)]; fs = [(0, 1, 2, 3), (4, 0, 3, 7), (1, 5, 6, 2), (3, 2, 6, 7), (4, 5, 1, 0)]; P.append(malla(n + "_jambas", vs, fs, [PI], uvs=[(uu(vs[k][0]), vs[k][2] / fz) for f_ in fs for k in f_]))
    if v: P.append(caja(n + "_viga", v["u0"], v["u1"], -v.get("sale", 0.115), 0.0, v["z0"], v["z1"], acabado(n + "_viga", v["color"], madera=True) if es_madera(v["color"]) else acabado(n + "_viga", v["color"]), bev=0.007))
    if q.get("estufa"):
        e = q["estufa"]; y = f - 0.06 - (min(0.25, e["an"] / 2) if e.get("forma") == "redonda" else 0.17); S = estufa(n + "_estufa", e, zt, f); bpy.context.view_layer.update(); M = Matrix.Translation((e["u"], min(y, f - 0.2), al))
        for p in S: p.matrix_world = M @ p.matrix_world
        P += S
    return P


# (25 dic) LA CHIMENEA CON MUEBLE: jambas con su zócalo y su recuadro (o sus ménsulas), dintel, molduras y repisa; el hogar, algo metido, con su foto. Antes era la foto entera pegada en un cajón
def _perfil_x(n, x0, x1, P, m, bev=0.0):
    """un perfil (y, z) alargado de x0 a x1"""
    k = len(P); ob = malla(n, [(x0, y, z) for y, z in P] + [(x1, y, z) for y, z in P], [tuple(range(k))[::-1], tuple(range(k, 2 * k))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)], [m], suave=False); bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()
    if bev: b = ob.modifiers.new("b", "BEVEL"); b.width = bev; b.segments = 2; b.limit_method = "ANGLE"
    return ob


def _mensula(n, x0, x1, f, z0, z1, sale, m):
    """una voluta debajo de la repisa: sale arriba y se recoge abajo, con su rollo"""
    H = z1 - z0; P = [(-f + 0.001, z1), (-f - sale, z1)] + [(-f - sale * (0.90 - 0.10 * math.sin(math.pi * t) - 0.62 * t ** 1.4 + 0.16 * math.sin(math.pi * min(1.0, t * 1.3)) ** 2), z1 - H * (0.06 + 0.80 * t)) for t in [i / 14 for i in range(15)]] + [(-f - sale * 0.20, z0 + 0.05 * H), (-f + 0.001, z0)]; P = [(min(-f + 0.001, y), z) for y, z in P]
    r = min(0.030, 0.42 * sale); e = [_perfil_x(n, x0, x1, P, m, 0.003), cil(n + "_rollo", (x0 - 0.003, -f - sale + r * 0.9, z1 - 0.012 - r), (x1 + 0.003, -f - sale + r * 0.9, z1 - 0.012 - r), r, m, seg=32), cil(n + "_rollo", (x0 - 0.002, -f - 0.30 * sale, z0 + 0.16 * H), (x1 + 0.002, -f - 0.30 * sale, z0 + 0.16 * H), r * 0.62, m, seg=28)]
    return e + [caja(n + "_nervio", x0 + (x1 - x0) * k - 0.004, x0 + (x1 - x0) * k + 0.004, -f - 0.62 * sale, -f, z0 + 0.22 * H, z1 - 0.03, m, bev=0.002) for k in (0.33, 0.67)]


def material_de_chimenea(n, M, color):
    q = M["que"]
    if q == "madera": return acabado(n, color, madera=True)
    if q == "ladrillo" and M.get("ladrillo_img"): return mat(n + "_ladrillo", img=M["ladrillo_img"]["img"], tile=(M["ladrillo_img"]["ancho"], M["ladrillo_img"]["alto"]), rough=0.92, bump=0.55)
    if q == "hierro": return mat(n + "_hierro", tuple(color), rough=0.40, coat=0.18, bump=0.10)
    if q in ("piedra", "marmol"): return mat(n + "_" + q, tuple(color), rough=0.32 if q == "marmol" else 0.8, coat=0.3 if q == "marmol" else 0.0, bump=0.01 if q == "marmol" else 0.12)
    return acabado(n, color) if not es_madera(color) else mat(n + "_pintura", tuple(color), rough=0.42)


def chimenea_mueble(n, q, m_foto):
    M = q["mueble"]; U0, U1, ZT, u0, u1, zi = (M[k] for k in ("u0", "u1", "z1", "h0", "h1", "hz")); f, s = M["vuelo"], M["saca"]; CU = material_de_chimenea(n + "_mueble", M, M["color"]); RE = CU if M["color_repisa"] == M["color"] else acabado(n + "_repisa", M["color_repisa"], madera=es_madera(M["color_repisa"])); er = M["repisa"]; zs = ZT - er; NE = mat("hogar_chimenea", (22, 21, 21), rough=0.35, coat=0.3); obra = M["que"] in ("ladrillo", "piedra"); P = []
    lo = q.get("losa"); al = lo["alto"] if lo else 0.0
    P += losa_de(n, lo, U0 - 0.03, U1 + 0.03, f)
    gr = min(0.014, 0.3 * f) if not obra else 0.0; cu = -f + gr; ho = -f + gr + min(0.03, 0.35 * f)      # el recuadro de las jambas va en relieve delante del cuerpo; el hogar, algo metido
    for lado, (a, b) in enumerate(((U0, u0), (u1, U1))):
        an = b - a
        if an < 0.012: continue
        P.append(caja(n + "_jamba", a, b, cu, 0.0, al, zi, CU, bev=0.002))
        if obra: continue
        zc = min(0.16, 0.16 * zi) + al; P.append(caja(n + "_zocalo", a - (0.006 if lado == 0 else 0.0), b + (0.006 if lado else 0.0), -f - 0.010, cu, al, zc, CU, bev=0.004))
        if an > 0.085: P += marco_con_huecos(n + "_recuadro", a, b, zc, zi, -f, cu, [(a + 0.26 * an, b - 0.26 * an, zc + 0.045, zi - 0.045)], CU) + [caja(n + "_panel", a + 0.26 * an + 0.012, b - 0.26 * an - 0.012, cu - 0.55 * gr, cu + 0.001, zc + 0.060, zi - 0.060, CU, bev=0.003)]
        else: P.append(caja(n + "_frente", a, b, -f, cu, zc, zi, CU, bev=0.003))
    P.append(caja(n + "_dintel", U0, U1, cu, 0.0, zi, zs, CU, bev=0.002)); m1 = min(0.030, 0.25 * (zs - zi))
    if not obra:
        P.append(caja(n + "_friso", U0, U1, -f, cu, zi, zs, CU, bev=0.003)); dm = max(0.012, 0.45 * (s - f))
        if zs - zi > 0.13:                                                    # un filete alrededor del hogar y, si no hay ménsulas, una moldura debajo de la repisa
            P.append(caja(n + "_filete", u0 - 0.012, u1 + 0.012, -f - 0.007, -f, zi + 0.004, zi + 0.022, CU, bev=0.003))
        P += [caja(n + "_moldura", U0 - 0.35 * dm, U1 + 0.35 * dm, -f - 0.45 * dm, 0.0, zs - 1.9 * m1, zs - m1, CU, bev=0.004), caja(n + "_moldura", U0 - 0.7 * dm, U1 + 0.7 * dm, -f - dm, 0.0, zs - m1, zs, CU, bev=0.006)]
        if M.get("mensula"):
            for a, b in ((U0, u0), (u1, U1)):
                c, w_ = (a + b) / 2, float(np.clip(0.58 * (b - a), 0.05, 0.12)); P += _mensula(n + "_mensula", c - w_ / 2, c + w_ / 2, f, max(zi - 0.10, zs - 0.30), zs - m1, max(0.045, 0.82 * (s - f)), CU)
    v = 0.035 if obra else 0.028 + 0.5 * (s - f); P.append(caja(n + "_repisa", U0 - v, U1 + v, -s, 0.0, zs, ZT, RE, bev=min(0.010, 0.3 * er)))
    P.append(malla(n + "_foto", [(u0, ho, al), (u1, ho, al), (u1, ho, zi), (u0, ho, zi)], [(0, 1, 2, 3)], [m_foto], uvs=[(0, min(0.2, al / zi)), (1, min(0.2, al / zi)), (1, 1), (0, 1)])); return P


# (26 dic) LA DE HIERRO COLADO, con la boca en arco: la de cualquier casa victoriana. Se dibujaba como un mueble de madera marrón con un recuadro negro
def boca_en_arco(M):
    """dónde está el arco dentro del frente → (centro, medio ancho, medio alto de la parte curva, a qué altura empieza la curva)"""
    xc = (M["h0"] + M["h1"]) / 2; R = min((M["h1"] - M["h0"]) / 2, (M["u1"] - M["u0"]) / 2 - 0.155); zi = min(M["hz"], M["z1"] - 0.17); rz = min(R, max(0.10, zi - 0.34)); return xc, R, rz, zi - rz


def de_hierro_en_arco(q): return bool(not q.get("hueco") and (q.get("mueble") or {}).get("que") == "hierro" and q["mueble"].get("arco") and q["mueble"].get("foto") and q["mueble"]["h1"] - q["mueble"]["h0"] > 0.3 and q["mueble"]["hz"] > 0.45)


def hueco_del_arco(q):
    """el trozo de pared que se abre detrás: la lumbre se mete en el muro"""
    xc, R, rz, zc = boca_en_arco(q["mueble"]); return (xc - R + 0.006, xc + R - 0.006, 0.0, zc + rz - 0.006)


def _arco(xc, R, rz, zc, z0, y, k=1.0, menos=0.0, n=28):
    """el borde de la boca: sube recto, da la vuelta y baja; encogido k veces y «menos» metros"""
    a, b = R * k - menos, rz * k - menos; return [(xc - a, y, z0), (xc - a, y, z0 + 0.5 * (zc - z0))] + [(xc - a * math.cos(math.pi * i / n), y, zc + b * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(xc + a, y, z0 + 0.5 * (zc - z0)), (xc + a, y, z0)]


def chimenea_hierro(n, q, m_foto):
    M = q["mueble"]; U0, U1, ZT = M["u0"], M["u1"], M["z1"]; f = float(min(0.20, max(0.085, M["vuelo"]))); s = max(M["saca"], f + 0.075); lo = q.get("losa"); al = lo["alto"] if lo else 0.0; HI = mat(n + "_hierro", tuple(M["color"]), rough=0.40, coat=0.18, bump=0.10); NE = mat("hogar_chimenea", (22, 21, 21), rough=0.35, coat=0.3); P = losa_de(n, lo, U0 - 0.05, U1 + 0.05, f)
    vu = 0.065 if U1 - U0 > 0.95 else 0.045; b0, b1 = U0 + vu, U1 - vu; er = min(0.030, M["repisa"]); zs = ZT - er; wp = 0.085; xc, R, rz, zc = boca_en_arco(M); yp = -f + 0.014; zb = al + 0.115; zf = min(zs - 0.075, zc + rz + 0.045)
    P += [caja(n + "_repisa", U0, U1, -s, 0.0, zs, ZT, HI, bev=0.007), _perfil_x(n + "_cornisa", b0 - 0.030, b1 + 0.030, [(0.0, zs), (-s + 0.018, zs), (-s + 0.022, zs - 0.008), (-f - 0.040, zs - 0.018), (-f - 0.022, zs - 0.034), (-f - 0.016, zs - 0.046), (0.0, zs - 0.046)], HI, 0.002), caja(n + "_friso", b0, b1, -f, 0.0, zf, zs - 0.045, HI, bev=0.003), caja(n + "_filete", b0 - 0.006, b1 + 0.006, -f - 0.010, 0.0, zf - 0.006, zf + 0.012, HI, bev=0.004)]
    for a, b in ((b0, b0 + wp), (b1 - wp, b1)):
        P += [caja(n + "_pilastra", a, b, -f, 0.0, zb - 0.002, zf, HI, bev=0.004), caja(n + "_basa", a - 0.010, b + 0.010, -f - 0.014, 0.0, al, zb, HI, bev=0.006), caja(n + "_basa", a - 0.005, b + 0.005, -f - 0.008, 0.0, zb - 0.001, zb + 0.018, HI, bev=0.006), caja(n + "_capitel", a - 0.006, b + 0.006, -f - 0.010, 0.0, zf - 0.060, zf - 0.044, HI, bev=0.004), caja(n + "_capitel", a - 0.010, b + 0.010, -f - 0.016, 0.0, zf - 0.024, zf, HI, bev=0.004)]
        P += [caja(n + "_estria", a + wp * k - 0.0055, a + wp * k + 0.0055, -f - 0.005, -f + 0.001, zb + 0.050, zf - 0.090, HI, bev=0.0025) for k in (0.26, 0.5, 0.74)]
    x0, x1, z1 = b0 + wp - 0.002, b1 - wp + 0.002, zf + 0.002; A = _arco(xc, R, rz, zc, al, yp); F = []                              # el frente de una pieza, con su boca
    for x, y, z in A:
        if z <= zc + 1e-6: F.append((x0 if x < xc else x1, y, z)); continue
        dx, dz = (x - xc) / R, (z - zc) / rz; k = min((x1 - xc) / max(1e-6, abs(dx)) if dx else 9e9, (z1 - zc) / max(1e-6, dz)); k = min(k, ((xc - x0) / abs(dx)) if dx < 0 else 9e9); F.append((xc + dx * k, y, zc + dz * k))
    m = len(A); P.append(malla(n + "_frente", A + F + [(x0, yp, z1), (x1, yp, z1)], [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)] + _esquinas(F, m, x0, x1, z1), [HI]))
    P += [_tubo(n + "_cordon", _arco(xc, R, rz, zc, al, yp - 0.004, menos=-0.006), 0.011, HI, cerrado=False, seg=12), _tubo(n + "_cordon", _arco(xc, R, rz, zc, al, yp + 0.002, menos=0.018), 0.007, HI, cerrado=False, seg=10)]
    k1, y1 = 0.74, yp + 0.13; B, C = _arco(xc, R, rz, zc, al, yp + 0.002), _arco(xc, R, rz, zc, al, y1, k=k1); P.append(malla(n + "_abocinado", B + C, [(i, m + i, m + i + 1, i + 1) for i in range(m - 1)], [HI], suave=True)); P.append(_tubo(n + "_cordon", C, 0.008, HI, cerrado=False, seg=10)); a, b = R * k1, rz * k1
    D = [(x, y1 + 0.02, z) for x, _, z in C]; u = lambda x: min(1.0, max(0.0, (x - M["h0"]) / (M["h1"] - M["h0"]))); v = lambda z: min(1.0, max(0.0, z / M["hz"])); P.append(malla(n + "_fondo", D, [tuple(range(m))], [m_foto], uvs=[(u(x), v(z)) for x, _, z in D]))
    P.append(caja(n + "_suelo", xc - R + 0.002, xc + R - 0.002, yp + 0.001, y1 + 0.024, max(0.0, al - 0.02), max(0.004, al), NE))
    zg = al + 0.055; P.append(caja(n + "_cenicero", xc - a + 0.004, xc + a - 0.004, yp + 0.045, y1 + 0.018, al, zg, HI, bev=0.004))      # la lumbre: su cajón de la ceniza y las barras, que salen hacia fuera
    for i in range(4):
        z = zg + 0.030 + 0.042 * i; ab = 0.058 - 0.004 * abs(i - 1); P.append(_tubo(n + "_barra", [(xc - (a + 0.012) * math.cos(math.pi * j / 18), yp + 0.055 - (ab + 0.028) * math.sin(math.pi * j / 18), z) for j in range(19)], 0.0065, NE, cerrado=False, seg=10))
    P += [cil(n + "_montante", (xc + d * a, yp + 0.055 - 0.086 * math.sqrt(max(0.0, 1 - (d * a / (a + 0.012)) ** 2)) + 0.004, zg + 0.012), (xc + d * a, yp + 0.055 - 0.086 * math.sqrt(max(0.0, 1 - (d * a / (a + 0.012)) ** 2)) + 0.004, zg + 0.172), 0.0055, NE, seg=10) for d in (-0.5, 0.0, 0.5)]; return P


def _esquinas(F, m, x0, x1, z1):
    """los dos triángulos de arriba del frente, donde los rayos cambian de lado a techo"""
    k = 2 * m; i = next((j for j in range(len(F) - 1) if abs(F[j][0] - x0) < 1e-6 and abs(F[j + 1][2] - z1) < 1e-6 and abs(F[j + 1][0] - x0) > 1e-6), None); d = next((j for j in range(len(F) - 1) if abs(F[j][2] - z1) < 1e-6 and abs(F[j + 1][0] - x1) < 1e-6 and abs(F[j][0] - x1) > 1e-6), None)
    return ([(m + i, m + i + 1, k)] if i is not None else []) + ([(m + d, m + d + 1, k + 1)] if d is not None else [])


def losa_de(n, lo, u0, u1, f):
    """la losa de delante del fuego: de una pieza o de azulejos con su junta"""
    if not lo: return []
    al, F = lo["alto"], max(f + 0.12, lo["fondo"]); b = lo.get("baldosas")
    if not b: return [caja(n + "_losa", u0, u1, -F, 0.0, 0.0, al, mat(n + "_losa_m", tuple(lo["color"]), rough=0.35, coat=0.25), bev=0.004)]
    c = lo["color"]; j = 0.0022; nx, ny = max(2, round((u1 - u0 - 0.03) / b)), max(1, round((F - 0.03) / b)); dx, dy = (u1 - u0 - 0.03) / nx, (F - 0.03) / ny; r = random.Random(3); MA = [mat(f"{n}_azulejo{i}", tuple(min(255, max(0, v * k)) for v in c), rough=0.22, coat=0.4) for i, k in enumerate((0.90, 1.0, 1.10))]; JU = mat(n + "_junta", tuple(lo.get("junta") or [min(235, 0.55 * v + 85) for v in c]), rough=0.9)
    return [caja(n + "_losa", u0, u1, -F, 0.0, 0.0, al - 0.0012, JU, bev=0.003)] + [caja(n + "_azulejo", u0 + 0.015 + i * dx + j, u0 + 0.015 + (i + 1) * dx - j, -F + 0.015 + k * dy + j, -F + 0.015 + (k + 1) * dy - j, max(0.0, al - 0.010), al, r.choice(MA), bev=0.0012) for i in range(nx) for k in range(ny)]
