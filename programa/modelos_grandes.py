# (29 dic) Lo que no se sabía dibujar y salía como otra cosa: el espejo de pie (una lámpara de trípode) y el piano (nada). Se carga con exec dentro de constructor_blender.py. Marco del mueble: x a lo ancho, el frente en -y.
def _patin(n, x, F, m, r=0.016):
    """una pata de espejo de pie: baja del montante y se abre hacia delante y hacia atrás, con la punta hacia arriba"""
    P = []
    for s in (-1, 1): P.append(tubo_por(f"{n}_pata", [(x, 0.0, 0.26), (x, s * F * 0.28, 0.235), (x, s * F * 0.55, 0.14), (x, s * F * 0.82, 0.045), (x, s * F, 0.018), (x, s * (F + 0.02), 0.026)], r, m))
    return P


def espejo_pie_pro(o, ex, ey, z0, z1):
    """dos montantes con sus remates y sus patas, y la luna basculante entre ellos"""
    n = f"obj{o['id']}"; W, F = max(0.20, min(0.45, ex)), max(0.18, min(0.32, ey)); al = z1 - z0; m = acabado(n + "_madera", o.get("color") or (120, 72, 40), madera=True) if o.get("madera", True) else mat(n + "_marco", o.get("color") or (230, 228, 222), rough=0.35); a = 0.014; P = []
    hp = al * 0.80
    for s in (-1, 1):
        x = s * (W - a); P += [caja(n + "_montante", x - a, x + a, -a, a, 0.20, hp, m, bev=0.004), torno(n + "_remate", [(0.0, hp), (0.014, hp), (0.010, hp + 0.018), (0.017, hp + 0.036), (0.006, hp + 0.062), (0.0, hp + 0.07)], m, c=(x, 0, 0), seg=20)]; P += _patin(n, x, F, m)
        P.append(cil(n + "_pomo", (x + s * a, 0, hp * 0.62), (x + s * (a + 0.022), 0, hp * 0.62), 0.012, mat("laton_viejo", (176, 140, 76), rough=0.3, metal=1.0), seg=16))
    P.append(caja(n + "_travesano", -W + a, W - a, -0.010, 0.010, 0.225, 0.262, m, bev=0.004)); w = W - 2 * a - 0.012; zb, zt = 0.31, al - 0.01; zc = hp * 0.62; k = 28; inc = math.radians(6)
    def borde(w_, z_a, z_b, f=0.11):                                          # la luna, con la cabeza en arco
        L = [(-w_, z_a), (w_, z_a)]; r = min(f, w_ * 0.9)
        return L + [(w_ * math.cos(math.pi * i / k), z_b - r + r * math.sin(math.pi * i / k)) for i in range(k + 1)]
    def gira(y, z): return y * math.cos(inc) - (z - zc) * math.sin(inc), zc + (z - zc) * math.cos(inc) + y * math.sin(inc)
    A, B = borde(w, zb, zt), borde(w - 0.034, zb + 0.034, zt - 0.034); N = len(A); V = []
    for y, Q in ((-0.013, A), (-0.013, B), (0.013, A), (-0.008, B)): V += [(x, *gira(y, z)) for x, z in Q]
    C = []
    for i in range(N): j = (i + 1) % N; C += [(i, j, N + j, N + i), (2 * N + i, 2 * N + j, j, i), (N + i, N + j, 3 * N + j, 3 * N + i)]
    P.append(malla(n + "_marco", V, C + [tuple(range(3 * N - 1, 2 * N - 1, -1))], [m])); P.append(malla(n + "_luna", V[3 * N:], [tuple(range(N))], [m_espejo()])); return P


def _teclas(n, x0, x1, y0, y1, z):
    """52 blancas y sus negras"""
    BL, NE = mat("marfil", (240, 238, 230), rough=0.2), mat("tecla_negra", (16, 16, 17), rough=0.25); P = [caja(n + "_blancas", x0, x1, y0, y1, z, z + 0.018, BL)]; a = (x1 - x0) / 52
    for i in range(1, 52): P.append(caja(n + "_junta", x0 + i * a - 0.0006, x0 + i * a + 0.0006, y0 - 0.0005, y1, z + 0.004, z + 0.0185, NE))
    for i in range(51):
        if (i + 5) % 7 not in (1, 5): P.append(caja(n + "_negras", x0 + (i + 1) * a - 0.0055, x0 + (i + 1) * a + 0.0055, y0 + 0.052, y1, z + 0.018, z + 0.029, NE, bev=0.002))
    return P


