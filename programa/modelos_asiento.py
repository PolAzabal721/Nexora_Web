# (31 dic) se carga dentro de constructor_blender.py (exec): el asiento con su propia foto encima (asiento_foto.py)
_silla_sin_foto = silla_segun


def uv_de_asiento(ob, te):
    """la foto cae sobre el asiento centrada y derecha (arriba = hacia el respaldo); por los lados sigue hacia abajo, en espejo"""
    me = ob.data; l = me.uv_layers[0] if me.uv_layers else me.uv_layers.new(name="UVMap"); me.uv_layers.active = l; D = ob.location; zt = max(v.co.z for v in me.vertices)
    for p in me.polygons:
        n = p.normal; lado = abs(n.z) < 0.5; ex = abs(n.x) > abs(n.y)
        for i in p.loop_indices:
            v = me.vertices[me.loops[i].vertex_index].co; x, y = v.x + D.x, v.y + D.y; b = zt - v.z if lado else 0.0
            if lado and ex: x += math.copysign(b, n.x)
            elif lado: y += math.copysign(b, n.y)
            l.data[i].uv = (x / te["ancho"] + 0.5, y / te["fondo"] + 0.5)


def silla_segun(o, ex, ey, z0, z1):
    te = o.get("asiento_foto")
    if not te or not os.path.exists(os.path.join(TEX, te["img"])): return _silla_sin_foto(o, ex, ey, z0, z1)
    P = _silla_sin_foto(o, ex, ey, z0, z1); nm = f"obj{o['id']}"; A = [p for p in P if p.type == "MESH" and "_asiento" in p.name]
    if not A: return P
    M = mat(nm + "_asiento_foto", te["color"], img=te["img"], uv=True, ext="MIRROR", rough=0.92, sheen=0.35, pbr="tela_cojin", pbr_tile=0.3, pbr_normal=0.5)
    if o.get("estilo") in ("palillos", "cruz", "rejilla", "plegable", "taburete") and not o.get("tapizada"):      # el asiento es de madera: el dibujo es de un cojín puesto encima
        q = A[0]; X = [v.co.x + q.location.x for v in q.data.vertices]; Y = [v.co.y + q.location.y for v in q.data.vertices]; h = max(v.co.z + q.location.z for v in q.data.vertices); A = cojin_cosido(nm + "_cojin_asiento", min(X) + 0.008, max(X) - 0.008, min(Y) + 0.004, max(Y) - 0.030, h - 0.004, h + 0.026, M, r=0.026, abomba=0.012, lado=0.006, arruga=0.001, semilla=o["id"]); P += A
    for p in A:
        for i in range(len(p.data.materials)): p.data.materials[i] = M
        uv_de_asiento(p, te)
    return P


_sofa_duro = sofa_segun


def sofa_segun(o, ex, ey, z0, z1): nm = f"obj{o['id']}"; return cojines_blandos(tela_de_la_foto(ablandar(_sofa_duro(o, ex, ey, z0, z1), nm, float(o.get("blandura", 0.35)), o["id"]), o), nm)      # (31 dic) y sus cojines, asentados por su peso
