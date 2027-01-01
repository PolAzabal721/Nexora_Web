# Modelos de casa (23 dic): cama vestida, armarios y cajoneras con frentes de verdad, varios tipos de silla, mesas redondas,
# electrodomésticos, baño, puertas, ventanas y rodapié. Se ejecuta dentro de constructor_blender.py, después de modelos_pro.py
# (usa sus mat, caja, cil, torno, malla, link…).
# Convención de este archivo («marco propio»): x = ancho, -y = FRENTE (lo que mira a la habitación), +y = pared, z = alto.
# enmarcar() lo gira para que el frente caiga en la cara que diga o["frente"] ("y0", "y1", "x0" o "x1").

GIRO_FRENTE = {"y0": 0.0, "y1": math.pi, "x0": -math.pi / 2, "x1": math.pi / 2}


def medidas_frente(frente, ex, ey):
    """medio ancho y medio fondo vistos desde el frente"""
    return (ey, ex) if frente in ("x0", "x1") else (ex, ey)


def enmarcar(piezas, frente):
    bpy.context.view_layer.update(); R = Matrix.Rotation(GIRO_FRENTE[frente], 4, "Z")
    for p in piezas: p.matrix_world = R @ p.matrix_world
    return piezas


def es_madera(c):
    """tono de madera: del amarillo al marrón (un rojo o un rosa no lo son)"""
    r, g_, b = c[:3]; return max(c[:3]) - min(c[:3]) > max(22, 0.165 * max(c[:3])) and r >= g_ >= b and (g_ - b) >= 0.22 * (r - b)


ESPEJADOS = {str(o_["id"]) for o_ in E["objetos"] if o_.get("espejado")}
CHAPA = {o_["id"]: o_["chapa"] for o_ in E["objetos"] if o_.get("chapa")}; BIB.update(E.get("materiales") or {}); MADERA_QUE = {o_["id"]: o_["madera_que"] for o_ in E["objetos"] if o_.get("madera_que")}


def acabado(n, c, rough=0.38, madera=None):
    """material de un mueble por su color medido: chapa de madera teñida o lacado"""
    if n.startswith("obj") and n[3:].split("_")[0] in ESPEJADOS: return mat(n + "_espejado", (212, 213, 212), rough=0.05, metal=1.0)      # (30 dic) espejados.py
    if es_madera(c) if madera is None else madera:
        lum = sum(c[:3]) / 3; k = n[3:].split("_")[0] if n.startswith("obj") else ""; k = CHAPA.get(int(k)) if k.isdigit() else None; k = k and f"cat:{k}|{'h' if n.endswith(('_tapa', '_tab')) else 'v'}"
        q_ = MADERA_QUE.get(int(n[3:].split("_")[0])) if n.startswith("obj") and n[3:].split("_")[0].isdigit() else None      # (1 ene) la de tablones con nudos y la barnizada a muñeca salían las dos del mismo roble liso
        if q_ == "pulida" and q_ in BIB: m_ = mat(n + "_mad", c, rough=0.17, coat=0.55, pbr="pulida", pbr_color=True, pbr_tile=1.2, pbr_normal=0.10); return m_
        if q_ == "tablones" and q_ in BIB and any(k_ in n for k_ in ("_tablero", "_tabla", "_tapa", "_tab")): return mat(n + "_mad", c, rough=0.55, pbr="tablones", pbr_color=True, pbr_tile=3.0, pbr_normal=1.4)
        if k in BIB: return mat(n + "_mad", c, rough=0.45, pbr=k, pbr_color=True, pbr_tile=BIB[k].get("m", 1.0), pbr_normal=0.35)   # la chapa del catálogo que más se parece a la de la foto
        return mat(n + "_mad", c, rough=0.45, pbr="roble_claro" if lum > 120 else "roble", pbr_color=True, pbr_tile=0.9, pbr_normal=0.5)
    return mat(n + "_lac", alb(c), rough=rough, coat=0.25)


def vidrio_fino(n, color=(236, 244, 242), refleja=1.45, turbio=0.0):
    """(25 dic) cristal de paredes finas (un jarrón, un vaso): deja pasar lo de detrás y brilla solo por fuera. Con refracción de verdad, entre el cristal de fuera, el de dentro y el agua, el rayo se quedaba sin rebotes y el jarrón salía negro"""
    if (n, None) in _M: return _M[(n, None)]
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new; o = nt.nodes.new("ShaderNodeOutputMaterial"); mx = nt.nodes.new("ShaderNodeMixShader"); fr = nt.nodes.new("ShaderNodeFresnel"); tr = nt.nodes.new("ShaderNodeBsdfTransparent"); gl = nt.nodes.new("ShaderNodeBsdfGlossy"); ge = nt.nodes.new("ShaderNodeNewGeometry"); po = nt.nodes.new("ShaderNodeMath"); no = nt.nodes.new("ShaderNodeMath"); no.operation = "SUBTRACT"; no.inputs[0].default_value = 1.0; po.operation = "MULTIPLY"
    fr.inputs["IOR"].default_value = refleja; c = srgb(color); tr.inputs[0].default_value = c; gl.inputs["Roughness"].default_value = 0.02 + turbio; L(ge.outputs["Backfacing"], no.inputs[1]); L(fr.outputs[0], po.inputs[0]); L(no.outputs[0], po.inputs[1]); L(po.outputs[0], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(gl.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs[0]); _M[(n, None)] = m; return m


def loft(n, secciones, m, seg=40, exp=2.0, tapa_abajo=True, tapa_arriba=True, sub=0):
    """superficie por secciones: (z, cx, cy, rx, ry[, exponente]); exponente 2 = elipse, 4 o más = rectángulo redondeado"""
    me = bpy.data.meshes.new(n); bm = bmesh.new(); an = []
    for s in secciones:
        z, cx, cy, rx, ry = s[:5]; e = s[5] if len(s) > 5 else exp; fila = []
        for i in range(seg):
            a = 2 * math.pi * i / seg; ca, sa = math.cos(a), math.sin(a)
            fila.append(bm.verts.new((cx + rx * math.copysign(abs(ca) ** (2 / e), ca), cy + ry * math.copysign(abs(sa) ** (2 / e), sa), z)))
        an.append(fila)
    for a, b in zip(an, an[1:]):
        for i in range(seg): bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    if tapa_abajo: bm.faces.new(an[0][::-1])
    if tapa_arriba: bm.faces.new(an[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free(); ob = link(bpy.data.objects.new(n, me)); me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    if sub: s_ = ob.modifiers.new("s", "SUBSURF"); s_.levels = s_.render_levels = sub
    return ob


# ------------------------------------------------------------------ telas simuladas (caen y se arrugan de verdad)
def _fijar(ob, cuadros):
    """avanza la simulación y deja la malla tal como queda"""
    sc.frame_start = 1; sc.frame_end = cuadros
    for f in range(1, cuadros + 1): sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); ob.modifiers.clear(); ob.data = me
    sc.frame_set(1); return ob


def almohada(n, w, d, h, m, semilla=0):
    """un cojín o una almohada de w × d y h de grueso. (26 dic) La costura, en su sitio, y la tela algo mayor: al hincharse frunce junto a la costura. Hinchando un rectángulo suelto, los lados se metían y las esquinas salían como orejas (en todos los cojines)"""
    if E["render"].get("cojin_sin_orejas", True): a = _cojin_fruncido(n, w, d, h, m, semilla)
    else:                                                                     # siempre se simula la misma (68 × 42 cm) y se lleva a su medida: a otras medidas a veces se retorcía
        a = _almohada(n, 0.68, 0.42, h, m, semilla); X_ = [v.co.x for v in a.data.vertices]; Y_ = [v.co.y for v in a.data.vertices]; fx, fy = w / (max(X_) - min(X_)), d / (max(Y_) - min(Y_))
        for v in a.data.vertices: v.co.x *= fx; v.co.y *= fy
    uv = a.data.uv_layers.new(name="UVMap") if not a.data.uv_layers else a.data.uv_layers[0]   # la foto del cojín, por las dos caras (al revés por detrás)
    for q in a.data.polygons:
        for l in q.loop_indices: v = a.data.vertices[a.data.loops[l].vertex_index].co; x = v.x / w + 0.5; uv.data[l].uv = (x if q.normal.z > 0 else 1 - x, v.y / d + 0.5)
    return a


def cojines_apoyados(nm, o, Q, xa, xb, Y, prof, base, sgn, rnd, inc=(12, 20), mete=0.03):
    """los cojines de un sofá, apoyados en su respaldo. (26 dic) Si se le vieron las cuatro puntas, con su medida y ladeado como está («giro»), y el de delante, delante («capa»): estaban todos derechos y en zigzag. xa, xb: entre qué brazos; prof: a qué distancia del fondo"""
    P = []
    for k, q in enumerate(Q):
        w = q["w"]; h_ = q.get("h", w); im_ = q.get("img"); m = mat(f"{nm}_cojin_real{k}", q["color"], img=im_, uv=True, rough=0.95, sheen=0.4) if im_ else mat(f"{nm}_cojin_real{k}", q["color"], rough=0.95, sheen=0.7, pbr="tela_cojin", pbr_color=True, pbr_tile=0.25, pbr_normal=0.8)
        g = rnd.uniform(-7, 7); a = almohada(f"{nm}_cojin{k}", w, h_, 0.15 * min(1.0, max(0.8, min(w, h_) / 0.40)), m, semilla=o["id"] * 13 + k); i_ = rnd.uniform(*inc); gi = q.get("giro"); t = math.radians(gi if gi is not None else -0.4 * g); W_, H_ = w * math.cos(t) + h_ * abs(math.sin(t)), h_ * math.cos(t) + w * abs(math.sin(t))
        x = max(xa + W_ / 2 - mete, min(xb - W_ / 2 + mete, q["u"])); y = Y(*[prof + (0.05 * (k % 2) if q.get("capa") is None else 0.10 * min(2, q["capa"]))] * 2)[0]; a.rotation_euler = (math.radians(90 - i_ * sgn), -t, math.radians(g)); a.location = (x, y, base + 0.46 * (H_ if gi is not None else h_)); a["puesto"] = 1; P.append(a)
    return P


def _cojin_fruncido(n, w, d, h, m, semilla=0, crece=0.08, mete=0.04, roma=0.03):
    """funda con la costura fija (los lados, un pelo metidos; la punta, algo roma) y tela de sobra, que se hincha con presión de aire"""
    N_ = 30; M_ = max(12, int(N_ * d / w)); rnd = random.Random(semilla); vs = []; fs = []
    for cara in (0, 1):
        for j in range(M_ + 1):
            for i in range(N_ + 1):
                x, y = 2 * i / N_ - 1, 2 * j / M_ - 1; r = 1 - roma * max(0.0, abs(x) + abs(y) - 2 + 6 / N_) * N_ / 6
                vs.append((0.5 * w * x * (1 - mete * (1 - y * y) * abs(x) ** 3) * r, 0.5 * d * y * (1 - mete * min(1.5, w / d) * (1 - x * x) * abs(y) ** 3) * r, 0.0 if i in (0, N_) or j in (0, M_) else (1 if cara else -1) * (0.004 + 0.03 * math.sqrt((1 - x * x) * (1 - y * y))) + rnd.uniform(-1, 1) * 0.002))
    k = (N_ + 1) * (M_ + 1)
    for j in range(M_):
        for i in range(N_):
            a = j * (N_ + 1) + i; fs.append((a, a + N_ + 1, a + N_ + 2, a + 1)); a += k; fs.append((a, a + 1, a + N_ + 2, a + N_ + 1))
    ob = malla(n, vs, fs, [m], suave=True); L_ = ob.data.attributes.new("lado", "FLOAT", "POINT"); L_.data.foreach_set("value", [0.0 if v[2] == 0 else (1.0 if q >= k else -1.0) * math.sqrt(max(0.0, (1 - (2 * v[0] / w) ** 2) * (1 - (2 * v[1] / d) ** 2))) for q, v in enumerate(vs)])
    bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.to_mesh(ob.data); bm.free()                                             # (las caras ya miran hacia fuera: volviéndolas a orientar, a veces quedaban del revés y se hinchaba hacia dentro)
    G = ob.vertex_groups.new(name="costura"); G.add([v.index for v in ob.data.vertices if abs(v.co.z) < 1e-6], 1.0, "REPLACE")
    c = ob.modifiers.new("tela", "CLOTH"); s = c.settings; s.quality = 6; s.mass = 0.15; s.tension_stiffness = s.compression_stiffness = 25; s.shear_stiffness = 10; s.bending_stiffness = 0.4
    s.use_pressure = True; s.uniform_pressure_force = 6.0; s.effector_weights.gravity = 0.0; s.vertex_group_mass = "costura"; s.pin_stiffness = 50; s.shrink_min = -crece; c.collision_settings.use_collision = False
    try: _fijar(ob, 24)
    except Exception as e_: print("cojín sin simular", e_)
    zz = [v.co.z for v in ob.data.vertices]; alto = max(1e-3, max(zz) - min(zz)); la = [q.value for q in ob.data.attributes["lado"].data]
    for v, l_ in zip(ob.data.vertices, la): v.co.z *= h / alto; v.co.z = max(v.co.z, 0.18 * h * l_) if l_ > 0 else min(v.co.z, 0.18 * h * l_) if l_ < 0 else v.co.z      # junto a las puntas la cara de atrás asomaba por la de delante
    for p in ob.data.polygons: p.use_smooth = True
    sb = ob.modifiers.new("s", "SUBSURF"); sb.levels = sb.render_levels = 1
    return ob


def _almohada(n, w, d, h, m, semilla=0):
    """funda plana que se hincha con presión de aire: sale con sus arrugas en las esquinas"""
    N_ = 26; M_ = max(12, int(N_ * d / w)); rnd = random.Random(semilla); vs = []; fs = []
    for cara in (0, 1):
        for j in range(M_ + 1):
            for i in range(N_ + 1):
                borde = i in (0, N_) or j in (0, M_)
                vs.append((w * (i / N_ - 0.5), d * (j / M_ - 0.5), 0.0 if borde else (0.012 if cara else -0.012) + rnd.uniform(-1, 1) * 0.002))
    k = (N_ + 1) * (M_ + 1)
    for j in range(M_):
        for i in range(N_):
            a = j * (N_ + 1) + i; fs.append((a, a + N_ + 1, a + N_ + 2, a + 1)); a += k; fs.append((a, a + 1, a + N_ + 2, a + N_ + 1))
    ob = malla(n, vs, fs, [m], suave=True)
    bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()
    c = ob.modifiers.new("tela", "CLOTH"); s = c.settings; s.quality = 6; s.mass = 0.15
    s.tension_stiffness = s.compression_stiffness = 25; s.shear_stiffness = 10; s.bending_stiffness = 0.15
    s.use_pressure = True; s.uniform_pressure_force = 6.0; s.effector_weights.gravity = 0.0; c.collision_settings.use_collision = False
    try: _fijar(ob, 28)
    except Exception as e_: print("almohada sin simular", e_)
    zz = [v.co.z for v in ob.data.vertices]; alto = max(zz) - min(zz)
    if alto > 1e-3:
        for v in ob.data.vertices: v.co.z *= h / alto
    for p in ob.data.polygons: p.use_smooth = True
    sb = ob.modifiers.new("s", "SUBSURF"); sb.levels = sb.render_levels = 1
    return ob


def _ruido(X, Y, f, r):
    """ruido suave de cuadrícula, de unos 1/f metros. Centrado: con el origen en el borde de la cuadrícula, una raya recta partía la cama por el medio"""
    g = r.normal(0, 1, (64, 64)); x, y = (X * f + 31.5) % 63, (Y * f + 31.5) % 63; i, j = x.astype(int), y.astype(int); u, v = x - i, y - j; u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v); return g[i, j] * (1 - u) * (1 - v) + g[i + 1, j] * u * (1 - v) + g[i, j + 1] * (1 - u) * v + g[i + 1, j + 1] * u * v


def arrugas(X, Y, cuanto, semilla=0):
    """(26 dic) lo que sube la tela en cada punto (metros): pliegues sueltos de uno a tres centímetros de ancho, curvos, con un lado más empinado que el otro y casi todos hacia donde tira la tela, encima de unas ondas anchas"""
    r = np.random.default_rng(semilla); x0, x1, y0, y1 = X.min(), X.max(), Y.min(), Y.max(); wx, wy = X + 0.035 * _ruido(X, Y, 4.0, r), Y + 0.035 * _ruido(X, Y, 4.0, r); H = np.zeros_like(X); campo = r.uniform(0, np.pi)
    for _ in range(int(26 * (x1 - x0) * (y1 - y0) * (0.35 + 0.65 * cuanto))):
        cx, cy = r.uniform(x0, x1), r.uniform(y0, y1); an = campo + 0.9 * _ruido(np.array([cx - x0]), np.array([cy - y0]), 1.3, np.random.default_rng(semilla + 1))[0] + r.normal(0, 0.35); L, w = r.uniform(0.10, 0.42), r.uniform(0.010, 0.030); a = r.uniform(0.004, 0.013) * (w / 0.02) ** 0.7; ka = r.normal(0, 1.1)
        u = (wx - cx) * np.cos(an) + (wy - cy) * np.sin(an); q = np.abs(u) < 1.6 * L; t = (-(wx - cx) * np.sin(an) + (wy - cy) * np.cos(an) - ka * u * u) / w; q &= np.abs(t) < 9; uq, tq = u[q], t[q]; H[q] += a * np.exp(-(uq / L) ** 4) / np.cosh(np.clip(tq * (1 + 0.45 * np.sign(tq)), -12, 12))
    return cuanto * (1.15 * H + 0.016 * _ruido(X, Y, 2.6, r) + 0.007 * _ruido(X, Y, 6.0, r))


def _afinar_malla(P, k):
    """una cuadrícula de puntos (filas, columnas, 3), k veces más fina, por curvas que pasan por ellos (Catmull-Rom)"""
    def una(A):
        n = len(A); t = np.arange((n - 1) * k + 1) / k; i = np.minimum(t.astype(int), n - 2); u = (t - i)[:, None, None]; B = np.concatenate([2 * A[:1] - A[1:2], A, 2 * A[-1:] - A[-2:-1]]); a, b, c, d = B[i], B[i + 1], B[i + 2], B[i + 3]; return 0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3)
    return una(una(P).transpose(1, 0, 2)).transpose(1, 0, 2)


def _de_la_foto(G, uv, X, Y):
    """las arrugas que tiene la cama en la foto, cada una en su sitio; fuera de la foto, en espejo como el dibujo"""
    U = np.array([uv(float(a), float(b)) for a, b in zip(X.ravel(), Y.ravel())]); U = np.abs((U + 1) % 2 - 1); h, w = G.shape; x, y = U[:, 0] * (w - 1), (1 - U[:, 1]) * (h - 1); i, j = np.minimum(x.astype(int), w - 2), np.minimum(y.astype(int), h - 2); u, v = x - i, y - j
    return ((G[j, i] * (1 - u) + G[j, i + 1] * u) * (1 - v) + (G[j + 1, i] * (1 - u) + G[j + 1, i + 1] * u) * v).reshape(X.shape)


def _arrugar(ob, nx, ny, R, m, uv, cuanto, semilla, k=3, foto=None):
    """la tela ya posada, tres veces más fina y con sus arrugas hacia fuera"""
    v = np.empty(3 * len(ob.data.vertices), np.float64); ob.data.vertices.foreach_get("co", v); P = _afinar_malla(v.reshape(ny + 1, nx + 1, 3), k); Y, X = np.meshgrid(np.linspace(R[2], R[3], P.shape[0]), np.linspace(R[0], R[1], P.shape[1]), indexing="ij"); N = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)); N /= np.maximum(1e-9, np.linalg.norm(N, axis=-1, keepdims=True)); h = arrugas(X, Y, min(1.0, cuanto), semilla)
    if foto is not None: h = 0.4 * h + _de_la_foto(foto, uv, X, Y)
    P = P + N * (h - np.percentile(h, 25))[..., None]; H_, W_ = P.shape[:2]; i = np.arange((H_ - 1) * W_).reshape(H_ - 1, W_)[:, :-1].ravel(); C = np.stack([i, i + 1, i + W_ + 1, i + W_], 1).tolist(); n = ob.name; uvs = None
    if uv: UV = [uv(float(a), float(b)) for a, b in zip(X.ravel(), Y.ravel())]; uvs = [UV[j] for c in C for j in c]
    bpy.data.objects.remove(ob); return malla(n, [tuple(q) for q in P.reshape(-1, 3).tolist()], C, [m], uvs=uvs, suave=True)


def _rampa_colcha(t): t = min(1.0, max(0.0, t)); return t * t * (3 - 2 * t)      # (30 dic) la colcha empieza a caer por encima del bulto de las almohadas: empezando a ras del colchón, nacía dentro de él y salía a picos


def _con_relieve(ob, zc, r, W, L):
    """(31 dic) la colcha toma la forma medida en la cama de verdad; en los bordes y por lo que cuelga se queda como cayó"""
    Z, nx, ny = r["z"], r["nx"], r["ny"]
    def en(x, y):
        u, v = min(nx - 1.0, max(0.0, (x + W) / (2 * W) * nx - 0.5)), min(ny - 1.0, max(0.0, (y + L) / (2 * L) * ny - 0.5)); i, j = min(nx - 2, int(u)), min(ny - 2, int(v)); u, v = _rampa_colcha(u - i), _rampa_colcha(v - j)
        return (Z[j][i] * (1 - u) + Z[j][i + 1] * u) * (1 - v) + (Z[j + 1][i] * (1 - u) + Z[j + 1][i + 1] * u) * v
    for v in ob.data.vertices:
        b = min(W - abs(v.co.x), v.co.y + L)
        if b > 0 and v.co.z > zc - 0.03: v.co.z += _rampa_colcha(b / 0.12) * max(-0.04, en(v.co.x, v.co.y) - 0.025); v.co.z = max(v.co.z, zc + 0.022)


def colcha(n, x0, x1, y0, y1, z, choque, m, uv=None, suelo=0.03, grosor=0.018, semilla=0, fijo=(), arrugada=0.0, relieve=None, foto=None):
    """tela que cae sobre la cama. choque = piezas con las que tropieza; uv(x, y) → coordenadas de la foto (o None). (26 dic) arrugada, de 0 (recién planchada) a 1 (cama sin hacer)"""
    p_ = 0.035; nx, ny = max(8, int((x1 - x0) / p_)), max(8, int((y1 - y0) / p_)); rnd = random.Random(semilla); vs = []; fs = []
    fx, fy = [rnd.uniform(0, 6.28) for _ in range(4)], [rnd.uniform(0, 6.28) for _ in range(4)]
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny
            sube = max([(t_[5] - z + 0.02) * _rampa_colcha(1.0 - math.hypot(max(t_[0] - x, 0.0, x - t_[1]), max(t_[2] - y, 0.0, y - t_[3])) / 0.22) for t_ in choque if t_[5] > z + 0.04 and t_[1] - t_[0] > 0.3 and t_[3] - t_[2] > 0.2] or [0.0])
            vs.append((x, y, z + sube + 0.03 + 0.012 * math.sin(7 * x + 3 * y + fx[0]) + 0.010 * math.sin(4 * y - 6 * x + fy[1]) + 0.006 * math.sin(13 * y + fx[2])))
    for j in range(ny):
        for i in range(nx): a = j * (nx + 1) + i; fs.append((a, a + 1, a + nx + 2, a + nx + 1))
    uvs = None
    if uv: uvs = [uv(vs[i][0], vs[i][1]) for f in fs for i in f]
    ob = malla(n, vs, fs, [m], uvs=uvs, suave=True)
    # tropieza con cajas simples (con el colchón de verdad, redondeado y subdividido, la tela lo atravesaba)
    topes = [caja("tope", *t_[:6], m, bev=t_[6] if len(t_) > 6 else 0.03) for t_ in choque] + [caja("tope", x0 - 1, x1 + 1, y0 - 1, y1 + 1, suelo - 0.05, suelo, m)]
    for q in topes:
        c = q.modifiers.new("choque", "COLLISION"); q.collision.thickness_outer = 0.012; q.collision.cloth_friction = 18
    c = ob.modifiers.new("tela", "CLOTH"); s = c.settings; s.quality = 7; s.mass = 0.35
    s.tension_stiffness = s.compression_stiffness = 18; s.shear_stiffness = 8; s.bending_stiffness = 0.35; s.air_damping = 2.0
    c.collision_settings.collision_quality = 3; c.collision_settings.distance_min = 0.01; c.collision_settings.use_self_collision = False
    if fijo:                                                                  # (25 dic) remetida por un lado (hay un brazo): sin sujetarla ahí, lo que cuelga por el otro tiraba de toda la colcha y dejaba el colchón al aire
        q = [i for i, v in enumerate(vs) if any(abs(v[0] - e) < 0.03 for e in fijo)]; vg = ob.vertex_groups.new(name="remetida"); vg.add(q, 1.0, "REPLACE"); s.vertex_group_mass = "remetida"; s.pin_stiffness = 1.0
    try: _fijar(ob, 70)
    except Exception as e_: print("colcha sin simular", e_)
    for q in topes: bpy.data.objects.remove(q)
    if relieve: _con_relieve(ob, z - 0.02, *relieve)
    if arrugada > 0.02 and len(ob.data.vertices) == (nx + 1) * (ny + 1):
        try: ob = _arrugar(ob, nx, ny, (x0, x1, y0, y1), m, uv, arrugada, semilla, k=4 if foto is not None else 3, foto=foto); g_ = ob.modifiers.new("g", "SOLIDIFY"); g_.thickness = grosor; g_.offset = 1; return ob
        except Exception as e_: print("colcha sin arrugas", e_)
    for p in ob.data.polygons: p.use_smooth = True
    g_ = ob.modifiers.new("g", "SOLIDIFY"); g_.thickness = grosor; g_.offset = 1
    sb = ob.modifiers.new("s", "SUBSURF"); sb.levels = sb.render_levels = 1
    return ob


# ------------------------------------------------------------------ cama
def _dif(a, b): return sum(abs(float(x) - float(y)) for x, y in zip(a[:3], b[:3])) / 3


CASA_CABECERO = True
ALTO_DE_DOS = 0.18                                                            # lo que levanta la cabecera (medido) para que sean dos almohadas apiladas: una sola no pasa de 0,12-0,15


def cama_pro(o, ex, ey, z0, z1):
    """la cama, y encima sus almohadas y cojines asentados por su peso"""
    P, AS = _cama_pro(o, ex, ey, z0, z1); fr = o.get("frente", "x0" if ex >= ey else "y0")
    if E["render"].get("almohadas_blandas", True):
        B = [p for p in P if "_almohada" in p.name or "_cojin" in p.name]
        try: asentar(B, AS["topes"])
        except Exception as e_: print("almohadas sin asentar", type(e_).__name__, e_)
    return enmarcar(P, fr)


