# (24 dic) Las cosas de encima de los muebles, con su medida y su color (lo carga constructor_blender.py con exec). Origen: el centro de la base; el frente mira a −y.
def _frente(nm, w, z0, z1, y, img, c, rough=0.4):
    """la cara de delante con la foto de la propia cosa"""
    m = mat(nm + "_cara", c, img=img, uv=True, rough=rough) if img else mat(nm + "_cara", c, rough=rough); return malla(nm + "_cara", [(-w, y, z0), (w, y, z0), (w, y, z1), (-w, y, z1)], [(0, 1, 2, 3)], [m], uvs=[(0.06, 0.06), (0.94, 0.06), (0.94, 0.94), (0.06, 0.94)])


def _hojas(nm, r, h, z, c, rnd, n=46):
    """mata de hojas arqueadas"""
    HO = mat(nm + "_hoja", c, rough=0.45, sheen=0.2); vs, fs = [], []
    for i in range(n):
        a = rnd.uniform(0, 2 * math.pi); al = h * rnd.uniform(0.45, 1.0); lo = r * rnd.uniform(0.45, 1.0) * (1.25 - 0.5 * al / h); an = rnd.uniform(0.10, 0.17) * max(r, 0.5 * h); k0 = len(vs); ca, sa = math.cos(a), math.sin(a)
        for j in range(7):
            t = j / 6; x = lo * t ** 1.35; zz = z + al * (math.sin(math.pi * 0.62 * t) / math.sin(math.pi * 0.62)) * (1 - 0.22 * t * t); w = an * math.sin(math.pi * min(1.0, 0.08 + 0.92 * t)) ** 0.8 * 0.5 + 0.002
            vs += [(ca * x - sa * w, sa * x + ca * w, zz - 0.12 * w), (ca * x + sa * w, sa * x - ca * w, zz - 0.12 * w)]
        for j in range(6): q = k0 + 2 * j; fs.append((q, q + 1, q + 3, q + 2))
    return malla(nm + "_hojas", vs, fs, [HO], suave=True)