def piano_pro(o, ex, ey, z0, z1):
    """de cola (la tapa levantada si llega a 1,2 m) o de pared, según lo hondo que es"""
    n = f"obj{o['id']}"; c = o.get("color") or (18, 18, 19); oscuro = max(c) < 90; LA = mat(n + "_laca", (14, 14, 15) if oscuro else c, rough=0.08 if oscuro else 0.3, coat=0.6); LT = mat("laton_piano", (190, 152, 82), rough=0.25, metal=1.0); al = z1 - z0; P = []; W = 0.74
    if ey < 0.45:                                                             # de pared
        F = max(0.27, ey); H_ = min(1.32, max(1.05, al)); yf = -F; P += [caja(n + "_caja", -W, W, yf + 0.22, F, 0.06, H_ - 0.02, LA, bev=0.006), caja(n + "_tapa", -W - 0.012, W + 0.012, yf + 0.20, F, H_ - 0.02, H_, LA, bev=0.006), caja(n + "_mesa", -W, W, yf, yf + 0.24, 0.60, 0.665, LA, bev=0.006), caja(n + "_atril", -0.42, 0.42, yf + 0.185, yf + 0.20, 0.80, 1.02, LA, bev=0.004), caja(n + "_zocalo", -W, W, yf + 0.20, F, 0.0, 0.07, LA)]
        P += _teclas(n, -0.615, 0.615, yf + 0.03, yf + 0.18, 0.665)
        for s in (-1, 1): P += [caja(n + "_brazo", s * W - (0.05 if s > 0 else 0), s * W + (0 if s > 0 else 0.05), yf, yf + 0.24, 0.60, 0.74, LA, bev=0.012), caja(n + "_columna", s * (W - 0.03) - 0.03, s * (W - 0.03) + 0.03, yf + 0.01, yf + 0.07, 0.0, 0.60, LA, bev=0.01)]
        for x in (-0.09, 0.0, 0.09): P.append(caja(n + "_pedal", x - 0.014, x + 0.014, yf + 0.13, yf + 0.23, 0.045, 0.055, LT, bev=0.004))
        return P
    F = max(0.72, min(1.35, ey)); yf = -F; L = 2 * F; k = 40                                                              # de cola: el lado de los graves, recto; el de los agudos, en curva
    def planta(d=0.0):
        S = [(-W + d, yf + d), (W - d, yf + d), (W - d, yf + 0.42 * L)]; a, b, c_, e = np.array([W - d, yf + 0.42 * L]), np.array([W - d, yf + 0.70 * L]), np.array([0.02, yf + 0.62 * L]), np.array([-0.16, yf + 0.97 * L - d])
        for i in range(1, k): t = i / k; S.append(tuple((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c_ + t ** 3 * e))
        cx, r = (-0.16 - W + d) / 2, (W - d - 0.16) / 2
        for i in range(k // 2 + 1): t = math.pi * i / (k // 2); S.append((cx + r * math.cos(t), yf + 0.97 * L - d + (0.03 * L) * math.sin(t)))
        return S
    def losa(nm, S, za, zb, m): N = len(S); return malla(nm, [(x, y, za) for x, y in S] + [(x, y, zb) for x, y in S], [tuple(range(N - 1, -1, -1)), tuple(range(N, 2 * N))] + [(i, (i + 1) % N, N + (i + 1) % N, N + i) for i in range(N)], [m])
    zf, zt = 0.63, 0.97; S, D = planta(), planta(0.022); N = len(S); cu = [p for p in range(N) if S[p][1] > yf + 0.30]; aro = [(x, y, z) for z in (zf, zt) for x, y in S] + [(x, y, z) for z in (zf + 0.05, zt) for x, y in D]; C = []
    for i in range(N):
        j = (i + 1) % N
        if i == 0: continue                                                   # delante va el teclado
        C += [(i, j, N + j, N + i), (N + i, N + j, 3 * N + j, 3 * N + i), (3 * N + i, 3 * N + j, 2 * N + j, 2 * N + i)]
    P += [malla(n + "_aro", aro, C, [LA]), losa(n + "_fondo", S, zf - 0.03, zf + 0.05, LA), losa(n + "_tabla", [(x, max(y, yf + 0.36)) for x, y in planta(0.03)], zf + 0.13, zf + 0.14, mat("tabla_armonica", (196, 148, 88), rough=0.3)), losa(n + "_arpa", [(x * 0.94, max(y * 0.97, yf + 0.40)) for x, y in planta(0.05)], zf + 0.185, zf + 0.20, LT)]
    P += [caja(n + "_frente", -W, W, yf + 0.24, yf + 0.262, 0.73, zt, LA), caja(n + "_barra", -W, W, yf, yf + 0.03, zf, 0.70, LA, bev=0.005), caja(n + "_atril", -0.40, 0.40, yf + 0.30, yf + 0.312, zt - 0.02, zt + 0.22, LA, bev=0.004)] + _teclas(n, -0.615, 0.615, yf + 0.045, yf + 0.20, 0.705)
    for s in (-1, 1): P.append(caja(n + "_brazo", min(s * W, s * 0.63), max(s * W, s * 0.63), yf, yf + 0.27, zf, 0.80, LA, bev=0.012))
    for x, y in ((-W + 0.12, yf + 0.20), (W - 0.12, yf + 0.20), (-0.42, yf + 0.86 * L)): P += [torno(n + "_pata", [(0.0, 0.05), (0.035, 0.05), (0.032, 0.12), (0.062, 0.52), (0.066, 0.60), (0.0, 0.60)], LA, c=(x, y, 0), seg=28), torno(n + "_rueda", [(0.0, 0.0), (0.02, 0.0), (0.024, 0.025), (0.018, 0.055), (0.0, 0.055)], LT, c=(x, y, 0), seg=16)]
    P += [caja(n + "_lira", -0.10, 0.10, yf + 0.36, yf + 0.40, 0.10, zf, LA, bev=0.01)] + [caja(n + "_pedal", x - 0.012, x + 0.012, yf + 0.26, yf + 0.37, 0.09, 0.10, LT, bev=0.004) for x in (-0.06, 0.0, 0.06)]
    T = [p for p in S if p[1] >= yf + 0.34]; T = [(W, yf + 0.34)] + [p for p in T if p[0] > -W + 0.001 or p[1] > yf + 0.5 * L] + [(-W, yf + 0.34)]; ab = math.radians(34) if al > 1.15 else 0.0; V = []      # la tapa: gira por el lado recto
    for g_ in (0.0, 0.018):
        for x, y in T: d = x + W; V.append((-W + d * math.cos(ab) - g_ * math.sin(ab), y, zt + d * math.sin(ab) + g_ * math.cos(ab)))
    N = len(T); P.append(malla(n + "_tapa", V, [tuple(range(N - 1, -1, -1)), tuple(range(N, 2 * N))] + [(i, (i + 1) % N, N + (i + 1) % N, N + i) for i in range(N)], [LA])); P.append(caja(n + "_tapa_delante", -W, W, yf + 0.27, yf + 0.55 if not ab else yf + 0.34, zt, zt + 0.018, LA, bev=0.003))
    if ab: x = W - 0.12; P.append(cil(n + "_varilla", (x, yf + 0.40 * L, zt), (-W + (x + W) * math.cos(ab), yf + 0.42 * L, zt + (x + W) * math.sin(ab)), 0.008, LA, seg=10))
    return P


def barra_pro(o, ex, ey, z0, z1):
    """la barra de un bar o una isla alta: tablero grueso que vuela, los lados que se ven cerrados con sus cuarterones, y los abiertos con baldas"""
    n = f"obj{o['id']}"; q = o["mostrador"]; TA = acabado(n + "_tab", o.get("color_tablero") or o.get("color") or (190, 140, 90), madera=es_madera(o.get("color_tablero") or o.get("color") or (190, 140, 90))); g = 0.05; P = [caja(n + "_tablero", -ex, ex, -ey, ey, z1 - g, z1, TA, bev=0.008)]; zt = z1 - g
    me = {k: min(0.30, max(0.03, (q.get(k) or {}).get("mete", 0.05))) for k in ("x0", "x1", "y0", "y1")}; X0, X1, Y0, Y1 = -ex + me["x0"], ex - me["x1"], -ey + me["y0"], ey - me["y1"]; ce = [k for k in ("x0", "x1", "y0", "y1") if k in q]; pr = max(q, key=lambda k: q[k]["cubre"] * (2 if k[0] == ("y" if ex >= ey else "x") else 1)); c0 = q[pr]["color"] or (150, 140, 130)
    MA = lambda k: acabado(f"{n}_{k}", tuple((q.get(k) or {}).get("color") or c0)); e = 0.03; IN = mat(n + "_dentro", tuple(int(v * 0.75) for v in c0), rough=0.6)
    lados_ = dict(x0=(X0, X0 + e, Y0, Y1), x1=(X1 - e, X1, Y0, Y1), y0=(X0, X1, Y0, Y0 + e), y1=(X0, X1, Y1 - e, Y1))
    for k in ce:
        a, b, c, d = lados_[k]; m = MA(k); P.append(caja(n + "_lado", a, b, c, d, 0.0, zt, m)); L = (b - a) if k[0] == "y" else (d - c); h = max(1, round(L / 0.65)); s = -1 if k[1] == "0" else 1; j = 0.012      # bastidor: montantes, zócalo y travesaño
        def tira(u0, u1, za, zb):
            y = (c if s < 0 else d); x = (a if s < 0 else b); P.append(caja(n + "_moldura", a + u0, a + u1, min(y, y + s * j), max(y, y + s * j), za, zb, m, bev=0.003) if k[0] == "y" else caja(n + "_moldura", min(x, x + s * j), max(x, x + s * j), c + u0, c + u1, za, zb, m, bev=0.003))
        tira(0, L, 0.0, 0.14); tira(0, L, zt - 0.09, zt)
        for i in range(h + 1): u = i * L / h; tira(max(0, u - 0.04), min(L, u + 0.04), 0.14, zt - 0.09)
    for k in ("x0", "x1") if ex >= ey else ("y0", "y1"):                      # los costados que no se ven cerrados: un pie en cada punta
        if k not in ce: a, b, c, d = lados_[k]; P.append(caja(n + "_costado", a, b, c, d, 0.0, zt, MA(pr)))
    if any(k not in ce for k in (("y0", "y1") if ex >= ey else ("x0", "x1"))):
        for z in (0.10, 0.10 + (zt - 0.10) * 0.5): P.append(caja(n + "_balda", X0 + 0.01, X1 - 0.01, Y0 + 0.01, Y1 - 0.01, z, z + 0.025, IN))
    return P
