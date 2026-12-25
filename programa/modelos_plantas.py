# (24 dic) Plantas de verdad, cada una con su porte (lo carga constructor_blender.py con exec). Antes todas eran la misma mata de hojas arqueadas: una yuca, un ficus y un cactus salían iguales.
# Origen: el centro de la base de la maceta. Todo con mallas propias: hojas con nervio, tallos y tierra.
def _verde(n, c, vario=0.22, brillo=0.42, trasluz=0.28):
    """hoja: cada una de un verde algo distinto, brillo de hoja y algo de luz que la atraviesa"""
    k = (n, "hoja")
    if k in _M: return _M[k]
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new; o = nt.nodes.new("ShaderNodeOutputMaterial"); b = nt.nodes.new("ShaderNodeBsdfPrincipled"); b.inputs["Roughness"].default_value = brillo; b.inputs["Coat Weight"].default_value = 0.12
    ge = nt.nodes.new("ShaderNodeNewGeometry"); mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 1 - vario; mr.inputs["To Max"].default_value = 1 + vario; L(ge.outputs["Random Per Island"], mr.inputs["Value"]); hu = nt.nodes.new("ShaderNodeMapRange"); hu.inputs["To Min"].default_value = 1 + 0.45 * vario; hu.inputs["To Max"].default_value = 1 - 0.45 * vario; L(ge.outputs["Random Per Island"], hu.inputs["Value"])
    cc = nt.nodes.new("ShaderNodeCombineColor"); L(mr.outputs["Result"], cc.inputs[0]); cc.inputs[1].default_value = 1.0; L(hu.outputs["Result"], cc.inputs[2]); mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1.0; mx.inputs[6].default_value = srgb(c); L(cc.outputs[0], mx.inputs[7]); L(mx.outputs[2], b.inputs["Base Color"])
    tr = nt.nodes.new("ShaderNodeBsdfTranslucent"); L(mx.outputs[2], tr.inputs["Color"]); ms = nt.nodes.new("ShaderNodeMixShader"); ms.inputs[0].default_value = trasluz; L(b.outputs[0], ms.inputs[1]); L(tr.outputs[0], ms.inputs[2]); L(ms.outputs[0], o.inputs[0]); _M[k] = m; return m


class _Mata:
    """acumula hojas y tallos en una sola malla por material"""
    def __init__(self): self.v, self.f = [], []

    def hoja(self, p, d, largo, ancho, curva=0.8, perfil=None, pliegue=0.35, n=7, giro=0.0, arriba=(0, 0, 1)):
        """lámina que sale de p hacia d y se va venciendo hacia abajo «curva» radianes; perfil: ancho de 0 a 1 a lo largo. Tres vértices por fila (borde, nervio, borde)"""
        p, d = Vector(p), Vector(d).normalized(); up = Vector(arriba); la = d.cross(up)
        if la.length < 1e-3: la = Vector((math.cos(giro), math.sin(giro), 0))
        la.normalize(); k0 = len(self.v); perfil = perfil or (lambda t: math.sin(math.pi * min(1.0, 0.10 + 0.90 * t)) ** 0.7)
        if giro: la = Matrix.Rotation(giro, 3, d) @ la
        for j in range(n + 1):
            t = j / n; w = 0.5 * ancho * max(0.02, perfil(t)); nr = la.cross(d).normalized(); a = p + nr * (pliegue * w); self.v += [tuple(a - la * w), tuple(p), tuple(a + la * w)]
            if j < n: d = (Matrix.Rotation(-curva / n * (0.4 + 1.2 * t), 3, la) @ d).normalized(); p = p + d * (largo / n)
        for j in range(n):
            q = k0 + 3 * j; self.f += [(q, q + 1, q + 4, q + 3), (q + 1, q + 2, q + 5, q + 4)]
        return p

    def tallo(self, pts, r0, r1, seg=7):
        """tubo por una lista de puntos, de r0 a r1"""
        k0 = len(self.v); n = len(pts)
        for j, p in enumerate(pts):
            p = Vector(p); d = (Vector(pts[min(n - 1, j + 1)]) - Vector(pts[max(0, j - 1)])).normalized(); a = d.cross(Vector((0.31, 0.95, 0.0))).normalized(); b = d.cross(a); r = r0 + (r1 - r0) * j / max(1, n - 1)
            for i in range(seg): an = 2 * math.pi * i / seg; self.v.append(tuple(p + a * (r * math.cos(an)) + b * (r * math.sin(an))))
        for j in range(n - 1):
            for i in range(seg): i2 = (i + 1) % seg; self.f.append((k0 + j * seg + i, k0 + j * seg + i2, k0 + (j + 1) * seg + i2, k0 + (j + 1) * seg + i))

    def malla(self, n, m, suave=True): return malla(n, self.v, self.f, [m], suave=suave) if self.v else None