def _cama_pro(o, ex, ey, z0, z1):
    """frente = los pies; la cabecera va a +y (marco propio). Colchón, base, cabecero, almohadas y colcha con su dibujo real"""
    nm = f"obj{o['id']}"; fr = o.get("frente", "x0" if ex >= ey else "y0"); W, L = medidas_frente(fr, ex, ey); d = o.get("cama", {})
    if d.get("clase") == "trineo" and L > 0.95: L -= 0.12                     # (29 dic) lo que sobresalen las volutas también está dentro de su caja
    zc = max(0.32, min(0.72, d.get("alto_colchon", min(0.55, z1))))
    col = d.get("color_colcha", o["color"]); cb = d.get("color_base", (150, 120, 92)); ca = d.get("color_almohada", (232, 230, 225))
    hc = max(zc + 0.15, min(1.35, d.get("alto_cabecero", zc + 0.42))) if d.get("con_cabecero", True) else 0; reales = d.get("almohadas")   # (24 dic) las almohadas que se ven en las fotos: puede no haber ninguna
    CAB, ec = [], 0.06 if hc else 0.0
    if d.get("cabecero") and CASA_CABECERO and d.get("clase") != "trineo":                                   # (25 dic) el que se ve en las fotos
        CAB, ec = cabecero_visto(nm, W, L, zc, d); hc = 0
    de_tela = d.get("clase") in ("divan", "tapizada") and not es_madera(cb)     # (25 dic) la base de un canapé va forrada: la gris salía de laca
    BAS = acabado(nm + "_base", cb) if not de_tela and (es_madera(cb) or max(cb[:3]) - min(cb[:3]) < 25) else mat(nm + "_tapizado", cb, rough=0.92, sheen=0.4, pbr="tela_cojin", pbr_tile=0.25, pbr_normal=0.7); SAB = mat(nm + "_sabana", (236, 235, 231), rough=0.9, sheen=0.3, pbr="lino", pbr_tile=0.25, pbr_normal=0.25)
    ALM = mat(nm + "_almohada", ca, rough=0.92, sheen=0.35, pbr="lino", pbr_tile=0.22, pbr_normal=0.3)
    foto = o.get("texturas", {}).get("colcha")
    COL = mat(nm + "_colcha", col, img=foto, uv=True, rough=0.92, sheen=0.4, pbr="lino", pbr_tile=0.2, pbr_normal=0.35, ext="MIRROR") if foto else \
        mat(nm + "_colcha", col, rough=0.92, sheen=0.4, pbr="lino", pbr_tile=0.2, pbr_normal=0.35)
    yf, yc = -L, L - ec; gc = min(0.24, zc * 0.5)
    ARM = cama_armazon(o, W, L, zc, d, nm) if d.get("clase") in ("metal", "madera", "barrotes", "trineo") and not CAB else None      # (24 dic) de forja o de madera: con su armazón (modelos_camas.py)
    if ARM: hc = 0; d = {k: v for k, v in d.items() if k not in ("piecero", "costado_n", "costado_p")}
    P = ARM or CAB + [caja(nm + "_somier", -W + 0.01, W - 0.01, yf + 0.01, yc, 0.10, zc - gc, BAS, bev=0.012)]
    for sx in (-1, 1) if not ARM else ():
        for y in (yf + 0.10, yc - 0.12): P.append(caja(nm + "_pata", sx * (W - 0.10) - 0.025, sx * (W - 0.10) + 0.025, y - 0.025, y + 0.025, 0, 0.10, BAS, bev=0.004))
    col_ = blando_pro(nm + "_colchon", -W + 0.015, W - 0.015, yf + 0.015, yc - 0.005, zc - gc, zc, SAB, 0.05, 0.004); P.append(col_)
    BR = mat(nm + "_brazos", d.get("color_brazos", cb), rough=0.92, sheen=0.4, pbr="tela_cojin", pbr_tile=0.25, pbr_normal=0.7)   # laterales altos (sofá cama, cama con piecero)
    if hc and "costado_n" in d and "costado_p" in d and d["costado_n"]["hasta"] < 0.75: P.append(blando_pro(nm + "_cabecero", -W - 0.02, W + 0.02, yc - 0.05, L + 0.02, 0.06, hc, BR, 0.05, 0.003))      # sofá cama: el respaldo, tapizado como los brazos
    elif hc: CB = BAS if not d.get("color_cabecero") or _dif(d["color_cabecero"], cb) < 40 else acabado(nm + "_cabec", d["color_cabecero"]) if es_madera(d["color_cabecero"]) or max(d["color_cabecero"]) - min(d["color_cabecero"]) < 25 else mat(nm + "_cabec", d["color_cabecero"], rough=0.92, sheen=0.4, pbr="tela_cojin", pbr_tile=0.25, pbr_normal=0.7); P.append(caja(nm + "_cabecero", -W - 0.02, W + 0.02, yc, L, 0.05, hc, CB, bev=0.018))
    if d.get("piecero"): P.append(blando_pro(nm + "_piecero", -W, W, -L - 0.02, -L + 0.12, 0.06, d["piecero"], BR, 0.045, 0.003))
    if d.get("piecero_visto") and not ARM: P += piecero_visto(nm, W, L, zc, d)      # (26 dic) el de los pies, como se ve en las fotos
    for k_, sg in (("costado_n", -1), ("costado_p", 1)):
        if not d.get(k_): continue
        q = d[k_]; sg = -sg; n_ = 24; vs = []; fs = []; ya, yb = yc, yc - 2 * L * min(0.97, q["hasta"])
        for i in range(n_ + 1):                                              # perfil curvo: alto en la cabecera y cae hacia los pies
            t_ = i / n_; h_ = q["fin"] + (q["alto"] - q["fin"]) * (0.5 + 0.5 * math.cos(math.pi * t_)) - (0.10 * max(0, (t_ - 0.88) / 0.12) ** 2); y = ya + (yb - ya) * t_
            f_ = 0.0 if q["hasta"] > 0.75 else 0.115; vs += [(sg * (W + 0.02 + f_), y, 0.06), (sg * (W + 0.02 + f_), y, h_), (sg * (W - 0.09 + f_), y, h_), (sg * (W - 0.09 + f_), y, 0.06)]   # si es corto, por fuera de la colcha que cuelga
        for i in range(n_): e_ = 4 * i; fs += [(e_ + r, e_ + 4 + r, e_ + 4 + (r + 1) % 4, e_ + (r + 1) % 4) for r in range(4)]
        fs += [(0, 1, 2, 3), tuple(4 * n_ + r for r in (3, 2, 1, 0))]; ob = malla(nm + "_" + k_, vs, fs, [BR], suave=True); bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()
        bv = ob.modifiers.new("b", "BEVEL"); bv.width = 0.035; bv.segments = 4; bv.limit_method = "ANGLE"; P.append(ob)
    choque = [(-W + 0.01, W - 0.01, yf + 0.01, yc, 0.10, zc)]
    if d.get("bulto") and not reales and not d.get("relieve"):                                         # (25 dic) las almohadas, debajo de la colcha: la tela cae por encima
        q = d["bulto"]; y1_ = yc - 0.03; y0_ = max(yf + 0.6, y1_ - q["hasta"] + 0.06); T_ = [(-W + 0.05, 0.015), (-0.015, W - 0.05)] if 2 * W > 1.25 else [(-W + 0.05, W - 0.05)]; choque += [(a_, b_, y0_, y1_, zc - 0.05, zc + q["alto"] - 0.03, 0.10) for a_, b_ in T_]
    # la colcha cubre desde los pies hasta las almohadas y cuelga por los lados
    lado = min(0.30, zc - 0.06); r_ = d.get("uv", [0, 1, 0, 1]); uv = (lambda x, y: (((x + W) / (2 * W) - r_[0]) / (r_[1] - r_[0]), ((y + L) / (2 * L) - r_[2]) / (r_[3] - r_[2]))); cm = d.get("colcha_m")
    if cm: uv = lambda x, y: ((x + W - cm[0]) / cm[2], (y + L - cm[1]) / cm[3])                                          # el trozo limpio, en su sitio y a su tamaño; lo demás, en espejo
    ytop = yc - 0.46 if reales is None else yc - 0.02 if not reales else yc - min(0.62, max(0.42, max((q["u"] + 1) * L for q in reales) + 0.16))   # sin almohadas, la colcha llega arriba
    if d.get("foto_entera"): ytop = yc - 0.015                                # (31 dic) con la foto de la cama entera, la ropa llega hasta el cabecero y las almohadas van encima
    larga = lambda k: (d.get(k) or {}).get("hasta", 0) > 0.75; q0, q1 = (-W + 0.10 if larga("costado_p") else -W - lado), (W - 0.10 if larga("costado_n") else W + lado)   # con lateral, la colcha se mete por dentro
    P.append(colcha(nm + "_colcha", q0, q1, yf + 0.012 if ARM and d.get("con_piecero") or d.get("piecero_visto") else yf - lado, ytop, zc + 0.02, choque, COL, uv=uv, semilla=o["id"], fijo=tuple(e for e, k in ((q0, "costado_p"), (q1, "costado_n")) if larga(k)) if larga("costado_p") != larga("costado_n") else (), arrugada=min(0.12, float(d.get("arrugada") or 0.0)) if d.get("foto_entera") else float(d.get("arrugada") or 0.0), relieve=(d["relieve"], W, L) if d.get("relieve") else None, foto=np.load(os.path.join(TEX, d["pliegues"]))["g"].astype(float) if d.get("pliegues") and foto and os.path.exists(os.path.join(TEX, d["pliegues"])) else None))
    for j, q in enumerate(d.get("cojines_encima") or []):                     # (30 dic) un cojín tumbado encima de la colcha, sobre el bulto o donde ya baja
        an = min(0.55, max(0.32, q["w"])); y = float(np.clip(-q["u"] * L, -L + 0.4, yc - 0.2)); h_ = d["bulto"]["alto"] * min(1.0, max(0.0, (y - (yc - d["bulto"]["hasta"]) + 0.10) / 0.20)) if d.get("bulto") else 0.0
        a = almohada(f"{nm}_cojin{j}", an, an * 0.72, 0.11, mat(f"{nm}_cojin_{j}", q["color"], rough=0.92, sheen=0.35, pbr="lino", pbr_tile=0.22, pbr_normal=0.3), semilla=o["id"] * 7 + 90 + j); a.location = (max(-W + an / 2, min(W - an / 2, q["v"])), y, zc + 0.075 + h_); a.rotation_euler = (math.radians(4), math.radians(-3), math.radians(12 - 24 * (j % 2))); P.append(a)
    if reales is not None:                                                    # las que hay, donde están; las de delante, de pie y apoyadas en las de atrás
        for j, q in enumerate(reales):
            an = min(0.75, max(0.38, q["w"])); im_ = q.get("img") if q.get("img") and os.path.exists(os.path.join(TEX, q["img"])) else None; M_ = mat(f"{nm}_almohada_{j}", q["color"], img=im_, uv=bool(im_), rough=0.92, sheen=0.35, pbr="lino", pbr_tile=0.22, pbr_normal=0.3, **(dict(ext="MIRROR") if im_ else {})); de = max(0.0, (q["u"] + 1) * L - 0.36); pie = an < 0.56 and (de > 0 or sum(abs(z["v"] - q["v"]) < 0.3 and z["u"] < q["u"] - 0.05 for z in reales))
            a = almohada(f"{nm}_almohada{j}", an, 0.44 if an > 0.56 else an * 0.95, 0.17 if an > 0.56 else 0.14, M_, semilla=o["id"] * 7 + j)
            if im_:                                                           # (26 dic) la foto es del trozo de en medio: a su tamaño, y lo demás en espejo
                for l_ in a.data.uv_layers[0].data: l_.uv = ((l_.uv[0] - 0.22) / 0.56, (l_.uv[1] - 0.22) / 0.56)
            x = max(-W + an / 2 - 0.05, min(W - an / 2 + 0.05, q["v"]))
            a.location = (x, yc - 0.25 - min(0.35, de) - (0.12 if pie else 0), zc + (0.105 if not pie else 0.03 + an * 0.42)); a.rotation_euler = (math.radians(13 if not pie else 62), math.radians(1.5 - 3 * (j % 2)), math.radians(3 - 5 * (j % 2))); P.append(a)
            if not pie and an > 0.56 and (d.get("bulto") or {}).get("alto", 0) >= ALTO_DE_DOS:      # (25 dic) la cabecera sube 23 cm sobre el colchón: son dos, una encima de otra
                for v in a.data.vertices: v.co.z *= 0.88
                b_ = almohada(f"{nm}_almohada{j}_debajo", min(0.75, an + 0.02), 0.45, 0.13, M_, semilla=o["id"] * 7 + j + 50); b_.location = (x + 0.015 * (1 - 2 * (j % 2)), a.location.y - 0.03, zc + 0.082); b_.rotation_euler = (math.radians(3), 0.0, math.radians(-2 + 4 * (j % 2))); P.append(b_); a.location.z = zc + 0.082 + 0.055 + 0.062; a.rotation_euler.x = math.radians(9)
        return P, dict(topes=[(-W + 0.015, W - 0.015, yf + 0.015, yc, 0.10, zc), (-W, W, yf, ytop - 0.02, 0.10, zc + 0.045), (-W - 0.02, W + 0.02, yc, yc + 0.10, 0.05, max(zc + 0.10, hc or (d.get("cabecero") or {}).get("alto") or d.get("alto_cabecero") or 0.0))])
    # embozo: la vuelta de la sábana sobre la colcha
    k = 2 if 2 * W > 1.3 else 1; an = min(0.72, (2 * W - 0.10) / k - 0.04)
    for j in range(k):
        x = 0.0 if k == 1 else (-1 + 2 * j) * (an / 2 + 0.03)
        a = almohada(f"{nm}_almohada{j}", an, 0.44, 0.17, ALM, semilla=o["id"] * 7 + j)
        a.location = (x, yc - 0.25, zc + 0.105); a.rotation_euler = (math.radians(13), math.radians(1.5 - 3 * j), math.radians(3 - 5 * j)); P.append(a)
    return P, dict(topes=[(-W + 0.015, W - 0.015, yf + 0.015, yc, 0.10, zc), (-W, W, yf, ytop - 0.02, 0.10, zc + 0.045), (-W - 0.02, W + 0.02, yc, yc + 0.10, 0.05, max(zc + 0.10, hc or (d.get("cabecero") or {}).get("alto") or d.get("alto_cabecero") or 0.0))])


# ------------------------------------------------------------------ armarios, cómodas, aparadores, muebles de cocina y estanterías
def paneles_por_defecto(W, H, colgado=False):
    """si la foto no enseña las juntas: puertas de unos 45 cm (y un cajón arriba si es un mueble bajo ancho)"""
    n = max(1, round(2 * W / 0.48)); P = []
    for i in range(n):
        P.append(dict(u0=i / n, u1=(i + 1) / n, v0=0.0, v1=1.0, tipo="puerta"))
    return P


def tirador(nm, x, y, z, largo, horizontal, m):
    """barra redonda con dos apoyos"""
    r = 0.0065; s = 0.03; h = largo / 2
    a, b = ((x - h, y - s, z), (x + h, y - s, z)) if horizontal else ((x, y - s, z - h), (x, y - s, z + h))
    P = [cil(nm + "_tirador", a, b, r, m, seg=12)]
    for q in (-0.78, 0.78):
        p = (x + q * h, y - s, z) if horizontal else (x, y - s, z + q * h); P.append(cil(nm + "_tirador", p, (p[0], y, p[2]), r * 0.8, m, seg=10))
    return P


def tirador_arco(nm, x, y, z, largo, horizontal, m, s=0.030, an=0.013, gr=0.0045):
    """pletina curvada: nace en el frente, sale en arco y vuelve (el tirador de cocina más corriente)"""
    n = 22; V, C_ = [], []; h = largo / 2
    for i in range(n + 1):
        a = math.pi * i / n; u, v = -h * math.cos(a), s * math.sin(a) ** 0.75; du, dv = h * math.sin(a) + 1e-6, s * 0.75 * math.cos(a) * max(1e-3, math.sin(a)) ** -0.25; L_ = math.hypot(du, dv); nu, nv = -dv / L_, du / L_; w = an * (0.72 + 0.28 * math.sin(a))
        for k, q in ((-1, 0), (1, 0), (1, 1), (-1, 1)): a_, b_, c_ = u + nu * gr * q, v + nv * gr * q, k * w / 2; V.append((x + a_, y - b_, z + c_) if horizontal else (x + c_, y - b_, z + a_))
    for i in range(n):
        for k in range(4): a, b = i * 4 + k, i * 4 + (k + 1) % 4; C_.append((a, b, b + 4, a + 4))
    C_ += [(3, 2, 1, 0), (n * 4, n * 4 + 1, n * 4 + 2, n * 4 + 3)]; ob = malla(nm + "_tirador", V, C_, [m], suave=True); bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()
    b_ = ob.modifiers.new("b", "BEVEL"); b_.width = 0.0012; b_.segments = 2; b_.limit_method = "ANGLE"; return [ob]


def metal_del_tirador(nm, o):
    """(25 dic) los tiradores, de lo que son en la foto (frentes.tono_del_tirador)"""
    k = o.get("tirador_de")
    if k == "listones": return acabado(nm + "_pomos", (o.get("dos_tonos") or {}).get("color") or (190, 140, 90))
    if k == "negro": return mat("tirador_negro", (24, 24, 25), rough=0.42, coat=0.25)
    if k == "laton": return mat("tirador_laton", (196, 152, 78), metal=1.0, rough=0.24)
    if k == "bronce": return mat("tirador_bronce", (88, 66, 44), metal=1.0, rough=0.38)
    if k == "blanco": return mat("tirador_blanco", (238, 236, 230), rough=0.14, coat=0.5)
    if k == "igual": c = o.get("color_frente") or o.get("color_lados") or o["color"]; return acabado(nm + "_tirador", c)
    return mat("tirador_metal", (186, 184, 180), metal=1.0, rough=0.28)


def marco_con_huecos(nm, x0, x1, z0, z1, y0, y1, R, m, mh=None):
    """(25 dic) una tabla con los huecos de las hojas: los cajones van metidos dentro del marco, y por la rendija se ve lo oscuro de detrás"""
    X = sorted({x0, x1, *(min(x1, max(x0, v)) for r in R for v in r[:2])}); Z = sorted({z0, z1, *(min(z1, max(z0, v)) for r in R for v in r[2:])}); P = []
    for a, b in zip(Z, Z[1:]):
        if b - a < 5e-4: continue
        ini = None
        for i in range(len(X)):
            lleno = i < len(X) - 1 and not any(r[0] < (X[i] + X[i + 1]) / 2 < r[1] and r[2] < (a + b) / 2 < r[3] for r in R)
            if lleno and ini is None: ini = X[i]
            if not lleno and ini is not None:
                if X[i] - ini > 5e-4: P.append(caja(nm, ini, X[i], y0, y1, a, b, mh if mh and X[i] - ini > b - a else m))
                ini = None
    return P


def frentes_pro(o, ex, ey, z0, z1):
    nm = f"obj{o['id']}"; fr = o.get("frente", "y0"); W, F = medidas_frente(fr, ex, ey); H_ = z1 - z0
    foto = o.get("texturas", {}).get(fr); base = o.get("color_frente") or o.get("color_lados") or o["color"]
    cl = o.get("color_lados") or base; mad = o.get("madera"); ab = any(p["tipo"] == "hueco" for p in o.get("paneles") or []); CUE = acabado(nm + "_cuerpo", cl, madera=es_madera(cl) if o.get("casco") or o.get("dos_tonos") else None if mad is None else (mad or (ab and max(cl) - min(cl) > 0.12 * max(cl)))); ct = o.get("color_tapa"); TAP = acabado(nm + "_tapa", *((ct, 0.38) if ct and (es_madera(ct) or not (es_madera(base) if mad is None else mad)) else (cl, 0.38, CUE.name.endswith("_mad"))))   # tapa gris en un mueble de madera: era lo que había encima
    MET = metal_del_tirador(nm, o); OSC = mat("junta", (28, 26, 24), rough=0.9)
    tirador = tirador_arco if o.get("tirador") == "arco" else globals()["tirador"]
    mv = o.get("marco_visto") if not (o.get("bajo_encimera") or o.get("isla")) and o.get("paneles") and not any(p["tipo"] == "hueco" for p in o["paneles"]) else None; WT, VU = W, 0.0
    if mv: VU = mv.get("vuelo", 0.0); W = W - VU                              # (25 dic) la tapa vuela un poco por los lados y por delante
    P = []; z0c, cajas = cajas_patas(W, F, z0, z1, o.get("patas"))
    colgado = z0 > 0.4; et = 0.022; g_ = 0.018                              # grueso de la tapa y de los frentes
    if cajas:
        mp = mat(nm + "_patas", alb(o.get("color_patas", (60, 55, 50))), rough=0.4); P += [caja(nm + "_pata", *c_, mp, bev=0.003) for c_ in cajas]
        zb = z0c
    elif colgado: zb = z0
    elif o.get("base") and not o.get("bajo_encimera") and not o.get("isla"):  # (25 dic) como se apoya de verdad
        PB_, zb = base_vista(nm, W, F, z0, o["base"], CUE); P += PB_
    else:                                                                  # zócalo metido 4 cm
        zb = z0 + min(0.07, H_ * 0.1); P.append(caja(nm + "_zocalo", -W + 0.01, W - 0.01, -F + 0.045, F, z0, zb, CUE))
    if o.get("isla"): et = 0.038
    if o.get("sin_tapa"): et = 0.0                                          # (25 dic) debajo de un lavabo de una pieza: el cuerpo llega hasta la loza
    zt = z1 - et; yb = F; yd = -F + g_                                      # yd: cara delantera del cuerpo
    if o.get("isla"):                                                       # (24 dic) isla o barra: el mismo tablero que la encimera, con su vuelo
        e_ = o["isla"]; c_ = e_["color"]
        if e_.get("negra"): MI = piedra_negra(c_)
        elif e_.get("material"): BIB["encimera_cat"] = e_["material"]; MI = mat("encimera_cat", alb(c_), rough=0.3, coat=0.25, pbr="encimera_cat", pbr_color=True, pbr_tile=e_["material"]["m"], pbr_normal=0.15)
        else: MI = acabado(nm + "_tablero", c_, rough=0.3) if es_madera(c_) and e_.get("que") in (None, "madera") else mat("encimera_isla", alb(c_), rough=0.22, coat=0.35, bump=0.03)
        P.append(caja(nm + "_tablero_isla", -W - 0.018, W + 0.018, -F - 0.022, F + 0.018, zt, z1, MI, bev=0.004))
    elif not o.get("bajo_encimera") and not o.get("sin_tapa"): P.append(caja(nm + "_tapa", -WT, WT, -F - (0.0 if colgado else max(0.006, 0.8 * VU)), yb, zt, z1, TAP, bev=0.0025))
    e = 0.018
    for sx in (-1, 1): P.append(caja(nm + "_lateral", *sorted((sx * W, sx * (W - e))), yd, yb, zb, zt, CUE, bev=0.0015))
    P += [caja(nm + "_fondo", -W + e, W - e, yb - 0.012, yb, zb, zt, CUE), caja(nm + "_base", -W + e, W - e, yd, yb - 0.012, zb, zb + e, CUE)]
    pans = o.get("paneles") or paneles_por_defecto(W, zt - zb, colgado)
    if mv:                                                                 # (25 dic) el marco a ras de los cajones, con los montantes de una pieza hasta el suelo
        cs = [p["color"] for p in pans if p.get("color")]; MK = acabado(nm + "_marco", cs[0] if cs else base, madera=bool(pans[0].get("madera"))); P += marco_con_huecos(nm + "_marcofrente", -W, W, zb, zt, -F, yd, [(-W + 2 * W * p["u0"], -W + 2 * W * p["u1"], zb + (zt - zb) * p["v0"], zb + (zt - zb) * p["v1"]) for p in pans], MK, acabado(nm + "_marco_tab", cs[0] if cs else base, madera=True) if pans[0].get("madera") else None); pa_ = (o.get("base") or {}).get("tipo") == "patas" and not cajas
        for sx, g in ((-1, mv["izq"]), (1, mv["der"])): P.append(caja(nm + "_montante", *sorted((sx * (W + 0.0004), sx * (W - g))), -F - 0.0005, -F + (min(0.085, g) + 0.0005 if pa_ else 0.012), z0 if pa_ else zb, zt, MK, bev=0.0018))
    elif o.get("con_marco"):                                                # bastidor entre las hojas
        cs = [p["color"] for p in pans if p.get("color") and p["tipo"] != "hueco"]; MK = acabado(nm + "_marco", o["dos_tonos"]["color"]) if o.get("dos_tonos") else acabado(nm + "_marco", cs[0] if cs else base, madera=bool(next((p for p in pans if p["tipo"] != "hueco"), pans[0]).get("madera"))) if pans else CUE; HU_ = [(-W + 2 * W * p["u0"], -W + 2 * W * p["u1"], zb + (zt - zb) * p["v0"], zb + (zt - zb) * p["v1"]) for p in pans if p["tipo"] == "hueco"]
        if not HU_: P.append(caja(nm + "_marcofrente", -W, W, -F + 0.004, yd, zb, zt, MK, bev=0.002))
        elif cs: P += marco_con_huecos(nm + "_marcofrente", -W, W, zb, zt, -F + 0.004, yd, HU_, MK)      # (26 dic) con un estante abierto no se ponía, y entre hoja y hoja se veía el interior negro
    j = 0.0015                                                             # media junta: 3 mm entre frentes
    gola = 0.022 if o.get("sin_tirador") and not colgado and (o.get("bajo_encimera") or o.get("isla")) else 0.0      # (24 dic) sin tiradores: el hueco para los dedos entre las puertas y la encimera
    if gola: P.append(caja(nm + "_gola", -W + 0.002, W - 0.002, yd - 0.001, yd + 0.012, zt - gola - 0.004, zt, mat("gola", (96, 96, 98), metal=1.0, rough=0.45), bev=0.001))
    for k, p in enumerate(pans):
        x0, x1 = -W + 2 * W * p["u0"], -W + 2 * W * p["u1"]; a0, a1 = zb + (zt - gola - zb) * p["v0"], zb + (zt - gola - zb) * p["v1"]
        if x1 - x0 < 0.03 or a1 - a0 < 0.03: continue
        c = p.get("color") or base
        if p["tipo"] == "hueco":                                            # estante abierto: tablas y dentro lo que se ve en la foto
            prof = min(2 * F - 0.03, 0.34)
            for zz in ((a0 + 0.0006, a0 + e + 0.0012), (a1 - e / 2, a1 - 0.0006)): P.append(caja(nm + "_balda", x0 + 0.001, x1 - 0.001, -F + 0.004, yb - 0.0125, *zz, CUE))
            for xx, borde in (((x0, x0 + e / 2), p["u0"] < 0.01), ((x1 - e / 2, x1), p["u1"] > 0.99)):
                xx = ((x0 - 0.0004, x0 + e + 0.0008) if xx[0] == x0 else (x1 - e - 0.0008, x1 + 0.0004)) if borde else xx
                P.append(caja(nm + "_montante", *xx, -F + 0.002, yb - 0.012, a0 - 0.0002, a1 + 0.0002, CUE))
            if foto:
                m_ = mat(f"{nm}_dentro", c, img=foto, uv=True, rough=0.7); yi = -F + min(0.07, prof * 0.3)
                P.append(malla(nm + "_dentro", [(x0 + e / 2, yi, a0 + e), (x1 - e / 2, yi, a0 + e), (x1 - e / 2, yi, a1 - e), (x0 + e / 2, yi, a1 - e)], [(0, 1, 2, 3)], [m_],
                               uvs=[(p["u0"], (a0 + e - z0) / H_), (p["u1"], (a0 + e - z0) / H_), (p["u1"], (a1 - e - z0) / H_), (p["u0"], (a1 - e - z0) / H_)]))
            continue
        sy_ = yd if mv else -F + 0.0035 if o.get("con_marco") else yd; P.append(caja(nm + "_sombra", x0, x1, sy_ - 0.001, sy_ + 0.001, a0, a1, OSC))   # la junta se ve oscura
        nf_ = f"{nm}_f{int(c[0]) // 12}_{int(c[1]) // 12}_{int(c[2]) // 12}"; tum_ = p["tipo"] == "cajon" and not p.get("veta_de_pie"); FM = mat(nf_ + "_brillo", alb(c), rough=0.07, coat=0.25) if o.get("acabado") == "brillo" and not p.get("madera") else acabado(nf_ + ("_tab" if tum_ and p.get("madera") else ""), c, madera=p.get("madera"))      # (24 dic) lacado de brillo: refleja la habitación. (25 dic) En los cajones de madera la veta va tumbada; en las puertas, de pie
        FH = acabado(nf_ + "_tab", c, madera=True) if p.get("madera") else FM
        if p["tipo"] == "espejo" and p.get("perfil"): P += hoja_corredera(f"{nm}_hoja{k}", x0, x1, a0, a1, -F, k, p["perfil"]); continue      # (25 dic) con su perfil, una delante de otra
        if p["tipo"] == "cristal": FM = mat(nm + "_cristal", (40, 44, 46), rough=0.05, coat=1.0)
        if p["tipo"] == "espejo": FM = mat("espejo", (235, 238, 238), metal=1.0, rough=0.02)
        fc = -F - (0.0018 if mv else 0.006 if o.get("con_marco") else 0.0)
        if p.get("lamas") and min(x1 - x0, a1 - a0) > 0.14:                     # (31 dic) bastidor y lamas inclinadas (puertas_lamas.py)
            q_ = p["lamas"]; X0, X1, Z0, Z1 = x0 + j, x1 - j, a0 + j, a1 - j; xa, xb = X0 + max(0.02, q_["u"][0] * (X1 - X0)), X1 - max(0.02, (1 - q_["u"][1]) * (X1 - X0)); TR = [(max(Z0 + 0.02, Z0 + a_ * (Z1 - Z0)), min(Z1 - 0.02, Z0 + b_ * (Z1 - Z0))) for a_, b_ in q_["v"]]; zz = Z0
            P += [caja(f"{nm}_liston{k}", X0, xa, fc, yd - 0.001, Z0, Z1, FM, bev=0.002), caja(f"{nm}_liston{k}", xb, X1, fc, yd - 0.001, Z0, Z1, FM, bev=0.002)]
            for a_, b_ in TR + [(Z1, Z1)]: P.append(caja(f"{nm}_liston{k}", xa, xb, fc, yd - 0.001, zz, a_, FH, bev=0.002)); zz = b_
            yv = min(yd, sy_) - 0.0025; VL, CL = [], []
            for a_, b_ in TR:
                m_ = max(1, round((b_ - a_) / q_["paso"])); st = (b_ - a_) / m_; P.append(malla(f"{nm}_traslamas{k}", [(xa, yv, a_), (xb, yv, a_), (xb, yv, b_), (xa, yv, b_)], [(0, 1, 2, 3)], [OSC]))
                for i_ in range(m_):
                    zl = a_ + st * i_; n_ = len(VL); T_ = ((fc + 0.002, zl + 0.06 * st), (fc + 0.002, zl + 0.26 * st), (yv - 0.0005, zl + 0.74 * st), (yv - 0.0005, zl + 0.54 * st)); VL += [(xa - 0.002, y_, min(z_, b_)) for y_, z_ in T_] + [(xb + 0.002, y_, min(z_, b_)) for y_, z_ in T_]      # de fuera y abajo a dentro y arriba
                    CL += [(n_, n_ + 4, n_ + 5, n_ + 1), (n_ + 1, n_ + 5, n_ + 6, n_ + 2), (n_ + 3, n_ + 2, n_ + 6, n_ + 7), (n_, n_ + 3, n_ + 7, n_ + 4)]
            P.append(malla(f"{nm}_lamas{k}", VL, CL, [FH]))
        elif p.get("cristal") and (foto or p.get("espejo_dentro")) and p["tipo"] in ("puerta", "cajon"):    # (24 dic) vitrina: marco y, detrás del cristal, lo que se ve en la foto
            l_, r_, b_, t_ = p["cristal"]; X0, X1, Z0, Z1 = x0 + j, x1 - j, a0 + j, a1 - j; xa, xb, za_, zb_ = X0 + l_ * (X1 - X0), X1 - r_ * (X1 - X0), Z0 + b_ * (Z1 - Z0), Z1 - t_ * (Z1 - Z0); mo = 0.009
            for h_, q in enumerate(((X0, X1, Z0, za_), (X0, X1, zb_, Z1), (X0, xa, za_, zb_), (xb, X1, za_, zb_))): P.append(caja(f"{nm}_liston{k}", q[0], q[1], fc, yd - 0.001, q[2], q[3], FH if h_ < 2 else FM, bev=0.002))
            for q in ((xa, xb, za_, za_ + mo), (xa, xb, zb_ - mo, zb_), (xa, xa + mo, za_ + mo, zb_ - mo), (xb - mo, xb, za_ + mo, zb_ - mo)): P.append(caja(f"{nm}_moldura{k}", q[0], q[1], fc + 0.003, fc + 0.011, q[2], q[3], FM, bev=0.003))
            uu = lambda x: (p["u0"] + (p["u1"] - p["u0"]) * (x - x0) / (x1 - x0)); vv = lambda z: (z - z0) / H_; yv = min(fc + 0.010, sy_ - 0.0022); P.append(malla(f"{nm}_vitrina{k}", [(xa, yv, za_), (xb, yv, za_), (xb, yv, zb_), (xa, yv, zb_)], [(0, 1, 2, 3)], [mat("espejo", (235, 238, 238), metal=1.0, rough=0.02) if p.get("espejo_dentro") else mat(f"{nm}_tras_cristal", c, img=foto, uv=True, rough=0.06, coat=1.0)], uvs=[(uu(xa), vv(za_)), (uu(xb), vv(za_)), (uu(xb), vv(zb_)), (uu(xa), vv(zb_))]))
        elif p.get("filete") and min(x1 - x0, a1 - a0) > 0.16:                  # (30 dic) hoja lisa con su filete oscuro en relieve (filetes.py)
            fi = p["filete"]; X0, X1, Z0, Z1 = x0 + j, x1 - j, a0 + j, a1 - j; s_ = min(X1 - X0, Z1 - Z0); g1 = fi["margen"] * s_; g2 = g1 + float(np.clip(fi["ancho"] * s_, 0.010, 0.026)); MF = mat(nm + "_filete", tuple(fi["color"]), rough=0.45, coat=0.15); P.append(caja(f"{nm}_frente{k}", X0, X1, fc, yd - 0.001, Z0, Z1, FM, bev=0.0015))
            for q in ((X0 + g1, X1 - g1, Z0 + g1, Z0 + g2), (X0 + g1, X1 - g1, Z1 - g2, Z1 - g1), (X0 + g1, X0 + g2, Z0 + g2, Z1 - g2), (X1 - g2, X1 - g1, Z0 + g2, Z1 - g2)): P.append(caja(f"{nm}_filete{k}", q[0], q[1], fc - 0.004, fc + 0.001, q[2], q[3], MF, bev=0.002))
        elif p.get("cuarteron") and min(x1 - x0, a1 - a0) > 0.16:               # bastidor de cuatro listones, moldura y tablero hundido
            mg = min(0.09, max(0.035, p["cuarteron"] * min(x1 - x0, a1 - a0))); X0, X1, Z0, Z1 = x0 + j, x1 - j, a0 + j, a1 - j
            for h_, q in enumerate(((X0 + mg, X1 - mg, Z0, Z0 + mg), (X0 + mg, X1 - mg, Z1 - mg, Z1), (X0, X0 + mg, Z0, Z1), (X1 - mg, X1, Z0, Z1))): P.append(caja(f"{nm}_liston{k}", q[0], q[1], fc, yd - 0.001, q[2], q[3], FH if h_ < 2 else FM, bev=0.002))
            P.append(caja(f"{nm}_tablero{k}", X0 + mg - 0.004, X1 - mg + 0.004, fc + 0.008, yd - 0.001, Z0 + mg - 0.004, Z1 - mg + 0.004, FM)); mo = 0.012
            for q in ((X0 + mg, X1 - mg, Z0 + mg, Z0 + mg + mo), (X0 + mg, X1 - mg, Z1 - mg - mo, Z1 - mg), (X0 + mg, X0 + mg + mo, Z0 + mg, Z1 - mg), (X1 - mg - mo, X1 - mg, Z0 + mg, Z1 - mg)): P.append(caja(f"{nm}_moldura{k}", q[0], q[1], fc + 0.002, fc + 0.010, q[2], q[3], FM, bev=0.004))
        elif p.get("listones") and o.get("dos_tonos"):                          # (29 dic) la hoja de un color y sus cuatro listones de otro
            i_, d_, b_, t_ = p["listones"]; X0, X1, Z0, Z1 = x0 + j, x1 - j, a0 + j, a1 - j; cd = o["dos_tonos"]["color"]; ML, MT = acabado(nm + "_liston", cd), acabado(nm + "_liston_tab", cd)
            for h_, q in enumerate(((X0 + i_, X1 - d_, Z0, Z0 + b_), (X0 + i_, X1 - d_, Z1 - t_, Z1), (X0, X0 + i_, Z0, Z1), (X1 - d_, X1, Z0, Z1))): P.append(caja(f"{nm}_liston{k}", q[0], q[1], fc, yd - 0.001, q[2], q[3], MT if h_ < 2 else ML, bev=0.0015))
            P.append(caja(f"{nm}_tablero{k}", X0 + i_ - 0.001, X1 - d_ + 0.001, fc + 0.003, yd - 0.001, Z0 + b_ - 0.001, Z1 - t_ + 0.001, FM))
        else: P.append(caja(f"{nm}_frente{k}", x0 + j, x1 - j, fc, yd - 0.001, a0 + j, a1 - j, FM, bev=0.0015))
        if p.get("tirador", True) and p["tipo"] in ("puerta", "cajon", "cristal"):
            an, al = x1 - x0, a1 - a0
            if p.get("tiradores"):                                            # donde están en la foto
                for tu, tv, hor, lg in p["tiradores"]:
                    if (lg < 0.075 and p.get("cuarteron")) or o.get("tirador") == "pomo":                     # pomo redondo
                        xp, zp = x0 + an * min(0.95, max(0.05, tu)), a0 + al * tv; P += [cil(nm + "_pomo", (xp, fc, zp), (xp, fc - 0.018, zp), 0.006, MET), cil(nm + "_pomo", (xp, fc - 0.016, zp), (xp, fc - 0.032, zp), 0.010, MET, r1=0.016)]; continue
                    lg = min(lg, (an if hor else al) - 0.05); P += tirador(nm, min(max(x0 + an * tu, x0 + 0.03 + lg / 2 * hor), x1 - 0.03 - lg / 2 * hor), -F, min(max(a0 + al * tv, a0 + 0.03 + lg / 2 * (not hor)), a1 - 0.03 - lg / 2 * (not hor)), lg, hor, MET)
                continue
            if o.get("tirador") == "pomo":                                    # (30 dic) sin verse dónde va, sigue siendo un pomo y no una barra
                iz = p.get("bisagra", "i" if k % 2 == 0 else "d") == "i"; xp = (x0 + x1) / 2 if p["tipo"] == "cajon" else (x1 - 0.035 if iz else x0 + 0.035)
                zp = (a0 + a1) / 2 if p["tipo"] == "cajon" else a0 + 0.07 if colgado else (a1 - 0.07 if a1 < 1.15 else min(a1 - 0.1, max(a0 + 0.1, 1.05)))
                P += [cil(nm + "_pomo", (xp, fc, zp), (xp, fc - 0.018, zp), 0.006, MET), cil(nm + "_pomo", (xp, fc - 0.016, zp), (xp, fc - 0.032, zp), 0.010, MET, r1=0.016)]; continue
            if p["tipo"] == "cajon": P += tirador(nm, (x0 + x1) / 2, -F, a1 - min(0.05, al * 0.35) if al > 0.16 else (a0 + a1) / 2, min(0.16, an * 0.5), True, MET)
            else:
                izq = p.get("bisagra", "i" if k % 2 == 0 else "d") == "i"; x = (x1 - 0.035) if izq else (x0 + 0.035)
                zc = a0 + 0.12 if colgado else (a1 - 0.12 if a1 < 1.15 else min(a1 - 0.1, max(a0 + 0.1, 1.05))); P += tirador(nm, x, -F, zc, min(0.16, al * 0.5), False, MET)
    return enmarcar(P, fr)


