# (24 dic) Mesas que no son una tabla con patas: el puf tapizado que hace de mesa de centro (salía como una mesa de madera) y la mesa con su mantel. Y la silla clásica de comedor.
def puf(o, ex, ey, z0, z1):
    """banqueta tapizada: cuerpo recto, tapa mullida con su vivo y tacos"""
    nm = f"obj{o['id']}"; H = max(0.30, z1); T_ = tejido(o, nm, o["color"]); g_ = min(0.12, 0.30 * H); r = 0.03
    if o.get("redonda"):
        R = (ex + ey) / 2; q = torno(nm + "_cuerpo", [(0, 0.03), (R - 0.03, 0.03), (R - 0.006, 0.05), (R, 0.10), (R, H - 0.10), (R - 0.004, H - 0.045), (R - 0.03, H - 0.012), (R * 0.6, H), (0, H + 0.004)], T_, seg=96); q.scale = (ex / R, ey / R, 1); return [q] + [cil(nm + "_taco", (math.cos(a) * R * 0.7, math.sin(a) * R * 0.7, 0), (math.cos(a) * R * 0.7, math.sin(a) * R * 0.7, 0.032), 0.022, mat("goma", (52, 52, 55), rough=0.6)) for a in (0.785, 2.356, 3.927, 5.498)]
    P = cojin_cosido(nm + "_cuerpo", -ex + 0.008, ex - 0.008, -ey + 0.008, ey - 0.008, 0.045, H - g_ - 0.003, T_, r=r, abomba=0.002, lado=0.004, arruga=0.0012, semilla=o["id"]) + cojin_cosido(nm + "_tapa", -ex, ex, -ey, ey, H - g_, H - 0.016, T_, r=r + 0.008, abomba=0.020, lado=0.008, vivo=T_, arruga=0.003, semilla=o["id"] + 1)
    MA = acabado(nm + "_tacos", o.get("color_patas") or [58, 40, 28]); return P + [caja(nm + "_taco", sx * (ex - 0.07) - 0.025, sx * (ex - 0.07) + 0.025, sy * (ey - 0.07) - 0.025, sy * (ey - 0.07) + 0.025, 0.0, 0.048, MA, bev=0.004) for sx in (-1, 1) for sy in (-1, 1)]


def reposapies(o, ex, ey, z0, z1):
    """escabel: cojín tapizado sobre un bastidor de madera con cuatro patas"""
    if o.get("macizo"): return puf(o, ex, ey, z0, z1)                         # (25 dic) tapizado hasta abajo
    nm = f"obj{o['id']}"; H = max(0.24, z1); g_ = min(0.11, 0.32 * H); T_ = tejido(o, nm, o["color"]); MA = acabado(nm + "_patas", o.get("color_patas") or (178, 134, 86), madera=True); zb = H - g_
    if o.get("redonda"):                                                      # (25 dic) redondo: el cojín torneado, más gordo, sobre un aro, y cuatro patas abiertas
        R = (ex + ey) / 2; g_ = min(0.20, 0.52 * H); zb = H - g_; q = torno(nm + "_asiento", [(0, 0), (R - 0.018, 0), (R - 0.004, 0.012), (R, 0.035), (R, g_ - 0.050), (R - 0.006, g_ - 0.026), (R - 0.026, g_ - 0.009), (R * 0.72, g_ - 0.002), (R * 0.4, g_ + 0.004), (0, g_ + 0.006)], T_, c=(0, 0, zb), seg=96); q.scale = (ex / R, ey / R, 1)
        P = [q, torno(nm + "_aro", [(0, 0), (R - 0.030, 0), (R - 0.026, 0.004), (R - 0.026, 0.020), (0, 0.020)], MA, c=(0, 0, zb - 0.018), seg=72)]
        return P + [cil(nm + "_pata", (math.cos(a) * R * 0.62, math.sin(a) * R * 0.62, zb - 0.016), (math.cos(a) * R * 0.84, math.sin(a) * R * 0.84, 0.0), 0.015, MA, r1=0.010, seg=20) for a in (0.785, 2.356, 3.927, 5.498)]
    P = cojin_cosido(nm + "_asiento", -ex, ex, -ey, ey, zb, H - 0.014, T_, r=0.024, abomba=0.016, lado=0.006, vivo=T_, arruga=0.0025, semilla=o["id"])
    for s in (-1, 1): P += [caja(nm + "_larguero", -ex + 0.03, ex - 0.03, s * (ey - 0.035) - 0.011, s * (ey - 0.035) + 0.011, zb - 0.046, zb - 0.002, MA, bev=0.004), caja(nm + "_travesano", s * (ex - 0.041) - 0.011, s * (ex - 0.041) + 0.011, -ey + 0.046, ey - 0.046, zb - 0.040, zb - 0.004, MA, bev=0.004)]
    return P + [cil(nm + "_pata", (sx * (ex - 0.042), sy * (ey - 0.036), zb - 0.004), (sx * (ex - 0.018), sy * (ey - 0.014), 0.0), 0.017, MA, r1=0.012, seg=20) for sx in (-1, 1) for sy in (-1, 1)]


