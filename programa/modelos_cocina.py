# (24 dic) Cosas de cocina con volumen (lo carga constructor_blender.py con exec): campanas extractoras de varias formas y placa de gas con sus parrillas. −y = hacia la habitación
def _tronco(n, a, b, m, bev=0.0):
    """tronco de pirámide entre dos rectángulos a y b = (x0, x1, y0, y1, z)"""
    vs = [(x, y, q[4]) for q in (a, b) for x, y in ((q[0], q[2]), (q[1], q[2]), (q[1], q[3]), (q[0], q[3]))]; o = malla(n, vs, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], [m], suave=False)
    if bev: q = o.modifiers.new("b", "BEVEL"); q.width = bev; q.segments = 2
    return o


def campana_pro(o, ex, ey, z0, z1):
    """o["campana"]: piramide (la de acero de siempre, con su chimenea), cristal (visera de vidrio curvo), inclinada (panel de vidrio negro), caja (recta) o visera (fina, debajo de un armario)"""
    nm = f"obj{o['id']}"; fr = o.get("frente", "y0"); W, F = medidas_frente(fr, ex, ey); q = o.get("campana", "piramide"); c = o.get("color") or [180, 180, 180]; H_ = z1 - z0
    ACE = mat("acero_campana", (178, 179, 180), metal=1.0, rough=0.30); NEG = mat("negro_campana", (20, 20, 22), rough=0.35, coat=0.3); BL = mat("blanco_campana", (236, 236, 233), rough=0.35, coat=0.3); CU = dict(acero=ACE, blanco=BL, negro=NEG).get(o.get("acabado_campana")) or (NEG if max(c[:3]) < 70 else BL if min(c[:3]) > 215 else ACE)
    FI = mat("filtro_campana", (128, 129, 131), metal=1.0, rough=0.42); P = []; wc, fc = min(0.13, 0.4 * W), min(0.12, 0.45 * F); yb = F
    def filtros(z, x0, x1, y0, y1):                                           # rejillas de aluminio y dos bombillas por debajo
        n_ = 2 if x1 - x0 < 0.75 else 3; an = (x1 - x0) / n_
        for k in range(n_):
            a, b = x0 + k * an + 0.008, x0 + (k + 1) * an - 0.008; P.append(caja(nm + "_filtro", a, b, y0 + 0.07, y1 - 0.02, z - 0.003, z + 0.004, FI, bev=0.002)); m_ = 9
            for j in range(m_): y = y0 + 0.085 + (y1 - y0 - 0.12) * j / (m_ - 1); P.append(caja(nm + "_lama", a + 0.01, b - 0.01, y - 0.004, y + 0.004, z - 0.007, z - 0.002, FI, bev=0.001))
        for x in (x0 + 0.13, x1 - 0.13): P.append(torno(nm + "_bombilla", [(0, 0), (0.024, 0), (0.027, 0.004), (0, 0.004)], mat("bombilla_campana", (255, 244, 224), rough=0.4), c=(x, y0 + 0.035, z - 0.005), seg=24))
    if q == "visera":
        P += [caja(nm + "_cuerpo", -W, W, -F + 0.02, F, z0, z0 + 0.035, CU, bev=0.003), caja(nm + "_frente", -W, W, -F, -F + 0.022, z0 - 0.004, z0 + 0.040, ACE, bev=0.003)]; filtros(z0, -W, W, -F, F); return enmarcar(P, fr)
    if q == "inclinada":
        t = math.radians(38); L = min(0.46, 0.8 * H_); V_ = mat("cristal_negro", (12, 12, 14), rough=0.06, coat=1.0); y0_, y1_ = -F, -F + L * math.sin(t); zz = z0 + L * math.cos(t); g_ = 0.016
        P.append(malla(nm + "_panel", [(-W, y0_, z0), (W, y0_, z0), (W, y1_, zz), (-W, y1_, zz), (-W, y0_ + g_, z0 - 0.004), (W, y0_ + g_, z0 - 0.004), (W, y1_ + g_, zz - 0.004), (-W, y1_ + g_, zz - 0.004)], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], [V_], suave=False))
        P += [_tronco(nm + "_cuerpo", (-W * 0.86, W * 0.86, y0_ + 0.05, yb, z0 + 0.03), (-W * 0.86, W * 0.86, y1_ + 0.03, yb, zz - 0.02), NEG), caja(nm + "_chimenea", -wc, wc, yb - 2 * fc, yb, zz - 0.03, z1, NEG, bev=0.003)]; return enmarcar(P, fr)
    if q == "caja":
        P += [caja(nm + "_cuerpo", -W, W, -F, F, z0, z0 + 0.085, CU, bev=0.003), caja(nm + "_chimenea", -wc - 0.03, wc + 0.03, yb - 2 * fc - 0.04, yb, z0 + 0.083, z1, CU, bev=0.003)]; filtros(z0, -W + 0.02, W - 0.02, -F, F)
    elif q == "cristal":
        V_ = mat("vidrio_campana", (222, 236, 236), rough=0.02, transm=1.0); n_ = 28; vs, fs = [], []; g_ = 0.007
        for i in range(n_ + 1):                                               # el cristal cae en curva hacia los lados y sale redondeado por delante
            u = -1 + 2 * i / n_; x = u * W; z = z0 + 0.055 - 0.055 * abs(u) ** 2.2; yf = -F + 0.07 * abs(u) ** 2.5
            vs += [(x, yf, z), (x, yb - 0.02, z), (x, yb - 0.02, z + g_), (x, yf, z + g_)]
        for i in range(n_): a = 4 * i; fs += [(a + r, a + 4 + r, a + 4 + (r + 1) % 4, a + (r + 1) % 4) for r in range(4)]
        fs += [(0, 1, 2, 3), tuple(4 * n_ + r for r in (3, 2, 1, 0))]; ob = malla(nm + "_cristal", vs, fs, [V_], suave=False); bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free(); P.append(ob)
        w2 = 0.62 * W; P += [caja(nm + "_cuerpo", -w2, w2, -F + 0.13, F, z0 - 0.012, z0 + 0.050, CU, bev=0.004), _tronco(nm + "_cuello", (-w2 * 0.8, w2 * 0.8, -F + 0.20, yb, z0 + 0.06), (-wc, wc, yb - 2 * fc, yb, z0 + 0.17), CU, 0.003), caja(nm + "_chimenea", -wc, wc, yb - 2 * fc, yb, z0 + 0.168, z1, CU, bev=0.002)]; filtros(z0 - 0.012, -w2 + 0.01, w2 - 0.01, -F + 0.13, F)
        for k in range(4): x = -0.045 + 0.03 * k; b_ = torno(nm + "_boton", [(0, 0), (0.007, 0), (0.007, 0.003), (0, 0.003)], NEG, seg=16); b_.rotation_euler = (math.pi / 2, 0, 0); b_.location = (x, -F + 0.13, z0 + 0.018); P.append(b_)
        return enmarcar(P, fr)
    else:
        zl, zp = z0 + 0.055, z0 + 0.055 + min(0.26, 0.45 * H_)
        P += [caja(nm + "_canto", -W, W, -F, F, z0, zl, CU, bev=0.003), _tronco(nm + "_piramide", (-W, W, -F, yb, zl - 0.001), (-wc, wc, yb - 2 * fc, yb, zp), CU, 0.002), caja(nm + "_chimenea", -wc + 0.001, wc - 0.001, yb - 2 * fc + 0.001, yb, zp - 0.004, z1, CU, bev=0.002)]; filtros(z0, -W + 0.02, W - 0.02, -F, F)
    for k in range(4): x = -0.045 + 0.03 * k; b_ = torno(nm + "_boton", [(0, 0), (0.007, 0), (0.007, 0.003), (0, 0.003)], NEG if CU is not NEG else ACE, seg=16); b_.rotation_euler = (math.pi / 2, 0, 0); b_.location = (x, -F, z0 + (0.028 if q != "caja" else 0.042)); P.append(b_)
    return enmarcar(P, fr)


