# (25 dic) Las cosas pequeñas que faltaban: copas, vasos, platos, jarras, ollas, botes de jabón, rollo de cocina, mandos, bolsos, peluches… Y dos maneras de hacer cualquier otra:
# girando su silueta en un torno (jarrones, botellas, botes: su forma y sus colores, los de su foto) e inflándola (figuras, peluches, bolsos).
# Origen: el centro de la base; el frente mira a −y; w y f son medio ancho y medio fondo; h, el alto.
def m_cosa(nm, c, de=None):
    """de qué está hecha: cristal, metal, madera, mimbre, cerámica, piedra, tela o plástico"""
    c = tuple(int(v) for v in c)
    if de == "cristal": k = max(c) / 255 if max(c) else 1; return vidrio_fino(nm + "_vidrio", tuple(int(150 + 0.40 * v / max(0.4, k)) for v in c), turbio=0.02)
    if de == "metal": return mat(nm + "_metal", tuple(min(235, int(1.25 * v + 20)) for v in c), metal=1.0, rough=0.26)
    if de == "madera": return acabado(nm + "_madera", c, madera=True)
    if de == "mimbre": return mat(nm + "_mimbre", c, rough=0.9, bump=0.4)
    if de == "piedra": return mat(nm + "_piedra", c, rough=0.75)
    if de == "tela": return mat(nm + "_tela", c, rough=0.95, sheen=0.5)
    if de == "plastico": return mat(nm + "_plastico", c, rough=0.36, coat=0.2)
    return mat(nm + "_loza", c, rough=0.16, coat=0.6)


def suave_perfil(P, n=40):
    """el perfil [(radio, alto)] con más puntos y sin picos (Catmull-Rom)"""
    Q = [P[0]] + list(P) + [P[-1]]; out = []; k = max(2, int(n / max(1, len(P) - 1)))
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
        for j in range(k):
            t = j / k; q = [0.5 * (2 * b[e] + (c[e] - a[e]) * t + (2 * a[e] - 5 * b[e] + 4 * c[e] - d[e]) * t * t + (3 * b[e] - a[e] - 3 * c[e] + d[e]) * t ** 3) for e in (0, 1)]; out.append((max(0.0, q[0]), min(max(q[1], min(b[1], c[1])), max(b[1], c[1]))))
    return out + [P[-1]]


def torneado(nm, w, h, d, seg=64):
    """su silueta, girada: el perfil y los colores por franjas salen de la foto (siluetas.py)"""
    P = suave_perfil([(max(0.0015, r * w), z * h) for r, z in d["perfil"]]); B = d.get("bandas") or [(0.0, 1.0, d["color"], d.get("hecho"))]; out = []; cristal = any(b[3] == "cristal" for b in B if len(b) > 3)
    for k, b in enumerate(B):
        z0, z1 = b[0] * h, b[1] * h; en = lambda z: next((a[0] + (b_[0] - a[0]) * (z - a[1]) / max(1e-9, b_[1] - a[1]) for a, b_ in zip(P, P[1:]) if a[1] <= z <= b_[1]), P[-1][0]); T = [(en(z0), z0)] + [p for p in P if z0 + 1e-4 < p[1] < z1 - 1e-4] + [(en(z1), z1)]; m = m_cosa(f"{nm}_{k}", b[2], b[3] if len(b) > 3 else d.get("hecho"))
        if k == 0: T = [(0.0, T[0][1])] + T                                   # el culo
        if k == len(B) - 1 and not d.get("abierto"): T = T + [(0.0, T[-1][1])]
        elif k == len(B) - 1:                                                 # la boca: el borde y la pared de dentro
            e = 0.0025 + 0.02 * w; r = T[-1][0]; T += [(max(0.001, r - e), T[-1][1])] + [(max(0.001, x - e), z) for x, z in reversed(P) if 0.12 * h < z < T[-1][1] - 1e-4][::3] + [(0.0, 0.12 * h)]
        out.append(torno(f"{nm}_{k}", T, m, seg=seg, tapas=False))
    if cristal and d.get("dentro"): c, t = d["dentro"]; L = [(max(0.001, r - 0.004), z) for r, z in P if 0.006 < z < t * h]; out += [torno(nm + "_dentro", [(0.0, 0.006)] + L + [(0.0, L[-1][1])], mat(nm + "_liquido", c, rough=0.1, coat=0.5), seg=seg, tapas=False)] if L else []
    return out


def inflado(nm, w, h, f, d):
    """su silueta, inflada como un cojín, con su foto por delante (y en espejo por detrás)"""
    import numpy as _np
    G = _np.load(os.path.join(TEX, d["bulto"]))["g"].astype(float); H, W = G.shape; m = mat(nm + "_foto", tuple(d["color"]), img=d["img"], uv=True, rough=0.7 if d.get("hecho") != "ceramica" else 0.25, coat=0.0 if d.get("hecho") != "ceramica" else 0.4); vs, fs, uv, I = [], [], [], {}
    px = lambda i: -w + 2 * w * (i + 0.5) / W; pz = lambda j: h * (1 - (j + 0.5) / H)
    for s in (-1, 1):
        for j in range(H):
            for i in range(W):
                if G[j, i] > 0: I[(s, j, i)] = len(vs); vs.append((px(i), s * f * G[j, i], pz(j)))
        for j in range(H - 1):
            for i in range(W - 1):
                q = [(j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1)]
                if sum(G[a] > 0 for a in q) < 3: continue
                q = [a for a in q if G[a] > 0]; q = q if s < 0 else q[::-1]; fs.append(tuple(I[(s,) + a] for a in q)); uv += [((a[1] + 0.5) / W, 1 - (a[0] + 0.5) / H) for a in q]
    o = malla(nm, vs, fs, [m], uvs=uv, suave=True); b = o.modifiers.new("w", "WELD"); b.merge_threshold = 0.0012; r = o.modifiers.new("s", "SMOOTH"); r.factor = 0.5; r.iterations = 3; return [o]


def asa_c(nm, x, z0, z1, vuelo, r, m, seg=10, lado=1):
    """un asa en C, en el plano x-z"""
    n = 14; return _tubo(nm, [(x + lado * vuelo * math.sin(math.pi * k / n), 0, (z0 + z1) / 2 + (z1 - z0) / 2 * math.cos(math.pi * k / n)) for k in range(n + 1)], r, m, cerrado=False, seg=seg)


def plato(nm, w, h, f, d):
    CE = m_cosa(nm, d["color"], d.get("hecho") if d.get("hecho") in ("madera", "metal", "cristal") else None); n = 1 if h < 0.034 else min(8, max(2, int(h / 0.0085))); P = []; pf = [(0, 0), (0.55, 0), (0.58, 0.004), (0.68, 0.0065), (0.86, 0.0135), (1.0, 0.0200), (1.0, 0.0222), (0.86, 0.0160), (0.66, 0.0092), (0.60, 0.0082), (0, 0.0078)]
    for i in range(n): k = 1.0 - 0.006 * ((i * 7) % 3); P.append(torno(f"{nm}_{i}", [(r * w * k, 0.0088 * i + z) for r, z in pf], CE, seg=72))
    return P


