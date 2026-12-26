# (24 dic) ALFOMBRAS. Antes todas eran una lámina de 12 mm con la foto pegada: una de pelo largo parecía un cartón. Ahora: de pelo largo (hebras de verdad, en mechones), de pelo corto, de yute o sisal trenzado,
# persa con sus flecos, piel de oveja, y redondas. Se ejecuta dentro de constructor_blender.py (usa mat, loft, link, srgb…).
import numpy as _np


def _mat_hebra(n, color, claro=1.0, varia=0.22, brillo=0.35):
    """material de una hebra: más oscura en la raíz, y cada una de un tono algo distinto"""
    if (n, None) in _M: return _M[(n, None)]
    m = mat(n, [min(250, v * claro) for v in color], rough=0.88, sheen=brillo); nt = m.node_tree; L = nt.links.new; b = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"); h = nt.nodes.new("ShaderNodeHairInfo")
    r = nt.nodes.new("ShaderNodeMapRange"); r.inputs["To Min"].default_value = 1 - varia; r.inputs["To Max"].default_value = 1 + varia; L(h.outputs["Random"], r.inputs["Value"])
    i = nt.nodes.new("ShaderNodeMapRange"); i.inputs["From Max"].default_value = 0.8; i.inputs["To Min"].default_value = 0.45; i.inputs["To Max"].default_value = 1.1; L(h.outputs["Intercept"], i.inputs["Value"])
    p = nt.nodes.new("ShaderNodeMath"); p.operation = "MULTIPLY"; L(r.outputs[0], p.inputs[0]); L(i.outputs[0], p.inputs[1]); x = nt.nodes.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = "MULTIPLY"; x.inputs[0].default_value = 1.0
    x.inputs[6].default_value = b.inputs["Base Color"].default_value; c = nt.nodes.new("ShaderNodeCombineColor"); [L(p.outputs[0], c.inputs[k]) for k in range(3)]; L(c.outputs[0], x.inputs[7]); L(x.outputs[2], b.inputs["Base Color"]); return m


def _color_en(ruta, u, v, color):
    """(25 dic) el color de cada hebra, del sitio de la foto donde nace, llevado al color de la alfombra (lineal) → (n, 3)"""
    im = bpy.data.images.load(ruta, check_existing=True); w, h = im.size; a = _np.empty(w * h * im.channels, _np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, -1)[..., :3]; li = _np.where(a > 0.04045, ((a + 0.055) / 1.055) ** 2.4, a / 12.92)      # (la fila 0 es la de abajo, como v)
    c = _np.array(srgb(color)[:3], float); me = _np.maximum(_np.median(li.reshape(-1, 3), 0), 1e-3); q = li[_np.clip((v * h).astype(int), 0, h - 1), _np.clip((u * w).astype(int), 0, w - 1)]; return _np.clip(q / me * c, 0.002, 0.92)


def _hebra_de_color(m, k):
    """la hebra lleva su propio color (atributo «tinte» de cada curva); lo demás, igual"""
    nt = m.node_tree; b = next(q for q in nt.nodes if q.type == "BSDF_PRINCIPLED"); x = b.inputs["Base Color"].links[0].from_node; a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_type = "GEOMETRY"; a.attribute_name = "tinte"; v = nt.nodes.new("ShaderNodeVectorMath"); v.operation = "SCALE"; v.inputs["Scale"].default_value = k; nt.links.new(a.outputs["Color"], v.inputs[0]); nt.links.new(v.outputs[0], x.inputs[6]); return m


def hebras(nm, raiz, punta_, grueso, m, curva=0.35, P=5):
    """muchas hebras de una vez. raiz, punta_: (n,3); curva: cuánto sube antes de caer"""
    n = len(raiz); t = _np.linspace(0, 1, P)[None, :, None]; q = raiz[:, None] * (1 - t) + punta_[:, None] * t; sube = _np.sin(t[..., 0] * math.pi) * curva * _np.linalg.norm(punta_ - raiz, axis=1)[:, None]; q[..., 2] += sube
    cu = bpy.data.hair_curves.new(nm); cu.add_curves([P] * n); cu.attributes["position"].data.foreach_set("vector", q.astype(_np.float32).ravel()); g_ = _np.broadcast_to(_np.asarray(grueso, _np.float32).reshape(-1, 1) if _np.ndim(grueso) else _np.float32(grueso), (n, P)) * _np.linspace(1.0, 0.55, P)[None]
    a = cu.attributes.get("radius") or cu.attributes.new("radius", "FLOAT", "POINT"); a.data.foreach_set("value", g_.astype(_np.float32).ravel()); cu.materials.append(m); return link(bpy.data.objects.new(nm, cu))