def placa_gas(n, q, z):
    """placa de gas de acero: quemadores, parrillas de hierro y mandos. q: dict(u0, u1, d0, d1) en la pared (−y hacia la habitación)"""
    ACE = mat("acero_placa", (186, 187, 188), metal=1.0, rough=0.26) if q.get("clase") != "gas_negra" else mat("cristal_negro", (12, 12, 14), rough=0.06, coat=1.0); HI = mat("hierro_parrilla", (22, 22, 23), rough=0.62); QU = mat("quemador", (60, 60, 62), metal=0.8, rough=0.45); CR = mat("tirador_metal", (186, 184, 180), metal=1.0, rough=0.28)
    x0, x1, y0, y1 = q["u0"], q["u1"], -q["d1"], -q["d0"]; P = [caja(n + "_bandeja", x0, x1, y0, y1, z, z + 0.007, ACE, bev=0.003)]; W, F = x1 - x0, y1 - y0; cinco = W > 0.66
    lat = 0.0 if cinco else 0.085; X = (x0 + 0.26 * (W - lat), x0 + 0.74 * (W - lat)) if not cinco else (x0 + 0.19 * W, x0 + 0.81 * W); Y = (y0 + 0.27 * F + (0.05 if cinco else 0), y0 + 0.75 * F); Q = [(x, y, r) for (x, y), r in zip([(a, b) for a in X for b in Y], (0.030, 0.042, 0.036, 0.024))] + ([((x0 + x1) / 2, (Y[0] + Y[1]) / 2, 0.055)] if cinco else [])
    for x, y, r in Q: P += [torno(n + "_quemador", [(0, 0), (r * 1.25, 0), (r * 1.18, 0.010), (r, 0.013), (0, 0.013)], QU, c=(x, y, z + 0.006), seg=36), torno(n + "_tapa", [(0, 0), (r * 0.92, 0), (r * 0.92, 0.006), (r * 0.80, 0.009), (0, 0.009)], HI, c=(x, y, z + 0.018), seg=36)]
    zg = z + 0.040; b_ = 0.0055; G = [(X[0] - 0.115, X[0] + 0.115), (X[1] - 0.115, X[1] + 0.115)] + ([((x0 + x1) / 2 - 0.09, (x0 + x1) / 2 + 0.09)] if cinco else [])
    for a, b in G:                                                            # cada parrilla: marco, patas y dedos hacia cada fuego
        a, b = max(a, x0 + 0.02), min(b, x1 - 0.02); c0, c1 = Y[0] - 0.115, min(y1 - 0.02, Y[1] + 0.105); c0 = max(c0, y0 + 0.015); cm = (a + b) / 2
        P += [caja(n + "_parrilla", *s_, zg - b_, zg + b_, HI, bev=0.002) for s_ in ((a, b, c0, c0 + 2 * b_), (a, b, c1 - 2 * b_, c1), (a, a + 2 * b_, c0, c1), (b - 2 * b_, b, c0, c1), (a, b, (c0 + c1) / 2 - b_, (c0 + c1) / 2 + b_))]
        P += [caja(n + "_pie", px - b_, px + b_, py - b_, py + b_, z + 0.006, zg, HI) for px in (a + b_, b - b_) for py in (c0 + b_, c1 - b_)]
        for y in ((Y[0] + Y[1]) / 2,) if cinco and abs(cm - (x0 + x1) / 2) < 0.01 else Y:
            for s_ in ((a, cm - 0.028, y - b_, y + b_), (cm + 0.028, b, y - b_, y + b_), (cm - b_, cm + b_, y - 0.10, y - 0.028), (cm - b_, cm + b_, y + 0.028, y + 0.10)): P.append(caja(n + "_dedo", *s_, zg - b_, zg + b_, HI, bev=0.002))
    M_ = [((x0 + x1) / 2 + (k - (len(Q) - 1) / 2) * 0.062, y0 + 0.045) for k in range(len(Q))] if cinco else [(x1 - 0.045, y0 + 0.10 + k * 0.075) for k in range(len(Q))]
    for x, y in M_: P.append(torno(n + "_mando", [(0, 0), (0.019, 0), (0.018, 0.016), (0.012, 0.022), (0, 0.022)], CR if q.get("clase") != "gas_negra" else HI, c=(x, y, z + 0.006), seg=28))
    return P