def copa(nm, w, h, f, d):
    VI = vidrio_fino(nm + "_vidrio", (250, 253, 252)); r = min(w, 0.045); pf = [(0, 0), (0.86, 0), (0.88, 0.006), (0.40, 0.020), (0.11, 0.045), (0.085, 0.16), (0.085, 0.38), (0.14, 0.44), (0.60, 0.52), (0.92, 0.64), (1.0, 0.76), (0.93, 0.90), (0.84, 1.0), (0.81, 1.0), (0.89, 0.90), (0.96, 0.76), (0.88, 0.65), (0.55, 0.535), (0, 0.475)]
    return [torno(nm, [(a * r, b * h) for a, b in pf], VI, seg=56, tapas=False)]


def vaso(nm, w, h, f, d):
    VI = vidrio_fino(nm + "_vidrio", (250, 253, 252)); e = 0.0022; return [torno(nm, [(0, 0), (0.80 * w, 0), (0.84 * w, 0.004), (w, h), (w - e, h), (0.84 * w - e, 0.012), (0, 0.010)], VI, seg=56, tapas=False)]


def jarra(nm, w, h, f, d):
    r = 0.80 * w; m = m_cosa(nm, d["color"], d.get("hecho")); pf = [(r * a, h * z) for a, z in (d.get("perfil") or [(0.62, 0), (0.70, 0.02), (0.96, 0.22), (1.0, 0.40), (0.84, 0.66), (0.62, 0.84), (0.66, 1.0)])]; P = suave_perfil(pf); e = 0.004
    P = [(0, 0)] + P + [(P[-1][0] - e, h)] + [(max(0.002, x - e), z) for x, z in reversed(P[:-1]) if z > 0.10 * h][::2] + [(0, 0.10 * h)]; o = torno(nm, P, m, seg=64, tapas=False)
    for v in o.data.vertices:                                                 # el pico
        if v.co.z > 0.80 * h and v.co.x < 0: t = (v.co.z / h - 0.80) / 0.20; k = max(0.0, 1 - abs(v.co.y) / (0.45 * r)); v.co.x -= 0.22 * r * t * k ** 2
    return [o, asa_c(nm + "_asa", 0.72 * r, 0.20 * h, 0.86 * h, 0.62 * r, max(0.004, 0.035 * h), m)]


def tetera(nm, w, h, f, d):
    r = 0.62 * w; m = m_cosa(nm, d["color"], d.get("hecho")); zc = 0.82 * h; pf = [(0, 0), (0.52, 0), (0.58, 0.02), (0.90, 0.24), (1.0, 0.46), (0.88, 0.72), (0.52, 0.90), (0.36, 0.94), (0, 0.95)]; P = [torno(nm, [(a * r, b * zc) for a, b in suave_perfil(pf[1:-1])] and [(0, 0)] + [(a * r, b * zc) for a, b in suave_perfil(pf[1:-1])] + [(0, 0.95 * zc)], m, seg=64, tapas=False)]
    P += [torno(nm + "_tapa", [(0, 0.99 * zc), (0.34 * r, 0.955 * zc), (0.36 * r, 0.935 * zc), (0, 0.93 * zc)], m, seg=48, tapas=False), torno(nm + "_pomo", [(0, h), (0.07 * r, 0.985 * h), (0.10 * r, 0.93 * h), (0.05 * r, 0.985 * zc), (0, 0.985 * zc)], m, seg=24, tapas=False), asa_c(nm + "_asa", 0.80 * r, 0.26 * zc, 0.80 * zc, 0.60 * r, 0.05 * r, m)]
    n = 9; return P + [_tubo(nm + "_pico", [(-0.84 * r - 0.62 * r * k / n, 0, zc * (0.34 + 0.50 * (k / n) ** 1.5)) for k in range(n + 1)], 0.095 * r, m, cerrado=False, seg=14)]


def olla(nm, w, h, f, d):
    c = d["color"]; AC = mat(nm + "_acero", (200, 200, 202), metal=1.0, rough=0.24) if max(c) - min(c) < 34 and sum(c) > 210 else mat(nm + "_esmalte", c, rough=0.25, coat=0.4); r = min(w * 0.84, 0.17); hc = h * (0.78 if h > 0.09 else 1.0); e = 0.003; ME = mat("metal_olla", (190, 190, 192), metal=1.0, rough=0.3)
    P = [torno(nm, [(0, 0), (0.94 * r, 0), (r, 0.010), (r, hc - 0.004), (1.02 * r, hc), (r - e, hc), (r - e, 0.014), (0, 0.010)], AC, seg=72, tapas=False)]
    for s in (-1, 1): P.append(_tubo(nm + "_asa", [(s * (r - 0.002), -0.034, 0.80 * hc), (s * (r + 0.020), -0.036, 0.82 * hc), (s * (r + 0.032), -0.022, 0.83 * hc), (s * (r + 0.032), 0.022, 0.83 * hc), (s * (r + 0.020), 0.036, 0.82 * hc), (s * (r - 0.002), 0.034, 0.80 * hc)], 0.0050, ME, cerrado=False, seg=10))
    if h > 0.09: TA = vidrio_fino(nm + "_tapa", (228, 236, 236)) if d.get("tapa") == "cristal" else AC; P += [torno(nm + "_tapa", [(1.0 * r, hc + 0.002), (0.98 * r, hc + 0.006), (0.70 * r, hc + 0.42 * (h - hc)), (0.30 * r, hc + 0.60 * (h - hc)), (0, hc + 0.64 * (h - hc))], TA, seg=72, tapas=False), _tubo(nm + "_aro", [(1.0 * r * math.cos(a), 1.0 * r * math.sin(a), hc + 0.003) for a in [2 * math.pi * k / 48 for k in range(48)]], 0.0026, ME, seg=8), torno(nm + "_pomo", [(0, hc + 0.60 * (h - hc)), (0.006, hc + 0.62 * (h - hc)), (0.007, hc + 0.80 * (h - hc)), (0.019, hc + 0.86 * (h - hc)), (0.018, h), (0, h)], mat("plastico_negro", (26, 26, 28), rough=0.45), seg=28, tapas=False)]
    return P


def sarten(nm, w, h, f, d):
    """sartén o wok, con su mango"""
    c = d["color"]; r = min(w * 0.92, 0.18); hc = min(h, 0.11); NE = mat("plastico_negro", (26, 26, 28), rough=0.45); FU = mat(nm + "_fundicion", c if sum(c) > 90 else (42, 40, 40), rough=0.42, metal=0.4); fo = 0.62 if hc > 0.075 else 0.86
    P = [torno(nm, [(0, 0), (fo * r, 0), (0.97 * r, 0.8 * hc), (r, hc), (r - 0.003, hc), (0.96 * r - 0.003, 0.82 * hc), (fo * r - 0.002, 0.004), (0, 0.004)], FU, seg=72, tapas=False)]
    return P + [_tubo(nm + "_mango", [(r - 0.004, 0, 0.84 * hc), (r + 0.03, 0, 0.92 * hc), (r + 0.09, 0, hc + 0.004), (r + 0.17, 0, hc + 0.018)], 0.0095, NE, cerrado=False, seg=14)]


