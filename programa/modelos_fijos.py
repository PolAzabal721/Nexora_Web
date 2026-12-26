# (24 dic) Radiadores según su clase (lo carga constructor_blender.py con exec): de panel acanalado, de columnas de tubo, toallero y el de elementos de aluminio de siempre
def radiador_segun(o, ex, ey, z0, z1):
    k = o.get("clase")
    if k not in ("panel", "columnas", "toallero", "liso") or max(ex, ey) < 0.12: return radiador_pro(o, ex, ey, z0, z1)
    nm = f"obj{o['id']}"; c = o.get("color", (236, 235, 230)); larg_x = ex >= ey; L = 2 * max(ex, ey); d = o.get("detras_corto", o.get("detras", 1)); fondo = d * min(ex, ey); a = -L / 2; H_ = z1 - z0
    BL = mat(nm + "_esmalte", c, rough=0.30, coat=0.3); CROMO = mat("cromo", (220, 220, 222), metal=1.0, rough=0.15); OSC = mat("rad_interior", (90, 85, 75), rough=0.6)
    xy = lambda u, p: (u, fondo - d * p) if larg_x else (fondo - d * p, u)      # u: a lo largo; p: metros desde la pared

    def Bx(n_, a0, a1, p0, p1, z0_, z1_, m, bev=0.0): (x0, y0), (x1, y1) = xy(a0, p0), xy(a1, p1); return caja(n_, min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), z0_, z1_, m, bev=bev)
    def Tu(n_, p, q, r, m, seg=18): return cil(n_, (*xy(p[0], p[1]), p[2]), (*xy(q[0], q[1]), q[2]), r, m, seg=seg)
    def llave(u, p, z, lado):                                                 # válvula con su cabezal y el tubo que baja al suelo
        q = u + lado * 0.035; return [Tu(nm + "_racor", (u, p, z), (q, p, z), 0.008, CROMO), Tu(nm + "_cabezal", (q - 0.004 * lado, p, z), (q + 0.058 * lado, p, z), 0.021, BL, 24), Tu(nm + "_tubo", (q, p, z), (q, p, 0.0), 0.0075, CROMO)]
    P = []
    if k == "panel":
        gr = 0.10; n_ = max(6, int(round((L - 0.02) / float(o.get("paso") or 0.047)))); pa = L / n_; vs, fs = [], []; zs = (z0, z0 + 0.028, z0 + 0.040, z1 - 0.040, z1 - 0.028, z1); pr = [(0.0, 0), (0.30, 0), (0.42, 1), (0.88, 1), (1.0, 0)]; col = [(a + (i + f) * pa, s_) for i in range(n_) for f, s_ in pr[:-1]] + [(a + L, 0)]
        for j, z in enumerate(zs):                                            # el frente: canales verticales que mueren en un borde liso arriba y abajo
            for u, s_ in col: x, y = xy(u, gr - (0.0065 * (1 - s_) if 2 <= j <= 3 else 0.0)); vs.append((x, y, z))
        m_ = len(col)
        for j in range(len(zs) - 1):
            for i in range(m_ - 1): fs.append((j * m_ + i, j * m_ + i + 1, (j + 1) * m_ + i + 1, (j + 1) * m_ + i))
        ob = malla(nm + "_frente", vs, fs, [BL], suave=False); bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free(); so = ob.modifiers.new("g", "SOLIDIFY"); so.thickness = 0.0015; P.append(ob)
        P += [Bx(nm + "_trasera", a, a + L, 0.028, 0.034, z0, z1, BL, bev=0.002), Bx(nm + "_aletas", a + 0.01, a + L - 0.01, 0.036, gr - 0.012, z0 + 0.03, z1 - 0.02, OSC)] + [Bx(nm + "_lado", u, u + 0.0015, 0.028, gr, z0 + 0.012, z1 - 0.004, BL) for u in (a, a + L - 0.0015)]
        r_ = max(8, int(L / 0.018)); P += [Bx(nm + "_marcotapa", a, a + L, p0, p1, z1 - 0.004, z1 + 0.001, BL, bev=0.001) for p0, p1 in ((0.028, 0.036), (gr - 0.010, gr))] + [Bx(nm + "_rejilla", a + (i + 0.1) * L / r_, a + (i + 0.55) * L / r_, 0.034, gr - 0.008, z1 - 0.004, z1 - 0.0005, BL) for i in range(r_)]
        P += llave(a + L, 0.05, z0 + 0.03, 1) + [Tu(nm + "_racor2", (a, 0.05, z0 + 0.03), (a - 0.03, 0.05, z0 + 0.03), 0.008, CROMO), Tu(nm + "_tubo2", (a - 0.03, 0.05, z0 + 0.03), (a - 0.03, 0.05, 0.0), 0.0075, CROMO)]
    elif k == "liso":                                                         # (25 dic) de frente plano: el panel moderno, con su rejilla arriba, y el acumulador eléctrico, que es una caja más honda con la salida del aire delante
        hd = min(0.30, max(0.06, float(o.get("hondo") or 0.095))); ac = hd > 0.13; p0 = 0.012 if ac else 0.028; r_ = max(8, int(L / 0.018)); GR = mat("rad_salida", (52, 48, 44), rough=0.7)
        if ac:
            P += [Bx(nm + "_cuerpo", a, a + L, p0, hd, z0 + 0.045, z1 - 0.030, BL, bev=0.006), Bx(nm + "_tapa", a - 0.004, a + L + 0.004, p0, hd + 0.006, z1 - 0.028, z1, BL, bev=0.007), Bx(nm + "_salida", a + 0.025, a + L - 0.025, hd - 0.004, hd + 0.0015, z1 - 0.085, z1 - 0.038, GR, bev=0.002)]
            P += [Bx(nm + "_lama", a + 0.03, a + L - 0.03, hd - 0.002, hd + 0.0030, z1 - 0.081 + 0.0085 * i, z1 - 0.0775 + 0.0085 * i, BL) for i in range(5)] + [Bx(nm + "_pie", u - 0.02, u + 0.02, p0 + 0.02, hd - 0.015, z0, z0 + 0.05, GR, bev=0.004) for u in (a + 0.10, a + L - 0.10)]
        else:
            P += [Bx(nm + "_frente", a, a + L, hd - 0.016, hd, z0, z1, BL, bev=0.005), Bx(nm + "_trasera", a, a + L, p0, p0 + 0.012, z0, z1, BL, bev=0.003), Bx(nm + "_aletas", a + 0.01, a + L - 0.01, p0 + 0.013, hd - 0.018, z0 + 0.03, z1 - 0.02, OSC)] + [Bx(nm + "_lado", u, u + 0.0015, p0, hd - 0.004, z0 + 0.012, z1 - 0.004, BL) for u in (a, a + L - 0.0015)]
            P += [Bx(nm + "_marcotapa", a, a + L, q0, q1, z1 - 0.004, z1 + 0.001, BL, bev=0.001) for q0, q1 in ((p0, p0 + 0.008), (hd - 0.012, hd))] + [Bx(nm + "_rejilla", a + (i + 0.1) * L / r_, a + (i + 0.55) * L / r_, p0 + 0.006, hd - 0.010, z1 - 0.004, z1 - 0.0005, BL) for i in range(r_)] + llave(a + L, 0.05, z0 + 0.03, 1)
    elif k == "columnas":
        n_ = max(4, int(round(L / 0.046))); pa = L / n_; r = 0.0125; pp = (0.045, 0.082, 0.119)
        for i in range(n_):
            u = a + (i + 0.5) * pa; q = _doblado([xy(u, pp[0]) + (z0 + 0.012,), xy(u, pp[0]) + (z1 - r,), xy(u, pp[2]) + (z1 - r,), xy(u, pp[2]) + (z0 + r,), xy(u, pp[0]) + (z0 + r,), xy(u, pp[0]) + (z0 + 0.10,)], 0.032, 4); P.append(_tubo(f"{nm}_columna{i}", q, r, BL, cerrado=False, seg=12)); P.append(Tu(f"{nm}_medio{i}", (u, pp[1], z0 + 0.02), (u, pp[1], z1 - 0.012), r, BL, 14))
        P += [Tu(nm + "_colector", (a + 0.4 * pa, p, z), (a + L - 0.4 * pa, p, z), 0.014, BL) for p in pp[1:2] for z in (z0 + 0.03, z1 - 0.035)] + llave(a + L, pp[1], z0 + 0.03, 1)
    else:
        cr = mat("cromo_toallero", (214, 215, 217), metal=1.0, rough=0.10) if min(c[:3]) < 205 else BL; p = 0.07; P = [Tu(nm + "_montante", (u, p, z0), (u, p, z1), 0.016, cr, 28) for u in (a + 0.016, a + L - 0.016)]; z, n_ = z0 + 0.05, 0
        while z < z1 - 0.03:
            P.append(Tu(nm + "_barra", (a + 0.016, p + 0.012, z), (a + L - 0.016, p + 0.012, z), 0.011, cr, 20)); n_ += 1; z += 0.042 if n_ % 5 else 0.115
        P += [Tu(nm + "_soporte", (u, 0.0, z), (u, p, z), 0.009, cr) for u in (a + 0.05, a + L - 0.05) for z in (z0 + 0.15, z1 - 0.15)]
    return P


