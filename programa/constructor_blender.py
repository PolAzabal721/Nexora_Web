# Se ejecuta DENTRO de Blender:  blender -b -P constructor_blender.py -- <trabajo> <modo>
# Construye la habitación desde escena.json (paredes, suelo y techo con fotos reales proyectadas; muebles con plantillas
# medidas en la nube de puntos y texturas reales), exporta las mallas para la revisión y hace los renders 360.
import bpy, bmesh, json, math, os, sys, random
import numpy as np
from mathutils import Vector, Matrix, noise

args = sys.argv[sys.argv.index("--") + 1:]
T = args[0]; MODO = args[1] if len(args) > 1 else "todo"
E = json.load(open(os.path.join(T, "escena.json"), encoding="utf8"))
TEX = os.path.join(T, "texturas")
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
COL = {}


def coleccion(n):
    if n not in COL:
        c = bpy.data.collections.new(n); sc.collection.children.link(c); COL[n] = c
    return COL[n]


ACTUAL = [None]


def link(o):
    (ACTUAL[0] or sc.collection).objects.link(o); return o


def srgb(c):
    return tuple(((v / 255 + 0.055) / 1.055) ** 2.4 if v / 255 > 0.04045 else v / 255 / 12.92 for v in c[:3]) + (1,)


_M = {}


def tinte_lineal(col, base, luz=0.80):
    """por cuánto hay que multiplicar una textura de color medio «base» para que quede del color medido. (23 dic) el multiplicador se aplica en luz
    lineal pero se calculaba con los valores sRGB: el tinte se quedaba a la mitad y todas las maderas salían igual de grises"""
    a, b = srgb(tuple(max(3, v) for v in col[:3])), srgb(tuple(max(3, v) for v in base[:3])); q = [luz * x / y for x, y in zip(a[:3], b[:3])]; k = min(1.0, 6.0 / max(q)); return tuple(max(0.02, k * x) for x in q)      # (24 dic) si hay que subirla mucho, todos los canales a la vez: recortando solo el azul, unas butacas grises salían verdes


_MEDIA = {}


def media_lineal(ruta):
    """color medio de una textura, en luz lineal. (24 dic) con la media sRGB, una moqueta de motas azules y mostaza salía lila"""
    if ruta not in _MEDIA:
        im = bpy.data.images.load(ruta, check_existing=True); a = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(a); a = a.reshape(-1, im.channels)[::7, :3]
        _MEDIA[ruta] = np.where(a > 0.04045, ((a + 0.055) / 1.055) ** 2.4, a / 12.92).mean(0)
    return _MEDIA[ruta]


def tinte_y_gris(color, ruta, luz=0.80):
    """→ (por cuánto se multiplica la textura para que dé el color medido, cuánto de su propio color se quita antes): si la muestra es de otro tono, solo presta el dibujo y no el color"""
    m = np.maximum(media_lineal(ruta), 1e-3); c = np.array(srgb(tuple(max(3, v) for v in color[:3]))[:3]); l_ = np.array([0.2126, 0.7152, 0.0722])
    d = float(np.abs(np.log((m / (m @ l_)) / (c / (c @ l_)))).max()); q = min(1.0, max(0.0, (d - 0.12) / 0.45)); m2 = (1 - q) * m + q * float(m @ l_)
    return tuple(float(max(0.02, min(6.0, luz * x / y))) for x, y in zip(c, m2)), q


BIB = {}
try:
    BIB = json.load(open(E.get("biblioteca", ""), encoding="utf8")).get("materiales", {})
except Exception:
    pass


APAGADA = [False]


def mat(n, color=(200, 200, 200), rough=0.5, metal=0.0, img=None, uv=False, tile=(1, 1), bump=0.0, sheen=0.0, emit=0.0, alpha=1.0, transm=0.0, coat=0.0, tint=None, ext="EXTEND",
        pbr=None, pbr_color=False, pbr_tile=1.0, pbr_normal=1.0):
    if emit and APAGADA[0]: n, emit = n + "_apagada", 0.0                     # (26 dic) la lámpara que en las fotos está apagada no brilla
    k = (n, img)
    if k in _M: return _M[k]
    gris = 0.0
    if pbr and pbr in BIB and pbr_color and not img:   # color de la textura PBR teñido al color real
        img = BIB[pbr]["color"]; tile = (pbr_tile, pbr_tile); uv = False
        try: tint, gris = tinte_y_gris(color, img)
        except Exception as e_: print("tinte:", e_); tint = tinte_lineal(color, BIB[pbr].get("media", (128, 128, 128)))
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    o = nt.nodes.new("ShaderNodeOutputMaterial"); b = nt.nodes.new("ShaderNodeBsdfPrincipled"); L(b.outputs[0], o.inputs[0])
    b.inputs["Base Color"].default_value = srgb(color); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if sheen:                                                                 # (24 dic) tela: la pelusa coge el color de la tela, no blanco, y casi no refleja. Con el brillo blanco de antes, un sofá azul oscuro o una alfombra granate salían grisáceos por mucho que se oscurecieran
        b.inputs["Sheen Weight"].default_value = 0.35 * sheen; b.inputs["Sheen Tint"].default_value = (*[0.75 * v + 0.25 * v ** 0.5 for v in srgb(color)[:3]], 1.0); b.inputs["Specular IOR Level"].default_value = 0.14
    if coat: b.inputs["Coat Weight"].default_value = coat
    if transm: b.inputs["Transmission Weight"].default_value = transm
    if alpha < 1: b.inputs["Alpha"].default_value = alpha
    if emit: b.inputs["Emission Color"].default_value = srgb(color); b.inputs["Emission Strength"].default_value = emit
    ruta_img = img if (img and os.path.isabs(img)) else (os.path.join(TEX, img) if img else None)
    if ruta_img and os.path.exists(ruta_img):
        tc = nt.nodes.new("ShaderNodeTexCoord"); tx = nt.nodes.new("ShaderNodeTexImage")
        tx.image = bpy.data.images.load(ruta_img, check_existing=True)
        if uv:
            L(tc.outputs["UV"], tx.inputs[0]); tx.extension = ext
        else:
            mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / tile[0], 1 / tile[1], 1 / tile[1])
            L(tc.outputs["Object"], mp.inputs[0]); L(mp.outputs[0], tx.inputs[0]); tx.projection = "BOX"; tx.projection_blend = 0.2
        src = tx.outputs[0]; fz = float(BIB[pbr].get("contraste", 1.0)) if pbr and pbr in BIB and pbr_color else 1.0
        if fz < 0.98:                                                         # el dibujo, tan marcado como se ve en la foto (ni más ni menos)
            md = nt.nodes.new("ShaderNodeMix"); md.name = "DIBUJO"; md.data_type = "RGBA"; md.inputs[0].default_value = 1 - fz; L(src, md.inputs[6]); md.inputs[7].default_value = tuple(float(x) for x in media_lineal(ruta_img)) + (1.0,); src = md.outputs[2]
        if gris > 0.02:
            bw = nt.nodes.new("ShaderNodeRGBToBW"); L(src, bw.inputs[0]); mg = nt.nodes.new("ShaderNodeMix"); mg.data_type = "RGBA"; mg.inputs[0].default_value = gris; L(src, mg.inputs[6]); L(bw.outputs[0], mg.inputs[7]); src = mg.outputs[2]
        if tint:   # llevar la textura de la plantilla al color real medido
            mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1.0
            L(src, mx.inputs[6]); mx.inputs[7].default_value = (tint[0], tint[1], tint[2], 1); src = mx.outputs[2]
        L(src, b.inputs["Base Color"])
        if emit: L(src, b.inputs["Emission Color"])
        if bump:
            bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.002
            L(tx.outputs[0], bp.inputs["Height"]); L(bp.outputs[0], b.inputs["Normal"])
    elif bump:
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 300; bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
        L(nz.outputs[0], bp.inputs["Height"]); L(bp.outputs[0], b.inputs["Normal"])
    if pbr and pbr in BIB:
        relieve_pbr(nt, b, BIB[pbr], rough, pbr_tile, pbr_normal)
    elif not emit and not metal and alpha >= 1 and transm < 0.9:
        microdetalle(nt, b, rough)
    if transm >= 0.9 and not n.startswith("vidrio_ventana"):                  # (24 dic) el cristal deja pasar la luz: antes daba sombra como si fuera de madera, y debajo de una mesa de cristal estaba oscuro
        t_ = nt.nodes.new("ShaderNodeBsdfTransparent"); t_.inputs[0].default_value = (*[max(0.02, v) ** 0.5 for v in srgb(color)[:3]], 1.0); lp = nt.nodes.new("ShaderNodeLightPath"); mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "MAXIMUM"; L(lp.outputs["Is Shadow Ray"], mx.inputs[0]); L(lp.outputs["Is Diffuse Ray"], mx.inputs[1])
        q = nt.nodes.new("ShaderNodeMixShader"); L(mx.outputs[0], q.inputs[0]); L(b.outputs[0], q.inputs[1]); L(t_.outputs[0], q.inputs[2]); L(q.outputs[0], o.inputs[0])
    _M[k] = m; return m


def con_aguas(m, q):
    """(24 dic) el dibujo suave de una pared o una moqueta (aguas.py) multiplicando su color: q = dict(img, m). Va dos veces a distinto tamaño y sumado: así no se ve que se repite"""
    ru = os.path.join(TEX, q["img"]) if q else None
    if not ru or not os.path.exists(ru): return m
    nt = m.node_tree; L = nt.links.new; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); e = b.inputs["Base Color"]; tc = nt.nodes.new("ShaderNodeTexCoord"); su = []
    for lado, mueve in ((q["m"], (0.0, 0.0, 0.0)), (q["m"] * 0.79, (0.37, 0.61, 0.23))):
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / lado,) * 3; mp.inputs["Location"].default_value = mueve; tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(ru, check_existing=True); tx.image.colorspace_settings.name = "Non-Color"
        tx.projection = "BOX"; tx.projection_blend = 0.2; tx.name = "DIBUJO_AGUAS"; L(tc.outputs["Object"], mp.inputs[0]); L(mp.outputs[0], tx.inputs[0]); su.append(tx.outputs[0])
    ma = lambda op, x, y: (lambda n: (setattr(n, "operation", op), [L(v, n.inputs[i]) if hasattr(v, "links") else setattr(n.inputs[i], "default_value", v) for i, v in enumerate((x, y))], n.outputs[0])[-1])(nt.nodes.new("ShaderNodeMath"))
    d = ma("ADD", ma("MULTIPLY", ma("ADD", su[0], su[1]), 1.44), 1 - 1.44)    # 1 + 0,72·((2a − 1) + (2b − 1)): la misma fuerza que uno solo
    x = nt.nodes.new("ShaderNodeMix"); x.name = "AGUAS"; x.data_type = "RGBA"; x.blend_type = "MULTIPLY"; x.inputs[0].default_value = 1.0
    if e.is_linked: L(e.links[0].from_socket, x.inputs[6])
    else: x.inputs[6].default_value = tuple(e.default_value)
    L(d, x.inputs[7]); L(x.outputs[2], e); return m


def girar_mapa(m, grados):
    if grados:
        for n in m.node_tree.nodes:
            if n.type == "MAPPING" and n.inputs["Scale"].default_value[0] != 1: n.vector_type = "TEXTURE"; s_ = n.inputs["Scale"].default_value; n.inputs["Scale"].default_value = (1 / s_[0], 1 / s_[1], 1 / s_[2]); n.inputs["Rotation"].default_value[2] = math.radians(-grados)


def mapa_de_suelo(m, giro=0.0):
    """(1 ene) la textura del suelo, derecha: su ancho, por x; su alto, por y; y todo girado «giro» grados. Blender, al proyectar en caja, cambia x por y en las caras que miran arriba: todas las tarimas salían con las tablas atravesadas, y las baldosas que no son cuadradas, giradas y estiradas (una de 12 × 24 cm, de 22 × 13)"""
    if not E["render"].get("suelo_derecho", True): return m
    nt = m.node_tree
    for n in [n for n in nt.nodes if n.type == "MAPPING" and n.outputs[0].is_linked and any(l.to_node.type == "TEX_IMAGE" and l.to_node.projection == "BOX" for l in n.outputs[0].links)]:
        de = n.inputs[0].links[0].from_socket; r = nt.nodes.new("ShaderNodeVectorRotate"); r.rotation_type = "Z_AXIS"; r.inputs["Angle"].default_value = math.radians(-giro); nt.links.new(de, r.inputs["Vector"]); nt.links.new(r.outputs[0], n.inputs[0]); n.vector_type = "POINT"; n.inputs["Rotation"].default_value = (0, 0, math.pi / 2)
    return m


def _mates(nt): return lambda op, x, y=0.0: (lambda n: (setattr(n, "operation", op), [nt.links.new(v, n.inputs[i]) if hasattr(v, "links") else setattr(n.inputs[i], "default_value", v) for i, v in enumerate((x, y))], n.outputs[0])[-1])(nt.nodes.new("ShaderNodeMath"))