def bote(nm, w, h, f, d):
    """bote de baño o de limpieza: con dosificador, con pulverizador, champú de tapón, tubo de pie"""
    c = tuple(d["color"]); k = d.get("clase") or ("dosificador" if h > 0.15 else "tapon"); m = mat(nm + "_cuerpo", c, rough=0.30, coat=0.35) if d.get("hecho") != "cristal" else m_cosa(nm, c, "cristal"); cl = sum(c) > 560; TA = mat(nm + "_tapa", (236, 236, 234) if not cl or k == "dosificador" else tuple(int(0.55 * v) for v in c), rough=0.32, coat=0.2); f = min(f, w); P = []
    if k == "dosificador":
        zc = 0.70 * h; r = min(w, f, 0.040); P = [_bloque(nm, -w, w, -f, f, 0.0, zc, m, exp=3.2, r=0.012) if w > 1.25 * f else torno(nm, [(0, 0), (0.92 * w, 0), (w, 0.006), (w, 0.86 * zc), (0.80 * w, 0.97 * zc), (0.42 * w, zc), (0, zc)], m, seg=56, tapas=False)]
        return P + [cil(nm + "_rosca", (0, 0, zc - 0.002), (0, 0, zc + 0.016), 0.42 * r, TA, seg=32), cil(nm + "_cana", (0, 0, zc + 0.016), (0, 0, h - 0.012), 0.12 * r, TA, seg=16), cil(nm + "_cabeza", (0, 0, h - 0.014), (0, 0, h), 0.30 * r, TA, seg=28), _tubo(nm + "_pico", [(0, 0, h - 0.007), (0, -0.55 * r, h - 0.006), (0, -1.0 * r, h - 0.009), (0, -1.12 * r, h - 0.018)], 0.0036, TA, cerrado=False, seg=12)]
    if k == "pulverizador":
        zc = 0.70 * h; P = [loft(nm, [(0, 0, 0, 0.94 * w, 0.94 * f, 3.0), (0.006, 0, 0, w, f, 3.0), (0.56 * zc, 0, 0, w, f, 3.0), (0.82 * zc, 0, 0, 0.62 * w, 0.70 * f, 2.4), (zc, 0, 0, 0.36 * w, 0.42 * f, 2.0)], m, seg=48), cil(nm + "_rosca", (0, 0, zc - 0.002), (0, 0, zc + 0.022), 0.40 * w, TA, seg=32)]
        return P + [_bloque(nm + "_cabezal", -0.013, 0.013, -0.80 * w, 0.62 * w, zc + 0.022, h, TA, exp=4, r=0.006), cil(nm + "_boquilla", (0, -0.80 * w, h - 0.018), (0, -0.80 * w - 0.012, h - 0.018), 0.010, TA, seg=24), _tubo(nm + "_gatillo", [(0, -0.45 * w, zc + 0.020), (0, -0.78 * w, zc - 0.004), (0, -0.84 * w, zc - 0.028)], 0.0045, TA, cerrado=False, seg=10)]
    if k == "tubo": zt = 0.18 * h; return [cil(nm + "_tapon", (0, 0, 0), (0, 0, zt), min(w, f, 0.022) * 0.95, TA, seg=36), loft(nm, [(zt, 0, 0, min(w, 0.024), min(w, 0.024), 2.0), (0.45 * h, 0, 0, 0.92 * w, 0.8 * min(w, 0.022), 2.0), (0.90 * h, 0, 0, w, 0.004, 2.0), (h, 0, 0, w, 0.0022, 4.0)], m, seg=48)]
    zc = 0.82 * h; return [_bloque(nm, -w, w, -f, f, 0.0, zc, m, exp=2.8, r=min(0.02, 0.4 * w)), cil(nm + "_tapon", (0, 0, zc - 0.002), (0, 0, h), 0.52 * min(w, f) if w > 0.02 else 0.8 * w, TA, seg=36)]


def papel(nm, w, h, f, d):
    PA = mat("papel_rollo", (242, 240, 235), rough=0.95); CT = mat("carton_rollo", (176, 146, 112), rough=0.9); ME = mat("metal_lampara", (190, 184, 174), metal=1.0, rough=0.25)
    if h < 0.16: r = min(w, 0.06); return [torno(nm, [(0.36 * r, 0), (0.97 * r, 0), (r, 0.003), (r, h - 0.003), (0.97 * r, h), (0.36 * r, h), (0.36 * r, 0)], PA, seg=64, tapas=False), torno(nm + "_tubo", [(0.35 * r, 0), (0.36 * r, 0), (0.36 * r, h), (0.33 * r, h), (0.33 * r, 0)], CT, seg=40, tapas=False)]
    r = min(0.85 * w, 0.062); hr = min(0.25, 0.86 * h); return [cil(nm + "_pie", (0, 0, 0), (0, 0, 0.010), min(w, 0.078), ME, seg=56), cil(nm + "_barra", (0, 0, 0.010), (0, 0, h - 0.010), 0.0055, ME, seg=20), torno(nm + "_bola", [(0, h - 0.016), (0.009, h - 0.010), (0.009, h - 0.004), (0, h)], ME, seg=24, tapas=False), torno(nm, [(0.022, 0.013), (0.97 * r, 0.013), (r, 0.016), (r, 0.010 + hr), (0.97 * r, 0.013 + hr), (0.022, 0.013 + hr), (0.022, 0.013)], PA, seg=72, tapas=False)]


def mando(nm, w, h, f, d):
    L = min(0.21, max(0.13, 2 * max(w, f))); a = 0.0225; NE = mat(nm + "_cuerpo", d["color"] if sum(d["color"]) < 400 else (214, 214, 212), rough=0.4, coat=0.15); TE = mat("tecla_mando", (92, 92, 96) if sum(d["color"]) < 400 else (120, 120, 124), rough=0.5); P = [_bloque(nm, -a, a, -L / 2, L / 2, 0.0, 0.017, NE, exp=6, r=0.005)]
    P.append(cil(nm + "_encender", (-0.011, L / 2 - 0.014, 0.0165), (-0.011, L / 2 - 0.014, 0.0186), 0.0045, mat("tecla_roja", (176, 40, 36), rough=0.4), seg=20))
    for j in range(int((L - 0.05) / 0.0145)):
        for i in (-1, 0, 1): y = L / 2 - 0.030 - 0.0145 * j; P.append(caja(nm + "_tecla", 0.0125 * i - 0.0043, 0.0125 * i + 0.0043, y - 0.0040, y + 0.0040, 0.0165, 0.0185, TE, bev=0.001))
    return P