def mueble_tv_cristal(o, ex, ey, z0, z1):
    """(24 dic) el mueble de la tele de cristal: tres baldas de canto curvo y cuatro postes cromados"""
    nm = f"obj{o['id']}"; V = mat("vidrio_negro_tv", (96, 97, 100), rough=0.03, transm=1.0) if o.get("vidrio") == "ahumado" else mat("vidrio_mesa", (225, 238, 236), rough=0.02, transm=1.0); CR = mat("cromo", (220, 220, 222), metal=1.0, rough=0.15); W, F, g_ = (ex, ey, False) if ex >= ey else (ey, ex, True); n_ = 24; P = []; sg = -1 if o.get("detras_corto", o.get("detras", 1)) > 0 else 1
    for k, z in enumerate((z1 - 0.012, z0 + 0.52 * (z1 - z0), z0 + 0.09)):   # la de arriba, la de en medio y la de abajo
        w, f = W * (1.0 if k == 0 else 0.96), F * (1.0 if k == 0 else 0.95); Q = [(-w, -sg * f), (w, -sg * f)] + [(w - 2 * w * i / n_, sg * (f * 0.62 + 0.38 * f * math.sin(math.pi * i / n_) ** 0.7)) for i in range(n_ + 1)]
        vs = [(x, y, zz) for zz in (z, z + 0.010) for x, y in Q]; m = len(Q); fs = [tuple(range(m))[::-1], tuple(range(m, 2 * m))] + [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)]; ob = malla(f"{nm}_balda{k}", vs, fs, [V], suave=False); bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free(); P.append(ob)
    for x in (-1, 1):
        for y in (-0.78, 0.52): P.append(cil(nm + "_poste", (x * W * 0.84, sg * y * F, z0), (x * W * 0.84, sg * y * F, z1 - 0.012), 0.021, CR, seg=28))
    if g_:
        bpy.context.view_layer.update(); R = Matrix.Rotation(math.pi / 2, 4, "Z")
        for p in P: p.matrix_world = R @ p.matrix_world
    return P


