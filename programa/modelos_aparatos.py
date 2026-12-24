# (24 dic) Los aparatos de la encimera. Eran una caja con la foto borrosa pegada delante (y de lado, una caja marrón): la cafetera exprés, la de cápsulas, la de filtro, la italiana, la tostadora, el microondas, el altavoz y la impresora.
# Marco de cada pieza: el frente mira a −y, x hacia la derecha, z hacia arriba; w y f son medio ancho y medio fondo.
def _cuerpo_ap(nm, d):
    """de qué está hecho por fuera, según se ve en sus fotos"""
    c = tuple(d["color"]); q = d.get("acabado")
    if q == "acero": return mat(nm + "_acero", (202, 202, 204), metal=1.0, rough=0.27)
    if q == "negro" or q is None and max(c) < 75: return mat(nm + "_negro", (30, 30, 32), rough=0.30, coat=0.35)
    if q == "blanco": return mat(nm + "_blanco", (238, 237, 233), rough=0.28, coat=0.4)
    return mat(nm + "_color", c, rough=0.30, coat=0.4)


def _bloque(nm, x0, x1, y0, y1, z0, z1, m, exp=7.0, r=0.006, seg=48):
    """un cuerpo con las esquinas redondeadas también vistas desde arriba, y los cantos de arriba y abajo matados"""
    cx, cy, a, b = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2; r = min(r, 0.3 * (z1 - z0), 0.5 * a, 0.5 * b); S = [(z0, cx, cy, a - r, b - r, exp)]
    for t in (0.35, 0.75, 1.0): S.append((z0 + r * (1 - math.cos(t * math.pi / 2)), cx, cy, a - r * (1 - math.sin(t * math.pi / 2)), b - r * (1 - math.sin(t * math.pi / 2)), exp))
    for t in (1.0, 0.75, 0.35): S.append((z1 - r * (1 - math.cos(t * math.pi / 2)), cx, cy, a - r * (1 - math.sin(t * math.pi / 2)), b - r * (1 - math.sin(t * math.pi / 2)), exp))
    S.append((z1, cx, cy, a - r, b - r, exp)); return loft(nm, S, m, seg=seg, exp=exp)