def telefono(nm, w, h, f, d):
    NE = mat(nm + "_cuerpo", d["color"], rough=0.35, coat=0.2); PA = mat("pantalla", (10, 11, 14), rough=0.08, coat=1.0); TE = mat("tecla_mando", (92, 92, 96), rough=0.5)
    if h < 0.05: L = min(0.17, max(0.13, 2 * max(w, f))); return [_bloque(nm, -0.036, 0.036, -L / 2, L / 2, 0.0, 0.0085, NE, exp=7, r=0.003), caja(nm + "_pantalla", -0.034, 0.034, -L / 2 + 0.003, L / 2 - 0.003, 0.0084, 0.0089, PA)]
    P = [_bloque(nm + "_base", -min(w, 0.06), min(w, 0.06), -0.045, 0.045, 0.0, 0.032, NE, exp=4, r=0.010)]; q = [_bloque(nm + "_auricular", -0.024, 0.024, -0.013, 0.013, 0.012, max(0.14, h), NE, exp=4, r=0.008), caja(nm + "_pantalla", -0.016, 0.016, -0.0142, -0.0128, 0.62 * h, 0.80 * h, PA)] + [caja(nm + "_tecla", 0.0125 * i - 0.0045, 0.0125 * i + 0.0045, -0.0145, -0.0125, 0.28 * h + 0.013 * j, 0.28 * h + 0.013 * j + 0.008, TE, bev=0.001) for i in (-1, 0, 1) for j in range(4)]
    for o in q: o.rotation_euler = (math.radians(-12), 0, 0); o.location = (o.location.x, o.location.y + 0.006, o.location.z)
    return P + q


def panuelos(nm, w, h, f, d):
    w, f = max(w, f), min(w, f); w, f, hb = min(0.125, max(0.055, w)), min(0.062, max(0.05, f)), min(0.10, max(0.045, 0.72 * h)) if h > 0.07 else max(0.045, h); C_ = mat(nm + "_caja", d["color"], rough=0.6, coat=0.1); NE = mat("ranura", (60, 58, 56), rough=0.9); PA = mat("papel_rollo", (242, 240, 235), rough=0.95); P = [caja(nm, -w, w, -f, f, 0.0, hb, C_, bev=0.0015), loft(nm + "_ranura", [(hb + 0.0002, 0, 0, 0.62 * w, 0.26 * f), (hb + 0.0005, 0, 0, 0.62 * w, 0.26 * f)], NE, seg=40)]
    rnd = random.Random(7); vs, fs = [], []; n, m = 26, 7
    for j in range(m):
        t = j / (m - 1)
        for i in range(n): a = 2 * math.pi * i / n; r = 0.034 * (0.55 + 0.75 * t) * (1 + 0.42 * t * math.sin(3 * a + 0.6) + 0.10 * rnd.uniform(-1, 1) * t); vs.append((r * math.cos(a) * 1.15, r * math.sin(a) * (0.42 + 0.3 * t), hb + 0.052 * t * (1 + 0.28 * math.sin(3 * a + 1.8) + 0.05 * rnd.uniform(-1, 1))))
    for j in range(m - 1):
        for i in range(n): fs.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
    return P + [malla(nm + "_papel", vs, fs, [PA], suave=True)]


def _elip(n, c, r, m, seg=28, ruido=0.0, semilla=0):
    rnd = random.Random(semilla); o = esferas(n, [(0, 0, 0, 1.0)], 1.0, m, seg=seg)
    for v in o.data.vertices: k = 1 + ruido * rnd.uniform(-1, 1); v.co = Vector((c[0] + r[0] * v.co.x * k, c[1] + r[1] * v.co.y * k, c[2] + r[2] * v.co.z * k))
    for p in o.data.polygons: p.use_smooth = True
    return o


def peluche(nm, w, h, f, d):
    """un oso sentado, de su color"""
    c = tuple(d["color"]); m = mat(nm + "_pelo", c, rough=1.0, sheen=1.0, pbr="tela_cojin", pbr_color=True, pbr_tile=0.12, pbr_normal=1.4); cl = mat(nm + "_morro", tuple(min(245, int(0.55 * v + 110)) for v in c), rough=1.0, sheen=1.0); NE = mat("ojo_peluche", (18, 16, 16), rough=0.1, coat=1.0); s = min(h, 2.4 * w); z = lambda k: k * s; e = lambda n, x, y, k, a, b, c_, q=m, r=0.03: _elip(nm + n, (x * s, y * s, k * s), (a * s, b * s, c_ * s), q, ruido=r, semilla=len(n))
    P = [e("_cuerpo", 0, 0.02, 0.30, 0.225, 0.19, 0.29), e("_cabeza", 0, -0.01, 0.725, 0.205, 0.185, 0.19), e("_hocico", 0, -0.175, 0.685, 0.095, 0.075, 0.075, cl), e("_nariz", 0, -0.245, 0.715, 0.032, 0.020, 0.022, NE, 0.0), e("_tripa", 0, -0.115, 0.31, 0.14, 0.075, 0.18, cl)]
    for x in (-1, 1): P += [e("_oreja", 0.155 * x, 0.01, 0.905, 0.072, 0.042, 0.072), e("_ojo", 0.075 * x, -0.178, 0.775, 0.017, 0.012, 0.017, NE, 0.0), e("_brazo", 0.245 * x, -0.055, 0.40, 0.078, 0.085, 0.165), e("_pata", 0.155 * x, -0.23, 0.085, 0.085, 0.18, 0.085), e("_planta", 0.155 * x, -0.395, 0.095, 0.060, 0.022, 0.060, cl)]
    return P


def bolso(nm, w, h, f, d):
    c = tuple(d["color"]); hb = 0.66 * h; f = min(0.10, max(0.04, f)); PI = mat(nm + "_piel", c, rough=0.42, coat=0.15, pbr="tela_cojin", pbr_color=True, pbr_tile=0.05, pbr_normal=0.25) if d.get("hecho") != "tela" else mat(nm + "_lona", c, rough=0.9, sheen=0.3); OS = mat(nm + "_asa", tuple(int(0.72 * v) for v in c), rough=0.45, coat=0.15); ME = mat("herraje", (196, 170, 110), metal=1.0, rough=0.25); Q = []
    for t in (0.0, 0.03, 0.12, 0.4, 0.7, 0.9, 1.0): Q.append((hb * t, 0, 0, w * (0.94 + 0.06 * math.sin(math.pi * min(1, 1.6 * t)) - 0.12 * t), f * (1.0 - 0.62 * t ** 1.6) * (0.93 if t == 0 else 1.0), 4.5 - 1.5 * t))
    P = [loft(nm, Q, PI, seg=56), _tubo(nm + "_ribete", [(x * (0.88 * w), y * (0.38 * f), hb) for x, y in [(math.cos(a) , math.sin(a)) for a in [2 * math.pi * k / 40 for k in range(40)]]], 0.0035, OS, seg=8)]
    for s in (-1, 1): n = 16; P.append(_tubo(nm + "_asa", [(-0.42 * w * math.cos(math.pi * k / n) * 1.0, s * 0.36 * f, hb * 0.90 + (h - 0.90 * hb) * math.sin(math.pi * k / n) ** 0.8) for k in range(n + 1)], 0.0055, OS, cerrado=False, seg=10)); P += [cil(nm + "_argolla", (x * 0.42 * w, s * 0.36 * f - 0.004, 0.90 * hb), (x * 0.42 * w, s * 0.36 * f + 0.004, 0.90 * hb), 0.011, ME, seg=24) for x in (-1, 1)]
    return P