def _haz(n, u, y, z, s, energia):
    """un foco pegado a la pared, hacia arriba (s = 1) o hacia abajo: deja en ella el abanico de luz de estos apliques"""
    l = bpy.data.lights.new(n + "_bombilla", "SPOT"); l.energy = energia; l.color = (1.0, 0.80, 0.55); l.spot_size = math.radians(96); l.spot_blend = 0.55; l.shadow_soft_size = 0.018; o = link(bpy.data.objects.new(n + "_bombilla", l)); o.location = (u, y, z); o.rotation_euler = (math.pi if s > 0 else 0.0, 0, 0); return o


def detalle_pared(n, d):
    """(24 dic) interruptor, enchufe, termostato, reloj, rejilla o aplique. Marco de pared: x a lo largo, −y hacia la habitación, z alto"""
    u, z, an, al, q = d["u"], d["z"], d["an"], d["al"], d["que"]; BL = mat("mecanismo", (238, 238, 234), rough=0.32, coat=0.25); OS = mat("mecanismo_hueco", (60, 60, 62), rough=0.6); P = []
    if q == "toalla":                                                         # (25 dic) colgada de un gancho
        P = pano_en_gancho(n, an, al, d["color"], int(1000 * u) % 97)
        for p in P: p.matrix_world = Matrix.Translation((u, 0, z)) @ p.matrix_world
        return P
    if q in ("interruptor", "enchufe"):
        k = max(1, min(4, round(an / max(0.06, al)))) if an > al else 1; m = 0.082; w = 0.071 * (k - 1) + m
        P.append(caja(n + "_placa", u - w / 2, u + w / 2, -0.009, 0.0, z - m / 2, z + m / 2, BL, bev=0.003))
        for i in range(k):
            x = u + (i - (k - 1) / 2) * 0.071
            if q == "interruptor": c = caja(n + "_tecla", x - 0.0275, x + 0.0275, -0.0135, -0.006, z - 0.0275, z + 0.0275, BL, bev=0.0015); c.rotation_euler = (math.radians(2.5), 0, 0); P.append(c)
            else:
                a = torno(n + "_hueco", [(0.0, 0.0), (0.0195, 0.0), (0.0195, 0.0005), (0.0, 0.0005)], mat("mecanismo_fondo", (214, 214, 210), rough=0.5), seg=32); a.rotation_euler = (math.pi / 2, 0, 0); a.location = (x, -0.0092, z); P.append(a); r = torno(n + "_aro", [(0.0195, 0.0), (0.0225, 0.0), (0.0215, 0.0022), (0.0195, 0.0012), (0.0195, 0.0)], BL, seg=32); r.rotation_euler = (math.pi / 2, 0, 0); r.location = (x, -0.0088, z); P.append(r)
                for s in (-1, 1): h = torno(n + "_agujero", [(0, 0), (0.0025, 0), (0.0025, 0.0004), (0, 0.0004)], OS, seg=12); h.rotation_euler = (math.pi / 2, 0, 0); h.location = (x + s * 0.0095, -0.0099, z); P.append(h)
    elif q == "termostato":
        w, h = min(0.16, max(0.08, an)) / 2, min(0.16, max(0.075, al)) / 2; P += [caja(n + "_caja", u - w, u + w, -0.024, 0.0, z - h, z + h, BL, bev=0.005), caja(n + "_pantalla", u - 0.6 * w, u + 0.6 * w, -0.0248, -0.023, z - 0.1 * h, z + 0.62 * h, mat("pantalla_termostato", (126, 136, 128), rough=0.15, coat=0.6), bev=0.001)]
    elif q == "reloj":
        r = min(0.32, max(0.08, (an + al) / 4)); a = torno(n + "_aro", [(r, 0), (r, 0.03), (r - 0.012, 0.036), (r - 0.016, 0.02), (0, 0.02)], mat(n + "_aro", d["color"], rough=0.35, coat=0.2), seg=64); a.rotation_euler = (math.pi / 2, 0, 0); a.location = (u, 0, z); P.append(a); N = 48; k = r - 0.016
        vs = [(u + k * math.cos(2 * math.pi * i / N), -0.0212, z + k * math.sin(2 * math.pi * i / N)) for i in range(N)]; P.append(malla(n + "_esfera", vs, [tuple(range(N))[::-1]], [mat(n + "_esfera", d["color"], img=d.get("img"), uv=True, rough=0.2, coat=0.5)], suave=False, uvs=[(0.5 + 0.46 * math.cos(2 * math.pi * i / N), 0.5 + 0.46 * math.sin(2 * math.pi * i / N)) for i in range(N)][::-1]))
    elif q == "rejilla":
        w, h = an / 2, al / 2; P.append(caja(n + "_marco", u - w, u + w, -0.008, 0.0, z - h, z + h, BL, bev=0.002)); k = max(3, int(al / 0.022))
        for i in range(k): y = z - h * 0.84 + 1.68 * h * i / (k - 1); c = caja(n + "_lama", u - w * 0.88, u + w * 0.88, -0.013, -0.007, y - 0.0055, y + 0.0055, BL, bev=0.001); P.append(c)
    else:                                                                     # aplique, encendido
        k = d.get("clase", "cilindro"); ME = mat(n + "_metal", d["color"], rough=0.35, coat=0.2) if min(d["color"]) > 150 or max(d["color"]) < 80 else mat("acero_aplique", (190, 190, 192), metal=1.0, rough=0.3); si = d.get("encendido", True); LU = mat("bombilla_aplique" if si else "bombilla_apagada", (255, 236, 205), rough=0.5); b = next((x for x in LU.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)
        if b and "Emission Strength" in b.inputs: b.inputs["Emission Color"].default_value = (1.0, 0.82, 0.58, 1); b.inputs["Emission Strength"].default_value = 6.0 if si else 0.0
        w, h = min(0.16, max(0.05, an)) / 2, min(0.34, max(0.09, al)) / 2
        if k == "pantalla": P += [loft(n + "_pantalla", [(z - 0.6 * h, u, -0.10, 0.085, 0.085, 2.0), (z + 0.9 * h, u, -0.10, 0.055, 0.055, 2.0)], mat(n + "_tela", d["color"] if min(d["color"]) > 120 or d.get("oscura") else (232, 220, 196), rough=0.9, sheen=0.3), seg=48, tapa_abajo=False, tapa_arriba=False), cil(n + "_brazo", (u, 0.0, z - 0.7 * h), (u, -0.10, z - 0.7 * h), 0.007, ME), cil(n + "_vela", (u, -0.10, z - 0.7 * h), (u, -0.10, z), 0.010, LU), caja(n + "_base", u - 0.035, u + 0.035, -0.012, 0.0, z - 1.1 * h, z - 0.2 * h, ME, bev=0.004)]
        elif k == "candelabro":                                               # (24 dic) de latón, con dos brazos y sus velas
            LA = mat("laton_aplique", (196, 156, 88), metal=1.0, rough=0.26); a = torno(n + "_escudo", [(0, 0), (0.040, 0), (0.036, 0.010), (0.018, 0.016), (0, 0.018)], LA, seg=40); a.rotation_euler = (math.pi / 2, 0, 0); a.scale = (1, 1.5, 1); a.location = (u, 0, z - 0.03); P.append(a); ab = max(0.075, min(0.15, 0.42 * an))
            for s in (-1, 1):
                x, y = u + s * ab, -0.095; Q = [(u, -0.012, z - 0.03), (u + s * 0.25 * ab, -0.050, z - 0.075), (u + s * 0.65 * ab, -0.085, z - 0.080), (u + s * 0.95 * ab, y, z - 0.045), (x, y, z - 0.012)]; P += [_tubo(n + "_brazo", Q, 0.0048, LA, cerrado=False), torno(n + "_plato", [(0, 0), (0.010, 0.001), (0.024, 0.008), (0.022, 0.010), (0, 0.006)], LA, c=(x, y, z - 0.014), seg=28), cil(n + "_vela", (x, y, z - 0.008), (x, y, z + 0.062), 0.0095, mat("vela_aplique", (240, 230, 206), rough=0.5), seg=20)]
                P.append(torno(n + "_llama", [(0, 0), (0.007, 0.004), (0.011, 0.016), (0.008, 0.032), (0.0015, 0.046), (0, 0.047)], LU, c=(x, y, z + 0.062), seg=20))
        elif k == "globo": P += [esferas(n + "_globo", [(u, -0.11, z, 1.0)], max(0.05, min(0.11, w)), LU, seg=28), cil(n + "_brazo", (u, 0.0, z), (u, -0.06, z), 0.012, ME), caja(n + "_base", u - 0.045, u + 0.045, -0.014, 0.0, z - 0.045, z + 0.045, ME, bev=0.006)]
        else:
            w = max(w, 0.035)
            if k == "placa": P.append(caja(n + "_cuerpo", u - w, u + w, -0.055, -0.012, z - h, z + h, ME, bev=0.004))
            else: P.append(torno(n + "_cuerpo", [(w * 0.92, -h), (w, -h), (w, h), (w * 0.92, h), (w * 0.92, -h)], ME, c=(u, -0.035 - w, z), seg=48))
            y = -0.035 - (w if k != "placa" else 0.0); P += [caja(n + "_base", u - 0.03, u + 0.03, -0.035, 0.0, z - 0.03, z + 0.03, ME, bev=0.003)] + [torno(n + "_luz", [(0, 0), (w * 0.85, 0), (w * 0.85, 0.002), (0, 0.002)], LU, c=(u, y, z + s * (h - 0.012)), seg=32) for s in (-1, 1)] + ([] if not si else [_haz(f"{n}_{s}", u, y, z + s * (h + 0.004), s, 22.0) for s in (-1, 1)] if d.get("haz") == "doble" else [_luz(f"{n}_{s}", u, y - 0.01, z + s * (h + 0.05), 3.0, r=0.03) for s in (-1, 1)]); return P
        if si: P.append(_luz(n, u, -0.13, z + 0.03, 4.0, r=0.05))
    return P


def escalera_segun(o, ex, ey, z0, z1, H):
    """(24 dic) según lo que se ve: abierta (peldaños sin tabica entre dos zancas), de madera, enmoquetada o de piedra (la de siempre), con su barandilla de balaustres, lamas, barras o cristal"""
    k = o.get("clase"); bar = o.get("baranda")
    if k in (None, "piedra") and bar in (None, "balaustres"): return escalera_pro(o, ex, ey, z0, z1, H)
    nm = f"obj{o['id']}"; col = o.get("color_huella") or o["color"]; larg_x = ex >= ey; Lp = 2 * max(ex, ey); an = min(ex, ey); sube = o.get("sube", 1); n = max(3, round((z1 - z0) / 0.180)); T_ = (z1 - z0) / n; HU = Lp / n; P = []
    MA = mat(nm + "_moqueta", col, rough=1.0, sheen=0.4, pbr="tela_cojin", pbr_color=True, pbr_tile=0.25, pbr_normal=1.0) if k == "moqueta" else mat(nm + "_piedra", col, rough=0.25, coat=0.3) if k == "piedra" else acabado(nm + "_mad", col, madera=True); YE = mat("yeso_escalera", (230, 227, 220), rough=0.8, pbr="yeso", pbr_tile=0.8, pbr_normal=0.3); XY = lambda a, b: ((-a if sube < 0 else a), b) if larg_x else (b, (-a if sube < 0 else a))
    def B(q, a0, a1, b0, b1, za, zb, m, bev=0.0): (x0, y0), (x1, y1) = XY(a0, b0), XY(a1, b1); return caja(q, min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), za, zb, m, bev=bev)
    def liston(q, p0, p1, b, alto, grueso, m):                                # tabla inclinada entre dos puntos (a, z), de canto
        (a0, h0), (a1, h1) = p0, p1; vs = [(*XY(a, b + s * grueso / 2), z + d) for s in (-1, 1) for a, z in ((a0, h0), (a1, h1)) for d in (-alto / 2, alto / 2)]; ob = malla(q, vs, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3), (0, 2, 6, 4)], [m], suave=False); bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free(); return ob
    for j in range(n):
        a, z = -Lp / 2 + HU * j, z0 + T_ * (j + 1)
        if k == "abierta": P.append(B(f"{nm}_huella{j}", a - 0.03, a + HU + 0.02, -an + 0.045, an - 0.045, z - 0.042, z, MA, bev=0.006))
        else: P += [B(f"{nm}_masa{j}", a + 0.02 if j else a, min(Lp / 2, a + HU + 0.02), -an, an, z0, z - 0.03, YE), B(f"{nm}_huella{j}", a - (0.028 if k == "moqueta" else 0.022), a + HU + 0.02, -an, an + 0.01, z - 0.032, z, MA, bev=0.012 if k == "moqueta" else 0.006), B(f"{nm}_tabica{j}", a, a + 0.02, -an, an, z - T_, z - 0.03, MA if k == "moqueta" else (YE if o.get("tabica_clara") else MA))]
    lin = lambda a: z0 + T_ * (a + Lp / 2) / HU + T_
    if k == "abierta":
        for s in (-1, 1): P.append(liston(nm + "_zanca", (-Lp / 2, z0 + 0.09), (Lp / 2, z1 - 0.06), s * (an - 0.024), 0.27, 0.046, MA))
    la = o.get("barandilla")
    if la:
        b = la * (an - (0.024 if k == "abierta" else 0.05)); a0, a1 = -Lp / 2 + 0.05, Lp / 2 - 0.05; MB = MA if k == "abierta" or bar == "lamas" else mat("barandilla", (236, 232, 220), rough=0.35); top = lambda a: min(lin(a) + 0.92, H - 0.04); a1 = min(a1, a0 + max(0.5, (H - 0.04 - 0.92 - lin(a0)) / (T_ / HU)))
        P.append(B(nm + "_poste", a0 - 0.045, a0 + 0.045, b - 0.045, b + 0.045, z0, top(a0) + 0.08, MB, bev=0.006)); P.append(B(nm + "_poste2", a1 - 0.04, a1 + 0.04, b - 0.04, b + 0.04, max(z0, lin(a1) - 0.25), top(a1) + 0.06, MB, bev=0.006))
        P.append(liston(nm + "_pasamanos", (a0, top(a0)), (a1, top(a1)), b, 0.055, 0.070, MB))
        if bar == "cristal": V_ = mat("vidrio_baranda", (228, 238, 238), rough=0.02, transm=1.0); P.append(liston(nm + "_cristal", (a0 + 0.06, lin(a0) + 0.48), (a1 - 0.06, lin(a1) + 0.48), b, 0.74, 0.010, V_))
        elif bar == "lamas" or k == "abierta": P += [liston(f"{nm}_lama{i}", (a0, lin(a0) + h), (a1, lin(a1) + h), b, 0.095, 0.022, MB) for i, h in enumerate((0.18, 0.40, 0.62))]
        else:
            ME = mat("metal_baranda", (30, 30, 32), rough=0.4, coat=0.2) if bar == "barras" else MB; a = a0 + 0.12
            while a < a1 - 0.05: P.append(cil(nm + "_barrote", (*XY(a, b), lin(a) + 0.02), (*XY(a, b), top(a) - 0.02), 0.007 if bar == "barras" else 0.015, ME, seg=12)); a += 0.115
    return P
