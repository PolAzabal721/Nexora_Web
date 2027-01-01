# (31 dic, Pol: «parecen placas de aluminio; si es de cuero, que se vea de cuero, con su bordado») La tapicería de cada asiento, según lo que se ve en sus fotos (tapiceria.py):
# de qué es (cuero, terciopelo, tela lisa, gruesa, pana, borrego) y qué costuras lleva (botones, canales, pespunte). Se ejecuta dentro de constructor_blender.py, al final.


def _nodo(nt, tipo, **v):
    n = nt.nodes.new(tipo)
    for k, x in v.items():
        if k.startswith("_"): n.inputs[k[1:].replace("_", " ")].default_value = x
        else: setattr(n, k, x)
    return n


def _manchas(nt, S, esc, lo, hi, vueltas=1.5, det=2.0, corte=(0.34, 0.66), estira=(1, 1, 1)):
    """multiplica el color por unas manchas suaves (las aguas del terciopelo, lo gastado del cuero, el jaspeado de la lana)"""
    L = nt.links.new; tc = _nodo(nt, "ShaderNodeTexCoord"); mp = _nodo(nt, "ShaderNodeMapping"); mp.inputs["Scale"].default_value = estira; L(tc.outputs["Object"], mp.inputs[0]); nz = _nodo(nt, "ShaderNodeTexNoise", _Scale=esc, _Detail=det, _Distortion=vueltas); L(mp.outputs[0], nz.inputs["Vector"])
    r = _nodo(nt, "ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); r.inputs["From Min"].default_value, r.inputs["From Max"].default_value, r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = *corte, lo, hi; L(nz.outputs[0], r.inputs["Value"]); return _por(nt, S, r.outputs[0])


def _por(nt, S, v):
    m = _nodo(nt, "ShaderNodeVectorMath", operation="SCALE"); nt.links.new(S, m.inputs[0]); nt.links.new(v, m.inputs["Scale"]); return m.outputs[0]


def _realce(nt, b, alto, fuerza, dist):
    """un relieve más, encima de los que ya hay"""
    bp = _nodo(nt, "ShaderNodeBump", _Strength=fuerza, _Distance=dist); L = nt.links.new; L(alto, bp.inputs["Height"]); nr = b.inputs["Normal"]
    if nr.is_linked: L(nr.links[0].from_socket, bp.inputs["Normal"])
    L(bp.outputs[0], nr); return bp


def _costuras(nt, b):
    """la costura: un surco fino con sus puntadas y los frunces de la tela a los lados. El sitio viene en la malla (atributo cost = 1 + distancia, costl = metros a lo largo)"""
    L = nt.links.new; M = lambda op, x, y=None: (lambda n: ([L(q, n.inputs[i]) if hasattr(q, "node") else setattr(n.inputs[i], "default_value", q) for i, q in enumerate((x, y)) if q is not None], n.outputs[0])[1])(_nodo(nt, "ShaderNodeMath", operation=op))
    a, l = _nodo(nt, "ShaderNodeAttribute", attribute_name="cost"), _nodo(nt, "ShaderNodeAttribute", attribute_name="costl"); d = M("ABSOLUTE", M("SUBTRACT", a.outputs["Fac"], 1.0))
    ca, cp = _nodo(nt, "ShaderNodeAttribute", attribute_name="canal"), _nodo(nt, "ShaderNodeAttribute", attribute_name="canalp"); d = M("MINIMUM", d, M("ADD", M("MULTIPLY", M("ABSOLUTE", M("SUBTRACT", M("FRACT", M("ADD", ca.outputs["Fac"], 0.5)), 0.5)), cp.outputs["Fac"]), M("MULTIPLY", M("LESS_THAN", cp.outputs["Fac"], 0.001), 1.0)))
    surco = M("MINIMUM", M("DIVIDE", d, 0.0045), 1.0); cerca = M("EXPONENT", M("MULTIPLY", d, -55.0)); nz = _nodo(nt, "ShaderNodeTexNoise", _Scale=60.0, noise_dimensions="1D"); L(l.outputs["Fac"], nz.inputs["W"]); fr = M("MULTIPLY", M("MULTIPLY", nz.outputs[0], cerca), 0.9)
    _realce(nt, b, M("ADD", surco, fr), 0.75, 0.0035)
    pun = M("MULTIPLY", M("LESS_THAN", M("ABSOLUTE", M("SUBTRACT", d, 0.0065)), 0.0010), M("LESS_THAN", M("FRACT", M("DIVIDE", l.outputs["Fac"], 0.0065)), 0.62)); return pun, surco


def acabar(m, que, foto=False):
    """a un material de tapicería ya hecho, lo que lo hace parecerse a lo que es"""
    if m is None or m.get("tapiz") or not m.use_nodes: return
    m["tapiz"] = que; nt = m.node_tree; L = nt.links.new; b = next((q for q in nt.nodes if q.type == "BSDF_PRINCIPLED"), None)
    if b is None: return
    for q in nt.nodes:                                                        # su trama de verdad: todas llevaban el mismo punto de algodón, que a un metro ni se ve
        for v_ in ("tela_sofa", "tela_cojin", "cuero_blanco"):
            for k_ in ("normal", "rugosidad"):
                if q.type == "TEX_IMAGE" and q.image and que in BIB and v_ in BIB and BIB[que].get(k_) and q.image.filepath == BIB[v_].get(k_): q.image = bpy.data.images.load(BIB[que][k_], check_existing=True); q.image.colorspace_settings.name = "Non-Color"
    bc = b.inputs["Base Color"]
    if bc.is_linked: S = bc.links[0].from_socket
    else: q = _nodo(nt, "ShaderNodeRGB"); q.outputs[0].default_value = tuple(bc.default_value); S = q.outputs[0]
    c = bc.default_value; claro = float(max(c[:3])); piel_ = que.startswith("cuero")
    if piel_:
        g_ = que == "cuero_gastado"; k_ = min(1.0, max(0.0, (claro - 0.06) / 0.22)) * (0.5 if g_ else 1.0); S = _manchas(nt, S, 2.6, (0.66 if g_ else 0.80) * (1 - k_) + 0.95 * k_, (1.30 if g_ else 1.16) * (1 - k_) + 1.04 * k_, 1.8, 3.0); ar = nt.nodes.get("ARRUGAS")      # (1 ene) en un cuero claro, las mismas manchas parecían suciedad
        if ar and ar.inputs["Height"].is_linked:                              # dentro de cada arruga, el cuero es más oscuro
            r = _nodo(nt, "ShaderNodeMapRange"); r.inputs["From Min"].default_value, r.inputs["From Max"].default_value, r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = 0.0, 0.5, (0.62 if g_ else 0.74) * (1 - k_) + 0.96 * k_, 1.0; L(ar.inputs["Height"].links[0].from_socket, r.inputs["Value"]); S = _por(nt, S, r.outputs[0])
        vo = _nodo(nt, "ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE", _Scale=330.0); tc = _nodo(nt, "ShaderNodeTexCoord"); L(tc.outputs["Object"], vo.inputs["Vector"]); r = _nodo(nt, "ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); r.inputs["From Max"].default_value = 0.14; L(vo.outputs["Distance"], r.inputs["Value"]); _realce(nt, b, r.outputs[0], 0.30, 0.0008)      # el grano
    elif not foto and que == "terciopelo":                                    # el pelo peinado a un lado o a otro: aguas claras y oscuras, y el borde más claro
        S = _manchas(nt, S, 2.8, 0.74, 1.20, 1.4, 2.0, (0.36, 0.64), (0.7, 1.0, 1.0)); S = _manchas(nt, S, 8.0, 0.93, 1.07, 1.0, 2.0, (0.35, 0.65)); lw = _nodo(nt, "ShaderNodeLayerWeight", _Blend=0.35); r = _nodo(nt, "ShaderNodeMapRange"); r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = 0.84, 1.75; L(lw.outputs["Facing"], r.inputs["Value"]); S = _por(nt, S, r.outputs[0])
        b.inputs["Sheen Weight"].default_value = 0.55; b.inputs["Sheen Roughness"].default_value = 0.35; b.inputs["Sheen Tint"].default_value = (*[min(1.0, 0.4 * v + 0.6 * v ** 0.5) for v in c[:3]], 1.0)
    elif not foto:
        fino, amp = {"gruesa": (190.0, 0.26), "borrego": (120.0, 0.16), "pana": (240.0, 0.08)}.get(que, (300.0, 0.14)); S = _manchas(nt, S, fino, 1 - amp, 1 + amp, 0.4, 2.0, (0.30, 0.70)); S = _manchas(nt, S, 3.0, 0.92, 1.07, 1.2)
    if m.get("con_costura") or piel_:
        pun, surco = _costuras(nt, b); r = _nodo(nt, "ShaderNodeMapRange"); r.inputs["To Min"].default_value = 0.72; L(surco, r.inputs["Value"]); S = _por(nt, S, r.outputs[0]); r = _nodo(nt, "ShaderNodeMapRange"); r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = 1.0, 2.2 if claro < 0.12 else 0.72; L(pun, r.inputs["Value"]); S = _por(nt, S, r.outputs[0])
    L(S, bc)


def _tupida(ob, paso, tope=60000):
    """la malla con sus modificadores ya puestos y con puntos cada «paso» metros: si no, los hoyos de los botones no tienen dónde salir"""
    import bmesh
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); ob.modifiers.clear(); ob.data = me; bm = bmesh.new(); bm.from_mesh(me)
    for _ in range(4):
        la = [e for e in bm.edges if e.calc_length() > 1.5 * paso]
        if not la or len(bm.verts) + 2 * len(la) > tope: break
        bmesh.ops.subdivide_edges(bm, edges=la, cuts=1, use_grid_fill=True, smooth=0.0)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.update(); return me


_paso_suave = lambda q: np.clip(q, 0, 1) ** 2 * (3 - 2 * np.clip(q, 0, 1))


def labrar(ob, q, atras, asiento, semilla=0, piel_=False):
    """hunde los botones, saca los canales y apunta dónde van las costuras. q: o["tapiceria"]; atras: hacia dónde mira (vector) el respaldo; asiento: ¿es el asiento o el respaldo? → sitios de los botones"""
    bot = q.get("botones") and (asiento if q.get("botones") == "asiento" else not asiento or q.get("botones") == "todo"); can = q.get("canales"); uno = asiento is None      # uno: asiento y respaldo de una pieza
    if uno: bot = bool(q.get("botones"))
    if not (bot or can or q.get("pespunte") or q.get("arrugas") or piel_): return []
    me = _tupida(ob, 0.010 if bot or can else 0.02); W = ob.matrix_world.copy(); R = np.array(W.to_3x3()); n = len(me.vertices); V = np.empty(3 * n); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3); N = np.empty(3 * n); me.vertices.foreach_get("normal", N); N = N.reshape(-1, 3) @ R.T; G = V @ R.T + np.array(W.translation)
    N /= np.maximum(1e-9, np.linalg.norm(N, axis=1))[:, None]; f = np.array(atras, float); up = np.array([0, 0, 1.0]); cara = N @ up if asiento else N @ f if asiento is False else np.maximum(N @ up, N @ f); w = _paso_suave((cara - 0.35) / 0.45)
    x = G[:, 0] - (G[:, 0].min() + G[:, 0].max()) / 2; y = -(G @ f); y = y - (y[w > 0.5].min() if (w > 0.5).any() else y.min()); z = G[:, 2] - G[:, 2].min(); v = y if asiento else z if asiento is False else y + z; k_ = w > 0.5
    if k_.sum() < 30: return []
    v0, v1, A = v[k_].min(), v[k_].max(), np.abs(x[k_]).max(); bo = np.minimum(A - np.abs(x), np.minimum(v - v0, v1 - v)); d = np.zeros(n); B = []
    if can:
        s = v if q.get("canales") == "tumbados" else x; paso = 0.045 if q.get("canales") == "tumbados" else 0.075; L_ = (v1 - v0) if q.get("canales") == "tumbados" else 2 * A; paso = L_ / max(3, round(L_ / paso)); fa = (s - (v0 if q.get("canales") == "tumbados" else -A)) / paso; d += 0.17 * paso * (np.abs(np.sin(np.pi * fa)) ** 0.45 - 1) * w * _paso_suave(bo / 0.02)
    if bot:
        a = 2 * A / max(2, round(2 * A / (0.20 if A > 0.45 else 0.15))); h = (v1 - v0) / max(2, round((v1 - v0) / 0.125)); u, t = x / a, (v - v0) / h - 0.5; s1, s2 = u + t / 2, u - t / 2; hondo = 0.020 if q.get("rombos") else 0.013; bo_ = _paso_suave(bo / 0.09)
        ro = np.sqrt(np.abs(np.sin(np.pi * s1) * np.sin(np.pi * s2))); d += (hondo * (0.75 if q.get("rombos") else 0.42)) * (ro - 1) * w * bo_
        for j in range(-1, 12):
            for i in range(-8, 9):
                px, pv = (i + 0.5 * (j % 2)) * a, v0 + (j + 0.5) * h
                if A - abs(px) < 0.055 or pv - v0 < 0.045 or v1 - pv < 0.045: continue
                r2 = (x - px) ** 2 + (v - pv) ** 2; d -= hondo * np.exp(-r2 / 0.028 ** 2) * w; c_ = np.where(k_, r2, 9.0); B.append(int(c_.argmin()))
    if piel_ or can or q.get("pespunte"):                                            # el pespunte, a dos dedos del canto; y en el respaldo de un sofá de cuero, una costura de lado a lado
        c1 = bo - 0.024; l_ = np.where(A - np.abs(x) < np.minimum(v - v0, v1 - v), v, x); c1 = np.where(k_ | (w > 0.05), c1, 0.5)
        if q.get("pespunte") and asiento is False and not (bot or can) and v1 - v0 > 0.3 and A > 0.2: c2 = np.where(w > 0.05, v - (v0 + 0.60 * (v1 - v0)), 0.5); d -= 0.010 * np.exp(-(c2 / 0.022) ** 2) * w * _paso_suave(bo / 0.03); me_ = np.abs(c2) < np.abs(c1); c1 = np.where(me_ & (bo > 0.024), c2, c1); l_ = np.where(me_, x, l_)
        if can:                                                               # en los canales, la costura va en cada surco: a la malla va por dónde se está (seguido) y cada cuánto hay uno; la distancia la saca el material, que entre punto y punto no salta
            c1 = np.full(n, 0.5); l_ = x if q.get("canales") == "tumbados" else v
            for nm_, v_ in (("canal", 50 + fa), ("canalp", np.full(n, paso))): at = me.attributes.get(nm_) or me.attributes.new(nm_, "FLOAT", "POINT"); at.data.foreach_set("value", v_.astype(np.float32))
        for nm_, v_ in (("cost", 1 + np.clip(c1, -0.5, 0.5)), ("costl", l_)): at = me.attributes.get(nm_) or me.attributes.new(nm_, "FLOAT", "POINT"); at.data.foreach_set("value", v_.astype(np.float32))
    if q.get("arrugas") and not uno:                                          # la barriga del cojín y las arrugas que nacen en la costura: las hace el peso, no el patrón
        f_ = float(q["arrugas"]); p_ = np.where(A - np.abs(x) < np.minimum(v - v0, v1 - v), v, x); r_ = np.random.default_rng(semilla + int(1000 * abs(G[0, 0])) % 97); fr = np.zeros(n)
        for _ in range(int(9 + 26 * f_ * A)):                                 # cada una, un pliegue que sale del canto hacia dentro
            c0, an, la, am, in_ = r_.uniform(p_[k_].min(), p_[k_].max()), r_.uniform(0.007, 0.017), r_.uniform(0.05, 0.16), r_.uniform(0.35, 1.0), r_.uniform(-0.6, 0.6); lado = np.floor(np.arctan2(v - (v0 + v1) / 2, x) / (np.pi / 2) + 0.5) % 4 == r_.integers(4); fr -= am * np.exp(-((p_ - c0 - in_ * bo) / (an * (1 + 6 * bo))) ** 2 - (bo / la) ** 2) * lado
        d += (0.0085 * f_ * fr + 0.018 * f_ * _paso_suave(bo / 0.16)) * w * _paso_suave(bo / 0.012 + 0.15)
    G2 = G + N * d[:, None]; me.vertices.foreach_set("co", ((G2 - np.array(W.translation)) @ np.linalg.inv(R).T).ravel()); me.update()
    return [(*(G2[i] + N[i] * 0.001), 1.0) for i in B]


