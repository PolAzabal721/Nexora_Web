# Modelos de calidad (los mismos del salón hecho a mano), ajustados solos a las medidas y colores de cada mueble.
# Se ejecuta dentro de constructor_blender.py (usa sus mat, caja, cil, malla, blando, link…).
# Cada función recibe el objeto (o) y su caja local (centrada en 0, eje x = lado largo) y devuelve las piezas.
# Convenciones locales: +y = lado de la pared ("detras"); para sillas, +y = respaldo.
import math, random
from mathutils import Vector, Matrix

PT = os.path.join(AQUI_PROG, "plantillas_tex")


def tex(nombre):
    return os.path.join(PT, nombre)


ALBEDO = 0.85   # el color de las fotos sale más claro que el color real del material (la cámara del móvil sube la exposición)


def alb(col):
    return tuple(int(c * ALBEDO) for c in col[:3])


def tinte(col, base):
    """multiplicador para llevar una textura (de color medio 'base') al color real medido"""
    return tinte_lineal(col, base)


def torno(n, perfil, m, c=(0, 0, 0), seg=24, tapas=True):
    me = bpy.data.meshes.new(n); bm = bmesh.new(); anillos = []
    for r, z in perfil:
        anillos.append([bm.verts.new((c[0] + r * math.cos(2 * math.pi * i / seg), c[1] + r * math.sin(2 * math.pi * i / seg), c[2] + z)) for i in range(seg)])
    for a, b in zip(anillos, anillos[1:]):
        for i in range(seg): bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    if tapas and perfil[0] != perfil[-1]:                                     # (un aro o una pantalla no llevan tapa: salía un disco cerrado)
        try: bm.faces.new(anillos[0][::-1]); bm.faces.new(anillos[-1])
        except Exception: pass
    bm.to_mesh(me); bm.free(); ob = link(bpy.data.objects.new(n, me)); me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    return ob


def blando_pro(n, x0, x1, y0, y1, z0, z1, m, r=0.05, ruido=0.008, cast=0.0):
    o = caja(n, x0, x1, y0, y1, z0, z1, m)
    c = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    for v in o.data.vertices: v.co -= c
    o.location = c
    b = o.modifiers.new("bev", "BEVEL"); b.width = min(r, (x1 - x0) / 3, (y1 - y0) / 3, (z1 - z0) / 3); b.segments = 4; b.limit_method = "NONE"
    s = o.modifiers.new("sub", "SUBSURF"); s.levels = 2; s.render_levels = 3
    if cast:
        cm = o.modifiers.new("hinchado", "CAST"); cm.factor = cast; cm.use_z = True
    if ruido:
        tx = bpy.data.textures.new(n + "_tx", "CLOUDS"); tx.noise_scale = 0.12
        d = o.modifiers.new("disp", "DISPLACE"); d.texture = tx; d.strength = ruido; d.mid_level = 0.5
    for p in o.data.polygons: p.use_smooth = True
    return o