def con_mantel(o, ex, ey, z0, z1):
    """la mesa con el mantel puesto: cae unos 22 cm por los lados, con sus pliegues, y las patas asoman debajo"""
    nm = f"obj{o['id']}"; c = o.get("color_tablero") or o["color"]; T_ = mat(nm + "_mantel", c, rough=0.9, sheen=0.3, pbr="lino", pbr_tile=0.35, pbr_normal=0.35); MA = acabado(nm + "_p", o.get("color_patas") or [96, 66, 44]); cae = min(0.24, 0.35 * z1); P = []; mx, my = meter_patas(o, ex, ey, 0.10); mx, my = (max(mx, 0.36 * ex), max(my, 0.36 * ey)) if o.get("tapa_forma") == "ovalada" else (mx, my)      # (1 ene) en una redonda, las patas de las esquinas asomaban por fuera del mantel
    for sx in (-1, 1):
        for sy in (-1, 1):
            if o.get("patas_estilo"): P += pata_de_forma(nm + "_pata", o["patas_estilo"], sx * (ex - mx), sy * (ey - my), 0.0, z1 - 0.03, MA, sx, sy, gr=0.036); continue      # (30 dic)
            P.append(caja(nm + "_pata", sx * (ex - mx) - 0.032, sx * (ex - mx) + 0.032, sy * (ey - my) - 0.032, sy * (ey - my) + 0.032, 0.0, z1 - 0.03, MA, bev=0.004))
    P.append(tablero(o, nm + "_tabla", ex - 0.012, ey - 0.012, z1 - 0.028, z1 - 0.004, MA, bev=0.003))
    C = contorno_tapa(o, ex, ey) if o.get("tapa_forma") else _contorno(ex, ey, 0.03, 7); L = [0.0]
    for a, b in zip(C, C[1:]): L.append(L[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    if E["render"].get("mantel_caido", True) and (m_ := mantel_caido(nm + "_mantel", C, ex, ey, z1, cae, T_, o["id"])): return P + [m_]
    Q = []; tot = L[-1] + math.hypot(C[0][0] - C[-1][0], C[0][1] - C[-1][1]); n = max(120, int(tot / 0.02)); k = 0      # el borde, a puntos seguidos cada 2 cm
    C2, L2 = C + [C[0]], L + [tot]
    for i in range(n):
        s = tot * i / n
        while L2[k + 1] < s: k += 1
        t = (s - L2[k]) / max(1e-9, L2[k + 1] - L2[k]); a, b = C2[k], C2[k + 1]; d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1e-9; Q.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, (b[1] - a[1]) / d, -(b[0] - a[0]) / d, s))
    gi = 1 if sum(Q[i][0] * Q[(i + 1) % n][1] - Q[(i + 1) % n][0] * Q[i][1] for i in range(n)) > 0 else -1; rnd = random.Random(o["id"] * 3 + 1); fa = [rnd.uniform(0, 6.28) for _ in range(3)]; vs, fs, nl = [], [], 9
    for j in range(nl + 1):
        t = j / nl
        for x, y, nx, ny, s in Q:
            esq = 0.0 if float(o.get("esquina_r") or 0) > 0.12 or o.get("tapa_forma") == "ovalada" else min(1.0, max(0.0, (abs(x) - (ex - 0.10)) / 0.10)) * min(1.0, max(0.0, (abs(y) - (ey - 0.10)) / 0.10)); on = (0.35 + 0.4 * math.sin(s * 2.1 + fa[0])) * math.sin(s * 2 * math.pi / 0.21 + fa[1]) + 0.35 * math.sin(s * 2 * math.pi / 0.093 + fa[2]); e = 0.005 + t ** 1.2 * (0.024 * on + 0.024 + 0.05 * esq)
            vs.append((x + gi * nx * e, y + gi * ny * e, z1 + 0.002 - 0.004 * min(1, t * 9) - cae * t * (1 + 0.10 * esq)))
    for j in range(nl):
        for i in range(n): i2 = (i + 1) % n; fs.append((j * n + i, j * n + i2, (j + 1) * n + i2, (j + 1) * n + i))
    fs.append(tuple(range(n))[::-1] if gi > 0 else tuple(range(n))); m_ = malla(nm + "_mantel", vs, fs, [T_], suave=True); q = m_.modifiers.new("g", "SOLIDIFY"); q.thickness = 0.0016; P.append(m_); return P