def _puntos(ex, ey, n, forma, rnd):
    """n puntos al azar dentro de la alfombra: recta, redonda o la de una piel de oveja"""
    x, y = rnd.uniform(-1, 1, 3 * n + 50), rnd.uniform(-1, 1, 3 * n + 50); d = _dentro_alf(x, y, forma); x, y = x[d][:n], y[d][:n]; return x * ex, y * ey


def _dentro_alf(x, y, forma):
    if forma == "redonda": return x * x + y * y <= 1
    if forma == "oveja": a = _np.arctan2(y, x); return _np.hypot(x, y) <= 0.80 + 0.10 * _np.cos(4 * a) + 0.05 * _np.cos(3 * a + 1.1) + 0.02 * _np.sin(9 * a)
    return _np.ones(len(x), bool)


def pelo(nm, ex, ey, z, alto, m, forma="recta", por_cm2=7.0, grueso=0.0008, mechon=0.028, tumbado=0.55, junta=0.55, semilla=3, tope=240000, tinte=None):
    """pelo largo: hebras en mechones que se juntan por la punta, tumbadas según un remolino suave"""
    rnd = _np.random.default_rng(semilla); area = 4 * ex * ey * (0.785 if forma == "redonda" else 0.62 if forma == "oveja" else 1); n = int(area * 1e4 * por_cm2); f = min(1.0, tope / max(1, n)); n = int(n * f); grueso *= f ** -0.5        # si son demasiadas, menos y más gordas
    x, y = _puntos(ex, ey, n, forma, rnd); n = len(x); i, j = _np.floor(x / mechon).astype(int), _np.floor(y / mechon).astype(int); az = lambda a, b, k: _np.modf(_np.abs(_np.sin(a * 127.1 + b * 311.7 + k * 74.7) * 43758.5453))[0]
    cx, cy = (i + az(i, j, 1)) * mechon, (j + az(i, j, 2)) * mechon; w = 1.9 * _np.sin(1.7 * cx + 0.8) + 1.6 * _np.cos(2.1 * cy + 1.9 * cx) + 2.6 * az(i, j, 3); h = alto * rnd.uniform(0.75, 1.1, n) * (0.85 + 0.3 * az(i, j, 4)); l = tumbado * h * (0.6 + 0.8 * az(i, j, 5))
    k = junta; px, py = x + (cx - x) * k + _np.cos(w) * l + rnd.normal(0, 0.0035, n), y + (cy - y) * k + _np.sin(w) * l + rnd.normal(0, 0.0035, n); ob = hebras(nm, _np.c_[x, y, _np.full(n, z)], _np.c_[px, py, z + h * 0.92], grueso, m, 0.18)
    if tinte is not None: q = _np.ones((n, 4), _np.float32); q[:, :3] = tinte(cx * 0.55 + x * 0.45, cy * 0.55 + y * 0.45); ob.data.attributes.new("tinte", "FLOAT_COLOR", "CURVE").data.foreach_set("color", q.ravel())      # (casi todo el mechón, del mismo color)
    return ob