# ------------------------------------------------------------------ silla tipo Eames DSW (tapizada con capitoné o lisa)
def silla_pro(o, ex, ey, z0, z1):
    col = o["color"]; nm = f"obj{o['id']}"
    tap = o.get("tapizada", True)
    if tap:
        CAPI = mat(f"capitone_{nm}", col, img=tex("capitone_col.jpg"), uv=True, rough=0.38, coat=0.15, tint=tinte(col, (225, 221, 211)), ext="REPEAT")
    else:
        CAPI = mat(f"concha_{nm}", col, rough=0.3, coat=0.2)
    TXC = bpy.data.textures.get("capitone_alt") or bpy.data.textures.new("capitone_alt", "IMAGE")
    if TXC.image is None: TXC.image = bpy.data.images.load(tex("capitone_alt.png"), check_existing=True)
    VAR = mat("varilla", (18, 18, 18), metal=1.0, rough=0.4)
    HAYA = mat("haya", o.get("color_patas", (208, 168, 112)), rough=0.45, bump=0.05)
    esc = (z1 - z0) / 0.82 if 0.6 < z1 - z0 < 1.0 else 1.0   # sillas algo más altas o bajas que la DSW
    nu, nv = 20, 34; me = bpy.data.meshes.new(nm + "_casco"); bm = bmesh.new(); V = []
    pts = [(-0.225, 0.405), (-0.215, 0.428), (-0.17, 0.438), (-0.05, 0.428), (0.07, 0.425), (0.15, 0.44), (0.19, 0.48), (0.205, 0.56), (0.215, 0.66), (0.225, 0.75), (0.23, 0.82)]

    def P(t):
        f = t * (len(pts) - 1); i = min(int(f), len(pts) - 2); r = f - i
        p0 = pts[max(i - 1, 0)]; p1 = pts[i]; p2 = pts[i + 1]; p3 = pts[min(i + 2, len(pts) - 1)]
        return tuple(0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * r + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * r * r + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * r ** 3) for k in (0, 1))
    arco = [0.0]
    for j in range(1, nv + 1):
        a0 = P((j - 1) / nv); a1 = P(j / nv); arco.append(arco[-1] + math.hypot(a1[0] - a0[0], a1[1] - a0[1]))
    for j in range(nv + 1):
        t = j / nv; py, pz = P(t); qy, qz = P(min(t + 0.01, 1)); ry, rz = P(max(t - 0.01, 0)); ty, tz = qy - ry, qz - rz; L = math.hypot(ty, tz); ny, nz = -tz / L, ty / L
        w = 0.225 - 0.035 * math.exp(-((t - 0.62) / 0.08) ** 2) + 0.012 * max(0, t - 0.7)
        fila = []
        for i in range(nu + 1):
            u = -1 + 2 * i / nu; lev = 0.06 * abs(u) ** 3.2 * (0.6 if t < 0.08 else 1)
            fila.append((bm.verts.new((u * w * (1 - 0.08 * abs(u) ** 3), py + ny * lev, z0 + (pz + nz * lev) * esc)), (u * w / 0.48 + 0.5, arco[j] / 0.48)))
        V.append(fila)
    uvl = bm.loops.layers.uv.new()
    for j in range(nv):
        for i in range(nu):
            q = (V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]); f = bm.faces.new([a[0] for a in q])
            for lo, a in zip(f.loops, q): lo[uvl].uv = a[1]
    bm.to_mesh(me); bm.free(); c = link(bpy.data.objects.new(nm + "_casco", me)); me.materials.append(CAPI)
    sb = c.modifiers.new("sub", "SUBSURF"); sb.levels = 2; sb.render_levels = 3
    if tap:
        dp = c.modifiers.new("capi", "DISPLACE"); dp.texture = TXC; dp.texture_coords = "UV"; dp.strength = 0.010; dp.mid_level = 0.0
    for p in me.polygons: p.use_smooth = True
    c2 = link(bpy.data.objects.new(nm + "_carcasa", me.copy())); c2.data.materials.clear(); c2.data.materials.append(mat(f"plastico_{nm}", alb(col), rough=0.3))
    s2 = c2.modifiers.new("sub", "SUBSURF"); s2.levels = 2; s2.render_levels = 2; so = c2.modifiers.new("s", "SOLIDIFY"); so.thickness = 0.010; so.offset = -1
    partes = [c, c2]
    hp = 0.385 * esc

    def pt(sx, sy, zz):
        k = (hp - zz) / hp; return Vector((sx * (0.105 + 0.13 * k), sy * (0.095 + 0.125 * k), z0 + zz))
    perfil = [(0.0, 0.0), (0.0115, 0.0), (0.0125, 0.012), (0.013, 0.05), (0.0145, 0.18), (0.016, 0.33), (0.0165, 0.37), (0.012, 0.385), (0.0, 0.39)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            pb = pt(sx, sy, 0.0); pa = pt(sx, sy, hp); d = pa - pb; L = d.length
            ob = torno(nm + "_pata", [(r, z * L / 0.39) for r, z in perfil], HAYA, c=(0, 0, 0), seg=20)
            ob.rotation_mode = "QUATERNION"; ob.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized()); ob.location = pb; partes.append(ob)
            g_ = torno(nm + "_contera", [(0, 0), (0.0118, 0), (0.0118, 0.008), (0, 0.008)], mat("contera", (235, 235, 232), rough=0.5), c=(0, 0, 0), seg=16)
            g_.rotation_mode = "QUATERNION"; g_.rotation_quaternion = ob.rotation_quaternion; g_.location = pb; partes.append(g_)
            partes.append(cil(nm + "_soporte", (sx * 0.10, sy * 0.09, z0 + 0.405 * esc), (pa.x, pa.y, z0 + 0.37 * esc), 0.008, mat("soporte_silla", (40, 40, 40), metal=1, rough=0.4), seg=10))
    for (ax, ay), (bx, by) in (((-1, -1), (1, -1)), ((-1, 1), (1, 1)), ((-1, -1), (-1, 1)), ((1, -1), (1, 1))):
        partes.append(cil(nm + "_var", pt(ax, ay, hp * 0.935), pt(bx, by, hp * 0.47), 0.0022, VAR, seg=6))
        partes.append(cil(nm + "_var", pt(bx, by, hp * 0.935), pt(ax, ay, hp * 0.47), 0.0022, VAR, seg=6))
    return partes