def foco_bajo_mueble(n, q):
    """(26 dic) el foco redondo pegado debajo de un armario alto: alumbra la encimera y deja su mancha de luz en la pared. q: dict(x, y, z, color)"""
    c = tuple(q["color"]); z = q["z"]; AR = mat("aro_foco_mueble", (196, 197, 198), metal=1.0, rough=0.3); LE = mat(n + "_led", [int(255 * v) for v in c], emit=9.0, rough=0.5)
    P = [torno(n + "_aro", [(0.026, 0), (0.034, 0), (0.034, -0.007), (0.026, -0.009), (0.026, 0)], AR, c=(q["x"], q["y"], z), seg=40), torno(n + "_vidrio", [(0.026, -0.005), (0.001, -0.005)], LE, c=(q["x"], q["y"], z), seg=32)]
    l = bpy.data.lights.new(n + "_luz", "SPOT"); l.energy = 9.0; l.color = c; l.spot_size = math.radians(150); l.spot_blend = 0.9; l.shadow_soft_size = 0.025; o = link(bpy.data.objects.new(n + "_luz", l)); o.location = (q["x"], q["y"], z - 0.014); return P


def salpicadero(n, q):
    """(26 dic) la plancha de detrás de la placa: acero cepillado de pie, o cristal de color. Marco de pared: x a lo largo, −y hacia la habitación"""
    if q["que"] == "cristal": m = mat(n, alb(q.get("color") or [205, 208, 206]), rough=0.05, coat=1.0)
    else:
        m = mat(n, (176, 177, 178), metal=1.0, rough=0.34); nt = m.node_tree; b = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")      # el cepillado: rayitas finas de pie, que estiran los reflejos a lo alto
        if "Anisotropic" in b.inputs: b.inputs["Anisotropic"].default_value = 0.75
        tc, mp, no, ra = (nt.nodes.new(x) for x in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeMapRange")); mp.inputs["Scale"].default_value = (900.0, 1.0, 1.1); no.inputs["Scale"].default_value = 1.0; no.inputs["Detail"].default_value = 3.0; nt.links.new(tc.outputs["Object"], mp.inputs[0]); nt.links.new(mp.outputs[0], no.inputs["Vector"]); ra.inputs["To Min"].default_value = 0.29; ra.inputs["To Max"].default_value = 0.37; nt.links.new(no.outputs[0], ra.inputs["Value"]); nt.links.new(ra.outputs[0], b.inputs["Roughness"])
    return [caja(n, q["u0"], q["u1"], -0.006, 0.0, q["z0"], q["z1"], m, bev=0.0015)]
