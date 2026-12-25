# (24 dic) Sillones sueltos. Se dibujaban como un sofá corto, siempre un cubo con brazos gordos; una butaca fina de patas de madera, una orejera o una de madera curvada no se parecían en nada. Lo carga
# constructor_blender.py con exec. o["sillon_clase"]: curvo, orejero, barril, madera, laminado (sin clase, o "cubo": el de siempre).
# Todos se hacen con u = metros desde la trasera hacia el frente, y luego se giran hacia donde mire el respaldo (o["respaldo"]).
def _ejes_sillon(o, ey):
    sg = o.get("respaldo", 1); return (lambda u: ey - u) if sg > 0 else (lambda u: u - ey)


def _perfil_u(n, x0, x1, pts, Yu, m, r=0.02, suave=True):
    """un panel con la silueta pts [(u, z)] vista de lado y el grosor de x0 a x1, con los cantos redondeados"""
    me = bpy.data.meshes.new(n); bm = bmesh.new(); A = [bm.verts.new((x0, Yu(u), z)) for u, z in pts]; B = [bm.verts.new((x1, Yu(u), z)) for u, z in pts]; N = len(pts); bm.faces.new(A); bm.faces.new(B[::-1])
    for i in range(N): j = (i + 1) % N; bm.faces.new((A[j], A[i], B[i], B[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); o = link(bpy.data.objects.new(n, me)); me.materials.append(m); b = o.modifiers.new("b", "BEVEL"); b.width = min(r, abs(x1 - x0) * 0.48); b.segments = 5; b.limit_method = "ANGLE"; b.angle_limit = math.radians(50)
    if suave:
        for p in me.polygons: p.use_smooth = True
        o.modifiers.new("w", "WEIGHTED_NORMAL")
    return o


def _suave(P, k=8):
    """curva que pasa por los puntos (Catmull-Rom)"""
    V = [Vector((*p, 0)) if len(p) == 2 else Vector(p) for p in P]; L = []
    for a in range(len(V) - 1):
        p0, p1, p2, p3 = V[max(0, a - 1)], V[a], V[a + 1], V[min(len(V) - 1, a + 2)]
        for i in range(k): t = i / k; L.append(0.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    return [tuple(q[: len(P[0])]) for q in L + [V[-1]]]


def _cinta(n, pts, Yu, x0, x1, g, m, r=None, abomba=0.0):
    """un listón o una colchoneta que sigue la curva pts [(u, z)], de grosor g y de x0 a x1, con los cantos redondos"""
    r = min(g / 2, r if r is not None else g / 2); N = len(pts); vs, fs = [], []; cx, w = (x0 + x1) / 2, (x1 - x0) / 2; sec = []
    for sx_, sz_, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for k in range(5): a = math.radians(a0 + 22.5 * k); sec.append((sx_ * (w - r) + r * math.cos(a), sz_ * (g / 2 - r) + r * math.sin(a)))
    nx = 9; cara = lambda lado: [(-lado * (w - r) * (1 - 2 * (i + 1) / (nx + 1)), lado) for i in range(nx)]
    S = sec[:5] + [(-x if False else (w - r) * (1 - 2 * (i + 1) / (nx + 1)), g / 2) for i, x in enumerate(range(nx))] + sec[5:15] + [(-(w - r) * (1 - 2 * (i + 1) / (nx + 1)), -g / 2) for i in range(nx)] + sec[15:]; M_ = len(S)
    for i, (u, z) in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(N - 1, i + 1)]; d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1; tu, tz = (b[0] - a[0]) / d, (b[1] - a[1]) / d; nu_, nz_ = -tz, tu; e_ = min(1.0, i / 2.0, (N - 1 - i) / 2.0); fin = 0.35 + 0.65 * math.sin(math.pi / 2 * e_) if abomba else 1.0
        for x, h in S: h_ = (h + (abomba * (1 - (x / w) ** 4) * (1 if h > 0 else 0.25) * (1 if h >= 0 else -1) if abs(h) > g / 2 - 1e-6 else 0)) * fin; vs.append((cx + x, Yu(u + nu_ * h_), z + nz_ * h_))
    for i in range(N - 1):
        for k in range(M_): q = (i * M_ + k, i * M_ + (k + 1) % M_, (i + 1) * M_ + (k + 1) % M_, (i + 1) * M_ + k); fs.append(q)
    fs += [tuple(range(M_)), tuple(range((N - 1) * M_, N * M_))[::-1]]; o = malla(n, vs, fs, [m], suave=True); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o


def _inclinado(P, Yu, u, z, grados):
    """gira unas piezas hacia atrás alrededor del punto (u, z)"""
    sg = 1 if Yu(0) > Yu(1) else -1; bpy.context.view_layer.update(); c = Vector((0, Yu(u), z)); T_ = Matrix.Translation(c) @ Matrix.Rotation(math.radians(-grados * sg), 4, "X") @ Matrix.Translation(-c)
    for p in P: p.matrix_world = T_ @ p.matrix_world
    return P


def _telas_sillon(o, nm):
    cols = o.get("colores") or [o["color"]]; te = o.get("tela"); c = o.get("color_tela") or cols[0]
    if o.get("material") == "piel": return piel(f"{nm}_piel", c, brillo=o.get("brillo", 0.4))
    return mat(f"{nm}_tela", c, img=te["img"], tile=(te["m"], te["m"]), rough=0.9, sheen=0.5, tint=tinte_lineal(c, te["color"], 1.0), pbr="tela_sofa", pbr_tile=0.35, pbr_normal=0.6) if te else mat(f"{nm}_tela", c, rough=0.9, sheen=0.6, pbr="tela_sofa", pbr_color=True, pbr_tile=0.35, pbr_normal=0.8)


def _pata_conica(n, x, u, Yu, z0, zb, m, dx=0.0, du=0.0, a=0.024, b=0.015): return loft(n, [(z0, x + dx, Yu(u + du), b, b, 6), (zb + 0.012, x, Yu(u), a, a, 6)], m, seg=24, exp=6)


def sillon_curvo(o, ex, ey, z0, z1):
    """butaca fina: respaldo alto, brazos delgados que caen en curva por delante y patas cónicas de madera"""
    nm = f"obj{o['id']}"; T = _telas_sillon(o, nm); Yu = _ejes_sillon(o, ey); MA = acabado(nm + "_patas", o.get("color_patas") or (128, 78, 44), madera=True); w = min(ex, 0.385); D = min(2 * ey, 0.86); H = min(z0 + 1.02, max(z1, z0 + 0.84)); zb = z0 + 0.125; ab = 0.082; f = w - ab; P = []
    for sx in (-1, 1):
        P += [_pata_conica(nm + "_pata", sx * (w - 0.055), D - 0.075, Yu, z0, zb, MA, sx * 0.008, 0.012), _pata_conica(nm + "_pata", sx * (w - 0.075), 0.085, Yu, z0, zb, MA, sx * 0.004, -0.035)]
        L = _suave([(0.075, z0 + 0.585), (0.22, z0 + 0.605), (0.40, z0 + 0.600), (D - 0.22, z0 + 0.580), (D - 0.115, z0 + 0.545), (D - 0.045, z0 + 0.480), (D - 0.018, z0 + 0.38), (D - 0.012, z0 + 0.25), (D - 0.03, zb)], 6); P.append(_perfil_u(nm + "_brazo", sx * (w - ab), sx * w, [(0.06, zb)] + L, Yu, T, 0.030))
    P.append(blando_pro(nm + "_faldon", -f - 0.01, f + 0.01, *sorted((Yu(0.06), Yu(D - 0.035))), zb + 0.004, z0 + 0.30, T, 0.018, 0.0008))
    P += cojin_cosido(nm + "_asiento", -f + 0.003, f - 0.003, *sorted((Yu(0.16), Yu(D - 0.012))), z0 + 0.292, z0 + 0.425, T, 0.05, 0.026, 0.010, None, 0.003, o["id"])
    hr = H - z0 - 0.33; q = cojin_cosido(nm + "_respaldo", -f + 0.002, f - 0.002, -hr / 2, hr / 2, -0.062, 0.062, T, 0.055, 0.022, 0.016, None, 0.003, o["id"] + 5); bpy.context.view_layer.update(); sg = 1 if Yu(0) > Yu(1) else -1
    T_ = Matrix.Translation((0, Yu(0.125), z0 + 0.33 + hr / 2)) @ Matrix.Rotation(math.radians(-11 * sg), 4, "X") @ Matrix.Rotation(math.radians(90 * sg), 4, "X")
    for p in q: p.matrix_world = T_ @ p.matrix_world
    return P + q


def sillon_orejero(o, ex, ey, z0, z1):
    """orejera: respaldo muy alto con orejas a los lados, brazos de rollo y patas"""
    nm = f"obj{o['id']}"; T = _telas_sillon(o, nm); Yu = _ejes_sillon(o, ey); MA = acabado(nm + "_patas", o.get("color_patas") or (72, 44, 28), madera=True); w = min(ex, 0.42); D = min(2 * ey, 0.90); H = min(z0 + 1.16, max(z1, z0 + 0.98)); zb = z0 + 0.15; ab = 0.115; f = w - ab; P = []; VI = mat(nm + "_vivo", [int(v * 0.9) for v in (o.get("colores") or [o["color"]])[0]], rough=0.9)
    for sx in (-1, 1): P += [torno(nm + "_pata", [(0, 0.17), (0.030, 0.17), (0.031, 0.13), (0.022, 0.115), (0.029, 0.09), (0.026, 0.05), (0.016, 0.02), (0.019, 0.008), (0.017, 0), (0, 0)], MA, c=(sx * (w - 0.065), Yu(D - 0.09), z0), seg=24), _pata_conica(nm + "_pata", sx * (w - 0.075), 0.09, Yu, z0, zb, MA, 0.0, -0.05)]
    for sx in (-1, 1): P += _brazo_perfil(nm + "_brazo", sx, w, ab, *sorted((Yu(0.12), Yu(D - 0.10))), zb, z0 + 0.63, T, VI, "rollo", 1 if Yu(1) > Yu(0) else -1)
    P.append(blando_pro(nm + "_faldon", -w + 0.05, w - 0.05, *sorted((Yu(0.05), Yu(D - 0.05))), zb, z0 + 0.33, T, 0.02, 0.0008)); P += cojin_cosido(nm + "_asiento", -f + 0.004, f - 0.004, *sorted((Yu(0.17), Yu(D - 0.02))), z0 + 0.325, z0 + 0.465, T, 0.05, 0.03, 0.010, VI, 0.003, o["id"])
    R = [_perfil_u(nm + "_respaldo", -w + 0.055, w - 0.055, _suave([(0.17, z0 + 0.30), (0.185, z0 + 0.62), (0.175, z0 + 0.86), (0.145, H - 0.035), (0.085, H), (0.030, H - 0.03), (0.015, H - 0.12), (0.03, z0 + 0.60), (0.04, z0 + 0.30)], 6), Yu, T, 0.05)]      # el respaldo, algo grueso en los riñones
    for sx in (-1, 1):                                                        # las orejas
        q = _perfil_u(nm + "_oreja", sx * (w - 0.105), sx * (w - 0.035), _suave([(0.05, z0 + 0.50), (0.03, z0 + 0.80), (0.05, H - 0.03), (0.13, H - 0.012), (0.23, H - 0.075), (0.285, H - 0.20), (0.275, z0 + 0.76), (0.235, z0 + 0.64), (0.24, z0 + 0.55), (0.20, z0 + 0.50)], 6), Yu, T, 0.028); R.append(q)
    return P + _inclinado(R, Yu, 0.10, z0 + 0.34, 5)


def sillon_barril(o, ex, ey, z0, z1):
    """redondo: el respaldo y los brazos son una sola pieza que da la vuelta"""
    nm = f"obj{o['id']}"; T = _telas_sillon(o, nm); Yu = _ejes_sillon(o, ey); MA = acabado(nm + "_patas", o.get("color_patas") or (60, 42, 30), madera=True); w = min(ex, 0.43); D = min(2 * ey, 0.84); g = 0.105; H = min(z0 + 0.88, max(z1, z0 + 0.68)); hb = min(H - 0.06, z0 + 0.64); zb = z0 + 0.10; a, b = w - g / 2, 0.46 * D; C = []
    for k in range(5): C.append((-a, D - 0.07 - (D - 0.07 - b) * k / 5))
    for k in range(33): t = math.pi * k / 32; C.append((-a * math.cos(t), b - (b - g / 2) * math.sin(t)))
    for k in range(1, 6): C.append((a, b + (D - 0.07 - b) * k / 5))
    ac = [0.0]
    for p, q in zip(C, C[1:]): ac.append(ac[-1] + math.dist(p, q))
    vs, fs = [], []; NS = 24; N = len(C); E_ = [0.10, 0.62, 0.90, 1.0] + [1.0] * (N - 8) + [1.0, 0.90, 0.62, 0.10]
    for i, (x, u) in enumerate(C):
        p, q = C[max(0, i - 1)], C[min(N - 1, i + 1)]; d = math.dist(p, q) or 1; nx, nu_ = -(q[1] - p[1]) / d, (q[0] - p[0]) / d; t = ac[i] / ac[-1]; s = math.sin(math.pi * t) ** 1.6; h = hb + (H - hb) * s; e_ = E_[i]; z_, al = zb, h - zb; r = g / 2 * 0.98
        for k in range(NS):
            an = 2 * math.pi * k / NS; c_, s_ = math.cos(an), math.sin(an); dx = g / 2 * e_ * math.copysign(abs(c_) ** 0.55, c_); zz = (z_ + h) / 2 + (al / 2 - (1 - e_) * r) * math.copysign(abs(s_) ** 0.22, s_) if abs(s_) > 1e-6 else (z_ + h) / 2; vs.append((x + nx * dx, Yu(u + nu_ * dx), zz))
    for i in range(N - 1):
        for k in range(NS): fs.append((i * NS + k, i * NS + (k + 1) % NS, (i + 1) * NS + (k + 1) % NS, (i + 1) * NS + k))
    fs += [tuple(range(NS)), tuple(range((N - 1) * NS, N * NS))[::-1]]; q = malla(nm + "_casco", vs, fs, [T], suave=True); bm = bmesh.new(); bm.from_mesh(q.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(q.data); bm.free(); s_ = q.modifiers.new("s", "SUBSURF"); s_.levels = s_.render_levels = 1; P = [q]
    ai = w - g + 0.012; yc = Yu(0.54 * D); P.append(loft(nm + "_faldon", [(zb + 0.01, 0, yc, ai, 0.44 * D, 3.2), (z0 + 0.29, 0, yc, ai, 0.44 * D, 3.2)], T, seg=48, exp=3.2)); P.append(loft(nm + "_asiento", [(z0 + 0.285, 0, yc, ai - 0.03, 0.42 * D, 3.0), (z0 + 0.305, 0, yc, ai - 0.004, 0.445 * D, 3.0), (z0 + 0.40, 0, yc, ai - 0.004, 0.445 * D, 3.0), (z0 + 0.435, 0, yc, ai - 0.035, 0.41 * D, 2.8), (z0 + 0.452, 0, yc, ai - 0.14, 0.30 * D, 2.4), (z0 + 0.456, 0, yc, 0.03, 0.03, 2)], T, seg=64, exp=3))
    for sx in (-1, 1): P += [_pata_conica(nm + "_pata", sx * (w - 0.11), D - 0.13, Yu, z0, zb, MA, 0, 0, 0.022, 0.016), _pata_conica(nm + "_pata", sx * (w - 0.15), 0.14, Yu, z0, zb, MA, 0, 0, 0.022, 0.016)]
    return P


def sillon_madera(o, ex, ey, z0, z1):
    """de madera a la vista: patas torneadas finas, brazos de tabla y dos cojines sueltos"""
    nm = f"obj{o['id']}"; T = _telas_sillon(o, nm); Yu = _ejes_sillon(o, ey); MA = acabado(nm + "_madera", o.get("color_patas") or (152, 104, 62), madera=True); w = min(ex, 0.37); D = min(2 * ey, 0.82); H = min(z0 + 0.92, max(z1, z0 + 0.76)); P = []; x_ = w - 0.026; ue, ud = 0.17, D - 0.085; hd, ht = z0 + 0.565, z0 + 0.515
    for sx in (-1, 1):
        x = sx * x_; P += [cil(nm + "_pata", (x, Yu(ud), hd), (x + sx * 0.012, Yu(ud + 0.045), z0), 0.021, MA, r1=0.0135, seg=20), cil(nm + "_pata", (x, Yu(ue), ht), (x + sx * 0.012, Yu(ue - 0.10), z0), 0.021, MA, r1=0.0135, seg=20)]
        L = _suave([(ue - 0.06, ht + 0.004), (ue + 0.12, ht + 0.018), (ud - 0.16, hd + 0.006), (ud + 0.03, hd + 0.014), (ud + 0.075, hd + 0.006)], 6); P.append(_cinta(nm + "_brazo", L, Yu, x - 0.033, x + 0.033, 0.024, MA, 0.009)); P.append(caja(nm + "_larguero", *sorted((x - sx * 0.030, x - sx * 0.006)), *sorted((Yu(ue - 0.02), Yu(ud))), z0 + 0.262, z0 + 0.312, MA, bev=0.005))
        P.append(cil(nm + "_montante", (sx * (w - 0.075), Yu(0.20), z0 + 0.27), (sx * (w - 0.075), Yu(0.015), H - 0.02), 0.015, MA, seg=16))
    P += [caja(nm + "_travesano", -x_ + 0.02, x_ - 0.02, *sorted((Yu(ud - 0.012), Yu(ud + 0.012))), z0 + 0.262, z0 + 0.315, MA, bev=0.005), caja(nm + "_travesano", -x_ + 0.02, x_ - 0.02, *sorted((Yu(ue - 0.012), Yu(ue + 0.012))), z0 + 0.24, z0 + 0.29, MA, bev=0.005), cil(nm + "_copete", (-w + 0.055, Yu(0.012), H - 0.03), (w - 0.055, Yu(0.012), H - 0.03), 0.017, MA, seg=20)]
    for k in range(1, 6): t = k / 6; x = -w + 0.075 + (2 * w - 0.15) * t; P.append(cil(nm + "_barrote", (x, Yu(0.195), z0 + 0.28), (x, Yu(0.016), H - 0.03), 0.0065, MA, seg=12))
    f = w - 0.062; P += _inclinado(cojin_cosido(nm + "_asiento", -f, f, *sorted((Yu(0.17), Yu(D - 0.03))), z0 + 0.305, z0 + 0.42, T, 0.04, 0.024, 0.010, None, 0.003, o["id"]), Yu, D / 2, z0 + 0.31, 4); hr = H - z0 - 0.40; q = cojin_cosido(nm + "_respaldo", -f, f, -hr / 2, hr / 2, -0.055, 0.055, T, 0.045, 0.026, 0.012, None, 0.003, o["id"] + 5); bpy.context.view_layer.update(); sg = 1 if Yu(0) > Yu(1) else -1
    T_ = Matrix.Translation((0, Yu(0.175), z0 + 0.385 + hr / 2)) @ Matrix.Rotation(math.radians(-19 * sg), 4, "X") @ Matrix.Rotation(math.radians(90 * sg), 4, "X")
    for p in q: p.matrix_world = T_ @ p.matrix_world
    return P + q


def sillon_laminado(o, ex, ey, z0, z1):
    """de tablero curvado: dos costados en C que hacen de pata y de brazo, y una colchoneta larga que llega hasta la cabeza"""
    nm = f"obj{o['id']}"; T = _telas_sillon(o, nm); Yu = _ejes_sillon(o, ey); MA = acabado(nm + "_madera", o.get("color_patas") or (206, 166, 116), madera=True); w = min(ex, 0.345); D = min(2 * ey, 0.84); H = min(z0 + 1.02, max(z1, z0 + 0.90)); P = []; g = 0.024
    C = _suave([(0.03, z0 + 0.014), (0.22, z0 + 0.013), (D - 0.26, z0 + 0.013), (D - 0.13, z0 + 0.030), (D - 0.05, z0 + 0.10), (D - 0.018, z0 + 0.23), (D - 0.045, z0 + 0.40), (D - 0.12, z0 + 0.505), (D - 0.25, z0 + 0.545), (D - 0.45, z0 + 0.545), (0.16, z0 + 0.535)], 7)
    S_ = _suave([(D - 0.055, z0 + 0.375), (D - 0.20, z0 + 0.36), (0.42, z0 + 0.315), (0.30, z0 + 0.305), (0.225, z0 + 0.345), (0.185, z0 + 0.45), (0.12, z0 + 0.66), (0.055, z0 + 0.85), (0.02, H - 0.03)], 7)
    for sx in (-1, 1):
        x = sx * (w - 0.028); P.append(_cinta(nm + "_costado", C, Yu, x - 0.027, x + 0.027, g, MA, 0.006)); x2 = sx * (w - 0.082); P.append(_cinta(nm + "_bastidor", S_, Yu, x2 - 0.022, x2 + 0.022, 0.022, MA, 0.006))
    for i in (0.12, 0.45, 0.70, 0.97): u, z = S_[int(i * (len(S_) - 1))]; P.append(caja(nm + "_travesano", -w + 0.055, w - 0.055, *sorted((Yu(u - 0.016), Yu(u + 0.016))), z - 0.012, z + 0.012, MA, bev=0.004))
    P.append(caja(nm + "_travesano", -w + 0.04, w - 0.04, *sorted((Yu(0.05), Yu(0.09))), z0 + 0.004, z0 + 0.026, MA, bev=0.004)); f = w - 0.062
    K = []                                                                    # la colchoneta va encima del bastidor
    for i, (u, z) in enumerate(S_): a_, b_ = S_[max(0, i - 1)], S_[min(len(S_) - 1, i + 1)]; d = math.hypot(b_[0] - a_[0], b_[1] - a_[1]) or 1; K.append((u + (b_[1] - a_[1]) / d * 0.052, z - (b_[0] - a_[0]) / d * 0.052))
    P.append(_cinta(nm + "_colchoneta", K, Yu, -f, f, 0.072, T, 0.030, abomba=0.012)); u, z = K[-3]; q = blando_pro(nm + "_cabezal", -f + 0.03, f - 0.03, *sorted((Yu(u + 0.035), Yu(u + 0.095))), z - 0.17, z + 0.01, T, 0.028, 0.001); return P + _inclinado([q], Yu, u + 0.06, z - 0.08, 17)


def sillon_concha(o, ex, ey, z0, z1):
    """(25 dic) de concha: respaldo de gajos acolchados que se abre hacia arriba y acaba en ondas, asiento redondo y cuatro patas finas de metal"""
    nm = f"obj{o['id']}"; T = _telas_sillon(o, nm); Yu = _ejes_sillon(o, ey); k = o.get("patas_de") or "dorado"; MA = mat("laton", (196, 152, 78), metal=1.0, rough=0.24) if k == "dorado" else acabado(nm + "_patas", o.get("color_patas") or (150, 108, 70), madera=True) if k == "madera" else mat("patas_negras", (22, 22, 24), rough=0.4, coat=0.2)
    w = min(ex, 0.40); D = min(2 * ey, 0.78); H = min(z0 + 0.92, max(z1, z0 + 0.72)); hb = z0 + 0.60; zb = z0 + 0.255; zs = z0 + 0.455; g = 0.062; a, b = w - g - 0.055, 0.44 * D; n = 9; C = []; K = 12 * n
    for i in range(K + 1): t = math.pi * (-0.10 + 1.20 * i / K); C.append((-a * math.cos(t), b + 0.02 - (b - g / 2 - 0.05) * math.sin(t)))
    vs, fs = [], []; NZ = 14; N = len(C)
    for i, (x, u) in enumerate(C):
        p, q = C[max(0, i - 1)], C[min(N - 1, i + 1)]; d = math.dist(p, q) or 1; nx, nu_ = (q[1] - p[1]) / d, -(q[0] - p[0]) / d; t = i / K; on = abs(math.sin(math.pi * n * t)) ** 0.55; al = math.sin(math.pi * min(1.0, max(0.0, t))) ** 0.75; h = hb - 0.10 + (H - hb + 0.10) * al + 0.032 * (on - 1); e_ = min(1.0, 0.25 + 6 * min(t, 1 - t))
        if (x + nx * 0.1) ** 2 + (u + nu_ * 0.1 - b) ** 2 < x * x + (u - b) ** 2: nx, nu_ = -nx, -nu_      # hacia fuera
        G_ = g * e_ * (0.52 + 0.48 * on)
        for lado in (1, -1):                                                  # por fuera, lisa; por dentro, los gajos
            for j in range(NZ + 1):
                f = j / NZ if lado > 0 else 1 - j / NZ; z = zb + (h - zb) * f; ab = 0.075 * f ** 1.4; r = math.sqrt(max(0.0, 1 - max(0.0, (f - 0.88) / 0.12) ** 2)); y = (0.012 if lado > 0 else -G_ * (0.35 + 0.65 * min(1.0, f * 3))) * r; vs.append((x + nx * (ab + y), Yu(u + nu_ * (ab + y)), z))
    M_ = 2 * (NZ + 1)
    for i in range(N - 1):
        for j in range(M_): fs.append((i * M_ + j, i * M_ + (j + 1) % M_, (i + 1) * M_ + (j + 1) % M_, (i + 1) * M_ + j))
    fs += [tuple(range(M_)), tuple(range((N - 1) * M_, N * M_))[::-1]]; q = malla(nm + "_concha", vs, fs, [T], suave=True); bm = bmesh.new(); bm.from_mesh(q.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(q.data); bm.free(); P = [q]
    yc = Yu(0.50 * D + 0.02); ai = w - 0.075; bi = 0.44 * D; P.append(loft(nm + "_faldon", [(zb - 0.012, 0, yc, ai - 0.03, bi - 0.03, 2.4), (zb + 0.012, 0, yc, ai, bi, 2.4), (zs - 0.10, 0, yc, ai, bi, 2.4)], T, seg=64, exp=2.4))
    P.append(loft(nm + "_asiento", [(zs - 0.105, 0, yc, ai - 0.02, bi - 0.02, 2.4), (zs - 0.085, 0, yc, ai + 0.004, bi + 0.004, 2.4), (zs - 0.03, 0, yc, ai + 0.006, bi + 0.006, 2.4), (zs - 0.006, 0, yc, ai - 0.02, bi - 0.02, 2.3), (zs + 0.006, 0, yc, ai - 0.07, bi - 0.07, 2.2), (zs + 0.010, 0, yc, 0.02, 0.02, 2.0)], T, seg=64, exp=2.4))
    for sx in (-1, 1): P += [cil(nm + "_pata", (sx * (w - 0.15), Yu(D - 0.16), zb), (sx * (w - 0.055), Yu(D - 0.05), z0), 0.012, MA, r1=0.0075, seg=20), cil(nm + "_pata", (sx * (w - 0.17), Yu(0.20), zb), (sx * (w - 0.09), Yu(0.07), z0), 0.012, MA, r1=0.0075, seg=20)]
    return P


SILLONES = {"curvo": sillon_curvo, "concha": sillon_concha, "orejero": sillon_orejero, "barril": sillon_barril, "madera": sillon_madera, "laminado": sillon_laminado}