# ------------------------------------------------------------------ mesa: tablero (color de la foto) + faldón y patas de madera
def mesa_pro(o, ex, ey, z0, z1):
    nm = f"obj{o['id']}"; tx = o.get("texturas", {})
    ct = o.get("color_tablero", o["color"]); cp = o.get("color_patas", (172, 161, 150))
    brillo = sum(ct[:3]) / 3 > 200
    TAB = mat(f"{nm}_tablero", alb(ct), rough=0.12 if brillo else 0.35, coat=0.6 if brillo else 0.2)
    SV = SH = mat(f"{nm}_madera", cp, rough=0.5, pbr="roble_claro", pbr_color=True, pbr_tile=0.6, pbr_normal=0.6)
    e = 0.038; zt = z1
    P = [tablero(o, nm + "_tablero", ex, ey, zt - e, zt, TAB, bev=0.012)]; mx, my = meter_patas(o, ex, ey, 0.07)
    for y0, y1 in ((-ey + my - 0.02, -ey + my), (ey - my, ey - my + 0.02)):
        P.append(caja(nm + "_falda", -ex + mx - 0.02, ex - mx + 0.02, y0, y1, zt - e - 0.09, zt - e, SH))
    for x0, x1 in ((-ex + mx - 0.02, -ex + mx), (ex - mx, ex - mx + 0.02)):
        P.append(caja(nm + "_falda", x0, x1, -ey + my - 0.02, ey - my + 0.02, zt - e - 0.09, zt - e, SH))
    for sx in (-1, 1):
        for sy in (-1, 1):
            x = sx * (ex - mx); y = sy * (ey - my)
            P.append(caja(nm + "_pata", x - 0.035, x + 0.035, y - 0.035, y + 0.035, 0, zt - e, SV, bev=0.004))
    return P


def piel(n, c, gastada=1.0, brillo=0.4):
    """(24 dic) piel: brillo suave y desigual, poro fino y arrugas largas y finas como las que deja el uso"""
    m = mat(n, c, rough=0.46 - 0.16 * brillo, coat=0.08 + 0.26 * brillo, pbr="cuero_blanco", pbr_color=False, pbr_tile=0.42, pbr_normal=0.7); nt = m.node_tree
    if nt.nodes.get("ARRUGAS"): return m
    L = nt.links.new; b = next(q for q in nt.nodes if q.type == "BSDF_PRINCIPLED"); tc = nt.nodes.new("ShaderNodeTexCoord"); su = None
    for esc_, det, dist, fz in ((4.2, 3.0, 1.6, 0.55), (13.0, 4.0, 0.9, 0.35)):   # crestas: donde el ruido cruza su mitad sale una arruga
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = esc_; nz.inputs["Detail"].default_value = det; nz.inputs["Distortion"].default_value = dist; L(tc.outputs["Object"], nz.inputs["Vector"])
        r = nt.nodes.new("ShaderNodeMath"); r.operation = "SUBTRACT"; r.inputs[1].default_value = 0.5; L(nz.outputs[0], r.inputs[0]); a = nt.nodes.new("ShaderNodeMath"); a.operation = "ABSOLUTE"; L(r.outputs[0], a.inputs[0])
        k = nt.nodes.new("ShaderNodeMapRange"); k.inputs["From Min"].default_value = 0.0; k.inputs["From Max"].default_value = 0.075; k.inputs["To Min"].default_value = 0.0; k.inputs["To Max"].default_value = fz; k.interpolation_type = "SMOOTHSTEP"; L(a.outputs[0], k.inputs["Value"])
        if su is None: su = k.outputs[0]
        else: q = nt.nodes.new("ShaderNodeMath"); q.operation = "ADD"; L(su, q.inputs[0]); L(k.outputs[0], q.inputs[1]); su = q.outputs[0]
    bp = nt.nodes.new("ShaderNodeBump"); bp.name = "ARRUGAS"; bp.inputs["Strength"].default_value = 0.36 * gastada; bp.inputs["Distance"].default_value = 0.005; L(su, bp.inputs["Height"]); nr = b.inputs["Normal"]
    if nr.is_linked: L(nr.links[0].from_socket, bp.inputs["Normal"])
    L(bp.outputs[0], nr); return m


