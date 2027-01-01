# (31 dic, Pol: «las almohadas son súper rígidas… como si la cama la hicieras con aluminio») se carga dentro de constructor_blender.py (exec): lo blando, con su peso


def _hornear(ob):
    """lo que tiene de giro y de sitio, a la malla: así el peso tira hacia abajo de verdad"""
    bpy.context.view_layer.update(); bpy.context.evaluated_depsgraph_get(); M = ob.matrix_world.copy(); ob.data.transform(M); ob.matrix_world = Matrix(); ob.data.update(); return ob


def _sin_costura(ob):
    for g_ in list(ob.vertex_groups): ob.vertex_groups.remove(g_)
    for m_ in list(ob.modifiers): ob.modifiers.remove(m_)


def _arbol(q):
    from mathutils.bvhtree import BVHTree
    M = q.matrix_world; return BVHTree.FromPolygons([tuple(M @ v.co) for v in q.data.vertices], [tuple(p.vertices) for p in q.data.polygons])


def _separar(ob, H, paso=0.015, tope=0.24, hacia=(0, 0, 1)):
    """que no nazca metido dentro de otro: se aparta por el camino más corto hasta que no se tocan (la tela, si empieza cruzada, se hace un gurruño). H: árboles de lo que estorba. → False si no hay salida"""
    from mathutils.bvhtree import BVHTree
    C = [tuple(p.vertices) for p in ob.data.polygons]; f = Vector(hacia).normalized(); D = [f]
    if abs(f.z) < 0.9: l = Vector((-f.y, f.x, 0.0)).normalized(); u = Vector((0, 0, 1)); D += [l, -l, (f + l).normalized(), (f - l).normalized(), (f + u).normalized(), (f + l + u).normalized(), (f - l + u).normalized()]
    s = 0.0
    while s < tope:
        for d in D:
            if not any(BVHTree.FromPolygons([tuple(v.co + d * s) for v in ob.data.vertices], C).overlap(a) for a in H):
                for v in ob.data.vertices: v.co += d * (s + 0.006)
                return True
        s += paso
    return False