def _curvo(p, d, largo, curva, n=8, rnd=None, tiembla=0.0):
    """puntos de un tallo que sale de p hacia d y se vence"""
    p, d = Vector(p), Vector(d).normalized(); P = [p.copy()]; la = d.cross(Vector((0, 0, 1)))
    if la.length < 1e-3: la = Vector((1, 0, 0))
    la.normalize()
    for j in range(n):
        d = (Matrix.Rotation(-curva / n * (0.5 + j / n), 3, la) @ d).normalized()
        if rnd and tiembla: d = (d + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * tiembla).normalized()
        p = p + d * (largo / n); P.append(p.copy())
    return P


def _dir(az, el): return Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))


ESPADA = lambda t: (min(1.0, 0.45 + 5 * t)) * (1 - t) ** 0.55
OVAL = lambda t: math.sin(math.pi * min(1.0, 0.06 + 0.94 * t ** 0.85)) ** 0.75
CORAZON = lambda t: (1 - t) ** 0.62 * min(1.0, 0.55 + 6 * t)


def maceta_pro(nm, rm, hm, c, tipo="ceramica"):
    """recipiente con su tierra: cerámica, barro, cesta de fibra, cristal"""
    if tipo == "cesta":
        m = mat(nm + "_cesta", c, rough=0.85, bump=0.0); P = []; n = max(6, int(hm / 0.022))
        for j in range(n): z = hm * (j + 0.5) / n; r = rm * (0.86 + 0.16 * math.sin(math.pi * (0.25 + 0.6 * j / n))); g_ = hm / n * 0.56; P.append(torno(nm + "_vuelta", [(r + g_ * math.cos(a), g_ * math.sin(a)) for a in [2 * math.pi * k / 10 for k in range(11)]], m, c=(0, 0, z), seg=48))
        P.append(torno(nm + "_fondo", [(0, 0.004), (rm * 0.86, 0.004), (rm * 0.92, hm * 0.5), (rm * 0.88, hm * 0.94)], mat(nm + "_fondo", [int(v * 0.6) for v in c], rough=0.95), seg=40))
        for s_ in (-1, 1): q = _Mata(); q.tallo([(s_ * rm * 0.95, 0.055 * math.cos(a), hm * 0.95 + 0.05 * math.sin(a)) for a in [math.pi * k / 8 for k in range(9)]], 0.006, 0.006); P.append(q.malla(nm + "_asa", m))
    elif tipo == "cristal":
        V = mat("vidrio_florero", (232, 240, 238), rough=0.03, transm=1.0); P = [torno(nm + "_florero", [(0, 0), (rm * 0.8, 0), (rm * 0.86, 0.008), (rm, hm), (rm - 0.004, hm), (rm * 0.80, 0.014), (0, 0.014)], V, seg=48), torno(nm + "_agua", [(0, 0.015), (rm * 0.79, 0.015), (rm * 0.88, hm * 0.55), (0, hm * 0.55)], mat("agua_florero", (220, 232, 228), rough=0.02, transm=1.0), seg=40)]; return P
    elif tipo == "barro": P = [torno(nm + "_maceta", [(0, 0), (rm * 0.66, 0), (rm * 0.70, 0.006), (rm * 0.90, hm * 0.76), (rm * 0.98, hm * 0.76), (rm, hm * 0.78), (rm, hm), (rm - 0.010, hm), (rm - 0.014, hm * 0.84), (0, hm * 0.84)], mat(nm + "_barro", c, rough=0.82), seg=48)]
    else: P = [torno(nm + "_maceta", [(0, 0), (rm * 0.76, 0), (rm * 0.80, 0.008), (rm * 0.97, hm * 0.94), (rm, hm), (rm - 0.007, hm), (rm - 0.012, hm * 0.86), (0, hm * 0.86)], mat(nm + "_maceta", tuple(c), rough=0.32, coat=0.35), seg=48)]
    return P + [torno(nm + "_tierra", [(0, hm * 0.885), (rm * 0.5, hm * 0.89), (rm - 0.013, hm * 0.875)], mat("tierra", (62, 46, 34), rough=1.0, bump=0.5), seg=32)]