def arcon_pro(o, ex, ey, z0, z1):
    """(25 dic) arcón o baúl: caja de madera con su zócalo, sus pies y su tapa, que vuela un poco; la talla del frente, de la foto"""
    nm = f"obj{o['id']}"; fr = o.get("frente", "y0"); W, F = medidas_frente(fr, ex, ey); A = z1 - z0; c = o["color"]; M = acabado(nm + "_cuerpo", c, madera=c[0] >= c[1] >= c[2] or None); hp, ta = min(0.10, 0.2 * A), min(0.055, 0.12 * A); P = []; y = -F + 0.018; zb, zt = z0 + hp + 0.032, z1 - ta - 0.012
    for sx in (-1, 1):
        for a, b in ((-F + 0.004, -F + 0.075), (F - 0.075, F - 0.004)): P.append(caja(nm + "_pie", *sorted((sx * (W - 0.004), sx * (W - 0.085))), a, b, z0, z0 + hp, M, bev=0.012))
    P += [caja(nm + "_zocalo", -W + 0.004, W - 0.004, -F + 0.004, F, z0 + hp - 0.004, zb, M, bev=0.007), caja(nm + "_caja", -W + 0.018, W - 0.018, y, F - 0.004, zb - 0.002, z1 - ta, M, bev=0.003), caja(nm + "_junquillo", -W + 0.010, W - 0.010, -F + 0.010, F - 0.002, zt, z1 - ta, M, bev=0.005), caja(nm + "_tapa", -W, W, -F, F, z1 - ta, z1, M, bev=0.013)]
    f = (o.get("texturas") or {}).get(fr); q = (-W + 0.05, W - 0.05, zb + 0.02, zt - 0.012)
    if q[3] - q[2] > 0.08:
        if f: P.append(anillos(nm + "_marco", (q[0] - 0.014, q[1] + 0.014, q[2] - 0.012, q[3] + 0.010), [(0.0, y - 0.0005), (0.005, y - 0.007), (0.012, y - 0.0015)], M, fondo=False)); P.append(malla(nm + "_talla", [(q[0], y - 0.0015, q[2]), (q[1], y - 0.0015, q[2]), (q[1], y - 0.0015, q[3]), (q[0], y - 0.0015, q[3])], [(0, 1, 2, 3)], [mat(nm + "_talla", c, img=f, uv=True, rough=0.5, coat=0.15)], uvs=[((x + W) / (2 * W), (z - z0) / A) for x, z in ((q[0], q[2]), (q[1], q[2]), (q[1], q[3]), (q[0], q[3]))]))
        else:
            n = max(1, round((q[1] - q[0]) / 0.34)); an = (q[1] - q[0]) / n
            for k in range(n): P.append(anillos(nm + "_plafon", (q[0] + k * an + 0.012, q[0] + (k + 1) * an - 0.012, q[2], q[3]), [(0.0, y - 0.0005), (0.005, y - 0.006), (0.014, y + 0.0), (0.040, y + 0.0002), (0.056, y - 0.005)], M))
    return enmarcar(P, fr)


# ------------------------------------------------------------------ sillas (+y = respaldo, como en modelos_pro)
def _liston_curvo(n, xs, ly, z0, z1, comba, g, m, arco=0.0, n_=16):
    """un listón tumbado entre los dos largueros, algo combado hacia atrás; arco: cuánto sube por el centro el canto de arriba"""
    vs, fs = [], []
    for i in range(n_ + 1):
        u = -1 + 2 * i / n_; zt = z1 + arco * (1 - u * u); vs += [(u * xs, ly(z) + comba * (1 - u * u) + d, z) for z, d in ((z0, -g), (z0, g), (zt, g), (zt, -g))]
    for i in range(n_): a = 4 * i; fs += [(a + r, a + (r + 1) % 4, a + 4 + (r + 1) % 4, a + 4 + r) for r in range(4)]
    fs += [(3, 2, 1, 0), tuple(4 * n_ + r for r in range(4))]; ob = malla(n, vs, fs, [m], suave=False); bv = ob.modifiers.new("b", "BEVEL"); bv.width = 0.004; bv.segments = 2; return ob


def respaldo_acolchado(nm, w, ly, hs, alto, MA, AS):
    """el respaldo de una silla de madera tapizada, de una sola pieza: los dos largueros, un copete arriba, un travesaño abajo y el acolchado metido en medio, a ras de la madera por detrás y un poco abombado por delante"""
    x = w - 0.030; z0, z1 = hs + 0.20 * alto, hs + 0.84 * alto; co = 0.016; n_, m_ = 16, 12; P = [_liston_curvo(nm + "_copete", w - 0.018, ly, z1, hs + 0.985 * alto, co, 0.011, MA, arco=0.014), _liston_curvo(nm + "_trav", w - 0.020, ly, z0 - 0.045, z0, co, 0.009, MA)]
    vs, fs = [], []
    for lado in (-1, 1):                                                      # −1: la cara de delante, abombada; 1: la de atrás, casi plana
        for j in range(m_ + 1):
            for i in range(n_ + 1):
                u, v = -1 + 2 * i / n_, -1 + 2 * j / m_; z = z0 + (z1 - z0) * (v + 1) / 2; lleno = (1 - abs(u) ** 5) * (1 - abs(v) ** 5); vs.append((u * x, ly(z) + co * (1 - u * u) + lado * (0.006 + (0.017 if lado < 0 else 0.003) * lleno), z))
    k = (n_ + 1) * (m_ + 1)
    for j in range(m_):
        for i in range(n_): a = j * (n_ + 1) + i; fs += [(a, a + 1, a + n_ + 2, a + n_ + 1), (k + a, k + a + n_ + 1, k + a + n_ + 2, k + a + 1)]
    bo = [i for i in range(n_ + 1)] + [j * (n_ + 1) + n_ for j in range(1, m_ + 1)] + [m_ * (n_ + 1) + i for i in range(n_ - 1, -1, -1)] + [j * (n_ + 1) for j in range(m_ - 1, 0, -1)]; fs += [(bo[(i + 1) % len(bo)], bo[i], k + bo[i], k + bo[(i + 1) % len(bo)]) for i in range(len(bo))]
    P.append(malla(nm + "_resp", vs, fs, [AS], suave=True)); return P


def silla_madera(o, ex, ey, z0, z1):
    nm = f"obj{o['id']}"; c = o.get("color_patas") if o.get("tapizada") else None; MA = acabado(nm + "_m", c or o["color"], madera=False if o.get("lacada") else None)
    w, f = min(ex, 0.24), min(ey, 0.25); hs = z0 + 0.45; z1 = max(z1, hs + 0.32); P = []
    AS = tejido(o, nm, o["color"], rough=0.9, pbr_normal=0.7) if o.get("tapizada") else MA
    ca = None if o.get("tapizada") else o.get("color_asiento"); AT = MA if not ca else acabado(nm + "_tab", ca, madera=True) if o.get("asiento_que") == "madera" else tejido(dict(o, tela=None), nm + "_asiento", ca, rough=0.9, pbr_normal=0.7)      # (25 dic) el asiento de otra madera, o tapizado
    for sx in (-1, 1):
        P.append(cil(nm + "_pata", (sx * (w - 0.02), -f + 0.03, hs - 0.02), (sx * w, -f + 0.01, z0), 0.017, MA, r1=0.012))
        P.append(cil(nm + "_pata", (sx * (w - 0.02), f - 0.03, hs), (sx * (w - 0.005), f + 0.03, z0), 0.018, MA, r1=0.013))
        P.append(cil(nm + "_larguero", (sx * (w - 0.02), f - 0.03, hs - 0.01), (sx * (w - 0.025), f + 0.05, z1), 0.018, MA, r1=0.013))
        P.append(cil(nm + "_trav", (sx * (w - 0.012), -f + 0.03, z0 + 0.2), (sx * (w - 0.012), f - 0.01, z0 + 0.2), 0.009, MA))
        P.append(caja(nm + "_faldon", *sorted((sx * (w - 0.03), sx * (w - 0.012))), -f + 0.03, f - 0.03, hs - 0.07, hs - 0.02, MA, bev=0.003))
    for y in (-f + 0.02, f - 0.04): P.append(caja(nm + "_faldon", -w + 0.03, w - 0.03, y, y + 0.018, hs - 0.07, hs - 0.02, MA, bev=0.003))
    P.append(blando_pro(nm + "_asiento", -w, w, -f, f - 0.01, hs - 0.02, hs + 0.045, AS, 0.03, 0.003) if o.get("tapizada") else blando_pro(nm + "_asiento", -w + 0.004, w - 0.004, -f + 0.004, f - 0.03, hs - 0.02, hs + 0.028, AT, 0.02, 0.002) if ca and o.get("asiento_que") == "tela" else caja(nm + "_asiento", -w, w, -f, f - 0.01, hs - 0.02, hs + 0.006, AT, bev=0.009))
    alto = z1 - hs; ly = lambda z: f - 0.03 + 0.08 * (z - hs) / alto
    if o.get("tapizada"): P += respaldo_acolchado(nm, w, ly, hs, alto, MA, AS)      # (1 ene, Pol) el cojín atravesaba los largueros, que asomaban por detrás: parecían dos respaldos, uno encima de otro
    elif o.get("tablillas") == "pie": P += respaldo_de_pie(nm, w, ly, hs, alto, MA)
    else:
        for q in (0.42, 0.68, 0.94):                                         # tres travesaños algo curvados
            z = hs + alto * q - 0.02; vs = []; fs = []; n_ = 14; h = 0.055
            for i in range(n_ + 1):
                u = -1 + 2 * i / n_; x = u * (w - 0.02); y = ly(z) + 0.022 * (1 - u * u)
                vs += [(x, y - 0.007, z - h / 2), (x, y + 0.007, z - h / 2), (x, y + 0.007, z + h / 2), (x, y - 0.007, z + h / 2)]
            for i in range(n_):
                a = 4 * i; fs += [(a + r, a + (r + 1) % 4, a + 4 + (r + 1) % 4, a + 4 + r) for r in range(4)]
            fs += [(3, 2, 1, 0), tuple(4 * n_ + r for r in range(4))]; ob = malla(nm + "_trav", vs, fs, [MA], suave=False)
            bv = ob.modifiers.new("b", "BEVEL"); bv.width = 0.003; bv.segments = 2; P.append(ob)
    return P


def respaldo_de_malla(o, nm, w, hs, z1, NE, CR, BA):
    """(30 dic) el respaldo de malla tensada: un marco fino que se curva, la malla (se ve a través), su soporte y los brazos en arco"""
    al = z1 - hs; c = [v / 255 for v in o["color"][:3]]; MA = mat(nm + "_malla", o["color"], rough=0.8, alpha=0.80); P = []; z0r, z1r = hs + 0.09, z1; ny = lambda v: w * 0.92 + 0.02 + 0.10 * v ** 1.6 - 0.030 * math.sin(math.pi * min(1, v * 1.6)); wx = lambda v: w * (0.80 + 0.20 * math.sin(math.pi * (0.15 + 0.70 * v)))
    def cara(u, v): return Vector((u * wx(v), ny(v) + 0.045 * (1 - u * u) - 0.02, z0r + (z1r - z0r) * v))
    n, m = 14, 16; vs = [tuple(cara(-1 + 2 * i / n, j / m)) for j in range(m + 1) for i in range(n + 1)]; fs = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(m) for i in range(n)]; P.append(malla(nm + "_tejido", vs, fs, [MA], suave=True))
    bo = [cara(-1, j / m) for j in range(m + 1)] + [cara(-1 + 2 * i / n, 1) for i in range(1, n)] + [cara(1, 1 - j / m) for j in range(m + 1)] + [cara(1 - 2 * i / n, 0) for i in range(1, n)]
    P += [cil(nm + "_marco", tuple(a), tuple(b), 0.0105, NE, seg=12) for a, b in zip(bo, bo[1:] + bo[:1])]
    P += [cil(nm + "_soporte", (0, w * 0.4, hs - 0.06), (0, w + 0.06, hs + 0.02), 0.020, BA), cil(nm + "_soporte", (0, w + 0.06, hs + 0.02), (0, ny(0.35) + 0.045, z0r + 0.35 * (z1r - z0r)), 0.018, BA)]
    if not o.get("sin_brazos", True):
        for s in (-1, 1):
            x = s * (w + 0.040); A = [(x, w * 0.75 - 1.05 * w * k / 12, hs + 0.215 - 0.24 * math.sin(math.pi / 2 * k / 12) ** 3) for k in range(13)] + [(s * w * 0.55, -w * 0.18, hs - 0.055)]; P += [cil(nm + "_arco", a, b, 0.0115, CR, seg=14) for a, b in zip(A, A[1:])]
            P += [cil(nm + "_arco", (x, w * 0.75, hs + 0.215), (s * wx(0.3), ny(0.3), z0r + 0.3 * (z1r - z0r)), 0.0115, CR, seg=14), blando_pro(nm + "_codo", x - 0.036, x + 0.036, -w * 0.55, w * 0.62, hs + 0.222, hs + 0.250, NE, 0.012, 0.0)]
    return P


def silla_oficina(o, ex, ey, z0, z1):
    """giratoria de cinco ruedas; (24 dic) con brazos si los lleva, con reposacabezas si es alta, de piel o de tela, y la base negra o de aluminio según se vea"""
    nm = f"obj{o['id']}"; T_ = piel(nm + "_piel", o["color"], brillo=o.get("brillo", 0.4)) if o.get("material") == "piel" else mat(nm + "_tela", o["color"], rough=0.95, sheen=0.4, pbr="tela_cojin", pbr_color=True, pbr_tile=0.2, pbr_normal=0.7); cp = o.get("color_patas") or (30, 30, 32)
    NE = mat("plastico_negro", (26, 26, 28), rough=0.45); CR = mat("cromo", (220, 220, 222), metal=1.0, rough=0.15); BA = mat("aluminio_silla", (196, 197, 199), metal=1.0, rough=0.32) if sum(cp[:3]) > 330 and max(cp[:3]) - min(cp[:3]) < 40 else NE; hs = z0 + 0.47; z1 = min(z0 + 1.32, max(z1, hs + 0.38))
    if o.get("patas_que") == "blancas": NE = BA = mat("plastico_blanco", (233, 232, 229), rough=0.4)      # (25 dic) las de niño y las blancas: armazón, base y ruedas blancos
    w = min(max(ex, 0.23), 0.27); P = [cil(nm + "_piston", (0, 0, z0 + 0.09), (0, 0, hs - 0.05), 0.022, CR), cil(nm + "_funda", (0, 0, z0 + 0.08), (0, 0, z0 + 0.24), 0.032, NE)]
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.3; x, y = 0.30 * math.cos(a), 0.30 * math.sin(a)
        P.append(cil(nm + "_brazo", (0, 0, z0 + 0.12), (x, y, z0 + 0.075), 0.026, BA, r1=0.014))
        for s in (-1, 1):
            dx, dy = -math.sin(a) * 0.014 * s, math.cos(a) * 0.014 * s; P.append(cil(nm + "_rueda", (x + dx * 0.35, y + dy * 0.35, z0 + 0.028), (x + dx, y + dy, z0 + 0.028), 0.028, NE, seg=20))
    P.append(blando_pro(nm + "_asiento", -w, w, -w, w * 0.92, hs - 0.05, hs + 0.045, T_, 0.05, 0.004, 0.08)); P.append(caja(nm + "_bajo", -w * 0.6, w * 0.6, -w * 0.6, w * 0.6, hs - 0.075, hs - 0.045, NE, bev=0.01))
    if o.get("respaldo_red"): return P + respaldo_de_malla(o, nm, w, hs, z1, NE, CR if BA is not NE else NE, BA)
    alto = z1 - hs; cab = z1 - z0 > 1.16; hr = alto * (0.40 if not cab else 0.34); r = blando_pro(nm + "_resp", -w * 0.92, w * 0.92, -0.035, 0.035, -hr, hr, T_, 0.05, 0.004, 0.08); r.location = (0, w + 0.03, hs + 0.07 + hr); r.rotation_euler = (math.radians(-9), 0, 0); P.append(r)
    if cab: q = blando_pro(nm + "_cabeza", -w * 0.70, w * 0.70, -0.04, 0.04, -alto * 0.10, alto * 0.10, T_, 0.05, 0.004, 0.05); q.location = (0, w + 0.03 + 0.16 * alto, z1 - alto * 0.10); q.rotation_euler = (math.radians(-9), 0, 0); P += [q, cil(nm + "_soporte", (0, w + 0.05 + 0.08 * alto, hs + 0.07 + 1.5 * hr), (0, w + 0.05 + 0.15 * alto, z1 - alto * 0.12), 0.016, NE)]
    P += [cil(nm + "_soporte", (0, w * 0.5, hs - 0.06), (0, w + 0.05, hs - 0.02), 0.018, NE), cil(nm + "_soporte", (0, w + 0.05, hs - 0.03), (0, w + 0.075, hs + alto * 0.5), 0.018, NE)]
    if not o.get("sin_brazos", True):
        for s in (-1, 1):
            x = s * (w + 0.045); P += [blando_pro(nm + "_codo", x - 0.030, x + 0.030, -w * 0.62, w * 0.55, hs + 0.205, hs + 0.232, NE, 0.012, 0.0), cil(nm + "_poste", (x, -w * 0.30, hs + 0.21), (x, -w * 0.10, hs - 0.055), 0.013, BA), cil(nm + "_poste", (x, w * 0.35, hs + 0.21), (x, -w * 0.05, hs - 0.055), 0.013, BA), cil(nm + "_poste", (x, -w * 0.08, hs - 0.055), (s * w * 0.5, -w * 0.08, hs - 0.06), 0.013, BA)]
    return P


def taburete_pro(o, ex, ey, z0, z1):
    nm = f"obj{o['id']}"; MA = acabado(nm + "_m", o["color"]); PA = acabado(nm + "_patas", o["color_patas"]) if o.get("color_patas") else MA; r = max(0.14, min(ex, ey, 0.21)); P = [torno(nm + "_asiento", [(0, 0), (r * 0.94, 0), (r, 0.008), (r, 0.026), (r * 0.95, 0.034), (0, 0.030)], MA, c=(0, 0, z1 - 0.034), seg=48)]
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2; c, s = math.cos(a), math.sin(a); P.append(cil(nm + "_pata", (c * r * 0.68, s * r * 0.68, z1 - 0.03), (c * r * 1.02, s * r * 1.02, z0), 0.017, PA, r1=0.012))
        b = a + math.pi / 2; h = z0 + (z1 - z0) * (0.33 if k % 2 else 0.4); q = r * (1.02 - 0.34 * (h - z0) / (z1 - z0)); P.append(cil(nm + "_trav", (c * q, s * q, h), (math.cos(b) * q, math.sin(b) * q, h), 0.009, PA))
    return P


def butaca_pro(o, ex, ey, z0, z1):
    """butaca baja: respaldo envolvente que baja hacia delante, cojín de asiento y patas de madera"""
    nm = f"obj{o['id']}"; TE = tejido(o, nm, o["color"]); MA = mat("pata_butaca", (150, 104, 66), rough=0.4, coat=0.2, pbr="roble", pbr_color=True, pbr_tile=0.6, pbr_normal=0.4)
    w, f = min(0.36, max(0.27, ex)), min(0.36, max(0.27, ey)); hs = z0 + 0.42; z1 = max(z1, z0 + 0.74); n_ = 36; vs = []; fs = []; g_ = 0.075; A = math.radians(118)
    for i in range(n_ + 1):
        a = -A + 2 * A * i / n_; q = abs(a) / A; alto = hs - 0.02 + (z1 - hs + 0.02) * (1 - max(0, (q - 0.42) / 0.58) ** 1.6 * 0.93); e = 0.72                      # superelipse: esquinas llenas
        x, y = math.sin(a), math.cos(a); k = (abs(x) ** (2 / e) + abs(y) ** (2 / e)) ** (-e / 2); x, y = x * k, y * k; in_ = 0.05 * (1 - q)
        vs += [(x * w, y * f, hs - 0.17), (x * (w + 0.015), y * f + 0.05 * (1 - q), alto), (x * (w - g_ + 0.015), y * (f - g_) + 0.05 * (1 - q), alto), (x * (w - g_), y * (f - g_), hs - 0.17)]
    for i in range(n_): b = 4 * i; fs += [(b + r, b + 4 + r, b + 4 + (r + 1) % 4, b + (r + 1) % 4) for r in range(4)]
    fs += [(0, 1, 2, 3), tuple(4 * n_ + r for r in (3, 2, 1, 0))]; ob = malla(nm + "_respaldo", vs, fs, [TE], suave=True); bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()
    bv = ob.modifiers.new("b", "BEVEL"); bv.width = 0.028; bv.segments = 4; bv.limit_method = "ANGLE"
    P = [ob, blando_pro(nm + "_base", -w + 0.02, w - 0.02, -f + 0.01, f - 0.05, hs - 0.20, hs - 0.06, TE, 0.03, 0.002), blando_pro(nm + "_cojin", -w + 0.05, w - 0.05, -f - 0.01, f - 0.08, hs - 0.07, hs + 0.05, TE, 0.045, 0.006)]
    for sx in (-1, 1):
        for sy in (-1, 1): P.append(cil(nm + "_pata", (sx * (w - 0.07), sy * (f - 0.08), hs - 0.18), (sx * (w - 0.03), sy * (f - 0.035), z0), 0.019, MA, r1=0.011))
    return P


def tejido(o, nm, color, **kw):
    """la tapicería: si en las fotos se vio con dibujo, su propia tela (tejida con trozos de foto); si no, el lino de la biblioteca teñido con su color"""
    te = o.get("tela")
    if o.get("material") == "piel": return piel(nm + "_piel", color, gastada=0.22 if o.get("tipo") == "silla" else 1.0, brillo=o.get("brillo", 0.4))      # (24 dic) la de una silla va tensa: no se arruga como la de un sofá
    if te: return mat(nm + "_tela", color, img=te["img"], tile=(te["m"], te.get("al") or te["m"]), rough=0.92, sheen=0.4, tint=tinte_lineal(color, te["color"], 1.0), pbr="tela_cojin", pbr_tile=0.3, pbr_normal=0.6)
    return mat(nm + "_tela", color, **{**dict(rough=0.92, sheen=0.4, pbr="tela_cojin", pbr_color=True, pbr_tile=0.3, pbr_normal=0.8), **kw})


def butaca_sin_brazos(o, ex, ey, z0, z1):
    """(24 dic) butaquita sin brazos: respaldo ancho y curvo que se abre hacia arriba, asiento grueso de frente redondeado y patas de madera inclinadas"""
    nm = f"obj{o['id']}"; TE = tejido(o, nm, o["color"]); cp = o.get("color_patas"); MA = acabado(nm + "_patas", cp) if cp and (es_madera(cp) or sum(cp[:3]) < 260) else mat("pata_butaca", (150, 104, 66), rough=0.4, coat=0.2, pbr="roble", pbr_color=True, pbr_tile=0.6, pbr_normal=0.4)
    w, f = min(0.36, max(0.25, ex)), min(0.36, max(0.27, ey)); hs = z0 + 0.43; z1 = min(z0 + 0.95, max(z1, z0 + 0.72)); P = []; W, F = w, f - 0.02
    def anillo(z, k): return (z, 0.0, -0.02, W * k, F * k, 3.4)
    P.append(loft(nm + "_asiento", [anillo(hs - 0.185, 0.90), anillo(hs - 0.175, 0.955), anillo(hs - 0.15, 0.985), anillo(hs - 0.05, 1.0), anillo(hs - 0.012, 0.985), anillo(hs + 0.010, 0.94), anillo(hs + 0.026, 0.82), anillo(hs + 0.034, 0.55), anillo(hs + 0.036, 0.2)], TE, seg=56, exp=3.4, sub=1))
    nu, nv = 18, 12; vs, fs, uv = [], [], []; A = z1 - hs + 0.10; g_ = 0.075
    def cara(u, v):
        hw = W * (0.965 - 0.075 * math.sin(math.pi * min(1.0, v * 1.15)) + 0.10 * v * v); a = abs(u); x = u * hw; y = F - 0.105 + 0.13 * v - (0.125 - 0.03 * v) * a ** 2.3; z = hs - 0.10 + A * v - (0.045 * max(0.0, (a - 0.72) / 0.28) ** 2 - 0.012 * a * a) * v ** 6
        return Vector((x, y, z))
    def nor(u, v): e = 0.02; a, b = cara(min(1, u + e), v) - cara(max(-1, u - e), v), cara(u, min(1, v + e)) - cara(u, max(0, v - e)); return a.cross(b).normalized()
    for l_ in (0, 1):
        for j in range(nv + 1):
            for i in range(nu + 1):
                u, v = -1 + 2 * i / nu, j / nv; p, n_ = cara(u, v), nor(u, v); n_ = n_ if n_.y < 0 else -n_; q = p if l_ == 0 else p - n_ * g_ * (1 - 0.25 * v); vs.append(tuple(q)); uv.append((u * W, v * A))
    M = (nu + 1) * (nv + 1); I = lambda l_, i, j: l_ * M + j * (nu + 1) + i
    for j in range(nv):
        for i in range(nu): fs += [(I(0, i, j), I(0, i + 1, j), I(0, i + 1, j + 1), I(0, i, j + 1)), (I(1, i, j + 1), I(1, i + 1, j + 1), I(1, i + 1, j), I(1, i, j))]
    for i in range(nu): fs += [(I(0, i, nv), I(0, i + 1, nv), I(1, i + 1, nv), I(1, i, nv)), (I(0, i + 1, 0), I(0, i, 0), I(1, i, 0), I(1, i + 1, 0))]
    for j in range(nv): fs += [(I(0, 0, j + 1), I(1, 0, j + 1), I(1, 0, j), I(0, 0, j)), (I(0, nu, j), I(1, nu, j), I(1, nu, j + 1), I(0, nu, j + 1))]
    ob = malla(nm + "_respaldo", vs, fs, [TE], suave=True); bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free(); sb = ob.modifiers.new("s", "SUBSURF"); sb.levels = 2; sb.render_levels = 2; P.append(ob)
    for sx in (-1, 1):
        for sy in (-1, 1): P.append(cil(nm + "_pata", (sx * (W - 0.09), sy * (F - 0.09) - 0.02, hs - 0.17), (sx * (W - 0.045), sy * (F - 0.03) - 0.02, z0), 0.020, MA, r1=0.011))
    return P


