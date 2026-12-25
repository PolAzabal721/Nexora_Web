# (25 dic) pupitre y secreter (inclinados.py). Se carga desde constructor_blender.py, después de modelos_casa.py. De frente a -y
def prisma(n, x0, x1, perfil, m, bev=0.0):
    """un perfil (y, z) cerrado, sacado de x0 a x1"""
    k = len(perfil); V = [(x0, y, z) for y, z in perfil] + [(x1, y, z) for y, z in perfil]; ob = malla(n, V, [tuple(range(k))[::-1], tuple(range(k, 2 * k))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)], [m] if m else [])
    if bev:
        q = ob.modifiers.new("canto", "BEVEL"); q.width = bev; q.segments = 3; q.limit_method = "ANGLE"; q.angle_limit = math.radians(25)
    return ob


def pupitre(o, ex, ey, z0, z1):
    """el de colegio: caja con la tapa inclinada, tope para que no resbale el libro, poyete plano atrás con su ranura para los lápices y cuatro patas"""
    nm = f"obj{o['id']}"; fr = o.get("frente", "y0"); W, F = medidas_frente(fr, ex, ey); r = o["rampa"]; c = o.get("color_tablero") or o["color"]; MA = acabado(nm + "_m", [int(0.94 * v) for v in c], madera=True); TA = acabado(nm + "_tab", c, madera=True); t_ = math.tan(math.radians(r["grados"]))
    e = 0.018; pl = min(0.105, 0.42 * F); yb = F - pl; za = z1; zd = za - (yb + F) * t_; al = min(0.115, 0.24 * z1); p = 0.021; g = 0.016       # za: alto por detrás; zd: por delante; al: lo que cae la caja por delante
    P = [prisma(nm + "_tab", -W - 0.008, W + 0.008, [(-F - 0.012, zd - e), (yb - 0.003, za - e), (yb - 0.003, za), (-F - 0.012, zd - 0.012 * t_)], TA, 0.004)]
    P += [caja(nm + "_poyete", -W - 0.008, W + 0.008, yb, F, za - e, za, TA, bev=0.003), caja(nm + "_canto", -W - 0.008, W + 0.008, F - 0.012, F, za, za + 0.022, MA, bev=0.004)]
    P += [caja(nm + "_canto", *sorted((s * (W + 0.008), s * (W - 0.004))), yb, F, za, za + 0.022, MA, bev=0.004) for s in (-1, 1)]
    q = caja(nm + "_tope", -W * 0.86, W * 0.86, -0.008, 0.008, 0.0, 0.017, MA, bev=0.005); q.rotation_euler = (math.atan(t_), 0, 0); q.location = (0, -F + 0.028, zd + 0.040 * t_ - 0.001); P.append(q)
    for s in (-1, 1): P.append(prisma(nm + "_lado", *sorted((s * (W - 0.004), s * (W - 0.004 - g))), [(-F + 0.006, zd - al), (F - 0.004, zd - al), (F - 0.004, za - e), (yb, za - e), (-F + 0.006, zd - e + 0.004 * t_)], MA, 0.0015))
    P += [caja(nm + "_frente", -W + 0.004 + g, W - 0.004 - g, -F + 0.006, -F + 0.006 + g, zd - al, zd - e, MA), caja(nm + "_trasera", -W + 0.004 + g, W - 0.004 - g, F - 0.004 - g, F - 0.004, zd - al, za - e, MA), caja(nm + "_fondo", -W + 0.006, W - 0.006, -F + 0.008, F - 0.006, zd - al, zd - al + 0.008, MA)]
    for s in (-1, 1):
        for y in (-F + 0.006, F - 0.004 - 2 * p): P.append(caja(nm + "_pata", *sorted((s * (W - 0.006), s * (W - 0.006 - 2 * p))), y, y + 2 * p, 0.0, zd - al + 0.02, MA, bev=0.003))
        P.append(caja(nm + "_travesano", *sorted((s * (W - 0.016), s * (W - 0.034))), -F + 0.04, F - 0.04, 0.13, 0.165, MA, bev=0.002))
    P.append(caja(nm + "_travesano", -W + 0.03, W - 0.03, F - 0.036, F - 0.018, 0.13, 0.165, MA, bev=0.002)); return enmarcar(P, fr)