def junta_hundida(m, q):
    """(1 ene) entre baldosa y baldosa, la junta un milímetro y medio más abajo, el canto redondeado y mate, y cada pieza puesta un pelo torcida: así el brillo se parte en cada una. q: la pieza del suelo, con lo que mide la baldosa (an, al) y la junta (grueso)"""
    nt = m.node_tree; r = next((n for n in nt.nodes if n.type == "VECT_ROTATE" or n.bl_idname == "ShaderNodeVectorRotate"), None)
    if not E["render"].get("junta_hundida", True) or r is None or not q.get("an") or not q.get("al"): return m
    L = nt.links.new; M = _mates(nt); b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); s = nt.nodes.new("ShaderNodeSeparateXYZ"); L(r.outputs[0], s.inputs[0]); D, C, F = [], [], []
    for k, t in ((0, q["an"]), (1, q["al"])): u = M("DIVIDE", s.outputs[k], t); f = M("FRACT", u); D.append(M("MULTIPLY", M("MINIMUM", f, M("SUBTRACT", 1.0, f)), t)); C.append(M("FLOOR", u)); F.append(M("SUBTRACT", f, 0.5))
    j = float(q.get("grueso", 0.0044)) / 2; d = M("MINIMUM", D[0], D[1]); h = nt.nodes.new("ShaderNodeMapRange"); h.interpolation_type = "SMOOTHSTEP"; h.inputs["From Min"].default_value, h.inputs["From Max"].default_value = 0.8 * j, j + 0.0030; L(d, h.inputs["Value"]); h = h.outputs[0]
    ce = nt.nodes.new("ShaderNodeCombineXYZ"); L(C[0], ce.inputs[0]); L(C[1], ce.inputs[1]); wn = nt.nodes.new("ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "2D"; L(ce.outputs[0], wn.inputs["Vector"]); co = nt.nodes.new("ShaderNodeSeparateColor"); L(wn.outputs["Color"], co.inputs[0])
    ti = M("ADD", M("MULTIPLY", M("SUBTRACT", co.outputs[0], 0.5), F[0]), M("MULTIPLY", M("SUBTRACT", co.outputs[1], 0.5), F[1])); bp = nt.nodes.new("ShaderNodeBump"); bp.name = "JUNTA"; bp.inputs["Strength"].default_value = 1.0; bp.inputs["Distance"].default_value = 0.0015; L(M("ADD", h, M("MULTIPLY", ti, 0.55)), bp.inputs["Height"]); nr = b.inputs["Normal"]
    if nr.is_linked: L(nr.links[0].from_socket, bp.inputs["Normal"])
    L(bp.outputs[0], nr); ro = b.inputs["Roughness"]; v = ro.links[0].from_socket if ro.is_linked else ro.default_value; L(M("ADD", M("MULTIPLY", v, h), M("MULTIPLY", 0.85, M("SUBTRACT", 1.0, h))), ro); return m


def pelo_de_moqueta(m):
    """(1 ene) la moqueta era un plano liso: el pelo hace bultitos y, según hacia dónde esté peinado, zonas un poco más claras y más oscuras"""
    if not E["render"].get("pelo_de_moqueta", True): return m
    nt = m.node_tree; L = nt.links.new; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); bc = b.inputs["Base Color"]
    if not bc.is_linked: return m
    S = _manchas(nt, bc.links[0].from_socket, 1.7, 0.95, 1.04, 0.9, 3.0, (0.32, 0.68)); S = _manchas(nt, S, 210.0, 0.80, 1.16, 0.3, 1.0, (0.30, 0.70)); L(S, bc); tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 210.0; nz.inputs["Detail"].default_value = 2.0; L(tc.outputs["Object"], nz.inputs["Vector"]); _realce(nt, b, nz.outputs[0], 0.9, 0.004); return m


def relieve_pbr(nt, b, mapas, rough, tile, fuerza):
    """mapas de relieve (normal) y brillo (rugosidad) de la textura de la biblioteca, proyectados en caja"""
    L = nt.links.new
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / tile,) * 3
    L(tc.outputs["Object"], mp.inputs[0])
    if mapas.get("normal"):
        tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = bpy.data.images.load(mapas["normal"], check_existing=True)
        tn.image.colorspace_settings.name = "Non-Color"; tn.projection = "BOX"; tn.projection_blend = 0.25; L(mp.outputs[0], tn.inputs[0])
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = fuerza
        L(tn.outputs[0], nm.inputs["Color"]); L(nm.outputs[0], b.inputs["Normal"])
    if mapas.get("rugosidad"):
        tr = nt.nodes.new("ShaderNodeTexImage"); tr.image = bpy.data.images.load(mapas["rugosidad"], check_existing=True)
        tr.image.colorspace_settings.name = "Non-Color"; tr.projection = "BOX"; tr.projection_blend = 0.25; L(mp.outputs[0], tr.inputs[0])
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = max(0.02, rough * 0.6); mr.inputs["To Max"].default_value = min(1.0, rough * 1.4)
        L(tr.outputs[0], mr.inputs["Value"]); L(mr.outputs["Result"], b.inputs["Roughness"])


def microdetalle(nt, b, rough):
    """capa de 'materiales' como en las escenas buenas: la rugosidad nunca es uniforme (zonas más usadas, polvo),
    y el color varía un pelo. Todo procedural, sin texturas descargadas."""
    L = nt.links.new
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6.0; nz.inputs["Detail"].default_value = 8; nz.inputs["Roughness"].default_value = 0.6
    L(tc.outputs["Object"], nz.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = max(0.02, rough * 0.8); mr.inputs["To Max"].default_value = min(1.0, rough * 1.2 + 0.03)
    L(nz.outputs["Fac"], mr.inputs["Value"]); L(mr.outputs["Result"], b.inputs["Roughness"])
    # variación de color muy suave (±3 %) multiplicando el color base que ya tenga
    entrada = b.inputs["Base Color"]
    src = entrada.links[0].from_socket if entrada.is_linked else None
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1.0
    if src is not None: L(src, mx.inputs[6])
    else: mx.inputs[6].default_value = entrada.default_value[:]
    nz2 = nt.nodes.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 2.5; L(tc.outputs["Object"], nz2.inputs["Vector"])
    mr2 = nt.nodes.new("ShaderNodeMapRange"); mr2.inputs["To Min"].default_value = 0.97; mr2.inputs["To Max"].default_value = 1.03
    L(nz2.outputs["Fac"], mr2.inputs["Value"])
    cmb = nt.nodes.new("ShaderNodeCombineColor"); [L(mr2.outputs["Result"], cmb.inputs[i]) for i in range(3)]
    L(cmb.outputs[0], mx.inputs[7]); L(mx.outputs[2], b.inputs["Base Color"])


def malla(n, verts, caras, mats, uvs=None, mat_idx=None, suave=False):
    me = bpy.data.meshes.new(n); me.from_pydata(verts, [], caras); me.update()
    for m in mats: me.materials.append(m)
    if mat_idx:
        for p, i in zip(me.polygons, mat_idx): p.material_index = i
    if uvs:
        uvl = me.uv_layers.new(); k = 0
        for p in me.polygons:
            for li in p.loop_indices:
                uvl.data[li].uv = uvs[k]; k += 1
    for p in me.polygons: p.use_smooth = suave
    return link(bpy.data.objects.new(n, me))


def caja(n, x0, x1, y0, y1, z0, z1, m, bev=0.0, sub=0):
    v = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    f = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]   # (23 dic) caras hacia FUERA: estaban al revés
    o = malla(n, v, f, [m])
    if bev: b = o.modifiers.new("b", "BEVEL"); b.width = bev; b.segments = 3; b.limit_method = "NONE"
    if sub: s = o.modifiers.new("s", "SUBSURF"); s.levels = s.render_levels = sub
    if bev or sub:
        for p in o.data.polygons: p.use_smooth = True
    return o


def cil(n, p0, p1, r, m, seg=16, r1=None):
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0
    me = bpy.data.meshes.new(n); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r1 is None else r1, depth=d.length)
    bm.to_mesh(me); bm.free(); o = link(bpy.data.objects.new(n, me)); me.materials.append(m)
    o.location = (p0 + p1) / 2; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    for p in me.polygons: p.use_smooth = True
    return o


def blando(n, x0, x1, y0, y1, z0, z1, m, r=0.05, hinchado=0.12):
    o = caja(n, x0, x1, y0, y1, z0, z1, m)
    c = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    for v in o.data.vertices: v.co -= c
    o.location = c
    b = o.modifiers.new("b", "BEVEL"); b.width = min(r, (x1 - x0) / 3, (y1 - y0) / 3, (z1 - z0) / 3); b.segments = 4; b.limit_method = "NONE"
    s = o.modifiers.new("s", "SUBSURF"); s.levels = 2; s.render_levels = 2
    if hinchado: cs = o.modifiers.new("c", "CAST"); cs.factor = hinchado
    for p in o.data.polygons: p.use_smooth = True
    return o


def concha(n, s, hs, z1, m):
    """carcasa de silla moldeada (tipo DSW): asiento cóncavo que sube curvándose hasta el respaldo, de una pieza"""
    perfil = []   # (y, z) desde el borde delantero hasta lo alto del respaldo
    for k in range(7): perfil.append((-s + 2 * s * 0.8 * k / 6, hs - 0.01 * math.sin(math.pi * k / 6)))
    yb, zb = perfil[-1]; r = 0.09
    for k in range(1, 6):
        a = math.pi / 2 * k / 5; perfil.append((yb + r * math.sin(a) * 0.8, zb + r * (1 - math.cos(a))))
    yt, zt = perfil[-1]
    for k in range(1, 6):
        t_ = k / 5; perfil.append((yt + (z1 - zt) * 0.18 * t_, zt + (z1 - zt) * t_))
    nu = 9; vs = []; fs = []
    for (y, z) in perfil:
        for i in range(nu):
            u = -1 + 2 * i / (nu - 1); ancho = s * (1.0 if z < hs + 0.15 else 1.08)
            vs.append((u * ancho, y + 0.03 * u * u * (1 if z > hs + 0.1 else 0), z + 0.025 * u * u))   # bordes levantados: cóncava
    for j in range(len(perfil) - 1):
        for i in range(nu - 1):
            a = j * nu + i; fs.append((a, a + 1, a + nu + 1, a + nu))
    o = malla(n, vs, fs, [m], suave=True)
    so = o.modifiers.new("g", "SOLIDIFY"); so.thickness = 0.012; so.offset = 0
    sb = o.modifiers.new("s", "SUBSURF"); sb.levels = sb.render_levels = 2
    return o


try:
    AQUI_PROG = os.path.dirname(os.path.abspath(__file__))
except NameError:
    AQUI_PROG = os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("-P") + 1]))
exec(open(os.path.join(AQUI_PROG, "modelos_pro.py"), encoding="utf8").read())
exec(open(os.path.join(AQUI_PROG, "modelos_casa.py"), encoding="utf8").read())
exec(open(os.path.join(AQUI_PROG, "modelos_blando.py"), encoding="utf8").read())      # (31 dic) lo blando, con su peso
exec(open(os.path.join(AQUI_PROG, "modelos_cosas.py"), encoding="utf8").read())
exec(open(os.path.join(AQUI_PROG, "modelos_plantas.py"), encoding="utf8").read())
exec(open(os.path.join(AQUI_PROG, "modelos_sofas.py"), encoding="utf8").read())
exec(open(os.path.join(AQUI_PROG, "modelos_sillas.py"), encoding="utf8").read())
exec(open(os.path.join(AQUI_PROG, "modelos_cocina.py"), encoding="utf8").read())
exec(open(os.path.join(AQUI_PROG, "modelos_fijos.py"), encoding="utf8").read())
exec(open(os.path.join(AQUI_PROG, "modelos_camas.py"), encoding="utf8").read())
exec(open(os.path.join(AQUI_PROG, "modelos_cabeceros.py"), encoding="utf8").read())      # (25 dic) el cabecero que se ve: de canales, con botones, de rejilla, en arco…
exec(open(os.path.join(AQUI_PROG, "modelos_alfombras.py"), encoding="utf8").read())
exec(open(os.path.join(AQUI_PROG, "modelos_mesas.py"), encoding="utf8").read())
exec(open(os.path.join(AQUI_PROG, "modelos_tapas.py"), encoding="utf8").read())
exec(open(os.path.join(AQUI_PROG, "modelos_aparatos.py"), encoding="utf8").read())      # (24 dic) cafeteras, tostadora, microondas, altavoz, impresora
exec(open(os.path.join(AQUI_PROG, "modelos_espejos.py"), encoding="utf8").read())      # (26 dic) los espejos con su forma
exec(open(os.path.join(AQUI_PROG, "modelos_chimeneas.py"), encoding="utf8").read())      # (24 dic) la chimenea de obra, con su viga y su estufa
exec(open(os.path.join(AQUI_PROG, "modelos_sillones.py"), encoding="utf8").read())
exec(open(os.path.join(AQUI_PROG, "modelos_inclinados.py"), encoding="utf8").read())      # (25 dic) el pupitre y el secreter
exec(open(os.path.join(AQUI_PROG, "modelos_bases.py"), encoding="utf8").read())      # (25 dic) las patas, los pies recortados o el zócalo de cada mueble
exec(open(os.path.join(AQUI_PROG, "modelos_toallas.py"), encoding="utf8").read())    # (25 dic) toallas y paños colgados
exec(open(os.path.join(AQUI_PROG, "modelos_estores.py"), encoding="utf8").read())      # (25 dic) estores y persianas
exec(open(os.path.join(AQUI_PROG, "modelos_banos.py"), encoding="utf8").read())
exec(open(os.path.join(AQUI_PROG, "modelos_aseo.py"), encoding="utf8").read())      # (25 dic) el baño según lo que se ve
exec(open(os.path.join(AQUI_PROG, "modelos_menudo.py"), encoding="utf8").read())      # (25 dic) copas, platos, botes, mandos, bolsos… y lo torneado o inflado de su silueta
exec(open(os.path.join(AQUI_PROG, "modelos_asiento.py"), encoding="utf8").read())      # (31 dic) el asiento con su propia foto
exec(open(os.path.join(AQUI_PROG, "modelos_tapiceria.py"), encoding="utf8").read())      # (31 dic) de qué es la tapicería y qué costuras lleva
exec(open(os.path.join(AQUI_PROG, "modelos_grandes.py"), encoding="utf8").read())      # (29 dic) espejo de pie y piano
exec(open(os.path.join(AQUI_PROG, "modelos_huecos.py"), encoding="utf8").read())      # (1 ene) ventanas de techo y hueco de la escalera
SILLAS["clasica"] = silla_clasica; SILLAS["reposapies"] = reposapies
CASA = E.get("modelos_casa", True)   # (23 dic) muebles, baño, puertas y ventanas de modelos_casa.py; False = como antes
NOCHE = bool(E.get("luz_fotos")) and E["luz_fotos"][2] / max(1e-6, E["luz_fotos"][0]) > 1.45      # (25 dic) grabada con las bombillas encendidas (luz.py): sus lámparas también


# ------------------------------------------------------------------ habitación
med = E["medidas"]; B = med["caja"]; H = med["alto"]; TI = E.get("techo_inclinado") if E["render"].get("techo_inclinado", True) else None
if TI: H = max(TI["alto"], 1.8)                                               # (25 dic) buhardillas y techos a dos aguas (buhardilla.py): las paredes suben hasta lo más alto y el techo inclinado tapa lo que sobra
X0, X1, Y0, Y1 = B["x0"], B["x1"], B["y0"], B["y1"]
ACTUAL[0] = coleccion("habitacion")