SILLAS = {"concha": lambda *a: silla_pro(*a), "madera": lambda *a: silla_madera(*a), "tapizada": lambda *a: silla_madera(*a), "oficina": lambda *a: silla_oficina(*a), "taburete": lambda *a: taburete_pro(*a), "butaca": lambda o, *a: (butaca_sin_brazos if o.get("sin_brazos") else butaca_pro)(o, *a)}


def silla_segun(o, ex, ey, z0, z1):
    e = o.get("estilo", "concha")
    if e == "tapizada": o["tapizada"] = True
    elif e != "concha": o["tapizada"] = False
    f = SILLAS.get(e, SILLAS["concha"]); k = o.get("talla")
    if not k: return f(o, ex, ey, z0, z1)
    P = f(o, ex / k, ey / k, 0.0, (z1 - z0) / k); bpy.context.view_layer.update(); M = Matrix.Translation((0, 0, z0)) @ Matrix.Scale(k, 4)      # (25 dic) silla de niño: la misma, más pequeña
    for p in P: p.matrix_world = M @ p.matrix_world
    return P


# ------------------------------------------------------------------ mesas
def pata_de(nm, o, ct):
    """(24 dic) el material de las patas según lo que se ve en las fotos (patas.py): lacadas en blanco o negro, metal o madera"""
    q, c = o.get("patas_que"), o.get("color_patas")
    if q == "metal": return mat(nm + "_metal", c or (186, 186, 188), metal=1.0, rough=0.34)
    if q == "blancas": return mat(nm + "_blanca", c or (232, 230, 224), rough=0.38, coat=0.25)
    if q == "negras": return mat(nm + "_negra", c or (30, 30, 32), rough=0.42, coat=0.15)
    return acabado(nm + "_p", c or ct)


def mesa_con_patas(o, ex, ey, z0, z1):
    """(24 dic) tablero y patas con su forma: cuatro esquinas, en T (escritorio de oficina), caballetes, pie central, marcos o aspas"""
    nm = f"obj{o['id']}"; ct = o.get("color_tablero", o["color"]); MA = pata_de(nm, o, ct); giro = ey > ex; W, F = (ey, ex) if giro else (ex, ey); f = o.get("patas_forma") or "cuatro"; q = o.get("patas_que"); fina = q in ("metal", "negras")
    e = 0.024 if fina and z1 > 0.6 else 0.030 if z1 < 0.62 else 0.034; zt = z1 - e; claro = sum(ct[:3]) / 3 > 200; TA = acabado(nm + "_tab", ct) if es_madera(ct) else mat(nm + "_tablero", alb(ct), rough=0.14 if claro else 0.34, coat=0.55 if claro else 0.2); P = [tablero(o, nm + "_tablero", W, F, zt, z1, TA, bev=0.004 if fina else 0.007)]
    if f == "te" and W > 0.4:                                                 # columna, pie en el suelo y brazo arriba, a cada lado; viga entre las dos
        x = W - min(0.22, 0.32 * W); pf = F - 0.03
        for s_ in (-1, 1):
            pie = caja(nm + "_pie", s_ * x - 0.032, s_ * x + 0.032, -pf, pf, 0.004, 0.040, MA, bev=0.010); P += [pie, caja(nm + "_columna", s_ * x - 0.021, s_ * x + 0.021, -0.036, 0.036, 0.036, zt - 0.03, MA, bev=0.010), caja(nm + "_brazo", s_ * x - 0.02, s_ * x + 0.02, -0.74 * F, 0.74 * F, zt - 0.034, zt, MA, bev=0.004)]
            P += [cil(nm + "_taco", (s_ * x, y, 0.0), (s_ * x, y, 0.006), 0.02, mat("goma", (52, 52, 55), rough=0.6), seg=16) for y in (-pf + 0.04, pf - 0.04)]
        P.append(caja(nm + "_viga", -x, x, -0.02, 0.02, zt - 0.075, zt - 0.034, MA, bev=0.004))
    elif f == "caballete" and W > 0.4:
        x = W - min(0.24, 0.3 * W); r = 0.016 if fina else 0.021
        for s_ in (-1, 1):
            P.append(caja(nm + "_travesano", s_ * x - 0.03, s_ * x + 0.03, -F + 0.05, F - 0.05, zt - 0.04, zt, MA, bev=0.004))
            for y in (-F + 0.09, F - 0.09): P += [cil(nm + "_pata", (s_ * x + k * 0.02, y, zt - 0.02), (s_ * x + k * 0.19, y * 1.04, 0.0), r, MA, seg=20) for k in (-1, 1)]
            P += [cil(nm + "_barra", (s_ * x + k * 0.125, -F + 0.09, 0.27), (s_ * x + k * 0.125, F - 0.09, 0.27), r * 0.75, MA, seg=16) for k in (-1, 1)]
    elif f == "garras":                                                       # (30 dic) las antiguas de alas: una columna y cuatro patas arqueadas; en las largas, dos
        for x in ([0.0] if W < 1.9 * F else [-0.5 * W, 0.5 * W]): P += pie_de_garras(nm, zt - 0.09, min(0.42, 0.86 * F), MA, c=(x, 0))
        P.append(caja(nm + "_falda", -0.86 * W, 0.86 * W, -0.80 * F, 0.80 * F, zt - 0.095, zt, MA, bev=0.003))
    elif f == "pedestal":
        r = min(0.42 * F * 2, 0.36) if W < 1.6 * F else 0.8 * F; k = [0.0] if W < 1.7 * F else [-0.5 * W, 0.5 * W]
        for x in k: P += [torno(nm + "_pie", [(0, 0), (r, 0), (r, 0.010), (r * 0.94, 0.018), (0.055, 0.032), (0.034, 0.07), (0.031, zt - 0.10), (0.055, zt - 0.03), (0.16 if zt > 0.5 else 0.1, zt - 0.012), (0.16 if zt > 0.5 else 0.1, zt), (0, zt)], MA, c=(x, 0, 0), seg=56)]
    elif f in ("marco", "cruz"):
        g_ = 0.017 if fina else 0.027; x = W - (0.05 if f == "marco" else min(0.16, 0.2 * W)); y = F - 0.05
        for s_ in (-1, 1):
            if f == "marco": P += [caja(nm + "_pata", s_ * x - g_, s_ * x + g_, k * y - g_, k * y + g_, 0.0, zt, MA, bev=0.003) for k in (-1, 1)] + [caja(nm + "_marco", s_ * x - g_, s_ * x + g_, -y, y, z, z + 2 * g_, MA, bev=0.003) for z in (0.0, zt - 2 * g_)]
            else:
                L = math.hypot(2 * y, zt - 0.02); an = math.atan2(zt - 0.02, 2 * y)
                for k in (-1, 1): c = caja(nm + "_aspa", -g_, g_, -L / 2, L / 2, -1.2 * g_, 1.2 * g_, MA, bev=0.003); c.matrix_world = Matrix.Translation((s_ * x + k * 0.002, 0, zt / 2)) @ Matrix.Rotation(k * an, 4, "X"); P.append(c)
                P.append(caja(nm + "_apoyo", s_ * x - g_, s_ * x + g_, -y - 0.01, y + 0.01, zt - 1.6 * g_, zt, MA, bev=0.003))
        if W > 0.5: P.append(caja(nm + "_viga", -x, x, -0.8 * g_, 0.8 * g_, zt / 2 - g_ if f == "cruz" else zt - 0.05, zt / 2 + g_ if f == "cruz" else zt - 0.012, MA, bev=0.003))
    else:                                                                     # una en cada esquina: finas si son de metal; cuadradas y con faldón si son de madera
        l_ = 0.017 if fina else min(0.032, max(0.02, 0.05 * F + 0.012)); m = 0.012 + l_ if not fina else 0.03 + l_; mx_, my_ = meter_patas(o, W, F, m); x, y = W - mx_, F - my_
        for sx in (-1, 1):
            for sy in (-1, 1):
                if o.get("patas_estilo"): P += pata_de_forma(nm + "_pata", o["patas_estilo"], sx * x, sy * y, 0.0, zt, MA, sx, sy, gr=l_ * 1.12); continue      # (30 dic)
                P.append(cil(nm + "_pata", (sx * x, sy * y, zt), (sx * x, sy * y, 0.0), 0.021, MA, seg=28) if q == "metal" and z1 > 0.6 else caja(nm + "_pata", sx * x - l_, sx * x + l_, sy * y - l_, sy * y + l_, 0.0, zt, MA, bev=0.004))
        fa = (0.035 if fina else 0.075 if z1 > 0.6 else 0.055); t_ = 0.009 if not fina else 0.012
        for sy in (-1, 1): P.append(caja(nm + "_falda", -x, x, sy * y - t_, sy * y + t_, zt - fa, zt, MA, bev=0.002))
        for sx in (-1, 1): P.append(caja(nm + "_falda", sx * x - t_, sx * x + t_, -y, y, zt - fa, zt, MA, bev=0.002))
        if o.get("patas_travesano"):
            todo = o["patas_travesano"] == "todo"; zv = 0.16 * zt if todo else 0.05; aspa = o["patas_travesano"] == "aspa"
            if aspa:                                                          # (30 dic) cruzados de pata a pata
                L_, an_ = math.hypot(2 * x, 2 * y), math.atan2(y, x); zv = 0.26 * zt
                for k_ in (-1, 1): q_ = caja(nm + "_travesano", -L_ / 2, L_ / 2, -l_ * 0.55, l_ * 0.55, -l_ * 0.55, l_ * 0.55, MA, bev=0.003); q_.matrix_world = Matrix.Translation((0, 0, zv + k_ * 0.0008)) @ Matrix.Rotation(k_ * an_, 4, "Z"); P.append(q_)
            for sx in (-1, 1) if not aspa else (): P.append(caja(nm + "_travesano", sx * x - l_ * 0.8, sx * x + l_ * 0.8, -y, y, zv, zv + 1.7 * l_, MA, bev=0.003))
            if todo: P.append(caja(nm + "_travesano", -x, x, -l_ * 0.8, l_ * 0.8, zv, zv + 1.7 * l_, MA, bev=0.003))      # (30 dic) en H: uno a cada lado y otro que los une
        for z in o.get("baldas") or []:
            if 0.05 < z < zt - 0.06: P.append(caja(nm + "_balda", -x - 0.2 * l_, x + 0.2 * l_, -y - 0.2 * l_, y + 0.2 * l_, z - 0.018, z, MA if not claro or q == "madera" else TA, bev=0.002))
    if o.get("alas"):                                                         # (30 dic) alas plegadas: cuelgan de los lados largos, con las esquinas de abajo redondas
        ha = float(min(0.56 * zt, 0.42)); xa = W - 0.004; r = min(0.24, 0.8 * ha, 0.6 * xa); K = [(-xa, zt + 0.004), (xa, zt + 0.004)] + [(xa - r + r * math.cos(t), z1 - ha + r - r * math.sin(t)) for t in np.linspace(0, math.pi / 2, 10)] + [(-xa + r - r * math.sin(t), z1 - ha + r - r * math.cos(t)) for t in np.linspace(0, math.pi / 2, 10)]; n_ = len(K)
        for sy in (-1, 1):
            ya, yb = sorted((sy * (F + 0.002), sy * (F + 0.021))); vs = [(x, z - zt, -ya) for x, z in K] + [(x, z - zt, -yb) for x, z in K]; fs = [tuple(range(n_)), tuple(range(2 * n_ - 1, n_ - 1, -1))] + [(k, k + n_, (k + 1) % n_ + n_, (k + 1) % n_) for k in range(n_)]; ob = malla(nm + "_ala", vs, fs, [TA]); bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free(); q_ = ob.modifiers.new("b", "BEVEL"); q_.width = 0.003; q_.segments = 3; q_.limit_method = "ANGLE"; ob.matrix_world = Matrix.Translation((0, 0, zt)) @ Matrix.Rotation(math.pi / 2, 4, "X"); P.append(ob)      # (tumbada, para que la veta vaya a lo largo, como la del tablero)
    if giro:
        bpy.context.view_layer.update(); R = Matrix.Rotation(math.pi / 2, 4, "Z")
        for p in P: p.matrix_world = R @ p.matrix_world
    return P


def mesa_segun(o, ex, ey, z0, z1):
    e = o.get("estilo"); nm = f"obj{o['id']}"; ct = o.get("color_tablero", o["color"])
    if e == "redonda" and o.get("tablero_que") == "mantel" and z1 > 0.55: return con_mantel(dict(o, tapa_forma="ovalada"), ex, ey, z0, z1)      # (31 dic) la redonda con mantel salía con la tabla pelada
    if e == "redonda":
        T_ = acabado(nm + "_tablero", ct); r = (ex + ey) / 2; P = [torno(nm + "_tablero", [(0, 0), (r - 0.012, 0), (r, 0.01), (r, 0.024), (r - 0.004, 0.03), (0, 0.03)], T_, c=(0, 0, z1 - 0.03), seg=96)]
        P[0].scale = (ex / r, ey / r, 1); MA = pata_de(nm, o, ct)
        if o.get("patas_forma") == "cuatro" and z1 > 0.62: P += [cil(nm + "_pata", (math.cos(a) * r * 0.60, math.sin(a) * r * 0.60, z1 - 0.03), (math.cos(a) * r * 0.74, math.sin(a) * r * 0.74, 0), 0.024, MA, r1=0.015) for a in (0.785, 2.356, 3.927, 5.498)] + [torno(nm + "_aro", [(r * 0.56, 0), (r * 0.62, 0), (r * 0.62, 0.06), (r * 0.56, 0.06), (r * 0.56, 0)], MA, c=(0, 0, z1 - 0.09), seg=64)]
        elif z1 > 0.62 or o.get("patas_forma") == "pedestal": P += [torno(nm + "_pie", [(0, 0), (r * 0.5, 0), (r * 0.5, 0.012), (r * 0.44, 0.024), (0.05, 0.05), (0.038, 0.12), (0.036, z1 - 0.1), (0.06, z1 - 0.03), (0, z1 - 0.03)], MA, seg=48)]
        else: P += [cil(nm + "_pata", (math.cos(a) * r * 0.55, math.sin(a) * r * 0.55, z1 - 0.03), (math.cos(a) * r * 0.8, math.sin(a) * r * 0.8, 0), 0.017, MA, r1=0.011) for a in (0.5, 0.5 + 2.094, 0.5 + 4.189)]
        return P
    if e == "tv_cristal": return mueble_tv_cristal(o, ex, ey, z0, z1)
    if e == "puf": return puf(o, ex, ey, z0, z1)
    if o.get("tablero_que") == "mantel" and e in (None, "patas", "mesa") and z1 > 0.55: return con_mantel(o, ex, ey, z0, z1)
    if e == "cristal":
        ah_ = o.get("vidrio") == "ahumado"; V = mat("vidrio_ahumado", (170, 171, 174), rough=0.02, transm=1.0) if ah_ else mat("vidrio_mesa", (225, 238, 236), rough=0.02, transm=1.0); MET = mat("acero", (200, 198, 195), metal=1.0, rough=0.16)
        if o.get("patas_que") in ("negras", "blancas", "madera"): MET = pata_de(nm, o, ct)
        if o.get("redonda") and z1 > 0.62 and ex + ey > 0.7:                 # (24 dic) de comedor: tapa redonda de canto pulido sobre tubos cruzados
            r = (ex + ey) / 2; T_ = torno(nm + "_tablero", [(0, 0), (r - 0.004, 0), (r, 0.003), (r, 0.009), (r - 0.004, 0.012), (0, 0.012)], V, c=(0, 0, z1 - 0.012), seg=128); T_.scale = (ex / r, ey / r, 1); P = [T_]
            for k in range(3):
                a = 0.4 + 2 * math.pi * k / 3; b_ = a + math.pi * 0.86; P += [cil(nm + "_pata", (math.cos(a) * r * 0.58, math.sin(a) * r * 0.58, z1 - 0.014), (math.cos(b_) * r * 0.60, math.sin(b_) * r * 0.60, 0.0), 0.0145, MET, seg=24), cil(nm + "_ventosa", (math.cos(a) * r * 0.58, math.sin(a) * r * 0.58, z1 - 0.016), (math.cos(a) * r * 0.58, math.sin(a) * r * 0.58, z1 - 0.0125), 0.026, MET, seg=24)]
            return P
        if o.get("redonda"):                                                 # velador: tapa redonda con aro, columna y base de aro
            r = (ex + ey) / 2; P = [torno(nm + "_tablero", [(0, 0), (r - 0.012, 0), (r - 0.012, 0.01), (0, 0.01)], V, c=(0, 0, z1 - 0.012), seg=96), torno(nm + "_aro", [(r - 0.013, 0), (r, 0), (r, 0.018), (r - 0.013, 0.018), (r - 0.013, 0)], MET, c=(0, 0, z1 - 0.018), seg=96)]
            return P + [torno(nm + "_base", [(r * 0.74, 0), (r * 0.82, 0), (r * 0.82, 0.014), (r * 0.74, 0.014), (r * 0.74, 0)], MET, seg=96), caja(nm + "_brazo", -r * 0.8, r * 0.8, -0.012, 0.012, 0.002, 0.013, MET, bev=0.002), cil(nm + "_columna", (0, 0, 0.006), (0, 0, z1 - 0.014), 0.014, MET)]
        g_ = 0.022; P = [caja(nm + "_tablero", -ex + g_ * 0.6, ex - g_ * 0.6, -ey + g_ * 0.6, ey - g_ * 0.6, z1 - 0.011, z1 - 0.001, V, bev=0.002)]   # vidrio dentro de un marco cromado
        for q in ((-ex, ex, -ey, -ey + g_), (-ex, ex, ey - g_, ey), (-ex, -ex + g_, -ey + g_, ey - g_), (ex - g_, ex, -ey + g_, ey - g_)): P.append(caja(nm + "_marco", q[0], q[1], q[2], q[3], z1 - 0.024, z1, MET, bev=0.002))
        for sx in (-1, 1):                                                   # patas en aspa a cada lado
            for a_, b_ in ((-1, 1), (1, -1)): P.append(cil(nm + "_pata", (sx * (ex - 0.03), a_ * (ey - 0.03), z1 - 0.022), (sx * (ex - 0.03), b_ * (ey - 0.03), 0.0), 0.012, MET))
        return P
    if e == "escritorio":                                                    # tablero con dos costados y trasera
        T_ = acabado(nm + "_t", ct); fr = o.get("frente", "y0"); W, F = medidas_frente(fr, ex, ey); q_ = o.get("cajones") or {}; cu = q_.get("cuerpos") or []; X = lambda u: -W + 2 * W * u; P = [caja(nm + "_tablero", -W, W, -F, F, z1 - 0.025, z1, T_, bev=0.002)]
        for k, c in enumerate(cu):                                            # (24 dic) sus cajoneras, con los cajones que se ven en la foto
            a, b = X(c["u0"]), X(c["u1"]); cp = c["paneles"][0].get("color") or ct; o2 = dict(o, id=f"{o['id']}_c{k}", frente="y0", paneles=c["paneles"], texturas={}, color=cp, color_frente=cp, color_lados=cp, color_tapa=None, patas=None, bajo_encimera=True, con_marco=False, madera=es_madera(cp)); R = frentes_pro(o2, (b - a) / 2, F - 0.012, 0.0, z1 - 0.025)
            for p in R: p.matrix_world = Matrix.Translation(((a + b) / 2, 0.004, 0)) @ p.matrix_world
            P += R
        lib = lambda x: not any(X(c["u0"]) - 0.03 < x < X(c["u1"]) + 0.03 for c in cu); huecos = []; ult = -W
        for c in sorted(cu, key=lambda c: c["u0"]): huecos.append((ult, X(c["u0"]))); ult = X(c["u1"])
        for a, b in huecos + [(ult, W)]:                                      # entre cajoneras: la tabla de atrás
            if b - a > 0.12: P.append(caja(nm + "_trasera", a + 0.022, b - 0.022, F - 0.05, F - 0.032, z1 - 0.38, z1 - 0.025, T_))
        P += [caja(nm + "_costado", *sorted((s * W, s * (W - 0.022))), -F + 0.03, F, 0, z1 - 0.025, T_, bev=0.002) for s in (-1, 1) if lib(s * (W - 0.01))]
        for k, c in enumerate(q_.get("sueltos") or []):                       # cajón colgado debajo del tablero
            a, b, z_, zt_ = max(X(c["u0"]), -W + 0.024), min(X(c["u1"]), W - 0.024), c["v0"] * z1, z1 - 0.026
            if b - a < 0.15 or zt_ - z_ < 0.05: continue
            P += [caja(f"{nm}_cajon{k}", a, b, -F + 0.02, F - 0.10, z_ + 0.004, zt_, T_), caja(f"{nm}_frente_cajon{k}", a, b, -F + 0.002, -F + 0.02, z_, zt_ - 0.002, T_, bev=0.002)] + (tirador_arco if o.get("tirador") == "arco" else tirador)(nm, (a + b) / 2, -F + 0.002, (z_ + zt_) / 2, min(0.13, (b - a) * 0.5), True, mat("tirador_metal", (186, 184, 180), metal=1.0, rough=0.28))
        return enmarcar(P, fr)
    if o.get("patas_que"): return mesa_con_patas(o, ex, ey, z0, z1)
    if es_madera(ct):                                                        # la de siempre, con el tablero de madera de verdad
        P = mesa_pro(o, ex, ey, z0, z1); P[0].data.materials.clear(); P[0].data.materials.append(acabado(nm + "_tab", ct)); return P
    return mesa_pro(o, ex, ey, z0, z1)


# ------------------------------------------------------------------ electrodomésticos
def color_de_aparato(c):
    """(24 dic) un horno o una nevera es blanco, de acero o negro: lo marrón es la bombilla (el frente de acero de un horno salía (99, 74, 31)). Solo se respeta un color vivo de verdad (una nevera roja o azul)"""
    c = [int(v) for v in c[:3]]; l = 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]
    if not (c[0] >= c[1] >= c[2] - 3) or c[1] < 0.58 * c[0]: return c
    k = 0.12 if l > 185 else 0.0; return [int(round(l + k * (v - l))) for v in c]


def horno_empotrado(nm, W, F, z0, z1, o):
    """(26 dic) el frente de un horno metido en un mueble: mandos arriba y puerta de cristal negro con su tirador de lado a lado; de más de 66 cm es doble, el pequeño encima"""
    bl = (o.get("acabado_ve") or {}).get("blanco", 0) > 0.8; ACE = mat("acero_horno", (182, 183, 184), metal=1.0, rough=0.30); CU = mat("blanco_horno", (238, 238, 236), rough=0.25, coat=0.5) if bl else ACE; NE = mat("cristal_negro", (12, 12, 14), rough=0.06, coat=1.0); CR = mat("tirador_metal", (186, 184, 180), metal=1.0, rough=0.28); w, y0, y1 = W - 0.003, -F, -F + 0.024; al = z1 - z0; zm = z1 - min(0.11, 0.18 * al)
    P = [caja(nm + "_caja", -w + 0.004, w - 0.004, y1, F, z0 + 0.004, z1 - 0.004, NE), caja(nm + "_mandos", -w, w, y0, y1, zm + 0.002, z1 - 0.002, CU, bev=0.002), caja(nm + "_pantalla", -0.055, 0.055, y0 - 0.0008, y0, zm + 0.032, z1 - 0.030, NE)]
    for x in (-0.68, -0.40, 0.40, 0.68): q = torno(nm + "_mando", [(0, 0), (0.017, 0), (0.0145, 0.020), (0, 0.020)], CR, seg=28); q.rotation_euler = (math.pi / 2, 0, 0); q.location = (x * w, y0, (zm + z1) / 2); P.append(q)
    zz = [(z0 + 0.002, zm - 0.004)] if al < 0.66 else [(z0 + 0.002, z0 + 0.62 * (zm - z0) - 0.003), (z0 + 0.62 * (zm - z0) + 0.003, zm - 0.004)]
    for a, b in zz:
        P += [caja(nm + "_puerta", -w, w, y0, y1, a, b, NE, bev=0.003), caja(nm + "_filo", -w, w, y0 - 0.0012, y1, b - 0.012, b, CU, bev=0.001), cil(nm + "_asa", (-0.86 * w, y0 - 0.040, b - 0.045), (0.86 * w, y0 - 0.040, b - 0.045), 0.0095, CR)] + [cil(nm + "_asa", (x, y0, b - 0.045), (x, y0 - 0.040, b - 0.045), 0.008, CR, seg=14) for x in (-0.80 * w, 0.80 * w)]
    return P


