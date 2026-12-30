# (24 dic) Sofás y sillones por estilo (lo carga constructor_blender.py con exec): brazos mullidos, de rollo, rectos, finos o de madera; cojines con su vivo cosido, y las patas que tocan.
# Antes todos eran el mismo sofá moderno de brazos rectos y patitas finas: uno grande de piel de los de toda la vida no se parecía.
def _contorno(a, b, r, n=9):
    """rectángulo de esquinas redondeadas, en sentido antihorario"""
    r = min(r, 0.98 * a, 0.98 * b); P = []
    for sx, sy, a0 in ((1, 1, 0.0), (-1, 1, 0.5), (-1, -1, 1.0), (1, -1, 1.5)):
        for k in range(n): t = math.pi * (a0 + 0.5 * k / (n - 1)); P.append((sx * (a - r) + r * math.cos(t), sy * (b - r) + r * math.sin(t)))
    Q = []
    for i, p in enumerate(P):                                                 # y puntos en los lados rectos, para que la tela se pueda ondular
        q = P[(i + 1) % len(P)]; d = math.hypot(q[0] - p[0], q[1] - p[1]); m = max(1, int(d / 0.06))
        for k in range(m): Q.append((p[0] + (q[0] - p[0]) * k / m, p[1] + (q[1] - p[1]) * k / m))
    return Q


def _tubo(n, pts, r, m, cerrado=True, seg=8):
    vs, fs = [], []; N = len(pts)
    for i in range(N):
        p = Vector(pts[i]); d = Vector(pts[(i + 1) % N]) - Vector(pts[i - 1]) if cerrado or 0 < i < N - 1 else Vector(pts[min(N - 1, i + 1)]) - Vector(pts[max(0, i - 1)]); d.normalize(); a = d.cross(Vector((0.13, 0.21, 0.97))).normalized(); b = d.cross(a)
        for k in range(seg): t = 2 * math.pi * k / seg; vs.append(tuple(p + a * (r * math.cos(t)) + b * (r * math.sin(t))))
    for i in range(N if cerrado else N - 1):
        j = (i + 1) % N
        for k in range(seg): k2 = (k + 1) % seg; fs.append((i * seg + k, i * seg + k2, j * seg + k2, j * seg + k))
    return malla(n, vs, fs, [m], suave=True)


def cojin_cosido(n, x0, x1, y0, y1, z0, z1, m, r=0.045, abomba=0.03, lado=0.012, vivo=None, arruga=0.004, semilla=0, tapa_abajo=True):
    """cojín de tapicero: dos tapas abombadas, una tira alrededor y el vivo cosido en los dos cantos"""
    a, b, cx, cy = (x1 - x0) / 2, (y1 - y0) / 2, (x0 + x1) / 2, (y0 + y1) / 2; C = _contorno(a - lado, b - lado, r); N = len(C); rnd = random.Random(semilla * 7 + 3); f1, f2, f3 = (rnd.uniform(0, 6.28) for _ in range(3)); vs, fs = [], []; nl, nt = 7, 11
    def on(x, y, k): return arruga * k * (math.sin(9.0 * x + f1) * math.cos(7.3 * y + f2) + 0.6 * math.sin(17.0 * y + 5.0 * x + f3))
    for j in range(nl + 1):                                                   # la tira de alrededor, algo hinchada
        t = j / nl; o = lado * math.sin(math.pi * t) ** 0.8
        for x, y in C: d = math.hypot(x, y) + 1e-6; vs.append((x + o * x / a if abs(x) > 0.6 * a else x, y + o * y / b if abs(y) > 0.6 * b else y, z0 + (z1 - z0) * t))
    for j in range(nl):
        for i in range(N): k = (i + 1) % N; fs.append((j * N + i, j * N + k, (j + 1) * N + k, (j + 1) * N + i))
    for arriba in (True, False):
        if not arriba and not tapa_abajo: continue
        base = nl * N if arriba else 0; ant = base; z = z1 if arriba else z0; s_ = 1 if arriba else -1
        for j in range(1, nt):
            s = 1 - j / nt; ini = len(vs)
            for x, y in C: h = abomba * (1 - s ** 2.6) * (1.0 if arriba else 0.35); vs.append((x * s, y * s, z + s_ * (h + on(x * s, y * s, min(1.0, 3 * (1 - s))))))
            for i in range(N): k = (i + 1) % N; fs.append((ant + i, ant + k, ini + k, ini + i) if arriba else (ant + k, ant + i, ini + i, ini + k))
            ant = ini
        c_ = len(vs); vs.append((0, 0, z + s_ * abomba * (1.0 if arriba else 0.35)))
        for i in range(N): k = (i + 1) % N; fs.append((ant + i, ant + k, c_) if arriba else (ant + k, ant + i, c_))
    o = malla(n, vs, fs, [m], suave=True); o.location = (cx, cy, 0); P = [o]
    if vivo is not None:
        for z in (z1, z0) if tapa_abajo else (z1,): q = _tubo(n + "_vivo", [(x * 1.004, y * 1.004, z) for x, y in C], 0.0052, vivo); q.location = (cx, cy, 0); P.append(q)
    return P