def asentar(piezas, topes, telas=(), cuadros=40, presion=12.0, peso=0.30, doblez=0.10, hacia=(0, 0, 1), lejos=0.30, firme=0.0):
    """almohadas y cojines ya colocados: cada uno, de abajo arriba, es una funda con relleno flojo que cae por su peso, se aplasta contra el colchón, se dobla en el cabecero y se amolda a los de debajo. topes: cajas (x0, x1, y0, y1, z0, z1)"""
    if not piezas: return piezas
    m = piezas[0].data.materials[0] if piezas[0].data.materials else None; T = [caja("tope", *t_, m, bev=0.012) for t_ in topes]; bpy.context.view_layer.update()
    for t_ in T: t_.modifiers.new("choque", "COLLISION"); t_.collision.thickness_outer = 0.006; t_.collision.cloth_friction = 25
    for t_ in telas: t_.modifiers.new("choque", "COLLISION"); t_.collision.use_culling = False; t_.collision.thickness_outer = 0.006; t_.collision.cloth_friction = 25
    bpy.context.view_layer.update(); AT = [_arbol(t_) for t_ in telas]; H = []
    for ob in sorted(piezas, key=lambda p: p.location.z):
        antes = [tuple(v.co) for v in ob.data.vertices]; M0 = ob.matrix_world.copy(); mo = [(q.type, getattr(q, "levels", 1)) for q in ob.modifiers]
        try:
            _sin_costura(ob); _hornear(ob); z0 = min(v.co.z for v in ob.data.vertices); alto = [v.co.z for v in ob.data.vertices]; cen = sum((v.co for v in ob.data.vertices), Vector()) / len(alto)
            an = max(max(v.co[k] for v in ob.data.vertices) - min(v.co[k] for v in ob.data.vertices) for k in (0, 1)); chico = an < 0.56; libre = _separar(ob, [_arbol(q) for q in H] + AT, hacia=hacia)
            if not libre: raise RuntimeError("no cabe")
            c = ob.modifiers.new("tela", "CLOTH"); s = c.settings; s.quality = 5; s.mass = peso; s.tension_stiffness = 14; s.compression_stiffness = 6; s.shear_stiffness = 4; s.bending_stiffness = 0.35 if chico else doblez; s.tension_damping = s.compression_damping = 8; s.air_damping = 2.5
            s.use_pressure = True; s.uniform_pressure_force = 2.0 * presion if chico else presion; s.use_pressure_volume = False; c.collision_settings.use_collision = True; c.collision_settings.collision_quality = 3; c.collision_settings.distance_min = 0.006; c.collision_settings.use_self_collision = False
            if firme:                                                         # un cojín de sofá se tiene de pie: tira de vuelta a su postura, flojo, y cede donde tropieza
                s.tension_stiffness = s.compression_stiffness = 30; s.shear_stiffness = 15; s.bending_stiffness = 1.5; vg = ob.vertex_groups.new(name="postura"); vg.add(list(range(len(ob.data.vertices))), firme, "REPLACE"); s.vertex_group_mass = "postura"; s.pin_stiffness = 1.0
            _fijar(ob, cuadros); c2 = sum((v.co for v in ob.data.vertices), Vector()) / max(1, len(ob.data.vertices)); zz = [v.co.z for v in ob.data.vertices]
            if (c2 - cen).length > lejos or max(zz) - min(zz) > 0.75 or min(zz) < z0 - 0.35 or any(z != z for z in zz): raise RuntimeError("se ha ido")
        except Exception as e_:
            print("sin asentar", ob.name, e_)
            for v, q in zip(ob.data.vertices, antes): v.co = q
            _sin_costura(ob); ob.matrix_world = M0
        for p in ob.data.polygons: p.use_smooth = True
        ob["blanda"] = 1; bpy.context.view_layer.update(); ob.modifiers.new("choque", "COLLISION"); ob.collision.thickness_outer = 0.006; ob.collision.cloth_friction = 20; H.append(ob)
    for ob in H:
        _sin_costura(ob); sb = ob.modifiers.new("s", "SUBSURF"); sb.levels = sb.render_levels = 1
    for t_ in telas: t_.modifiers.remove(t_.modifiers["choque"])
    for t_ in T: bpy.data.objects.remove(t_)
    return piezas


def cojines_blandos(P, nm):
    """los cojines sueltos de un sofá o un sillón, asentados: chocan con su asiento, su respaldo y sus brazos de verdad"""
    B = [p for p in P if p.type == "MESH" and p.name.startswith(nm + "_cojin")]
    if not B or not E["render"].get("cojines_blandos", True): return P
    try:
        bpy.context.view_layer.update(); R = [p for p in P if p not in B and p.type == "MESH" and 40 < len(p.data.vertices) < 9000 and "_pata" not in p.name]; cen = lambda k: [sum((p.matrix_world @ v.co for v in p.data.vertices), Vector()) / len(p.data.vertices) for p in R if k in p.name]; A, D = cen("_asiento"), cen("_respaldo")
        if not A or not R: return P
        f = sum(A, Vector()) / len(A) - (sum(D, Vector()) / len(D) if D else sum((b.location for b in B), Vector()) / len(B)); f.z = 0.0
        if f.length < 0.03: return P
        f.normalize(); asentar(B, [], R, hacia=(f.x, f.y, 0.15), lejos=0.34, **{**dict(cuadros=30, presion=9.0, peso=0.25, firme=0.15), **json.loads(os.environ.get("COJIN", "{}"))})
    except Exception as e_: print("cojines sin asentar", type(e_).__name__, e_)
    return P