def electro_pro(o, ex, ey, z0, z1):
    nm = f"obj{o['id']}"; fr = o.get("frente", "y0"); W, F = medidas_frente(fr, ex, ey); alto = z1 - z0; c = color_de_aparato(o["color"])
    e = o.get("estilo") or ("nevera" if alto > 1.2 else "lavadora"); gris = max(c[:3]) - min(c[:3]) < 25 and 90 < sum(c[:3]) / 3 < 185
    CU = mat(nm + "_chapa", (190, 191, 192), metal=0.9, rough=0.32) if gris else mat(nm + "_chapa", alb(c), rough=0.3, coat=0.4)
    if o.get("campana"): return campana_pro(o, ex, ey, z0, z1)                # (24 dic) con su forma
    if o.get("empotrado") and not (o.get("foto_aparato") and os.path.exists(os.path.join(TEX, o["foto_aparato"]))): return enmarcar(horno_empotrado(nm, W, F, z0, z1, o), fr)      # (26 dic) en su columna: solo asoma el frente
    if e == "lavadora" and o.get("carga") == "superior": return enmarcar(lavadora_superior(nm, W, F, z0, z1, CU), fr)      # (25 dic) modelos_aseo.py
    NE = mat("cristal_negro", (12, 12, 14), rough=0.06, coat=1.0); CR = mat("tirador_metal", (186, 184, 180), metal=1.0, rough=0.28); GO = mat("goma", (52, 52, 55), rough=0.6)
    P = [caja(nm + "_cuerpo", -W, W, -F + 0.03, F, z0 + 0.02, z1, CU, bev=0.006)]
    if o.get("foto_aparato") and os.path.exists(os.path.join(TEX, o["foto_aparato"])):   # (24 dic) el frente, con su foto enderezada: mandos, reloj, tambor y tiradores de verdad
        FO = mat(nm + "_foto", img=o["foto_aparato"], uv=True, rough=0.28, coat=0.35); a, b = -W + 0.003, W - 0.003; P.append(caja(nm + "_frente", a, b, -F, -F + 0.028, z0 + 0.02, z1 - 0.002, CU, bev=0.004)); y = -F - 0.0008
        P.append(malla(nm + "_foto", [(a + 0.002, y, z0 + 0.022), (b - 0.002, y, z0 + 0.022), (b - 0.002, y, z1 - 0.004), (a + 0.002, y, z1 - 0.004)], [(0, 1, 2, 3)], [FO], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])); return enmarcar(P, fr)
    if e == "nevera" and o.get("nevera"):                                    # (24 dic) con sus puertas y sus tiradores (neveras.py)
        q_ = o["nevera"]; J = [z0 + 0.05, z1 - 0.003]; T = q_["tiradores"]; zc = z0 + alto * q_["junta"] if q_.get("junta") else None; Z = [(J[0], zc - 0.004), (zc + 0.004, J[1])] if zc else [(J[0], J[1])]
        for a, b in Z:
            X = [(-W + 0.002, -0.003), (0.003, W - 0.002)] if q_.get("dos_hojas") and (b - a > 0.8 or not zc) else [(-W + 0.002, W - 0.002)]
            for x0, x1 in X: P.append(caja(nm + "_puerta", x0, x1, -F - 0.03, -F + 0.026, a, b, CU, bev=0.010))
        if not T:                                                             # sin tiradores a la vista: los de barra, junto a la junta
            zc = zc or z0 + 0.5 * alto; T = [dict(u=0.05, v=zc - z0 + 0.28, lg=0.4, hor=False)] + ([dict(u=0.05, v=zc - z0 - 0.2, lg=0.28, hor=False)] if q_.get("junta") else [])
        for h_ in T:
            x, z, l = min(W - 0.03, max(-W + 0.03, -W + h_["u"])), z0 + h_["v"], h_["lg"] / 2; y0_, y1_ = -F - 0.03, -F - 0.066
            if h_["hor"]: a, b = max(-W + 0.03, x - l), min(W - 0.03, x + l); P += [cil(nm + "_asa", (a, y1_, z), (b, y1_, z), 0.010, CR)] + [cil(nm + "_asa", (k_, y0_ + 0.004, z), (k_, y1_, z), 0.008, CR, seg=10) for k_ in (a + 0.012, b - 0.012)]
            else: a, b = max(z0 + 0.07, z - l), min(z1 - 0.03, z + l); P += [cil(nm + "_asa", (x, y1_, a), (x, y1_, b), 0.010, CR)] + [cil(nm + "_asa", (x, y0_ + 0.004, k_), (x, y1_, k_), 0.008, CR, seg=10) for k_ in (a + 0.012, b - 0.012)]
    elif e == "nevera":
        zc = z0 + alto * (0.36 if alto > 1.5 else 0.72)
        for a, b in ((z0 + 0.05, zc - 0.004), (zc + 0.004, z1 - 0.003)): P.append(caja(nm + "_puerta", -W + 0.002, W - 0.002, -F - 0.03, -F + 0.026, a, b, CU, bev=0.010))
        for zz in ((zc - 0.40, zc - 0.05), (zc + 0.06, zc + 0.5)): P.append(cil(nm + "_asa", (-W + 0.05, -F - 0.065, max(z0 + 0.1, zz[0])), (-W + 0.05, -F - 0.065, min(z1 - 0.05, zz[1])), 0.009, CR))
    elif e == "lavadora":
        P.append(caja(nm + "_panel", -W + 0.004, W - 0.004, -F + 0.012, -F + 0.03, z1 - 0.13, z1 - 0.015, CU, bev=0.004)); zc = z0 + alto * 0.47; R_ = min(W * 0.62, 0.19)
        for n_, pf, m_ in (("_aro", [(R_ * 0.72, 0), (R_, 0), (R_, 0.02), (R_ * 0.93, 0.038), (R_ * 0.74, 0.03), (R_ * 0.72, 0)], CR), ("_ojo", [(0, 0.0), (R_ * 0.73, 0.012), (R_ * 0.6, 0.032), (0, 0.045)], NE)):
            q = torno(nm + n_, pf, m_, seg=48); q.rotation_euler = (math.pi / 2, 0, 0); q.location = (0, -F + 0.03, zc); P.append(q)
        q = torno(nm + "_mando", [(0, 0), (0.024, 0), (0.021, 0.022), (0, 0.022)], CR, seg=32); q.rotation_euler = (math.pi / 2, 0, 0); q.location = (W * 0.1, -F + 0.012, z1 - 0.072); P.append(q)
        P += [caja(nm + "_cajetin", -W + 0.03, -W + 0.19, -F + 0.008, -F + 0.013, z1 - 0.105, z1 - 0.04, CU, bev=0.003), caja(nm + "_pantalla", W * 0.35, W * 0.8, -F + 0.010, -F + 0.013, z1 - 0.09, z1 - 0.055, NE)]
    elif e == "lavavajillas":
        P += [caja(nm + "_puerta", -W + 0.003, W - 0.003, -F, -F + 0.028, z0 + 0.1, z1 - 0.10, CU, bev=0.003), caja(nm + "_panel", -W + 0.003, W - 0.003, -F, -F + 0.028, z1 - 0.096, z1 - 0.004, CU, bev=0.003), cil(nm + "_asa", (-W * 0.6, -F - 0.03, z1 - 0.13), (W * 0.6, -F - 0.03, z1 - 0.13), 0.008, CR)]
    else:                                                                    # horno o cocina con placa
        P += [caja(nm + "_puerta", -W + 0.003, W - 0.003, -F, -F + 0.028, z0 + 0.10, z1 - 0.13, NE, bev=0.004), caja(nm + "_mandos", -W + 0.003, W - 0.003, -F, -F + 0.028, z1 - 0.125, z1 - 0.012, CU, bev=0.003), cil(nm + "_asa", (-W * 0.8, -F - 0.035, z1 - 0.17), (W * 0.8, -F - 0.035, z1 - 0.17), 0.009, CR)]
        for i in range(5): q = torno(nm + "_mando", [(0, 0), (0.017, 0), (0.014, 0.022), (0, 0.022)], CR, seg=24); q.rotation_euler = (math.pi / 2, 0, 0); q.location = (W * (-0.72 + 0.36 * i), -F, z1 - 0.068); P.append(q)
        if e != "horno":
            P.append(caja(nm + "_vitro", -W + 0.01, W - 0.01, -F + 0.04, F - 0.03, z1, z1 + 0.006, NE, bev=0.002))
            for sx, sy, r in ((-1, -1, .095), (1, -1, .075), (-1, 1, .075), (1, 1, .095)): P.append(torno(nm + "_fuego", [(r - 0.003, 0), (r, 0), (r, 0.0006), (r - 0.003, 0.0006)], GO, c=(sx * W * 0.47, sy * F * 0.42, z1 + 0.006), seg=48))
    return enmarcar(P, fr)


# ------------------------------------------------------------------ baño
def loza(): return mat("loza", (240, 240, 237), rough=0.08, coat=0.8)


def inodoro_pro(o, ex, ey, z0, z1):
    nm = f"obj{o['id']}"; fr = o.get("frente", "y0"); W, F = medidas_frente(fr, ex, ey); LO = loza(); CR = mat("cromo", (220, 220, 222), metal=1.0, rough=0.15)
    F = max(0.30, min(F, 0.36)); w = 0.18; yt = F - 0.17; ha = 0.40; ht = max(0.72, min(z1, 0.86)); cy = (-F + yt) / 2; ry = (yt + F) / 2
    P = [loft(nm + "_pie", [(0, 0, 0.07, 0.105, F - 0.10, 3), (0.12, 0, 0.06, 0.10, F - 0.11, 2.6), (0.26, 0, cy + 0.03, 0.145, ry - 0.03, 2.3), (0.36, 0, cy, w, ry, 2.2), (ha - 0.012, 0, cy, w + 0.002, ry + 0.002, 2.2), (ha, 0, cy, w - 0.006, ry - 0.006, 2.2)], LO, sub=1),
         loft(nm + "_asiento", [(ha + 0.002, 0, cy, w, ry + 0.004, 2.2), (ha + 0.006, 0, cy, w + 0.006, ry + 0.010, 2.2), (ha + 0.020, 0, cy, w + 0.006, ry + 0.010, 2.2), (ha + 0.024, 0, cy, w, ry + 0.004, 2.2)], LO),
         loft(nm + "_tapa", [(ha + 0.026, 0, cy, w, ry + 0.004, 2.2), (ha + 0.030, 0, cy, w + 0.006, ry + 0.010, 2.2), (ha + 0.040, 0, cy, w + 0.004, ry + 0.008, 2.2), (ha + 0.050, 0, cy, w - 0.03, ry - 0.03, 2.2)], LO),
         loft(nm + "_union", [(0.20, 0, F - 0.09, 0.12, 0.085, 5), (ha, 0, F - 0.09, 0.16, 0.085, 5)], LO),
         loft(nm + "_cisterna", [(ha - 0.02, 0, F - 0.088, 0.175, 0.080, 6), (ht - 0.05, 0, F - 0.088, 0.19, 0.085, 6)], LO, seg=56),
         loft(nm + "_tapacisterna", [(ht - 0.05, 0, F - 0.088, 0.193, 0.088, 6), (ht - 0.045, 0, F - 0.088, 0.197, 0.088, 6), (ht - 0.012, 0, F - 0.088, 0.197, 0.088, 6), (ht, 0, F - 0.088, 0.187, 0.08, 6)], LO, seg=56),
         torno(nm + "_pulsador", [(0, 0), (0.024, 0), (0.024, 0.004), (0, 0.005)], CR, c=(0, F - 0.088, ht), seg=32)]
    return enmarcar(P, fr)


def grifo(nm, y, z, m, largo=0.12, alto=0.14):
    P = [cil(nm + "_grifo", (0, y, z), (0, y, z + alto), 0.014, m), cil(nm + "_grifo", (0, y + 0.005, z + alto - 0.012), (0, y - largo, z + alto - 0.022), 0.011, m), cil(nm + "_grifo", (0, y - largo + 0.012, z + alto - 0.02), (0, y - largo + 0.012, z + alto - 0.04), 0.009, m)]
    return P + [cil(nm + "_maneta", (0, y, z + alto), (0, y + 0.045, z + alto + 0.03), 0.006, m)]


def cuenco(nm, W, F, zb, zt, m, borde=0.025, e=4.0, fondo=0.03):
    """vaso hueco (lavabo, bañera): por fuera sube, dobla el borde y baja por dentro"""
    return loft(nm, [(zb, 0, 0, W * 0.93, F * 0.93, e), (zb + (zt - zb) * 0.5, 0, 0, W * 0.98, F * 0.98, e), (zt - 0.008, 0, 0, W, F, e), (zt, 0, 0, W - 0.006, F - 0.006, e), (zt, 0, 0, W - borde, F - borde, e), (zt - 0.012, 0, 0, W - borde - 0.008, F - borde - 0.008, e),
                     (zb + fondo + (zt - zb) * 0.3, 0, 0, (W - borde) * 0.90, (F - borde) * 0.90, e * 0.8), (zb + fondo + 0.012, 0, 0, (W - borde) * 0.78, (F - borde) * 0.76, e * 0.7), (zb + fondo, 0, 0, (W - borde) * 0.6, (F - borde) * 0.55, 2.5)], m, seg=72)


def lavabo_pro(o, ex, ey, z0, z1):
    """encastrado en su mueble (o["sobre"] = True: solo el seno y el grifo) o con pedestal"""
    nm = f"obj{o['id']}"; fr = o.get("frente", "y0"); W, F = medidas_frente(fr, ex, ey); CR = mat("cromo", (220, 220, 222), metal=1.0, rough=0.15); W = max(0.2, min(W, 0.45)); F = max(0.18, min(F, 0.26))
    LO = mat("acero_fregadero", (200, 200, 200), metal=1.0, rough=0.28) if o.get("estilo") == "fregadero" else loza()
    if o.get("seno"): LO = mat("seno_" + o["seno"], {"crema": (214, 203, 178), "blanca": (238, 237, 233), "negra": (46, 46, 48)}[o["seno"]], rough=0.12 if o["seno"] == "blanca" else 0.42, coat=0.5 if o["seno"] == "blanca" else 0.1)      # (30 dic) de piedra o de loza, no siempre de acero
    if o.get("encastrado"):                                                 # metido en el hueco de la encimera
        W, F = medidas_frente(fr, ex, ey)
        if o.get("senos") == 2:                                             # (26 dic) de dos senos, con su plancha alrededor
            w2 = W / 2 - 0.012; xm = W / 2 + 0.001; bo = w2 - 0.012; P = [caja(nm + "_plancha", *q, z1 - 0.001, z1 + 0.0045, LO, bev=0.0012) for q in ((-W - 0.014, W + 0.014, F - 0.020, F + 0.014), (-W - 0.014, W + 0.014, -F - 0.014, -F + 0.020), (-W - 0.014, -xm - bo, -F + 0.019, F - 0.019), (-xm + bo, xm - bo, -F + 0.019, F - 0.019), (xm + bo, W + 0.014, -F + 0.019, F - 0.019))]
            for s_ in (-1, 1): c_ = cuenco(f"{nm}_seno{s_}", w2, F - 0.010, z1 - 0.17, z1 + 0.003, LO, borde=0.016, e=7, fondo=0.012); c_.location.x = s_ * (W / 2 + 0.001); P += [c_, cil(nm + "_desague", (s_ * (W / 2 + 0.001), 0, z1 - 0.161), (s_ * (W / 2 + 0.001), 0, z1 - 0.1565), 0.045, CR, seg=32)]
            return enmarcar(P + grifo(nm, F + 0.045, z1, CR, largo=0.20, alto=0.24), fr)
        P = [cuenco(nm + "_seno", W + 0.012, F + 0.012, z1 - 0.18, z1 + 0.004, LO, borde=0.026, e=7, fondo=0.012), cil(nm + "_desague", (0, 0, z1 - 0.170), (0, 0, z1 - 0.1645), 0.045, CR, seg=32)]
        if o.get("escurridor"):                                             # (24 dic) la bandeja acanalada de al lado, del mismo acero
            l_, an = o["escurridor"]; x0, x1 = (W + 0.010, W + 0.010 + an) if l_ > 0 else (-W - 0.010 - an, -W - 0.010); P.append(caja(nm + "_escurridor", x0, x1, -F - 0.012, F + 0.012, z1 - 0.002, z1 + 0.0035, LO, bev=0.0015))
            for k in range(7): y = -F * 0.78 + 1.56 * F * k / 6; P.append(caja(nm + "_canal", x0 + 0.03, x1 - 0.03, y - 0.006, y + 0.006, z1 + 0.003, z1 + 0.0062, LO, bev=0.002))
        return enmarcar(P + grifo(nm, F + 0.045, z1, CR, largo=0.20, alto=0.24), fr)
    zt = max(0.80, min(z1, 0.95)); P = [cuenco(nm + "_seno", W, F, zt - (0.05 if o.get("sobre") else 0.15), zt + (0.05 if o.get("sobre") else 0), LO, borde=0.022)]
    zt += 0.05 if o.get("sobre") else 0; P += grifo(nm, F - 0.03, zt - 0.002, CR)
    if not o.get("sobre"): P.append(loft(nm + "_pedestal", [(0, 0, F * 0.25, 0.10, 0.09, 3), (0.06, 0, F * 0.25, 0.085, 0.075, 3), (0.5, 0, F * 0.25, 0.075, 0.07, 3), (zt - 0.13, 0, F * 0.2, 0.11, 0.10, 3)], LO))
    return enmarcar(P, fr)


def banera_pro(o, ex, ey, z0, z1):
    nm = f"obj{o['id']}"; LO = loza(); CR = mat("cromo", (220, 220, 222), metal=1.0, rough=0.15); fr = "y0" if ex >= ey else "x0"; W, F = medidas_frente(fr, ex, ey); zt = max(0.45, min(z1, 0.62))
    if o.get("estilo") == "ducha":
        V = mat("vidrio_mesa", (225, 238, 236), rough=0.02, transm=1.0); P = [cuenco(nm + "_plato", W, F, 0, 0.07, LO, borde=0.05, e=9, fondo=0.03), caja(nm + "_mampara", -W, W, -F, -F + 0.008, 0.07, 1.95, V), cil(nm + "_barra", (0, F - 0.05, 0.95), (0, F - 0.05, 2.05), 0.01, CR), cil(nm + "_rociador", (0, F - 0.25, 2.04), (0, F - 0.25, 2.055), 0.11, CR, seg=40), cil(nm + "_brazo", (0, F - 0.05, 2.05), (0, F - 0.25, 2.055), 0.009, CR)]
        return enmarcar(P, fr)
    P = [caja(nm + "_faldon", -W, W, -F, -F + 0.015, 0, zt - 0.03, LO, bev=0.003), cuenco(nm + "_vaso", W, F, 0.02, zt, LO, borde=0.06, e=9, fondo=0.10)]
    g = grifo(nm, 0, 0, CR, largo=0.14, alto=0.06); R = Matrix.Translation((-W + 0.03, 0, zt + 0.02)) @ Matrix.Rotation(math.pi / 2, 4, "Z"); bpy.context.view_layer.update()
    for q in g: q.matrix_world = R @ q.matrix_world
    return enmarcar(P + g, fr)


# ------------------------------------------------------------------ alfombra, cuadro
def alfombra_pro(o, ex, ey, z0, z1):
    nm = f"obj{o['id']}"; f = o.get("texturas", {}).get("arriba"); e = 0.012; r = 0.03; n = 48
    m = mat(nm + "_alf", o["color"], img=f, uv=True, rough=1.0, sheen=0.5, pbr="tela_cojin", pbr_tile=0.18, pbr_normal=1.0) if f else mat(nm + "_alf", o["color"], rough=1.0, sheen=0.5, pbr="tela_cojin", pbr_tile=0.18, pbr_normal=1.0)
    ob = loft(nm + "_alfombra", [(0.001, 0, 0, ex, ey, 24), (e * 0.7, 0, 0, ex, ey, 24), (e, 0, 0, ex - 0.006, ey - 0.006, 24)], m, seg=160); uvl = ob.data.uv_layers.new()
    for p in ob.data.polygons:
        for li in p.loop_indices: c = ob.data.vertices[ob.data.loops[li].vertex_index].co; uvl.data[li].uv = ((c.x + ex) / (2 * ex), (c.y + ey) / (2 * ey))
    return [ob]


def barras_de_cortina(O):
    """(25 dic) las cortinas de la misma ventana cuelgan de una sola barra: la pone la primera, de punta a punta, y las demás ninguna → o["barra"] = [desde, hasta] a lo largo de la suya, o False"""
    C = [o for o in O if o["tipo"] == "cortina"]; ya = set()
    for i, o in enumerate(C):
        if i in ya: continue
        b = o["caja"]; e = (math.cos(b["yaw"]), math.sin(b["yaw"])); T = [(-b["sx"] / 2, b["sx"] / 2)]; crece = True
        while crece:
            crece = False; a, z = min(t[0] for t in T), max(t[1] for t in T)
            for j, q in enumerate(C):
                c = q["caja"]; dx, dy = c["cx"] - b["cx"], c["cy"] - b["cy"]; u = dx * e[0] + dy * e[1]
                if j <= i or j in ya or abs(math.sin(c["yaw"] - b["yaw"])) > 0.1 or abs(-dx * e[1] + dy * e[0]) > 0.10 or abs(c["z1"] - b["z1"]) > 0.09 or max(a - u - c["sx"] / 2, u - c["sx"] / 2 - z) > 2.4: continue
                T.append((u - c["sx"] / 2, u + c["sx"] / 2)); ya.add(j); q["barra"] = False; crece = True
        o["barra"] = [min(t[0] for t in T) - 0.08, max(t[1] for t in T) + 0.08]


def visillo_mat(n, c):
    """(29 dic) un visillo deja ver la ventana: de frente pasa más de la mitad de la luz y en los pliegues, que se ven de canto, se va cerrando. Salía como una cortina gorda y tapaba la calle, las flores y el radiador"""
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new; sa, mx, tr, ad, df, tl, lw, rp = N("ShaderNodeOutputMaterial"), N("ShaderNodeMixShader"), N("ShaderNodeBsdfTransparent"), N("ShaderNodeMixShader"), N("ShaderNodeBsdfDiffuse"), N("ShaderNodeBsdfTranslucent"), N("ShaderNodeLayerWeight"), N("ShaderNodeMapRange")
    k = srgb(c); df.inputs[0].default_value = k; tl.inputs[0].default_value = k; ad.inputs[0].default_value = 0.22; L(df.outputs[0], ad.inputs[1]); L(tl.outputs[0], ad.inputs[2]); lw.inputs[0].default_value = 0.5; L(lw.outputs["Facing"], rp.inputs[0]); rp.inputs[1].default_value, rp.inputs[2].default_value, rp.inputs[3].default_value, rp.inputs[4].default_value = 0.0, 0.92, 0.34, 0.80
    L(rp.outputs[0], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(ad.outputs[0], mx.inputs[2]); L(mx.outputs[0], sa.inputs[0]); return m


def ondas_visillo(L, rnd):
    """(31 dic) las ondas de una tela fina: anchas y estrechas, unas hondas y otras casi planas, a tramos → [(sitio, ancho, hondo, deriva)]. Con pliegues iguales cada 6 cm parecía un estor de lamas"""
    W, u = [], -L / 2
    while u < L / 2:
        a = min(0.17, max(0.035, rnd.lognormvariate(math.log(0.056), 0.45))); W.append((u + a / 2, a, rnd.uniform(0.006, 0.014) if rnd.random() < 0.3 else rnd.uniform(0.018, 0.034), rnd.uniform(-0.035, 0.035))); u += a
    return W


def visillo_caido(o, nm, L, z0, z1, m, rnd):
    W = ondas_visillo(L, rnd); nx = max(24, int(L / 0.009)); nz = 18; fa = [rnd.uniform(0, 6.28) for _ in range(3)]; V, F = [], []
    for k in range(nz + 1):
        s = k / nz; ab = 1 - s                                                # 1 abajo, 0 arriba: arriba va fruncida menuda y abajo se abre
        for i in range(nx + 1):
            x = -L / 2 + L * i / nx; y = 0.0
            for c, a, h, d in W:
                t = (x - c - d * ab ** 1.4) / (a * (0.62 + 0.16 * ab))
                if abs(t) < 2.2: y += h * (0.55 + 0.45 * ab) * math.exp(-1.6 * t * t)
            y += 0.007 * math.sin(2 * math.pi * x / 0.55 + fa[0]) * (0.4 + 0.6 * ab) + 0.0035 * math.sin(2 * math.pi * x / 0.028 + fa[1]) * max(0.0, 1 - 6 * ab)
            V.append((x, -y, z0 + (z1 - z0) * s + (0.006 * math.sin(2 * math.pi * x / 0.23 + fa[2]) if k == 0 else 0.0)))
    n = nx + 1; F = [(k * n + i, k * n + i + 1, (k + 1) * n + i + 1, (k + 1) * n + i) for k in range(nz) for i in range(nx)]; P = [malla(nm + "_cortina", V, F, [m], suave=True)]; MD = mat(f"{nm}_dobladillo", o["color"], rough=0.95, sheen=0.3)
    P.append(malla(nm + "_dobladillo", [(x, y - 0.0015, z + h) for x, y, z in V[:n] for h in (0.0, 0.022)], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(nx)], [MD], suave=True)); x0, x1 = o.get("barra") or (-L / 2 - 0.06, L / 2 + 0.06)
    if not o.get("con_galeria") and o.get("barra") is not False: P.append(caja(nm + "_riel", x0, x1, -0.012, 0.012, z1 - 0.004, z1 + 0.016, mat("riel_blanco", (232, 231, 228), rough=0.4), bev=0.003))      # un visillo cuelga de su riel blanco, no de una barra oscura
    return P


def cortina_tela(o, ex, ey, z0, z1, H):
    """(24 dic) cortina de tela recogida: pliegues hondos (8-11 cm cada uno), fruncida arriba, algo más abierta abajo y con su barra, o colgada detrás de la galería"""
    nm = f"obj{o['id']}"; rnd = random.Random(17 + o["id"]); L = 2 * max(ex, ey); te = (o.get("texturas") or {}).get("tela_cortina"); tm = o.get("tela_m"); m = mat(f"{nm}_tela", o["color"], img=te, uv=True, rough=0.92, sheen=0.4, pbr="lino", pbr_tile=0.16, pbr_normal=0.4, ext="MIRROR") if te and tm else mat(f"{nm}_tela", o["color"], rough=0.92, sheen=0.5, pbr="lino", pbr_tile=0.16, pbr_normal=0.45)
    if o.get("visillo"): m = visillo_mat(f"{nm}_visillo", o["color"])
    uv_ = (lambda a, b: ((a * L - tm[0]) / tm[1], 1 - ((1 - b) * (z1 - z0) - tm[2]) / tm[3])) if te and tm else lambda a, b: (a, b)      # (25 dic) su dibujo, a su tamaño y contado desde arriba
    if o.get("visillo") and not o.get("recogida"): return visillo_caido(o, nm, L, z0, z1, m, rnd)
    n = max(2, round(L / (0.095 if not o.get("visillo") else 0.062))); an = [rnd.uniform(0.8, 1.2) for _ in range(n)]; an = [v * L / sum(an) for v in an]; pr = [rnd.uniform(0.036, 0.052) * (1 if not o.get("visillo") else 0.62) for _ in range(n)]; giro = [rnd.uniform(-0.25, 0.25) for _ in range(n)]
    re_ = o.get("recogida"); me = bpy.data.meshes.new(nm); bm = bmesh.new(); R = 14; nz = 26 if not re_ else 44; filas = []

    def aparta(x, y, z, s):                                                   # (25 dic) recogida con su alzapaños: a esa altura, junta contra su lado; por encima cae en curva y por debajo se vuelve a abrir
        st, q, la = re_["z"], re_["ancho"], re_["lado"] * L / 2; suave = lambda t: t * t * (3 - 2 * t)
        f = 1 - (1 - q) * suave(max(0.0, min(1.0, (1 - s) / (1 - st)))) ** 1.25 if s >= st else q + (min(1.0, max(0.62, 1.6 * q)) - q) * suave(min(1.0, (st - s) / st)) ** 0.8; d = abs(x - la) / L; c = math.exp(-((s - st) / 0.13) ** 2)
        return la + (x - la) * f, y * (1 + 0.55 * (1 - f)), z - 0.10 * L * d * c * (1 if s >= st else 0.4)
    for k in range(nz + 1):
        s_ = k / nz; z = z0 + (z1 - z0) * s_; f_ = []; u = -L / 2; ab = 1.0 + 0.05 * (1 - s_) ** 2; hondo = 0.62 + 0.38 * min(1.0, (1 - s_) * 5)
        for i in range(n):
            for j in range(R + (i == n - 1)):
                w = j / R; onda = math.sin(2 * math.pi * w); c = math.sin(math.pi * w)
                x = u + an[i] * (w + 0.17 * math.sin(4 * math.pi * w) * hondo) + giro[i] * 0.02 * c * (1 - s_) ** 1.5; y = -(pr[i] * onda * hondo + 0.008 * math.sin(3.1 * s_ + i) * c)
                f_.append(bm.verts.new((x * ab, y, z + (0.004 * math.sin(i * 1.7) if k == 0 else 0)) if not re_ else aparta(x, y, z, s_)))
            u += an[i]
        filas.append(f_)
    uv = bm.loops.layers.uv.new(); nx = len(filas[0]) - 1
    for k in range(nz):
        for j in range(nx):
            q = bm.faces.new((filas[k][j], filas[k][j + 1], filas[k + 1][j + 1], filas[k + 1][j]))
            for lo_, (a, b) in zip(q.loops, ((j, k), (j + 1, k), (j + 1, k + 1), (j, k + 1))): lo_[uv].uv = uv_(a / nx, b / nz)
    bm.to_mesh(me); bm.free(); ob = link(bpy.data.objects.new(nm + "_cortina", me)); me.materials.append(m); so = ob.modifiers.new("g", "SOLIDIFY"); so.thickness = 0.003; su = ob.modifiers.new("s", "SUBSURF"); su.levels = 1; su.render_levels = 1
    for p in me.polygons: p.use_smooth = True
    P = [ob]
    if re_:                                                                   # la banda de la misma tela, algo más alta por el lado del gancho
        zt = z0 + (z1 - z0) * re_["z"]; la = re_["lado"] * L / 2; rx, ry = 0.5 * re_["ancho"] * L + 0.012, 0.082; cx = la - re_["lado"] * 0.5 * re_["ancho"] * L; n_ = 40; V_, F_ = [], []; MB = mat(f"{nm}_banda", [int(0.94 * v) for v in o["color"]], rough=0.92, sheen=0.4, pbr="lino", pbr_tile=0.16, pbr_normal=0.45)
        for i in range(n_):
            a_ = 2 * math.pi * i / n_; x_, y_ = cx + rx * math.cos(a_), ry * math.sin(a_); zc_ = zt - 0.05 * L * 0.5 * re_["ancho"] + 0.055 * (x_ - cx) / rx * re_["lado"]
            for h_, r_ in ((-0.036, 0.985), (-0.030, 1.02), (0.030, 1.02), (0.036, 0.985)): V_.append((cx + (x_ - cx) * r_, y_ * r_, zc_ + h_))
        for i in range(n_): F_ += [(4 * i + j, 4 * ((i + 1) % n_) + j, 4 * ((i + 1) % n_) + j + 1, 4 * i + j + 1) for j in range(3)]
        b_ = malla(nm + "_banda", V_, F_, [MB], suave=True); so = b_.modifiers.new("g", "SOLIDIFY"); so.thickness = 0.004; P.append(b_)
    x0, x1 = o.get("barra") or (-L / 2 - 0.08, L / 2 + 0.08)
    if not o.get("con_galeria") and o.get("barra") is not False: BA = mat("barra_cortina", (92, 90, 88), metal=0.85, rough=0.32); P += [cil(nm + "_barra", (x0, 0, z1 + 0.015), (x1, 0, z1 + 0.015), 0.012, BA)] + [torno(f"{nm}_rem{k}", [(0, -0.022), (0.013, -0.018), (0.022, 0), (0.013, 0.018), (0, 0.022)], BA, c=(x, 0, z1 + 0.015)) for k, x in ((-1, x0 - 0.005), (1, x1 + 0.005))]
    return P


def galeria_tela(n, L, z0, z1, color, vuelo=0.17, tela=None):
    """la tabla forrada de tela que tapa el riel de las cortinas; en coordenadas de pared: x a lo largo, y negativa hacia dentro"""
    m, di = tela_con_dibujo("galeria_tela", color, tela, rough=0.92, sheen=0.4, pbr="lino", pbr_tile=0.16, pbr_normal=0.4)
    P = [caja(f"{n}_frente", -0.02, L + 0.02, -vuelo, -vuelo + 0.018, z0, z1, m, bev=0.004), caja(f"{n}_tapa", -0.02, L + 0.02, -vuelo, 0, z1 - 0.018, z1, m, bev=0.003), caja(f"{n}_vivo", -0.02, L + 0.02, -vuelo - 0.004, -vuelo + 0.002, z0, z0 + 0.012, m, bev=0.003)]
    return uv_de_pared(P, tela, z1) if di else P


def cuadro_pared(n, p, uv, m_marco, m_foto, e=0.02, an=0.02):
    """p: (origen, eje u, normal hacia dentro, ancho, z0, z1); la foto del cuadro con un marco fino de verdad"""
    a, eu, nor, W, z0, z1 = p; P = []

    def Q(u, d, z): return tuple(Vector((a[0] + eu[0] * u + nor[0] * d, a[1] + eu[1] * u + nor[1] * d, z)))
    u0, v0, u1, v1 = uv; P.append(malla(n + "_lamina", [Q(an, e * 0.55, z0 + an), Q(W - an, e * 0.55, z0 + an), Q(W - an, e * 0.55, z1 - an), Q(an, e * 0.55, z1 - an)], [(0, 1, 2, 3)], [m_foto], uvs=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)]))
    for (ua, ub, za, zb) in ((0, W, z0, z0 + an), (0, W, z1 - an, z1), (0, an, z0 + an, z1 - an), (W - an, W, z0 + an, z1 - an)):
        v = [Q(u, d, z) for z in (za, zb) for d in (0, e) for u in (ua, ub)]; ob = malla(n + "_marco", v, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], [m_marco])
        b = ob.modifiers.new("b", "BEVEL"); b.width = 0.002; b.segments = 2; P.append(ob)
    return P