def _brazo_perfil(n, sx, ex, ab, y0, y1, zb, ha, m, vivo, forma, delante):
    """brazo a lo largo de y, de una pieza: su perfil visto de frente recorre la profundidad y se redondea por delante. forma: mullido, rollo o recto"""
    if forma == "mullido":                                                    # gordo, más ancho arriba, muy redondo y algo vencido hacia fuera
        pf = []; w = ab
        for t in [k / 16 for k in range(17)]: an = math.pi * t; pf.append((0.5 * w + 0.56 * w * math.cos(an) * (1 if math.cos(an) > 0 else 1.06), ha - 0.42 * w + 0.42 * w * math.sin(an)))
        pf = [(w * 0.94, zb), (w * 1.0, zb + 0.25 * (ha - zb))] + pf + [(0.0, zb + 0.25 * (ha - zb)), (0.02, zb)]
    elif forma == "rollo":                                                    # panel fino con un rollo arriba, hacia fuera
        r = min(0.085, 0.5 * ab); w = ab; cxr, czr = w - r * 0.62, ha - r; pf = [(0.012, zb), (0.0, zb + 0.1), (0.0, czr - 0.55 * r)] + [(cxr - r * math.cos(t) * 1.0, czr + r * math.sin(t)) for t in [math.pi * (-0.12 + 1.32 * k / 18) for k in range(19)]] + [(w - 0.045, czr - 1.35 * r), (w - 0.040, zb)]; pf = [(w - x, z) for x, z in pf][::-1]; pf = [(w - x, z) for x, z in pf]
    else: r = 0.022; pf = [(0, zb)] + [(r - r * math.cos(t), ha - r + r * math.sin(t)) for t in [math.pi / 2 * k / 5 for k in range(6)]] + [(ab - r + r * math.sin(t), ha - r + r * math.cos(t)) for t in [math.pi / 2 * k / 5 for k in range(6)]] + [(ab, zb)]
    # x del perfil: 0 = cara de dentro, ab = cara de fuera
    pf = [(ex - ab + x, z) for x, z in pf]; cen = (sum(x for x, _ in pf) / len(pf), sum(z for _, z in pf) / len(pf)); rf = {"mullido": 0.085, "rollo": 0.018}.get(forma, 0.02); L = [(0.0, 1.0)] ; prof = abs(y1 - y0); E = []
    for k in range(7): t = math.pi / 2 * k / 6; E.append((prof - rf + rf * math.sin(t), 1 - (rf / (0.5 * ab + 0.02)) * (1 - math.cos(t)) * (0.62 if forma == "mullido" else 0.35)))
    E = [(0.0, 1.0)] + [(prof * q, 1.0) for q in (0.25, 0.5, 0.75)] + E; vs, fs = [], []; N = len(pf); dy = 1 if delante > 0 else -1; yb = y0 if dy > 0 else y1
    for d, k in E:
        for x, z in pf: vs.append((sx * (cen[0] + (x - cen[0]) * k), yb + dy * d, max(zb, cen[1] + (z - cen[1]) * k) if z > zb + 1e-6 else zb))
    for j in range(len(E) - 1):
        for i in range(N - 1): q = (j * N + i, j * N + i + 1, (j + 1) * N + i + 1, (j + 1) * N + i); fs.append(q if sx * dy > 0 else q[::-1])
    c_ = len(vs); j = (len(E) - 1) * N; vs.append((sx * cen[0], yb + dy * (prof + (0.02 if forma == "mullido" else 0.0)), cen[1]))
    for i in range(N): q = (j + i, j + (i + 1) % N, c_); fs.append(q if sx * dy > 0 else q[::-1])
    c2 = len(vs); vs.append((sx * cen[0], yb, cen[1]))
    for i in range(N): q = ((i + 1) % N, i, c2); fs.append(q if sx * dy > 0 else q[::-1])
    P = [malla(n, vs, fs, [m], suave=True)]
    if vivo is not None: d, k = E[-3 if forma == "mullido" else -1]; P.append(_tubo(n + "_vivo", [(sx * (cen[0] + (x - cen[0]) * k * 1.003), yb + dy * (d + 0.001), max(zb + 0.004, cen[1] + (z - cen[1]) * k)) for x, z in pf], 0.0052, vivo, cerrado=False))
    return P


