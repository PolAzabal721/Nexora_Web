# (25 dic) Toallas y paños colgados (toallas.py dice dónde). Lo carga constructor_blender.py con exec.
def _rizo(nm, c): return mat(nm, tuple(c), rough=1.0, sheen=0.7, pbr="tela_cojin", pbr_color=True, pbr_tile=0.10, pbr_normal=1.3)


def pano_en_barra(nm, an, al, al2, r, c, semilla=1, grueso=0.009):
    """un paño doblado sobre una barra que va de lado a lado (x); la cara de delante mira hacia −y y la barra está en el origen. Cae recto arriba y va haciendo ondas hacia abajo"""
    rnd = random.Random(semilla); F = [(rnd.uniform(0.7, 1.3) * f, rnd.uniform(0, 6.28), a) for f, a in ((2.1, 1.0), (3.7, 0.55), (6.3, 0.22))]; g = r + grueso / 2 + 0.002; NX = max(18, int(an / 0.012)); S = []; paso = 0.014
    for k in range(int(al2 / paso) + 1): S.append((1, al2 - k * al2 / max(1, int(al2 / paso))))                 # por detrás, subiendo
    for k in range(1, 12): S.append((0, math.pi * k / 12))
    for k in range(int(al / paso) + 1): S.append((-1, k * al / max(1, int(al / paso))))                           # por delante, bajando
    sesgo = rnd.uniform(-0.02, 0.02); vs = []; T = 1.0 / (NX)
    for lado, h in S:
        for i in range(NX + 1):
            f = i * T; x = an * (f - 0.5); o_ = sum(a * math.sin(2 * math.pi * k * f + q + (0.9 if lado > 0 else 0.0)) for k, q, a in F)
            if lado == 0: y, z = g * math.cos(h), g * math.sin(h); vs.append((x, y, z)); continue
            m = 1 - math.exp(-h / 0.16); A = (0.0045 + 0.0085 * min(1.0, an / 0.45)) * m; est = 1 - 0.035 * m * (1 + 0.6 * math.sin(3.1 * h + F[0][1])); vs.append((x * est + sesgo * h * (0.6 if lado > 0 else 1.0), lado * (g + max(-0.4 * g if r > 0.03 else -0.002, A * o_ * 0.8 + 0.006 * m)), -h - 0.006 * m * math.sin(2 * math.pi * 1.3 * f + F[1][1]) - abs(f - 0.5) ** 3 * 0.05 * m))
    M_ = NX + 1; fs = [(j * M_ + i, j * M_ + i + 1, (j + 1) * M_ + i + 1, (j + 1) * M_ + i) for j in range(len(S) - 1) for i in range(NX)]; CE = mat(nm + "_cenefa", tuple(int(v * 0.90) for v in c), rough=0.85, sheen=0.4)
    ix = [1 if S[j][0] != 0 and S[j + 1][0] == S[j][0] and 0.045 < (al if S[j][0] < 0 else al2) - (S[j][1] + S[j + 1][1]) / 2 < 0.075 else 0 for j in range(len(S) - 1) for i in range(NX)]
    o = malla(nm, vs, fs, [_rizo(nm + "_rizo", c), CE], mat_idx=ix, suave=True); s = o.modifiers.new("g", "SOLIDIFY"); s.thickness = grueso; s.offset = 0; b = o.modifiers.new("s", "SUBSURF"); b.levels = b.render_levels = 1; return [o]


def pano_en_gancho(nm, an, al, c, semilla=1):
    """un paño colgado de un punto: estrecho arriba y abriéndose en pliegues hondos. El gancho, en el origen; la pared, detrás (+y)"""
    rnd = random.Random(semilla); n = 5; q0 = rnd.uniform(0, 6.28); vs = []; NS = 26; NA = 72; w = max(0.08, an / 2)
    for j in range(NS + 1):
        s = j / NS; a = w * (0.10 + 0.90 * s ** 0.62); b = 0.020 + 0.030 * s ** 0.8; z = -al * s + 0.012 * (1 - s)
        for i in range(NA):
            t_ = 2 * math.pi * i / NA; k = 1 + (0.08 + 0.30 * s) * math.cos(n * t_ + q0 + 1.2 * s) * (0.55 + 0.45 * math.sin(2 * t_ + q0)); vs.append((a * math.cos(t_) * (1 + 0.10 * s * math.sin(3 * t_ + q0)), -0.030 - b * 0.75 + b * math.sin(t_) * k, z - 0.055 * s * (abs(math.cos(t_ + 0.3)) ** 1.5) * al))
    fs = [(j * NA + i, j * NA + (i + 1) % NA, (j + 1) * NA + (i + 1) % NA, (j + 1) * NA + i) for j in range(NS) for i in range(NA)]; vs = [(x, min(-0.004, y), z) for x, y, z in vs]
    o = malla(nm, vs, fs, [_rizo(nm + "_rizo", c)], suave=True); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); s_ = o.modifiers.new("g", "SOLIDIFY"); s_.thickness = 0.005; s_.offset = -1
    CR = mat("cromo", (220, 220, 222), metal=1.0, rough=0.15); P = [o, caja(nm + "_base", -0.014, 0.014, -0.005, 0.0, -0.014, 0.036, CR, bev=0.002), cil(nm + "_gancho", (0, -0.004, 0.004), (0, -0.040, 0.004), 0.0045, CR, seg=14), cil(nm + "_punta", (0, -0.040, 0.004), (0, -0.044, 0.026), 0.0045, CR, seg=14)]; return P


def toallas_de(o):
    """las que cuelgan de un mueble, en el marco del mueble"""
    P = []
    for k, q in enumerate(o.get("toallas") or []):
        T = pano_en_barra(f"obj{o['id']}_toalla{k}", q["an"], q["al"], q["al2"], q["r"], q["color"], o["id"] * 7 + k); h = q["hacia"]; M = Matrix.Translation((q["x"], q["y"], q["z"])) @ Matrix.Rotation(math.atan2(h[1], h[0]) + math.pi / 2, 4, "Z")
        for p in T: p.matrix_world = M @ p.matrix_world
        P += T
    return P