TIERRA = ("000001111000000011111111111111111100", "001111111110011100111111111111111111", "011111111110011001111111111111111110", "000111111100000011111111111111111000", "000111111000000011101111111111110000", "000011110000000111111111111111100000", "000001100000001111111011101111000000", "000000110000001111110001100110000000", "000000011111000111100000000011010000", "000000011111100011100000000001111000", "000000001111100011101000000000111100", "000000001111000011001000000001111110", "000000001100000010000000000000110010", "000000001000000000000000000000000000", "000000000000000000000000000000000000", "001111111111111111111111111111111100")


def globo(nm, w, h, f, d):
    r = min(w * 0.92, 0.40 * h); zc = h - r - 0.004; MAR = mat("globo_mar", d["color"] if d["color"][2] > d["color"][0] else (64, 112, 150), rough=0.3, coat=0.5); TI = mat("globo_tierra", (178, 168, 112), rough=0.4, coat=0.4); ME = mat("herraje", (196, 170, 110), metal=1.0, rough=0.25); vs, fs, mi = [], [], []; U, V = 72, 32
    for j in range(V + 1):
        t = math.pi * j / V
        for i in range(U): a = 2 * math.pi * i / U; vs.append((r * math.sin(t) * math.cos(a), r * math.sin(t) * math.sin(a), r * math.cos(t)))
    for j in range(V):
        for i in range(U): fs.append((j * U + i, (j + 1) * U + i, (j + 1) * U + (i + 1) % U, j * U + (i + 1) % U)); mi.append(1 if TIERRA[min(15, j * 16 // V)][i // 2] == "1" else 0)
    o = malla(nm, vs, fs, [MAR, TI], mat_idx=mi, suave=True); q = math.radians(23); o.rotation_euler = (0, q, 0); o.location = (0, 0, zc); a = [math.pi * k / 20 - math.pi / 2 for k in range(21)]; R_ = r + 0.010
    return [o, _tubo(nm + "_arco", [(R_ * math.cos(t - q), 0, zc + R_ * math.sin(t - q)) for t in a], 0.0042, ME, cerrado=False, seg=10), cil(nm + "_mastil", (0.10 * r, 0, 0.014), (R_ * math.sin(q) * 0.55, 0, zc - R_ * 0.92), 0.0065, ME, seg=16), torno(nm + "_pie", [(0, 0), (0.62 * r, 0), (0.62 * r, 0.006), (0.30 * r, 0.014), (0.10 * r, 0.030), (0, 0.030)], ME, seg=48, tapas=False)]


def tabla(nm, w, h, f, d):
    MA = acabado(nm, d["color"] if es_madera(d["color"]) else (186, 146, 100), madera=True)
    if h < 0.075: return [_bloque(nm, -w, w, -min(f if f > 0.06 else 0.68 * w, w), min(f if f > 0.06 else 0.68 * w, w), 0.0, max(0.016, h), MA, exp=9, r=0.005)]      # tumbada en la encimera
    o = [_bloque(nm, -w, w, -0.010, 0.010, 0.0, h, MA, exp=9, r=0.004)]       # de pie, apoyada en la pared
    for x in o: x.rotation_euler = (math.radians(-9), 0, 0)
    return o


def zapatos(nm, w, h, f, d):
    c = tuple(d["color"]); m = mat(nm + "_piel", c, rough=0.55, sheen=0.1); SU = mat(nm + "_suela", (232, 230, 224) if sum(c) < 560 else (150, 120, 92), rough=0.6); NE = mat("forro_zapato", (34, 32, 32), rough=0.95); P = []; L = 0.138
    for s in (-1, 1):
        x = s * 0.052; q = lambda z, y, a, b, e=2.4: (z, x, y, a, b, e); P += [loft(nm + "_suela", [q(0, 0, 0.040, L - 0.004), q(0.004, 0, 0.044, L), q(0.022, 0, 0.044, L)], SU, seg=44), loft(nm + "_corte", [q(0.020, 0, 0.0425, L - 0.004), q(0.042, 0.006, 0.041, L - 0.010), q(0.060, 0.034, 0.036, 0.100), q(0.078, 0.060, 0.033, 0.070), q(0.096, 0.072, 0.033, 0.058)], m, seg=44, tapa_arriba=False), loft(nm + "_dentro", [q(0.074, 0.060, 0.030, 0.066), q(0.076, 0.060, 0.030, 0.066)], NE, seg=36)]
        P += [cil(nm + "_cordon", (x - 0.020, -0.050 + 0.018 * j, 0.056 + 0.007 * j), (x + 0.020, -0.050 + 0.018 * j, 0.056 + 0.007 * j), 0.0022, SU, seg=8) for j in range(4)]
    return P


def maleta(nm, w, h, f, d):
    f = min(0.14, max(0.09, f)); m = mat(nm + "_cuerpo", d["color"], rough=0.35, coat=0.3); NE = mat("plastico_negro", (26, 26, 28), rough=0.45); P = [_bloque(nm, -w, w, -f, f, 0.035, h, m, exp=7, r=0.03)]
    n = max(4, int(2 * w / 0.045)); P += [caja(nm + "_canal", -w + 0.03 + i * (2 * w - 0.06) / (n - 1) - 0.006, -w + 0.03 + i * (2 * w - 0.06) / (n - 1) + 0.006, -f - 0.0035, -f + 0.002, 0.07, h - 0.05, m, bev=0.002) for i in range(n)]
    P += [cil(nm + "_rueda", (sx * (w - 0.04) - 0.010, sy * (f - 0.035), 0.022), (sx * (w - 0.04) + 0.010, sy * (f - 0.035), 0.022), 0.022, NE, seg=24) for sx in (-1, 1) for sy in (-1, 1)]; return P + [_tubo(nm + "_asa", [(-0.06, 0, h - 0.004), (-0.055, 0, h + 0.020), (0.055, 0, h + 0.020), (0.06, 0, h - 0.004)], 0.008, NE, cerrado=False, seg=12)]


def torre(nm, w, h, f, d):
    c = d["color"]; m = mat(nm + "_chapa", c, rough=0.45, metal=0.2); NE = mat("plastico_negro", (26, 26, 28), rough=0.45); w = min(0.11, max(0.075, w)); f = min(0.25, max(0.18, f)); P = [caja(nm, -w, w, -f + 0.012, f, 0.0, h, m, bev=0.003), _bloque(nm + "_frente", -w, w, -f, -f + 0.016, 0.004, h - 0.004, NE if sum(c) < 260 else m, exp=8, r=0.004)]
    return P + [caja(nm + "_dvd", -0.8 * w, 0.8 * w, -f - 0.0012, -f, h - 0.075, h - 0.035, m if sum(c) < 260 else NE, bev=0.001), cil(nm + "_boton", (0.55 * w, -f, h - 0.10), (0.55 * w, -f - 0.003, h - 0.10), 0.009, mat("metal_lampara", (190, 184, 174), metal=1.0, rough=0.25), seg=24)]


def candelabro(nm, w, h, f, d):
    """candelero con su vela"""
    c = d["color"]; m = m_cosa(nm, c, d.get("hecho") or "metal"); hc = 0.55 * h if h > 0.16 else 0.35 * h; r = min(w, 0.055); CE = mat(nm + "_cera", d.get("vela") or (240, 232, 214), rough=0.45, coat=0.1); pf = [(0, 0), (0.95, 0), (1.0, 0.03), (0.55, 0.10), (0.20, 0.18), (0.30, 0.30), (0.16, 0.42), (0.16, 0.72), (0.30, 0.84), (0.46, 0.92), (0.48, 1.0), (0.24, 1.0), (0.24, 0.94), (0, 0.94)]
    return [torno(nm, [(a * r, b * hc) for a, b in pf], m, seg=44, tapas=False), torno(nm + "_vela", [(0, 0.95 * hc), (0.0105, 0.95 * hc), (0.0095, h - 0.012), (0.005, h - 0.008), (0, h - 0.008)], CE, seg=28, tapas=False), cil(nm + "_mecha", (0, 0, h - 0.009), (0, 0, h), 0.0010, mat("plastico_negro", (26, 26, 28), rough=0.45), seg=6)]


def vela_en_vaso(nm, w, h, f, d):
    VI = vidrio_fino(nm + "_vidrio", (249, 252, 251)); CE = mat(nm + "_cera", d["color"] if sum(d["color"]) > 330 else (236, 226, 204), rough=0.4, coat=0.1); e = 0.003; return [torno(nm, [(0, 0), (0.92 * w, 0), (w, 0.006), (w, h), (w - e, h), (w - e, 0.010), (0, 0.010)], VI, seg=56, tapas=False), torno(nm + "_cera", [(0, 0.0105), (w - e - 0.0006, 0.0105), (w - e - 0.0006, 0.62 * h), (0, 0.60 * h)], CE, seg=56, tapas=False), cil(nm + "_mecha", (0, 0, 0.59 * h), (0, 0, 0.72 * h), 0.0011, mat("plastico_negro", (26, 26, 28), rough=0.45), seg=6)]


def campana(nm, w, h, f, d):
    """lamparita con su campana de cristal"""
    c = d["color"]; BA = m_cosa(nm, c, d.get("hecho") if d.get("hecho") != "cristal" else "piedra"); VI = vidrio_fino(nm + "_vidrio", (249, 252, 251)); hb = 0.34 * h; r = 0.86 * w; P = [torno(nm, [(0, 0), (0.94 * w, 0), (w, 0.004), (w, hb - 0.004), (0.94 * w, hb), (0, hb)], BA, seg=56, tapas=False)]
    a = [math.pi / 2 * k / 12 for k in range(13)]; P.append(torno(nm + "_campana", [(r, hb)] + [(r * math.cos(t), h - r + r * math.sin(t)) for t in a], VI, seg=56, tapas=False)); ME = mat("herraje", (196, 170, 110), metal=1.0, rough=0.25)
    return P + [cil(nm + "_casquillo", (0, 0, hb), (0, 0, hb + 0.022), 0.012, ME, seg=24), torno(nm + "_bombilla", [(0, hb + 0.020), (0.010, hb + 0.022), (0.013, hb + 0.040), (0.011, hb + 0.075), (0, hb + 0.088)], mat("bombilla_calida", (255, 214, 150), emit=1.6), seg=24, tapas=False)]


def utensilios(nm, w, h, f, d):
    """un bote con cucharones y espátulas"""
    hb = min(0.17, 0.52 * h); m = m_cosa(nm, d["color"], d.get("hecho")); w = min(w * 0.8, 0.075); P = [torno(nm, [(0, 0), (0.94 * w, 0), (w, 0.005), (w, hb), (w - 0.004, hb), (w - 0.004, 0.01), (0, 0.01)], m, seg=52, tapas=False)]; rnd = random.Random(5); MA = acabado("utensilio_madera", (190, 146, 98), madera=True); ME = mat("metal_olla", (190, 190, 192), metal=1.0, rough=0.3); NE = mat("plastico_negro", (26, 26, 28), rough=0.45)
    for k in range(7):
        a = 2 * math.pi * k / 7 + rnd.uniform(-0.2, 0.2); q = (MA, ME, NE)[k % 3]; r0 = 0.35 * w; L = h * rnd.uniform(0.86, 1.0); r1 = 0.86 * w * (1 + 0.55 * (L - hb) / max(0.05, hb)); p0 = Vector((r0 * math.cos(a + 2.6), r0 * math.sin(a + 2.6), 0.014)); p1 = Vector((r1 * math.cos(a), r1 * math.sin(a), L - 0.035)); u = (p1 - p0).normalized(); P += [cil(nm + "_mango", p0, p1, 0.0042, q, seg=10), _elip(nm + "_pala", tuple(p1 + u * 0.026), (0.020, 0.007 if k % 2 else 0.018, 0.034), q, seg=18)]
    return P


def toalla_doblada(nm, w, h, f, d):
    n = max(1, int(h / 0.045)); e = h / n; P = []; c = d["color"]; w, f = max(0.12, w), max(0.10, min(f, w))
    for k in range(n): m = mat(f"{nm}_rizo{k % 2}", tuple(int(v * (1 - 0.05 * (k % 2))) for v in c), rough=1.0, sheen=0.7, pbr="tela_cojin", pbr_color=True, pbr_tile=0.10, pbr_normal=1.2); q = 1 - 0.03 * (k % 3); P += [_bloque(f"{nm}_{k}{j}", -w * q, w * q, -f * q + 0.004 * j, f * q, e * k + e * j / 2, e * k + e * (j + 1) / 2 + 0.002, m, exp=6, r=0.22 * e) for j in (0, 1)]
    return P


def cuchillos(nm, w, h, f, d):
    """el taco con sus cuchillos"""
    MA = acabado(nm + "_taco", d["color"] if es_madera(d["color"]) else (120, 84, 54), madera=True) if max(d["color"]) > 70 else mat(nm + "_taco", d["color"], rough=0.35, coat=0.2); NE = mat("plastico_negro", (26, 26, 28), rough=0.45); w = min(0.075, max(0.045, w)); hb = 0.66 * h; f = 0.085; vs = [(x, y, z) for x in (-w, w) for y, z in ((-0.55 * f, 0), (f, 0), (f, 0.55 * hb), (-0.02 * f, hb), (-0.75 * f, 0.62 * hb))]; n = 5
    P = [malla(nm, vs, [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], [MA])]; b = P[0].modifiers.new("b", "BEVEL"); b.width = 0.003; b.segments = 2; u = Vector((0, -0.80, 0.60)).normalized()
    for j in range(2):
        for i in range(3 if j else 4): x = (i - (1 if j else 1.5)) * 0.42 * w; q = Vector((x, -0.02 * f - 0.36 * f * (j + 0.4), hb - 0.19 * hb * (j + 0.4))); P.append(cil(nm + "_mango", q, q + u * (h - hb) * (1.05 - 0.12 * i), 0.0085, NE, seg=12))
    return P


def bandeja(nm, w, h, f, d):
    m = m_cosa(nm, d["color"], d.get("hecho")); f = max(0.6 * w, f); h = min(0.05, max(0.02, h)); C_ = _contorno(w, f, 0.04); n = len(C_); vs, fs = [], []
    for e, z in ((0.955, 0.0), (0.965, 0.004), (1.0, h), (0.985, h), (0.95, 0.010), (0.94, 0.007)): vs += [(x * e, y * e, z) for x, y in C_]
    for j in range(5): fs += [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for i in range(n)]
    return [malla(nm, vs, fs + [tuple(range(5 * n, 6 * n)), tuple(range(n - 1, -1, -1))], [m], suave=True)]


def tableta(nm, w, h, f, d):
    """una tableta de pie, con su funda doblada detrás"""
    a = min(0.14, max(0.095, w)); al = min(0.21, max(0.15, 1.45 * a)); FU = mat(nm + "_funda", d["color"] if max(d["color"]) > 60 else (70, 66, 78), rough=0.7); NE = mat("plastico_negro", (26, 26, 28), rough=0.45); T_ = [_bloque(nm, -a, a, -0.004, 0.004, 0.0, al, NE, exp=12, r=0.002), caja(nm + "_pantalla", -a + 0.008, a - 0.008, -0.0047, -0.0038, 0.008, al - 0.008, mat("pantalla", (10, 11, 14), rough=0.08, coat=1.0))]
    for o in T_: o.rotation_euler = (math.radians(-22), 0, 0); o.location = (0, 0.0, 0.006)
    return T_ + [caja(nm + "_base", -a, a, -0.05, 0.11, 0.0, 0.005, FU, bev=0.002), malla(nm + "_apoyo", [(-a, 0.006 + 0.72 * al * math.sin(math.radians(22)), 0.72 * al * math.cos(math.radians(22))), (a, 0.006 + 0.72 * al * math.sin(math.radians(22)), 0.72 * al * math.cos(math.radians(22))), (a, 0.108, 0.005), (-a, 0.108, 0.005)], [(0, 1, 2, 3)], [FU])]


def router(nm, w, h, f, d):
    c = d["color"]; m = mat(nm, c, rough=0.4, coat=0.15); LU = mat("piloto_verde", (90, 220, 120), emit=1.2); w, f, h = max(0.07, w), min(max(0.05, f), 0.11), min(0.09, max(0.03, h)); return [_bloque(nm, -w, w, -f, f, 0.004, h, m, exp=6, r=0.008)] + [cil(nm + "_piloto", (-0.6 * w + 0.018 * i, -f + 0.001, 0.5 * h), (-0.6 * w + 0.018 * i, -f - 0.0008, 0.5 * h), 0.0016, LU, seg=10) for i in range(5)]


def _con_foto(nm, d, base=(236, 232, 222), rough=0.5): return mat(nm + "_foto", tuple(d["color"]), img=d["img"], uv=True, rough=rough) if d.get("img") else mat(nm + "_foto", tuple(d.get("color") or base), rough=rough)


def tarjeta(nm, w, h, f, d):
    """una felicitación, de pie y medio abierta"""
    PA = mat("papel_rollo", (242, 240, 235), rough=0.95); FO = _con_foto(nm, d); w = min(w, 0.11); h = min(h, 0.25); g = math.radians(24); c, s = math.cos(g), math.sin(g); vs = [(-w * c, -w * s, 0), (w * c, -w * s, 0), (w * c, -w * s, h), (-w * c, -w * s, h), (-w * c, w * s, 0), (-w * c, w * s, h)]
    return [malla(nm, [(-w, -0.02, 0), (w * 0.95, -0.02 - 2 * w * s * 0.4, 0), (w * 0.95, -0.02 - 2 * w * s * 0.4, h), (-w, -0.02, h)], [(0, 1, 2, 3)], [FO], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)]), malla(nm + "_dorso", [(-w, -0.0195, 0), (w * 0.90, 0.05, 0), (w * 0.90, 0.05, h), (-w, -0.0195, h)], [(0, 1, 2, 3)], [PA])]


def revista(nm, w, h, f, d):
    PA = mat("papel_rollo", (242, 240, 235), rough=0.95); a, b = max(0.09, min(w, 0.15)), max(0.12, min(f, 0.20)); e = max(0.003, min(h, 0.012)); return [caja(nm, -a, a, -b, b, 0.0, e, PA, bev=0.0008), malla(nm + "_portada", [(-a, -b, e + 0.0006), (a, -b, e + 0.0006), (a, b, e + 0.0006), (-a, b, e + 0.0006)], [(0, 1, 2, 3)], [_con_foto(nm, d, rough=0.3)], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])]