# ------------------------------------------------------------------ sofá (recto o en L) acolchado, con cabezales y cojines de colores reales
def sofa_pro(o, ex, ey, z0, z1):
    nm = f"obj{o['id']}"
    cols = o.get("colores") or [o["color"]]
    tela = cols[0]
    te_ = o.get("tela"); TELA = piel(f"{nm}_piel", tela, brillo=o.get("brillo", 0.4)) if o.get("material") == "piel" else mat(f"{nm}_tela", tela, img=te_["img"], tile=(te_["m"], te_["m"]), rough=0.9, sheen=0.5, tint=tinte_lineal(tela, te_["color"], 1.0), pbr="tela_sofa", pbr_tile=0.35, pbr_normal=0.6) if te_ else \
        mat(f"{nm}_tela", tela, rough=0.9, sheen=0.6, pbr="tela_sofa", pbr_color=True, pbr_tile=0.35, pbr_normal=0.8) if "tela_sofa" in BIB else \
        mat(f"{nm}_tela", tela, img=tex("tela_sofa.jpg"), tile=(0.30, 0.30), rough=0.9, sheen=0.6, bump=0.25, tint=tinte(tela, (177, 171, 158)))
    COJ = [mat(f"{nm}_cojin{k}", c, rough=0.95, sheen=0.7, pbr="tela_cojin", pbr_color=True, pbr_tile=0.25, pbr_normal=0.8) for k, c in enumerate(cols[1:4] or [tela])]
    sgn = o.get("respaldo", 1)
    partes = o.get("partes") or [[-ex, ex, -ey, ey]]
    xa = min(p[0] for p in partes); xb = max(p[1] for p in partes)
    yfondo = ey if sgn > 0 else -ey            # borde del respaldo (contra la pared)
    prof_r = 0.22                              # grosor del respaldo
    alto = z1 - z0; zs = z0 + min(0.30, alto * 0.31); za = z0 + min(0.48, alto * 0.5)
    P = []
    def Y(a, b):   # de "distancia desde el fondo" a coordenada y local
        return (yfondo - b, yfondo - a) if sgn > 0 else (yfondo + a, yfondo + b)
    for k, (px0, px1, py0, py1) in enumerate(partes):
        fondo = abs(py1 - py0)
        y0, y1 = Y(0.0, fondo); P.append(blando_pro(f"{nm}_base{k}", px0, px1, y0, y1, z0 + 0.05, zs, TELA, 0.03, 0.003))
        n_ = max(1, round((px1 - px0) / 0.72))
        for j in range(n_):
            u0 = px0 + (px1 - px0) * j / n_; u1 = px0 + (px1 - px0) * (j + 1) / n_
            y0, y1 = Y(prof_r + 0.02, fondo - 0.03)
            P.append(blando_pro(f"{nm}_asiento{k}{j}", u0 + 0.005, u1 - 0.005, y0, y1, zs, za, TELA, 0.07, 0.008, 0.12))
    # respaldos acolchados (algo inclinados) y cabezales a lo largo de todo el fondo
    n_ = max(1, round((xb - xa) / 0.75)); rnd = random.Random(o["id"])
    for j in range(n_):
        u0 = xa + (xb - xa) * j / n_; u1 = xa + (xb - xa) * (j + 1) / n_
        y0, y1 = Y(0.03, prof_r + 0.06)
        r_ = blando_pro(f"{nm}_respaldo{j}", u0 + 0.01, u1 - 0.01, y0, y1, za - 0.08, z1 - 0.18, TELA, 0.10, 0.012, 0.18)
        r_.rotation_euler = (math.radians(-7 * sgn), 0, 0)
        y0, y1 = Y(0.05, prof_r + 0.02)
        P += [r_, blando_pro(f"{nm}_cabezal{j}", u0 + 0.03, u1 - 0.03, y0, y1, z1 - 0.2, z1, TELA, 0.08, 0.008, 0.2)]
    # brazo en el extremo del cuerpo principal (si es en L el chaise queda abierto)
    pr = partes[0]
    if len(partes) > 1:
        fin = pr[1] if abs(pr[1] - xb) < 0.05 else pr[0]
    else:
        fin = None
    for xf in ([fin] if fin is not None else [xa, xb]):
        a0, a1 = (xf - 0.22, xf) if abs(xf - xb) < 0.05 else (xf, xf + 0.22)
        y0, y1 = Y(0.02, abs(pr[3] - pr[2]))
        P.append(blando_pro(f"{nm}_brazo", a0, a1, y0, y1, z0 + 0.05, za + 0.14, TELA, 0.07, 0.004))
    # cojines apoyados en el respaldo, con los colores de los cojines reales
    if "cojines" in o:                                                        # (24 dic) los de las fotos, cada uno en su sitio (y si no hay, ninguno)
        for k, q_ in enumerate(o["cojines"]):
            w = q_["w"]; im_ = q_.get("img"); m = mat(f"{nm}_cojin_real{k}", q_["color"], img=im_, uv=True, rough=0.95, sheen=0.4) if im_ else mat(f"{nm}_cojin_real{k}", q_["color"], rough=0.95, sheen=0.7, pbr="tela_cojin", pbr_color=True, pbr_tile=0.25, pbr_normal=0.8)
            x = max(xa + w / 2 + 0.05, min(xb - w / 2 - 0.05, q_["u"])); yc = Y(prof_r + 0.04 + 0.05 * (k % 2), prof_r + 0.20 + 0.05 * (k % 2)); cj = blando_pro(f"{nm}_cojin{k}", x - w / 2, x + w / 2, yc[0], yc[1], za - 0.01, za + 0.94 * q_.get("h", w), m, 0.06, 0.014, 0.45); g = rnd.uniform(-7, 7)
            cj.rotation_mode = "XYZ"; cj.rotation_euler = (math.radians(-rnd.uniform(10, 18) * sgn), math.radians(g * 0.4), math.radians(g)); cj["lado"] = w; P.append(cj)
        return P
    x = xa + 0.30
    k = 0
    while x < xb - 0.3:
        w = rnd.uniform(0.38, 0.42); m = COJ[k % len(COJ)]
        yc = Y(prof_r + 0.04, prof_r + 0.20)
        cj = blando_pro(f"{nm}_cojin{k}", x - w / 2, x + w / 2, yc[0], yc[1], za - 0.01, za + 0.40, m, 0.06, 0.014, 0.45)
        cj.rotation_mode = "XYZ"; g = rnd.uniform(-9, 9)
        cj.rotation_euler = (math.radians(-rnd.uniform(10, 20) * sgn), math.radians(g * 0.4), math.radians(g))
        P.append(cj); x += rnd.uniform(0.40, 0.46); k += 1
    return P