def es_tela_y_no_madera(c, cp):
    """¿el color medido en el asiento es suyo, o el de la madera de al lado? (30 dic) unos asientos granates, igual de oscuros que la caoba, salían grises: también cuenta el tono. La madera tira a naranja (más verde que azul); el granate y el morado, no"""
    if abs(sum(c) - sum(cp)) > 90: return True
    a, b = [v / max(1, sum(c)) for v in c], [v / max(1, sum(cp)) for v in cp]; return sum(c) > 90 and c[0] > 1.25 * c[1] and c[1] < 1.2 * c[2] and a[2] - a[1] > b[2] - b[1] + 0.04


def silla_clasica(o, ex, ey, z0, z1):
    """la inglesa de comedor: caoba, respaldo de copete curvo con pala calada, asiento tapizado y patas rectas"""
    nm = f"obj{o['id']}"; cp = o.get("color_patas") or [84, 44, 30]; cp = cp if sum(cp) < 330 and cp[0] > cp[2] else [84, 44, 30]; MA = acabado(nm + "_m", cp, madera=True); c = o["color"]; c = c if es_tela_y_no_madera(c, cp) else [186, 172, 146]; T_ = tejido(dict(o, tipo="silla"), nm + "_asiento", c)
    w, f = min(0.25, max(0.215, ex)), min(0.235, max(0.20, ey)); hs = z0 + 0.465; H = min(z0 + 1.02, max(z1, z0 + 0.93)); wb = w * 0.82; P = []
    for sx in (-1, 1):
        if o.get("patas_estilo") == "curvas": P += pata_de_forma(nm + "_pata", "curvas", sx * (w - 0.030), -f + 0.034, z0, hs - 0.012, MA, sx, -1, gr=0.022) + [torno(nm + "_garra", [(0, z0), (0.020, z0), (0.029, z0 + 0.014), (0.027, z0 + 0.034), (0.014, z0 + 0.048)], MA, c=(sx * (w - 0.030), -f + 0.034, 0), seg=20)]      # (30 dic) cabriolé, con su garra
        else: P.append(loft(nm + "_pata", [(z0, sx * (w - 0.022), -f + 0.026, 0.0135, 0.0135, 8), (hs - 0.06, sx * (w - 0.024), -f + 0.028, 0.0195, 0.0195, 8), (hs - 0.012, sx * (w - 0.024), -f + 0.028, 0.0195, 0.0195, 8)], MA, seg=24, exp=8))
        P.append(loft(nm + "_pata", [(z0, sx * (wb - 0.012), f + 0.052, 0.0135, 0.0135, 8), (z0 + 0.20, sx * (wb - 0.018), f + 0.012, 0.0155, 0.0165, 8), (hs - 0.04, sx * (wb - 0.020), f - 0.022, 0.0175, 0.0195, 8), (hs + 0.03, sx * (wb - 0.020), f - 0.022, 0.0155, 0.0165, 8)], MA, seg=24, exp=8))
        P.append(caja(nm + "_travesano", sx * (w - 0.034) - 0.011, sx * (w - 0.034) + 0.011, -f + 0.03, f - 0.03, hs - 0.066, hs - 0.008, MA, bev=0.002))
        if o.get("patas_estilo") != "curvas": P.append(cil(nm + "_barra", (sx * (w - 0.026), -f + 0.03, z0 + 0.17), (sx * (wb - 0.017), f + 0.012, z0 + 0.17), 0.0085, MA))
    P += [caja(nm + "_travesano", -w + 0.03, w - 0.03, -f + 0.016, -f + 0.038, hs - 0.066, hs - 0.008, MA, bev=0.002), caja(nm + "_travesano", -wb + 0.02, wb - 0.02, f - 0.034, f - 0.012, hs - 0.066, hs - 0.004, MA, bev=0.002)]; P += [] if o.get("patas_estilo") == "curvas" else [cil(nm + "_barra", (-w + 0.03, 0.02, z0 + 0.17), (w - 0.03, 0.02, z0 + 0.17), 0.0085, MA)]
    P += (cojin_cosido(nm + "_asiento", -w + 0.012, w - 0.012, -f + 0.012, f - 0.030, hs - 0.012, hs + 0.012, T_, r=0.03, abomba=0.020, lado=0.004, arruga=0.0006, semilla=o["id"]))
    al = H - hs; y_ = lambda z: f - 0.022 + 0.085 * ((z - hs) / al) ** 1.25     # el respaldo se va hacia atrás
    def pt(x, h): z = hs + h * al; return (x, y_(z), z)
    I_ = [(-wb + 0.020, 0.03), (-wb + 0.012, 0.22), (-wb - 0.004, 0.45), (-wb - 0.022, 0.68), (-wb - 0.018, 0.84), (-wb * 0.72, 0.925), (-wb * 0.36, 0.965), (0.0, 1.0)]; I_ = I_ + [(-x, h) for x, h in I_[-2::-1]]
    V = [Vector(pt(x, h)) for x, h in I_]; fino = []
    for a in range(len(V) - 1):                                               # pasada suave por los puntos del copete
        p0, p1, p2, p3 = V[max(0, a - 1)], V[a], V[a + 1], V[min(len(V) - 1, a + 2)]
        for k in range(8): t = k / 8; fino.append(0.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    fino.append(V[-1]); P.append(_tubo(nm + "_copete", [tuple(p) for p in fino], 0.0155, MA, cerrado=False, seg=12)); P.append(caja(nm + "_zapata", -0.055, 0.055, y_(hs) - 0.014, y_(hs) + 0.014, hs - 0.004, hs + 0.034, MA, bev=0.004))
    for k in (-2, -1, 0, 1, 2):                                               # la pala calada: cinco cintas que se abren desde el asiento
        x0, x1, ba = k * 0.017, k * 0.066, (0.030 if k else 0.0) * (1 if k > 0 else -1); L = []
        for i in range(19): t = i / 18; h = 0.05 + (0.985 - 0.03 * abs(k) * 0.5 - 0.05) * t; x = x0 + (x1 - x0) * t ** 1.6 + ba * math.sin(math.pi * t) * (1.4 - abs(k) * 0.35) * (1 - 0.5 * t); L.append(pt(x, h))
        P.append(_tubo(nm + "_pala", L, 0.0068, MA, cerrado=False, seg=10))
    return P