def patas_sofa(nm, o, L, F, z0, zb, tipo, MA):
    """tacos bajos, torneadas, cónicas o de metal, en las esquinas y en medio si es largo"""
    P = []; hp = zb - z0; X = [-1, 1] + ([0] if L > 1.05 else [])
    for x in X:
        for y in (-1, 1):
            a, b = x * (L - 0.075), y * (F - 0.085)
            if tipo == "tacos": P.append(caja(nm + "_taco", a - 0.038, a + 0.038, b - 0.038, b + 0.038, z0, zb + 0.01, MA, bev=0.005))
            elif tipo == "torneadas": P.append(torno(nm + "_pata", [(0, hp + 0.02), (0.034, hp + 0.02), (0.036, hp * 0.92), (0.026, hp * 0.84), (0.034, hp * 0.70), (0.036, hp * 0.52), (0.024, hp * 0.26), (0.018, hp * 0.14), (0.023, hp * 0.07), (0.020, 0), (0, 0)], MA, c=(a, b, z0), seg=24))
            elif tipo == "metal": P.append(cil(nm + "_pata", (a, b, zb + 0.01), (a, b, z0), 0.012, MA, seg=20))
            else: P.append(cil(nm + "_pata", (a, b, zb + 0.01), (a + x * 0.03, b + y * 0.03, z0), 0.021, MA, r1=0.011, seg=20))
    return P


