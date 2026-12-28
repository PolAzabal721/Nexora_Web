# (25 dic) Estores y persianas, delante de su ventana (lo carga constructor_blender.py con exec). Lo que se ve en las fotos lo busca estores.py.
# Ejes de la pared: x a lo largo, y hacia fuera (la habitación queda en y negativa), z hacia arriba.
def al_trasluz(m, c, k):
    """a una tela le añade la parte de luz de fuera que la atraviesa"""
    nt = m.node_tree
    if any(x.type == "BSDF_TRANSLUCENT" for x in nt.nodes): return m
    b = next((x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"), None); o = next((x for x in nt.nodes if x.type == "OUTPUT_MATERIAL"), None)
    if not b or not o: return m
    tr = nt.nodes.new("ShaderNodeBsdfTranslucent"); tr.inputs["Color"].default_value = srgb(c); ms = nt.nodes.new("ShaderNodeMixShader"); ms.inputs[0].default_value = k
    nt.links.new(b.outputs[0], ms.inputs[1]); nt.links.new(tr.outputs[0], ms.inputs[2]); nt.links.new(ms.outputs[0], o.inputs["Surface"]); return m


def tela_con_dibujo(n, c, te, **k):
    """(26 dic) la tela de la cortina, con su dibujo a su tamaño, también en el estor y en la galería. te: dict(img, ancho, alto) o None"""
    if te and te.get("img") and os.path.exists(os.path.join(TEX, te["img"])): return mat(n, c, img=te["img"], uv=True, rough=0.92, sheen=0.4, pbr="lino", pbr_tile=0.16, pbr_normal=0.4, ext="MIRROR"), True
    return mat(n, c, **k), False


def uv_de_pared(P, te, z1):
    """el dibujo cae derecho desde lo alto (z1): las piezas están en coordenadas de pared"""
    for ob in P:
        me = ob.data; l = me.uv_layers[0] if me.uv_layers else me.uv_layers.new(name="UVMap")
        for i, q in enumerate(me.loops): v = me.vertices[q.vertex_index].co; l.data[i].uv = ((v.x - te.get("x0", 0.0)) / te["ancho"], 1 - (z1 - v.z) / te["alto"])
    return P


def estor_romano(n, u0, u1, z0, z1, y, m, capas, techo=lambda u: 99.0):
    """la tela baja lisa, con la marca de cada varilla, y abajo se recoge en capas: cada una asoma dos dedos por debajo de la de delante"""
    W = u1 - u0; nu = max(8, int(W / 0.05)); capas = max(1, capas); P = []; paso = 0.024; r = 0.0045
    for k in range(capas):
        zb = z0 + paso * (capas - 1 - k); yk = y + 0.0105 * k; V, F = [], []; ref = None
        for i in range(nu + 1):
            s = i / nu; u = u0 + W * s + (0.004 * (k % 2) * (1 - 2 * s)); cae = 0.007 * math.sin(2 * math.pi * s) ** 2 * (1 if capas > 1 else 0.3); b = zb - cae; tope = min(z1, techo(u) - 0.012) if k == 0 else zb + 0.10; tope = max(tope, b + 0.03); fila = []
            nf = 26 if k == 0 else 3
            for j in range(nf + 1): z = tope + (b + r - tope) * j / nf; fila.append((u, yk - (0.0035 * abs(math.sin(math.pi * (z1 - z) / 0.24)) ** 3 if k == 0 else 0), z))
            for j in range(1, 5): a = math.pi * j / 5; fila.append((u, yk + r * (1 - math.cos(a)), b + r - r * math.sin(a)))
            fila.append((u, yk + 2 * r, b + r)); fila.append((u, yk + 2 * r, min(tope, b + 0.06))); V += fila; ref = len(fila)
        for i in range(nu):
            for j in range(ref - 1): a = i * ref + j; F.append((a, a + ref, a + ref + 1, a + 1))
        P.append(malla(f"{n}_capa{k}", V, F, [m], suave=True))
    return P


def estor_enrollable(n, u0, u1, z0, z1, y, m, techo=lambda u: 99.0):
    """tela lisa con su contrapeso abajo, el rollo arriba y la cadena a un lado"""
    BL = mat("pvc_estor", (236, 236, 232), rough=0.35); z1 = min(z1, techo(u0) - 0.01, techo(u1) - 0.01); zr = z1 - 0.026; W = u1 - u0; V = [(u0, y, z0 + 0.012), (u1, y, z0 + 0.012), (u1, y, zr), (u0, y, zr)]; t = malla(n + "_tela", V, [(0, 1, 2, 3)], [m]); g = t.modifiers.new("g", "SOLIDIFY"); g.thickness = 0.0012
    P = [t, caja(n + "_peso", u0, u1, y - 0.006, y + 0.006, z0, z0 + 0.024, m, bev=0.003), cil(n + "_rollo", (u0, y + 0.018, zr), (u1, y + 0.018, zr), 0.019, m, seg=24)]
    for a in (u0 - 0.008, u1): P.append(caja(n + "_soporte", a, a + 0.008, y - 0.004, y + 0.038, zr - 0.022, zr + 0.026, BL, bev=0.002))
    x = u1 - 0.012
    for d in (0.0, 0.016): P.append(cil(n + "_cadena", (x, y - 0.012 - d, zr), (x, y - 0.012 - d, max(z0 - 0.25, zr - 0.95)), 0.0014, BL, seg=8))
    return P


def persiana_veneciana(n, u0, u1, z0, z1, y, m, paso=0.025, inc=24, techo=lambda u: 99.0):
    """lamas de verdad, algo curvadas y giradas «inc» grados, con su cajón, su listón de abajo y los cordones"""
    z1 = min(z1, techo(u0) - 0.01, techo(u1) - 0.01); zt = z1 - 0.038; an = paso * 1.14; N_ = max(2, int((zt - z0 - 0.02) / paso)); V, F = [], []; ca, sa = math.cos(math.radians(inc)), math.sin(math.radians(inc)); rnd = random.Random(len(n)); Q = 4
    for i in range(N_):
        zc = zt - paso * (i + 0.6); g = rnd.uniform(-0.0006, 0.0006)
        for u in (u0 + 0.003, u1 - 0.003):
            for q in range(Q + 1):
                t = q / Q - 0.5; c = 0.10 * an * (1 - 4 * t * t); V.append((u, y + t * an * ca - c * sa, zc + g + t * an * sa + c * ca))
        a = i * 2 * (Q + 1); F += [(a + q, a + Q + 1 + q, a + Q + 2 + q, a + q + 1) for q in range(Q)]
    t = malla(n + "_lamas", V, F, [m], suave=True); so = t.modifiers.new("g", "SOLIDIFY"); so.thickness = 0.0006 if paso < 0.035 else 0.0026; so.offset = 0
    P = [t, caja(n + "_cajon", u0, u1, y - an / 2 - 0.004, y + an / 2 + 0.004, zt, z1, m, bev=0.002), caja(n + "_liston", u0 + 0.002, u1 - 0.002, y - an / 2, y + an / 2, z0, z0 + 0.012, m, bev=0.003)]
    CO = mat("cordon_estor", (228, 226, 220), rough=0.9); k = max(2, int(round((u1 - u0) / 0.55)) + 1)
    for j in range(k):
        x = u0 + 0.10 + (u1 - u0 - 0.20) * j / (k - 1)
        for d in (-an / 2 - 0.001, an / 2 + 0.001): P.append(cil(n + "_cordon", (x, y + d * ca, z0 + 0.01), (x, y + d * ca, zt), 0.0009 if paso < 0.035 else 0.004, CO, seg=6))
    P.append(cil(n + "_varilla", (u0 + 0.05, y - an / 2 - 0.012, zt + 0.004), (u0 + 0.055, y - an / 2 - 0.010, max(z0 + 0.1, zt - 0.75)), 0.004, CO, seg=8)); return P


def persiana_vertical(n, u0, u1, z0, z1, y, m, inc=38, techo=lambda u: 99.0):
    """lamas de tela de arriba abajo, giradas, colgadas de su riel"""
    BL = mat("pvc_estor", (236, 236, 232), rough=0.35); z1 = min(z1, techo(u0) - 0.01, techo(u1) - 0.01); zt = z1 - 0.036; an = 0.089; paso = 0.079; N_ = max(2, int((u1 - u0) / paso)); V, F = [], []; rnd = random.Random(len(n) + 3); Q = 4
    for i in range(N_):
        x = u0 + (u1 - u0) * (i + 0.5) / N_; a = math.radians(inc + rnd.uniform(-3, 3)); k0 = len(V)
        for z in (z0 + 0.006, zt - 0.02):
            for q in range(Q + 1): t = q / Q - 0.5; c = 0.05 * an * (1 - 4 * t * t); V.append((x + t * an * math.cos(a) + c * math.sin(a), y + t * an * math.sin(a) - c * math.cos(a), z))
        F += [(k0 + q, k0 + q + 1, k0 + Q + 2 + q, k0 + Q + 1 + q) for q in range(Q)]
    t = malla(n + "_lamas", V, F, [m], suave=True); so = t.modifiers.new("g", "SOLIDIFY"); so.thickness = 0.0010; so.offset = 0
    return [t, caja(n + "_riel", u0, u1, y - 0.02, y + 0.02, zt, z1, BL, bev=0.003)]


def contraventana(n, u0, u1, z0, z1, y, m):
    """postigos de lamas: hojas con su bastidor y las lamas anchas dentro"""
    k = max(1, int(round((u1 - u0) / 0.52))); P = []; b = 0.05
    for i in range(k):
        a0, a1 = u0 + (u1 - u0) * i / k + 0.002, u0 + (u1 - u0) * (i + 1) / k - 0.002; mi = [z0, z1] if z1 - z0 < 1.5 else [z0, (z0 + z1) / 2, z1]
        for q in ((a0, a0 + b, z0, z1), (a1 - b, a1, z0, z1)): P.append(caja(n + "_montante", q[0], q[1], y - 0.014, y + 0.014, q[2], q[3], m, bev=0.003))
        for za, zb in zip(mi, mi[1:]):
            for q in ((za, za + 0.07), (zb - 0.07, zb)): P.append(caja(n + "_travesano", a0 + b, a1 - b, y - 0.014, y + 0.014, q[0], q[1], m, bev=0.003))
            N_ = max(2, int((zb - za - 0.15) / 0.057))
            for j in range(N_):
                q = caja(n + "_lama", a0 + b + 0.002, a1 - b - 0.002, -0.0315, 0.0315, -0.0045, 0.0045, m, bev=0.004); q.location = (0, y, za + 0.075 + (zb - za - 0.15) * (j + 0.5) / N_); q.rotation_euler = (math.radians(38), 0, 0); P.append(q)
    return P


def estor_pro(n, q, techo=None):
    """q: dict(u0, u1, z0, z1, clase, color, capas, paso) de estores.py"""
    techo = techo or (lambda u: 99.0); c = tuple(q["color"]); k = q["clase"]; y = -0.030; cl = max(0.0, (sum(c) / 3 - 90) / 165)
    if k in ("romano", "enrollable"):
        m, di = tela_con_dibujo(n + "_tela", c, q.get("tela"), rough=0.92, sheen=0.25, pbr="lino", pbr_tile=0.14, pbr_normal=0.35); m = al_trasluz(m, c, 0.10 + 0.35 * cl)
        if k == "romano": P = estor_romano(n, q["u0"], q["u1"], q["z0"], q["z1"], y, m, q.get("capas", 1), techo); return uv_de_pared(P, q["tela"], q["z1"]) if di else P
        return estor_enrollable(n, q["u0"], q["u1"], q["z0"], q["z1"], y, m, techo)
    if k == "vertical": return persiana_vertical(n, q["u0"], q["u1"], q["z0"], q["z1"], y - 0.03, al_trasluz(mat(n + "_lama", c, rough=0.9, pbr="lino", pbr_tile=0.14, pbr_normal=0.3), c, 0.10 + 0.35 * cl), techo=techo)
    m = acabado(n + "_lama", c) if max(c) - min(c) > 45 and sum(c) < 520 else mat(n + "_lama", c, rough=0.32, coat=0.15)
    return contraventana(n, q["u0"], q["u1"], q["z0"], q["z1"], y, m) if k == "contraventana" else persiana_veneciana(n, q["u0"], q["u1"], q["z0"], q["z1"], y - 0.006, m, paso=q.get("paso", 0.025), techo=techo)