def tapizar(P, o):
    """la tapicería que se vio en las fotos, puesta en las piezas ya hechas"""
    q = o.get("tapiceria")
    if not q or not P: return P
    nm = f"obj{o['id']}"; que = q.get("que", "lisa"); si = o["tipo"] == "silla"; sg = 1 if si or o.get("respaldo", 1) > 0 else -1; atras = (0, -sg, 0); piel_ = que.startswith("cuero"); bpy.context.view_layer.update(); B = []; T = None; es_t = lambda m: m and m.name.startswith(nm) and any(k in m.name for k in ("_tela", "_piel", "_foto", "_vivo"))
    for ob in [p for p in P if p.type == "MESH" and p.data.materials and es_t(p.data.materials[0])]:
        r = ob.name[len(nm):]; T = T or ob.data.materials[0]
        if "_vivo" in r or "_boton" in r or "_capitone" in r: continue
        parte = True if r.startswith(("_asiento", "_cojin")) else False if r.startswith(("_resp", "_espalda")) else "otra"
        if parte == "otra": continue
        if si and o.get("estilo") == "patin" and parte: parte = None
        print("tapicería pieza", ob.name, parte) if os.environ.get("VER_TAPICERIA") else None
        try: B += labrar(ob, q, atras, parte, o["id"], piel_)
        except Exception as e_: print("tapicería:", ob.name, type(e_).__name__, e_)
    for m in {m for p in P if p.type == "MESH" for m in p.data.materials if es_t(m)}:
        if q.get("pespunte") or q.get("canales"): m["con_costura"] = True
        try: acabar(m, que, foto="_foto" in m.name)
        except Exception as e_: print("tapicería:", m.name, type(e_).__name__, e_)
    if B and T: P.append(esferas(nm + "_botones", B, 0.0085, T, seg=12))
    return P


