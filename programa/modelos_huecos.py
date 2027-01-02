# (1 ene, Pol) los huecos del techo y del suelo: la ventana de techo con su cajón, la escalera que baja y su barandilla de cristal (lo exec-uta constructor_blender.py, usa sus ayudas; los datos, de huecos.py)
def agujerear(ob, r):
    """quita de un plano tumbado lo que cae dentro del rectángulo r = (x0, x1, y0, y1)"""
    bm = bmesh.new(); bm.from_mesh(ob.data); x0, x1, y0, y1 = r
    for co, no in (((x0, 0, 0), (1, 0, 0)), ((x1, 0, 0), (1, 0, 0)), ((0, y0, 0), (0, 1, 0)), ((0, y1, 0), (0, 1, 0))): bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, dist=1e-5)
    fuera = [f for f in bm.faces if x0 < f.calc_center_median().x < x1 and y0 < f.calc_center_median().y < y1]; n = len(fuera); bmesh.ops.delete(bm, geom=fuera, context="FACES"); bm.to_mesh(ob.data); bm.free(); return n


def tubo_recto(n, a, b, r, m, lados=16):
    a, b = Vector(a), Vector(b); d = b - a; bpy.ops.mesh.primitive_cylinder_add(vertices=lados, radius=r, depth=d.length, location=(a + b) / 2); o = bpy.context.object; o.name = n; o.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = len(p.vertices) == 4
    return o


def hacer_huecos(E, H, techo, suelos, m_techo, m_suelo):
    for k, q in enumerate(E.get("ventanas_techo") or []):
        x0, x1, y0, y1 = q["x0"], q["x1"], q["y0"], q["y1"]
        if not agujerear(techo, (x0, x1, y0, y1)): continue
        z = H + max(0.45, min(1.2, q["fondo"])); v = [(x, y, h) for h in (H, z) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]; malla(f"hueco_techo_{k}", v, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], [m_techo])
        mk = mat("marco_ventana_techo", (232, 232, 230), rough=0.45); g = 0.055
        for a in ((x0, x1, y0, y0 + g), (x0, x1, y1 - g, y1), (x0, x0 + g, y0, y1), (x1 - g, x1, y0, y1)): caja(f"marco_techo_{k}", *a, z - 0.03, z + 0.03, mk, bev=0.004)
        malla(f"cristal_techo_{k}", [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(3, 2, 1, 0)], [mat("cielo_ventana_techo", (52, 56, 64), rough=0.08)])
    h = E.get("hueco_escalera")
    if not h: return
    x0, x1, y0, y1 = h["x0"], h["x1"], h["y0"], h["y1"]
    if not sum(agujerear(s, (x0, x1, y0, y1)) for s in suelos): return
    e, sg, hu, ta = h["eje"], h["sentido"], h["huella"], h["tabica"]; bl = mat("zanca_blanca", (226, 225, 221), rough=0.5); mp = acabado("escalon_bajada", h["color"], rough=0.4, madera=True) if h.get("material") == "madera" else mat("escalon_bajada", h["color"], rough=0.35) if h.get("material") == "piedra" else m_suelo; mt_ = mp if h.get("material") == "madera" else bl; ab = -2.7; L = (x1 - x0) if e == 0 else (y1 - y0); ini = (x0 if sg > 0 else x1) if e == 0 else (y0 if sg > 0 else y1)
    v = [(x, y, z) for z in (ab, 0.0) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]; malla("caja_escalera", v, [(4, 5, 1, 0), (5, 6, 2, 1), (6, 7, 3, 2), (7, 4, 0, 3), (0, 1, 2, 3)], [bl])
    for k in range(1, min(int(L / hu), int(2.5 / ta)) + 1):
        u = sorted((ini + sg * (k - 1) * hu - (0.02 if sg > 0 else -0.02), ini + sg * k * hu)); r = (*u, y0 + 0.02, y1 - 0.02) if e == 0 else (x0 + 0.02, x1 - 0.02, *u); caja(f"escalon_{k}", *r, -k * ta - 0.04, -k * ta, mp, bev=0.004)
        c = ini + sg * (k - 1) * hu; c = (c - 0.008, c + 0.008); r = (*c, y0 + 0.02, y1 - 0.02) if e == 0 else (x0 + 0.02, x1 - 0.02, *c); caja(f"tabica_{k}", *r, -k * ta, -(k - 1) * ta - 0.02, mt_)
    ac = mat("acero_barandilla", (196, 197, 198), metal=1.0, rough=0.28); pasamanos = False
    for k, b in enumerate(h.get("barandillas") or []):
        a0, b0, a1, b1 = b["lado"]; lx = abs(a1 - a0) > abs(b1 - b0); r = (min(a0, a1), max(a0, a1), b0 - 0.006, b0 + 0.006) if lx else (a0 - 0.006, a0 + 0.006, min(b0, b1), max(b0, b1)); z = (r[0], r[1], b0 - 0.03, b0 + 0.03) if lx else (a0 - 0.03, a0 + 0.03, r[2], r[3]); caja(f"zocalo_cristal_{k}", *z, -0.20, 0.045, bl, bev=0.003)
        if b["como"] == "cristal": caja(f"barandilla_cristal_{k}", *r, 0.03, 1.05, vidrio_fino("cristal_barandilla", (246, 251, 248)), bev=0.002)
        else:
            n = max(2, int(max(r[1] - r[0], r[3] - r[2]) / 0.11)); mb = mat("barrote_blanco", (232, 231, 228), rough=0.4)
            for i in range(n + 1): f = i / n; px, py = a0 + f * (a1 - a0), b0 + f * (b1 - b0); caja(f"barrote_{k}_{i}", px - 0.016, px + 0.016, py - 0.016, py + 0.016, 0.04, 0.95, mb)
            tubo_recto(f"pasamanos_{k}", (a0, b0, 0.97), (a1, b1, 0.97), 0.028, mb)
        if b["como"] == "cristal" and (lx == (e == 0)) and not pasamanos:    # el pasamanos, por dentro, bajando con los escalones
            pasamanos = True; d = 0.06 if (b0 if lx else a0) < ((y0 + y1) / 2 if lx else (x0 + x1) / 2) else -0.06; la = min(L - 0.1, 2.4); p = lambda s, zz: (ini + sg * s, b0 + d, zz) if lx else (a0 + d, ini + sg * s, zz); z_ = lambda s: 0.92 - s * ta / hu
            tubo_recto("pasamanos_escalera", p(0.02, z_(0.02)), p(la, z_(la)), 0.021, ac)
            for s in (0.12, 0.62): tubo_recto("soporte_pasamanos", p(s, z_(s)), (p(s, 0)[0], b0, z_(s)) if lx else (a0, p(s, 0)[1], z_(s)), 0.009, ac)