MOLDURA = [(0, 0), (0, 0.80), (0.05, 0.95), (0.14, 1.0), (0.24, 0.94), (0.34, 0.76), (0.50, 0.58), (0.66, 0.50), (0.72, 0.52), (0.76, 0.62), (0.84, 0.64), (0.90, 0.56), (0.93, 0.42), (1.0, 0.36), (1.0, 0.18)]   # de fuera a dentro (parte del ancho, parte del grueso)
LISTON = [(0, 0), (0, 0.93), (0.07, 1.0), (0.93, 1.0), (1.0, 0.93), (1.0, 0.30)]


def cuadro_enmarcado(n, W, z0, z1, m_foto, m_marco=None, an=0.02, uv=(0, 0, 1, 1), lienzo=False):
    """(24 dic) el cuadro con su marco de verdad: ancho medido, moldura si es ancho y esquinas a inglete; o un lienzo con su canto. Coordenadas de pared: x a lo largo, y negativa hacia dentro"""
    P = []; H = z1 - z0; u0, v0, u1, v1 = uv
    if lienzo or m_marco is None:                                             # la tela da la vuelta al bastidor: el canto es del color del borde
        e = 0.022; b = 0.004; X = (0, b, W - b, W); Z = (z0, z0 + b, z1 - b, z1); vs, fs, uvs = [], [], []
        def cara(p, q): i = len(vs); vs.extend(p); uvs.extend(q); fs.append((i, i + 1, i + 2, i + 3))
        cara([(0, -e, z0), (W, -e, z0), (W, -e, z1), (0, -e, z1)], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]); d = 0.02
        for p, q in (([(0, 0, z0), (0, -e, z0), (0, -e, z1), (0, 0, z1)], [(d, 0), (d / 2, 0), (d / 2, 1), (d, 1)]), ([(W, -e, z0), (W, 0, z0), (W, 0, z1), (W, -e, z1)], [(1 - d / 2, 0), (1 - d, 0), (1 - d, 1), (1 - d / 2, 1)]),
                     ([(0, -e, z1), (W, -e, z1), (W, 0, z1), (0, 0, z1)], [(0, 1 - d / 2), (1, 1 - d / 2), (1, 1 - d), (0, 1 - d)]), ([(0, 0, z0), (W, 0, z0), (W, -e, z0), (0, -e, z0)], [(0, d), (1, d), (1, d / 2), (0, d / 2)])): cara(p, q)
        me = bpy.data.meshes.new(n); me.from_pydata(vs, [], fs); uvl = me.uv_layers.new()
        for f in me.polygons:
            for li in f.loop_indices: uvl.data[li].uv = uvs[me.loops[li].vertex_index]
        ob = link(bpy.data.objects.new(n + "_lienzo", me)); me.materials.append(m_foto); return [ob]
    gr = 0.022 if an < 0.03 else min(0.045, 0.02 + 0.35 * an); pf = LISTON if an < 0.03 else MOLDURA; vs, fs = [], []
    for t, h in pf:
        d = t * an; vs += [(d, -h * gr, z0 + d), (W - d, -h * gr, z0 + d), (W - d, -h * gr, z1 - d), (d, -h * gr, z1 - d)]
    for k in range(len(pf) - 1):
        for j in range(4): a, b = 4 * k + j, 4 * k + (j + 1) % 4; fs.append((a, b, b + 4, a + 4))
    me = bpy.data.meshes.new(n + "_marco"); me.from_pydata(vs, [], fs); ob = link(bpy.data.objects.new(n + "_marco", me)); me.materials.append(m_marco); P.append(ob)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if sum(f.normal.y * f.calc_area() for f in bm.faces) > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free(); dl = -pf[-1][1] * gr - 0.0005
    P.append(malla(n + "_lamina", [(an - 0.001, dl, z0 + an - 0.001), (W - an + 0.001, dl, z0 + an - 0.001), (W - an + 0.001, dl, z1 - an + 0.001), (an - 0.001, dl, z1 - an + 0.001)], [(0, 1, 2, 3)], [m_foto], uvs=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)])); return P


