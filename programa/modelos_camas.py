# (24 dic) Cabeceros y pieceros de cama según su clase (lo carga constructor_blender.py con exec): de forja con barrotes y bolas, de madera maciza o de barrotes de madera.
# Marco de la cama: x a lo ancho (−W…W), la cabecera en y = +L y los pies en y = −L
def _barrotes(nm, W, y, z0, z1, arco, m, bola, n=None, r=0.0075, poste=0.021):
    """un lado de forja: dos postes con su bola, larguero arriba (recto o en arco), otro abajo y barrotes entre los dos"""
    P = []; zt = z1 - (0.05 if bola else 0.0); zl = z0 + 0.16 * (z1 - z0) if z0 > 0.1 else 0.26
    for s in (-1, 1):
        P += [cil(nm + "_poste", (s * W, y, 0.0), (s * W, y, zt), poste, m, seg=28), torno(nm + "_anillo", [(poste, 0), (poste * 1.45, 0.006), (poste * 1.45, 0.014), (poste, 0.02)], bola or m, c=(s * W, y, zt - 0.035), seg=28)]
        if bola: P += [cil(nm + "_cuello", (s * W, y, zt), (s * W, y, zt + 0.018), poste * 0.6, bola, seg=20), esferas(nm + "_bola", [(s * W, y, zt + 0.018 + poste * 1.35, 1.0)], poste * 1.55, bola, seg=28)]
    zs = lambda x: zt - 0.07 + arco * (1 - (x / W) ** 2); K = 28; P.append(_tubo(nm + "_larguero", [(-W + 2 * W * k / K, y, zs(-W + 2 * W * k / K)) for k in range(K + 1)], 0.0125, bola or m, cerrado=False, seg=14)); P.append(cil(nm + "_larguero2", (-W, y, zl), (W, y, zl), 0.011, m, seg=18)); P.append(cil(nm + "_larguero3", (-W, y, zt - 0.17), (W, y, zt - 0.17), 0.009, m, seg=16)) if arco > 0.03 else None
    P = [p for p in P if p is not None]; n = n or max(5, round(2 * W / 0.125) - 1)
    for k in range(n):
        x = -W + 2 * W * (k + 1) / (n + 1); P.append(cil(nm + "_barrote", (x, y, zl), (x, y, zs(x)), r, m, seg=14)); P.append(torno(nm + "_nudo", [(r, 0), (r * 1.9, 0.008), (r * 1.9, 0.014), (r, 0.022)], bola or m, c=(x, y, (zl + zs(x)) / 2), seg=16))
    return P


