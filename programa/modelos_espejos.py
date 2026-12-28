# (26 dic) El espejo con su forma (contornos.py): en arco, octogonal, veneciano… Marco de pared: x a lo largo, −y hacia la habitación, z hacia arriba
def _vuelta(xc, z0, P):
    """los dos lados de un perfil [(altura, medio ancho)], en una vuelta: sube por la derecha y baja por la izquierda"""
    D = [(xc + w, z0 + z) for z, w in P]; I = [(xc - w, z0 + z) for z, w in P][::-1]; Q = []
    for q in D + I:
        if not Q or math.hypot(q[0] - Q[-1][0], q[1] - Q[-1][1]) > 1e-4: Q.append(q)
    return Q if math.hypot(Q[0][0] - Q[-1][0], Q[0][1] - Q[-1][1]) > 1e-4 else Q[:-1]


def _placa(n, V, y, m, agujero=None):
    """una placa plana con la forma de V (y un agujero): se triangula sola"""
    bm = bmesh.new(); E_ = []
    for C in [V] + ([agujero] if agujero else []):
        v = [bm.verts.new((x, y, z)) for x, z in C]; E_ += [bm.edges.new((v[i], v[(i + 1) % len(v)])) for i in range(len(v))]
    bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=E_); bm.normal_update()
    if sum(f.normal.y * f.calc_area() for f in bm.faces) > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    me = bpy.data.meshes.new(n); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(n, me); bpy.context.collection.objects.link(ob); ob.data.materials.append(m); return ob


def _canto(n, V, y0, y1, m):
    k = len(V); ob = malla(n, [(x, y0, z) for x, z in V] + [(x, y1, z) for x, z in V], [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)], [m]); return ob


def espejo_de_contorno(n, c, m_marco):
    """c["contorno"]: dict(centro, z0, fuera=[(alto, medio ancho)], dentro=[…], de_espejo) en metros de la pared"""
    q = c["contorno"]; F, D = _vuelta(q["centro"], q["z0"], q["fuera"]), _vuelta(q["centro"], q["z0"], q["dentro"]) if q.get("dentro") else None; ES = m_espejo(); g = 0.022
    if not D: return [_placa(n + "_cristal", F, -0.012, ES), _canto(n + "_canto", F, -0.012, 0.0, mat("canto_espejo", (150, 158, 158), metal=0.6, rough=0.3))]
    if q.get("de_espejo"):                                                     # veneciano: el marco también es espejo, biselado, con sus junquillos de plata
        PL = mat("plata_vieja", (176, 178, 176), metal=1.0, rough=0.22); M2 = mat("espejo_marco", (206, 212, 212), metal=1.0, rough=0.06)
        def aro(V, r, y): return _tubo(n + "_junquillo", [(x, y, z) for x, z in V], r, PL, cerrado=True, seg=10)
        return [_placa(n + "_marco", F, -g, M2, D), _canto(n + "_canto", F, -g, 0.0, PL), aro(F, 0.0042, -g), aro(D, 0.0055, -g - 0.001), _placa(n + "_cristal", D, -g + 0.006, ES)]
    P = [_placa(n + "_marco", F, -g, m_marco, D), _canto(n + "_canto", F, -g, 0.0, m_marco), _canto(n + "_canto", D, -0.010, -g, m_marco), _placa(n + "_cristal", D, -0.010, ES)]
    for p in P[1:3]:
        bm = bmesh.new(); bm.from_mesh(p.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(p.data); bm.free()
    return P + [_tubo(n + "_filo", [(x, -g, z) for x, z in F], 0.0030, m_marco, cerrado=True, seg=8), _tubo(n + "_filo", [(x, -g, z) for x, z in D], 0.0026, m_marco, cerrado=True, seg=8)]
