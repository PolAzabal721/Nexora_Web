# (25 dic) Cómo se apoya el mueble en el suelo, con el contorno medido en las fotos (bases.py): patas rectas, faldón recortado con sus pies, o hasta abajo. Lo carga constructor_blender.py con exec.
# Marco del mueble: x a lo ancho, el frente en y = −F, la trasera en y = +F
def base_vista(nm, W, F, z0, q, m):
    """→ (piezas, a qué altura empieza el cuerpo)"""
    if q["tipo"] == "suelo": zb = z0 + 0.06; return [caja(nm + "_zocalo", -W + 0.003, W - 0.003, -F + 0.003, F, z0, zb, m, bev=0.003)], zb
    al = q["alto"]; pie = max(0.022, min(q["pie"], 0.35 * W))
    if q["tipo"] == "patas":                                                  # cuatro patas rectas, a ras del cuerpo
        zb = z0 + al; g_ = min(0.085, pie); return [caja(nm + "_pata", *sorted((sx * W, sx * (W - g_))), *((-F, -F + g_) if d else (F - g_, F)), z0, zb + 0.003, m, bev=0.002) for sx in (-1, 1) for d in (1, 0)], zb
    H_ = [(2 * W * u, h) for u, h in q["perfil"]]; zt = z0 + max(h for _, h in H_) + 0.010; e = 0.021; medio = [p for p in H_ if p[0] <= W + 1e-6]
    P = [_solido(nm + "_faldon", [(-W + x, z0 + h) for x, h in H_], -F, -F + e, zt, m, bev=0.0015)]      # delante, con su recorte
    D = 2 * F; lado = [p for p in medio if p[0] < 0.46 * D]                   # a los lados, el mismo pie y la misma curva
    if lado and D > 0.12:
        q_ = [(-F + d, z0 + h) for d, h in lado]; q_ += [(-y, z) for y, z in reversed(q_)]; q_ = [(max(-F + e, y), z) for y, z in q_]; pf = q_ + [(F, zt), (-F + e, zt)]; k = len(pf)
        for sx in (-1, 1):
            xa, xb = sorted((sx * W, sx * (W - e))); ob = malla(nm + "_faldon", [(xa, y, z) for y, z in pf] + [(xb, y, z) for y, z in pf], [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)], [m]); bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free(); P.append(ob)
    g_ = min(0.07, pie)                                                       # el pie tiene su grueso por dentro
    for sx in (-1, 1):
        for y in ((-F + 0.004, -F + g_), (F - g_, F - 0.004)): P.append(caja(nm + "_pie", *sorted((sx * (W - 0.004), sx * (W - g_))), *y, z0, zt, m))
    return P, zt
