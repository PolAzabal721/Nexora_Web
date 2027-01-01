# (25 dic) El cabecero que se ve en las fotos (cabeceros.py): de canales, con botones, liso, de tabla, de barrotes o de rejilla, recto o en arco, con su ancho y su alto. Lo carga constructor_blender.py con exec.
# Marco de la cama: x a lo ancho (visto desde los pies, hacia la derecha), la cabecera en y = +L, los pies en −y
def _alto_en(per, x):
    """el borde de arriba en x, por el contorno medido"""
    if x <= per[0][0]: return per[0][1]
    for (a, za), (b, zb) in zip(per, per[1:]):
        if x <= b: return za + (zb - za) * (x - a) / max(1e-6, b - a)
    return per[-1][1]


def _acolchado(nm, x0, x1, y, zb, per, t_, m, relieve, r=0.035, nx=160, nz=70):
    """una cara acolchada: malla que sale hacia −y lo que diga relieve(x, z) (0-1), redondeada en los bordes. per: el contorno de arriba"""
    vs, fs = [], []; borde = lambda q: math.sqrt(max(0.0, 1 - max(0.0, 1 - q / r) ** 2)) if q < r else 1.0
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * (0.5 - 0.5 * math.cos(math.pi * i / nx) if i in (0, 1, nx - 1, nx) else i / nx); zt = _alto_en(per, x); ex = borde(min(x - x0, x1 - x))
        for k in range(nz + 1):
            q = k / nz; z = zb + (zt - zb) * (q if q < 0.9 else 0.9 + 0.1 * math.sin((q - 0.9) / 0.1 * math.pi / 2)); vs.append((x, y - t_ * max(0.0, ex * borde(zt - z)) * relieve(x, z), z))
    for i in range(nx):
        for k in range(nz): a = i * (nz + 1) + k; b = a + nz + 1; fs.append((a, b, b + 1, a + 1))
    ob = malla(nm, vs, fs, [m], suave=True); return ob