def espejo_curvo(n, W, z0, z1, m_marco, an=0.03):
    """(25 dic) espejo redondo u ovalado: aro con su canto redondeado y el cristal dentro. Coordenadas de pared: x a lo largo, y negativa hacia dentro"""
    a, b, cx, cz = W / 2, (z1 - z0) / 2, W / 2, (z0 + z1) / 2; N = 96; an = min(an, 0.4 * min(a, b)); gr = 0.018 + 0.25 * an; PF = ((0.0, 0.0), (0.0, 0.7), (0.12, 0.95), (0.35, 1.0), (0.75, 0.9), (0.94, 0.62), (1.0, 0.45)); vs, fs = [], []
    for t, h in PF:
        for k in range(N): g_ = 2 * math.pi * k / N; vs.append((cx + (a - t * an) * math.cos(g_), -h * gr, cz + (b - t * an) * math.sin(g_)))
    for j in range(len(PF) - 1):
        for k in range(N): fs.append((j * N + k, j * N + (k + 1) % N, (j + 1) * N + (k + 1) % N, (j + 1) * N + k))
    q = malla(n + "_aro", vs, fs, [m_marco], suave=True); bm = bmesh.new(); bm.from_mesh(q.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if sum(f.normal.y * f.calc_area() for f in bm.faces) > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(q.data); bm.free(); y = -0.42 * gr; vs = [(cx + (a - 0.97 * an) * math.cos(2 * math.pi * k / N), y, cz + (b - 0.97 * an) * math.sin(2 * math.pi * k / N)) for k in range(N)]
    return [q, malla(n + "_cristal", vs, [tuple(range(N))], [m_espejo()])]


def m_espejo(): return mat("espejo", (232, 236, 236), metal=1.0, rough=0.015)


def hoja_corredera(n, x0, x1, z0, z1, y, k, q):
    """(25 dic) una hoja de espejo de armario de correderas: perfil acanalado a los lados, travesaño fino arriba y abajo, y los carriles. Las impares, detrás"""
    c = q["color"]; v = max(70, min(200, sum(c) / 3)); AL = {"negro": lambda: mat("perfil_negro", (24, 24, 26), rough=0.35, coat=0.3), "blanco": lambda: mat("perfil_blanco", (236, 236, 233), rough=0.3, coat=0.3), "dorado": lambda: mat("perfil_dorado", (196, 158, 96), metal=1.0, rough=0.32)}.get(q["que"], lambda: mat(f"perfil_gris_{int(v) // 12}", (int(0.55 * v + 80),) * 2 + (int(0.55 * v + 83),), metal=0.92, rough=0.34))()
    p = q["ancho"]; s = 0.012 if k % 2 else 0.0; g = 0.022 if k else 0.0; a, b = x0 - g, x1; yf = y - 0.030 + 0.030 * (k % 2); e = 0.026; zc0, zc1 = z0 + 0.018, z1 - 0.045; P = []
    for xa, xb in ((a, a + p), (b - p, b)):
        P.append(caja(n + "_perfil", xa, xb, yf + 0.003, yf + e, zc0, zc1, AL, bev=0.002))
        for j in range(3): m = xa + p * (0.18 + 0.32 * j); P.append(caja(n + "_canal", m, m + 0.20 * p, yf, yf + 0.004, zc0 + 0.0005, zc1 - 0.0005, AL, bev=0.0015))
    P += [caja(n + "_travesano", a + p, b - p, yf + 0.004, yf + e - 0.002, zc0, zc0 + 0.034, AL, bev=0.002), caja(n + "_travesano", a + p, b - p, yf + 0.004, yf + e - 0.002, zc1 - 0.026, zc1, AL, bev=0.002)]
    ye = yf + 0.010; P.append(malla(n + "_luna", [(a + p - 0.002, ye, zc0 + 0.032), (b - p + 0.002, ye, zc0 + 0.032), (b - p + 0.002, ye, zc1 - 0.024), (a + p - 0.002, ye, zc1 - 0.024)], [(0, 1, 2, 3)], [m_espejo()]))
    P += [caja(n + "_carril", x0, x1, y - 0.034, y + 0.030, z0, z0 + 0.014, AL, bev=0.002), caja(n + "_guia", x0, x1, y - 0.038, y + 0.034, z1 - 0.050, z1, AL, bev=0.002)]; return P


def puertas_espejo(n, u0, u1, z1, hojas):
    """armario de correderas con hojas de espejo y perfil de aluminio (coordenadas de pared)"""
    AL = mat("perfil_aluminio", (188, 190, 192), metal=0.9, rough=0.3); ES = m_espejo(); L = u1 - u0; k = max(1, hojas if L / max(1, hojas) < 1.25 else round(L / 0.9)); P = [caja(f"{n}_riel_abajo", u0, u1, -0.075, 0, 0, 0.035, AL, bev=0.003), caja(f"{n}_riel_arriba", u0, u1, -0.08, 0, z1 - 0.045, z1, AL, bev=0.003)]; an = L / k + (0.03 if k > 1 else 0)
    for i in range(k):
        a = u0 + i * (L - an) / max(1, k - 1) if k > 1 else u0; b = a + an; y = -0.028 if i % 2 else -0.058; p = 0.022
        P += [caja(f"{n}_h{i}_a", a, a + p, y - 0.012, y + 0.012, 0.03, z1 - 0.04, AL, bev=0.003), caja(f"{n}_h{i}_b", b - p, b, y - 0.012, y + 0.012, 0.03, z1 - 0.04, AL, bev=0.003), caja(f"{n}_h{i}_c", a + p, b - p, y - 0.010, y + 0.010, 0.03, 0.075, AL, bev=0.002), caja(f"{n}_h{i}_d", a + p, b - p, y - 0.010, y + 0.010, z1 - 0.075, z1 - 0.04, AL, bev=0.002)]
        P.append(malla(f"{n}_h{i}_espejo", [(a + p, y - 0.004, 0.07), (b - p, y - 0.004, 0.07), (b - p, y - 0.004, z1 - 0.07), (a + p, y - 0.004, z1 - 0.07)], [(0, 1, 2, 3)], [ES]))
    return P


# ------------------------------------------------------------------ paredes con huecos, puertas, ventanas y rodapié
def pared_con_huecos(n, a, b, H, huecos, m):
    """la pared a→b como rejilla sin los huecos (u0, u1, z0, z1); mismas coordenadas de foto que la pared entera"""
    L = math.hypot(b[0] - a[0], b[1] - a[1]); eu = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    us = sorted({0.0, L} | {round(min(L, max(0, u)), 4) for h in huecos for u in h[:2]}); zs = sorted({0.0, H} | {round(min(H, max(0, z)), 4) for h in huecos for z in h[2:4]})
    vs, fs, uv = [], [], []
    for u0, u1 in zip(us, us[1:]):
        for z0, z1 in zip(zs, zs[1:]):
            um, zm = (u0 + u1) / 2, (z0 + z1) / 2
            if any(h[0] < um < h[1] and h[2] < zm < h[3] for h in huecos): continue
            k = len(vs)
            for u, z in ((u0, z0), (u1, z0), (u1, z1), (u0, z1)): vs.append((a[0] + eu[0] * u, a[1] + eu[1] * u, z)); uv.append((u / L, z / H))
            fs.append((k, k + 1, k + 2, k + 3))
    return malla(n, vs, fs, [m], uvs=uv)


def en_pared(piezas, a, b):
    """piezas hechas con x = a lo largo de la pared desde a, -y = hacia dentro de la habitación → a su sitio.
    Las paredes van en sentido horario: visto desde dentro, a queda a la izquierda"""
    bpy.context.view_layer.update(); ang = math.atan2(b[1] - a[1], b[0] - a[0]); M = Matrix.Translation((a[0], a[1], 0)) @ Matrix.Rotation(ang, 4, "Z")
    for p in piezas: p.matrix_world = M @ p.matrix_world
    return piezas


def ventana_pro(n, u0, u1, z0, z1, H, hojas=None):
    """marco, hojas con cristal, vierteaguas y la luz de fuera entrando"""
    BL = mat("pvc_ventana", (238, 238, 235), rough=0.3, coat=0.2); V = mat("vidrio_ventana", (245, 250, 250), rough=0.0, transm=1.0); CR = mat("tirador_metal", (186, 184, 180), metal=1.0, rough=0.28); RE = mat("rebaje", (232, 230, 226), rough=0.85)
    f = 0.16; m = 0.055; W = u1 - u0; P = []; k = hojas or max(1, min(4, round(W / 0.75)))      # f = grueso del muro que se ve
    for q in ((u0, u1, z0 - 0.02, z0), (u0, u1, z1, z1 + 0.02), (u0 - 0.02, u0, z0, z1), (u1, u1 + 0.02, z0, z1)): P.append(caja(n + "_rebaje", q[0], q[1], -0.0005, f, q[2], q[3], RE))
    y0, y1 = f - 0.07, f
    for q in ((u0, u1, z0, z0 + m), (u0, u1, z1 - m, z1), (u0, u0 + m, z0 + m, z1 - m), (u1 - m, u1, z0 + m, z1 - m)): P.append(caja(n + "_marco", q[0], q[1], y0, y1, q[2], q[3], BL, bev=0.004))
    a0, a1 = u0 + m, u1 - m; h = 0.045
    for i in range(k):
        x0, x1 = a0 + (a1 - a0) * i / k, a0 + (a1 - a0) * (i + 1) / k; zb, zt = z0 + m, z1 - m
        for q in ((x0, x1, zb, zb + h), (x0, x1, zt - h, zt), (x0, x0 + h, zb + h, zt - h), (x1 - h, x1, zb + h, zt - h)): P.append(caja(n + "_hoja", q[0], q[1], y0 - 0.012, y1 - 0.02, q[2], q[3], BL, bev=0.004))
        P.append(caja(n + "_cristal", x0 + h, x1 - h, y0 + 0.012, y0 + 0.018, zb + h, zt - h, V))
        if i % 2 == 0: xm = x1 - h / 2 if i < k - 1 or k == 1 else x0 + h / 2; zm = min(max((zb + zt) / 2, zb + 0.2), 1.25); P += [cil(n + "_manilla", (xm, y0 - 0.012, zm), (xm, y0 - 0.045, zm), 0.009, CR), cil(n + "_manilla", (xm, y0 - 0.045, zm + 0.008), (xm, y0 - 0.045, zm - 0.10), 0.008, CR)]
    if z0 > 0.3: P.append(caja(n + "_repisa", u0 - 0.04, u1 + 0.04, -0.035, y0, z0 - 0.02, z0 + 0.002, RE, bev=0.004))
    return P


def perfil_plafon(q, filas, base=0.0):
    """[(cuánto hacia dentro, a qué hondura)…] de la moldura de un plafón. La de seis plafones los lleva resaltados en el centro; la de cuatro y la de los años treinta, hundidos y lisos"""
    if filas != 3: return [(d, base + y) for d, y in ((0.0, 0.0), (0.004, -0.0025), (0.010, 0.0005), (0.017, 0.0095))]
    r_ = min(0.045, 0.22 * min(q[1] - q[0], q[3] - q[2])); return [(d, base + y) for d, y in ((0.0, 0.0), (0.004, -0.0025), (0.009, 0.0), (0.016, 0.009), (r_, 0.0095), (r_ + 0.016, 0.0035))]


def anillos(n, q, pasos, m, fondo=True, vuelta=False):
    """moldura alrededor de un rectángulo (x0, x1, z0, z1): pasos = [(cuánto hacia dentro, y)…]; por el centro, un tablero liso a la altura del último paso"""
    V, C_ = [], []
    for d, y in pasos: V += [(q[0] + d, y, q[2] + d), (q[1] - d, y, q[2] + d), (q[1] - d, y, q[3] - d), (q[0] + d, y, q[3] - d)]
    for k in range(len(pasos) - 1):
        for i in range(4): j = (i + 1) % 4; C_.append((4 * k + i, 4 * k + j, 4 * k + 4 + j, 4 * k + 4 + i))
    if fondo: k = 4 * (len(pasos) - 1); C_.append((k, k + 1, k + 2, k + 3))
    return malla(n, V, [c[::-1] for c in C_] if vuelta else C_, [m])


def hoja_con_huecos(n, x0, x1, z0, z1, H_, m, y0=0.004, y1=0.044):
    """la hoja de una puerta con sus huecos (cristales o plafones): los listones que quedan entre ellos, a su ancho de verdad"""
    X = sorted({x0, x1, *(v for q in H_ for v in q[:2])}); Z = sorted({z0, z1, *(v for q in H_ for v in q[2:])}); P = []; hay = lambda x, z: any(q[0] < x < q[1] and q[2] < z < q[3] for q in H_)
    for a, b in zip(Z, Z[1:]):                                                # por franjas: lo que está entero de lado a lado va en una sola pieza
        if b - a < 1e-4: continue
        t0 = None
        for c, d in zip(X, X[1:]):
            ll = not hay((c + d) / 2, (a + b) / 2)
            if ll and t0 is None: t0 = c
            if t0 is not None and (not ll or d == X[-1]): P.append(caja(n + "_hoja", t0, d if ll else c, y0, y1, a, b, m)); t0 = None
    return P


def puerta_pro(n, u0, u1, zt, color, estilo=None, man=None, cris=None, plaf=None, foto=None, cerco=None, hoja=None):
    """hoja con marco y tapetas, manilla y su sombra bajo la hoja. (24 dic) lisa, de plafones, con cristales arriba («media») o toda de cristal, y la manilla en su lado.
    (25 dic) cris y plaf: sus cristales y sus plafones de verdad [[u0, u1, z0, z1]] desde su esquina; foto: la puerta de frente, para ver lo que se ve por los cristales. «lamas»: de persiana"""
    c = color; M = acabado(n + "_hoja", c); MC = M if not cerco or _dif(cerco, c) < 26 else mat("carpinteria", tuple(cerco), rough=0.3) if sum(cerco[:3]) > 675 else acabado(n + "_cerco", tuple(cerco)); CR = mat("tirador_metal", (186, 184, 180), metal=1.0, rough=0.28); OS = mat("junta", (28, 26, 24), rough=0.9); t = 0.07; P = []
    ti, td = 0.0 if hoja == "der" else t, 0.0 if hoja == "izq" else t         # (30 dic) en la doble, por el lado de la otra hoja no hay ni tapeta ni cerco
    for q in ([] if hoja == "der" else [(u0 - t, u0 + 0.002, 0, zt)]) + ([] if hoja == "izq" else [(u1 - 0.002, u1 + t, 0, zt)]) + [(u0 - ti, u1 + td, zt - 0.002, zt + t)]: P.append(caja(n + "_tapeta", q[0], q[1], -0.014, 0.0, q[2], q[3], MC, bev=0.003))
    P.append(caja(n + "_hueco", u0 - 0.05, u1 + 0.05, 0.05, 0.055, -0.02, zt + 0.05, OS))
    for q in ([] if hoja == "der" else [(u0 - 0.03, u0 + 0.0005, 0, zt)]) + ([] if hoja == "izq" else [(u1 - 0.0005, u1 + 0.03, 0, zt)]) + [(u0 - 0.43 * ti, u1 + 0.43 * td, zt - 0.0005, zt + 0.03)]: P.append(caja(n + "_cerco", q[0], q[1], 0.0005, 0.052, q[2], q[3], MC))
    x0, x1, z0, z1 = u0 + 0.003, u1 - 0.003, 0.008, zt - 0.003; al = z1 - z0; g = 0.02; m_ = 0.11
    def moldura(q):
        for r in ((q[0], q[1], q[2], q[2] + g), (q[0], q[1], q[3] - g, q[3]), (q[0], q[0] + g, q[2] + g, q[3] - g), (q[1] - g, q[1], q[2] + g, q[3] - g)): P.append(caja(n + "_moldura", r[0], r[1], -0.004, 0.006, r[2], r[3], M, bev=0.004))
    lim = lambda q: (max(x0 + 0.03, u0 + q[0]), min(x1 - 0.03, u0 + q[1]), max(z0 + 0.03, q[2]), min(z1 - 0.03, q[3])); cr_, pl_ = [lim(q) for q in cris or []], [lim(q) for q in plaf or []]; cr_, pl_ = ([q for q in L if q[1] - q[0] > 0.05 and q[3] - q[2] > 0.05] for L in (cr_, pl_))
    if estilo == "lamas":                                                     # dos paños de lamas inclinadas, con su travesaño en medio
        HU = [(x0 + 0.085, x1 - 0.085, z0 + a * al, z0 + b * al) for a, b in ((0.09, 0.47), (0.53, 0.94))]; P += hoja_con_huecos(n, x0, x1, z0, z1, HU, M)
        for a, b, c_, d in HU:
            V, C_ = [], []; z = c_ - 0.02
            while z < d + 0.005: k = len(V); V += [(a - 0.004, y_, z_) for y_, z_ in ((0.009, z), (0.009, z + 0.007), (0.039, z + 0.041), (0.039, z + 0.034))] + [(b + 0.004, y_, z_) for y_, z_ in ((0.009, z), (0.009, z + 0.007), (0.039, z + 0.041), (0.039, z + 0.034))]; C_ += [(k, k + 4, k + 5, k + 1), (k + 1, k + 5, k + 6, k + 2), (k + 3, k + 2, k + 6, k + 7), (k, k + 3, k + 7, k + 4)]; z += 0.034
            P.append(malla(n + "_lamas", V, C_, [M])); P.append(malla(n + "_marcolamas", [(a, 0.0415, c_), (b, 0.0415, c_), (b, 0.0415, d), (a, 0.0415, d)], [(0, 1, 2, 3)], [OS]))
    elif cr_ or pl_ and estilo not in ("lisa", "media", "cristalera"):
        P += hoja_con_huecos(n, x0, x1, z0, z1, cr_ + pl_, M)
        for k, q in enumerate(cr_):
            P.append(anillos(f"{n}_junquillo", q, [(0.0, 0.004), (0.004, 0.001), (0.010, 0.004), (0.014, 0.016)], M, fondo=False)); d = 0.013; a, b, c_, e = q[0] + d, q[1] - d, q[2] + d, q[3] - d
            if foto: P.append(malla(f"{n}_vidrio{k}", [(a, 0.0155, c_), (b, 0.0155, c_), (b, 0.0155, e), (a, 0.0155, e)], [(0, 1, 2, 3)], [mat(n + "_tras_cristal", (200, 204, 200), img=foto, uv=True, rough=0.05, coat=1.0)], uvs=[((x - u0) / (u1 - u0), z / zt) for x, z in ((a, c_), (b, c_), (b, e), (a, e))]))
            else: P.append(caja(f"{n}_vidrio", a, b, 0.0155, 0.021, c_, e, mat("cristal_puerta", (222, 230, 230), rough=0.38, transm=0.55, emit=0.35)))
        fi_ = len({round(q[2], 2) for q in pl_}) + (1 if cr_ else 0)
        for q in pl_: P.append(anillos(f"{n}_plafon", q, perfil_plafon(q, fi_, 0.004), M))
    elif estilo in ("media", "cristalera"):                                   # bastidor alrededor de los cristales
        VI = mat("cristal_puerta", (222, 230, 230), rough=0.38, transm=0.55, emit=0.35); zc = z0 + (0.46 * al if estilo == "media" else 0.10); xm_ = (x0 + x1) / 2; HU = [(x0 + m_, xm_ - 0.035), (xm_ + 0.035, x1 - m_)] if estilo == "media" and x1 - x0 > 0.62 else [(x0 + m_, x1 - m_)]
        for q in [(x0, x1, z0, zc), (x0, x1, z1 - m_, z1), (x0, x0 + m_, zc, z1 - m_), (x1 - m_, x1, zc, z1 - m_)] + ([(xm_ - 0.035, xm_ + 0.035, zc, z1 - m_)] if len(HU) == 2 else []): P.append(caja(n + "_hoja", q[0], q[1], 0.004, 0.044, q[2], q[3], M, bev=0.0015))
        for a, b in HU: P.append(caja(n + "_vidrio", a, b, 0.020, 0.026, zc, z1 - m_, VI)); moldura((a - 0.004, b + 0.004, zc - 0.004, z1 - m_ + 0.004))
        if estilo == "media": [moldura((a, b, z0 + 0.13, zc - 0.12)) for a, b in HU]
    else:
        P.append(caja(n + "_hoja", x0, x1, 0.004, 0.044, z0, z1, M, bev=0.0015))
        if estilo != "lisa": [moldura((x0 + 0.12, x1 - 0.12, z0 + al * a, z0 + al * b)) for a, b in ((0.10, 0.42), (0.50, 0.94))]      # dos plafones con moldura
    man = man or {}; dr = man.get("lado", 1)
    if man.get("tipo") == "asa":                                              # (30 dic) el asa de pie de las puertas dobles
        ca = man.get("color") or (150, 120, 70); xa = x1 - 0.055 if dr else x0 + 0.055; za, ha = min(1.25, max(0.8, man.get("z", 1.0))), man.get("alto", 0.18) / 2; AS = mat(n + "_asa", tuple(ca), metal=1.0, rough=0.32); P.append(_tubo(n + "_asa", [(xa, 0.004, za - ha), (xa, -0.020, za - ha * 0.96), (xa, -0.040, za - ha * 0.72), (xa, -0.044, za), (xa, -0.040, za + ha * 0.72), (xa, -0.020, za + ha * 0.96), (xa, 0.004, za + ha)], 0.0085, AS, cerrado=False, seg=16)); P += [caja(n + "_asa", xa - 0.013, xa + 0.013, -0.003, 0.005, z_ - 0.020, z_ + 0.020, AS, bev=0.002) for z_ in (za - ha, za + ha)]; return P
    zm = min(1.15, max(0.9, man.get("z", 1.02))); xm = x1 - 0.07 if dr else x0 + 0.07; s = -1 if dr else 1; P.append(cil(n + "_roseta", (xm, 0.004, zm), (xm, -0.006, zm), 0.026, CR, seg=32))
    if man.get("tipo") == "pomo": q = torno(n + "_pomo", [(0, 0), (0.012, 0), (0.012, 0.022), (0.026, 0.034), (0.029, 0.048), (0.020, 0.060), (0, 0.063)], CR, seg=32); q.rotation_euler = (math.pi / 2, 0, 0); q.location = (xm, 0.0, zm); P.append(q)
    else: P += [cil(n + "_manilla", (xm, -0.004, zm), (xm, -0.05, zm), 0.009, CR), cil(n + "_manilla", (xm - s * 0.006, -0.048, zm), (xm + s * 0.12, -0.048, zm), 0.009, CR)]
    return P


def rodapie(n, L, huecos, m, h=0.08, g=0.014):
    """tramos a lo largo de la pared, cortados en las puertas"""
    cortes = sorted((max(0, u0 - 0.07), min(L, u1 + 0.07)) for u0, u1, z0, z1 in huecos if z0 < 0.05); P = []; x = 0.0
    for a, b in cortes + [(L, L)]:
        if a - x > 0.02:
            P.append(caja(n, x, a, -g, 0.0, 0.0, h, m, bev=0.003))
            if h > 0.13: P += [caja(n, x, a, -g - 0.008, 0.0, 0.0, h * 0.55, m, bev=0.004), caja(n, x, a, -g - 0.006, 0.0, h - 0.022, h - 0.004, m, bev=0.005)]   # los altos llevan molduras
        x = max(x, b)
    return P


def rodapie_alto(n, L, huecos, z0, H, m, mol):
    """franja alta de otro color (cortada en ventanas) y su moldura"""
    P = []; x = 0.0
    for a, b, za, zb in sorted((max(0, h[0]), min(L, h[1]), h[2], h[3]) for h in huecos) + [(L, L, 0, 0)]:
        if a - x > 0.02: P += [caja(n, x, a, -0.003, 0.0, z0, H, m), caja(n + "_moldura", x, a, -0.022, 0.0, z0 - 0.025, z0 + 0.01, mol, bev=0.006)]
        if b > a and zb < H - 0.02: P.append(caja(n, a, b, -0.003, 0.0, zb, H, m))
        x = max(x, b)
    return P


def moldura_pared(n, L, huecos, z, alto, m, tipo="alta", H=2.6):
    """(24 dic) listón con su perfil a una altura de la pared (cortado en puertas y ventanas), o la escayola en curva del rincón con el techo"""
    if tipo == "techo": h = min(0.16, max(0.05, H - z + alto / 2)); PF = [(0, -h), (-0.010, -h), (-0.014, -0.90 * h)] + [(-0.014 - (0.86 * h - 0.014) * (1 - math.cos(a)), -0.90 * h + (0.90 * h - 0.012) * math.sin(a)) for a in [math.pi / 2 * i / 7 for i in range(1, 8)]] + [(-h, -0.010), (-h, 0), (0, 0)]; z = H - 0.0005
    elif tipo == "lisa": a = alto / 2; PF = [(0, -a), (-0.003, -a), (-0.0045, -a + 0.0015), (-0.0045, a - 0.0015), (-0.003, a), (0, a)]
    else: a = alto / 2; PF = [(0, -a), (-0.008, -a), (-0.011, -0.55 * a), (-0.017, -0.35 * a), (-0.024, 0.10 * a), (-0.024, 0.42 * a), (-0.018, 0.70 * a), (-0.010, a), (0, a)]
    P = []; x = 0.0
    for u0, u1 in sorted((max(0, h_[0] - 0.05), min(L, h_[1] + 0.05)) for h_ in huecos if h_[2] - 0.04 < (z if tipo != "techo" else H - 0.05) < h_[3] + 0.04) + [(L, L)]:
        if u0 - x > 0.03:
            k = len(PF); V = [(q, y, z + t) for q in (x, u0) for y, t in PF]; P.append(malla(n, V, [(i, i + 1, k + i + 1, k + i) for i in range(k - 1)] + [tuple(range(k))[::-1], tuple(range(k, 2 * k))], [m]))
        x = max(x, u1)
    return P


def sofa_recto(o, ex, ey, z0, z1):
    """(24 dic) sofá o sillón de una pieza: faldón, brazos, respaldo con su armazón y un cojín de respaldo por plaza; los cojines del asiento se parten donde se parten en la foto"""
    nm = f"obj{o['id']}"; cols = o.get("colores") or [o["color"]]; te = o.get("tela"); TELA = piel(f"{nm}_piel", cols[0], brillo=o.get("brillo", 0.4)) if o.get("material") == "piel" else mat(f"{nm}_tela", cols[0], img=te["img"], tile=(te["m"], te["m"]), rough=0.9, sheen=0.5, tint=tinte_lineal(cols[0], te["color"], 1.0), pbr="tela_sofa", pbr_tile=0.35, pbr_normal=0.6) if te else mat(f"{nm}_tela", cols[0], rough=0.9, sheen=0.6, pbr="tela_sofa", pbr_color=True, pbr_tile=0.35, pbr_normal=0.8)
    d = o.get("sofa") or {}; sgn = o.get("respaldo", 1); fondo = 2 * ey; L = 2 * ex; alto = z1 - z0; yf = ey if sgn > 0 else -ey; Y = lambda a, b: (yf - b, yf - a) if sgn > 0 else (yf + a, yf + b)
    zb = z0 + min(0.20, max(0.05, d.get("z_faldon", 0.07))); zs = z0 + min(0.36, max(zb - z0 + 0.10, d.get("z_asiento", min(0.30, alto * 0.33)))); z_c = min(z0 + 0.54, max(z0 + 0.40, zs + 0.155)); za = z0 + d["alto_asiento"] if d.get("alto_asiento") else z_c; zs = min(zs, za - 0.12); z1 = max(z1, za + 0.22); ab = 0.20 if L > 1.5 else 0.16 if L > 1.05 else 0.12; ha = z0 + max(za - z0 + 0.05, min(z1 - z0 - 0.04, d["alto_brazo"])) if d.get("alto_brazo") else min(z1 - 0.06, max(z_c + 0.17, za + 0.05)); P = []
    P.append(blando_pro(f"{nm}_faldon", -ex + 0.015, ex - 0.015, *Y(0.02, fondo - 0.03), zb, zs + 0.01, TELA, 0.022, 0.002)); P.append(blando_pro(f"{nm}_armazon", -ex + 0.03, ex - 0.03, *Y(0.0, 0.15), zb + 0.02, z1 - 0.045, TELA, 0.055, 0.003))
    for sx in (-1, 1): P.append(blando_pro(f"{nm}_brazo", *sorted((sx * ex, sx * (ex - ab))), *Y(0.03, fondo - 0.045), zb + 0.01, ha, TELA, 0.06, 0.004, 0.05))
    J = d.get("juntas"); nn = d.get("plazas") or max(1, round((L - 2 * ab) / 0.68)); C = [-ex + ab] + [min(ex - ab - 0.3, max(-ex + ab + 0.3, -ex + L * u)) for u in J] + [ex - ab] if J else [-ex + ab + (L - 2 * ab) * k / nn for k in range(nn + 1)]
    for k in range(len(C) - 1):
        a, b = C[k] + 0.004, C[k + 1] - 0.004; P.append(blando_pro(f"{nm}_asiento{k}", a, b, *Y(0.20, fondo - 0.005), zs, za, TELA, 0.055, 0.006, 0.09)); r_ = blando_pro(f"{nm}_respaldo{k}", a + 0.004, b - 0.004, *Y(0.10, 0.315), za - 0.03, z1, TELA, 0.085, 0.010, 0.16); r_.rotation_euler = (math.radians(-8 * sgn), 0, 0); P.append(r_)
    xa, xb, prof_r = -ex, ex, 0.26; rnd = random.Random(o["id"]); Q = o.get("cojines")
    if Q is None: Q = [dict(u=u_, w=0.42, color=cols[1 + i % max(1, len(cols) - 1)] if len(cols) > 1 else cols[0]) for i, u_ in enumerate((-ex + ab + 0.24, ex - ab - 0.24) if L > 1.5 else (0.0,))]
    P += cojines_apoyados(nm, o, Q, xa + ab, xb - ab, Y, prof_r + 0.12, za, sgn, rnd)
    MA = acabado(nm + "_patas", d["color_patas"]) if d.get("color_patas") else mat("pata_sofa", (78, 52, 34), rough=0.4, coat=0.2); hp = zb - z0; r = 0.028 if hp > 0.1 else 0.024
    for x in ((-1, 0, 1) if L > 2.1 else (-1, 1)):
        for y in (-1, 1): X_, Y_ = x * (ex - 0.10), y * (ey - 0.10); P.append(torno(f"{nm}_pata", [(0, hp + 0.02), (r, hp + 0.02), (r, hp * 0.86), (r * 0.72, hp * 0.72), (r * 0.95, hp * 0.55), (r * 0.9, hp * 0.32), (r * 0.55, hp * 0.1), (r * 0.62, 0.0), (0, 0.0)], MA, c=(X_, Y_, z0), seg=20) if hp > 0.1 else cil(f"{nm}_pata", (X_, Y_, zb + 0.01), (x * (ex - 0.09), y * (ey - 0.09), z0), 0.022, MA, r1=0.014))
    return P


def sofa_segun(o, ex, ey, z0, z1):
    """el sofá de siempre, con cojines que se hinchan y se apoyan de verdad y patas de madera a la vista"""
    if o.get("sin_respaldo"): return puf(o, ex, ey, z0, z1)                   # (29 dic) la pieza baja de un sofá modular
    if o.get("sillon_clase") in SILLONES and ex < 0.62: return SILLONES[o["sillon_clase"]](o, ex, ey, z0, z1)      # (24 dic) una butaca no es un sofá corto (modelos_sillones.py)
    if len(o.get("partes") or []) < 2 and ey > 0.28: return (sofa_estilo if o.get("sofa_estilo") else sofa_recto)(o, ex, ey, z0, z1)      # (24 dic) con el estilo que se ve (modelos_sofas.py)
    if len(o.get("partes") or []) == 2 and o.get("sofa_estilo"):              # (24 dic) sofá con chaise longue, con el estilo que se ve
        p, c = o["partes"]; xa, xb = min(p[0], c[0]), max(p[1], c[1]); m, h = (xa + xb) / 2, (p[2] + p[3]) / 2; P = sofa_estilo(dict(o, chaise=(c[0] - m, c[1] - m, (c[3] - c[2]) - (p[3] - p[2]))), (xb - xa) / 2, (p[3] - p[2]) / 2, z0, z1); bpy.context.view_layer.update(); T_ = Matrix.Translation((m, h, 0))
        for q in P: q.matrix_world = T_ @ q.matrix_world
        return P
    P = sofa_pro(o, ex, ey, z0, z1); out = []; nm = f"obj{o['id']}"; n = 0
    bpy.context.view_layer.update()
    for p in P:
        if "_cojin" not in p.name or p.get("puesto"): out.append(p); continue      # (los de las fotos ya están en su sitio)
        c = p.matrix_world.translation.copy(); r = p.rotation_euler.copy(); m = p.data.materials[0]; real = p.get("lado"); bpy.data.objects.remove(p); n += 1
        lado = real or (0.44 if n % 2 else 0.40); a = almohada(f"{nm}_cojin{n}", lado, lado, 0.15, m, semilla=o["id"] * 13 + n); sg = o.get("respaldo", 1)
        a.rotation_euler = (math.radians(90) + r[0], r[1], r[2]); a.location = (c.x, c.y - 0.03 * sg, c.z); out.append(a)
    MA = mat("pata_sofa", (78, 52, 34), rough=0.4, coat=0.2)
    for sx in (-1, 1):
        for sy in (-1, 1): out.append(cil(nm + "_pata", (sx * (ex - 0.09), sy * (ey - 0.09), z0 + 0.06), (sx * (ex - 0.08), sy * (ey - 0.08), z0), 0.022, MA, r1=0.014))
    return out


def _luz(nm, x, y, z, vatios, color=(1.0, 0.88, 0.72), r=0.05):
    ld = bpy.data.lights.new(nm + "_bombilla", "POINT"); ld.energy = 0.0 if APAGADA[0] else vatios; ld.shadow_soft_size = r; ld.color = color; l_ = link(bpy.data.objects.new(nm + "_bombilla", ld)); l_.location = (x, y, z); l_.visible_glossy = False; l_.hide_render = bool(APAGADA[0]); return l_      # (26 dic) la bombilla ya se refleja con su forma: la luz, además, ponía un redondel blanco en la mesa barnizada


def esferas(n, puntos, r, m, seg=10):
    """muchas bolitas (cuentas de cristal) en una sola malla"""
    vs, fs = [], []; U, V_ = seg, max(4, seg // 2)
    for x, y, z, k in puntos:
        i0 = len(vs); q = r * k; vs.append((x, y, z + q)); vs.append((x, y, z - q))
        for j in range(1, V_):
            t = math.pi * j / V_
            for i in range(U): a = 2 * math.pi * i / U; vs.append((x + q * math.sin(t) * math.cos(a), y + q * math.sin(t) * math.sin(a), z + q * math.cos(t)))
        F = lambda j, i: i0 + 2 + (j - 1) * U + i % U
        for i in range(U): fs += [(i0, F(1, i), F(1, i + 1)), (i0 + 1, F(V_ - 1, i + 1), F(V_ - 1, i))]
        for j in range(1, V_ - 1):
            for i in range(U): fs.append((F(j, i), F(j + 1, i), F(j + 1, i + 1), F(j, i + 1)))
    return malla(n, vs, fs, [m], suave=True)


def lampara_segun(o, ex, ey, z0, z1):
    """lámpara de pie o de mesa: base, mástil (metal, cuentas de cristal, madera o cerámica) y pantalla de tela con su luz dentro"""
    nm = f"obj{o['id']}"; zb = float(o.get("base", 0.0)); alto = max(0.32, z1 - zb); mesa = zb > 0.2 or alto < 0.8; cu = o.get("cuerpo", "metal")
    r = min(0.23 if mesa else 0.26, max(0.12, min(ex, ey) if min(ex, ey) > 0.08 else max(ex, ey) * 0.7)); hp = min(0.32, alto * (0.42 if mesa else 0.22)); c = o.get("color", (236, 230, 220))
    if cu == "tripode" and not mesa: r, hp = min(0.24, max(0.13, 0.80 * r)), min(0.26, 0.17 * alto)      # lo ancho del recuadro son las patas abiertas, no la pantalla
    ME = mat("metal_lampara", (190, 184, 174), metal=1.0, rough=0.22); NO_ = globals().get("NOCHE", False) and sum(c) > 480; PT = mat(f"{nm}_pantalla", (255, 220, 164) if NO_ else c, emit=1.9 if NO_ else 0.9 if sum(c) > 480 else 0.25, rough=0.85); z = zb + alto - hp; rb = r * (0.62 if mesa else 0.52); k = alto - hp - 0.03
    VI = mat("cristal_lampara", (236, 242, 242), rough=0.02, transm=1.0); CP = mat(nm + "_cuerpo", o.get("color_cuerpo", (226, 222, 214)), rough=0.25, coat=0.5) if cu == "ceramica" else acabado(nm + "_cuerpo_mad", o.get("color_cuerpo", (150, 108, 70)), madera=True) if cu == "madera" else ME
    if cu == "tripode":                                                       # (24 dic) tres patas de madera que se abren desde su cabezal
        MP = acabado(nm + "_patas_mad", o.get("color_cuerpo", (168, 128, 88)), madera=True); zt = zb + max(0.35 * alto, k - 0.06); ab = min(0.30, max(0.12, 0.24 * alto)); P = [torno(nm + "_cabezal", [(0, 0), (0.034, 0), (0.040, 0.05), (0.018, 0.07), (0, 0.07)], mat("negro_lampara", (30, 30, 32), rough=0.4), c=(0, 0, zt - 0.03), seg=28), cil(nm + "_mastil", (0, 0, zt), (0, 0, z + hp * 0.5), 0.008, ME)]
        for i in range(3): a = 2 * math.pi * i / 3 + 0.5; P.append(cil(nm + "_pata", (0.026 * math.cos(a), 0.026 * math.sin(a), zt + 0.01), (ab * math.cos(a), ab * math.sin(a), zb), 0.014, MP, r1=0.011))
    else: P = [torno(nm + "_base", [(0, 0), (rb, 0), (rb, 0.012), (rb * 0.82, 0.022), (0.012, 0.03)], ME if cu != "madera" else CP, c=(0, 0, zb), seg=40), cil(nm + "_mastil", (0, 0, zb + 0.02), (0, 0, z + hp * 0.5), 0.007 if cu == "cristal" or mesa else 0.012, ME if cu != "madera" else CP)]
    if cu == "tripode": pass
    elif mesa: P.append(torno(nm + "_cuerpo", [(0.016, 0.0), (0.040, k * 0.10), (0.030, k * 0.30), (0.052, k * 0.72), (0.030, k * 0.86), (0.012, k * 0.92)] if cu == "cristal" else [(0.012, 0.0), (0.045, k * 0.12), (0.062, k * 0.38), (0.04, k * 0.68), (0.014, k * 0.85), (0.010, k)], VI if cu == "cristal" else CP, c=(0, 0, zb + 0.03), seg=8 if cu == "cristal" else 32))
    elif cu == "cristal": n_ = max(6, int(k / 0.075)); P.append(esferas(nm + "_cuentas", [(0, 0, zb + 0.05 + (k - 0.04) * (i + 0.5) / n_, 1.0) for i in range(n_)], min(0.040, k / n_ * 0.5), VI, seg=16))
    elif cu == "madera": P.append(cil(nm + "_palo", (0, 0, zb + 0.02), (0, 0, z + 0.02), 0.019, CP, r1=0.014))
    if o.get("pantalla") == "cuadrada":                                       # (31 dic) la caja de papel o de tela: más alta que ancha, abierta por arriba y por abajo
        hp = min(max(hp, 2.1 * r), 0.34, 0.6 * alto); z = zb + alto - hp; r = min(r, 0.62 * hp); V = [(sx * r, sy * r, zz) for zz in (z, z + hp) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; q = malla(nm + "_pantalla", V, [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], [PT]); so = q.modifiers.new("g", "SOLIDIFY"); so.thickness = 0.0025; so.offset = -1; P.append(q)
        P += [cil(nm + "_mastil", (0, 0, zb + 0.02), (0, 0, z + hp * 0.5), 0.006, ME), _luz(nm, 0, 0, z + hp * 0.5, (9 if mesa else 14) * (2.2 if NO_ else 1.0), (1.0, 0.72, 0.43) if NO_ else (1.0, 0.86, 0.68))]; return P
    rt = 0.91 if o.get("pantalla", "recta") == "recta" else 0.66; P.append(torno(nm + "_pantalla", [(r, 0), (r * rt, hp), (r * rt - 0.002, hp), (r - 0.002, 0), (r, 0)], PT, c=(0, 0, z), seg=48))
    for zz, rr in ((z + 0.001, r), (z + hp - 0.001, r * rt)): P.append(torno(nm + "_vivo", [(rr - 0.003, -0.004), (rr + 0.0012, -0.004), (rr + 0.0012, 0.004), (rr - 0.003, 0.004), (rr - 0.003, -0.004)], PT, c=(0, 0, zz), seg=48))
    P.append(_luz(nm, 0, 0, z + hp * 0.5, (9 if mesa else 14) * (2.2 if NO_ else 1.0), (1.0, 0.72, 0.43) if NO_ else (1.0, 0.86, 0.68))); return P      # (25 dic) de noche, encendida: es la que alumbra, y con luz de bombilla


def lampara_techo_segun(o, ex, ey, z0, z1, H):
    """(24 dic) la lámpara de techo que hay: plafón, colgante de pantalla, globo, araña de cristal, de brazos, ventilador, tulipas en una barra o barra de focos"""
    e = o.get("estilo"); nm = f"obj{o['id']}"
    if e in (None, "focos"): return lampara_techo_pro(o, ex, ey, z0, z1, H)
    c = o.get("color", (240, 236, 228)); claro = sum(c) > 450; ME = mat("metal_lampara", (190, 184, 174), metal=1.0, rough=0.25); OP = mat(f"{nm}_pantalla", c if claro else (244, 240, 232), emit=2.2, rough=0.6); R = min(0.60, max(0.12, (max(ex, ey) + min(ex, ey)) / 2)); z0 = min(z0, H - 0.08); P = []
    flo = lambda x=0, y=0, r=0.05: torno(nm + "_floron", [(0, 0), (r * 0.5, -0.03), (r, -0.012), (r, 0), (0, 0)], ME, c=(x, y, H - 0.001), seg=32)
    if e == "plafon": h = min(0.14, max(0.07, H - z0)); R = min(R, 0.32); P = [torno(nm + "_aro", [(R, 0), (R + 0.008, 0), (R + 0.008, -0.022), (R, -0.022), (R, 0)], ME, c=(0, 0, H), seg=64), torno(nm + "_opal", [(R, -0.004), (R, -h * 0.55), (R * 0.86, -h * 0.85), (R * 0.45, -h), (0.001, -h)], OP, c=(0, 0, H), seg=64), _luz(nm, 0, 0, H - h - 0.05, 55, (1.0, 0.94, 0.85), 0.12)]
    elif e == "panel":                                                        # (24 dic) panel led cuadrado con su marco fino
        x, y = min(0.62, max(0.14, ex)), min(0.62, max(0.14, ey)); P = [caja(nm + "_led", -x + 0.012, x - 0.012, -y + 0.012, y - 0.012, H - 0.012, H - 0.004, mat("led_panel", (255, 250, 240), emit=4.0, rough=0.5)), _luz(nm, 0, 0, H - 0.09, 70, (1.0, 0.96, 0.90), 0.25)]; AR = mat("aro_foco", (236, 235, 232), rough=0.35)
        for a, b, c_, d in ((-x, x, -y, -y + 0.012), (-x, x, y - 0.012, y), (-x, -x + 0.012, -y, y), (x - 0.012, x, -y, y)): P.append(caja(nm + "_marco", a, b, c_, d, H - 0.016, H, AR, bev=0.002))
    elif e == "cesta":                                                        # (24 dic) cuenco de cuentas de cristal con la luz dentro, colgado de su aro
        R = min(0.55, max(0.14, R)); zr = min(H - 0.16, z0 + 0.62 * R); h = zr - z0; VI = mat("cristal_lampara", (236, 242, 242), rough=0.02, transm=1.0); LU = mat(nm + "_brillo", (255, 206, 128), emit=3.2, rough=0.6); zt = min(H - 0.05, zr + 0.75 * R); G = []; n_ = max(7, int(1.45 * R / 0.024))
        for j in range(n_ + 1):
            a = 0.5 * math.pi * j / n_; r_ = R * math.cos(a); m_ = max(1, int(2 * math.pi * r_ / 0.0245)); G += [(r_ * math.cos(2 * math.pi * (i + 0.5 * (j % 2)) / m_), r_ * math.sin(2 * math.pi * (i + 0.5 * (j % 2)) / m_), zr - h * math.sin(a), 1.0) for i in range(m_)]
        for i in range(14):                                                   # tiras de cuentas del aro a lo alto
            a = 2 * math.pi * i / 14; G += [((R * (1 - t) + 0.045 * t) * math.cos(a), (R * (1 - t) + 0.045 * t) * math.sin(a), zr + (zt - zr) * t - 0.10 * R * math.sin(math.pi * t), 0.8) for t in [k / 14 for k in range(1, 14)]]
        P = [flo(r=0.06), cil(nm + "_cadena", (0, 0, H - 0.02), (0, 0, zt), 0.006, ME, seg=10), torno(nm + "_corona", [(0, 0), (0.05, 0), (0.05, 0.03), (0, 0.045)], ME, c=(0, 0, zt - 0.015), seg=28), torno(nm + "_aro", [(R - 0.006, -0.012), (R + 0.010, -0.012), (R + 0.010, 0.014), (R - 0.006, 0.014), (R - 0.006, -0.012)], ME, c=(0, 0, zr), seg=64),
             esferas(nm + "_cuentas", G, 0.0118, VI, seg=8), torno(nm + "_dentro", [(0.90 * R * math.cos(0.5 * math.pi * k / 12), -0.90 * h * math.sin(0.5 * math.pi * k / 12)) for k in range(13)], LU, c=(0, 0, zr), seg=48), _luz(nm, 0, 0, zr + 0.06, 45, (1.0, 0.84, 0.62), 0.12), _luz(nm + "b", 0, 0, z0 - 0.12, 40, (1.0, 0.84, 0.62), 0.16)]
    elif e == "empotrado":                                                    # (24 dic) foco redondo metido en el techo
        R = min(0.085, max(0.032, (ex + ey) / 2)); AR = mat("aro_foco", (236, 235, 232), rough=0.35); P = [torno(nm + "_aro", [(R, 0), (R + 0.011, 0), (R + 0.009, -0.005), (R - 0.004, -0.003), (R, 0)], AR, c=(0, 0, H - 0.001), seg=40), torno(nm + "_led", [(R, -0.002), (0.001, -0.002)], mat("led_foco", (255, 246, 230), emit=7.0, rough=0.5), c=(0, 0, H), seg=40), _luz(nm, 0, 0, H - 0.05, 16, (1.0, 0.94, 0.85), 0.04)]
    elif e == "cupula":                                                       # (26 dic) la campana de chapa de encima de una mesa: pintada por fuera, blanca por dentro, y la luz solo hacia abajo
        R = min(0.32, max(0.11, R)); h = min(0.34, max(0.13, 0.78 * R)); c = [min(238, int(v * min(2.0, 228 / max(1, max(c[:3]))))) for v in c[:3]] if max(c[:3]) > 100 and max(c[:3]) - min(c[:3]) < 0.30 * max(c[:3]) else c; zt = min(H - 0.06, z0 + 1.22 * h); h = (zt - z0) / 1.22; r_ = 0.17 * R
        F_ = [(R * (1 - (k / 14 * 0.985) ** 2.3) ** 0.52, h * k / 14) for k in range(15)]; F_ = [(max(r_, x), y) for x, y in F_]; FU = [(R + 0.003, 0.0), (R + 0.003, 0.006)] + F_[1:] + [(r_, h), (r_, 1.18 * h), (r_ * 0.8, 1.22 * h), (0, 1.22 * h)]; DE = [(max(0.001, x - 0.0035), max(0.0, y - 0.003)) for x, y in F_] + [(0.001, h - 0.004)]
        P = [flo(), cil(nm + "_cable", (0, 0, H - 0.02), (0, 0, z0 + 1.2 * h), 0.003, mat("cable", (40, 40, 40), rough=0.6), seg=8), torno(nm + "_cupula", FU, mat(nm + "_chapa", c, rough=0.42, coat=0.15), c=(0, 0, z0), seg=72), torno(nm + "_dentro", DE, mat("cupula_dentro", (240, 239, 234), rough=0.5), c=(0, 0, z0), seg=72), esferas(nm + "_bulbo", [(0, 0, z0 + 0.42 * h, 1.0)], 0.030, mat("bombilla_cupula", (255, 240, 214), emit=6.0, rough=0.4), seg=20), _luz(nm, 0, 0, z0 + 0.30 * h, 45, (1.0, 0.92, 0.80), 0.035)]
    elif e == "jaula":                                                        # (26 dic) de alambre: meridianos y aros finos, con la bombilla a la vista
        R = min(0.32, max(0.10, R)); zc = min(H - R - 0.05, z0 + R); AL = mat(nm + "_alambre", c if max(c[:3]) < 90 else (34, 33, 32), metal=0.6, rough=0.45); P = [flo(), cil(nm + "_cable", (0, 0, H - 0.02), (0, 0, zc + 0.10), 0.003, mat("cable", (40, 40, 40), rough=0.6), seg=8), cil(nm + "_casquillo", (0, 0, zc + 0.12), (0, 0, zc + 0.05), 0.018, AL, seg=20)]
        for k in range(6): a = math.pi * k / 6; P.append(_tubo(nm + "_alambre", [(R * math.sin(t) * math.cos(a), R * math.sin(t) * math.sin(a), zc + R * math.cos(t)) for t in [2 * math.pi * i / 48 for i in range(48)]], 0.0024, AL, seg=6))
        for q in (-0.62, 0.0, 0.62): r_ = R * math.cos(math.asin(q)); P.append(_tubo(nm + "_aro", [(r_ * math.cos(t), r_ * math.sin(t), zc + q * R) for t in [2 * math.pi * i / 48 for i in range(48)]], 0.0024, AL, seg=6))
        P += [esferas(nm + "_bulbo", [(0, 0, zc + 0.005, 1.0)], 0.040, mat("bombilla_jaula", (255, 236, 205), emit=6.0, rough=0.4), seg=20), _luz(nm, 0, 0, zc - 0.05, 45, (1.0, 0.90, 0.76), 0.045)]
    elif e in ("globo", "farol"):
        R = min(0.30, max(0.10, R, (z1 - z0) / 2 if z1 < H - 0.1 else 0)); zc = max(z0 + R, 1.7); P = [flo(), cil(nm + "_cable", (0, 0, H - 0.02), (0, 0, zc + R * 0.95), 0.003, mat("cable", (40, 40, 40), rough=0.6), seg=8), torno(nm + "_globo", [(0.02, R * 0.985)] + [(R * math.sin(a), R * math.cos(a)) for a in [math.pi * i / 24 for i in range(1, 24)]] + [(0.001, -R)], OP, c=(0, 0, zc), seg=48), _luz(nm, 0, 0, zc - R - 0.05, 55, (1.0, 0.92, 0.80), 0.12)]
    elif e == "pantalla":
        R = min(0.34, max(0.13, R)); hp = min(0.34, max(0.16, 0.85 * R)); PT = mat(f"{nm}_pantalla", c, emit=1.1 if claro else 0.3, rough=0.85); rt = 0.88 if o.get("pantalla", "recta") == "recta" else 0.45; P = [flo(), cil(nm + "_cable", (0, 0, H - 0.02), (0, 0, z0 + hp * 0.7), 0.003, mat("cable", (40, 40, 40), rough=0.6), seg=8), torno(nm + "_pantalla", [(R, 0), (R * rt, hp), (R * rt - 0.002, hp), (R - 0.002, 0), (R, 0)], PT, c=(0, 0, z0), seg=64), _luz(nm, 0, 0, z0 + hp * 0.4, 60, (1.0, 0.90, 0.76), 0.06)]
    elif e == "tulipas":                                                      # barra con varias tulipas de cristal opal
        L = max(0.36, 2 * max(ex, ey)); k = max(2, min(5, int(round(L / 0.24)))); w = min(0.065, L / k * 0.36); hb = min(H - 0.1, z0 + 0.24); P = [caja(nm + "_placa", -0.09, 0.09, -0.035, 0.035, H - 0.022, H, ME, bev=0.004), caja(nm + "_barra", -L / 2, L / 2, -0.012, 0.012, hb, hb + 0.016, ME, bev=0.003)] + [cil(nm + "_tubo", (d, 0, hb + 0.01), (d, 0, H - 0.02), 0.005, ME) for d in (-0.05, 0.05)]
        for i in range(k): x = -L / 2 + L * (i + 0.5) / k; P += [cil(nm + "_casq", (x, 0, hb), (x, 0, hb - 0.05), 0.016, ME), blando_pro(f"{nm}_tulipa{i}", x - w, x + w, -w, w, hb - 0.05 - 2 * w * 1.15, hb - 0.045, OP, 0.018, 0.0)]
        P += [_luz(f"{nm}_{i}", -L / 2 + L * (i + 0.5) / k, 0, hb - 0.09 - 2.3 * w, 60 / k, (1.0, 0.93, 0.82), 0.05) for i in range(k)]
    elif e in ("arana", "brazos"):
        R = max(0.20, R); top = min(H - 0.02, max(z1, z0 + 0.30)); h = top - z0; VI = mat("cristal_lampara", (236, 242, 242), rough=0.02, transm=1.0); BO = mat(nm + "_vela", (255, 240, 214), emit=9.0, rough=0.4); n_ = 6 if R < 0.32 else 8; ze = z0 + 0.42 * h; P = [flo(r=0.06), cil(nm + "_cadena", (0, 0, H - 0.02), (0, 0, z0 + 0.9 * h), 0.005, ME), torno(nm + "_eje", [(0, 0.06 * h), (0.030, 0.10 * h), (0.022, 0.25 * h), (0.045, 0.40 * h), (0.018, 0.60 * h), (0.030, 0.85 * h), (0.008, 0.92 * h)], ME if e == "brazos" else VI, c=(0, 0, z0), seg=24)]
        for i in range(n_):
            a = 2 * math.pi * i / n_ + 0.2; q = [(R * t, ze - 0.10 * h * math.sin(math.pi * t) * 1.6 + 0.02 * h * t) for t in (0.08, 0.3, 0.55, 0.8, 1.0)]; X = lambda r_, z_: (r_ * math.cos(a), r_ * math.sin(a), z_)
            for (r1, za), (r2, zb_) in zip(q, q[1:]): P.append(cil(nm + "_brazo", X(r1, za), X(r2, zb_), 0.006, ME, seg=10))
            xt = X(R, q[-1][1]); P.append(torno(nm + "_platillo", [(0, 0), (0.030, 0.006), (0.034, 0.014), (0.012, 0.012), (0.010, 0.05), (0, 0.05)], ME, c=xt, seg=20))
            if e == "brazos": P.append(torno(nm + "_pantallita", [(0.060, 0.03), (0.038, 0.12), (0.037, 0.12), (0.059, 0.03), (0.060, 0.03)], OP, c=xt, seg=28))
            else: P.append(torno(nm + "_llama", [(0, 0.05), (0.011, 0.062), (0.009, 0.080), (0, 0.10)], BO, c=xt, seg=12))
        if e == "arana":                                                      # guirnaldas y lágrimas de cristal
            G = []; rnd = random.Random(o["id"])
            for i in range(n_):
                for j in range(9): t = j / 8; a = 2 * math.pi * (i + t) / n_ + 0.2; G.append((R * 0.98 * math.cos(a), R * 0.98 * math.sin(a), ze - 0.05 * h - 0.16 * h * math.sin(math.pi * t), 0.8 + 0.5 * math.sin(math.pi * t)))
                for j in range(8): t = (j + 0.5) / 8; a = 2 * math.pi * i / n_ + 0.2; G.append((R * t * math.cos(a), R * t * math.sin(a), z0 + 0.92 * h - (0.92 * h - (ze - z0)) * t - 0.14 * h * math.sin(math.pi * t), 0.75))
            for r_, z_, m_ in ((0.55, 0.20, 20), (0.36, 0.10, 14), (0.16, 0.03, 8)): G += [(R * r_ * math.cos(2 * math.pi * i / m_), R * r_ * math.sin(2 * math.pi * i / m_), z0 + z_ * h + rnd.uniform(-0.006, 0.006), 1.25) for i in range(m_)]
            P.append(esferas(nm + "_cristales", G, 0.011, VI, seg=8))
        P.append(_luz(nm, 0, 0, max(1.6, z0 - 0.10), 70, (1.0, 0.86, 0.66), 0.18))
    elif e == "ventilador":
        R = min(0.70, max(0.45, R)); zc = max(H - 0.35, z0 + 0.10); PA = acabado(nm + "_pala", c if es_madera(c) else (222, 220, 214)); P = [flo(r=0.07), cil(nm + "_barra", (0, 0, H - 0.02), (0, 0, zc + 0.04), 0.013, ME), torno(nm + "_motor", [(0, -0.05), (0.07, -0.05), (0.10, -0.02), (0.10, 0.03), (0.05, 0.05), (0, 0.05)], ME, c=(0, 0, zc), seg=40), torno(nm + "_opal", [(0.09, -0.05), (0.095, -0.08), (0.06, -0.125), (0, -0.14)], OP, c=(0, 0, zc), seg=40)]
        for i in range(5):
            a = 2 * math.pi * i / 5; q = caja(nm + "_pala", 0.12, R, -0.065, 0.065, -0.004, 0.004, PA, bev=0.003); q.rotation_euler = (math.radians(12), 0, a); q.location = (0, 0, zc); P.append(q)
        P.append(_luz(nm, 0, 0, zc - 0.20, 55, (1.0, 0.93, 0.82), 0.10))
    else: return lampara_techo_pro(o, ex, ey, z0, z1, H)
    return P


def chimenea_pro(n, q, m_foto):
    """chimenea: hogar con su foto real, jambas, dintel y repisa de obra"""
    u0, u1, zt = q["u0"], q["u1"], q["z1"]; W = u1 - u0; MA = mat(n + "_marco", tuple(q["color"]), rough=0.55); NE = mat("hogar_chimenea", (22, 21, 21), rough=0.35, coat=0.3); f = 0.16
    k = (zt - 0.05) / zt; fo = malla(n + "_foto", [(u0, -f, 0.0), (u1, -f, 0.0), (u1, -f, zt - 0.05), (u0, -f, zt - 0.05)], [(0, 1, 2, 3)], [m_foto], uvs=[(0, 0), (1, 0), (1, k), (0, k)])
    lo = q.get("losa", dict(color=(22, 21, 21), fondo=f + 0.36, alto=0.035)); lz = [caja(n + "_losa", u0 - 0.02, u1 + 0.02, -lo["fondo"], 0.0, 0.0, lo["alto"], mat(n + "_losa_m", tuple(lo["color"]), rough=0.35, coat=0.25) if q.get("losa") else NE, bev=0.004)] if lo else []   # (24 dic) con su color y su fondo; si el suelo llega hasta el fuego, sin losa
    return lz + [fo, caja(n + "_cuerpo", u0, u1, -f + 0.002, 0.0, 0.0, zt - 0.05, MA), caja(n + "_repisa", u0 - 0.06, u1 + 0.06, -f - 0.08, 0.0, zt - 0.05, zt, MA, bev=0.008), caja(n + "_moldura", u0 - 0.03, u1 + 0.03, -f - 0.04, 0.0, zt - 0.085, zt - 0.05, MA, bev=0.012)]


def umbral(n, u0, u1, y1):
    """(25 dic) el suelo que sigue por debajo del tabique, hasta la foto de lo que hay al otro lado: el suelo se acababa en la raya de la pared y por ahí asomaba el cielo, una raya azul en el umbral de cada puerta abierta"""
    c = [int(0.88 * v) for v in (E["suelo"].get("color") or (150, 130, 110))]; return caja(n + "_umbral", u0, u1, -0.004, y1, -0.03, 0.0015, mat("umbral", c, rough=0.55))


def ventana_foto(n, u0, u1, z0, z1, img, cerco=None, hondo=0.10, repisa=None):
    """ventana con su foto real (carpintería y jardín incluidos), algo luminosa, y un cerco con fondo alrededor; con cosas en la repisa, tan honda como haga falta (repisas.py)"""
    m = bpy.data.materials.new(n + "_vista"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new("ShaderNodeOutputMaterial"); e = nt.nodes.new("ShaderNodeEmission"); t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(img)
    e.inputs["Strength"].default_value = 2.2; nt.links.new(e.outputs[0], o.inputs[0]); lp = nt.nodes.new("ShaderNodeLightPath"); mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; nt.links.new(lp.outputs["Is Diffuse Ray"], mx.inputs[0]); ve_ = nt.nodes.new("ShaderNodeVectorMath"); ve_.operation = "SCALE"; ve_.name = "VISTA"; ve_.inputs["Scale"].default_value = 1.0; nt.links.new(t.outputs[0], ve_.inputs[0]); nt.links.new(ve_.outputs[0], mx.inputs[6]); nt.links.new(mx.outputs[2], e.inputs[0])      # (26 dic) VISTA: cuánto más clara se ve la calle desde dentro (calibrar.py), sin que alumbre más
    try: l_ = float(media_lineal(img) @ np.array([0.2126, 0.7152, 0.0722]))
    except Exception: l_ = 0.4
    mx.inputs[7].default_value = (l_ * 1.02, l_, l_ * 0.98, 1.0)              # (24 dic) lo que se ve es la foto; lo que alumbra es luz blanca: con la foto azulada de la casa de enfrente, las paredes salían lilas
    BL = mat("carpinteria", (238, 237, 233), rough=0.3) if not cerco or sum(cerco) > 690 else acabado(n + "_cerco", cerco); y = hondo; g = 0.05
    P = [malla(n + "_vista", [(u0, y, z0), (u1, y, z0), (u1, y, z1), (u0, y, z1)], [(0, 1, 2, 3)], [m], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])]
    if repisa:                                                                # el hueco, encalado; la hoja, al fondo; y la tabla de la repisa
        RE = mat("rebaje", (232, 230, 226), rough=0.85); P += [caja(n + "_hueco", a, b, 0.0, y + 0.02, c, d, RE) for a, b, c, d in ((u0 - 0.02, u0, z0, z1), (u1, u1 + 0.02, z0, z1), (u0 - 0.02, u1 + 0.02, z1, z1 + 0.02))]; P += [caja(n + "_cerco", a, b, y - 0.045, y + 0.02, c, d, BL, bev=0.004) for a, b, c, d in ((u0, u0 + g, z0, z1), (u1 - g, u1, z0, z1), (u0 + g, u1 - g, z1 - g, z1), (u0 + g, u1 - g, z0, z0 + g))]
        return P + [caja(n + "_repisa", u0 - (0.03 if repisa > 0.02 else 0), u1 + (0.03 if repisa > 0.02 else 0), -repisa, 0.0, z0 - 0.024, z0, BL, bev=0.005), caja(n + "_repisa", u0, u1, -0.001, y + 0.02, z0 - 0.024, z0, BL)]
    for a, b, c, d in ((u0, u0 + g, z0, z1), (u1 - g, u1, z0, z1), (u0 + g, u1 - g, z1 - g, z1)) + (((u0 + g, u1 - g, z0, z0 + g),) if z0 > 0.1 else ()): P.append(caja(n + "_cerco", a, b, -0.012, y + 0.02, c, d, BL, bev=0.004))
    if z0 <= 0.1: P.append(umbral(n, u0, u1, y + 0.02))
    return P


def murete_pro(n, q, m_pared, m_rodapie, h_rod=0.08):
    """(24 dic) el murete de debajo de la ventana: la pared adelantada, su repisa y su rodapié (muretes.py)"""
    f, z = q["fondo"], q["alto"]; BL = mat("carpinteria", (238, 237, 233), rough=0.3); P = [caja(n + "_murete", q["u0"], q["u1"], -f, 0.0, 0.0, z - 0.022, m_pared), caja(n + "_repisa", q["u0"], q["u1"], -f - 0.028, 0.03, z - 0.022, z + 0.004, BL, bev=0.004)]
    if h_rod: P.append(caja(n + "_rodapie", q["u0"], q["u1"], -f - 0.013, -f, 0.0, h_rod, m_rodapie, bev=0.003))
    return P


def tabique_del_paso(n, u0, u1, z1, c, e=0.12):
    """la otra cara del tabique, alrededor del hueco: por ahí no puede entrar la luz de fuera"""
    g = 0.03; m = mat("tabique_detras", (120, 116, 110), rough=0.9); return [caja(n + "_tabique", a, b, e - 0.004, e, z, t, m) for a, b, z, t in ((c["ua"], u0 - g, 0.0, c["H"]), (u1 + g, c["ub"], 0.0, c["H"]), (u0 - g, u1 + g, z1 + g, c["H"])) if b - a > 0.005 and t - z > 0.005]


def cuarto_de_detras(n, c, e=0.12):
    """(26 dic) la habitación que se ve por la puerta, en caja (pasos.py): el fondo, el suelo, los lados y el techo, cada uno con su foto. Marco de pared: y hacia el otro lado"""
    D, ua, ub, H_ = c["D"], c["ua"], c["ub"], c["H"]; q = 0.004; S = dict(fondo=((ua - q, D, 0.0), (1, 0, 0), (0, 0, 1), ub - ua + 2 * q, H_), suelo=((ua, e, 0.0), (1, 0, 0), (0, 1, 0), ub - ua, D - e), izq=((ua, e, 0.0), (0, 1, 0), (0, 0, 1), D - e, H_), der=((ub, e, 0.0), (0, 1, 0), (0, 0, 1), D - e, H_), techo=((ua, e, H_), (1, 0, 0), (0, 1, 0), ub - ua, D - e)); P = []
    for k, (o, x, y, an, al) in S.items():
        m = bpy.data.materials.new(f"{n}_{k}"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); s = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(em.outputs[0], s.inputs[0]); em.inputs["Strength"].default_value = 1.0; f = (c.get("img") or {}).get(k)
        if f: t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(TEX, f)); t.extension = "EXTEND"; nt.links.new(t.outputs[0], em.inputs[0])
        else: em.inputs[0].default_value = srgb((c.get("color") or {}).get(k) or (150, 146, 140))
        v = [tuple(o[i] + x[i] * a + y[i] * b for i in range(3)) for a, b in ((0, 0), (an, 0), (an, al), (0, al))]; P.append(malla(f"{n}_detras_{k}", v, [(0, 1, 2, 3)], [m], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)]))
    for a, b, z0, z1 in ((ua, ub, H_ - 0.0, H_ + 0.02),): P.append(caja(n + "_detras_tapa", a - 0.02, b + 0.02, e, D + 0.02, z0 + 0.004, z1 + 0.004, mat("tapa_detras", (30, 30, 30), rough=1.0)))
    return P