def farol(nm, w, h, f, d):
    c = d["color"]; m = mat(nm + "_hierro", c if max(c) < 90 or min(c) > 170 else (40, 38, 36), rough=0.5, metal=0.4); VI = vidrio_fino(nm + "_vidrio", (244, 248, 247)); w = min(w, 0.12); hb = 0.72 * h; g = 0.006; P = [caja(nm + "_base", -w, w, -w, w, 0.0, 0.014, m, bev=0.002), caja(nm + "_techo", -w, w, -w, w, hb, hb + 0.012, m, bev=0.002), loft(nm + "_tejado", [(hb + 0.012, 0, 0, 0.92 * w, 0.92 * w, 14), (hb + 0.55 * (h - hb), 0, 0, 0.34 * w, 0.34 * w, 14), (hb + 0.62 * (h - hb), 0, 0, 0.30 * w, 0.30 * w, 14)], m, seg=40)]
    P += [caja(nm + "_poste", sx * (w - g) - g, sx * (w - g) + g, sy * (w - g) - g, sy * (w - g) + g, 0.014, hb, m) for sx in (-1, 1) for sy in (-1, 1)] + [caja(nm + "_vidrio", -w + 2 * g, w - 2 * g, s * (w - g) - 0.001, s * (w - g) + 0.001, 0.014, hb, VI) for s in (-1, 1)] + [caja(nm + "_vidrio", s * (w - g) - 0.001, s * (w - g) + 0.001, -w + 2 * g, w - 2 * g, 0.014, hb, VI) for s in (-1, 1)]
    zc = hb + 0.62 * (h - hb); r = h - zc; P.append(_tubo(nm + "_anilla", [(0.8 * r * math.cos(a), 0, zc + 0.5 * r + 0.5 * r * math.sin(a)) for a in [2 * math.pi * k / 24 for k in range(24)]], 0.0022, m, seg=8)); rc = min(0.035, 0.4 * w)
    return P + [torno(nm + "_vela", [(0, 0.014), (rc, 0.014), (rc, 0.014 + 0.5 * hb), (0.9 * rc, 0.018 + 0.5 * hb), (0, 0.012 + 0.5 * hb)], mat(nm + "_cera", (240, 232, 214), rough=0.45, coat=0.1), seg=40, tapas=False)]