def flecos(nm, ex, ey, z, color, por_x, largo=0.055, semilla=5):
    """los flecos de los dos extremos cortos, caídos sobre el suelo"""
    rnd = _np.random.default_rng(semilla); a = ey if por_x else ex; n = int(2 * a / 0.0035); R, T = [], []
    for s in (-1, 1):
        u = _np.linspace(-a, a, n); g_ = _np.round(u / 0.014) * 0.014; v = g_ + rnd.normal(0, 0.004, n); l = largo * rnd.uniform(0.8, 1.1, n); e = ex if por_x else ey
        r = _np.c_[_np.full(n, s * e), u, _np.full(n, z)] if por_x else _np.c_[u, _np.full(n, s * e), _np.full(n, z)]; p = _np.c_[s * (e + l), v, _np.full(n, 0.0015)] if por_x else _np.c_[v, s * (e + l), _np.full(n, 0.0015)]; R.append(r); T.append(p)
    return hebras(nm + "_flecos", _np.concatenate(R), _np.concatenate(T), 0.0011, _mat_hebra(nm + "_mfleco", color, 1.0, 0.1, 0.2), 0.05, 4)


def _base_alf(nm, ex, ey, e, m, forma):
    if forma == "recta": ob = loft(nm + "_alfombra", [(0.001, 0, 0, ex, ey, 60), (e * 0.7, 0, 0, ex, ey, 60), (e, 0, 0, ex - 0.004, ey - 0.004, 60)], m, seg=240)
    elif forma == "redonda": ob = loft(nm + "_alfombra", [(0.001, 0, 0, ex, ey), (e * 0.7, 0, 0, ex, ey), (e, 0, 0, ex - 0.004, ey - 0.004)], m, seg=128)
    else: ob = loft(nm + "_alfombra", [(0.001, 0, 0, ex * 0.72, ey * 0.72, 2.4), (e, 0, 0, ex * 0.70, ey * 0.70, 2.4)], m, seg=96)
    uvl = ob.data.uv_layers.new()
    for p in ob.data.polygons:
        for li in p.loop_indices: c = ob.data.vertices[ob.data.loops[li].vertex_index].co; uvl.data[li].uv = ((c.x + ex) / (2 * ex), (c.y + ey) / (2 * ey))
    return ob


def _yute(nm, ex, ey, color, forma):
    """trenza de yute o de sisal: cordones de unos 2 cm con su espiga, en redondo si la alfombra es redonda"""
    m = mat(nm + "_yute", color, rough=0.95, sheen=0.2); nt = m.node_tree; L = nt.links.new; b = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"); tc = nt.nodes.new("ShaderNodeTexCoord"); se = nt.nodes.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], se.inputs[0])
    def op(o, *a):
        q = nt.nodes.new("ShaderNodeMath"); q.operation = o
        for k, v in enumerate(a):
            if isinstance(v, (int, float)): q.inputs[k].default_value = v
            else: L(v, q.inputs[k])
        return q.outputs[0]
    x, y = se.outputs[0], se.outputs[1]; r = op("SQRT", op("ADD", op("MULTIPLY", x, x), op("MULTIPLY", y, y))) if forma == "redonda" else (y if ex >= ey else x); u = op("MULTIPLY", op("ARCTAN2", y, x), op("MAXIMUM", r, 0.02)) if forma == "redonda" else (x if ex >= ey else y); d = 0.021
    f = op("FRACT", op("DIVIDE", r, d)); lo = op("ABSOLUTE", op("SUBTRACT", f, 0.5)); es = op("SINE", op("MULTIPLY", op("ADD", u, op("MULTIPLY", lo, 0.018)), 2 * math.pi / 0.013)); al = op("ADD", op("MULTIPLY", op("SUBTRACT", 0.25, op("MULTIPLY", lo, lo)), 3.2), op("MULTIPLY", es, 0.16))      # el cordón, abombado, y su espiga
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 1.0; bp.inputs["Distance"].default_value = 0.004; L(al, bp.inputs["Height"]); L(bp.outputs[0], b.inputs["Normal"])
    no = nt.nodes.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 55; L(tc.outputs["Object"], no.inputs["Vector"]); r_ = nt.nodes.new("ShaderNodeMapRange"); r_.inputs["From Min"].default_value = 0.1; r_.inputs["From Max"].default_value = 1.0; r_.inputs["To Min"].default_value = 0.62; r_.inputs["To Max"].default_value = 1.22; L(op("ADD", op("MULTIPLY", al, 0.55), op("MULTIPLY", no.outputs[0], 0.45)), r_.inputs["Value"])
    c = nt.nodes.new("ShaderNodeCombineColor"); [L(r_.outputs[0], c.inputs[k]) for k in range(3)]; mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1.0; mx.inputs[6].default_value = b.inputs["Base Color"].default_value; L(c.outputs[0], mx.inputs[7]); L(mx.outputs[2], b.inputs["Base Color"]); return m