def cafetera_expres(nm, w, h, f, AC, NE, ME):
    w, f, h = min(0.20, max(0.12, w)), min(0.19, max(0.14, f)), min(0.44, max(0.27, h)); zb, zc = 0.070, h * 0.64; y1 = -f + 0.012
    P = [_bloque(nm + "_base", -w, w, -f, f, 0.010, zb, AC), _bloque(nm + "_espalda", -w, w, f - 0.78 * f, f, zb - 0.004, h, AC), _bloque(nm + "_cabeza", -w, w, y1, f, zc, h, AC, r=0.010), caja(nm + "_bandeja", -w + 0.016, w - 0.016, -f + 0.010, 0.18 * f, zb, zb + 0.0016, NE)]
    n = max(6, int((2 * w - 0.04) / 0.018)); P += [caja(nm + "_rejilla", -w + 0.022 + i * (2 * w - 0.044) / (n - 1) - 0.0022, -w + 0.022 + i * (2 * w - 0.044) / (n - 1) + 0.0022, -f + 0.014, 0.17 * f, zb + 0.0016, zb + 0.0042, ME, bev=0.0008) for i in range(n)]
    P += [cil(nm + "_pie", (sx * (w - 0.03), sy * (f - 0.03), 0), (sx * (w - 0.03), sy * (f - 0.03), 0.012), 0.012, NE) for sx in (-1, 1) for sy in (-1, 1)]
    gx, gy = -0.16 * w, -0.34 * f; P += [cil(nm + "_grupo", (gx, gy, zc + 0.004), (gx, gy, zc - 0.022), 0.036, ME, seg=36), cil(nm + "_portafiltro", (gx, gy, zc - 0.022), (gx, gy, zc - 0.046), 0.034, ME, seg=36, r1=0.026), cil(nm + "_cuello", (gx, gy - 0.026, zc - 0.034), (gx, gy - 0.062, zc - 0.036), 0.007, ME, seg=16),
          cil(nm + "_mango", (gx, gy - 0.058, zc - 0.036), (gx, gy - 0.160, zc - 0.048), 0.0125, NE, seg=20, r1=0.0155)] + [cil(nm + "_pico", (gx + s * 0.010, gy, zc - 0.044), (gx + s * 0.013, gy, zc - 0.066), 0.0045, ME, seg=12) for s in (-1, 1)]
    vx = w - 0.034; P += [_tubo(nm + "_vapor", [(vx, gy, zc + 0.004), (vx, gy, zc - 0.018), (vx + 0.004, gy - 0.010, zc - 0.034), (vx + 0.008, gy - 0.024, zc - 0.10), (vx + 0.010, gy - 0.032, zb + 0.035)], 0.0042, ME, cerrado=False, seg=12), cil(nm + "_goma", (vx + 0.0085, gy - 0.026, zc - 0.095), (vx + 0.0072, gy - 0.020, zc - 0.060), 0.0068, NE, seg=14)]
    zm = (zc + h) / 2; P += [cil(nm + "_reloj", (0, y1, zm), (0, y1 - 0.006, zm), 0.027, ME, seg=40), cil(nm + "_esfera", (0, y1 - 0.0062, zm), (0, y1 - 0.0068, zm), 0.0235, mat("esfera_reloj", (240, 238, 230), rough=0.3), seg=40), cil(nm + "_aguja", (0, y1 - 0.0072, zm), (-0.012, y1 - 0.0072, zm + 0.013), 0.0009, NE, seg=6)]
    P += [cil(nm + "_boton", (s * x, y1, zm), (s * x, y1 - 0.005, zm), 0.0105, ME, seg=24) for s in (-1, 1) for x in (0.42 * w, 0.66 * w)] + [cil(nm + "_mando", (w - 0.002, -0.35 * f, zm), (w + 0.016, -0.35 * f, zm), 0.019, NE, seg=28)]
    P += [_tubo(nm + "_baranda", [(sx * (w - 0.014), sy * (f - 0.016), h + 0.018) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 0.0024, ME, seg=10)] + [cil(nm + "_poste", (sx * (w - 0.014), sy * (f - 0.016), h - 0.002), (sx * (w - 0.014), sy * (f - 0.016), h + 0.018), 0.0022, ME, seg=10) for sx in (-1, 1) for sy in (-1, 1)]
    return P


def cafetera_capsulas(nm, w, h, f, CU, NE, ME):
    w, f, h = min(0.085, max(0.055, w)), min(0.19, max(0.14, f)), min(0.32, max(0.22, h)); P = [_bloque(nm + "_base", -w, w, -f, f, 0.004, 0.028, NE, exp=5), _bloque(nm + "_cuerpo", -w, w, -0.10 * f, 0.62 * f, 0.026, h * 0.80, CU, exp=5, r=0.02), _bloque(nm + "_cabeza", -w * 0.94, w * 0.94, -0.62 * f, 0.62 * f, h * 0.58, h * 0.95, CU, exp=5, r=0.028)]
    P += [cil(nm + "_rejilla", (0, -0.52 * f, 0.028), (0, -0.52 * f, 0.031), 0.046, ME, seg=36), cil(nm + "_salida", (0, -0.44 * f, h * 0.59), (0, -0.44 * f, h * 0.52), 0.013, NE, seg=20, r1=0.009), _bloque(nm + "_deposito", -w * 0.92, w * 0.92, 0.60 * f, f, 0.03, h * 0.84, mat("vidrio_deposito", (214, 224, 228), rough=0.05, transm=0.85), exp=5, r=0.01)]
    a = [math.pi * i / 10 for i in range(11)]; P += [_tubo(nm + "_palanca", [(-w * 0.86 * math.cos(q), -0.20 * f - 0.30 * f * math.sin(q), h * 0.93 + 0.026 * math.sin(q)) for q in a], 0.0052, ME, cerrado=False, seg=12)] + [cil(nm + "_boton", (s * 0.020, -0.05 * f, h * 0.948), (s * 0.020, -0.05 * f, h * 0.953), 0.008, NE, seg=20) for s in (-1, 1)]; return P


def cafetera_filtro(nm, w, h, f, CU, NE, ME):
    w, f, h = min(0.13, max(0.085, w)), min(0.14, max(0.10, f)), min(0.40, max(0.28, h)); V = mat("vidrio_jarra", (228, 236, 236), rough=0.03, transm=1.0); CA = mat("cafe", (38, 22, 14), rough=0.12, coat=0.5); y = -0.22 * f; zt = h * 0.66; r = min(0.066, 0.86 * w); hj = zt - 0.075
    P = [_bloque(nm + "_base", -w, w, -f, f, 0.004, 0.036, CU, exp=6), _bloque(nm + "_espalda", -w, w, 0.42 * f, f, 0.030, h, CU, exp=6), _bloque(nm + "_cabeza", -w, w, -f, f, zt, h, CU, exp=6, r=0.014), cil(nm + "_placa", (0, y, 0.036), (0, y, 0.040), r * 1.06, NE, seg=40)]
    pf = [(0.001, 0.0), (0.78 * r, 0.0), (0.96 * r, 0.12 * hj), (r, 0.34 * hj), (0.90 * r, 0.66 * hj), (0.66 * r, 0.92 * hj), (0.68 * r, hj)]
    P += [torno(nm + "_jarra", pf + [(a - 0.0022, b) for a, b in pf[:0:-1]] + [(0.001, 0.003)], V, c=(0, y, 0.041), seg=48, tapas=False), torno(nm + "_cafe", [(0.001, 0.004), (0.76 * r, 0.004), (0.93 * r, 0.12 * hj), (0.965 * r, 0.34 * hj), (0.93 * r, 0.50 * hj), (0.001, 0.50 * hj)], CA, c=(0, y, 0.041), seg=48), torno(nm + "_tapa", [(0.001, hj), (0.70 * r, hj), (0.70 * r, hj + 0.010), (0.001, hj + 0.016)], NE, c=(0, y, 0.041), seg=40),
          _tubo(nm + "_asa", [(0, y - 0.66 * r, 0.041 + 0.93 * hj), (0, y - 1.24 * r, 0.041 + 0.90 * hj), (0, y - 1.44 * r, 0.041 + 0.62 * hj), (0, y - 1.30 * r, 0.041 + 0.30 * hj), (0, y - 1.02 * r, 0.041 + 0.24 * hj)], 0.0065, NE, cerrado=False, seg=12), cil(nm + "_interruptor", (0.6 * w, -f, 0.020), (0.6 * w, -f - 0.003, 0.020), 0.007, NE, seg=20)]
    return P


def cafetera_italiana(nm, h, AL, NE):
    h = min(0.26, max(0.14, h)); r = 0.255 * h; P = [torno(nm + "_abajo", [(0, 0), (1.05 * r, 0), (0.86 * r, 0.42 * h)], AL, seg=8), torno(nm + "_aro", [(0.88 * r, 0.42 * h), (0.92 * r, 0.43 * h), (0.92 * r, 0.47 * h), (0.88 * r, 0.48 * h)], AL, seg=40), torno(nm + "_arriba", [(0.80 * r, 0.48 * h), (1.08 * r, 0.88 * h), (0.30 * r, 0.955 * h), (0, 0.96 * h)], AL, seg=8), torno(nm + "_pomo", [(0, 0.95 * h), (0.16 * r, 0.955 * h), (0.20 * r, 0.99 * h), (0, h)], NE, seg=20)]
    for o_ in (P[0], P[2]):
        for p_ in o_.data.polygons: p_.use_smooth = False                     # ochavada: con las caras planas
    return P + [_tubo(nm + "_asa", [(0, 0.92 * r, 0.84 * h), (0, 1.75 * r, 0.87 * h), (0, 1.95 * r, 0.80 * h), (0, 1.80 * r, 0.50 * h)], 0.115 * r, NE, cerrado=False, seg=12)]


def tostadora(nm, w, h, f, CU, NE, ME):
    w, f, h = min(0.20, max(0.13, w)), min(0.15, max(0.075, f)), min(0.24, max(0.16, h)); cu = f > 0.105; n = 2 if w > 0.145 or cu else 1
    P = [_bloque(nm + "_zocalo", -w + 0.004, w - 0.004, -f + 0.004, f - 0.004, 0.004, 0.024, NE, exp=6), _bloque(nm + "_cuerpo", -w, w, -f, f, 0.020, h, CU, exp=6, r=0.022)]
    fi = (-0.40 * f, 0.40 * f) if cu else (-0.30 * f, 0.30 * f)                # las ranuras, dos seguidas en las de cuatro rebanadas
    for y in fi:
        for x0, x1 in (((-w + 0.030, -0.008), (0.008, w - 0.030)) if cu and w > 0.145 else ((-w + 0.034, w - 0.034),)): P += [caja(nm + "_cerco", x0 - 0.004, x1 + 0.004, y - 0.0185, y + 0.0185, h - 0.002, h + 0.0012, ME, bev=0.001), caja(nm + "_ranura", x0, x1, y - 0.0145, y + 0.0145, h - 0.001, h + 0.0016, mat("hueco_negro", (6, 6, 7), rough=0.9))]
    for i in range(n):
        x = 0.0 if n == 1 else (i - 0.5) * w; P += [caja(nm + "_guia", x - 0.0035, x + 0.0035, -f - 0.0012, -f + 0.002, 0.42 * h, 0.84 * h, NE), _bloque(nm + "_palanca", x - 0.019, x + 0.019, -f - 0.024, -f - 0.002, 0.74 * h, 0.74 * h + 0.013, NE, exp=5, r=0.004), cil(nm + "_mando", (x, -f + 0.001, 0.25 * h), (x, -f - 0.013, 0.25 * h), 0.0145, ME, seg=28)] + [cil(nm + "_boton", (x + s * 0.030, -f + 0.001, z * h), (x + s * 0.030, -f - 0.003, z * h), 0.0048, ME, seg=16) for s in (-1, 1) for z in (0.22, 0.32)]
    return P


def microondas(nm, w, h, f, CU, NE, ME, mandos=True):
    w, f, h = min(0.30, max(0.20, w)), min(0.24, max(0.15, f)), min(0.36, max(0.22, h)); z0 = 0.012; xp = 0.52 * w; Y = -f; VI = mat("cristal_micro", (16, 17, 19), rough=0.06, coat=1.0); PA = CU if CU.name.endswith("_acero") else NE
    P = [caja(nm + "_cuerpo", -w, w, -f + 0.018, f, z0, h, CU, bev=0.006), caja(nm + "_puerta", -w, xp - 0.002, Y, Y + 0.0175, z0, h, PA, bev=0.004), caja(nm + "_cristal", -w + 0.030, xp - 0.052, Y - 0.0012, Y + 0.002, z0 + 0.034, h - 0.034, VI, bev=0.003), caja(nm + "_panel", xp + 0.001, w, Y, Y + 0.0175, z0, h, PA, bev=0.004), caja(nm + "_pantalla", xp + 0.016, w - 0.016, Y - 0.0010, Y + 0.002, h - 0.062, h - 0.030, VI, bev=0.002)]
    P += [caja(nm + "_hora", xp + 0.026 + i * 0.012, xp + 0.0335 + i * 0.012, Y - 0.0016, Y - 0.0010, h - 0.053, h - 0.039, mat("digitos", (92, 170, 255), emit=1.4)) for i in range(4) if xp + 0.036 + i * 0.012 < w - 0.018]
    P += [cil(nm + "_asa", (xp - 0.026, Y - 0.026, z0 + 0.036), (xp - 0.026, Y - 0.026, h - 0.036), 0.0062, ME, seg=16)] + [cil(nm + "_anclaje", (xp - 0.026, Y, z), (xp - 0.026, Y - 0.026, z), 0.0048, ME, seg=12) for z in (z0 + 0.052, h - 0.052)] + [cil(nm + "_pie", (sx * (w - 0.04), sy * (f - 0.05), 0), (sx * (w - 0.04), sy * (f - 0.05), z0 + 0.002), 0.013, NE) for sx in (-1, 1) for sy in (-1, 1)]
    xm = (xp + w) / 2; zs = np.linspace(z0 + 0.052, h - 0.105, 2)
    if mandos: P += [cil(nm + "_mando", (xm, Y, z), (xm, Y - 0.017, z), 0.0185, ME, seg=36, r1=0.0165) for z in zs]
    else: P += [caja(nm + "_tecla", xm - 0.026 + i * 0.019, xm - 0.012 + i * 0.019, Y - 0.0014, Y + 0.001, z, z + 0.0125, mat("tecla_micro", (70, 71, 74), rough=0.5), bev=0.001) for i in range(3) for z in np.linspace(z0 + 0.030, h - 0.088, 6)]
    return P


def altavoz(nm, w, h, f, c, clase, NE, ME):
    TE = mat(nm + "_rejilla", c if sum(c) > 60 else (24, 24, 26), rough=0.95, sheen=0.5)
    if clase == "redondo":
        r = min(0.10, max(0.040, (w + f) / 2)); h = min(0.26, max(0.05, h)); k = min(0.45 * r, 0.4 * h); return [torno(nm + "_base", [(0, 0), (0.90 * r, 0), (0.94 * r, 0.004), (0.94 * r, 0.010), (0, 0.010)], NE, seg=48), torno(nm, [(0, 0.010), (0.97 * r, 0.010), (r, 0.018)] + [(r - k + k * math.cos(a), h - k + k * math.sin(a)) for a in [math.pi * j / 16 for j in range(0, 8)]] + [(0.55 * r, h), (0, h)], TE, seg=64), cil(nm + "_mandos", (0, 0, h - 0.001), (0, 0, h + 0.0015), 0.52 * r, NE, seg=40)]
    if clase == "barra": w, h, f = max(0.22, w), min(0.10, h), min(0.06, f); return [_bloque(nm, -w, w, -f, f, 0.004, max(0.05, h), TE, exp=8, r=0.010)]
    if sum(c) < 520: TE = mat("rejilla_altavoz", (28, 28, 30), rough=0.95, sheen=0.4)      # la caja es de madera; la tela de delante, negra
    CU = mat(nm + "_caja", c, rough=0.45); P = [caja(nm, -w, w, -f + 0.004, f, 0, h, CU, bev=0.005), caja(nm + "_tela", -w + 0.005, w - 0.005, -f - 0.003, -f + 0.005, 0.006, h - 0.006, TE, bev=0.003)]
    return P


def impresora(nm, w, h, f, c, NE):
    w, f, h = min(0.27, max(0.18, w)), min(0.24, max(0.14, f)), min(0.34, max(0.13, h)); CL = mat(nm + "_cuerpo", c, rough=0.5); OS = mat(nm + "_tapa", tuple(int(0.82 * v) for v in c), rough=0.45); zt = h * 0.84
    return [_bloque(nm + "_abajo", -w, w, -f, f, 0.006, zt - 0.003, CL, exp=9, r=0.012), _bloque(nm + "_escaner", -w, w, -f, f, zt, h, OS, exp=9, r=0.010), caja(nm + "_salida", -0.62 * w, 0.62 * w, -f - 0.0012, -f + 0.004, 0.30 * h, 0.52 * h, mat("hueco_negro", (6, 6, 7), rough=0.9)), caja(nm + "_bandeja", -0.58 * w, 0.58 * w, -f - 0.070, -f + 0.002, 0.285 * h, 0.285 * h + 0.004, OS, bev=0.001), caja(nm + "_panel", -0.30 * w, 0.30 * w, -f - 0.003, -f + 0.002, 0.62 * h, 0.76 * h, mat("pantalla", (10, 11, 14), rough=0.08, coat=1.0), bev=0.002)]


def aparato(k, d):
    """→ piezas, o None si no es de los que tienen modelo"""
    nm = f"cosa{k}"; t, cl = d["tipo"], d["aparato"]; w, h, f = d["an"] / 2, d["al"], d["fo"] / 2; NE = mat("plastico_negro", (26, 26, 28), rough=0.45); ME = mat("acero_pulido", (206, 206, 208), metal=1.0, rough=0.16); CU = _cuerpo_ap(nm, d)
    if t == "cafetera": return cafetera_expres(nm, w, h, f, CU, NE, ME) if cl == "expres" else cafetera_capsulas(nm, w, h, f, CU, NE, ME) if cl == "capsulas" else cafetera_filtro(nm, w, h, f, CU, NE, ME) if cl == "filtro" else cafetera_italiana(nm, h, mat("aluminio", (190, 191, 194), metal=1.0, rough=0.34), NE)
    if t == "tostadora": return tostadora(nm, w, h, f, CU, NE, ME)
    if t == "microondas": return microondas(nm, w, h, f, CU, NE, ME, cl == "mandos")
    if t == "altavoz": return altavoz(nm, w, h, f, tuple(d["color"]), cl, NE, ME)
    if t == "impresora": return impresora(nm, w, h, f, (232, 231, 228) if d.get("acabado") == "blanco" else (44, 45, 48) if d.get("acabado") == "negro" else tuple(d["color"]), NE)