def radio(nm, w, h, f, d):
    c = d["color"]; m = mat(nm, c, rough=0.32, coat=0.3); NE = mat("rejilla_negra", (24, 24, 26), rough=0.8); PA = mat("pantalla", (10, 11, 14), rough=0.08, coat=1.0); ME = mat("metal_lampara", (190, 184, 174), metal=1.0, rough=0.25); f = min(0.09, max(0.05, f)); P = [_bloque(nm, -w, w, -f, f, 0.0, h, m, exp=9, r=0.008)]
    if h >= 1.6 * w: r = min(0.76 * w, 0.24 * h); return P + [cil(nm + "_cono", (0, -f + 0.001, 0.30 * h), (0, -f - 0.003, 0.30 * h), r, NE, seg=48), cil(nm + "_dial", (0, -f + 0.001, 0.64 * h), (0, -f - 0.008, 0.64 * h), 0.24 * w, ME, seg=36), caja(nm + "_pantalla", -0.62 * w, 0.62 * w, -f - 0.0015, -f + 0.001, 0.80 * h, 0.92 * h, PA)]
    r = min(0.40 * h, 0.40 * w); return P + [cil(nm + "_cono", (-0.48 * w, -f + 0.001, 0.48 * h), (-0.48 * w, -f - 0.003, 0.48 * h), r, NE, seg=48), caja(nm + "_pantalla", 0.10 * w, 0.88 * w, -f - 0.0015, -f + 0.001, 0.58 * h, 0.84 * h, PA)] + [cil(nm + "_boton", (0.18 * w + 0.22 * w * i, -f + 0.001, 0.30 * h), (0.18 * w + 0.22 * w * i, -f - 0.008, 0.30 * h), 0.07 * h, ME, seg=24) for i in range(4)]