def alfombra_segun(o, ex, ey, z0, z1):
    """o["clase"]: peluda, lisa, dibujo, persa, yute u oveja; o["forma"]: recta, redonda u oveja"""
    nm = f"obj{o['id']}"; k = o.get("clase"); fo = "oveja" if k == "oveja" else o.get("forma", "recta"); f = o.get("texturas", {}).get("arriba"); c = o["color"]
    if k == "peluda" and f:                                                  # (25 dic) con dibujo: cada mechón, del color que tiene en la foto
        al = float(o.get("pelo", 0.035)); ru = os.path.join(TEX, f); k_ = 1.28 if max(c) < 170 else 1.08; m0 = mat(nm + "_alf", c, img=f, uv=True, rough=1.0, tint=(0.4, 0.4, 0.4)); mh = _hebra_de_color(_mat_hebra(nm + "_hebra", c, k_), k_)
        return [_base_alf(nm, ex - 0.006, ey - 0.006, 0.008, m0, fo), pelo(nm + "_pelo", ex - 0.008, ey - 0.008, 0.007, al, mh, fo, semilla=7 + o["id"], tinte=lambda x, y: _color_en(ru, (x + ex) / (2 * ex), (y + ey) / (2 * ey), c))]
    if k == "peluda": al = float(o.get("pelo", 0.035)); m0 = mat(nm + "_alf", [v * 0.55 for v in c], rough=1.0); return [_base_alf(nm, ex - 0.006, ey - 0.006, 0.008, m0, fo), pelo(nm + "_pelo", ex - 0.008, ey - 0.008, 0.007, al, _mat_hebra(nm + "_hebra", c, 1.28 if max(c) < 170 else 1.08), fo, semilla=7 + o["id"])]
    if k == "oveja": m0 = mat(nm + "_alf", [v * 0.8 for v in c], rough=1.0); return [_base_alf(nm, ex, ey, 0.006, m0, fo), pelo(nm + "_pelo", ex, ey, 0.004, 0.05, _mat_hebra(nm + "_hebra", c, 1.05, 0.10, 0.5), fo, por_cm2=26, grueso=0.0006, mechon=0.03, tumbado=1.1, junta=0.25, semilla=7 + o["id"])]
    if k == "yute": return [_base_alf(nm, ex, ey, 0.010, _yute(nm, ex, ey, c, fo), fo)]
    con = f and k in ("dibujo", "persa", None)
    m = mat(nm + "_alf", c, img=f, uv=True, rough=1.0, sheen=0.4, pbr="tela_cojin", pbr_tile=0.18, pbr_normal=0.7) if con else mat(nm + "_alf", c, rough=1.0, sheen=0.5, pbr="tela_cojin", pbr_tile=0.12, pbr_normal=1.3); R = [_base_alf(nm, ex, ey, 0.008 if k == "persa" else 0.012, m, fo)]
    if k == "persa" and fo == "recta" and o.get("flecos", True): R.append(flecos(nm, ex, ey, 0.005, [226, 214, 190], ex >= ey))
    if k == "lisa": n_ = min(110000, int(4 * ex * ey * 1e4 * 5)); rnd = _np.random.default_rng(11 + o["id"]); x, y = _puntos(ex - 0.004, ey - 0.004, n_, fo, rnd); d = rnd.normal(0, 0.003, (len(x), 2)); R.append(hebras(nm + "_pelo", _np.c_[x, y, _np.full(len(x), 0.010)], _np.c_[x + d[:, 0], y + d[:, 1], 0.012 + rnd.uniform(0.004, 0.007, len(x))], 0.0011, _mat_hebra(nm + "_hebra", c, 1.12, 0.12, 0.4), 0.0, 3))      # pelo corto: la pelusa que se ve al ras
    return R