# ------------------------------------------------------------------ escalera de piedra con barandilla torneada
def escalera_pro(o, ex, ey, z0, z1, H):
    nm = f"obj{o['id']}"; col = o.get("color_huella", o["color"])
    GRA = mat(f"{nm}_granito", col, img=tex("granito2.jpg"), tile=(0.30, 0.30), rough=0.3, coat=0.3, tint=tinte(col, (169, 159, 137)), pbr="granito", pbr_tile=0.4, pbr_normal=0.4)
    YESO = mat("yeso_escalera", (230, 227, 220), rough=0.8, pbr="yeso", pbr_tile=0.8, pbr_normal=0.3)
    BAR = mat("barandilla", (236, 232, 220), rough=0.35)
    larg_x = ex >= ey; Lp = 2 * max(ex, ey); an = min(ex, ey)
    sube = o.get("sube", 1)
    TAB = 0.177; n = max(3, round((z1 - z0) / TAB)); TAB = (z1 - z0) / n; HU = Lp / n
    P = []

    def B(nm_, a0, a1, b0, b1, z0_, z1_, m, bev=0.0):   # a = a lo largo (sentido de subida), b = a lo ancho
        if sube < 0: a0, a1 = -a1, -a0
        return caja(nm_, a0, a1, b0, b1, z0_, z1_, m, bev=bev) if larg_x else caja(nm_, b0, b1, a0, a1, z0_, z1_, m, bev=bev)
    for j in range(n):
        a = -Lp / 2 + HU * j; z = z0 + TAB * (j + 1)
        # (salón de Pol) antes cada bloque iba hasta el final y se solapaban todos: caras laterales en el mismo plano peleándose
        # en el render (cuadros negros y grises bajo la escalera). Ahora cada bloque es solo su columna, sin solapes.
        P.append(B(f"{nm}_masa{j}", a + 0.02 if j else a, min(Lp / 2, a + HU + 0.02), -an, an, z0, z - 0.03, YESO))
        P.append(B(f"{nm}_huella{j}", a - 0.02, a + HU + 0.02, -an, an + 0.02, z - 0.03, z, GRA, bev=0.006))
        P.append(B(f"{nm}_tabica{j}", a, a + 0.02, -an, an, z - TAB, z - 0.03, GRA))
    lado = o.get("barandilla")
    if lado:
        bb = lado * (an - 0.05)

        def Pt(a, z):
            if sube < 0: a = -a
            return (a, bb, z) if larg_x else (bb, a, z)
        linea = lambda a: z0 + TAB * ((a + Lp / 2) / HU) + TAB
        ap = -Lp / 2 + HU * 1.2; af = Lp / 2 - 0.05
        zp0 = z0 + TAB * 2
        P.append(B(f"{nm}_poste", ap - 0.045, ap + 0.045, bb - 0.045, bb + 0.045, zp0, zp0 + 0.95, BAR, bev=0.006))
        pc = Pt(ap, zp0 + 0.95)
        P.append(torno(f"{nm}_remate", [(0, 0), (0.05, 0), (0.05, 0.02), (0.035, 0.04), (0.03, 0.07), (0.045, 0.10), (0.03, 0.13), (0.02, 0.15), (0.035, 0.17), (0.04, 0.20), (0.035, 0.23), (0.0, 0.25)], BAR, c=pc, seg=24))
        zr = lambda a: min(linea(a) + 1.0, H - 0.04)
        zz = lambda a: linea(a) + 0.12
        af = min(af, ap + (H - 0.04 - 1.0 - linea(ap)) / (TAB / HU)) if linea(af) + 1.0 > H - 0.04 else af
        h_ = cil(f"{nm}_pasamanos", Pt(ap, zr(ap) - 0.02), Pt(af, zr(af)), 0.028, BAR, seg=16); P.append(h_)
        P.append(cil(f"{nm}_zocalo", Pt(ap + 0.04, zz(ap + 0.04)), Pt(af, zz(af)), 0.025, BAR, seg=4))
        prof = [(0.019, 0.0), (0.019, 0.07), (0.012, 0.08), (0.013, 0.10), (0.02, 0.16), (0.023, 0.24), (0.018, 0.33), (0.011, 0.42), (0.011, 0.47), (0.017, 0.50), (0.013, 0.53), (0.013, 0.60), (0.019, 0.62), (0.019, 0.70)]
        a = ap + 0.11
        while a < af - 0.03:
            za_ = zz(a) + 0.02; zb = zr(a) - 0.03; hh = zb - za_
            if hh > 0.2: P.append(torno(f"{nm}_balaustre", [(r, q * hh / 0.70) for r, q in prof], BAR, c=Pt(a, za_), seg=8))
            a += 0.118
        # pasamanos de pared en el otro lado
        bp = -lado * (an + 0.05)
        Q = lambda a, z: ((-a if sube < 0 else a), bp, z) if larg_x else (bp, (-a if sube < 0 else a), z)
        a0p, a1p = -Lp / 2 + 0.1, Lp / 2
        P.append(cil(f"{nm}_pas_pared", Q(a0p, min(linea(a0p) + 0.9, H - 0.05)), Q(a1p, min(linea(a1p) + 0.9, H - 0.05)), 0.023, BAR, seg=16))
    return P