def vano_pro(n, u0, u1, z1, img, m_pared, color=(238, 237, 233), e=0.12, natural=False, detras=None):
    """paso abierto: grueso del tabique, cerco si es de puerta, y al fondo lo que se ve de la otra habitación"""
    m = bpy.data.materials.new(n + "_fondo"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(em.outputs[0], o.inputs[0]); em.inputs["Strength"].default_value = 1.0
    if img: t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(img); nt.links.new(t.outputs[0], em.inputs[0])
    else: em.inputs[0].default_value = srgb((120, 114, 106)); em.inputs["Strength"].default_value = 0.5
    x = 0.04; P = [umbral(n, u0 - x, u1 + x, e + 0.03 if not detras else e + 0.002)] + (cuarto_de_detras(n, detras, e) + tabique_del_paso(n, u0, u1, z1, detras, e) if detras else [malla(n + "_fondo", [(u0 - x, e + 0.02, 0), (u1 + x, e + 0.02, 0), (u1 + x, e + 0.02, z1 + x), (u0 - x, e + 0.02, z1 + x)], [(0, 1, 2, 3)], [m], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])]); puerta = u1 - u0 < 1.35 and z1 < 2.35 and not natural      # (25 dic) natural: un paso en una pared de piedra no lleva cerco
    M = (mat("carpinteria", color, rough=0.3) if sum(color[:3]) > 690 else acabado(n + "_cerco", color)) if puerta else m_pared; g = 0.03
    for q in ((u0 - g, u0 + 0.0005, 0, z1), (u1 - 0.0005, u1 + g, 0, z1), (u0 - g, u1 + g, z1 - 0.0005, z1 + g)): P.append(caja(n + "_canto", q[0], q[1], 0.0003, e + 0.03, q[2], q[3], M))
    if puerta:
        for q in ((u0 - 0.07, u0 + 0.002, 0, z1), (u1 - 0.002, u1 + 0.07, 0, z1), (u0 - 0.07, u1 + 0.07, z1 - 0.002, z1 + 0.07)): P.append(caja(n + "_tapeta", q[0], q[1], -0.014, 0.0, q[2], q[3], M, bev=0.003))
    return P


def piedra_negra(c):
    """(25 dic) granito negro pulido: oscuro, casi un espejo de lado, con motas finas más claras"""
    if "encimera_negra" in _M_CASA: return _M_CASA["encimera_negra"]
    m = mat("encimera_negra", alb(c), rough=0.07, coat=0.6); nt = m.node_tree; b = next(q for q in nt.nodes if q.type == "BSDF_PRINCIPLED"); b.inputs["Coat Roughness"].default_value = 0.04; b.inputs["Specular IOR Level"].default_value = 0.6
    tc = nt.nodes.new("ShaderNodeTexCoord"); vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 420.0; nt.links.new(tc.outputs["Object"], vo.inputs["Vector"])
    sp = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(vo.outputs["Color"], sp.inputs[0]); ra = nt.nodes.new("ShaderNodeMapRange"); ra.inputs["From Min"].default_value = 0.80; ra.inputs["From Max"].default_value = 0.98; nt.links.new(sp.outputs[0], ra.inputs["Value"])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; q = b.inputs["Base Color"].default_value; mx.inputs[6].default_value = tuple(q); mx.inputs[7].default_value = (*[min(1.0, v * 3.0 + 0.012) for v in q[:3]], 1.0); nt.links.new(ra.outputs[0], mx.inputs[0]); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    _M_CASA["encimera_negra"] = m; return m


_M_CASA = {}


def encimera_pro(n, e, L, huecos=()):
    """tablero corrido con el hueco del fregadero y un copete bajo; marco de pared: x a lo largo, −y hacia la habitación"""
    c = e["color"]; g_ = 0.038; z = e["z"]; u0, u1, D = e["u0"], e["u1"], e["prof"] + 0.012
    m = acabado(n + "_tablero", c, rough=0.3) if es_madera(c) and not e.get("material") and e.get("que") in (None, "madera") else mat(n + "_tablero", alb(c), rough=0.22, coat=0.35, bump=0.03); P = []; x = u0
    if e.get("negra"): m = piedra_negra(c)
    elif e.get("material"): BIB["encimera_cat"] = e["material"]; m = mat("encimera_cat", alb(c), rough=0.3, coat=0.25, pbr="encimera_cat", pbr_color=True, pbr_tile=e["material"]["m"], pbr_normal=0.15)
    for k_, q in enumerate(e.get("salpicaderos") or []): P += salpicadero(f"{n}_salpicadero{k_}", q)
    for q in e.get("placas", []):                                            # la placa: cristal negro, con su foto si se vio
        if str(q.get("clase", "")).startswith("gas"): P += placa_gas(f"{n}_placa{q['u0']:.2f}", q, z); continue      # (24 dic) de gas: con sus parrillas y mandos
        PL = mat(f"{n}_placa{q['u0']:.2f}", img=q["img"], uv=True, rough=0.10, coat=0.8) if q.get("img") else mat("cristal_negro", (12, 12, 14), rough=0.06, coat=1.0); NG = mat("cristal_negro", (12, 12, 14), rough=0.06, coat=1.0); P.append(caja(n + "_placa", q["u0"], q["u1"], -q["d1"], -q["d0"], z, z + 0.006, NG, bev=0.002)); zz = z + 0.0065
        if q.get("img"): P.append(malla(n + "_placafoto", [(q["u0"] + 0.002, -q["d1"] + 0.002, zz), (q["u1"] - 0.002, -q["d1"] + 0.002, zz), (q["u1"] - 0.002, -q["d0"] - 0.002, zz), (q["u0"] + 0.002, -q["d0"] - 0.002, zz)], [(0, 1, 2, 3)], [PL], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)]))
        else:
            GO = mat("goma", (52, 52, 55), rough=0.6); cx, cy, wx, wy = (q["u0"] + q["u1"]) / 2, -(q["d0"] + q["d1"]) / 2, (q["u1"] - q["u0"]) / 2, (q["d1"] - q["d0"]) / 2
            for sx, sy, r in ((-1, -1, .095), (1, -1, .075), (-1, 1, .075), (1, 1, .095)): P.append(torno(n + "_fuego", [(r - 0.003, 0), (r, 0), (r, 0.0006), (r - 0.003, 0.0006)], GO, c=(cx + sx * wx * 0.47, cy + sy * wy * 0.45, zz), seg=48))
    for a, b, d0, d1 in sorted(e.get("huecos", [])) + [(u1, u1, 0, 0)]:
        if a - x > 0.005: P.append(caja(n + "_tablero", x, a, -D, 0.0, z - g_, z, m, bev=0.003))
        if b > a: P += [caja(n + "_tablero", a, b, -d0, 0.0, z - g_, z, m), caja(n + "_tablero", a, b, -D, -d1, z - g_, z, m, bev=0.003)]
        x = max(x, b)
    if e.get("copete"):                                                       # (26 dic) la tira que sube por la pared, sin tapar una ventana baja ni la plancha de detrás de la placa
        a, b = e.get("pu0", u0), e.get("pu1", u1); T_ = sorted([(h[0] - 0.01, h[1] + 0.01) for h in huecos if h[2] < z + e["copete"]] + [(q["u0"], q["u1"]) for q in e.get("salpicaderos") or []]); x = a
        for c_, d_ in T_ + [(b, b)]:
            if min(b, c_) - x > 0.02: P.append(caja(n + "_tablero", x, min(b, c_), -0.018, 0.0, z, z + e["copete"], m, bev=0.002))
            x = max(x, d_)
    return P


def azulejo_pro(n, e, img, huecos=()):
    """franja de azulejo entre la encimera y los muebles altos, sin tapar ventanas ni puertas"""
    q = e.get("azulejo") or dict(e["frente_liso"], ancho=1.0, alto=1.0, junta=e["frente_liso"]["color"]); m = mat(n + ("_ladrillo" if q.get("ladrillo") else "_azulejo"), img=img, uv=True, rough=0.8 if q.get("ladrillo") else 0.12, coat=0.0 if q.get("ladrillo") else 0.6, ext="REPEAT") if img else mat("frente_liso", alb(q["color"]), rough=0.22, coat=0.35); JU = mat(n + "_junta", tuple(q["junta"]), rough=0.5); u0, u1, z0, z1 = e.get("pu0", e["u0"]), e.get("pu1", e["u1"]), e["z"], q["z1"]; P = []
    cor = sorted({u0, u1, *(min(u1, max(u0, x)) for h in huecos for x in h[:2])})
    for a, b in zip(cor, cor[1:]):
        if b - a < 0.004: continue
        zs = [(h[2], h[3]) for h in huecos if h[0] < (a + b) / 2 < h[1]]; t0, t1 = z0, z1
        for ha, hb in zs: t1 = min(t1, ha) if ha > t0 else t1; t0 = hb if ha <= z0 < hb else t0
        if t1 - t0 < 0.01: continue
        uv = lambda x, z: ((x - u0) / q["ancho"], (z - z0) / q["alto"]); P.append(malla(n + "_azulejo", [(a, -0.008, t0), (b, -0.008, t0), (b, -0.008, t1), (a, -0.008, t1)], [(0, 1, 2, 3)], [m], uvs=[uv(a, t0), uv(b, t0), uv(b, t1), uv(a, t1)]))
        if q.get("ladrillo") and con_bulto(q): en_relieve(P[-1], dict(q, clase="ladrillo", fu=u0, fz=z0), repite=True)      # (1 ene) el ladrillo de encima de la encimera también sale
        if t1 == z1: P.append(caja(n + "_canto", a, b, -0.010, 0.0, z1, z1 + 0.006, JU))
    return P


def forro(n, q, huecos, m, g, z0=0.0):
    """una lámina delante de la pared (azulejo, papel), con su pieza en su sitio y rodeando puertas y ventanas → (piezas, cortes a lo ancho, huecos)"""
    an, al = q["ancho"], q["alto"]; H_ = [(max(q["u0"], h[0]), min(q["u1"], h[1]), max(z0, h[2]), min(q["z1"], h[3])) for h in huecos]; H_ = [h for h in H_ if h[1] - h[0] > 0.01 and h[3] - h[2] > 0.01]
    U, Z = sorted({q["u0"], q["u1"], *(x for h in H_ for x in h[:2])}), sorted({z0, q["z1"], *(x for h in H_ for x in h[2:])}); P = []
    for a, b in zip(U, U[1:]):
        for c, d in zip(Z, Z[1:]):
            if b - a < 0.004 or d - c < 0.004 or any(h[0] < (a + b) / 2 < h[1] and h[2] < (c + d) / 2 < h[3] for h in H_): continue
            uv = lambda x, z: ((x - q["fu"]) / an, (z - q["fz"]) / al); P.append(malla(n, [(a, -g, c), (b, -g, c), (b, -g, d), (a, -g, d)], [(0, 1, 2, 3)], [m], uvs=[uv(a, c), uv(b, c), uv(b, d), uv(a, d)]))
    return P, U, H_


def papel_pro(n, q, huecos=()):
    """(25 dic) papel pintado (papel.py), desde la altura a la que empieza"""
    return forro(n + "_papel", q, huecos, mat(n + "_papel", img=q["img"], uv=True, rough=0.82, ext="REPEAT"), 0.0012, q.get("z0", 0.0))[0]


def con_relieve(m, ruta, fuerza, hondo):
    """el relieve de una foto (lo oscuro, hundido) puesto en un acabado → su nudo principal"""
    nt = m.node_tree; L = nt.links.new; b = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"); ru = os.path.join(TEX, ruta or "")
    if not ruta or not os.path.exists(ru) or "RELIEVE" in nt.nodes: return b
    for l_ in list(b.inputs["Normal"].links): nt.links.remove(l_)
    tc = nt.nodes.new("ShaderNodeTexCoord"); tx = nt.nodes.new("ShaderNodeTexImage"); tx.name = "RELIEVE"; tx.image = bpy.data.images.load(ru, check_existing=True); tx.image.colorspace_settings.name = "Non-Color"; bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = fuerza; bp.inputs["Distance"].default_value = hondo; L(tc.outputs["UV"], tx.inputs[0]); L(tx.outputs[0], bp.inputs["Height"]); L(bp.outputs[0], b.inputs["Normal"])
    return b


def piedra_pro(n, q, huecos=()):
    """(25 dic) pared de piedra o de ladrillo a la vista (piedra.py): su propia foto, ya sin la luz, con el relieve de las piedras y las juntas hundidas"""
    m = mat(n + "_piedra", img=q["img"], uv=True, rough=0.92); con_relieve(m, q.get("relieve"), 0.85 if not con_bulto(q) else 0.35, 0.014 if q.get("clase") == "piedra" else 0.007).inputs["Specular IOR Level"].default_value = 0.25; P = forro(n + "_piedra", q, huecos, m, 0.004)[0]
    return [en_relieve(p, q) for p in P] if con_bulto(q) else P


def con_bulto(q): return E["render"].get("pared_en_relieve", True) and q.get("relieve") and os.path.exists(os.path.join(TEX, q["relieve"]))


def en_relieve(p, q, paso=0.006, tope=260000, repite=False):
    """(31 dic, Pol: «paredes de ladrillo sin reborde, que parece una pared plana») la lámina, con cada piedra y cada ladrillo saliendo de verdad y la junta al fondo: así hace sombra y se nota de lado"""
    hondo = 0.017 if q.get("clase") == "piedra" else 0.009; V = np.array([v.co for v in p.data.vertices]); a, b, c, d = V[:, 0].min(), V[:, 0].max(), V[:, 2].min(), V[:, 2].max(); y = V[0, 1]; paso = max(paso, math.sqrt((b - a) * (d - c) / tope)); nx, nz = max(1, int((b - a) / paso)), max(1, int((d - c) / paso))
    im = bpy.data.images.load(os.path.join(TEX, q["relieve"]), check_existing=True); w, h = im.size; A = np.empty(w * h * im.channels, np.float32); im.pixels.foreach_get(A); A = A.reshape(h, w, im.channels)[..., 0]
    X, Z = np.meshgrid(np.linspace(a, b, nx + 1), np.linspace(c, d, nz + 1)); u, v = (X - q["fu"]) / q["ancho"], (Z - q["fz"]) / q["alto"]; i, j = (u * w - 0.5, v * h - 0.5) if repite else (np.clip(u * w - 0.5, 0, w - 1.001), np.clip(v * h - 0.5, 0, h - 1.001)); i0, j0 = np.floor(i).astype(int), np.floor(j).astype(int); fi, fj = i - i0, j - j0; i0, i1, j0, j1 = (i0 % w, (i0 + 1) % w, j0 % h, (j0 + 1) % h) if repite else (i0, np.minimum(i0 + 1, w - 1), j0, np.minimum(j0 + 1, h - 1))
    S = (A[j0, i0] * (1 - fi) + A[j0, i1] * fi) * (1 - fj) + (A[j1, i0] * (1 - fi) + A[j1, i1] * fi) * fj; me = bpy.data.meshes.new(p.name + "_r"); N = (nx + 1) * (nz + 1); co = np.stack([X, y - hondo * S, Z], -1).reshape(-1, 3).astype(np.float32)
    k = (np.arange(nz)[:, None] * (nx + 1) + np.arange(nx)).ravel(); F = np.stack([k, k + 1, k + nx + 2, k + nx + 1], 1).astype(np.int32); me.vertices.add(N); me.vertices.foreach_set("co", co.ravel()); me.loops.add(4 * len(F)); me.loops.foreach_set("vertex_index", F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, 4 * len(F), 4, dtype=np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    l = me.uv_layers.new(name="UVMap"); me.update(calc_edges=True); l.data.foreach_set("uv", np.stack([u.ravel(), v.ravel()], 1)[F.ravel()].ravel().astype(np.float32)); [me.materials.append(m_) for m_ in p.data.materials]; p.data = me; return p


def alicatado_pro(n, q, huecos=()):
    """(25 dic) pared de azulejo hasta su altura (alicatado.py), con su pieza de verdad en su sitio y rodeando puertas y ventanas"""
    br = q.get("clase") != "ladrillo"; m = mat(n + "_alicatado", img=q["img"], uv=True, rough=0.14 if br else 0.9, coat=0.55 if br else 0.0, ext="REPEAT"); g = 0.009 if br else 0.012; P, U, H_ = forro(n + "_alicatado", q, huecos, m, g)
    if q.get("relieve"): con_relieve(m, q["relieve"], 0.55, 0.0012)          # (25 dic) montada pieza a pieza (azulejo_dibujo.py): las juntas, hundidas
    JU = mat(n + "_canto_azulejo", tuple(q["junta"]), rough=0.5)
    if q["z1"] < H - 0.06: P += [caja(n + "_canto_azulejo", a, b, -g, 0.0, q["z1"], q["z1"] + 0.004, JU) for a, b in zip(U, U[1:]) if b - a > 0.004 and not any(h[0] < (a + b) / 2 < h[1] and h[2] < q["z1"] - 0.01 < h[3] + 0.02 for h in H_)]
    return P


def puerta_abierta_pro(o, ex, ey, z0, z1):
    """hoja abierta: la misma puerta por las dos caras, con sus plafones y su manilla. (26 dic) o["hoja"]: su estilo, sus cristales y sus plafones de verdad (puertas.hoja_abierta)"""
    n = f"obj{o['id']}"; h = o.get("hoja") or {}; c = o.get("color") or (200, 196, 188); M = acabado(n + "_hoja", c); CR = mat("tirador_metal", (186, 184, 180), metal=1.0, rough=0.28); e = 0.021; z0, z1 = 0.008, max(1.75, z1); al = z1 - z0; m_ = 0.11; es = h.get("estilo", "plafones")
    lim = lambda q: (max(-ex + 0.03, q[0]), min(ex - 0.03, q[1]), max(z0 + 0.03, q[2]), min(z1 - 0.03, q[3])); cr, pl = ([q for q in map(lim, L) if q[1] - q[0] > 0.05 and q[3] - q[2] > 0.05] for L in (h.get("cristales") or [], h.get("plafones") or []))
    if es in ("media", "cristalera") and not cr: zc = z0 + (0.46 * al if es == "media" else 0.10); cr = [(-ex + m_, -0.035, zc, z1 - m_), (0.035, ex - m_, zc, z1 - m_)] if es == "media" and ex > 0.31 else [(-ex + m_, ex - m_, zc, z1 - m_)]
    if es == "media" and not pl: zc = min(q[2] for q in cr); pl = [(-ex + m_, ex - m_, z0 + 0.13, zc - 0.10)] if zc > 0.45 else []
    if es == "plafones" and not pl: pl = [(-ex + 0.12, ex - 0.12, z0 + al * a, z0 + al * b) for a, b in ((0.10, 0.42), (0.50, 0.94))]
    fi_ = len({round(q[2], 2) for q in pl}) + (1 if cr else 0); P = hoja_con_huecos(n, -ex, ex, z0, z1, list(cr) + list(pl), M, -e, e) if cr or pl else [caja(n + "_hoja", -ex, ex, -e, e, z0, z1, M, bev=0.0015)]
    for k, q in enumerate(cr): P.append(caja(f"{n}_vidrio{k}", q[0], q[1], -0.002, 0.002, q[2], q[3], mat("cristal_hoja", (228, 236, 235), rough=0.10, transm=0.94)))
    for sg in (-1, 1):                                                        # (26 dic) los plafones, hundidos de verdad: con solo un listón por encima la hoja parecía lisa
        for q in pl: P.append(anillos(n + "_plafon", q, [(d, sg * (e - y)) for d, y in perfil_plafon(q, fi_)], M, vuelta=sg > 0))
        for q in cr: P.append(anillos(n + "_junquillo", q, [(d, sg * (e - y)) for d, y in ((0.0, 0.0), (0.004, -0.0025), (0.010, 0.0), (0.014, 0.016))], M, fondo=False, vuelta=sg > 0))
        ma = h.get("manilla") or {}; s = ma.get("lado", 1); xm, zm = s * (ex - 0.065), min(1.15, max(0.9, ma.get("z", 1.02))); P.append(cil(n + "_roseta", (xm, sg * e, zm), (xm, sg * (e + 0.008), zm), 0.026, CR, seg=32))
        if ma.get("tipo") == "pomo": q = torno(n + "_pomo", [(0, 0), (0.012, 0), (0.012, 0.022), (0.026, 0.034), (0.029, 0.048), (0.020, 0.060), (0, 0.063)], CR, seg=32); q.rotation_euler = (-sg * math.pi / 2, 0, 0); q.location = (xm, sg * e, zm); P.append(q)
        else: P += [cil(n + "_manilla", (xm, sg * e, zm), (xm, sg * (e + 0.05), zm), 0.009, CR), cil(n + "_manilla", (xm + s * 0.006, sg * (e + 0.048), zm), (xm - s * 0.12, sg * (e + 0.048), zm), 0.009, CR)]
    return P