_sofa_sin_tapizar, _silla_sin_tapizar = sofa_segun, silla_segun


def sofa_segun(o, ex, ey, z0, z1): return tapizar(_sofa_sin_tapizar(o, ex, ey, z0, z1), o)


def silla_segun(o, ex, ey, z0, z1): return tapizar(_silla_sin_tapizar(o, ex, ey, z0, z1), o)


# ------------------------------------------------------------------ (1 ene) las tablas de una mesa, a lo largo
def tablas_a_lo_largo(P, o):
    """las tablas corren por el lado largo de la mesa: la textura, puesta en caja, las deja por y; si esta pieza es más larga por x, se gira"""
    if MADERA_QUE.get(o["id"]) not in ("tablones", "pulida"): return P
    for p in P:
        if p.type != "MESH" or not any(k in p.name for k in ("_tablero", "_tabla", "_tapa", "_tab")): continue
        V = [v.co for v in p.data.vertices]; lx, ly = (max(v[k] for v in V) - min(v[k] for v in V) for k in (0, 1))
        for m in {m for m in p.data.materials if m and m.use_nodes and m.name.split(".")[0].endswith("_mad")}:
            for n in m.node_tree.nodes:
                if n.type == "MAPPING" and n.outputs[0].is_linked and lx >= ly: n.inputs["Rotation"].default_value = (0, 0, math.pi / 2)
    return P