# ------------------------------------------------------------------ radiador de aluminio por elementos (detrás = pared)
def radiador_pro(o, ex, ey, z0, z1):
    nm = f"obj{o['id']}"
    RAD = mat("radiador", o.get("color", (236, 230, 210)), rough=0.28, coat=0.25)
    OSC = mat("rad_interior", (90, 85, 75), rough=0.6); CROMO = mat("cromo", (220, 220, 222), metal=1.0, rough=0.15)
    L = 2 * max(ex, ey); k = max(3, int(round(L / 0.08))); paso = L / k; larg_x = ex >= ey
    d = o.get("detras_corto", o.get("detras", 1)); fondo = d * min(ex, ey)    # cara de la pared

    def Bx(n_, a0, a1, p0, p1, z0_, z1_, m, bev=0.0):   # p = distancia desde la pared hacia dentro
        y0, y1 = sorted((fondo - d * p0, fondo - d * p1))
        return caja(n_, a0, a1, y0, y1, z0_, z1_, m, bev=bev) if larg_x else caja(n_, y0, y1, a0, a1, z0_, z1_, m, bev=bev)
    a = -L / 2; P = [Bx(nm + "_fondo", a, a + L, 0.0, 0.06, z0 + 0.03, z1 - 0.03, OSC)]
    for i in range(k):
        b0 = a + i * paso
        P += [Bx(f"{nm}_frente{i}", b0 + 0.004, b0 + paso - 0.004, 0.055, 0.075, z0, z1, RAD, bev=0.006),
              Bx(f"{nm}_aleta{i}", b0 + paso * 0.5 - 0.006, b0 + paso * 0.5 + 0.006, 0.01, 0.06, z0 + 0.02, z1 - 0.02, RAD),
              Bx(f"{nm}_cab{i}", b0 + 0.003, b0 + paso - 0.003, 0.01, 0.07, z1 - 0.035, z1, RAD, bev=0.008),
              Bx(f"{nm}_pie{i}", b0 + 0.003, b0 + paso - 0.003, 0.01, 0.07, z0, z0 + 0.03, RAD, bev=0.006)]
    P += [Bx(nm + "_tapon1", a - 0.022, a - 0.008, 0.025, 0.055, z1 - 0.035, z1 - 0.005, CROMO),
          Bx(nm + "_tapon2", a + L + 0.008, a + L + 0.022, 0.025, 0.055, z1 - 0.035, z1 - 0.005, CROMO),
          Bx(nm + "_llave", a + L + 0.015, a + L + 0.045, 0.03, 0.05, z0 - 0.01, z0 + 0.02, CROMO)]
    return P


# ------------------------------------------------------------------ lámpara colgante: barra con discos LED
def lampara_techo_pro(o, ex, ey, z0, z1, H):
    nm = f"obj{o['id']}"
    NI = mat("niquel", (185, 180, 172), metal=1.0, rough=0.35); CR = mat("cromo", (220, 220, 222), metal=1.0, rough=0.15)
    LED = mat("led_lampara", (255, 250, 240), emit=25.0, rough=0.3)
    L = max(2 * ex, 0.5); zb = z0 + 0.015
    P = [caja(nm + "_placa", -L / 3, L / 3, -0.04, 0.04, H - 0.015, H, NI, bev=0.003)]
    for dx in (-L * 0.28, L * 0.28): P.append(cil(nm + "_cable", (dx, 0, H - 0.015), (dx, 0, zb + 0.015), 0.0012, CR, seg=6))
    P.append(caja(nm + "_barra", -L / 2, L / 2, -0.018, 0.018, zb, zb + 0.015, CR, bev=0.003))
    k = max(3, int(L / 0.18))
    for i in range(k):
        x = -L / 2 + L * (i + 0.5) / k
        P.append(torno(f"{nm}_disco{i}", [(0, 0), (0.045, 0), (0.045, 0.012), (0, 0.012)], NI, c=(x, 0, zb)))
        P.append(torno(f"{nm}_led{i}", [(0, 0), (0.04, 0), (0.04, 0.002), (0, 0.002)], LED, c=(x, 0, zb - 0.002)))
        # cada foco es su propia luz (capa "luces una a una")
        ld = bpy.data.lights.new(f"{nm}_foco{i}", "SPOT"); ld.energy = 25; ld.spot_size = math.radians(120); ld.spot_blend = 0.8
        ld.shadow_soft_size = 0.04; ld.color = (1.0, 0.93, 0.82)
        lo_ = link(bpy.data.objects.new(f"{nm}_foco{i}", ld)); lo_.location = (x, 0, zb - 0.01); P.append(lo_)
    return P