def secreter(o, ex, ey, z0, z1):
    """cajonera abajo y, arriba, el frente que cae para escribir, cerrado e inclinado; encima, una repisa estrecha. Los cajones, los de su foto"""
    nm = f"obj{o['id']}"; fr = o.get("frente", "y0"); W, F = medidas_frente(fr, ex, ey); r = o["rampa"]; c = o["color"]; MA = acabado(nm + "_m", c, madera=True); LA = mat("laton_viejo", (150, 118, 62), metal=1.0, rough=0.34); g = 0.018; zb = min(z1 - 0.12, max(0.45, r["z0"])); t_ = math.tan(math.radians(r["grados"])); yt = min(F - 0.10, -F + (z1 - zb) / t_); hp = 0.085; za = z0 + hp + 0.045
    lado = [(-F + 0.012, za - 0.004), (F, za - 0.004), (F, z1 - g), (yt, z1 - g), (-F + 0.012, zb)]; P = [prisma(nm + "_lado", *sorted((s * W, s * (W - g))), lado, MA, 0.002) for s in (-1, 1)]
    P += [caja(nm + "_tapa", -W - 0.006, W + 0.006, yt - 0.010, F, z1 - g, z1, MA, bev=0.004), caja(nm + "_trasera", -W + g, W - g, F - 0.010, F, za, z1 - g, MA), caja(nm + "_zocalo", -W - 0.008, W + 0.008, -F + 0.002, F, z0 + hp - 0.004, za, MA, bev=0.008)]
    for s in (-1, 1):                                                         # pies de escuadra
        for a, b in ((-F + 0.002, -F + 0.020), ): P.append(prisma(nm + "_pie", *sorted((s * (W + 0.006), s * (W - 0.15))), [(a, z0 + hp), (b, z0 + hp), (b, z0), (a, z0)], MA, 0.004))
        P += [caja(nm + "_pie", *sorted((s * (W + 0.006), s * (W - 0.012))), y0, y1, z0, z0 + hp, MA, bev=0.004) for y0, y1 in ((-F + 0.002, -F + 0.13), (F - 0.13, F))]
    u = Vector((0, yt - (-F + 0.012), z1 - g - zb)); L = u.length; an = math.atan2(u.z, u.y); q = caja(nm + "_frente_abatible", -W + g + 0.002, W - g - 0.002, 0.0, L - 0.004, -0.004, 0.014, MA, bev=0.005); q.rotation_euler = (an, 0, 0); q.location = (0, -F + 0.012, zb); P.append(q)
    R = (0.034, 0.020); no = Vector((0, -math.sin(an), math.cos(an)))         # bocallave
    m_ = Vector((0, -F + 0.012, zb)) + u.normalized() * (L - 0.05) + no * 0.0145; P.append(cil(nm + "_bocallave", tuple(m_), tuple(m_ + no * 0.002), 0.011, LA, seg=24))
    CA = sorted([p for p in (o.get("paneles") or []) if p["tipo"] == "cajon"], key=lambda p: p["v0"]); fi = []                      # filas de cajones: las de la foto por debajo del frente, o las de siempre
    for p in CA:
        a, b = z0 + (z1 - z0) * p["v0"], z0 + (z1 - z0) * p["v1"]
        if b < zb + 0.03 and b - a > 0.07: fi.append((max(za, a), min(zb, b), p["u0"], p["u1"]))
    if len({round(q[0], 1) for q in fi}) < 2: n_ = max(3, round((zb - za) / 0.19)); k = [1.25 - 0.18 * i for i in range(n_)]; s_ = sum(k); y = za; fi = []; [(fi.append((y, y + (zb - za) * v / s_, 0.0, 1.0)), y := y + (zb - za) * v / s_) for v in k]
    P.append(caja(nm + "_fondo", -W + g, W - g, -F + 0.034, -F + 0.044, za, zb, MA))
    for i, (a, b, u0, u1) in enumerate(fi):
        x0, x1 = -W + g + 0.003 + (2 * W - 2 * g - 0.006) * max(0.0, u0), -W + g + 0.003 + (2 * W - 2 * g - 0.006) * min(1.0, u1)
        if x1 - x0 < 0.10: continue
        P.append(caja(f"{nm}_cajon{i}", x0 + 0.002, x1 - 0.002, -F + 0.010, -F + 0.036, a + 0.006, b - 0.004, MA, bev=0.004)); zc = (a + b) / 2 + 0.008
        for x in ([(x0 + x1) / 2] if x1 - x0 < 0.42 else [x0 + 0.24 * (x1 - x0), x1 - 0.24 * (x1 - x0)]):                          # tirador de asa colgante, con su placa
            P.append(caja(nm + "_placa", x - 0.040, x + 0.040, -F + 0.0072, -F + 0.0102, zc - 0.015, zc + 0.017, LA, bev=0.006)); A = [(x - 0.030, -F + 0.003, zc + 0.006), (x - 0.026, -F - 0.006, zc - 0.014), (x, -F - 0.009, zc - 0.021), (x + 0.026, -F - 0.006, zc - 0.014), (x + 0.030, -F + 0.003, zc + 0.006)]
            P += [cil(nm + "_asa", A[j], A[j + 1], 0.0028, LA, seg=12) for j in range(4)] + [cil(nm + "_perno", (x + d, -F + 0.008, zc + 0.006), (x + d, -F - 0.001, zc + 0.006), 0.0055, LA, seg=16) for d in (-0.030, 0.030)]
    return enmarcar(P, fr)