def cabecero_visto(nm, W, L, zc, d):
    """→ (piezas, cuánto ocupa de fondo)"""
    q = d["cabecero"]; k = q["tipo"]; c = d.get("color_cabecero") or q["color"]; an = max(1.6 * W, min(2 * W + 0.9, q["an"])); x0, x1 = q["x"] - an / 2, q["x"] + an / 2; zt = max(zc + 0.12, min(1.75, q["alto"])); zb = 0.05; per = q.get("perfil"); D = []
    if per: per = [(x0 + (x1 - x0) * i / (len(per) - 1), max(zc - 0.05, min(1.75, z))) for i, (_, z) in enumerate(per)]
    else: per = [(x0, zt), (x1, zt)]
    if k in ("canales", "capitone", "liso"):
        m = mat(nm + "_cabec", c, rough=0.88, sheen=0.7 if k != "liso" else 0.45, pbr="tela_cojin", pbr_tile=0.25, pbr_normal=0.55); t_ = 0.055 if k != "liso" else 0.045; y = L - 0.030; P = [_solido(nm + "_trasera", per, y - 0.004, L, zb, m)]
        if k == "canales":
            n = max(3, round(an / max(0.05, q.get("paso") or 0.16))); p = (x1 - x0) / n; f = lambda x, z: 0.30 + 0.70 * (1 - abs(2 * (((x - x0) / p) % 1.0) - 1) ** 5) ** 0.6; P.append(_acolchado(nm + "_canales", x0, x1, y, zb, per, t_, m, f, r=0.022, nx=min(420, n * 24)))
        elif k == "capitone":
            px = max(0.12, min(0.30, q.get("paso") or 0.17)); n = max(3, round(an / px)); px = (x1 - x0) / n; pz = px * 1.12; f = lambda x, z: 0.30 + 0.70 * (1 - math.exp(-4.5 * abs(math.sin(math.pi * ((x - x0) / px + (zt - z - 0.09) / pz)) * math.sin(math.pi * ((x - x0) / px - (zt - z - 0.09) / pz)))))
            P.append(_acolchado(nm + "_capitone", x0, x1, y, zb, per, t_ + 0.012, m, f, r=0.028, nx=min(480, n * 32), nz=190)); B = []; j = 0
            while zt - 0.09 - j * pz / 2 > zc - 0.05:
                z = zt - 0.09 - j * pz / 2; B += [(x0 + (i + (0.5 if j % 2 else 0.0)) * px, y - 0.40 * t_, z, 1.0) for i in range(n + 1) if x0 + 0.04 < x0 + (i + (0.5 if j % 2 else 0.0)) * px < x1 - 0.04 and z < _alto_en(per, x0 + (i + (0.5 if j % 2 else 0.0)) * px) - 0.05]; j += 1
            if B: P.append(esferas(nm + "_botones", B, 0.012, m, seg=14))
        else: P.append(_acolchado(nm + "_liso", x0, x1, y, zb, per, t_, m, lambda x, z: 1.0, r=0.040))
        return P, 0.080
    m = acabado(nm + "_cabec", c); y0, y1 = L - 0.040, L - 0.008
    if k == "rejilla" or k == "barrotes":
        g_ = 0.042; P = [caja(nm + "_montante", a, a + g_, y0, y1, 0.0, _alto_en(per, a + g_ / 2), m, bev=0.004) for a in (x0, x1 - g_)] + [_solido(nm + "_copete", [(x0 + g_ * 0.9 + (x1 - x0 - 1.8 * g_) * i / 24, _alto_en(per, x0 + (x1 - x0) * i / 24)) for i in range(25)], y0 + 0.002, y1 - 0.002, None, m, grueso=0.055), caja(nm + "_bajo", x0 + g_, x1 - g_, y0 + 0.004, y1 - 0.004, zc - 0.20, zc - 0.13, m, bev=0.003)]
        p = max(0.055, min(0.20, q.get("paso") or 0.10)); n = max(3, round((an - 2 * g_) / p) - 1); l_ = 0.36 * p if k == "barrotes" else 0.40 * p
        for i in range(n): x = x0 + g_ + (x1 - x0 - 2 * g_) * (i + 1) / (n + 1); P.append(caja(nm + "_barrote", x - l_ / 2, x + l_ / 2, y0 + 0.010, y1 - 0.006, zc - 0.14, _alto_en(per, x) - 0.05, m, bev=0.003))
        if k == "rejilla":
            pv = max(0.07, min(0.22, q.get("pasov") or 0.11)); z = min(z for _, z in per) - 0.055 - pv
            while z > zc - 0.10: P.append(caja(nm + "_travesano", x0 + g_, x1 - g_, y0 + 0.006, y1 - 0.012, z, z + 0.42 * pv, m, bev=0.003)); z -= pv
        return P, 0.045
    if k == "metal": return _barrotes(nm + "_cab", (x1 - x0) / 2, L - 0.02, 0.0, zt, 0.05 if per and len(per) > 2 else 0.0, mat(nm + "_forja", c, rough=0.36, coat=0.3), None), 0.045
    if q.get("estante"): return [caja(nm + "_mueble", x0, x1, L - 0.20, L - 0.004, zb, zt - 0.022, m, bev=0.002), caja(nm + "_tapa", x0 - 0.004, x1 + 0.004, L - 0.206, L - 0.002, zt - 0.021, zt, m, bev=0.002)], 0.21      # (31 dic) el que es un mueble: hondo, recto y con su tapa
    P = [_solido(nm + "_tablero", per, y0 + 0.006, L - 0.006, zb, m, bev=0.004)]                      # de tabla: con su remate arriba
    if len(per) == 2: P.append(caja(nm + "_remate", x0 - 0.008, x1 + 0.008, y0 - 0.004, L - 0.002, zt - 0.030, zt, m, bev=0.005))
    return P, 0.050