def sofa_estilo(o, ex, ey, z0, z1):
    """sofá o sillón con el estilo que se ve en las fotos (o["sofa_estilo"]: mullido, rollo, recto, fino, madera, sin, chester)"""
    nm = f"obj{o['id']}"; cols = o.get("colores") or [o["color"]]; te = o.get("tela"); es = o["sofa_estilo"]; d = o.get("sofa") or {}; de_piel = o.get("material") == "piel"
    TELA = piel(f"{nm}_piel", cols[0], brillo=o.get("brillo", 0.4)) if de_piel else mat(f"{nm}_tela", cols[0], img=te["img"], tile=(te["m"], te["m"]), rough=0.9, sheen=0.5, tint=tinte_lineal(cols[0], te["color"], 1.0), pbr="tela_sofa", pbr_tile=0.35, pbr_normal=0.6) if te else mat(f"{nm}_tela", cols[0], rough=0.9, sheen=0.6, pbr="tela_sofa", pbr_color=True, pbr_tile=0.35, pbr_normal=0.8)
    VI = piel(f"{nm}_piel_vivo", [int(v * 0.82) for v in cols[0]], brillo=o.get("brillo", 0.4)) if de_piel else mat(f"{nm}_vivo", [int(v * 0.90) for v in cols[0]], rough=0.9); VI = VI if es in ("mullido", "rollo", "chester") else None
    sgn = o.get("respaldo", 1); fondo = 2 * ey; L = 2 * ex; alto = z1 - z0; yf = ey if sgn > 0 else -ey; Y = lambda a, b: (yf - b, yf - a) if sgn > 0 else (yf + a, yf + b); de = -1 if sgn > 0 else 1      # Y: metros desde la trasera; el frente mira a −sgn·y
    pt = o.get("sofa_patas") or {"mullido": "tacos", "rollo": "torneadas", "chester": "torneadas", "recto": "tacos"}.get(es, "conicas"); baja = {"tacos": 0.055, "torneadas": 0.13, "metal": 0.13, "conicas": 0.15, "suelo": 0.012}[pt]; lim = {"tacos": (0.035, 0.08), "torneadas": (0.09, 0.16), "suelo": (0.012, 0.012)}.get(pt, (0.09, 0.20)); zb = z0 + min(lim[1], max(lim[0], d.get("z_faldon", baja)))
    zs = z0 + min(0.36, max(zb - z0 + 0.12, d.get("z_asiento", min(0.30, alto * 0.33)))); za = min(z0 + 0.54, max(z0 + 0.40, zs + (0.17 if es == "mullido" else 0.14))); z_c = za; za = z0 + d["alto_asiento"] if d.get("alto_asiento") else za; zs = min(zs, za - 0.12); z1 = max(z1, za + 0.24)
    ab = d.get("brazo") or {"mullido": 0.25, "rollo": 0.17, "chester": 0.22, "recto": 0.17, "fino": 0.075, "madera": 0.06, "sin": 0.0}[es]; ab = min(ab, 0.24 * L); ha = {"mullido": z_c + 0.19, "rollo": z_c + 0.17, "chester": z1, "recto": z_c + 0.16, "fino": z_c + 0.15, "madera": z_c + 0.18, "sin": za}[es]; ha = min(ha, z1 - (0.0 if es == "chester" else 0.05)); ha = z0 + max(za - z0 + 0.05, min(z1 - z0 - 0.04, d["alto_brazo"])) if d.get("alto_brazo") and es not in ("chester", "sin", "madera") else ha if es == "sin" else max(ha, za + 0.05); P = []; re = 0.10 if es == "rollo" else 0.02
    P += [blando_pro(f"{nm}_faldon", -ex + 0.02, ex - 0.02, *Y(0.02, fondo - 0.03), zb, zs + 0.006, TELA, 0.018, 0.0015), blando_pro(f"{nm}_armazon", -ex + 0.02 + 0.3 * ab, ex - 0.02 - 0.3 * ab, *Y(0.0, 0.17), zb + 0.02, z1 - (0.03 if es != "chester" else 0.0), TELA, 0.055, 0.002)]
    esq, pega = o.get("esquina"), o.get("sin_brazo")                          # (30 dic) sofá de esquina en dos piezas: la que llega al rincón, con respaldo en la punta; la otra, sin brazo por ese lado
    if es in ("mullido", "rollo", "recto", "chester", "fino"):
        for sx in [k for k in (-1, 1) if k not in (esq, pega)]: P += _brazo_perfil(f"{nm}_brazo", sx, ex, ab, *Y(0.015, 0.74 * fondo if o.get("chaise") and es != "chester" and (sx > 0) == (o["chaise"][0] + o["chaise"][1] > 0) else fondo - re), zb + 0.01, ha, TELA, VI, "rollo" if es in ("rollo", "chester") else "mullido" if es == "mullido" else "recto", de)
    elif es == "madera":
        MB = acabado(nm + "_brazo_mad", o.get("color_patas") or (168, 124, 82), madera=True)
        for sx in (-1, 1):
            x = sx * (ex - 0.03); y0, y1 = Y(0.05, fondo - 0.05); P += [caja(nm + "_reposabrazos", x - 0.032, x + 0.032, y0, y1, ha - 0.028, ha, MB, bev=0.010)] + [caja(nm + "_montante", x - 0.018, x + 0.018, y - 0.022, y + 0.022, z0, ha - 0.026, MB, bev=0.005) for y in (y0 + 0.06, y1 - 0.06)] + [caja(nm + "_larguero", x - 0.014, x + 0.014, y0 + 0.05, y1 - 0.05, zs - 0.06, zs - 0.01, MB, bev=0.004)]
    CH = o.get("chaise") if es != "chester" else None                         # (24 dic) (x0, x1, lo que sale hacia delante)
    if CH:
        c0_, c1_, vu = CH; der = c0_ + c1_ > 0; d = {k: v for k, v in d.items() if k not in ("juntas", "plazas")}; c0_, c1_ = (c0_, ex) if der else (-ex, c1_); P.append(blando_pro(f"{nm}_faldon_chaise", c0_ + 0.012, c1_ - 0.012, *Y(fondo - 0.10, fondo + vu - 0.02), zb, zs + 0.006, TELA, 0.022, 0.0015))
    J = d.get("juntas"); ai = ab if es != "mullido" else 0.93 * ab; nn = d.get("plazas") or max(1, round((L - 2 * ab) / 0.68)); C = [-ex + ai] + [min(ex - ab - 0.3, max(-ex + ab + 0.3, -ex + L * u)) for u in J] + [ex - ai] if J else [-ex + ai + (L - 2 * ai) * k / nn for k in range(nn + 1)]
    if (esq or pega) and not CH:
        ai_ = {k: 0.19 if k == esq else 0.004 if k == pega else ai for k in (-1, 1)}; nn = max(1, round((L - ai_[-1] - ai_[1]) / 0.72)); C = [-ex + ai_[-1] + (L - ai_[-1] - ai_[1]) * k / nn for k in range(nn + 1)]
        if esq: xe = sorted((esq * ex, esq * (ex - 0.17))); P.append(blando_pro(f"{nm}_punta", *xe, *Y(0.0, fondo - 0.02), zb + 0.02, z1 - 0.03, TELA, 0.055, 0.002))
    if CH:                                                                    # la plaza de la chaise y las demás, repartidas
        a_, z_ = (-ex + ai, c0_) if der else (c1_, ex - ai); nn = max(1, round((z_ - a_) / 0.72)); C = [a_ + (z_ - a_) * k / nn for k in range(nn + 1)]; C = C + [ex - ai] if der else [-ex + ai] + C
    ab_ = {"mullido": 0.045, "rollo": 0.030, "chester": 0.022, "recto": 0.016, "fino": 0.014}.get(es, 0.018)
    for k in range(len(C) - 1):
        a, b = C[k] + 0.003, C[k + 1] - 0.003; s_ = o["id"] * 11 + k; salva = 0.0 if es not in ("rollo",) else 0.012
        es_ch = CH and k == (len(C) - 2 if der else 0); a1, b1 = (a, ex - 0.006) if es_ch and der else (-ex + 0.006, b) if es_ch else (a, b)      # por delante del brazo el cojín de la chaise llega al borde
        P += cojin_cosido(f"{nm}_asiento{k}", a1, b1, *Y(0.19, fondo + salva - 0.005 + (vu if es_ch else 0.0)), zs + 0.004, za - ab_ * 0.55, TELA, 0.05, ab_, 0.014 if es == "mullido" else 0.008, VI, 0.005 if de_piel else 0.003, s_)
        if es == "chester": continue
        hr = z1 - (za - 0.02); q = cojin_cosido(f"{nm}_respaldo{k}", a + 0.003, b - 0.003, -0.5 * hr, 0.5 * hr, -0.085, 0.085 if es == "mullido" else 0.07, TELA, 0.07, ab_ * 1.35, 0.02 if es == "mullido" else 0.010, VI, 0.006 if de_piel else 0.004, s_ + 5)
        yr = sum(Y(0.10, 0.31)) / 2; T_ = Matrix.Translation((0, yr, za - 0.02 + 0.5 * hr)) @ Matrix.Rotation(math.radians(12 * sgn * -1), 4, "X") @ Matrix.Rotation(math.radians(90 * (1 if sgn > 0 else -1)), 4, "X")
        bpy.context.view_layer.update()
        for p in q: p.matrix_world = T_ @ p.matrix_world
        P += q
    if esq and es != "chester":                                               # el cojín de respaldo de la punta, mirando a lo largo
        hr = z1 - (za - 0.02); an_ = fondo - 0.36; q = cojin_cosido(f"{nm}_respaldo_punta", -an_ / 2, an_ / 2, -0.5 * hr, 0.5 * hr, -0.085, 0.07, TELA, 0.07, ab_ * 1.35, 0.012, VI, 0.004, o["id"] * 11 + 9); yc_ = sum(Y(0.34, fondo - 0.02)) / 2
        T_ = Matrix.Translation((esq * (ex - 0.205), yc_, za - 0.02 + 0.5 * hr)) @ Matrix.Rotation(math.radians(-90 * esq * (1 if sgn > 0 else -1)), 4, "Z") @ Matrix.Rotation(math.radians(12 * sgn * -1), 4, "X") @ Matrix.Rotation(math.radians(90 * (1 if sgn > 0 else -1)), 4, "X")
        bpy.context.view_layer.update()
        for p in q: p.matrix_world = T_ @ p.matrix_world
        P += q
    if es == "chester":                                                       # respaldo capitoné: hoyuelos al tresbolillo con su botón
        vs, fs, B_ = [], [], []; xa, xb = -ex + ab * 0.8, ex - ab * 0.8; nu, nv = int((xb - xa) / 0.018), 26; pz = 0.135; yb = Y(0.17, 0.17)[0]; h0, h1 = za - 0.04, z1 - 0.01
        for j in range(nv + 1):
            for i in range(nu + 1):
                x, z = xa + (xb - xa) * i / nu, h0 + (h1 - h0) * j / nv; u, v = (x - xa) / pz, (z - h0) / pz; c1, c2 = (u + v) % 1.0, (u - v) % 1.0; hoyo = (abs(math.sin(math.pi * c1)) * abs(math.sin(math.pi * c2))) ** 0.5; vs.append((x, yb + de * (0.012 + 0.055 * hoyo), z))
        for j in range(nv):
            for i in range(nu): q = (j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i); fs.append(q if de < 0 else q[::-1])
        P.append(malla(f"{nm}_capitone", vs, fs, [TELA], suave=True))
        for k in range(-40, 80):
            for l_ in range(0, 12):
                u, v = k * 0.5, l_ * 0.5
                if (k + l_) % 2: continue
                x, z = xa + u * pz, h0 + v * pz
                if xa + 0.02 < x < xb - 0.02 and h0 + 0.05 < z < h1 - 0.02: B_.append((x, yb + de * 0.016, z, 1.0))
        if B_: P.append(esferas(nm + "_botones", B_, 0.011, TELA, seg=8))
        P += [cil(nm + "_rollo", (-ex + 0.03, Y(0.09, 0.09)[0], z1 - 0.07), (ex - 0.03, Y(0.09, 0.09)[0], z1 - 0.07), 0.085, TELA, seg=40)]
    xa, xb, prof_r = -ex, ex, 0.27; rnd = random.Random(o["id"]); Q = o.get("cojines")
    if Q is None: Q = [dict(u=u_, w=0.42, color=cols[1 + i % max(1, len(cols) - 1)] if len(cols) > 1 else cols[0]) for i, u_ in enumerate((-ex + ab + 0.24, ex - ab - 0.24) if L > 1.5 else (0.0,))] if len(cols) > 1 or es != "mullido" else []
    P += cojines_apoyados(nm, o, Q, xa + ab, xb - ab, Y, prof_r + 0.14, za + ab_ * 0.4, sgn, rnd, (14, 22))
    MA = mat("metal_pata", (188, 188, 190), metal=1.0, rough=0.3) if pt == "metal" else acabado(nm + "_patas", d["color_patas"]) if d.get("color_patas") else mat("pata_sofa", (62, 42, 29), rough=0.38, coat=0.25)
    if pt != "suelo" and es != "madera": P += patas_sofa(nm, o, ex, ey, z0, zb, pt, MA)
    return P