def relleno_cesta(nm, w, h, f, d):
    """lo que asoma de una cesta: leña o ropa"""
    rnd = random.Random(11); P = []
    if d.get("lena"):
        CO = mat("corteza", (112, 84, 60), rough=0.95); MA = acabado("lena_corte", (206, 168, 118), madera=True)
        for i in range(9): r = rnd.uniform(0.022, 0.036); x, z = rnd.uniform(-0.62, 0.62) * w, h * rnd.uniform(0.62, 0.98); y = rnd.uniform(-0.15, 0.15) * f; a = rnd.uniform(-0.25, 0.25); L = 0.80 * f; p0, p1 = (x - math.sin(a) * L, y - L * math.cos(a), z), (x + math.sin(a) * L, y + L * math.cos(a), z + rnd.uniform(-0.03, 0.05)); P.append(cil(nm + "_tronco", p0, p1, r, MA if i % 3 else CO, seg=7 if i % 3 else 14))
        return P
    vs, fs = [], []; n, m = 40, 12; TE = mat(nm + "_ropa", d.get("ropa_color") or (206, 200, 190), rough=1.0, sheen=0.5, pbr="tela_cojin", pbr_color=True, pbr_tile=0.2, pbr_normal=0.8)
    for j in range(m + 1):
        t = j / m
        for i in range(n): a = 2 * math.pi * i / n; r = 0.90 * math.sin(math.pi / 2 * t); vs.append((r * w * math.cos(a), r * f * math.sin(a), 0.86 * h + 0.17 * min(w, f) * 2 * math.cos(math.pi / 2 * t) * (1 + 0.24 * math.sin(3 * a + 5 * t) + 0.16 * math.sin(7 * a - 3 * t)) + 0.012 * math.sin(11 * a + 9 * t)))
    for j in range(m): fs += [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for i in range(n)]
    return [malla(nm + "_ropa", vs, fs, [TE], suave=True)]


MENUDO = {"cuchillos": cuchillos, "bandeja": bandeja, "tableta": tableta, "router": router, "tarjeta": tarjeta, "revista": revista, "farol": farol, "radio": radio, "plato": plato, "copa": copa, "vaso": vaso, "jarra": jarra, "tetera": tetera, "olla": olla, "sarten": sarten, "bote": bote, "papel": papel, "mando": mando, "telefono": telefono, "panuelos": panuelos, "peluche": peluche, "bolso": bolso, "globo": globo, "tabla": tabla, "zapatos": zapatos, "maleta": maleta, "torre": torre, "candelabro": candelabro, "vela_vaso": vela_en_vaso,
          "campana": campana, "utensilios": utensilios, "toalla": toalla_doblada}


def menudo(k, d):
    """las piezas de una cosa pequeña, o None si no es de aquí"""
    nm = f"cosa{k}"; w, h, f = d["an"] / 2, d["al"], d["fo"] / 2
    if d.get("bulto") and d.get("img"): return inflado(nm, w, h, f, d)
    if d.get("perfil") and d["tipo"] not in ("jarra", "planta"): return torneado(nm, w, h, d)
    q = MENUDO.get(d.get("forma") or d["tipo"]); return q(nm, w, h, f, d) if q else None


def cosa_completa(k, d):
    """la cosa y, si es una cesta con leña o con ropa, lo que lleva dentro"""
    P = cosa(k, d)
    if d["tipo"] == "cesta" and (d.get("lena") or d.get("ropa")): P = list(P) + relleno_cesta(f"cosa{k}", d["an"] / 2, d["al"], d["fo"] / 2, d)
    return P


def adorno_pared(n, q):
    """(25 dic) lo que cuelga de la pared y no es un rectángulo, recortado por su silueta: dos láminas muy juntas (el canto se ve al mirarlo de lado) a un dedo de la pared"""
    k = "m_" + n; u0, u1, z0, z1 = q["u0"], q["u1"], q["z0"], q["z1"]
    if q.get("silueta"):                                                      # (26 dic) recortado de verdad, con su grueso: con láminas transparentes la pared de detrás se quedaba sin luz
        cu = bpy.data.curves.new(n, "CURVE"); cu.dimensions = "2D"; cu.fill_mode = "BOTH"; gr = float(q.get("grueso", 0.012)); cu.extrude = gr / 2
        for r in q["silueta"]:
            sp = cu.splines.new("POLY"); sp.points.add(len(r["p"]) - 1); sp.use_cyclic_u = True
            for pt, (a, b) in zip(sp.points, r["p"]): pt.co = (u0 + a * (u1 - u0), z0 + b * (z1 - z0), 0.0, 1.0)
        ob = bpy.data.objects.new(n + "_c", cu); bpy.context.scene.collection.objects.link(ob); me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); V = [(v.co.x, -0.008 - gr / 2 - v.co.z, v.co.y) for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]
        bpy.data.objects.remove(ob); bpy.data.curves.remove(cu); bpy.data.meshes.remove(me)
        if F: return [malla(n, V, F, [mat(k, img=q["img"], uv=True, rough=0.75)], uvs=[((V[i][0] - u0) / (u1 - u0), (V[i][2] - z0) / (z1 - z0)) for f in F for i in f])]
    m = bpy.data.materials.new(k); m.use_nodes = True; nt = m.node_tree; b = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"); i = nt.nodes.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(os.path.join(TEX, q["img"]), check_existing=True); i.extension = "CLIP"; nt.links.new(i.outputs["Color"], b.inputs["Base Color"]); nt.links.new(i.outputs["Alpha"], b.inputs["Alpha"]); b.inputs["Roughness"].default_value = 0.75
    return [malla(f"{n}_{j}", [(u0, y, z0), (u1, y, z0), (u1, y, z1), (u0, y, z1)], [(0, 1, 2, 3)], [m], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)]) for j, y in enumerate((-0.022, -0.018, -0.014, -0.010))]