# ------------------------------------------------------------------ tele plana con marco, pantalla brillante y pies
def donde_se_apoya(o, z0):
    """altura de la tapa del mueble que tiene debajo (None: cuelga de la pared)"""
    b = o["caja"]; me = None
    for q in E.get("objetos") or []:
        c = q["caja"]
        if q is o or q.get("id") == o.get("id") or q["tipo"] not in ("mueble_bajo", "mesa", "mesita", "estanteria", "armario", "otro"): continue
        dx, dy = b["cx"] - c["cx"], b["cy"] - c["cy"]; co, si = math.cos(c["yaw"]), math.sin(c["yaw"])
        if abs(dx * co + dy * si) < c["sx"] / 2 + 0.05 and abs(-dx * si + dy * co) < c["sy"] / 2 + 0.15 and -0.15 < z0 - c["z1"] < 0.4: me = max(me or -9.0, float(c["z1"]))
    return me


def tele_pro(o, ex, ey, z0, z1):
    """(24 dic) una pantalla es 16:9: lo que sobra de alto es el pie. Pequeña y sobre una mesa, es un monitor con su pie en el centro; colgada, sin patas"""
    nm = f"obj{o['id']}"; NE = mat("negro_tele", (15, 15, 16), rough=0.35); PA = mat("pantalla", (8, 8, 10), rough=0.22); d = 0.018; W = 2 * ex; ap = donde_se_apoya(o, z0)
    if ap is not None:
        if z1 - z0 > 0.70 * W: z0 = z1 - 0.59 * W
        if W > 0.75: h_ = z1 - z0; z0 = ap + 0.055; z1 = z0 + h_                # una tele de pie va casi pegada al mueble: medida contra la pared de detrás sale algo más arriba o abajo
        z0 = max(z0, ap + 0.05)
    P = [caja(nm + "_tele", -ex, ex, -d, d, z0, z1, NE, bev=0.004), caja(nm + "_pant", -ex + 0.008, ex - 0.008, -d - 0.002, -d, z0 + 0.012, z1 - 0.008, PA)]
    if ap is None: return P
    if W < 0.75:                                                              # pie en el centro: cuello y peana
        an = min(0.36, max(0.2, 0.42 * W)); GR = mat("pie_monitor", (62, 64, 67), rough=0.35, metal=0.6)
        P += [caja(nm + "_cuello", -0.032, 0.032, d, d + 0.022, ap + 0.008, z0 + 0.42 * (z1 - z0), GR, bev=0.006), caja(nm + "_peana", -an / 2, an / 2, -0.085, 0.1, ap, ap + 0.012, GR, bev=0.005)]
    else:
        for xp in (-ex * 0.8, ex * 0.8): P += [caja(nm + "_pie", xp - 0.014, xp + 0.014, -0.11, 0.11, ap, ap + 0.014, NE, bev=0.004), caja(nm + "_pie2", xp - 0.012, xp + 0.012, -0.02, 0.02, ap + 0.01, z0 + 0.01, NE, bev=0.004)]
    return P