def _solido(nm, per, y0, y1, zb, m, bev=0.0, grueso=None):
    """el contorno, con su grueso de y0 a y1. zb: hasta dónde baja (None: solo una tira de «grueso» que sigue el borde)"""
    A = [(x, z) for x, z in per]; Q = A + ([(A[-1][0], zb), (A[0][0], zb)] if zb is not None else [(x, z - grueso) for x, z in reversed(A)]); n = len(Q); V = [(x, y0, z) for x, z in Q] + [(x, y1, z) for x, z in Q]
    F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    if zb is None: k = len(A); T = [(i, i + 1, n - 2 - i, n - 1 - i) for i in range(k - 1)]; F += [t for t in T] + [tuple(n + j for j in reversed(t)) for t in T]
    else: F += [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    ob = malla(nm, V, F, [m]); bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()
    if bev: b = ob.modifiers.new("b", "BEVEL"); b.width = bev; b.segments = 2; b.limit_method = "ANGLE"
    return ob


def piecero_visto(nm, W, L, zc, d):
    """(26 dic) la tabla o los barrotes de los pies, a su altura (pieceros.py) → piezas"""
    q = d["piecero_visto"]; k = q["tipo"]; c = q["color"]; h = max(zc + 0.08, q["alto"]); y0, y1 = -L - 0.062, -L - 0.004; x0, x1 = -W - 0.045, W + 0.045
    if k == "metal": return _barrotes(nm + "_pie", W + 0.01, -L - 0.03, 0.0, h, 0.03, mat(nm + "_forja", c, rough=0.36, coat=0.3), None)
    if k == "tapizado": m = mat(nm + "_pie_tela", c, rough=0.88, sheen=0.5, pbr="tela_cojin", pbr_tile=0.25, pbr_normal=0.55); return [blando_pro(nm + "_piecero", x0, x1, y0 - 0.02, y1, 0.05, h, m, 0.028, 0.002)]
    m = acabado(nm + "_cabec", c); g_ = 0.072; P = [caja(nm + "_poste", a, a + g_, y0, y1, 0.0, h - 0.024, m, bev=0.005) for a in (x0, x1 - g_)] + [caja(nm + "_copete", x0 - 0.018, x1 + 0.018, y0 - 0.016, y1 + 0.012, h - 0.026, h, m, bev=0.006), caja(nm + "_larguero", x0 + g_ - 0.002, x1 - g_ + 0.002, y0 + 0.012, y1 - 0.012, h - 0.088, h - 0.025, m, bev=0.003), caja(nm + "_bajo", x0 + g_ - 0.002, x1 - g_ + 0.002, y0 + 0.012, y1 - 0.012, 0.16, 0.30, m, bev=0.003)]
    if k == "madera":
        n = 2 if W > 0.55 else 1; an = (x1 - x0 - 2 * g_) / n; P.append(caja(nm + "_tablero", x0 + g_, x1 - g_, y0 + 0.022, y1 - 0.022, 0.29, h - 0.086, m))
        for i in range(n): P.append(anillos(nm + "_plafon", (x0 + g_ + i * an + 0.045, x0 + g_ + (i + 1) * an - 0.045, 0.33, h - 0.125), [(0.0, y0 + 0.0225), (0.006, y0 + 0.014), (0.016, y0 + 0.021), (0.040, y0 + 0.0215)], m)) if h - 0.125 - 0.33 > 0.08 else None
        return P
    p = max(0.07, min(0.16, q.get("paso") or 0.10)); n = max(4, round((x1 - x0 - 2 * g_) / p) - 1); l_ = 0.36 * p
    for i in range(n): x = x0 + g_ + (x1 - x0 - 2 * g_) * (i + 1) / (n + 1); P.append(caja(nm + "_barrote", x - l_ / 2, x + l_ / 2, y0 + 0.018, y1 - 0.018, 0.29, h - 0.086, m, bev=0.002))
    return P