def _voluta(nm, W, y, s, h, m, pa, zb):
    """(29 dic) el cabecero o el piecero de una cama de trineo: sube derecho, se echa hacia fuera y acaba enrollado. s: 1 hacia la cabecera, −1 hacia los pies; pa: el material de lo de en medio"""
    N = [(0.030, 0.0), (0.012, 0.06), (0.0, 0.16), (-0.004, 0.34), (0.004, 0.54), (0.030, 0.72), (0.080, 0.88), (0.140, 0.965), (0.200, 0.985)]; C = []
    for i in range(len(N) - 1):                                               # curva suave por esos puntos
        p0, p1, p2, p3 = N[max(0, i - 1)], N[i], N[i + 1], N[min(len(N) - 1, i + 2)]
        for k in range(6): t = k / 6; C.append(tuple(0.5 * (2 * p1[j] + (p2[j] - p0[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t + (3 * p1[j] - p0[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in (0, 1)))
    C.append(N[-1]); e = min(1.0, h / 0.95); C = [(o * e, z * h) for o, z in C]
    def tira(n, x0, x1, g, mt, desde=0.0, hasta=1.0):
        Q = [c for c in C if desde * h <= c[1] <= hasta * h]; V, F = [], []
        for i, (o, z) in enumerate(Q):
            a, b = Q[max(0, i - 1)], Q[min(len(Q) - 1, i + 1)]; d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0; no, nz = (b[1] - a[1]) / d * g / 2, -(b[0] - a[0]) / d * g / 2
            V += [(x0, y + s * (o + no), z + nz), (x1, y + s * (o + no), z + nz), (x1, y + s * (o - no), z - nz), (x0, y + s * (o - no), z - nz)]
        for i in range(len(Q) - 1): F += [(4 * i + r, 4 * i + (r + 1) % 4, 4 * i + 4 + (r + 1) % 4, 4 * i + 4 + r) for r in range(4)]
        k = 4 * (len(Q) - 1); F += [(3, 2, 1, 0), (k, k + 1, k + 2, k + 3)]; ob = malla(n, V, F, [mt], suave=True); bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()
        b = ob.modifiers.new("b", "BEVEL"); b.width = 0.004; b.segments = 2; b.limit_method = "ANGLE"; return ob
    an = 0.075; P = [tira(nm + "_montante", x, x + an, 0.050, m) for x in (-W - 0.02, W + 0.02 - an)] + [tira(nm + "_panel", -W + an - 0.022, W - an + 0.022, 0.014, pa, zb / h, 0.97), tira(nm + "_bajo", -W + an - 0.022, W - an + 0.022, 0.034, m, max(0.0, zb / h - 0.02), zb / h + 0.10), tira(nm + "_alto", -W + an - 0.022, W - an + 0.022, 0.030, m, 0.90, 1.0)]
    o, z = C[-1]; r = 0.052 * e; q = (y + s * o, z - r * 0.9); P.append(cil(nm + "_voluta", (-W - 0.035, *q), (W + 0.035, *q), r, m, seg=36))
    for x in (-1, 1):                                                         # el caracol, tallado en cada punta
        for k, rr in enumerate((0.78, 0.50, 0.24)): P.append(cil(nm + "_caracol", (x * (W + 0.034), *q), (x * (W + 0.040 + 0.005 * k), *q), r * rr, m, seg=28))
    return P


def rejilla_de_cana(nm, c=(206, 178, 132)):
    """la rejilla de caña de asientos y cabeceros: una trama fina y clara"""
    return mat(nm + "_cana", tuple(c), rough=0.6, coat=0.15, pbr="lino", pbr_tile=0.10, pbr_normal=0.9)


def cama_trineo(o, W, L, zc, d, nm):
    """la cama entera, sin el colchón"""
    c = d.get("color_armazon") or (122, 74, 42); m = acabado(nm + "_armazon", c); pa = rejilla_de_cana(nm) if d.get("panel") == "rejilla" else m; hc = max(zc + 0.45, min(1.45, d.get("alto_cabecero") or 1.15)); hp = max(zc + 0.10, min(1.0, (d.get("piecero_visto") or {}).get("alto") or d.get("alto_piecero") or 0.80))
    P = _voluta(nm + "_cab", W, L + 0.045, 1, hc, m, pa, 0.24) + _voluta(nm + "_pie", W, -L - 0.045, -1, hp, m, pa, 0.20)
    return P + [caja(nm + "_costado", s * W - 0.016, s * W + 0.016, -L - 0.03, L + 0.03, 0.16, zc - 0.08, m, bev=0.005) for s in (-1, 1)] + [caja(nm + "_somier", -W + 0.02, W - 0.02, -L, L, zc - 0.26, zc - 0.21, m)]


def cama_armazon(o, W, L, zc, d, nm):
    """el armazón entero (sin colchón) de una cama de forja o de madera → piezas, o None si es tapizada o canapé"""
    if d.get("clase") == "trineo": return cama_trineo(o, W, L, zc, d, nm)
    k = d.get("clase"); y1, y0 = L + 0.005, -L - 0.005; hc = max(zc + 0.35, min(1.45, d.get("alto_cabecero", zc + 0.55))); hp = (max(zc + 0.08, d["piecero_visto"]["alto"]) if d.get("piecero_visto") else zc + 0.22) if d.get("con_piecero") else 0
    if k == "metal":
        c = d.get("color_armazon") or (232, 230, 224); cl = sum(c[:3]) / 3; m = mat(nm + "_forja", c, rough=0.36, coat=0.3) if cl > 140 or cl < 70 else mat(nm + "_forja", c, metal=1.0, rough=0.35); bo = mat("laton", (196, 152, 78), metal=1.0, rough=0.18) if d.get("bolas", "laton") == "laton" and (cl > 150 or cl < 70 and d.get("bolas")) else m; P = _barrotes(nm + "_cab", W, y1, 0.0, hc, 0.07, m, bo)
        if hp: P += _barrotes(nm + "_pie", W, y0, 0.0, max(hp, zc + 0.12), 0.05, m, bo)
        else: P += [cil(nm + "_pata", (s * W, y0, 0.0), (s * W, y0, zc - 0.20), 0.018, m, seg=20) for s in (-1, 1)]
        return P + [caja(nm + "_larguero_lado", s * W - 0.012, s * W + 0.012, y0, y1, zc - 0.26, zc - 0.20, m, bev=0.002) for s in (-1, 1)] + [caja(nm + "_somier", -W + 0.02, W - 0.02, y0 + 0.02, y1 - 0.02, zc - 0.245, zc - 0.205, mat("somier", (92, 74, 56), rough=0.8))]
    if k in ("madera", "barrotes"):
        c = d.get("color_armazon") or (150, 104, 64); m = acabado(nm + "_armazon", c); lac = not es_madera(c); P = []; t_ = 0.035
        def lado(n, y, h, zb):
            Q = [caja(n + "_montante", s * W - 0.035, s * W + 0.035, y - t_, y + t_, 0.0, h - 0.006, m, bev=0.006) for s in (-1, 1)] + [caja(n + "_copete", -W - 0.045, W + 0.045, y - t_ - 0.008, y + t_ + 0.008, h - 0.045, h, m, bev=0.008), caja(n + "_bajo", -W + 0.03, W - 0.03, y - 0.014, y + 0.014, zb, zb + 0.11, m, bev=0.004)]
            if k == "madera": Q += [caja(n + "_tablero", -W + 0.03, W - 0.03, y - 0.010, y + 0.010, zb + 0.10, h - 0.04, m)] + [caja(n + "_marco", x - 0.03, x + 0.03, y - 0.018, y + 0.018, zb + 0.10, h - 0.04, m, bev=0.004) for x in ([-W / 3, W / 3] if W > 0.6 else [0.0])]
            else: nb = max(5, round(2 * W / 0.13) - 1); Q += [caja(n + "_barrote", -W + 2 * W * (j + 1) / (nb + 1) - 0.016, -W + 2 * W * (j + 1) / (nb + 1) + 0.016, y - 0.010, y + 0.010, zb + 0.10, h - 0.04, m, bev=0.003) for j in range(nb)]
            return Q
        P += lado(nm + "_cab", y1 + 0.02, hc, zc - 0.22)
        if hp and hp > zc + 0.05: P += lado(nm + "_pie", y0 - 0.02, hp, 0.14)
        else: P += [caja(nm + "_testero", -W, W, y0 - 0.02, y0 + 0.01, 0.16, zc - 0.10, m, bev=0.004)] + [caja(nm + "_pata", s * (W - 0.04) - 0.03, s * (W - 0.04) + 0.03, y0 - 0.02, y0 + 0.04, 0.0, 0.18, m, bev=0.004) for s in (-1, 1)]
        return P + [caja(nm + "_costado", s * W - 0.014, s * W + 0.014, y0, y1, 0.17, zc - 0.09, m, bev=0.004) for s in (-1, 1)]
    return None


def arbol_gato(o, ex, ey, z0, z1):
    """(29 dic) el árbol para gatos: base y tablas forradas de peluche, postes de sisal, una caseta, la cama redonda de arriba y la escalerita"""
    nm = f"obj{o['id']}"; c = o.get("color") or (205, 190, 165); A = max(0.7, z1 - z0); W, D = ex, ey; giro = W < D
    if giro: W, D = D, W
    pe = mat(nm + "_peluche", tuple(c[:3]), rough=0.98, pbr="lino", pbr_tile=0.22, pbr_normal=0.8, sheen=0.6); si = mat(nm + "_sisal", (196, 170, 126), rough=0.9, pbr="lino", pbr_tile=0.06, pbr_normal=1.0); os_ = mat(nm + "_hueco", (38, 32, 28), rough=1.0)
    q = lambda x0, x1, y0, y1, a, b, m, bev=0.015, k="tabla": caja(f"{nm}_{k}", *((y0, y1, x0, x1) if giro else (x0, x1, y0, y1)), a, b, m, bev=bev); r = 0.045; r_ = lambda x, y: (y, x) if giro else (x, y)
    poste = lambda x, y, a, b: cil(nm + "_poste", (*r_(x, y), a), (*r_(x, y), b), r, si, seg=24); h1, h2 = z0 + 0.42 * A, z0 + 0.74 * A
    P = [q(-W, W, -D, D, z0, z0 + 0.04, pe), q(-W, W * 0.9, -D * 0.85, D * 0.9, h1, h1 + 0.035, pe), q(-W * 0.95, W * 0.55, -D * 0.55, D * 0.9, h2, h2 + 0.035, pe)]
    P += [poste(x * W * 0.72, y * D * 0.62, z0 + 0.03, h1) for x, y in ((-1, 1), (1, 1), (1, -1))] + [poste(-W * 0.72, D * 0.62, h1 + 0.03, h2), poste(W * 0.40, D * 0.62, h1 + 0.03, h2), poste(W * 0.40, D * 0.40, h2 + 0.03, z1 - 0.07)]
    ca = min(0.32, W * 0.8); P += [q(-W * 0.85, -W * 0.85 + ca, -D * 0.45, D * 0.45, h1 + 0.03, h1 + 0.03 + min(0.26, h2 - h1 - 0.05), pe, 0.05, "caseta")]
    cx, cy = -W * 0.85 + ca / 2, -D * 0.45; P.append(cil(nm + "_puerta", (*r_(cx, cy - 0.003), h1 + 0.13), (*r_(cx, cy + 0.02), h1 + 0.13), 0.075, os_, seg=32))
    P += [cil(nm + "_cama", (*r_(W * 0.40, D * 0.40), z1 - 0.08), (*r_(W * 0.40, D * 0.40), z1), min(0.17, D * 0.9), pe, seg=36, r1=min(0.20, D * 1.0))]
    xs = -W * 0.45                                                            # la escalerita, del suelo a la primera tabla
    for s in (-1, 1): P.append(cil(nm + "_larguero", (*r_(xs + s * 0.10, -D - 0.10), z0 + 0.01), (*r_(xs + s * 0.10, -D * 0.80), h1 + 0.02), 0.014, pe, seg=12))
    for k in (0.2, 0.42, 0.64, 0.86): y = -D - 0.10 + (0.10 + 0.2 * D) * k; z = z0 + (h1 - z0) * k; P.append(cil(nm + "_peldano", (*r_(xs - 0.10, y), z), (*r_(xs + 0.10, y), z), 0.013, pe, seg=12))
    return P


def cuna_pro(o, ex, ey, z0, z1):
    """(30 dic) la cuna: cuatro postes, barandilla redondeada con sus barrotes en los cuatro lados, somier y un colchón fino con la sábana ajustada"""
    nm = f"obj{o['id']}"; d = o.get("cama") or {}; W, L = max(0.27, min(ex, ey)) - 0.012, max(ex, ey) - 0.012; giro = ex > ey; h = max(0.75, min(1.05, z1)); zc = max(0.22, min(h - 0.22, d.get("alto_colchon", 0.45))); c = d.get("color_armazon") or (238, 236, 231); m = acabado(nm + "_armazon", c); P = []
    P += [caja(nm + "_poste", sx * (W - 0.02) - 0.02, sx * (W - 0.02) + 0.02, sy * (L - 0.02) - 0.02, sy * (L - 0.02) + 0.02, 0.0, h + 0.004, m, bev=0.008) for sx in (-1, 1) for sy in (-1, 1)]
    zb = max(0.14, zc - 0.20)
    for s in (-1, 1):
        P += [caja(nm + "_barandilla", s * (W - 0.02) - 0.014, s * (W - 0.02) + 0.014, -L + 0.03, L - 0.03, h - 0.045, h, m, bev=0.010), caja(nm + "_larguero", s * (W - 0.02) - 0.011, s * (W - 0.02) + 0.011, -L + 0.03, L - 0.03, zb, zb + 0.045, m, bev=0.005), caja(nm + "_barandilla", -W + 0.03, W - 0.03, s * (L - 0.02) - 0.014, s * (L - 0.02) + 0.014, h - 0.045, h, m, bev=0.010), caja(nm + "_larguero", -W + 0.03, W - 0.03, s * (L - 0.02) - 0.011, s * (L - 0.02) + 0.011, zb, zb + 0.045, m, bev=0.005)]
        n = max(6, round(2 * L / 0.085)); P += [cil(nm + "_barrote", (s * (W - 0.02), -L + 0.03 + (2 * L - 0.06) * (k + 1) / (n + 1), zb + 0.04), (s * (W - 0.02), -L + 0.03 + (2 * L - 0.06) * (k + 1) / (n + 1), h - 0.04), 0.0085, m, seg=14) for k in range(n)]
        n = max(3, round(2 * W / 0.085)); P += [cil(nm + "_barrote", (-W + 0.03 + (2 * W - 0.06) * (k + 1) / (n + 1), s * (L - 0.02), zb + 0.04), (-W + 0.03 + (2 * W - 0.06) * (k + 1) / (n + 1), s * (L - 0.02), h - 0.04), 0.0085, m, seg=14) for k in range(n)]
    SA = mat(nm + "_sabana", d.get("color_colcha") or (225, 226, 228), rough=0.92, sheen=0.4, pbr="lino", pbr_tile=0.2, pbr_normal=0.3)
    P += [caja(nm + "_somier", -W + 0.035, W - 0.035, -L + 0.035, L - 0.035, zc - 0.135, zc - 0.11, m), blando_pro(nm + "_colchon", -W + 0.036, W - 0.036, -L + 0.036, L - 0.036, zc - 0.11, zc, SA, 0.030, 0.003)]
    return enmarcar(P, "x0" if giro else "y0")
