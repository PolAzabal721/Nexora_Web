# (25 dic) Cómo se apoya el mueble en el suelo, con el contorno medido en las fotos (bases.py): patas rectas, faldón recortado con sus pies, o hasta abajo. Lo carga constructor_blender.py con exec.
# Marco del mueble: x a lo ancho, el frente en y = −F, la trasera en y = +F
def base_vista(nm, W, F, z0, q, m):
    """→ (piezas, a qué altura empieza el cuerpo)"""
    if q["tipo"] == "suelo": zb = z0 + 0.06; return [caja(nm + "_zocalo", -W + 0.003, W - 0.003, -F + 0.003, F, z0, zb, m, bev=0.003)], zb
    if q["tipo"] == "pies":                                                   # (30 dic) patas con su forma, y el faldón de abajo
        zb = z0 + q["alto"]; g_ = min(0.034, max(0.022, 0.012 + 0.10 * q["alto"])); d = g_ + 0.012; P = [caja(nm + "_faldon", -W + 0.004, W - 0.004, -F + 0.004, F - 0.002, zb - min(0.030, 0.3 * q["alto"]), zb + 0.003, m, bev=0.003)]
        for sx in (-1, 1):
            for sy in (-1, 1): P += pata_de_forma(nm + "_pata", q["forma"], sx * (W - d), sy * (F - d), z0, zb - 0.002, m, sx, sy, gr=g_)
        return P, zb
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


def pata_de_forma(n, k, x, y, z0, z1, m, sx=1, sy=1, gr=None):
    """(30 dic) una pata con su forma, de z0 a z1, con el centro de arriba en (x, y); sx, sy: hacia qué esquina mira. torneadas, curvas (cabriolé), finas (en punta), bola o rectas"""
    h = z1 - z0; g = gr or min(0.036, max(0.017, 0.012 + 0.032 * h)); L = min(0.12, 0.22 * h)
    if k == "torneadas" and h > 0.18:                                         # taco cuadrado arriba, cuello, vientre y pie
        p = [(0.62, 0.0), (0.70, 0.02), (0.78, 0.05), (0.55, 0.09), (0.50, 0.12), (0.72, 0.17), (0.66, 0.30), (0.86, 0.52), (1.02, 0.70), (0.92, 0.80), (0.58, 0.86), (0.82, 0.90), (0.82, 0.93), (0.60, 0.96), (0.90, 1.0)]
        return [caja(n, x - g, x + g, y - g, y + g, z1 - L, z1, m, bev=0.003), torno(n, [(r * g, z0 + t * (h - L)) for r, t in p], m, c=(x, y, 0), seg=28)]
    if k == "curvas":                                                         # la rodilla hacia fuera, el tobillo hacia dentro y el pie otra vez fuera
        q = min(0.030, 0.10 * h + 0.008); S = [(0.0, 0.55, 1.05), (0.05, 0.62, 1.10), (0.12, 0.20, 0.72), (0.28, -0.55, 0.56), (0.48, -0.35, 0.68), (0.68, 0.45, 0.95), (0.82, 0.85, 1.18), (0.93, 0.45, 1.25), (1.0, 0.0, 1.20)]
        return [loft(n, [(z0 + t * h, x + sx * q * d, y + sy * q * d, g * r, g * r, 2.6) for t, d, r in S], m, seg=28, exp=2.6)]
    if k == "finas": return [loft(n, [(z0, x + sx * 0.10 * h * 0.25, y + sy * 0.10 * h * 0.25, 0.42 * g, 0.42 * g, 2.0), (z1, x, y, g, g, 2.0)], m, seg=24)]
    if k in ("bola", "torneadas"):
        r = min(0.048, max(0.026, 0.52 * h)); return [torno(n, [(0.55 * r, z0), (0.80 * r, z0 + 0.10 * h), (r, z0 + 0.38 * h), (0.92 * r, z0 + 0.58 * h), (0.52 * r, z0 + 0.78 * h), (0.70 * r, z0 + 0.86 * h), (0.74 * r, z1)], m, c=(x, y, 0), seg=32)]
    return [caja(n, x - g, x + g, y - g, y + g, z0, z1, m, bev=0.003)]