def ablandar(P, nm, cuanto, semilla=0):
    """el asiento y el respaldo de un sofá, tan hundidos y arrugados como se ven: el asiento cede en medio y la tela hace pliegues; el canto, con su vivo, se queda en su sitio"""
    c = min(1.0, max(0.0, (cuanto - 0.15) / 0.70))
    if c < 0.08: return P
    for k, ob in enumerate(p for p in P if p.type == "MESH" and (p.name.startswith(nm + "_asiento") or p.name.startswith(nm + "_respaldo")) and "_vivo" not in p.name and 200 < len(p.data.vertices) < 6000):
        try:
            for m_ in list(ob.modifiers): ob.modifiers.remove(m_)
            sb = ob.modifiers.new("s", "SUBSURF"); sb.levels = sb.render_levels = 2; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); ob.modifiers.clear(); ob.data = me
            n = len(me.vertices); V = np.empty(3 * n); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3); N = np.empty(3 * n); me.vertices.foreach_get("normal", N); N = N.reshape(-1, 3); a, b = np.abs(V[:, 0]).max(), np.abs(V[:, 1]).max(); u, v = np.abs(V[:, 0]) / a, np.abs(V[:, 1]) / b; z0, z1 = V[:, 2].min(), V[:, 2].max()
            r_ = lambda q: np.clip(q, 0, 1) ** 2 * (3 - 2 * np.clip(q, 0, 1)); borde = r_(np.minimum(1 - u, (1 - v) * b / a) * a / 0.07); arriba = r_((V[:, 2] - (z0 + z1) / 2) / max(1e-3, (z1 - z0) / 2) * 1.6)
            h = arrugas(V[:, 0], V[:, 1], 0.25 + 0.75 * c, semilla * 7 + k); h = (h - np.median(h)) * (0.25 + 0.75 * borde) * (0.55 + 0.45 * c); hunde = 0.0 if "_respaldo" in ob.name else 0.032 * c * np.exp(-((u / 0.62) ** 2 + (v / 0.62) ** 2)) * borde * arriba
            V = V + N * h[:, None]; V[:, 2] -= hunde; me.vertices.foreach_set("co", V.ravel()); me.update()
            for p in me.polygons: p.use_smooth = True
        except Exception as e_: print("sofá sin ablandar", ob.name, type(e_).__name__, e_)
    return P


def tela_de_la_foto(P, o):
    """al asiento y al respaldo, la tela que tienen en las fotos, cada cosa en su sitio (blandura.su_tela)"""
    f = o.get("sofa_foto"); nm = f"obj{o['id']}"
    if not f or not os.path.exists(os.path.join(TEX, f["asiento"])): return P
    c = (o.get("colores") or [o["color"]])[0]; bpy.context.view_layer.update()
    for q in ("asiento", "respaldo"):
        if not f.get(q) or not os.path.exists(os.path.join(TEX, f[q])): continue
        M = mat(f"{nm}_foto_{q}", c, img=f[q], uv=True, ext="MIRROR", rough=0.92, sheen=0.35, pbr="tela_sofa", pbr_tile=0.35, pbr_normal=0.5)
        for ob in P:
            if ob.type != "MESH" or not ob.name.startswith(f"{nm}_{q}") or "_vivo" in ob.name: continue
            me = ob.data; W = ob.matrix_world; R = W.to_3x3(); V = [W @ v.co for v in me.vertices]; l = me.uv_layers[0] if me.uv_layers else me.uv_layers.new(name="UVMap"); me.uv_layers.active = l; zt = max(v.z for v in V); sg = f["respaldo_a"]; me.materials.clear(); me.materials.append(M)
            for p in me.polygons:
                p.material_index = 0; n = R @ p.normal
                for i in p.loop_indices:
                    v = V[me.loops[i].vertex_index]
                    if q == "asiento": y = v.y + (math.copysign(zt - v.z, n.y) if abs(n.z) < 0.5 and abs(n.y) > abs(n.x) else 0.0); x = v.x + (math.copysign(zt - v.z, n.x) if abs(n.z) < 0.5 and abs(n.x) >= abs(n.y) else 0.0); l.data[i].uv = (x / f["ancho"] + 0.5, y / f["fondo"] + 0.5)
                    else: l.data[i].uv = (sg * v.x / f["ancho"] + 0.5, (v.z - f["z"]) / f["alto"])
    return P