_mesa_sin_hilo = mesa_segun


def lacada(P, o):
    """(1 ene) la mesa que brilla tanto que en las fotos parecía de cristal (o["brilla"]) se dibujaba mate: barniz espejado encima de su color"""
    if not o.get("brilla") or o.get("tablero_que") == "mantel": return P
    for m in {m for p in P if p.type == "MESH" and any(k in p.name for k in ("_tablero", "_tabla", "_tapa")) for m in p.data.materials if m and m.use_nodes}:
        b = next((q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED"), None)
        if b is None or b.inputs["Transmission Weight"].default_value > 0.1: continue
        b.inputs["Coat Weight"].default_value = 1.0; b.inputs["Coat Roughness"].default_value = 0.03; ro = b.inputs["Roughness"]; [m.node_tree.links.remove(l) for l in list(ro.links)]; ro.default_value = 0.22
        for n in m.node_tree.nodes:
            if n.type == "NORMAL_MAP": n.inputs["Strength"].default_value *= 0.15
    return P


def camino_pro(o, ex, ey, z1, cae=0.20):
    """el camino de mesa: una tira de tela que corre de punta a punta y cae por los dos lados"""
    q = o["camino"]; nm = f"obj{o['id']}_camino"; L = ex if q["eje"] == 0 else ey; rnd = random.Random(o["id"] + 5); T_ = mat(nm, q["color"], rough=0.95, sheen=0.3, pbr="gruesa", pbr_color=False, pbr_tile=0.27, pbr_normal=0.8); R = 0.012
    S = [(-(L + 0.004 + R * math.sin(t) + 0.006), z1 + 0.003 - R + R * math.cos(t) - c_) for t, c_ in [(math.pi / 2, cae * (1 - k / 7)) for k in range(7)] + [(math.pi / 2 * (1 - k / 4), 0.0) for k in range(5)]]; red = o.get("tapa_forma") == "ovalada" or o.get("estilo") == "redonda"; L = 0.80 * L if red else L; S = [] if red else S; n = max(8, int(2 * L / 0.05)); S += [(-L + 2 * L * (i + 0.5) / n, z1 + 0.003) for i in range(n)] + [(-x, z) for x, z in reversed(S[:12] if not red else [])]; m = 12; vs = []
    for i, (x, z) in enumerate(S):
        for j in range(m + 1): w = q["a"] + (q["b"] - q["a"]) * j / m; d = 0.004 * math.sin(7.0 * j / m + o["id"]) * min(1.0, max(0.0, (z1 - z) / 0.1)) * (1 if x > 0 else -1); vs.append((x + d, w, z) if q["eje"] == 0 else (-w, x + d, z))
    fs = [(i * (m + 1) + j, (i + 1) * (m + 1) + j, (i + 1) * (m + 1) + j + 1, i * (m + 1) + j + 1) for i in range(len(S) - 1) for j in range(m)]; ob = malla(nm, vs, fs, [T_], suave=True); g_ = ob.modifiers.new("g", "SOLIDIFY"); g_.thickness = 0.0018; g_.offset = 1; acabar(T_, "gruesa"); return ob


def mesa_segun(o, ex, ey, z0, z1): P = lacada(tablas_a_lo_largo(_mesa_sin_hilo(o, ex, ey, z0, z1), o), o); return P + [camino_pro(o, ex, ey, z1)] if o.get("camino") and not o.get("tapa_foto") else P