def pared_textura(n, a, b, tex, normal_dentro):
    """plano vertical de a=(x,y) a b=(x,y) con la foto real proyectada (u de a->b, v de suelo a techo)"""
    m = mat("m_" + n, img=tex, uv=True, rough=0.85, pbr="pintura", pbr_tile=1.2, pbr_normal=0.35)
    v = [(a[0], a[1], 0), (b[0], b[1], 0), (b[0], b[1], H), (a[0], a[1], H)]
    o = malla(n, v, [(0, 1, 2, 3)], [m], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    return o


def luz_de_ventana(v, estores):
    """(25 dic) por dónde y cuánta luz entra por una ventana → ((desde, hasta) de alto, de 0 a 1). De noche, casi nada (en la buhardilla de noche salía un charco de sol al pie de la ventana); con un estor a medio bajar, solo por debajo"""
    f_ = 1.0; z0_, z1_ = v["z0"], v["z1"]
    if v.get("foto"):
        try: f_ = min(1.0, max(0.03, (float(media_lineal(os.path.join(TEX, v["foto"])) @ np.array([0.2126, 0.7152, 0.0722])) - 0.07) / 0.18))
        except Exception as e_: print("luz de la ventana", e_)
    T_ = [q for q in estores if min(q["u1"], v["u1"]) - max(q["u0"], v["u0"]) > 0.05 and q["z0"] < v["z1"]]
    if T_:
        an_ = sum(min(q["u1"], v["u1"]) - max(q["u0"], v["u0"]) for q in T_) / max(0.05, v["u1"] - v["u0"]); ba_ = float(np.median([q["z0"] for q in T_])); pa_ = {"veneciana": 0.55, "vertical": 0.5, "contraventana": 0.4}.get(T_[0]["clase"], 0.12 + 0.35 * max(0.0, (sum(T_[0]["color"]) / 3 - 90) / 165))
        if an_ > 0.7 and pa_ < 0.5 and ba_ - z0_ > 0.25: z1_ = min(z1_, ba_)
        else: f_ *= 1 - min(1.0, an_) * (1 - pa_) * min(1.0, max(0.0, (z1_ - max(ba_, z0_)) / max(0.05, z1_ - z0_)))
    return (z0_, z1_), f_


RODAPIE = mat("rodapie", tuple(E.get("rodapie", {}).get("color", (236, 235, 231))), rough=0.35, coat=0.2)
for p in E["paredes"]:
    L_ = math.hypot(p["b"][0] - p["a"][0], p["b"][1] - p["a"][1]); vent, puer = p.get("ventanas", []) if CASA else [], p.get("puertas", []) if CASA else []
    if p.get("piedra") and CASA and p["piedra"]["u1"] - p["piedra"]["u0"] > 0.8 * L_: m_ = mat("m_piedra_" + p["nombre"], tuple(p["piedra"]["color"]), rough=0.92)
    elif p.get("pieza") and CASA: q_ = p["pieza"]; m_ = mat("m_" + p["nombre"], img=q_["img"], tile=(q_["ancho"], q_["alto"]), rough=0.2, coat=0.4)
    elif p.get("color_liso") and CASA:   # pared lisa: pintura limpia con el color medido (la foto proyectada salía a parches)
        m_ = con_aguas(mat("m_" + p["nombre"], tuple(p["color_liso"]), rough=0.85, pbr="pintura", pbr_tile=1.2, pbr_normal=0.35), p.get("aguas"))
    else: m_ = mat("m_" + p["nombre"], img=p["textura"], uv=True, rough=0.85, pbr="pintura", pbr_tile=1.2, pbr_normal=0.35)
    huecos = [(v["u0"], v["u1"], v["z0"], v["z1"]) for v in vent] + [(q["u0"], q["u1"], 0.0, q["z1"]) for q in puer] + [(q["u0"], q["u1"], 0.0, q["z1"]) for q in (p.get("vanos", []) if CASA else [])] + [(q["u0"], q["u1"], 0.0, q["z1"]) for q in (p.get("chimeneas", []) if CASA else []) if q.get("hueco")] + [hueco_del_arco(q) for q in (p.get("chimeneas", []) if CASA else []) if de_hierro_en_arco(q)]
    pared_con_huecos(p["nombre"], p["a"], p["b"], H, huecos, m_)
    if not CASA: continue
    if p.get("alicatado"): en_pared(alicatado_pro(p["nombre"], p["alicatado"], huecos), p["a"], p["b"])
    if p.get("piedra"): en_pared(piedra_pro(p["nombre"], p["piedra"], huecos), p["a"], p["b"])      # (25 dic) la de piedra a la vista
    if p.get("papel"): en_pared(papel_pro(p["nombre"], p["papel"], huecos), p["a"], p["b"])
    for k, v in enumerate(vent):
        en_pared(ventana_foto(f"ventana_{p['nombre']}{k}", v["u0"], v["u1"], v["z0"], v["z1"], os.path.join(TEX, v["foto"]), v.get("cerco"), v.get("hondo", 0.10), v.get("repisa")) if v.get("foto") else ventana_pro(f"ventana_{p['nombre']}{k}", v["u0"], v["u1"], v["z0"], v["z1"], H), p["a"], p["b"])
        lv = bpy.data.lights.new("ventana", "AREA"); lv.shape = "RECTANGLE"; lv.size = v["u1"] - v["u0"]; lv.size_y = v["z1"] - v["z0"]; zv_, dv_ = luz_de_ventana(v, p.get("estores") or []); lv.size_y = zv_[1] - zv_[0]; lv.energy = 45 * min(1.0, max(0.45, med.get("area", 16) / 16)) * lv.size * lv.size_y * dv_; lv.color = (1.0, 0.98, 0.95)
        ov = link(bpy.data.objects.new("luz_ventana", lv)); ov.location = ((v["u0"] + v["u1"]) / 2, -0.17, (zv_[0] + zv_[1]) / 2); ov.rotation_euler = (-math.pi / 2, 0, 0); ov.visible_camera = False; ov.visible_glossy = not v.get("foto"); en_pared([ov], p["a"], p["b"])      # (24 dic) lo que se refleja en un cristal es la ventana con su foto, no un cartel blanco delante
    for k, q in enumerate(puer): en_pared(puerta_pro(f"puerta_{p['nombre']}{k}", q["u0"], q["u1"], q["z1"], q.get("color", (235, 233, 228)), q.get("estilo"), q.get("manilla"), q.get("cristales"), q.get("plafones"), os.path.join(TEX, q["foto"]) if q.get("foto") else None, q.get("cerco"), q.get("hoja")), p["a"], p["b"])
    for k, q in enumerate(p.get("vanos", [])): en_pared(vano_pro(f"paso_{p['nombre']}{k}", q["u0"], q["u1"], q["z1"], os.path.join(TEX, q["foto"]) if q.get("foto") else None, m_, tuple(q["cerco"]) if q.get("cerco") else next((tuple(z["color"]) for w_ in E["paredes"] for z in w_.get("puertas", []) if z.get("color")), (238, 237, 233)), natural=bool(p.get("piedra")) or bool(q.get("sin_cerco")), detras=q.get("detras")), p["a"], p["b"])
    for k, q in enumerate(q for q in E.get("encimeras", []) if q["pared"] == p["nombre"]):
        en_pared(encimera_pro(f"encimera_{p['nombre']}{k}", q, L_, huecos), p["a"], p["b"])
        if q.get("azulejo"): en_pared(azulejo_pro(f"azulejo_{p['nombre']}{k}", q, q["azulejo"]["img"], huecos), p["a"], p["b"])
        elif q.get("frente_liso") and max(abs(x - y) for x, y in zip(q["frente_liso"]["color"], p.get("color_liso") or (0, 0, 0))) > 22: en_pared(azulejo_pro(f"frente_{p['nombre']}{k}", q, None, huecos), p["a"], p["b"])      # (24 dic) panel liso de otro color que la pared
    for k, q in enumerate(p.get("cajones") or []): en_pared([caja(f"cajon_{p['nombre']}{k}", q["u0"], q["u1"], -q["fondo"], 0.0, 0.0, q["alto"], mat(f"cajon_{p['nombre']}{k}_m", tuple(q["color"]), rough=0.4, coat=0.1), bev=0.003)], p["a"], p["b"])      # (30 dic) el cajón de obra de la cisterna (cajon_obra.py)
    for k, q in enumerate(p.get("muretes") or []): en_pared(murete_pro(f"murete_{p['nombre']}{k}", q, m_, RODAPIE, E.get("rodapie", {}).get("alto", 0.08) if E.get("rodapie", {}).get("poner", True) else 0), p["a"], p["b"])
    for k, q in enumerate(p.get("detalles") or []):                           # (24 dic) apliques, interruptores, enchufes…
        try:
            z_ = detalle_pared(f"detalle_{p['nombre']}{k}", q)
            if q.get("delante"):                                              # en el murete de debajo de la ventana, no en la pared
                for ob_ in z_: ob_.matrix_world = Matrix.Translation((0, -q["delante"], 0)) @ ob_.matrix_world
            en_pared(z_, p["a"], p["b"])
        except Exception as e_: print("fallo en detalle de pared", q.get("que"), e_)
    for k, q in enumerate(p.get("adornos") or []):
        try: en_pared(adorno_pared(f"adorno_{p['nombre']}{k}", q), p["a"], p["b"])
        except Exception as e_: print("fallo en adorno de pared", e_)
    for k, q in enumerate(p.get("chimeneas", [])): en_pared(chimenea_obra(f"chimenea_{p['nombre']}{k}", q, m_) if q.get("hueco") else chimenea_hierro(f"chimenea_{p['nombre']}{k}", q, mat(f"hogar_{p['nombre']}{k}", img=q["mueble"]["foto"], uv=True, rough=0.5)) if de_hierro_en_arco(q) else chimenea_mueble(f"chimenea_{p['nombre']}{k}", q, mat(f"hogar_{p['nombre']}{k}", img=q["mueble"]["foto"], uv=True, rough=0.5)) if q.get("mueble") else chimenea_pro(f"chimenea_{p['nombre']}{k}", q, mat(f"hogar_{p['nombre']}{k}", img=q["textura"], uv=True, rough=0.5)), p["a"], p["b"])
    for k, c in enumerate(p.get("cuadros", [])):
        eu = ((p["b"][0] - p["a"][0]) / L_, (p["b"][1] - p["a"][1]) / L_); a_ = (p["a"][0] + eu[0] * c["u0"], p["a"][1] + eu[1] * c["u0"])
        if "marco_ancho" in c or c.get("lienzo") or c.get("espejo"):          # (24 dic) lámina y marco por separado
            mm_ = None if not c.get("marco") else mat(f"marco_{p['nombre']}{k}", tuple(c["marco"]), metal=0.8, rough=0.34) if c.get("marco_metal") else acabado(f"marco_{p['nombre']}{k}", c["marco"])
            if c.get("espejo") and c.get("contorno"): en_pared(espejo_de_contorno(f"cuadro_{p['nombre']}{k}", c, mm_ or acabado(f"marco_{p['nombre']}{k}", (150, 104, 62))), p["a"], p["b"]); continue
            if c.get("espejo") and c.get("forma") in ("redondo", "ovalado"):
                d_ = ((c["u1"] - c["u0"]) + (c["z1"] - c["z0"])) / 2 if c["forma"] == "redondo" else 0; du_, dz_ = ((c["u1"] - c["u0"]) - d_) / 2 if d_ else 0, ((c["z1"] - c["z0"]) - d_) / 2 if d_ else 0
                en_pared(espejo_curvo(f"cuadro_{p['nombre']}{k}", c["u1"] - c["u0"] - 2 * du_, c["z0"] + dz_, c["z1"] - dz_, mm_ or acabado(f"marco_{p['nombre']}{k}", (150, 104, 62)), an=max(0.018, c.get("marco_ancho", 0.04))), (a_[0] + eu[0] * du_, a_[1] + eu[1] * du_), p["b"]); continue
            en_pared(cuadro_enmarcado(f"cuadro_{p['nombre']}{k}", c["u1"] - c["u0"], c["z0"], c["z1"], m_espejo() if c.get("espejo") else mat(f"lam_{p['nombre']}{k}", img=c["textura"], uv=True, rough=0.7 if c.get("lienzo") else 0.22, coat=0.0 if c.get("lienzo") else 0.6),
                                      mm_ or (mat("marco_espejo", (176, 170, 158), metal=0.85, rough=0.25) if c.get("espejo") else None), an=c.get("marco_ancho", 0.03), lienzo=bool(c.get("lienzo")) and not c.get("espejo")), a_, p["b"]); continue
        cuadro_pared(f"cuadro_{p['nombre']}{k}", (a_, eu, (eu[1], -eu[0]), c["u1"] - c["u0"], c["z0"], c["z1"]), (0.03, 0.03, 0.97, 0.97),
                     acabado(f"marco_{p['nombre']}{k}", c.get("marco", (40, 38, 36))), mat(f"lam_{p['nombre']}{k}", img=c["textura"], uv=True, rough=0.25, coat=0.5))
    for k, q in enumerate(p.get("espejos") or []): en_pared(puertas_espejo(f"espejo_{p['nombre']}{k}", q["u0"], q["u1"], min(H - 0.02, q["z1"]), q.get("hojas", 1)), p["a"], p["b"])
    if E.get("rodapie", {}).get("poner", True): en_pared(rodapie(f"rodapie_{p['nombre']}", L_, huecos + [(q_["u0"], q_["u1"], 0.0, 0.5) for q_ in [p.get("alicatado"), p.get("piedra")] + [k_.get("mueble") for k_ in p.get("chimeneas") or []] if q_], RODAPIE, h=E.get("rodapie", {}).get("alto", 0.08)), p["a"], p["b"])
    for k_, q_ in enumerate(p.get("galerias") or []): en_pared([ob_ for ob_ in galeria_tela(f"galeria_{p['nombre']}_{k_}", q_["u1"] - q_["u0"], q_["z0"], q_["z1"], tuple(q_["color"]), tela=q_.get("tela"))], [p["a"][0] + (p["b"][0] - p["a"][0]) / L_ * q_["u0"], p["a"][1] + (p["b"][1] - p["a"][1]) / L_ * q_["u0"]], p["b"])
    for k_, q_ in enumerate(p.get("paneles") or []): en_pared([caja(f"panel_{p['nombre']}_{k_}", q_["u0"], q_["u1"], -0.012, 0, q_["z0"], q_["z1"], mat(f"panel_{p['nombre']}_{k_}", tuple(q_["color"]), rough=0.12, coat=0.6), bev=0.002)], p["a"], p["b"])
    if not p.get("pieza"):                                                    # (24 dic) molduras a media pared, de colgar cuadros y escayola del techo (molduras.py)
        for k_, q_ in enumerate(E.get("molduras") or []):
            if p.get("franja") and abs(p["franja"]["z"] - q_["z"]) < 0.12: continue
            if q_.get("liston"): en_pared(moldura_pared(f"liston_{p['nombre']}_{k_}", L_, huecos, q_["z"], q_["alto"], mat("liston_" + "_".join(str(v_ // 20) for v_ in q_["liston"]), tuple(q_["liston"]), rough=0.25, coat=0.4), "lisa", H), p["a"], p["b"]); continue
            en_pared(moldura_pared(f"moldura_{p['nombre']}_{k_}", L_, huecos, q_["z"], q_["alto"], acabado("moldura_mad", q_["madera"]) if q_.get("madera") else RODAPIE, q_["tipo"], H), p["a"], p["b"])
    if p.get("franja"):   # pared a dos colores, con su moldura
        fz = p["franja"]["z"]; mf = mat("franja", tuple(p["franja"]["color"]), rough=0.85, pbr="pintura", pbr_tile=1.2, pbr_normal=0.35)
        en_pared(rodapie_alto(f"franja_{p['nombre']}", L_, [h_ for h_ in huecos if h_[3] > fz], fz, H, mf, RODAPIE), p["a"], p["b"])
SUELO_PBR = {"espiga": ("espiga", 1.6, 0.35), "tarima": ("laminado", 1.5, 0.4), "baldosa": ("baldosa", 1.8, 0.25), "marmol": ("marmol", 1.6, 0.12), "terrazo": ("terrazo", 1.2, 0.3), "cemento": ("cemento", 2.0, 0.5), "moqueta": ("tela_cojin", 0.25, 1.0)}
if CASA and E["suelo"].get("material") and not E["suelo"].get("pieza"):   # (24 dic) la textura del catálogo que más se parece, con el color medido
    q_ = E["suelo"]["material"]; BIB["suelo_cat"] = q_; r_ = {"moqueta": 1.0, "tarima": 0.38, "espiga": 0.35, "vinilo": 0.42, "cemento": 0.5}.get(E["suelo"]["tipo"], 0.45); ms = mat("m_suelo", color=E["suelo"]["color"], rough=r_, coat=0.12 if r_ < 0.4 else 0.0, sheen=0.3 if r_ == 1.0 else 0.0, pbr="suelo_cat", pbr_color=True, pbr_tile=q_["m"], pbr_normal=0.9 if r_ == 1.0 else 0.5); (mapa_de_suelo(ms, E["suelo"].get("giro", 0)) if E["render"].get("suelo_derecho", True) else girar_mapa(ms, -E["suelo"].get("giro", 0))); con_aguas(ms, E["suelo"].get("aguas"))   # (giro: hacia dónde van las tablas, en grados desde x)
elif CASA and E["suelo"].get("pieza"):   # la baldosa real, repetida
    q_ = E["suelo"]["pieza"]; ms = mat("m_suelo", img=q_["img"], tile=(q_["ancho"], q_["alto"]), rough=q_.get("mate", 0.28), coat=0.2 if q_.get("mate", 0.28) < 0.36 else 0.0); (mapa_de_suelo(ms, -q_.get("giro", 0)) if E["render"].get("suelo_derecho", True) else girar_mapa(ms, q_.get("giro", 0)))
elif CASA and E["suelo"].get("tipo") in SUELO_PBR and SUELO_PBR[E["suelo"]["tipo"]][0] in BIB:
    k_, t_, r_ = SUELO_PBR[E["suelo"]["tipo"]]; ms = mat("m_suelo", color=E["suelo"]["color"], rough=r_, coat=0.15 if r_ < 0.45 else 0.0, pbr=k_, pbr_color=True, pbr_tile=t_, pbr_normal=0.6)
elif E["suelo"].get("color_biblioteca") and "laminado" in BIB:
    ms = mat("m_suelo", color=E["suelo"]["color_biblioteca"], rough=0.4, coat=0.15, pbr="laminado", pbr_color=True, pbr_tile=1.5, pbr_normal=0.5)
elif E["suelo"].get("parche"):   # suelo continuo (tarima, baldosa…) a partir de un trozo bien visto, repetido
    pm_ = E["suelo"].get("parche_m", 0.6); ms = mat("m_suelo", img=E["suelo"]["parche"], tile=(pm_, pm_), rough=0.4, coat=0.15, pbr="laminado", pbr_tile=1.5, pbr_normal=0.5)
else:
    ms = mat("m_suelo", img=E["suelo"]["textura"], uv=True, rough=0.45, coat=0.1)
PLANTA = [(q[0], q[1]) for q in B["muros"]][::-1] if B.get("muros") else [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)]   # antihorario


def plano_planta(n, z, m, arriba):
    """suelo o techo con la forma de la habitación (también en L)"""
    Q = PLANTA if arriba else PLANTA[::-1]; me = bpy.data.meshes.new(n); bm = bmesh.new(); vs = [bm.verts.new((x, y, z)) for x, y in Q]; bm.faces.new(vs); bmesh.ops.triangulate(bm, faces=bm.faces, ngon_method="EAR_CLIP"); uv = bm.loops.layers.uv.new("uv")
    for f_ in bm.faces:
        for l_ in f_.loops: l_[uv].uv = ((l_.vert.co.x - X0) / (X1 - X0), (l_.vert.co.y - Y0) / (Y1 - Y0))
    bm.to_mesh(me); bm.free(); me.materials.append(m); return link(bpy.data.objects.new(n, me))


def recortar(Q, eje, k, mayor):
    """el polígono Q, por un lado de una línea recta (Sutherland-Hodgman)"""
    den = lambda p: p[eje] >= k if mayor else p[eje] <= k; out = []
    for a, b in zip(Q, Q[1:] + Q[:1]):
        if den(a) != den(b): f = (k - a[eje]) / (b[eje] - a[eje]); c = [a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])]; c[eje] = k; corte = tuple(c)
        if den(a): out.append(a)
        if den(a) != den(b): out.append(corte)
    return out


if CASA and E["suelo"].get("pieza"): junta_hundida(ms, E["suelo"]["pieza"])
elif CASA and E["suelo"].get("tipo") == "moqueta": pelo_de_moqueta(ms)
plano_planta("suelo", 0.0, ms, True)
for k_, z_ in enumerate(E["suelo"].get("zonas") or [] if CASA else []):       # (24 dic) el otro suelo de la planta (la cocina con baldosa), encima del primero, con su junquillo en la línea
    m2, r_ = None, z_["rect"]
    if z_.get("material") and not z_.get("pieza"): BIB["suelo_cat2"] = z_["material"]; ro_ = {"moqueta": 1.0, "tarima": 0.38, "espiga": 0.35, "vinilo": 0.42, "cemento": 0.5}.get(z_["tipo"], 0.45); m2 = mat("m_suelo2", color=z_["color"], rough=ro_, coat=0.12 if ro_ < 0.4 else 0.0, sheen=0.3 if ro_ == 1.0 else 0.0, pbr="suelo_cat2", pbr_color=True, pbr_tile=z_["material"]["m"], pbr_normal=0.9 if ro_ == 1.0 else 0.5); (mapa_de_suelo(m2, z_.get("giro", 0)) if E["render"].get("suelo_derecho", True) else girar_mapa(m2, -z_.get("giro", 0))); con_aguas(m2, z_.get("aguas"))
    elif z_.get("pieza"): m2 = mat("m_suelo2", img=z_["pieza"]["img"], tile=(z_["pieza"]["ancho"], z_["pieza"]["alto"]), rough=z_["pieza"].get("mate", 0.28), coat=0.2 if z_["pieza"].get("mate", 0.28) < 0.36 else 0.0); mapa_de_suelo(m2, -z_["pieza"].get("giro", 0))
    if m2 is None: continue
    junta_hundida(m2, z_["pieza"]) if z_.get("pieza") else pelo_de_moqueta(m2) if z_.get("tipo") == "moqueta" else None
    Q_ = list(PLANTA)
    for i_, v_ in enumerate(r_):
        if v_ is not None and Q_: Q_ = recortar(Q_, i_ // 2, v_, i_ % 2 == 0)
    if len(Q_) < 3: continue
    P0_, PLANTA = PLANTA, Q_
    try: plano_planta("suelo_zona", 0.0012, m2, True)
    finally: PLANTA = P0_
    JU_ = mat("junquillo", (176, 172, 164), metal=1.0, rough=0.35)
    for i_, v_ in enumerate(r_):                                              # el perfil que tapa la junta, solo donde hay suelo a los dos lados
        if v_ is None: continue
        e_ = i_ // 2; o_ = 1 - e_; C_ = sorted(a_[o_] + (v_ - a_[e_]) / (b_[e_] - a_[e_]) * (b_[o_] - a_[o_]) for a_, b_ in zip(PLANTA, PLANTA[1:] + PLANTA[:1]) if (a_[e_] > v_) != (b_[e_] > v_)); lo_, hi_ = r_[2 * o_], r_[2 * o_ + 1]
        for a_, b_ in zip(C_[::2], C_[1::2]):
            a_, b_ = a_ if lo_ is None else max(a_, lo_), b_ if hi_ is None else min(b_, hi_)
            if b_ - a_ > 0.05: caja("junquillo", *((v_ - 0.016, v_ + 0.016, a_, b_) if e_ == 0 else (a_, b_, v_ - 0.016, v_ + 0.016)), 0.0, 0.0042, JU_, bev=0.0015)
mt = mat("m_techo", tuple(E["techo"]["color_liso"]), rough=0.9) if CASA and E["techo"].get("color_liso") else mat("m_techo", img=E["techo"].get("textura"), uv=True, rough=0.9) if E["techo"].get("textura") else mat("m_techo", (236, 235, 232), rough=0.9)
plano_planta("techo" if not TI else "techo_tapa", H, mt, False)
if TI:
    ob_ = malla("techo", [tuple(v) for v in TI["vs"]], [tuple(f) for f in TI["fs"]], [mt]); bm_ = bmesh.new(); bm_.from_mesh(ob_.data); bmesh.ops.remove_doubles(bm_, verts=bm_.verts, dist=2e-4); bm_.normal_update()
    bmesh.ops.reverse_faces(bm_, faces=[f_ for f_ in bm_.faces if f_.normal.z > 0.05]); bm_.to_mesh(ob_.data); bm_.free()


def alto_en(x, y):
    """(25 dic) a qué altura está el techo encima de ese punto (techos_bajos.py y buhardilla.py)"""
    h_ = H if not TI else TI["alto"]
    if TI:
        for f_, k_ in zip(TI["fs"], TI["de"]):
            q_ = [TI["vs"][i_] for i_ in f_]; xs_, ys_ = [v_[0] for v_ in q_], [v_[1] for v_ in q_]
            if max(xs_) - min(xs_) > 1e-6 and max(ys_) - min(ys_) > 1e-6 and min(xs_) - 1e-6 <= x <= max(xs_) + 1e-6 and min(ys_) - 1e-6 <= y <= max(ys_) + 1e-6: p_ = TI["planos"][k_]; h_ = (p_["d"] - p_["n"][0] * x - p_["n"][1] * y) / p_["n"][2]; break
    return min([q["z"] for q in E.get("techos_bajos") or [] if q["x0"] <= x <= q["x1"] and q["y0"] <= y <= q["y1"]] + [h_])


for p in E["paredes"] if CASA else []:                                       # (25 dic) estores y persianas (estores.py), hasta el techo que tengan encima
    L_ = math.hypot(p["b"][0] - p["a"][0], p["b"][1] - p["a"][1]); eu_ = ((p["b"][0] - p["a"][0]) / max(1e-6, L_), (p["b"][1] - p["a"][1]) / max(1e-6, L_))
    for k_, q_ in enumerate(p.get("estores") or []):
        try: en_pared(estor_pro(f"estor_{p['nombre']}{k_}", q_, lambda u, a_=p["a"], e_=eu_: alto_en(a_[0] + e_[0] * u + e_[1] * 0.05, a_[1] + e_[1] * u - e_[0] * 0.05)), p["a"], p["b"])
        except Exception as e_: print("fallo en el estor de", p["nombre"], e_)


def luz_que_cabe(xa, xb, ya, yb):
    """(25 dic) con el techo inclinado, una luz grande y plana atravesaba las aguas: la más grande que cabe debajo, a dos metros o más si se puede → (parte del tamaño, altura)"""
    cx_, cy_, mejor = (xa + xb) / 2, (ya + yb) / 2, None
    for s_ in (0.6, 0.5, 0.4, 0.3, 0.2):
        z_ = min(alto_en(cx_ + a_ * s_ * (xb - xa) / 2, cy_ + b_ * s_ * (yb - ya) / 2) for a_ in (-1, -0.5, 0, 0.5, 1) for b_ in (-1, -0.5, 0, 0.5, 1)) - 0.03
        if mejor is None or z_ > mejor[1] + 0.05 and mejor[1] < 2.0: mejor = (s_, z_)
    return mejor


if CASA and (E.get("ventanas_techo") or E.get("hueco_escalera")):              # (1 ene, Pol) el agujero del techo y el de la escalera, con su cristal
    try: hacer_huecos(E, H, bpy.data.objects["techo"], [o_ for o_ in bpy.data.objects if o_.name.split(".")[0] in ("suelo", "suelo_zona")], mt, ms)
    except Exception as e_: print("FALLO huecos", type(e_).__name__, e_)
for k_, q_ in enumerate(E.get("techos_bajos") or []):                         # el dintel, la viga o el falso techo: macizo hasta el techo de verdad
    mb_ = mt
    if q_.get("como") == "pared":
        cx_, cy_ = (q_["x0"] + q_["x1"]) / 2, (q_["y0"] + q_["y1"]) / 2; W_ = [p for p in E["paredes"] if p.get("color_liso")]
        if W_: w_ = min(W_, key=lambda p: min(math.hypot(a_ - cx_, b_ - cy_) for a_, b_ in (p["a"], p["b"], ((p["a"][0] + p["b"][0]) / 2, (p["a"][1] + p["b"][1]) / 2)))); mb_ = bpy.data.materials.get("m_" + w_["nombre"]) or mt
    caja(f"techo_bajo{k_}", q_["x0"], q_["x1"], q_["y0"], q_["y1"], q_["z"], H + 0.01, mb_)
for k_, q_ in enumerate(E.get("vigas") or []):                                # (30 dic) las vigas del techo (vigas.py): las grandes, algo irregulares de color; las viguetas, entre ellas
    mb_ = acabado(f"viga_{'g' if q_.get('grande') else 'v'}{k_ % 3}", [int(min(255, v * (0.90, 1.0, 1.12)[k_ % 3])) for v in q_["color"]], madera=True) if q_.get("madera") else mt
    lx_ = q_["x1"] - q_["x0"] > q_["y1"] - q_["y0"]; ax_, ay_ = (q_["x1"] - q_["x0"]) / 2, (q_["y1"] - q_["y0"]) / 2; lar_, anc_ = (ax_, ay_) if lx_ else (ay_, ax_); v_ = caja(f"viga{k_}", -lar_, lar_, -anc_, anc_, q_["z0"], H + 0.01, mb_, bev=0.012 if q_.get("grande") else 0.006); v_.matrix_world = Matrix.Translation(((q_["x0"] + q_["x1"]) / 2, (q_["y0"] + q_["y1"]) / 2, 0)) @ Matrix.Rotation(0.0 if lx_ else math.pi / 2, 4, "Z")      # (siempre a lo largo, para que la veta vaya con ella)
# luz: área en el techo + mundo suave
def rectangulos_de_luz(Q, minimo=2.2, maximo=4):
    """los rectángulos más grandes que caben en la planta: una luz de techo en cada uno (en una habitación en L una sola dejaba el brazo a oscuras)"""
    xs, ys = sorted({q[0] for q in Q}), sorted({q[1] for q in Q})
    def den(x, y): return sum((a_[1] > y) != (b_[1] > y) and x < (b_[0] - a_[0]) * (y - a_[1]) / (b_[1] - a_[1]) + a_[0] for a_, b_ in zip(Q, Q[1:] + Q[:1])) % 2 == 1
    M_ = [[den((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2) for j in range(len(ys) - 1)] for i in range(len(xs) - 1)]; out = []
    for _ in range(maximo):
        mejor = None
        for i0 in range(len(xs) - 1):
            for j0 in range(len(ys) - 1):
                tope = len(ys) - 1
                for i1 in range(i0, len(xs) - 1):
                    j = j0
                    while j < tope and M_[i1][j]: j += 1
                    tope = j
                    if tope == j0: break
                    w_, h_ = xs[i1 + 1] - xs[i0], ys[tope] - ys[j0]; v_ = w_ * h_ * min(1, min(w_, h_) / 1.2)
                    if mejor is None or v_ > mejor[0]: mejor = (v_, i0, i1, j0, tope)
        if mejor is None or (out and mejor[0] < minimo): break
        _, i0, i1, j0, j1 = mejor; out.append((xs[i0], xs[i1 + 1], ys[j0], ys[j1]))
        for i in range(i0, i1 + 1):
            for j in range(j0, j1): M_[i][j] = False
    return out


for k_, (xa, xb, ya, yb) in enumerate(rectangulos_de_luz(PLANTA)):
    sl_, zl_ = luz_que_cabe(xa, xb, ya, yb) if TI else (0.6, None)
    luz = bpy.data.lights.new("techo", "AREA"); luz.shape = "RECTANGLE"; luz.size = (xb - xa) * sl_; luz.size_y = (yb - ya) * sl_
    luz.energy = 6 * (xb - xa) * (yb - ya); luz.color = (1, 0.985, 0.965) if CASA else (1, 0.96, 0.9)   # (los colores ya vienen de las fotos, con su luz: una luz cálida los teñía dos veces)
    lo = link(bpy.data.objects.new("luz_techo" + (str(k_) if k_ else ""), luz)); lo.location = ((xa + xb) / 2, (ya + yb) / 2, alto_en((xa + xb) / 2, (ya + yb) / 2) - 0.02 if zl_ is None else zl_); lo.visible_glossy = not CASA      # (24 dic) es la luz que rebota por toda la casa: en una mesa de cristal se veía como un rectángulo blanco en el techo
    if CASA:                                                                  # relleno suave a media altura, sin sombras: en una casa la luz rebota por todas partes y debajo de una encimera no está negro
        rl = bpy.data.lights.new("relleno", "POINT"); rl.energy = 1.5 * (xb - xa) * (yb - ya); rl.shadow_soft_size = 0.8; rl.use_shadow = False
        try: rl.cycles.cast_shadow = False
        except Exception: pass
        ro = link(bpy.data.objects.new("luz_relleno", rl)); ro.location = ((xa + xb) / 2, (ya + yb) / 2, 1.25); ro.visible_camera = ro.visible_glossy = False
# luz de día por cada ventana (donde hay cortinas), como en el modelo a mano
for o_ in E["objetos"]:
    if o_["tipo"] != "cortina" or (CASA and any(w_.get("ventanas") for w_ in E["paredes"])): continue   # (con ventanas de verdad, la luz entra por ellas)
    bc = o_["caja"]; ancho = max(bc["sx"], bc["sy"])
    lv = bpy.data.lights.new("ventana", "AREA"); lv.shape = "RECTANGLE"; lv.size = ancho; lv.size_y = min(2.3, H - 0.1)
    lv.energy = 140 * ancho; lv.color = (1.0, 0.98, 0.95)
    ov = link(bpy.data.objects.new("luz_ventana", lv))
    c_, s_ = math.cos(bc["yaw"]), math.sin(bc["yaw"]); dentro = Vector((-s_, c_, 0)) * -o_.get("detras", 1)
    ov.location = Vector((bc["cx"], bc["cy"], H / 2)) - dentro * 0.02
    # el área mira hacia -z local: girarla para que alumbre hacia dentro de la habitación
    ov.rotation_euler = dentro.to_track_quat("-Z", "Y").to_euler()
w = bpy.data.worlds.new("mundo"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.85, 0.88, 0.92, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.1
try:   # cielo real (HDRI) para lo que se ve por las ventanas
    cielo_ = json.load(open(E.get("biblioteca", ""), encoding="utf8")).get("cielo")
    if cielo_ and os.path.exists(cielo_):
        en = w.node_tree.nodes.new("ShaderNodeTexEnvironment"); en.image = bpy.data.images.load(cielo_, check_existing=True)
        w.node_tree.links.new(en.outputs[0], w.node_tree.nodes["Background"].inputs[0])
        if CASA:   # por la ventana se ve el cielo a pleno día (antes casi negro: el cristal hacía de espejo), sin meter más luz dentro
            nt_ = w.node_tree; lp = nt_.nodes.new("ShaderNodeLightPath"); mx_ = nt_.nodes.new("ShaderNodeMath"); mx_.operation = "MAXIMUM"; ra_ = nt_.nodes.new("ShaderNodeMapRange")
            nt_.links.new(lp.outputs["Is Camera Ray"], mx_.inputs[0]); nt_.links.new(lp.outputs["Is Transmission Ray"], mx_.inputs[1]); nt_.links.new(mx_.outputs[0], ra_.inputs["Value"])
            ra_.inputs["To Min"].default_value = 0.1; ra_.inputs["To Max"].default_value = 3.0; nt_.links.new(ra_.outputs["Result"], nt_.nodes["Background"].inputs[1])
except Exception as e_:
    print("sin cielo", e_)

# ------------------------------------------------------------------ muebles
ACTUAL[0] = coleccion("muebles")


def girar(objs, b):
    """las piezas se construyen centradas en (0,0) alineadas a ejes; aquí se giran y colocan en su sitio"""
    bpy.context.view_layer.update()
    M = Matrix.Translation((b["cx"], b["cy"], 0)) @ Matrix.Rotation(b["yaw"], 4, "Z")
    for o in objs:
        o.matrix_world = M @ o.matrix_world
        o["objeto"] = b["_id"]


def cajas_patas(ex, ey, z0, z1, pt):
    """(12 dic) las 4 patas finas de un mueble con hueco debajo (etapa_objetos.patas_por_geometria): devuelve la altura a la
    que empieza el cuerpo y las cajas (x0, x1, y0, y1, z0, z1) de las patas, en coordenadas locales del mueble"""
    if not pt: return z0, []
    alto = float(pt.get("alto", 0)); lado = float(pt.get("lado", 0.035)); dx, dy = pt.get("dentro", (lado, lado))
    if alto < 0.04 or z0 + alto > z1 - 0.1: return z0, []
    dx = min(max(dx, lado / 2), ex); dy = min(max(dy, lado / 2), ey); h = lado / 2
    cajas = [(sx * (ex - dx) - h, sx * (ex - dx) + h, sy * (ey - dy) - h, sy * (ey - dy) + h, z0, z0 + alto)
             for sx in (-1, 1) for sy in (-1, 1)]
    return z0 + alto, cajas


def mueble_caja(o, b, ex, ey):
    """armarios, muebles bajos, electrodomésticos: caja con las caras de fotos reales"""
    tx = o.get("texturas", {})
    cara = lambda k, col: mat(f"m{o['id']}_{k}", col, img=tx.get(k), uv=bool(tx.get(k)), rough=0.45)
    col = o["color"]
    z0, z1 = b["z0"], b["z1"]
    z0, patas = cajas_patas(ex, ey, z0, z1, o.get("patas"))   # con patas, el cuerpo empieza a la altura del hueco
    v = [(x, y, z) for z in (z0, z1) for y in (-ey, ey) for x in (-ex, ex)]
    caras = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    # orden de materiales: abajo, arriba, -y (frente "y0"), +y, -x, +x
    nombres = ["abajo", "arriba", "y0", "y1", "x0", "x1"]
    mats = [cara(k, col) for k in nombres]
    if o.get("pintada_como") and bpy.data.materials.get("m_" + o["pintada_como"]): mats = [bpy.data.materials["m_" + o["pintada_como"]]] * 6      # (24 dic) un pilar, con la misma pintura (y sus aguas) que su pared
    if o.get("color_lados") and not tx.get("x0"):   # costados lisos (etapa_escena), salvo que traigan su textura fundida
        ml = mat(f"m{o['id']}_lados", alb(o["color_lados"]), rough=0.45); mats[4] = mats[5] = ml
    if o.get("color_tapa") and not tx.get("arriba"):
        ct = o["color_tapa"]
        if max(ct) - min(ct) > 22:   # madera: veta de roble llevada al color real
            mats[1] = mat(f"m{o['id']}_tapa", ct, rough=0.5, pbr="roble", pbr_color=True, pbr_tile=0.8, pbr_normal=0.5)
        else:
            mats[1] = mat(f"m{o['id']}_tapa", alb(ct), rough=0.35, coat=0.2)
    uvs = [(0, 0), (1, 0), (1, 1), (0, 1),   # abajo
           (0, 0), (0, 1), (1, 1), (1, 0),   # arriba (u = x, v = y)
           (0, 0), (0, 1), (1, 1), (1, 0),   # y0 (visto desde -y: u = x)
           (1, 0), (0, 0), (0, 1), (1, 1),   # y1 (visto desde +y: u = -x)
           (1, 0), (0, 0), (0, 1), (1, 1),   # x0 (visto desde -x: u = -y)
           (0, 0), (0, 1), (1, 1), (1, 0)]   # x1 (visto desde +x: u = y)
    ob = malla(f"obj{o['id']}_{o['tipo']}", v, caras, mats, uvs=uvs, mat_idx=list(range(6)))
    bv = ob.modifiers.new("b", "BEVEL"); bv.width = 0.004; bv.segments = 2; bv.limit_method = "NONE"
    piezas = [ob]
    if patas:
        mp = mat(f"m{o['id']}_patas", alb(o.get("color_patas", (60, 55, 50))), rough=0.4)
        piezas += [caja(f"obj{o['id']}_pata{k}", *c_, mp, bev=0.003) for k, c_ in enumerate(patas)]
    return piezas


def modelo_biblioteca(clave, ex, ey, z0, z1, piezas):
    """mete un modelo real de la biblioteca (Poly Haven) escalado a la caja medida; True si lo consigue"""
    try:
        ruta = json.load(open(E.get("biblioteca", ""), encoding="utf8"))["modelos"][clave]
        with bpy.data.libraries.load(ruta, link=False) as (src, dst):
            dst.objects = [n for n in src.objects]
        obs = [ob for ob in dst.objects if ob is not None and ob.type == "MESH"]
        if not obs: return False
        for ob in obs: link(ob); ob.parent = None
        bpy.context.view_layer.update()
        pts = [ob.matrix_world @ Vector(v) for ob in obs for v in ob.bound_box]
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        s = (z1 - z0) / max(1e-3, hi.z - lo.z)
        cen = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
        M = Matrix.Translation((0, 0, z0)) @ Matrix.Scale(s, 4) @ Matrix.Translation(-cen)
        for ob in obs:
            ob.matrix_world = M @ ob.matrix_world; piezas.append(ob)
        return True
    except Exception as e_:
        print("sin modelo", clave, e_); return False


def plantilla(o):
    b = dict(o["caja"]); b["_id"] = o["id"]; tipo = o["tipo"]; col = o["color"]
    ex, ey = b["sx"] / 2, b["sy"] / 2; z0, z1 = b["z0"], b["z1"]; alto = z1 - z0
    p = o.get("ajuste", {})   # correcciones de la revisión
    ex *= p.get("esx", 1); ey *= p.get("esy", 1); b["cx"] += p.get("dx", 0); b["cy"] += p.get("dy", 0); b["yaw"] += p.get("dyaw", 0)
    z1 *= p.get("esz", 1)
    tx = o.get("texturas", {}); piezas = []
    if o.get("malla"):   # plan B: malla real reconstruida a partir de los puntos
        bpy.ops.wm.ply_import(filepath=o["malla"])
        ob = bpy.context.selected_objects[0]
        for c in ob.users_collection: c.objects.unlink(ob)
        link(ob); ob.name = f"obj{o['id']}_malla"
        m = bpy.data.materials.new(f"m{o['id']}_vc"); m.use_nodes = True; nt = m.node_tree
        a = nt.nodes.new("ShaderNodeVertexColor"); nt.links.new(a.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
        nt.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.7; ob.data.materials.append(m)
        ob["objeto"] = o["id"]; return [ob]
    PRO = {"silla": lambda: silla_pro(o, ex, ey, z0, z1), "mesa": lambda: mesa_pro(o, ex, ey, z0, z1), "mesita": lambda: mesa_pro(o, ex, ey, z0, z1),
           "sofa": lambda: sofa_pro(o, ex, ey, z0, z1), "sillon": lambda: sofa_pro(o, ex, ey, z0, z1),
           "escalera": lambda: escalera_segun(o, ex, ey, z0, z1, H), "radiador": lambda: radiador_segun(o, ex, ey, z0, z1),
           "lampara_techo": lambda: lampara_techo_pro(o, ex, ey, z0, z1, alto_en(b["cx"], b["cy"])), "tele": lambda: tele_pro(o, ex, ey, z0, z1),
           "cortina": lambda: cortina_pro(o, ex, ey, z0, z1, H), "lampara_pie": lambda: lampara_pie_pro(o, ex, ey, z0, z1)}
    con_fondo = CASA and not o.get("balda") and any(p["tipo"] == "hueco" for p in o.get("paneles") or []) and tx.get(o.get("frente", "y0"))      # (31 dic) una estantería de pared con costados y cosas dentro, y su foto de frente: salía una tabla pelada. En seis casas, las seis que daba el detector con esa medida eran cajones, ninguna una tabla suelta
    if tipo == "estanteria" and z0 > 0.4 and 2 * min(ex, ey) < 0.35 and alto < 0.55 and not con_fondo:   # balda colgada: tabla fina, no un bloque. (25 dic) Una de metro y medio de alto y 25 cm de ancho es una estantería estrecha, no una balda
        PRO["estanteria"] = lambda: estante_pro(o, ex, ey, z0, z1)
    if CASA:   # (23 dic) modelos_casa.py
        if o.get("en_pared"): return []   # puertas, ventanas y cuadros: ya van con su pared
        fr_ = lambda f: (lambda: f(o, ex, ey, z0, z1))
        PRO.update(lampara_techo=lambda: lampara_techo_segun(o, ex, ey, z0, z1, alto_en(b["cx"], b["cy"])), lampara_pie=fr_(lampara_segun) if "base" in o else PRO["lampara_pie"], sofa=fr_(sofa_segun), sillon=fr_(sofa_segun), silla=fr_(silla_segun), mesa=fr_(mesa_segun), mesita=fr_(frentes_pro) if o.get("paneles") else fr_(mesa_segun), cama=fr_(cuna_pro if o.get("cuna") else cama_pro), armario=fr_(frentes_pro), mueble_bajo=fr_(frentes_pro),
                   electrodomestico=fr_(electro_pro), inodoro=fr_(inodoro_segun), lavabo=fr_(lavabo_segun), banera=fr_(banera_segun if o.get("estilo") or o.get("mirada") else banera_pro), alfombra=fr_(alfombra_segun if o.get("clase") else alfombra_pro))
        if (o.get("opaca") or o.get("visillo")) and max(ex, ey) < 1.4 and not tx.get("tela"): PRO["cortina"] = lambda: cortina_tela(o, ex, ey, z0, z1, H)
        if tipo == "estanteria" and "estanteria" not in PRO: PRO["estanteria"] = fr_(frentes_pro)
        if o.get("cesto"): PRO[tipo] = fr_(cesto_ropa)
        if o.get("arbol_gato"): PRO[tipo] = fr_(arbol_gato)
        if o.get("mostrador"): PRO["mesa"] = fr_(barra_pro)
        if o.get("estilo") == "arcon": PRO["mueble_bajo"] = fr_(arcon_pro)
        if o.get("estilo") in ("pupitre", "secreter") and o.get("rampa"): PRO[tipo] = fr_(pupitre if o["estilo"] == "pupitre" else secreter)
    if tipo in PRO:
        piezas = PRO[tipo]()
        if o.get("tablero_img"):                                              # (24 dic) el mantel o el hule, con su dibujo de verdad (tableros.py)
            q_ = o["tablero_img"]; m_ = mat(f"obj{o['id']}_dibujo", img=q_["img"], tile=(q_["ancho"], q_["alto"]), rough=0.5, coat=0.12); girar_mapa(m_, q_.get("giro", 0))
            for p_ in piezas:
                if any(k_ in p_.name for k_ in ("_tablero", "_tab", "_mantel")): p_.data.materials.clear(); p_.data.materials.append(m_)
        if o.get("tapa_foto") and tipo in ("mesa", "mesita"):                 # (25 dic) la tapa con sus tablones, su tapete o su veta (tapas.py)
            try: piezas = list(piezas) + [foto_de_tapa(o, ex, ey, z1, o.get("tablero_que") == "mantel")]
            except Exception as e_: print("fallo en la foto de la tapa", o["id"], e_)
        if o.get("toallas"):
            try: piezas = list(piezas) + toallas_de(o)
            except Exception as e_: print("fallo en toalla", o["id"], e_)
        girar(piezas, b)
        return piezas
    if tipo in ("mueble_bajo", "armario", "electrodomestico", "otro", "estanteria"):
        piezas = mueble_caja(o, b, ex, ey)
    elif tipo == "tele":
        ne = mat("negro", (15, 15, 16), rough=0.3); pa = mat("pantalla", (6, 6, 8), rough=0.05, coat=1)
        d = min(ey, 0.03)
        piezas = [caja(f"obj{o['id']}_tele", -ex, ex, -d, d, z0, z1, ne, bev=0.004), caja(f"obj{o['id']}_pant", -ex + 0.01, ex - 0.01, -d - 0.002, -d, z0 + 0.01, z1 - 0.01, pa)]
    elif tipo in ("sofa", "sillon"):
        te = mat(f"m{o['id']}_tela", col, img=tx.get("tela") if o.get("tela_uniforme") else None, tile=(0.3, 0.3), rough=0.9, sheen=0.6, bump=0.15)
        # el respaldo va hacia la pared más cercana (lado y+ en coordenadas locales si 'respaldo'=1)
        sgn = o.get("respaldo", 1); prof = min(0.25, ey * 0.35); asiento = min(0.48, z0 + alto * 0.55)
        if o.get("partes") and len(o["partes"]) == 2:   # sofá en L: cuerpo principal + chaise longue, respaldo corrido
            (px0, px1, py0, py1), (cx0, cx1, cy0, cy1) = o["partes"]
            prof = 0.24; xs = [px0, px1, cx0, cx1]; xa, xb = min(xs), max(xs)
            yb0, yb1 = (py1 - prof, py1) if sgn > 0 else (py0, py0 + prof)
            for nm, (a0, a1, b0, b1) in (("p", o["partes"][0]), ("c", o["partes"][1])):
                piezas.append(blando(f"obj{o['id']}_base{nm}", a0, a1, b0, b1, z0, z0 + 0.22, te, 0.03, 0.02))
                s0, s1 = (b0 + 0.01, yb0) if sgn > 0 else (yb1, b1 - 0.01)
                n_ = max(1, round((a1 - a0) / 0.75))
                for j in range(n_):   # cojines del asiento
                    u0 = a0 + (a1 - a0) * j / n_ + 0.01; u1 = a0 + (a1 - a0) * (j + 1) / n_ - 0.01
                    piezas.append(blando(f"obj{o['id']}_asiento{nm}{j}", u0, u1, s0, s1, z0 + 0.22, asiento, te, 0.07, 0.12))
            n_ = max(1, round((xb - xa) / 0.7))
            for j in range(n_):   # respaldo en cojines
                u0 = xa + (xb - xa) * j / n_ + 0.01; u1 = xa + (xb - xa) * (j + 1) / n_ - 0.01
                piezas.append(blando(f"obj{o['id']}_respaldo{j}", u0, u1, yb0, yb1, z0 + 0.22, z1, te, 0.09, 0.18))
            # brazo solo en el extremo del cuerpo principal (el chaise queda abierto)
            fin = px0 if abs(px0 - xa) < 0.05 and not (abs(cx0 - xa) < 0.05) else px1
            ax0, ax1 = (fin, fin + 0.14) if fin == px0 else (fin - 0.14, fin)
            piezas.append(blando(f"obj{o['id']}_brazo", ax0, ax1, py0, py1, z0 + 0.22, asiento + 0.16, te, 0.05, 0.05))
            girar(piezas, b); return piezas
        piezas.append(blando(f"obj{o['id']}_base", -ex, ex, -ey, ey, z0, z0 + 0.25, te, 0.03, 0.02))
        piezas.append(blando(f"obj{o['id']}_asiento", -ex + 0.02, ex - 0.02, -ey + 0.01, ey - prof, z0 + 0.25, asiento, te, 0.06, 0.1) if sgn > 0 else
                      blando(f"obj{o['id']}_asiento", -ex + 0.02, ex - 0.02, -ey + prof, ey - 0.01, z0 + 0.25, asiento, te, 0.06, 0.1))
        ry0, ry1 = (ey - prof, ey) if sgn > 0 else (-ey, -ey + prof)
        piezas.append(blando(f"obj{o['id']}_respaldo", -ex, ex, ry0, ry1, z0 + 0.25, z1, te, 0.08, 0.15))
        if ex > 0.5:
            for sx in (-1, 1): piezas.append(blando(f"obj{o['id']}_brazo", sx * ex - 0.12 if sx > 0 else -ex, ex if sx > 0 else -ex + 0.12, -ey, ey, z0 + 0.25, min(z1, asiento + 0.18), te, 0.05, 0.05))
    elif tipo == "silla":
        cm = mat(f"m{o['id']}_silla", col, rough=0.4); pa = mat("patas_silla", (190, 155, 110), rough=0.5)
        hs = z0 + min(0.46, alto * 0.52); s = min(ex, ey)
        piezas.append(concha(f"obj{o['id']}_concha", s, hs, z1, cm))
        for sx in (-1, 1):
            for sy in (-1, 1): piezas.append(cil(f"obj{o['id']}_pata", (sx * s * 0.75, sy * s * 0.75, hs - 0.04), (sx * s * 0.95, sy * s * 0.95, z0), 0.015, pa, r1=0.011))
        # varillas metálicas en X entre las patas (estilo nórdico, como las del vídeo)
        al_ = mat("alambre", (25, 25, 25), metal=0.8, rough=0.35); zw = z0 + (hs - z0) * 0.45; k_ = 0.75 + 0.2 * 0.55
        esq = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        for j in range(4):
            a_, b_ = esq[j], esq[(j + 1) % 4]
            piezas.append(cil(f"obj{o['id']}_x", (a_[0] * s * k_, a_[1] * s * k_, zw - 0.05), (b_[0] * s * k_, b_[1] * s * k_, zw + 0.05), 0.003, al_, seg=6))
            piezas.append(cil(f"obj{o['id']}_x", (a_[0] * s * k_, a_[1] * s * k_, zw + 0.05), (b_[0] * s * k_, b_[1] * s * k_, zw - 0.05), 0.003, al_, seg=6))
    elif tipo in ("mesa", "mesita"):
        tm = mat(f"m{o['id']}_tablero", col, img=tx.get("arriba"), uv=bool(tx.get("arriba")), rough=0.25, coat=0.3)
        pm = mat(f"m{o['id']}_patas", o.get("color_patas", col), rough=0.5)
        e = 0.035
        top = caja(f"obj{o['id']}_tablero", -ex, ex, -ey, ey, z1 - e, z1, tm, bev=0.006)
        if tx.get("arriba"):
            uvl = top.data.uv_layers.new()
            for poly in top.data.polygons:
                for li in poly.loop_indices:
                    co = top.data.vertices[top.data.loops[li].vertex_index].co; uvl.data[li].uv = ((co.x + ex) / (2 * ex), (co.y + ey) / (2 * ey))
        piezas.append(top)
        for sx in (-1, 1):
            for sy in (-1, 1): piezas.append(caja(f"obj{o['id']}_pata", sx * (ex - 0.08) - 0.03, sx * (ex - 0.08) + 0.03, sy * (ey - 0.08) - 0.03, sy * (ey - 0.08) + 0.03, z0, z1 - e, pm))
    elif tipo == "lampara_techo":
        ni = mat("niquel", (190, 185, 178), metal=1, rough=0.3); led = mat("led", (255, 248, 235), emit=12)
        piezas += [caja(f"obj{o['id']}_placa", -0.08, 0.08, -0.08, 0.08, H - 0.02, H, ni), caja(f"obj{o['id']}_cuerpo", -ex, ex, -max(ey, 0.04), max(ey, 0.04), z0 + 0.01, z0 + 0.05, ni, bev=0.005),
                   caja(f"obj{o['id']}_luz", -ex + 0.01, ex - 0.01, -max(ey, 0.04) + 0.01, max(ey, 0.04) - 0.01, z0, z0 + 0.01, led)]
        for sx in (-1, 1): piezas.append(cil(f"obj{o['id']}_cable{sx}", (sx * ex * 0.8, 0, z0 + 0.05), (sx * ex * 0.8, 0, H), 0.0015, ni, seg=6))
    elif tipo == "lampara_pie":
        ac = mat("acero", (200, 198, 195), metal=1, rough=0.3); pt = mat(f"m{o['id']}_pantalla", col, emit=2.5, rough=0.8)
        r = min(ex, ey)
        piezas += [cil(f"obj{o['id']}_base", (0, 0, 0), (0, 0, 0.02), r * 0.8, ac), cil(f"obj{o['id']}_palo", (0, 0, 0.02), (0, 0, z1 - 0.3), 0.012, ac),
                   cil(f"obj{o['id']}_pantalla", (0, 0, z1 - 0.32), (0, 0, z1), r, pt, r1=r * 0.7)]
    elif tipo == "planta" and o.get("especie"):                               # (24 dic) con su porte
        cz = o.get("recipiente", "ceramica"); w_ = max(ex, ey); rm = min(0.28, max(0.05, o["an_maceta"] / 2 if o.get("an_maceta") else 0.30 * 2 * w_ * 0.8)); vd = tuple(col[:3]) if col[1] >= max(col[0], col[2]) - 4 and sum(col[:3]) > 90 else (66, 98, 46)
        piezas += planta_pro(f"obj{o['id']}", o["especie"], w_, alto, rm, min(0.34 * alto, 1.9 * rm, 0.45), vd, tuple(o.get("maceta") or (226, 222, 214)), random.Random(31 + o["id"]), cz, o.get("flor"), o.get("flor_tipo"))
        for p_ in piezas: p_.location.z += z0
    elif tipo == "planta" and modelo_biblioteca("planta" if alto > 0.45 else "planta_pequena", ex, ey, z0, z1, piezas):
        pass
    elif tipo == "planta":
        mc = mat("maceta", (190, 180, 165), rough=0.7); hj = mat("hojas", (45, 80, 45), rough=0.6)
        r = min(ex, ey); hp = min(0.35, alto * 0.35)
        piezas.append(cil(f"obj{o['id']}_maceta", (0, 0, z0), (0, 0, z0 + hp), r * 0.6, mc, r1=r * 0.7))
        rnd = random.Random(o["id"])
        for j in range(25):
            a = rnd.uniform(0, 6.28); e = rnd.uniform(0.3, 1.3); L = (z1 - z0 - hp) * rnd.uniform(0.5, 1)
            q = cil(f"obj{o['id']}_hoja", (0, 0, z0 + hp), (math.cos(a) * L * math.cos(e) * r / max(r, 0.2), math.sin(a) * L * math.cos(e) * r / max(r, 0.2), z0 + hp + L * math.sin(e)), 0.025, hj, seg=6, r1=0.004)
            q.scale = (1.5, 0.3, 1); piezas.append(q)
    elif tipo == "radiador":
        rd = mat("radiador", (236, 230, 212), rough=0.3, coat=0.2); L_ = 2 * max(ex, ey); k = max(3, int(L_ / 0.08)); larg_x = ex >= ey
        for j in range(k):
            a = -L_ / 2 + j * L_ / k
            piezas.append(caja(f"obj{o['id']}_el", a + 0.004, a + L_ / k - 0.004, -min(ex, ey), min(ex, ey), z0, z1, rd, bev=0.01) if larg_x else
                          caja(f"obj{o['id']}_el", -min(ex, ey), min(ex, ey), a + 0.004, a + L_ / k - 0.004, z0, z1, rd, bev=0.01))
    elif tipo == "cortina":
        cm = mat(f"m{o['id']}_cortina", col, rough=0.9, alpha=0.8, transm=0.3, sheen=0.4)
        larg_x = ex >= ey; Lc = 2 * max(ex, ey); n = int(Lc / 0.01); vs = []; fs = []
        for kz in range(21):
            z = z0 + (z1 - z0) * kz / 20
            for j in range(n + 1):
                a = -Lc / 2 + Lc * j / n; d = 0.04 * math.sin(2 * math.pi * a / 0.13)
                vs.append((a, d, z) if larg_x else (d, a, z))
        for kz in range(20):
            for j in range(n): i = kz * (n + 1) + j; fs.append((i, i + 1, i + n + 2, i + n + 1))
        piezas.append(malla(f"obj{o['id']}_cortina", vs, fs, [cm], suave=True))
    elif tipo == "escalera":
        gr = mat(f"m{o['id']}_peldano", col, rough=0.35, bump=0.1); cuerpo_ = mat("escalera_cuerpo", (236, 234, 228), rough=0.8)
        n = max(2, round(alto / 0.18)); larg_x = ex >= ey; Lp = 2 * max(ex, ey); an = min(ex, ey)
        sube = o.get("sube", 1)
        for j in range(n):
            a0 = -Lp / 2 + Lp * j / n; a1 = Lp / 2
            zt = z0 + alto * (j + 1) / n
            if sube < 0: a0, a1 = -Lp / 2, Lp / 2 - Lp * j / n
            piezas.append(caja(f"obj{o['id']}_p{j}", a0, a1, -an, an, z0 + alto * j / n, zt - 0.03, cuerpo_) if larg_x else caja(f"obj{o['id']}_p{j}", -an, an, a0, a1, z0 + alto * j / n, zt - 0.03, cuerpo_))
            h0, h1 = (a0 - 0.02, a0 + Lp / n + 0.01) if sube > 0 else (a1 - Lp / n - 0.01, a1 + 0.02)   # huella de piedra con vuelo
            piezas.append(caja(f"obj{o['id']}_h{j}", h0, h1, -an - 0.01, an + 0.01, zt - 0.03, zt, gr, bev=0.004) if larg_x else caja(f"obj{o['id']}_h{j}", -an - 0.01, an + 0.01, h0, h1, zt - 0.03, zt, gr, bev=0.004))
        # barandilla blanca de balaustres torneados en el lado libre, pasamanos inclinado
        if o.get("barandilla"):
            bl = mat("baranda", (238, 236, 230), rough=0.4); sb = o["barandilla"] * (an - 0.04)
            hue = Lp / n; zpaso = alto / n
            for j in range(n):
                for k in range(2):
                    a = -Lp / 2 + hue * (j + 0.25 + 0.5 * k) if sube > 0 else Lp / 2 - hue * (j + 0.25 + 0.5 * k)
                    zb = z0 + zpaso * (j + 1)
                    ztop = min(zb + 0.9, H - 0.03)
                    if ztop - zb < 0.2: continue
                    pz = (a, sb, zb) if larg_x else (sb, a, zb); pt = (a, sb, ztop) if larg_x else (sb, a, ztop)
                    piezas.append(cil(f"obj{o['id']}_bal", pz, pt, 0.018, bl, seg=10, r1=0.014))
            a_ini = -Lp / 2 if sube > 0 else Lp / 2; a_fin = -a_ini
            p0 = (a_ini, sb, z0 + zpaso + 0.92) if larg_x else (sb, a_ini, z0 + zpaso + 0.92)
            zf = min(z0 + alto + 0.92, H - 0.03); a_fin = a_ini + (a_fin - a_ini) * (zf - (z0 + zpaso + 0.92)) / max(1e-3, alto - zpaso)
            p1 = (a_fin, sb, zf) if larg_x else (sb, a_fin, zf)
            piezas.append(cil(f"obj{o['id']}_pasamanos", p0, p1, 0.03, bl, seg=12))
            pp = (a_ini, sb, z0) if larg_x else (sb, a_ini, z0)
            piezas.append(caja(f"obj{o['id']}_poste", pp[0] - 0.05, pp[0] + 0.05, pp[1] - 0.05, pp[1] + 0.05, z0, z0 + zpaso + 1.0, bl, bev=0.01))
    elif tipo == "cama":
        tl = mat(f"m{o['id']}_ropa", col, img=tx.get("arriba"), uv=False, tile=(1, 1), rough=0.9, sheen=0.5)
        piezas += [blando(f"obj{o['id']}_colchon", -ex, ex, -ey, ey, z0, z1 * 0.85, tl, 0.06, 0.05)]
    elif tipo == "espejo_pie" and CASA: piezas = espejo_pie_pro(o, ex, ey, z0, z1)
    elif tipo == "piano" and CASA: piezas = piano_pro(o, ex, ey, z0, z1)
    elif tipo == "puerta" and CASA and o.get("abierta"):
        piezas = puerta_abierta_pro(o, ex, ey, z0, z1)
    elif tipo in ("alfombra", "cuadro", "puerta"):
        piezas = mueble_caja(o, b, ex, ey)
    else:
        piezas = mueble_caja(o, b, ex, ey)
    if o.get("sin_brazo") and tipo in ("sofa", "sillon") and piezas:          # (29 dic) el brazo que no está (sitio.brazos), con sus cantos y sus patas
        k_ = 0 if str(o.get("frente") or "y0")[0] == "y" else 1; lim = (ex if k_ == 0 else ey) - 0.27; bpy.context.view_layer.update()
        for ob in list(piezas):
            if ob is None or "_brazo" not in ob.name and "_vivo" not in ob.name: continue
            q = [(ob.matrix_world @ Vector(c))[k_] for c in ob.bound_box]; m_ = (min(q) + max(q)) / 2
            if max(q) - min(q) < 0.45 and any(m_ * s_ > lim for s_ in o["sin_brazo"]): piezas.remove(ob); bpy.data.objects.remove(ob, do_unlink=True)
    girar(piezas, b)
    return piezas


if CASA: barras_de_cortina(E["objetos"])
H_ALTO = H
for k_, r_ in enumerate(E.get("empotrados") or [] if CASA else []):              # (31 dic) el frente de obra con los armarios a ras y su hueco (empotrados.py)
    try:
        nm_ = f"frente_obra{k_}"; mf_ = mat(nm_, tuple(r_.get("color") or (232, 230, 224)), rough=0.55); fo_, al_ = r_["fondo"], r_["alto"]; P_ = marco_con_huecos(nm_, 0.0, r_["L"], 0.0, al_, -fo_, -fo_ + 0.024, [tuple(h) for h in r_["huecos"]], mf_)
        for a_, b_, c_, d_ in r_["huecos"]:                                   # los costados y el techo del hueco
            P_ += [caja(nm_ + "_costado", a_ - 0.018, a_, -fo_ + 0.001, -0.001, c_, d_, mf_), caja(nm_ + "_costado", b_, b_ + 0.018, -fo_ + 0.001, -0.001, c_, d_, mf_)] + ([caja(nm_ + "_dintel", a_ - 0.018, b_ + 0.018, -fo_ + 0.001, -0.001, d_, d_ + 0.018, mf_)] if d_ < al_ - 0.03 else []) + ([caja(nm_ + "_suelo", a_ - 0.018, b_ + 0.018, -fo_ + 0.001, -0.001, c_ - 0.018, c_, mf_)] if c_ > 0.05 else [])
        for q_ in r_.get("tablas") or []: P_.append(caja(nm_ + "_tabla", q_["u0"], q_["u1"], -fo_ + 0.035, -0.001, q_["z"] - 0.040, q_["z"], acabado(nm_ + "_tabla", q_["color"]) if q_.get("color") else mf_, bev=0.003))
        Mm_ = Matrix(((r_["e"][0], -r_["n"][0], 0, r_["a"][0]), (r_["e"][1], -r_["n"][1], 0, r_["a"][1]), (0, 0, 1, 0), (0, 0, 0, 1)))
        for ob_ in P_: ob_.matrix_world = Mm_ @ ob_.matrix_world
    except Exception as e_: print("FALLO frente de obra", e_)

for o in E["objetos"]:
    if o.get("en_encimera"): continue                                         # (26 dic) la placa de cocinar la dibuja la encimera
    if TI: H = min(H_ALTO, alto_en(o["caja"]["cx"], o["caja"]["cy"]))         # la lámpara cuelga del techo que tiene encima, y la barra de la cortina no se sale por él
    APAGADA[0] = o.get("encendida") is False
    try:
        plantilla(o)
    except Exception as ex_:
        print("FALLO plantilla", o["id"], o["tipo"], ex_)
APAGADA[0] = False
H = H_ALTO


def huecos_de_lavabo():
    """(30 dic) el seno baja unos diez centímetros dentro de su mueble: sin abrirle el hueco, la tapa del mueble lo cruzaba y el lavabo salía macizo"""
    for o in E["objetos"]:
        if o["tipo"] != "lavabo" or not (o.get("sobre") or o.get("encastrado")) or o.get("mueble") is None: continue
        S = [q for q in bpy.data.objects if q.type == "MESH" and q.name.startswith(f"obj{o['id']}_seno")]; M_ = [q for q in bpy.data.objects if q.type == "MESH" and q.name.startswith(f"obj{o['mueble']}_")]
        if not S or not M_: continue
        bpy.context.view_layer.update(); b = o["caja"]; R = Matrix.Translation((b["cx"], b["cy"], 0)) @ Matrix.Rotation(b["yaw"], 4, "Z"); I = R.inverted(); V = [I @ (q.matrix_world @ v.co) for q in S for v in q.data.vertices]
        x0, x1, y0, y1, z0, z1 = (g(v[k] for v in V) for k in range(3) for g in (min, max)); m = 0.032
        if x1 - x0 < 0.2 or y1 - y0 < 0.2: continue
        c = caja("tmp_hueco", x0 + m, x1 - m, y0 + m, y1 - m, z0 - 0.012, z1 + 0.02, None, bev=0); c.matrix_world = R; bpy.context.view_layer.update()
        for q in M_:
            W_ = [I @ (q.matrix_world @ Vector(k)) for k in q.bound_box]
            if max(p[2] for p in W_) < z0 - 0.012 or max(p[0] for p in W_) < x0 + m or min(p[0] for p in W_) > x1 - m or max(p[1] for p in W_) < y0 + m or min(p[1] for p in W_) > y1 - m: continue
            d = q.modifiers.new("hueco", "BOOLEAN"); d.operation = "DIFFERENCE"; d.object = c; d.solver = "EXACT"; bpy.context.view_layer.objects.active = q
            with bpy.context.temp_override(object=q, active_object=q, selected_objects=[q]):
                for k in [k.name for k in q.modifiers]: bpy.ops.object.modifier_apply(modifier=k)
        bpy.data.objects.remove(c, do_unlink=True)


try: huecos_de_lavabo()
except Exception as ex_: print("FALLO huecos_de_lavabo", ex_)


def piezas_sueltas():
    """(26 dic) una pieza que un modelo crea y no devuelve se queda sin colocar, en el centro de la casa: el cuerpo de un horno tapaba media habitación. La que está lejos de su mueble, fuera"""
    import re
    bpy.context.view_layer.update(); K = {o["id"]: o for o in E["objetos"]}; fuera = []
    for ob in [q for q in bpy.data.objects if q.type == "MESH" and q.name.startswith("obj")]:
        m = re.match(r"obj(\d+)_", ob.name); o = K.get(int(m[1])) if m else None
        if o is None or o["tipo"] == "cortina" and re.search(r"_(barra|rem|anilla|soporte)", ob.name): continue      # (29 dic) la barra es de las dos hojas: su centro cae lejos de cada una
        b = o["caja"]; P = [ob.matrix_world @ Vector(c) for c in ob.bound_box]; d = math.hypot(sum(p.x for p in P) / 8 - b["cx"], sum(p.y for p in P) / 8 - b["cy"])
        if d > math.hypot(b["sx"], b["sy"]) / 2 + 0.9: fuera.append(ob.name); bpy.data.objects.remove(ob, do_unlink=True)
    if fuera: print("FALLO piezas sin colocar, fuera:", ", ".join(fuera[:12]))


piezas_sueltas()
if CASA: poner_cosas()
for k_, q_ in enumerate(E.get("luces_mueble") or []) if CASA else ():             # (26 dic) los focos de debajo de los armarios de la cocina
    foco_bajo_mueble(f"foco_mueble{k_}", q_)

# ------------------------------------------------------------------ corrección de color mueble a mueble (la calculan las fichas comparando con la foto)
def corregir_color(ob, corr):
    lin = [max(0.05, c) ** 2.2 for c in corr]
    for slot in ob.material_slots:
        m = slot.material
        if not m or not m.node_tree: continue
        clave = f"{m.name}__c{ob['objeto']}"
        m2 = bpy.data.materials.get(clave)
        if m2 is None:
            m2 = m.copy(); m2.name = clave; nt = m2.node_tree
            for b_ in [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"]:
                ent = b_.inputs["Base Color"]
                if ent.is_linked:
                    src = ent.links[0].from_socket
                    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1.0
                    nt.links.new(src, mx.inputs[6]); mx.inputs[7].default_value = (lin[0], lin[1], lin[2], 1); nt.links.new(mx.outputs[2], ent)
                else:
                    v = ent.default_value; ent.default_value = (min(1, v[0] * lin[0]), min(1, v[1] * lin[1]), min(1, v[2] * lin[2]), v[3])
        slot.material = m2


_corr = {o["id"]: o["corr_color"] for o in E["objetos"] if o.get("corr_color")}
if _corr:
    for ob in list(COL["muebles"].objects):
        if ob.type == "MESH" and "objeto" in ob and int(ob["objeto"]) in _corr:
            corregir_color(ob, _corr[int(ob["objeto"])])

def caras_planas(objs, grados=50):
    """(25 dic) lo plano, plano. Al redondear un canto o cerrar un cilindro, el sombreado suave torcía también las caras grandes (10,6° en las esquinas de cada puerta, balda y tablero; 46° en un tablero redondo): los muebles se veían hinchados, con los reflejos curvos, y el cristal de un jarrón salía negro. Cada cara grande recupera su dirección y cada canto queda vivo (o con su redondeo, si lo lleva)"""
    n = 0; vistas = set()
    for ob in objs:
        if ob.type != "MESH": continue
        tp = [m.type for m in ob.modifiers]; blandos = {"SUBSURF", "CAST", "CLOTH", "DISPLACE", "SMOOTH", "REMESH"}
        if "BEVEL" in tp and not blandos & set(tp):
            for m in ob.modifiers:
                if m.type == "BEVEL": m.harden_normals = True; n += 1
        elif not blandos & set(tp) and ob.data.name not in vistas and not ob.data.has_custom_normals and len(ob.data.polygons) and any(p.use_smooth for p in ob.data.polygons):
            vistas.add(ob.data.name); ob.data.set_sharp_from_angle(angle=math.radians(grados)); n += 1
    return n


if E["render"].get("caras_planas", True):
    try: print("caras planas:", caras_planas(bpy.data.objects))
    except Exception as e_: print("caras planas:", e_)

# ------------------------------------------------------------------ exportar mallas para la revisión
os.makedirs(os.path.join(T, "mallas"), exist_ok=True)
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
por = {}
for ob in COL["muebles"].objects:
    if ob.type != "MESH" or "objeto" not in ob: continue
    e = ob.evaluated_get(dg); me = e.to_mesh(); mw = ob.matrix_world
    me.calc_loop_triangles()
    vs = [tuple(mw @ v.co) for v in me.vertices]; tr = [tuple(t.vertices) for t in me.loop_triangles]
    d = por.setdefault(int(ob["objeto"]), {"v": [], "f": []}); base = len(d["v"])
    d["v"] += vs; d["f"] += [(a + base, b + base, c + base) for a, b, c in tr]
    e.to_mesh_clear()
json.dump({str(k): v for k, v in por.items()}, open(os.path.join(T, "mallas", "mallas.json"), "w"))
exec(open(os.path.join(AQUI_PROG, "revelado.py"), encoding="utf8").read())


def exposicion_auto(objetivo=0.30):
    """(24 dic) el brillo, como lo ajusta una cámara: se dibuja la habitación en pequeño desde los puntos de vista y se mira cuánta luz hay (sin contar las ventanas)"""
    antes = (sc.camera, sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage, sc.cycles.samples, sc.cycles.use_denoising, sc.render.filepath, sc.render.image_settings.file_format, sc.render.engine); L_ = []
    try:
        sc.render.engine = "CYCLES"; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 192, 96, 100; sc.cycles.samples = 24; sc.cycles.use_denoising = False; sc.render.image_settings.file_format = "OPEN_EXR"
        for i, p in enumerate(E["puntos"][:3]):
            cd = bpy.data.cameras.new("medidor"); cd.type = "PANO"
            try: cd.panorama_type = "EQUIRECTANGULAR"
            except Exception: cd.cycles.panorama_type = "EQUIRECTANGULAR"
            c = link(bpy.data.objects.new("medidor", cd)); c.location = p["pos"]; c.rotation_euler = (math.pi / 2, 0, 0); sc.camera = c; r_ = os.path.join(T, f"medidor{i}.exr"); sc.render.filepath = r_; bpy.ops.render.render(write_still=True)
            im = bpy.data.images.load(r_); px = list(im.pixels); w_, h_ = im.size; k = im.channels; l_ = sorted(0.2126 * px[j] + 0.7152 * px[j + 1] + 0.0722 * px[j + 2] for y in range(int(h_ * 0.18), int(h_ * 0.86)) for x in range(w_) for j in ((y * w_ + x) * k,)); L_.append(sum(l_[int(0.02 * len(l_)):int(0.90 * len(l_))]) / max(1, int(0.88 * len(l_)))); bpy.data.images.remove(im); bpy.data.objects.remove(c); os.remove(r_)
    except Exception as e_: print("sin exposición automática", e_)
    sc.camera, sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage, sc.cycles.samples, sc.cycles.use_denoising, sc.render.filepath, sc.render.image_settings.file_format, sc.render.engine = antes
    L_ = [x for x in L_ if x > 1e-5]
    if not L_: return None
    ev = max(-2.5, min(1.5, math.log2(objetivo / (sorted(L_)[len(L_) // 2])))); print(f"exposición automática: {ev:.2f} (luz media {sorted(L_)[len(L_) // 2]:.3f})"); return ev


if CASA and E["render"].get("calibrar", True) and not os.environ.get("SIN_CALIBRAR"):
    try: exec(open(os.path.join(AQUI_PROG, "calibrar.py"), encoding="utf8").read()); calibrar_con_fotos(vueltas=int(os.environ.get("CAL_VUELTAS", 2)), prueba=int(os.environ.get("CAL_PRUEBA", 0)))
    except Exception as e_:
        import traceback; print("sin calibrar:", traceback.format_exc())
EXPO_AUTO = exposicion_auto() if CASA and E["render"].get("exposicion_auto", True) else None
if EXPO_AUTO is not None: revelar(EXPO_AUTO)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(T, "escena.blend"))
print("ESCENA OK", len(por))
if MODO == "solo_escena":
    sys.exit(0)

# ------------------------------------------------------------------ renders 360 desde los puntos de grabación
sc.render.engine = "CYCLES"
try:
    pr = bpy.context.preferences.addons["cycles"].preferences
    for tipo_ in ("OPTIX", "CUDA"):
        try:
            pr.compute_device_type = tipo_; pr.get_devices()
            if any(d.type == tipo_ for d in pr.devices): break
        except Exception: pass
    for d in pr.devices: d.use = d.type != "CPU"
    sc.cycles.device = "GPU" if any(d.use for d in pr.devices) else "CPU"   # sin gráfica: con el procesador
except Exception as e_:
    print("sin GPU", e_)
sc.cycles.samples = E["render"]["muestras"]; sc.cycles.use_denoising = True
sc.view_settings.use_curve_mapping = False; sc.view_settings.view_transform = "AgX"; sc.view_settings.exposure = E["render"].get("exposicion", -0.9)
for lk in (("AgX - Punchy", "Punchy") if CASA else ()) + ("AgX - Medium High Contrast", "Medium High Contrast"):
    try: sc.view_settings.look = lk; break
    except Exception: pass
if CASA and E["render"].get("revelado", "neutro") == "neutro": revelar(EXPO_AUTO if EXPO_AUTO is not None else sc.view_settings.exposure - 0.3)   # respeta los colores medidos (AgX vira la madera a rosa y lava los contrastes)
def elegir_vista_ficha(o, nombres, cams_):
    """De las fotos donde sale el mueble, la que lo enseña más entero (sin otro mueble delante en el modelo),
    centrado y grande. Antes se cogía la primera y a veces la mesa tapaba el mueble entero."""
    import random
    pref = f"obj{o['id']}_"
    tris = []   # puntos repartidos por la SUPERFICIE (un armario es una caja de 8 vértices: con vértices no basta)
    for ob in sc.objects:
        if ob.type == "MESH" and ob.name.startswith(pref) and not ob.hide_render:
            me = ob.data; me.calc_loop_triangles(); mw = ob.matrix_world
            for lt in me.loop_triangles:
                a, b_, c_ = (mw @ me.vertices[i].co for i in lt.vertices)
                ar = (b_ - a).cross(c_ - a).length / 2
                if ar > 1e-6: tris.append((ar, a, b_, c_))
    if not tris: return nombres[0] if nombres else None
    rr = random.Random(o["id"]); pesos = [t_[0] for t_ in tris]; pts = []
    for t_ in rr.choices(tris, weights=pesos, k=300):
        u1, u2 = rr.random(), rr.random()
        if u1 + u2 > 1: u1, u2 = 1 - u1, 1 - u2
        pts.append(t_[1] + (t_[2] - t_[1]) * u1 + (t_[3] - t_[1]) * u2)
    dg = bpy.context.evaluated_depsgraph_get(); mejor = (-1, None)
    for n in nombres:
        c = cams_[n]; R_ = Matrix([list(r) for r in c["R"]]); C_ = Vector(c["C"])
        vistos = 0; dentro = 0; us = []; vs_ = []
        for P in pts:
            pc = R_ @ (P - C_)
            if pc.z <= 0.05: continue
            u = c["fx"] * pc.x / pc.z + c["cx"]; v = c["fy"] * pc.y / pc.z + c["cy"] if "fy" in c else c["fx"] * pc.y / pc.z + c["cy"]
            if not (0 <= u < c["w"] and 0 <= v < c["h"]): continue
            dentro += 1; d = P - C_; dist = d.length
            ok, loc, nor, idx, hit, _ = sc.ray_cast(dg, C_, d.normalized(), distance=dist + 0.02)
            if ok and hit is not None and (hit.name.startswith(pref) or (loc - P).length < 0.04):
                vistos += 1; us.append(u); vs_.append(v)
        if vistos < 8: continue
        frac = vistos / len(pts); area = (max(us) - min(us)) * (max(vs_) - min(vs_)) / (c["w"] * c["h"])
        cu = abs((sum(us) / len(us)) / c["w"] - 0.5) + abs((sum(vs_) / len(vs_)) / c["h"] - 0.5)
        nota = frac * frac * min(area, 0.45) * (1.2 - cu)
        if nota > mejor[0]: mejor = (nota, n)
    print("FICHA vista", o["id"], mejor)
    return mejor[1] or (nombres[0] if nombres else None)


if MODO == "fichas":   # cada mueble visto desde la misma cámara que su mejor foto, para compararlos uno a uno
    cams_ = {c["nombre"]: c for c in json.load(open(os.path.join(T, "camaras.json"), encoding="utf8"))}
    os.makedirs(os.path.join(T, "fichas"), exist_ok=True)
    sc.cycles.samples = 24
    for o in E["objetos"]:
        vis = [v for v in o.get("vistas", []) if v in cams_]
        if not vis: continue
        nombre_ = elegir_vista_ficha(o, vis[:40], cams_)
        if not nombre_: continue
        c = cams_[nombre_]
        R_ = Matrix([list(r) for r in c["R"]]); Cw = Vector(c["C"])
        Mcw = R_.transposed() @ Matrix(((1, 0, 0), (0, -1, 0), (0, 0, -1)))
        cd = bpy.data.cameras.new(f"ficha{o['id']}"); cd.sensor_fit = "HORIZONTAL"; cd.sensor_width = 36
        cd.lens = c["fx"] * 36 / c["w"]
        cd.shift_x = -(c["cx"] - c["w"] / 2) / c["w"]; cd.shift_y = (c["cy"] - c["h"] / 2) / c["w"]
        cam = link(bpy.data.objects.new(f"ficha{o['id']}", cd)); cam.matrix_world = Matrix.Translation(Cw) @ Mcw.to_4x4()
        sc.render.image_settings.file_format = "JPEG"; sc.camera = cam; sc.render.resolution_x = 640; sc.render.resolution_y = int(640 * c["h"] / c["w"])
        sc.render.filepath = os.path.join(T, "fichas", f"obj{o['id']:02d}.jpg"); bpy.ops.render.render(write_still=True)
        o["_ficha_cam"] = nombre_
    json.dump({str(o["id"]): o.get("_ficha_cam") for o in E["objetos"]}, open(os.path.join(T, "fichas", "camaras.json"), "w"))
    sys.exit(0)
if MODO == "previa":   # vista rápida para revisar (2048 px, pocas muestras)
    E["render"]["ancho"] = 2048; sc.cycles.samples = 24
W = E["render"]["ancho"]; sc.render.resolution_x = W; sc.render.resolution_y = W // 2
sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 92
os.makedirs(os.path.join(T, "resultado"), exist_ok=True)
for i, p in enumerate(E["puntos"]):
    cd = bpy.data.cameras.new(f"pano{i}"); cd.type = "PANO"
    try: cd.panorama_type = "EQUIRECTANGULAR"
    except Exception: cd.cycles.panorama_type = "EQUIRECTANGULAR"
    c = link(bpy.data.objects.new(f"pano{i}", cd)); c.location = p["pos"]; c.rotation_euler = (math.pi / 2, 0, 0)
    sc.camera = c; sc.render.filepath = os.path.join(T, "resultado", f"p{i}_{W}.jpg"); bpy.ops.render.render(write_still=True)
    print("RENDER OK", i)
if MODO == "previa":
    sys.exit(0)

# ------------------------------------------------------------------ capas para personalizar en el visor
# 1) "solo luz": suelo, paredes, techo y cortinas en blanco liso  2) máscara de superficies con colores planos
CATS = {"suelo": (1, 0, 0), "techo": (0, 1, 0), "pared_n": (0, 0, 1), "pared_e": (1, 1, 0), "pared_s": (1, 0, 1), "pared_o": (0, 1, 1), "cortina": (1, 0.5, 0)}


def categoria(ob):
    n = ob.name
    if n.startswith("pared_") and len(n) > 7 and n[7:].isdigit(): n = n[:7]   # pared_n2, pared_n3…: la misma orientación
    if n in CATS: return n
    if n.endswith("_cortina"): return "cortina"
    return None


def plano_mat(n, col, emis=False, rough=0.85, alpha=1.0):
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o_ = nt.nodes.new("ShaderNodeOutputMaterial")
    if emis:
        e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = col + (1,); nt.links.new(e.outputs[0], o_.inputs[0])
    else:
        b = nt.nodes.new("ShaderNodeBsdfPrincipled"); b.inputs["Base Color"].default_value = col + (1,); b.inputs["Roughness"].default_value = rough
        if alpha < 1: b.inputs["Alpha"].default_value = alpha
        nt.links.new(b.outputs[0], o_.inputs[0])
    return m


WC = E["render"].get("ancho_capas", 4096)
sc.render.resolution_x = WC; sc.render.resolution_y = WC // 2; sc.render.image_settings.file_format = "PNG"
camaras360 = [o for o in sc.objects if o.type == "CAMERA"]
blanco = {"suelo": plano_mat("luz_suelo", (0.8, 0.8, 0.8), rough=0.5), "cortina": plano_mat("luz_cortina", (0.8, 0.8, 0.8), rough=0.9, alpha=0.8)}
for ob in list(sc.objects):
    k = categoria(ob)
    if k and ob.type == "MESH":
        ob.data.materials.clear(); ob.data.materials.append(blanco.get(k, blanco.setdefault("pared", plano_mat("luz_pared", (0.8, 0.8, 0.8)))))
sc.cycles.samples = 40
for i, c in enumerate(camaras360):
    sc.camera = c; sc.render.filepath = os.path.join(T, "resultado", f"luz{i}.png"); bpy.ops.render.render(write_still=True)
# máscara: todo negro salvo las superficies personalizables
negro = plano_mat("id_resto", (0, 0, 0), emis=True); planos = {k: plano_mat("id_" + k, v, emis=True) for k, v in CATS.items()}
for ob in list(sc.objects):
    if ob.type != "MESH": continue
    k = categoria(ob); ob.data.materials.clear(); ob.data.materials.append(planos[k] if k else negro)
for ob in sc.objects:
    if ob.type == "LIGHT": ob.hide_render = True
for l_ in list(sc.world.node_tree.nodes["Background"].inputs[1].links): sc.world.node_tree.links.remove(l_)
sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0
sc.view_settings.view_transform = "Standard"; sc.view_settings.use_curve_mapping = False; sc.view_settings.exposure = 0; sc.cycles.use_denoising = False
sc.cycles.samples = 16; sc.cycles.filter_width = 1.5
sc.render.resolution_x = WC * 2; sc.render.resolution_y = WC
for i, c in enumerate(camaras360):
    sc.camera = c; sc.render.filepath = os.path.join(T, "resultado", f"id{i}.png"); bpy.ops.render.render(write_still=True)
print("CAPAS OK")