# ------------------------------------------------------------------ cortina de visillo con pliegues, dobladillo y riel
def cortina_pro(o, ex, ey, z0, z1, H):
    nm = f"obj{o['id']}"; col = o.get("color", (236, 235, 232))
    foto = o.get("texturas", {}).get("tela")
    if foto:   # la cortina real (foto) puesta sobre los pliegues
        CORT = mat(f"{nm}_visillo", col, img=foto, uv=True, rough=0.9, transm=0.3, alpha=0.9, sheen=0.3, emit=0.25)
    elif o.get("opaca"): CORT = mat(f"{nm}_tela", col, rough=0.95, sheen=0.4, pbr="lino", pbr_tile=0.2, pbr_normal=0.5)
    else:
        CORT = mat(f"{nm}_visillo", col, rough=0.9, transm=0.5, alpha=0.55, sheen=0.4, pbr="lino", pbr_tile=0.15, pbr_normal=0.5)
    L = 2 * max(ex, ey); larg_x = ex >= ey
    me = bpy.data.meshes.new(nm); bm = bmesh.new(); nx = max(4, int(L / 0.01)); nz = 40; vs = []
    for k in range(nz + 1):
        z = z0 + (z1 - z0) * k / nz; fila = []
        for j in range(nx + 1):
            a = -L / 2 + L * j / nx; amp = 0.035 * (0.7 + 0.5 * (0.5 + 0.5 * math.sin(a * 2.3 + 1.7 * math.sin(a * 0.9))))
            dd = amp * math.sin(2 * math.pi * a / 0.17 + 1.2 * math.sin(a * 1.9) + 0.6 * math.sin(a * 5.1)) * (0.8 + 0.2 * z / H)
            fila.append(bm.verts.new((a, dd, z) if larg_x else (dd, a, z)))
        vs.append(fila)
    uvl = bm.loops.layers.uv.new(); inv = o.get("tela_invertida", False)
    for k in range(nz):
        for j in range(nx):
            f_ = bm.faces.new((vs[k][j], vs[k][j + 1], vs[k + 1][j + 1], vs[k + 1][j]))
            for lo_, (jj, kk) in zip(f_.loops, ((j, k), (j + 1, k), (j + 1, k + 1), (j, k + 1))):
                u_ = jj / nx; lo_[uvl].uv = (1 - u_ if inv else u_, kk / nz)
    bm.to_mesh(me); bm.free(); ob = link(bpy.data.objects.new(nm + "_cortina", me)); me.materials.append(CORT)
    for p in me.polygons: p.use_smooth = True
    DOB = mat("dobladillo", (150, 150, 150), rough=0.7); RI = mat("riel", (200, 200, 200), metal=0.6, rough=0.3)
    if larg_x:
        P = [ob, caja(nm + "_dob", -L / 2, L / 2, -0.04, 0.04, z0 + 0.005, z0 + 0.025, DOB), caja(nm + "_riel", -L / 2 - 0.03, L / 2 + 0.03, -0.06, 0.06, z1 + 0.01, z1 + 0.05, RI)]
    else:
        P = [ob, caja(nm + "_dob", -0.04, 0.04, -L / 2, L / 2, z0 + 0.005, z0 + 0.025, DOB), caja(nm + "_riel", -0.06, 0.06, -L / 2 - 0.03, L / 2 + 0.03, z1 + 0.01, z1 + 0.05, RI)]
    return P


# ------------------------------------------------------------------ balda de pared (tabla con el color real del frente)
def estante_pro(o, ex, ey, z0, z1):
    nm = f"obj{o['id']}"; col = o.get("color_tapa") or o["color"]
    EST = mat(f"{nm}_estante", col, rough=0.7, bump=0.05)
    prof = min(2 * ey, 0.22) if ex >= ey else 2 * ey
    d = o.get("detras", 1)
    y0, y1 = (ey - prof, ey) if d > 0 else (-ey, -ey + prof)
    return [caja(nm + "_tabla", -ex, ex, y0, y1, z0, z0 + 0.035, EST, bev=0.004)]


# ------------------------------------------------------------------ lámpara de pie
def lampara_pie_pro(o, ex, ey, z0, z1):
    """Columna fina (como la del salón de Pol: dos tubos de acero con cubos de cristal esmerilado que dan luz)
    o, si es más ancha arriba, lámpara de pantalla."""
    nm = f"obj{o['id']}"; alto = z1
    AC = mat("acero_lp", (200, 198, 195), metal=1.0, rough=0.3)
    if max(ex, ey) < 0.17 or o.get("estilo") == "columna":
        CU = mat(f"{nm}_cubo", (250, 248, 242), emit=3.0, rough=0.6)
        w = max(0.055, min(ex, ey, 0.08)); d = w * 0.82
        P = [caja(nm + "_base", -0.10, 0.10, -0.06, 0.06, 0, 0.015, AC, bev=0.004)]
        for dx in (-w - 0.01, w + 0.01):
            P.append(caja(nm + "_tubo", dx - 0.012, dx + 0.012, -0.012, 0.012, 0.015, alto, AC, bev=0.003))
        for f in (0.55, 0.73, 0.91):   # tres cubos repartidos en la parte alta
            z = alto * f - 0.065
            P += [caja(nm + "_cubo", -w, w, -d, d, z, z + 0.13, CU, bev=0.006),
                  caja(nm + "_marco", -w - 0.005, w + 0.005, -d - 0.005, d + 0.005, z - 0.005, z + 0.003, AC),
                  caja(nm + "_marco", -w - 0.005, w + 0.005, -d - 0.005, d + 0.005, z + 0.127, z + 0.135, AC)]
        return P
    PT = mat(f"{nm}_pantalla", o.get("color", (240, 235, 225)), emit=2.5, rough=0.8)
    r = min(ex, ey)
    return [torno(nm + "_base", [(0, 0), (r * 0.8, 0), (r * 0.8, 0.02), (0.015, 0.03)], AC),
            caja(nm + "_palo", -0.012, 0.012, -0.012, 0.012, 0.02, alto - 0.3, AC),
            torno(nm + "_pantalla", [(r * 0.7, alto - 0.32), (r, alto - 0.32), (r * 0.7, alto), (r * 0.69, alto)], PT)]