def planta_pro(nm, esp, w, h, rm, hm, verde, maceta, rnd, recipiente="ceramica", flor=None, flor_tipo=None):
    """w: media anchura; h: alto total; rm, hm: radio y alto de la maceta"""
    P = maceta_pro(nm, rm, hm, maceta, recipiente); z0 = hm * 0.86; a = max(0.05, h - hm); H_ = _Mata(); T_ = _Mata(); HO = _verde(nm + "_hoja", verde); TV = _verde(nm + "_tallo", [int(v) for v in np.clip(np.array(verde) * [1.05, 1.0, 0.85], 0, 255)], 0.08, 0.5, 0.05); LE = mat(nm + "_lena", (118, 94, 70), rough=0.9, bump=0.0); au = 2.39996; ex_ = []
    if esp == "yuca":                                                         # uno o varios troncos con su penacho de hojas de espada
        n = 1 if w < 0.13 else 2 if rnd.random() < 0.7 else 3; al = [0.66, 0.40, 0.22][:n]; TR = mat(nm + "_tronco", (132, 112, 90), rough=0.95)
        for i in range(n):
            az = rnd.uniform(0, 6.28); x, y = (0, 0) if n == 1 else (rm * 0.36 * math.cos(az + i * 2.1), rm * 0.36 * math.sin(az + i * 2.1)); zt = z0 + a * al[i] * rnd.uniform(0.94, 1.04); r = min(0.045, max(0.010, 0.032 * h / 1.2)) * (1.0 if i == 0 else 0.86); pf = []; k = max(6, int((zt - z0) / 0.028))
            for j in range(k + 1): zz = z0 - 0.02 + (zt - z0 + 0.02) * j / k; pf += [(r * (1.06 - 0.18 * j / k), zz), (r * (0.98 - 0.18 * j / k), zz + 0.35 * (zt - z0) / k)]
            P.append(torno(nm + "_tronco", pf + [(0, zt + 0.01)], TR, c=(x, y, 0), seg=18)); lg = min(max(0.12, 1.18 * w), 0.62 * a) * (1.0 if i == 0 else 0.86); nh = 54 if i == 0 else 42
            for j in range(nh): t = j / (nh - 1); el = 1.45 - 1.75 * t ** 0.85; H_.hoja((x + 0.004 * math.cos(j * au), y + 0.004 * math.sin(j * au), zt - 0.05 * lg * t), _dir(j * au + rnd.uniform(-.15, .15), el), lg * rnd.uniform(0.82, 1.08) * (0.78 + 0.3 * math.sin(math.pi * min(1, t + .2))), lg * 0.098, curva=rnd.uniform(0.25, 0.85) * (0.7 + t), perfil=ESPADA, pliegue=0.5, n=8)
    elif esp == "palmera":                                                    # varas que salen de la tierra, cada una con sus foliolos
        for i in range(int(7 + 5 * min(1.0, h))):
            az = i * au + rnd.uniform(-.3, .3); el = rnd.uniform(1.18, 1.5) if i > 2 else 1.52; p0 = (rm * 0.35 * rnd.random() * math.cos(az), rm * 0.35 * rnd.random() * math.sin(az), z0 - 0.01); lg = a * rnd.uniform(0.78, 1.12); cu = rnd.uniform(0.5, 1.25); R_ = _curvo(p0, _dir(az, el), lg, cu, n=16); T_.tallo(R_, 0.005 + 0.003 * h, 0.0015); fo = min(0.55 * w + 0.05, 0.30 * lg)
            for j in range(5, 17):
                d = (R_[j] - R_[j - 1]).normalized(); la = d.cross(Vector((0, 0, 1))); la = la.normalized() if la.length > 1e-3 else Vector((1, 0, 0)); t = (j - 5) / 11
                for s_ in (-1, 1):
                    for m_ in (0.0, 0.5): p = R_[j - 1].lerp(R_[j], m_); H_.hoja(p, (la * s_ * 0.86 + d * 0.62 + Vector((0, 0, 0.12))), fo * (0.62 + 0.5 * math.sin(math.pi * (0.12 + 0.8 * t))) * rnd.uniform(0.9, 1.08), 0.062 * fo + 0.004, curva=rnd.uniform(0.35, 0.8), perfil=ESPADA, pliegue=0.45, n=4)
    elif esp == "arbolito":                                                   # tronco, ramas y copa de hojas pequeñas
        zc, rz = z0 + 0.66 * a, 0.36 * a; tr = [(0.012 * math.sin(5 * t), 0.012 * math.cos(4 * t), z0 - 0.02 + (0.46 * a + 0.02) * t) for t in [k / 8 for k in range(9)]]; B_ = _Mata(); B_.tallo(tr, 0.010 + 0.010 * h, 0.007 + 0.006 * h, 10); R_ = max(0.06, w)
        for i in range(26):
            f_ = i * au; q = rnd.uniform(0.35, 0.92); el = math.asin(max(-0.75, min(0.98, 1 - 1.75 * (i + .5) / 26))); fin = Vector((R_ * q * math.cos(f_) * math.cos(el), R_ * q * math.sin(f_) * math.cos(el), zc + rz * q * math.sin(el))); p0 = Vector(tr[rnd.randint(5, 8)]); m_ = p0.lerp(fin, 0.5) + Vector((0, 0, 0.05 * a)); B_.tallo([p0, p0.lerp(m_, 0.6), m_, m_.lerp(fin, 0.6), fin], 0.0045 + 0.002 * h, 0.0012, 5)
        nh = int(420 + 480 * min(1.0, R_ / 0.35)); lh = min(0.085, 0.034 + 0.05 * R_)
        for i in range(nh): f_ = i * au; el = math.asin(max(-0.86, min(0.995, 1 - 1.86 * (i + .5) / nh))); q = rnd.uniform(0.42, 1.0) ** 0.55; p = (R_ * q * math.cos(f_) * math.cos(el), R_ * q * math.sin(f_) * math.cos(el), zc + rz * q * math.sin(el)); H_.hoja(p, _dir(f_ + rnd.uniform(-1, 1), rnd.uniform(-0.9, 0.55)), lh * rnd.uniform(0.75, 1.15), lh * 0.46, curva=0.5, perfil=OVAL, pliegue=0.3, n=3, giro=rnd.uniform(-.5, .5))
        P.append(B_.malla(nm + "_ramas", LE))
    elif esp in ("grande", "potos"):                                          # hojas anchas con su rabillo; el potos, además, cuelga
        n = int(10 + 7 * min(1.0, h)) if esp == "grande" else 16; pf = OVAL if esp == "grande" else CORAZON
        for i in range(n):
            t = (i + .5) / n; az = i * au + rnd.uniform(-.25, .25); el = 1.42 - 0.95 * t; lg = a * (0.92 - 0.45 * t) * rnd.uniform(0.82, 1.0) if esp == "grande" else a * rnd.uniform(0.35, 0.8); hl = min(0.46 * lg + 0.03, 1.15 * w, 0.42) if esp == "grande" else min(0.11, 0.05 + 0.25 * w); R_ = _curvo((rm * 0.3 * math.cos(az), rm * 0.3 * math.sin(az), z0 - 0.01), _dir(az, el), max(0.03, lg - 0.45 * hl), 0.35 + 0.5 * t, n=6); T_.tallo(R_, 0.0035 + 0.003 * h, 0.0022); d = (R_[-1] - R_[-2]).normalized(); H_.hoja(R_[-1], (d * 0.55 + _dir(az, -0.15)), hl * rnd.uniform(0.88, 1.1), hl * (0.62 if esp == "grande" else 0.82), curva=rnd.uniform(0.5, 1.0), perfil=pf, pliegue=0.22, n=8, giro=rnd.uniform(-.25, .25))
        if esp == "potos":
            for i in range(9):
                az = i * au; R_ = [Vector((rm * 0.7 * math.cos(az), rm * 0.7 * math.sin(az), z0 + 0.02))]; d = _dir(az, 0.5); lg = min(1.05 * w + 0.55 * hm, 0.7)
                for j in range(14):
                    d = (d + Vector((rnd.uniform(-.12, .12), rnd.uniform(-.12, .12), -0.32))).normalized(); q = R_[-1] + d * lg / 14
                    if q.z < 0.02: q.z = 0.02; d = _dir(az, 0.0)
                    if math.hypot(q.x, q.y) < rm * 1.06 and q.z < hm: k_ = rm * 1.08 / max(1e-3, math.hypot(q.x, q.y)); q.x *= k_; q.y *= k_
                    R_.append(q)
                    if j > 0: H_.hoja(q, _dir(az + (1.3 if j % 2 else -1.3) + rnd.uniform(-.3, .3), rnd.uniform(-.2, .5)), rnd.uniform(0.05, 0.085), 0.058, curva=0.9, perfil=CORAZON, pliegue=0.2, n=5)
                T_.tallo(R_, 0.0022, 0.0012, 5)
    elif esp == "sansevieria":                                                # cuchillas de pie, veteadas y con el borde claro
        B2 = _Mata(); CL = _verde(nm + "_borde", [int(v) for v in np.clip(np.array(verde) * 0.35 + np.array([206, 200, 120]) * 0.65, 0, 255)], 0.08, 0.4, 0.15); n = int(12 + 10 * min(1.0, rm / 0.14))
        for i in range(n): az = i * au; q = rm * 0.62 * math.sqrt((i + .5) / n); lg = a * rnd.uniform(0.55, 1.0) * (1.0 - 0.25 * q / rm); an = min(0.075, 0.05 + 0.03 * h) * rnd.uniform(0.8, 1.1); p0 = (q * math.cos(az), q * math.sin(az), z0 - 0.01); d = _dir(az, 1.50 - 0.35 * q / rm * rnd.random()); g_ = rnd.uniform(0, 3.14); pf = lambda t: (min(1.0, 0.62 + 1.6 * t)) * (1 - max(0, t - 0.55) / 0.45) ** 0.6; H_.hoja(p0, d, lg, an * 0.86, curva=0.10, perfil=pf, pliegue=0.45, n=9, giro=g_); B2.hoja(p0, d, lg * 1.004, an, curva=0.10, perfil=pf, pliegue=0.446, n=9, giro=g_)
        P.append(B2.malla(nm + "_borde", CL))
        nt = HO.node_tree; mx = next(q for q in nt.nodes if q.type == "MIX"); tc = nt.nodes.new("ShaderNodeTexCoord"); wv = nt.nodes.new("ShaderNodeTexWave"); wv.bands_direction = "Z"; wv.inputs["Scale"].default_value = 9.0; wv.inputs["Distortion"].default_value = 7.0; wv.inputs["Detail"].default_value = 3.0; nt.links.new(tc.outputs["Object"], wv.inputs["Vector"]); r_ = nt.nodes.new("ShaderNodeMapRange"); r_.inputs["To Min"].default_value = 0.42; r_.inputs["To Max"].default_value = 1.15; nt.links.new(wv.outputs[1], r_.inputs["Value"]); cc = next(q for q in nt.nodes if q.type == "COMBINE_COLOR")
        for i in range(3): nt.links.new(r_.outputs["Result"], cc.inputs[i])
    elif esp == "cactus":
        CA = _verde(nm + "_cactus", verde, 0.05, 0.6, 0.0); ES = mat(nm + "_espinas", (232, 222, 196), rough=0.7)
        for i in range(1 if w < 0.09 else 3):
            az = i * 2.2 + 0.4; q = 0.0 if i == 0 else rm * 0.46; r = min(0.75 * w, 0.62 * rm if i == 0 else 0.34 * rm); al = a * (1.0, 0.55, 0.4)[i]; vs, fs = [], []; nr, na = 26, 48; E_ = _Mata()
            for j in range(nr + 1):
                t = j / nr; k_ = (min(1.0, 0.72 + 1.4 * t) if t < 0.82 else math.sqrt(max(0.0, 1 - ((t - 0.82) / 0.18) ** 2)))
                for u in range(na): an = 2 * math.pi * u / na; s_ = r * k_ * (0.90 + 0.10 * math.cos(12 * an)); vs.append((q * math.cos(az) + s_ * math.cos(an), q * math.sin(az) + s_ * math.sin(an), z0 - 0.01 + al * t))
            for j in range(nr):
                for u in range(na): u2 = (u + 1) % na; fs.append((j * na + u, j * na + u2, (j + 1) * na + u2, (j + 1) * na + u))
            P.append(malla(nm + "_cuerpo", vs, fs, [CA], suave=True))
            for j in range(2, nr - 1, 2):
                for u in range(12):
                    v_ = Vector(vs[j * na + u * 4]); c_ = Vector((q * math.cos(az), q * math.sin(az), v_.z)); d = (v_ - c_).normalized() if (v_ - c_).length > 1e-4 else Vector((0, 0, 1))
                    for z_ in range(3): E_.tallo([v_, v_ + (d + Vector((rnd.uniform(-.6, .6), rnd.uniform(-.6, .6), rnd.uniform(-.5, .8)))).normalized() * min(0.014, 0.16 * r + 0.004)], 0.0005, 0.0002, 3)
            P.append(E_.malla(nm + "_espinas", ES))
    elif esp == "suculenta":
        n = 44; lg = min(1.05 * w, 0.95 * a + 0.03)
        for i in range(n): t = i / n; H_.hoja((0.003 * math.cos(i * au), 0.003 * math.sin(i * au), z0 + 0.012 + 0.10 * lg * (1 - t)), _dir(i * au, 1.40 - 1.15 * t), lg * (0.42 + 0.62 * t), lg * (0.20 + 0.12 * t), curva=-0.35, perfil=lambda t: min(1.0, 0.55 + 0.9 * t) * (1 - max(0, t - 0.62) / 0.38) ** 0.7, pliegue=0.42, n=6)
    elif esp in ("orquidea", "flores"):
        fl = flor or ((238, 232, 236) if esp == "orquidea" else (226, 150, 160)); FL = _verde(nm + "_petalo", fl, 0.10, 0.55, 0.35); F_ = _Mata(); CE = mat(nm + "_centro", (214, 176, 70), rough=0.8); az0 = rnd.uniform(0, 6.28)
        def lirio_(p, d, r):                                                  # (25 dic) seis pétalos largos y en punta que se abren hacia atrás, y los estambres
            d = Vector(d).normalized(); a_ = d.cross(Vector((0.2, 0.1, 0.97))).normalized(); b_ = d.cross(a_)
            for i in range(6): an = math.pi * i / 3 + 0.2; e_ = a_ * math.cos(an) + b_ * math.sin(an); F_.hoja(p, e_ * 0.62 + d * 0.78, r * (1.0 if i % 2 else 0.94), r * (0.36 if i % 2 else 0.27), curva=1.15, perfil=lambda t: math.sin(math.pi * min(1.0, 0.12 + 0.88 * t ** 0.8)) ** 0.75, pliegue=0.28, n=8, arriba=tuple(d))
            for i in range(5): an = 2 * math.pi * i / 5; q = Vector(p) + d * 0.50 * r + (a_ * math.cos(an) + b_ * math.sin(an)) * 0.13 * r; T_.tallo([tuple(Vector(p) + d * 0.05 * r), tuple(q)], 0.0009, 0.0007, 4); ex_.append(cil(nm + "_estambre", tuple(q - a_ * 0.05 * r), tuple(q + a_ * 0.05 * r), 0.022 * r, mat(nm + "_polen", (172, 92, 34), rough=0.9), seg=8))
        def tulipan_(p, d, r):                                                # seis pétalos anchos y cerrados en copa
            d = Vector(d).normalized(); a_ = d.cross(Vector((0.2, 0.1, 0.97))).normalized(); b_ = d.cross(a_)
            for i in range(6): an = math.pi * i / 3; e_ = a_ * math.cos(an) + b_ * math.sin(an); F_.hoja(tuple(Vector(p) + e_ * 0.10 * r), e_ * (0.42 if i % 2 else 0.30) + d * 0.92, r * (1.0 if i % 2 else 1.04), r * 0.66, curva=-0.85, perfil=lambda t: math.sin(math.pi * min(1.0, 0.16 + 0.80 * t)) ** 0.6, pliegue=0.55, n=7, arriba=tuple(-e_))
        def rosa_(p, d, r):                                                   # pétalos apretados por capas
            d = Vector(d).normalized(); a_ = d.cross(Vector((0.2, 0.1, 0.97))).normalized(); b_ = d.cross(a_)
            for v_ in range(5):
                for i in range(5): an = 2 * math.pi * (i + 0.5 * v_) / 5 + 0.3 * v_; e_ = a_ * math.cos(an) + b_ * math.sin(an); el = 0.18 + 0.27 * v_; F_.hoja(tuple(Vector(p) + d * 0.06 * r * v_), e_ * math.cos(el) + d * math.sin(el), r * (1 - 0.13 * v_), r * (0.95 - 0.12 * v_), curva=-0.75 - 0.1 * v_, perfil=OVAL, pliegue=0.45, n=5, arriba=tuple(-e_ if v_ > 1 else d))
        def flor_(p, d, r, petalos=5, vueltas=1):
            d = Vector(d).normalized(); a_ = d.cross(Vector((0.2, 0.1, 0.97))).normalized(); b_ = d.cross(a_)
            for v_ in range(vueltas):
                for i in range(petalos): an = 2 * math.pi * (i + 0.5 * v_) / petalos; e_ = a_ * math.cos(an) + b_ * math.sin(an); F_.hoja(p, e_ * math.cos(0.25 + 0.42 * v_) + d * math.sin(0.25 + 0.42 * v_), r * (1 - 0.17 * v_), r * (0.92 if petalos < 7 else 0.55), curva=0.35, perfil=OVAL, pliegue=0.12, n=4, arriba=tuple(d))
            ex_.append(torno(nm + "_centro", [(0, 0), (0.16 * r, 0.0), (0.12 * r, 0.10 * r), (0, 0.14 * r)], CE, c=tuple(Vector(p) + d * 0.004), seg=12))
        if esp == "orquidea":
            for i in range(6): az = az0 + i * math.pi + rnd.uniform(-.4, .4); H_.hoja((0, 0, z0), _dir(az, 0.55 - 0.05 * i), min(0.26, 0.5 * a + 0.05), min(0.07, 0.035 + 0.1 * w), curva=0.9, perfil=OVAL, pliegue=0.3, n=7)
            for k in range(1 if w < 0.12 else 2):
                az = az0 + 1.2 + 2.4 * k; R_ = _curvo((0.01 * k, 0, z0), _dir(az, 1.42), 1.28 * a, 1.9, n=20); T_.tallo(R_, 0.0028, 0.0014, 6)
                for j in range(11, 21): e_ = (R_[j] - R_[j - 1]).normalized().cross(Vector((0, 0, 1))); s_ = 1 if j % 2 else -1; p = R_[j] + (e_ * s_ * 0.6 + Vector((0, 0, -0.35))) * 0.03; flor_(p, e_ * s_ * 0.35 + _dir(az, 0.05), min(0.040, 0.018 + 0.05 * a) * (1.05 - 0.035 * (j - 11)))
        else:
            n = int(9 + 9 * min(1.0, w / 0.16)); n = max(6, int(0.55 * n)) if flor_tipo == "lirio" else int(0.8 * n) if flor_tipo in ("tulipan", "rosa") else n
            for i in range(n):
                t = math.sqrt((i + .5) / n); az = i * au; R_ = _curvo((rm * 0.25 * math.cos(az), rm * 0.25 * math.sin(az), hm * 0.25), _dir(az, 1.50 - 0.62 * t), (h - hm * 0.25) * (1.02 - 0.22 * t), 0.35, n=6); T_.tallo(R_, 0.0022, 0.0016, 5); r = min(0.052, 0.024 + 0.10 * w); d_ = R_[-1] - R_[-2]
                if flor_tipo == "lirio": lirio_(R_[-1], d_, min(0.115, 0.055 + 0.20 * w) * rnd.uniform(0.85, 1.1))
                elif flor_tipo == "tulipan": tulipan_(R_[-1], d_ + Vector((0, 0, 0.5 * d_.length)), min(0.062, 0.035 + 0.10 * w) * rnd.uniform(0.9, 1.1))
                elif flor_tipo == "rosa": rosa_(R_[-1], d_, min(0.040, 0.020 + 0.08 * w) * rnd.uniform(0.85, 1.1))
                elif flor_tipo == "margarita": flor_(R_[-1], d_, r * rnd.uniform(0.85, 1.1), 13, 1)
                else: flor_(R_[-1], d_, r * rnd.uniform(0.85, 1.1), 7, 3)
                for j in (3, 4): H_.hoja(R_[j], _dir(az + rnd.uniform(-1.5, 1.5), 0.5), 0.06 + 0.10 * w, 0.026, curva=0.6, perfil=OVAL, n=4)
        P.append(F_.malla(nm + "_petalos", FL))
    elif esp == "ramas":                                                      # ramas secas en un jarrón
        for i in range(int(7 + 6 * min(1.0, w / 0.2))):
            az = i * au; R_ = _curvo((rm * 0.2 * math.cos(az), rm * 0.2 * math.sin(az), hm * 0.2), _dir(az, rnd.uniform(1.1, 1.5)), (h - hm * 0.2) * rnd.uniform(0.75, 1.02), 0.2, n=10, rnd=rnd, tiembla=0.07); T_.tallo(R_, 0.0028, 0.0009, 5)
            for j in range(4, 11):
                if rnd.random() < 0.75: q = _curvo(R_[j], (R_[j] - R_[j - 1]).normalized() + Vector((rnd.uniform(-.8, .8), rnd.uniform(-.8, .8), 0.2)), 0.12 * h * rnd.uniform(0.5, 1.2), 0.1, n=4, rnd=rnd, tiembla=0.1); T_.tallo(q, 0.0014, 0.0006, 4)
        TV = mat(nm + "_rama", (128, 104, 82) if max(verde) - min(verde) < 30 else verde, rough=0.9)
    else:                                                                     # helecho, cinta y lo que no se sabe: mata de hojas finas arqueadas
        n = 95 if esp == "helecho" else 60
        for i in range(n): t = (i + .5) / n; lg = (0.55 + 0.6 * t) * min(1.25 * math.hypot(w, 0.55 * a), 1.3 * a) * rnd.uniform(0.75, 1.05); H_.hoja((rm * 0.25 * math.cos(i * au), rm * 0.25 * math.sin(i * au), z0), _dir(i * au + rnd.uniform(-.2, .2), 1.42 - 0.85 * t), lg, lg * (0.055 if esp == "helecho" else 0.12), curva=rnd.uniform(1.0, 1.9), perfil=ESPADA if esp == "helecho" else OVAL, pliegue=0.4, n=9)
    # que quepa en lo que mide: ni más ancha ni más alta de lo que se vio
    V_ = H_.v + T_.v
    if V_:
        rr = np.percentile([math.hypot(x, y) for x, y, _ in V_], 97); za = np.percentile([z for _, _, z in V_], 99.5); kx, kz = min(1.0, 1.08 * max(w, 0.05) / max(rr, 1e-3)), min(1.0, max(0.05, h - z0) / max(za - z0, 1e-3)); f_ = lambda L: [(x * (kx if z > z0 else 1.0), y * (kx if z > z0 else 1.0), z0 + (z - z0) * kz if z > z0 else z) for x, y, z in L]
        if min(kx, kz) < 0.98 and esp not in ("orquidea", "flores"): H_.v, T_.v = f_(H_.v), f_(T_.v)
    return [p for p in P + [H_.malla(nm + "_hojas", HO), T_.malla(nm + "_tallos", TV)] + ex_ if p is not None]