def cosa(k, d):
    nm = f"cosa{k}"; t = d["tipo"]; w, h, f = d["an"] / 2, d["al"], d["fo"] / 2; c = tuple(d["color"]); img = d.get("img"); rnd = random.Random(31 + k); viva = max(c) - min(c) > 60; P = []; NE = mat("plastico_negro", (26, 26, 28), rough=0.45); ME = mat("metal_lampara", (190, 184, 174), metal=1.0, rough=0.25)
    if d.get("aparato"):                                                      # (24 dic) los que tienen modelo de verdad (modelos_aparatos.py)
        P = aparato(k, d)
        if P: return P
    P = menudo(k, d)                                                          # (25 dic) lo pequeño (modelos_menudo.py)
    if P: return P
    if t in ("jarron", "tarro"):
        pf = rnd.choice([[(0.5, 0), (0.62, 0.04), (0.95, 0.30), (1.0, 0.45), (0.72, 0.74), (0.46, 0.90), (0.52, 1.0)], [(0.60, 0), (0.68, 0.03), (0.86, 0.5), (0.98, 0.92), (1.0, 1.0)], [(0.7, 0), (0.95, 0.10), (1.0, 0.35), (0.85, 0.70), (0.55, 0.88), (0.60, 1.0)]]) if t == "jarron" else [(0.92, 0), (1.0, 0.03), (1.0, 0.72), (0.86, 0.80), (0.86, 0.84), (0.95, 0.86), (0.95, 1.0)]
        P = [torno(nm, [(0, 0)] + [(r * w, z * h) for r, z in pf] + ([(pf[-1][0] * w - 0.004, h), (pf[-2][0] * w - 0.005, pf[-2][1] * h), (0.001, pf[-2][1] * h * 0.6)] if t == "jarron" else [(0, h)]), mat(nm, c, rough=0.22, coat=0.6), seg=48)]
    elif t == "planta" and d.get("especie"):                                   # (24 dic) con el porte de la suya (modelos_plantas.py)
        cz = d.get("recipiente", "ceramica"); rm = min(0.26, max(0.035, d["an_maceta"] / 2 if d.get("an_maceta") else (0.34 if d["especie"] in ("sansevieria", "cactus", "suculenta") else 0.24) * d["an"])); hm = min((0.5 if d["especie"] in ("suculenta", "potos", "flores", "cactus") else 0.34) * h, (3.2 if cz == "cristal" or d["especie"] in ("flores", "ramas") else 1.9) * rm, 0.42)
        if d.get("al_maceta"): hm = min(0.8 * h, d["al_maceta"])
        vd = c if c[1] >= max(c[0], c[2]) - 4 and sum(c) > 90 else (66, 98, 46); P = planta_pro(nm, d["especie"], max(w, 0.05), h, rm, hm, vd, tuple(d.get("maceta") or ((186, 110, 78) if cz == "barro" else (190, 158, 112) if cz == "cesta" else (226, 222, 214))), rnd, cz, d.get("flor"), d.get("flor_tipo"))
    elif t == "planta":
        rm = min(0.24, max(0.045, d["an_maceta"] / 2 if d.get("an_maceta") else 0.30 * d["an"])); hm = min(0.34 * h, 1.9 * rm, 0.32); cm = d.get("maceta") or (226, 222, 214); P = [torno(nm + "_maceta", [(0, 0), (rm * 0.74, 0), (rm * 0.80, 0.01), (rm, hm), (rm - 0.008, hm), (rm - 0.012, hm * 0.86), (0, hm * 0.86)], mat(nm + "_maceta", tuple(cm), rough=0.35, coat=0.3), seg=40), torno(nm + "_tierra", [(0, hm * 0.87), (rm - 0.012, hm * 0.87)], mat("tierra", (62, 46, 34), rough=1.0), seg=24)]
        g_ = c if c[1] >= max(c[0], c[2]) - 4 and sum(c) > 90 else (66, 98, 46); P.append(_hojas(nm, max(w, 0.06), max(0.08, h - hm), hm * 0.86, g_, rnd))
    elif t == "libros":
        COL = [c, (182, 172, 150), (60, 74, 92), (150, 58, 48), (222, 214, 198), (70, 92, 74), (200, 150, 70), (44, 42, 46)]; HO = mat("hojas_libro", (236, 230, 214), rough=0.9)
        if d["al"] > 0.13:                                                    # de pie, en fila
            x = -w; i = 0
            while x < w - 0.012:
                g_ = min(rnd.uniform(0.014, 0.040), w - x); al = h * rnd.uniform(0.82, 1.0); q = mat(f"libro_{nm}_{i}", COL[i % len(COL)] if i else c, rough=0.55); y0, y1 = -f, -f + min(2 * f, rnd.uniform(0.13, 0.18)); P += [caja(nm + "_lomo", x + 0.0006, x + g_ - 0.0006, y0, y0 + 0.004, 0, al, q, bev=0.001), caja(nm + "_tapa", x + 0.0006, x + 0.003, y0, y1, 0, al, q), caja(nm + "_tapa", x + g_ - 0.003, x + g_ - 0.0006, y0, y1, 0, al, q), caja(nm + "_hojas", x + 0.003, x + g_ - 0.003, y0 + 0.004, y1 - 0.004, 0.003, al - 0.004, HO)]; x += g_; i += 1
        else:                                                                 # tumbados, apilados
            z = 0.0; i = 0; a = min(w, 0.16); fo = min(f, 0.13) if f > 0.05 else 0.09
            while z < max(0.02, h) - 0.008 and i < 7:
                g_ = min(rnd.uniform(0.014, 0.032), max(0.012, h - z)); e = rnd.uniform(0.86, 1.0); q = mat(f"libro_{nm}_{i}", c if i == 0 else COL[(i + k) % len(COL)], rough=0.5); r_ = rnd.uniform(-0.16, 0.16); L = [caja(nm + "_tapa", -a * e, a * e, -fo * e, fo * e, z, z + 0.0025, q), caja(nm + "_tapa", -a * e, a * e, -fo * e, fo * e, z + g_ - 0.0025, z + g_, q), caja(nm + "_lomo", -a * e, a * e, -fo * e, -fo * e + 0.003, z, z + g_, q), caja(nm + "_hojas", -a * e + 0.003, a * e - 0.003, -fo * e + 0.003, fo * e - 0.003, z + 0.0025, z + g_ - 0.0025, HO)]
                for o_ in L: o_.rotation_euler = (0, 0, r_)
                P += L; z += g_; i += 1
    elif t == "portatil":
        GR = mat("aluminio_portatil", (172, 174, 178) if sum(c) > 260 else (52, 53, 56), metal=0.5, rough=0.35); a = max(0.15, min(0.19, w)); fo = a * 0.68; P = [caja(nm + "_base", -a, a, -fo, fo, 0, 0.012, GR, bev=0.003), caja(nm + "_teclas", -a * 0.88, a * 0.88, -fo * 0.15, fo * 0.82, 0.0122, 0.0138, NE)]
        T_ = [caja(nm + "_tapa", -a, a, -0.004, 0.004, 0, 2 * fo, GR, bev=0.003), caja(nm + "_pantalla", -a * 0.95, a * 0.95, -0.0056, -0.0042, 0.012, 2 * fo - 0.01, mat("pantalla", (10, 11, 14), rough=0.08, coat=1.0))]
        for o_ in T_: o_.rotation_euler = (math.radians(-17), 0, 0); o_.location = (0, fo, 0.012)
        P += T_
    elif t == "monitor":
        a = max(0.18, w); al = min(max(0.30, h), a * 1.35); hp = min(0.14, al * 0.28); P = [caja(nm + "_marco", -a, a, -0.02, 0.012, hp, al, NE, bev=0.006), caja(nm + "_pantalla", -a + 0.010, a - 0.010, -0.0215, -0.0195, hp + 0.012, al - 0.010, mat("pantalla", (10, 11, 14), rough=0.08, coat=1.0)), caja(nm + "_pie", -0.030, 0.030, 0.012, 0.030, 0.010, hp + 0.10, NE, bev=0.004), caja(nm + "_peana", -min(0.12, a * 0.55), min(0.12, a * 0.55), -0.075, 0.095, 0, 0.011, NE, bev=0.004)]
    elif t == "teclado":
        cu = NE if sum(c) < 330 else mat("teclado_claro", (214, 214, 212), rough=0.5); a = max(0.14, min(0.23, w)); P = [caja(nm + "_base", -a, a, -0.066, 0.066, 0.002, 0.016, cu, bev=0.004)]; TE = mat("tecla", (40, 40, 43) if sum(c) < 330 else (236, 236, 234), rough=0.55)
        for j in range(5):
            m_ = int(2 * a / 0.0195)
            for i in range(m_): x = -a + 0.008 + (2 * a - 0.016) * (i + 0.5) / m_; P.append(caja(nm + "_t", x - 0.0078, x + 0.0078, -0.056 + 0.0225 * j, -0.056 + 0.0225 * j + 0.0165, 0.016, 0.0205, TE))
    elif t in ("vela", "botella"):
        if t == "vela": r = max(0.018, min(0.045, w)); P = [torno(nm, [(0, 0), (r, 0), (r, h * 0.92), (r * 0.9, h * 0.94), (0, h * 0.92)], mat(nm, c if sum(c) > 380 else (238, 230, 212), rough=0.45), seg=32), cil(nm + "_mecha", (0, 0, h * 0.92), (0, 0, h), 0.0012, NE, seg=6)]
        else: r = max(0.022, min(0.05, w)); B_ = mat(nm, c, rough=0.06, transm=0.75, coat=0.4) if not viva and sum(c) < 330 else mat(nm, c, rough=0.2, coat=0.5); P = [torno(nm, [(0, 0), (r * 0.96, 0), (r, 0.008), (r, h * 0.58), (r * 0.80, h * 0.68), (r * 0.36, h * 0.78), (r * 0.33, h * 0.95), (0, h * 0.95)], B_, seg=36), torno(nm + "_tapon", [(0, h * 0.945), (r * 0.38, h * 0.945), (r * 0.38, h), (0, h)], NE if sum(c) > 300 else ME, seg=24)]
    elif t in ("cuenco", "taza"):
        CE = mat(nm, c, rough=0.25, coat=0.5); pf = [(0, 0), (0.42, 0), (0.48, 0.05), (0.80, 0.42), (0.96, 0.82), (1.0, 1.0), (0.965, 1.0), (0.92, 0.82), (0.76, 0.46), (0.42, 0.12), (0, 0.10)] if t == "cuenco" else [(0, 0), (0.80, 0), (0.88, 0.03), (0.95, 0.5), (1.0, 1.0), (0.93, 1.0), (0.88, 0.5), (0.80, 0.08), (0, 0.07)]; P = [torno(nm, [(r * w, z * h) for r, z in pf], CE, seg=56)]
        if t == "taza": P += [cil(nm + "_asa", (w * 0.94 + 0.016 * math.sin(a), 0, h * 0.5 + h * 0.27 * math.cos(a)), (w * 0.94 + 0.016 * math.sin(a + 0.45), 0, h * 0.5 + h * 0.27 * math.cos(a + 0.45)), 0.0042, CE, seg=8) for a in [math.pi * i / 7 for i in range(7)]]
        elif w > 0.10:                                                        # un cuenco grande en una mesa: fruta
            FR = [(204, 62, 40), (226, 160, 40), (120, 150, 52), (222, 196, 70)]
            for i in range(6): r = min(0.037, w * 0.30); a = 2 * math.pi * i / 5; q = (0, 0, h * 0.62 + r * 1.05) if i == 5 else (w * 0.46 * math.cos(a), w * 0.46 * math.sin(a), h * 0.42 + r); P.append(torno(nm + "_fruta", [(0, -r)] + [(r * math.sin(b), -r * math.cos(b)) for b in [math.pi * j / 12 for j in range(1, 12)]] + [(0, r * 0.92)], mat(f"fruta{(i + k) % 4}", FR[(i + k) % 4], rough=0.35, coat=0.2), c=q, seg=24))
    elif t == "papelera" and d.get("clase") in ("acero", "tapa"):             # (24 dic) cubo de cocina: cuerpo recto, zócalo y tapa abombada
        ac = d["clase"] == "acero"; r = min(w, 0.42 * h, 0.21); CU = mat(nm + "_cuerpo", (198, 198, 200), metal=1.0, rough=0.24) if ac else mat(nm + "_cuerpo", c, rough=0.35, coat=0.25); TA = NE if ac or sum(c) < 200 else mat(nm + "_tapa", tuple(int(0.94 * v) for v in c), rough=0.35, coat=0.25); zt = h - min(0.12, 0.17 * h)
        P = [torno(nm + "_zocalo", [(0, 0), (0.97 * r, 0), (0.985 * r, 0.004), (0.985 * r, 0.022), (0, 0.022)], NE if ac else TA, seg=56), torno(nm, [(0, 0.022), (0.965 * r, 0.022), (0.965 * r, zt - 0.022), (0, zt - 0.022)], CU, seg=64),
             torno(nm + "_aro", [(0.90 * r, zt - 0.022), (r, zt - 0.022), (r, zt), (0.90 * r, zt)], TA, seg=56), torno(nm + "_tapa", [(0.965 * r, zt)] + [(0.965 * r * math.cos(a), zt + (h - zt) * math.sin(a)) for a in [math.pi * j / 20 for j in range(1, 10)]] + [(0, h)], TA, seg=56)]
    elif t == "papelera" and d.get("clase") == "mimbre": P = maceta_pro(nm, w, h, c if es_madera(c) else (184, 148, 104), "cesta")[:-1]
    elif t == "papelera":                                                     # (24 dic) cubo algo más ancho por arriba, hueco
        c = (40, 40, 42) if d.get("clase") == "malla" else c
        P = [torno(nm, [(0, 0.004), (0.80 * w, 0), (w, h), (w - 0.004, h), (0.80 * w - 0.004, 0.008), (0.001, 0.008)], mat(nm, c, rough=0.4, coat=0.2, metal=0.7 if max(c) - min(c) < 16 and 110 < sum(c) / 3 < 200 else 0.0), seg=40)]
    elif t == "cesta" and d.get("clase") in ("redonda", "alambre", "tela", "plastico"):   # (24 dic) de mimbre redonda, de alambre, de tela o de plástico
        k_ = d["clase"]
        if k_ == "redonda": P = maceta_pro(nm, min(w, f) if min(w, f) > 0.06 else w, h, c if es_madera(c) else (184, 148, 104), "cesta")[:-1]
        elif k_ == "alambre":
            AL = mat(nm + "_alambre", c if sum(c) < 260 else (44, 44, 46), metal=0.6, rough=0.42); q = lambda z: 0.90 + 0.10 * z / h; ar = lambda z, r: [cil(nm + "_aro", (sx * w * q(z), -f * q(z), z), (sx * w * q(z), f * q(z), z), r, AL, seg=6) for sx in (-1, 1)] + [cil(nm + "_aro", (-w * q(z), sy * f * q(z), z), (w * q(z), sy * f * q(z), z), r, AL, seg=6) for sy in (-1, 1)]; P = ar(0.004, 0.0028) + ar(h, 0.0042)
            for j in range(1, max(2, int(h / 0.085))): P += ar(h * j / max(2, int(h / 0.085)), 0.0019)
            nx, ny = max(3, int(2 * w / 0.055)), max(3, int(2 * f / 0.055))
            for i in range(nx + 1):
                x = -w + 2 * w * i / nx; P += [cil(nm + "_varilla", (x * q(0), sy * f * q(0), 0.004), (x, sy * f, h), 0.0017, AL, seg=5) for sy in (-1, 1)] + [cil(nm + "_varilla", (x * q(0), -f * q(0), 0.004), (x * q(0), f * q(0), 0.004), 0.0017, AL, seg=5)]
            for i in range(ny + 1): y = -f + 2 * f * i / ny; P += [cil(nm + "_varilla", (sx * w * q(0), y * q(0), 0.004), (sx * w, y, h), 0.0017, AL, seg=5) for sx in (-1, 1)]
        else:
            TE = mat(nm + "_" + k_, c, rough=0.95 if k_ == "tela" else 0.42, sheen=0.4 if k_ == "tela" else 0.0, coat=0.0 if k_ == "tela" else 0.2); C_ = _contorno(w, f, 0.06 if k_ == "plastico" else 0.035); n_ = len(C_); vs, fs = [], []; pf = [(0.90, 0.0), (0.95, 0.5 * h), (1.0, h), (0.985, h), (0.935, 0.5 * h), (0.885, 0.012)]
            for e_, z in pf: vs += [(x * e_, y * e_, z) for x, y in C_]
            for j in range(len(pf) - 1):
                for i in range(n_): i2 = (i + 1) % n_; fs.append((j * n_ + i, j * n_ + i2, (j + 1) * n_ + i2, (j + 1) * n_ + i))
            fs += [tuple(range((len(pf) - 1) * n_, len(pf) * n_)), tuple(range(n_ - 1, -1, -1))]; P = [malla(nm + "_cesta", vs, fs, [TE], suave=True), _tubo(nm + "_borde", [(x, y, h) for x, y in C_], 0.005 if k_ == "tela" else 0.008, TE)]
    elif t == "cesta":
        MI = acabado(nm, c if es_madera(c) else (178, 140, 96), madera=True) if not viva or es_madera(c) else mat(nm, c, rough=0.8); e = 0.012; P = [caja(nm + "_fondo", -w * 0.86, w * 0.86, -f * 0.86, f * 0.86, 0, 0.012, MI)]
        for j in range(max(3, int(h / 0.028))): z = 0.014 * 1.0 + j * h / max(3, int(h / 0.028)); q = 0.86 + 0.14 * z / h; g_ = h / max(3, int(h / 0.028)) * 0.52; P += [cil(nm + "_mimbre", (sx * w * q, -f * q, z + g_), (sx * w * q, f * q, z + g_), g_, MI, seg=10) for sx in (-1, 1)] + [cil(nm + "_mimbre", (-w * q, sy * f * q, z + g_), (w * q, sy * f * q, z + g_), g_, MI, seg=10) for sy in (-1, 1)]
    elif t == "marco" and (d.get("marco_ancho") or img):                     # con su marco de verdad, apoyado
        a = d.get("marco_ancho", 0.012); mm = mat(nm + "_marco", c, metal=0.8, rough=0.34) if d.get("marco_metal") else acabado(nm + "_marco", c if d.get("marco_ancho") else (44, 40, 36)); P = cuadro_enmarcado(nm, 2 * w, 0.0, h, mat(nm + "_lam", img=img, uv=True, rough=0.22, coat=0.6) if img else mat(nm + "_lam", (226, 222, 212)), mm, an=a); R_ = Matrix.Rotation(math.radians(-8), 4, "X")
        for o_ in P: o_.matrix_world = R_ @ Matrix.Translation((-w, 0, 0)) @ o_.matrix_world
        P.append(caja(nm + "_dorso", -w + 0.004, w - 0.004, 0.0005, 0.006, 0.004, h - 0.004, NE)); P[-1].matrix_world = R_ @ P[-1].matrix_world
    elif t == "marco": P = [caja(nm + "_marco", -w, w, -0.008, 0.008, 0, h, mat(nm, (52, 46, 40) if not es_madera(c) else c, rough=0.4), bev=0.003), _frente(nm, w - 0.012, 0.012, h - 0.012, -0.0086, img, c, 0.2)]; [setattr(o_, "rotation_euler", (math.radians(-9), 0, 0)) for o_ in P]
    elif t == "reloj" and d.get("forma") == "sobremesa" and img:               # (26 dic) el de la repisa: su caja, con su foto delante
        P = [caja(nm, -w, w, -f, f, 0, h, mat(nm, c, rough=0.4, coat=0.2), bev=0.004), _frente(nm, w - 0.003, 0.003, h - 0.003, -f - 0.0006, img, c, 0.3)]
    elif t == "reloj": r = min(w, h / 2); P = [cil(nm, (0, 0.018, r + 0.004), (0, -0.018, r + 0.004), r, mat(nm, c, rough=0.35, coat=0.3), seg=48), cil(nm + "_esfera", (0, -0.0182, r + 0.004), (0, -0.0195, r + 0.004), r * 0.86, mat("esfera_reloj", (240, 238, 230), rough=0.3), seg=48)] + [cil(nm + "_aguja", (0, -0.0205, r + 0.004), (l_ * r * math.sin(a), -0.0205, r + 0.004 + l_ * r * math.cos(a)), 0.0018, NE, seg=6) for l_, a in ((0.48, 0.9), (0.70, 2.3))]
    elif t == "hervidor": r = max(0.06, min(w * 0.72, 0.10)); CU = mat(nm, c, metal=0.8 if not viva and sum(c) > 300 else 0.0, rough=0.25, coat=0.3); P = [torno(nm, [(0, 0), (r, 0), (r, h * 0.06), (r * 0.94, h * 0.45), (r * 0.74, h * 0.86), (r * 0.62, h * 0.92), (0, h * 0.95)], CU, seg=44), cil(nm + "_tapa", (0, 0, h * 0.94), (0, 0, h), r * 0.16, NE)] + [cil(nm + "_asa", (r * 0.8 + 0.035 * math.sin(a), 0, h * 0.52 + h * 0.34 * math.cos(a)), (r * 0.8 + 0.035 * math.sin(a + 0.4), 0, h * 0.52 + h * 0.34 * math.cos(a + 0.4)), 0.009, NE, seg=10) for a in [math.pi * i / 8 for i in range(8)]]
    else:                                                                     # aparatos y cajas: un cuerpo con cantos suaves y su foto en el frente
        C_ = mat(nm, c, rough=0.45 if t != "caja" else 0.8, coat=0.2 if t != "caja" else 0.0); b = 0.006 if t != "caja" else 0.002; P = [caja(nm, -w, w, -f, f, 0, h, C_, bev=b)]
        if img: P.append(_frente(nm, w - b, b, h - b, -f - 0.0006, img, c, 0.35))
        elif t == "microondas": P += [caja(nm + "_puerta", -w + 0.012, w * 0.52, -f - 0.004, -f, 0.018, h - 0.018, mat("cristal_micro", (22, 23, 25), rough=0.08, coat=1.0), bev=0.002), cil(nm + "_mando", (w * 0.76, -f, h * 0.30), (w * 0.76, -f - 0.014, h * 0.30), 0.018, ME)]
        elif t == "altavoz": P += [cil(nm + "_cono", (0, -f, h * q), (0, -f - 0.003, h * q), min(w * 0.72, h * r), NE, seg=36) for q, r in ((0.34, 0.26), (0.76, 0.12))]
    return P


def poner_cosas():
    n = 0
    for k, d in enumerate(E.get("cosas") or []):
        try: P = cosa_completa(k, d)
        except Exception as e_: print("cosa", d.get("tipo"), e_); continue
        bpy.context.view_layer.update(); M = Matrix.Translation((d["x"], d["y"], d["z"] + 0.0008)) @ Matrix.Rotation(d["yaw"], 4, "Z")
        for p in P: p.matrix_world = M @ p.matrix_world
        n += 1
    if n: print(f"cosas encima de los muebles: {n}")