def mantel_caido(n, C, ex, ey, z1, cae, m, semilla=0, cuadros=70):
    """(1 ene) un mantel de verdad: un paño mayor que la mesa que se deja caer encima. Los pliegues salen solos, donde sobra tela; en las mesas de esquinas, la punta cuelga más. C: el borde de la tapa. → la malla, o None si algo va mal"""
    T = ob = None
    try:
        r = random.Random(semilla * 7 + 3); oval = len(C) > 40 and abs(max(math.hypot(x / ex, y / ey) for x, y in C) - min(math.hypot(x / ex, y / ey) for x, y in C)) < 0.08; z = z1 + 0.008; vs, fs, paso = [], [], 0.022
        if oval:                                                              # redondo u ovalado: en anillos
            k = 96 if ex + ey < 1.3 else 144; R = [i / 10 for i in range(1, 11)] + [1 + (j + 1) * paso / min(ex, ey) for j in range(int(cae / paso))]; vs = [(0.0, 0.0, z)] + [(ex * q * math.cos(2 * math.pi * i / k) if q <= 1 else (ex + (q - 1) * min(ex, ey)) * math.cos(2 * math.pi * i / k), ey * q * math.sin(2 * math.pi * i / k) if q <= 1 else (ey + (q - 1) * min(ex, ey)) * math.sin(2 * math.pi * i / k), z + r.uniform(0, 0.002)) for q in R for i in range(k)]
            fs = [(0, 1 + i, 1 + (i + 1) % k) for i in range(k)] + [(1 + j * k + i, 1 + (j + 1) * k + i, 1 + (j + 1) * k + (i + 1) % k, 1 + j * k + (i + 1) % k) for j in range(len(R) - 1) for i in range(k)]
        else:
            a, b = ex + cae, ey + cae; nx, ny = int(2 * a / paso), int(2 * b / paso); vs = [(-a + 2 * a * i / nx, -b + 2 * b * j / ny, z + r.uniform(0, 0.002)) for j in range(ny + 1) for i in range(nx + 1)]; fs = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
        if len(vs) > 24000: return None
        c = len(C); T = malla(n + "_molde", [(x, y, z1 - 0.03) for x, y in C] + [(x, y, z1) for x, y in C], [tuple(range(c))[::-1], tuple(range(c, 2 * c))] + [(i, (i + 1) % c, c + (i + 1) % c, c + i) for i in range(c)], [m]); T.modifiers.new("choque", "COLLISION"); T.collision.thickness_outer = 0.004; T.collision.cloth_friction = 30; T.collision.use_culling = False
        ob = malla(n, vs, fs, [m], suave=True); q = ob.modifiers.new("tela", "CLOTH"); s = q.settings; s.quality = 6; s.mass = 0.25; s.tension_stiffness = 18; s.compression_stiffness = 12; s.shear_stiffness = 3; s.bending_stiffness = 0.04; s.air_damping = 1.5; q.collision_settings.distance_min = 0.004; q.collision_settings.collision_quality = 3
        g_ = ob.vertex_groups.new(name="quieto"); g_.add([i for i, v in enumerate(vs) if math.hypot(v[0] / ex, v[1] / ey) < 0.55], 1.0, "REPLACE"); s.vertex_group_mass = "quieto"; _fijar(ob, cuadros); zz = [v.co.z for v in ob.data.vertices]
        if any(v != v for v in zz) or min(zz) < z1 - 2.2 * cae - 0.05 or min(zz) > z1 - 0.4 * cae or max(zz) > z1 + 0.05: raise RuntimeError(f"no cae bien ({min(zz):.2f}, {max(zz):.2f})")
        _sin_costura(ob); so = ob.modifiers.new("g", "SOLIDIFY"); so.thickness = 0.0016; so.offset = 1; sb = ob.modifiers.new("s", "SUBSURF"); sb.levels = sb.render_levels = 1; ob["blanda"] = 1; return ob
    except Exception as e_:
        print("mantel sin caer:", type(e_).__name__, e_)
        if ob: bpy.data.objects.remove(ob)
        return None
    finally:
        if T: bpy.data.objects.remove(T)
