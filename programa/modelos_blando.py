# (31 dic, Pol: «las almohadas son súper rígidas… como si la cama la hicieras con aluminio») se carga dentro de constructor_blender.py (exec): lo blando, con su peso


def _hornear(ob):
    """lo que tiene de giro y de sitio, a la malla: así el peso tira hacia abajo de verdad"""
    bpy.context.view_layer.update(); bpy.context.evaluated_depsgraph_get(); M = ob.matrix_world.copy(); ob.data.transform(M); ob.matrix_world = Matrix(); ob.data.update(); return ob


def _sin_costura(ob):
    for g_ in list(ob.vertex_groups): ob.vertex_groups.remove(g_)
    for m_ in list(ob.modifiers): ob.modifiers.remove(m_)


def _separar(ob, H, paso=0.015, tope=0.24):
    """que no nazca metido dentro de otro: se sube hasta que no se tocan (la tela, si empieza cruzada, se hace un gurruño)"""
    from mathutils.bvhtree import BVHTree
    A = [BVHTree.FromPolygons([tuple(v.co) for v in q.data.vertices], [tuple(p.vertices) for p in q.data.polygons]) for q in H]; C = [tuple(p.vertices) for p in ob.data.polygons]; s = 0.012
    while s < tope and any(BVHTree.FromPolygons([(v.co.x, v.co.y, v.co.z + s) for v in ob.data.vertices], C).overlap(a) for a in A): s += paso
    for v in ob.data.vertices: v.co.z += s


def asentar(piezas, topes, telas=(), cuadros=40, presion=12.0, peso=0.30, doblez=0.10):
    """almohadas y cojines ya colocados: cada uno, de abajo arriba, es una funda con relleno flojo que cae por su peso, se aplasta contra el colchón, se dobla en el cabecero y se amolda a los de debajo. topes: cajas (x0, x1, y0, y1, z0, z1)"""
    if not piezas: return piezas
    m = piezas[0].data.materials[0]; T = [caja("tope", *t_, m, bev=0.012) for t_ in topes]; bpy.context.view_layer.update()
    for t_ in T: t_.modifiers.new("choque", "COLLISION"); t_.collision.thickness_outer = 0.006; t_.collision.cloth_friction = 25
    for t_ in telas: t_.modifiers.new("choque", "COLLISION"); t_.collision.thickness_outer = 0.006; t_.collision.cloth_friction = 25
    H = []
    for ob in sorted(piezas, key=lambda p: p.location.z):
        antes = [tuple(v.co) for v in ob.data.vertices]; M0 = ob.matrix_world.copy(); mo = [(q.type, getattr(q, "levels", 1)) for q in ob.modifiers]
        try:
            _sin_costura(ob); _hornear(ob); z0 = min(v.co.z for v in ob.data.vertices); alto = [v.co.z for v in ob.data.vertices]; cen = sum((v.co for v in ob.data.vertices), Vector()) / len(alto)
            an = max(max(v.co[k] for v in ob.data.vertices) - min(v.co[k] for v in ob.data.vertices) for k in (0, 1)); chico = an < 0.56; _separar(ob, H)
            c = ob.modifiers.new("tela", "CLOTH"); s = c.settings; s.quality = 5; s.mass = peso; s.tension_stiffness = 14; s.compression_stiffness = 6; s.shear_stiffness = 4; s.bending_stiffness = 0.35 if chico else doblez; s.tension_damping = s.compression_damping = 8; s.air_damping = 2.5
            s.use_pressure = True; s.uniform_pressure_force = 2.0 * presion if chico else presion; s.use_pressure_volume = False; c.collision_settings.use_collision = True; c.collision_settings.collision_quality = 3; c.collision_settings.distance_min = 0.006; c.collision_settings.use_self_collision = False
            _fijar(ob, cuadros); c2 = sum((v.co for v in ob.data.vertices), Vector()) / max(1, len(ob.data.vertices)); zz = [v.co.z for v in ob.data.vertices]
            if (c2 - cen).length > 0.30 or max(zz) - min(zz) > 0.75 or min(zz) < z0 - 0.35 or any(z != z for z in zz): raise RuntimeError("se ha ido")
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
