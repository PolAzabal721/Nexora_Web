# (24 dic) El dibujo se compara solo con las fotos y corrige sus colores: se dibuja en pequeño desde los mismos sitios que las fotos, se mira qué superficie cae en cada punto y, para cada
# material, cuánto se aparta su color del de la foto (quitando la exposición de cada foto y el tono de la bombilla). Se corrige el material y se repite. Lo carga constructor_blender.py con exec.
def _lineal(v): return np.where(v > 0.04045, ((v + 0.055) / 1.055) ** 2.4, v / 12.92)


def _pixeles(ruta):
    im = bpy.data.images.load(ruta, check_existing=False); w, h = im.size; v = np.empty(w * h * im.channels, np.float32); im.pixels.foreach_get(v); v = v.reshape(h, w, im.channels)[::-1, :, :3].copy(); bpy.data.images.remove(im); return v


def _sin_revelar(v):
    """(25 dic) lo que hay que dibujar para que, ya revelado (constructor_blender.revelar), salga el color de la foto: hasta 0,7 es lo mismo; por encima el revelado lo va cerrando"""
    return np.where(v > 0.7, 0.4 + 0.09 / (1 - np.minimum(v, 0.98)), v)


def _casillas(v, ny, nx):
    h, w = v.shape[:2]; k = ((np.arange(h) * ny // h)[:, None] * nx + (np.arange(w) * nx // w)[None]).ravel(); n = np.maximum(1, np.bincount(k, minlength=ny * nx)); return np.stack([np.bincount(k, v[..., q].ravel(), ny * nx) / n for q in range(3)], -1).reshape(ny, nx, 3)


def _principal(m): return next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m and m.use_nodes and m.node_tree else None


def _calibrable(m):
    b = _principal(m)
    if b is None: return False
    q = lambda k, d: b.inputs[k].default_value if k in b.inputs and not b.inputs[k].is_linked else d
    return q("Metallic", 0) < 0.5 and q("Transmission Weight", 0) < 0.35 and q("Alpha", 1) > 0.85 and q("Emission Strength", 0) == 0


def _media_sin_tono(c, q):
    """c: color medio de una textura; q: cuánto de su color se le quita antes de teñirla (constructor_blender.tinte_y_gris). (1 ene) No se contaba: en maderas y moquetas se creía otro color, con el azul a casi la mitad, y todos los topes de tono iban mal (48458452, 42446595…)"""
    c = np.asarray(c, float); return (1 - q) * c + q * float(c @ np.array([0.2126, 0.7152, 0.0722]))


def _color_base(m):
    """(color lineal medio, clave): los materiales con la misma clave son el mismo acabado y se corrigen juntos"""
    b = _principal(m); s = b.inputs["Base Color"]; ag = m.node_tree.nodes.get("AGUAS")
    if ag is not None: s = ag.inputs[6]                                       # lo que va debajo del dibujo suave de la pared
    if not s.is_linked: c = tuple(s.default_value)[:3]; return np.array(c), ("liso",) + tuple(round(v, 3) for v in c)
    im = next((n.image for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image and n.image.colorspace_settings.name != "Non-Color"), None)
    if im is None:                                                            # (24 dic) pintura lisa con su variación suave: el color está debajo del multiplicador. Antes todas las pinturas lisas de la casa salían con la misma clave y se corregían a la vez (o sea, ninguna)
        q = s
        while q.is_linked and q.links[0].from_node.type == "MIX": q = q.links[0].from_node.inputs[6]
        if not q.is_linked: c = tuple(q.default_value)[:3]; return np.array(c), ("liso",) + tuple(round(v, 3) for v in c)
    t = next((n for n in m.node_tree.nodes if n.type == "MIX" and n.blend_type == "MULTIPLY" and n.name not in ("CALIBRADO", "AGUAS")), None); k = tuple(round(v, 3) for v in t.inputs[7].default_value[:3]) if t else (1, 1, 1)
    g_ = next((n for n in m.node_tree.nodes if n.type == "MIX" and n.blend_type == "MIX" and n.inputs[7].is_linked and n.inputs[7].links[0].from_node.type == "RGBTOBW"), None)
    try: c = _media_sin_tono(media_lineal(bpy.path.abspath(im.filepath)), float(g_.inputs[0].default_value) if g_ else 0.0) * np.array(k) if im else np.array([0.5] * 3)
    except Exception: c = np.array([0.5] * 3)
    ru = bpy.path.abspath(im.filepath) if im else "?"
    return c, (os.path.join(os.path.dirname(ru), os.path.basename(ru).removeprefix("v_")),) + k   # la misma chapa con la veta de pie o tumbada es la misma madera


def _juntar_claves(gru, tol=0.07):
    """la tapa y las puertas de la misma chapa salen con un tinte casi igual (no idéntico): son el mismo acabado y se corrigen juntos, que si no la tapa acaba de otro marrón"""
    K, fin = [], {}
    for m, k in gru.items():
        q = next((q for q in K if q[0] == k[0] and len(q) == len(k) and all(isinstance(a, (int, float)) and abs(a - b) <= tol * max(a, b, 1e-3) for a, b in zip(q[1:], k[1:]))), None)
        if q is None: K.append(k); q = k
        fin[m] = q
    return fin


def _factor(m, s):
    """pone (o cambia) lo que multiplica al color del material"""
    nt = m.node_tree; b = _principal(m); n = nt.nodes.get("CALIBRADO")
    if n is None:
        n = nt.nodes.new("ShaderNodeMix"); n.name = "CALIBRADO"; n.data_type = "RGBA"; n.blend_type = "MULTIPLY"; n.inputs[0].default_value = 1.0; e = b.inputs["Base Color"]
        if e.is_linked: nt.links.new(e.links[0].from_socket, n.inputs[6])
        else: n.inputs[6].default_value = tuple(e.default_value)
        nt.links.new(n.outputs[2], e)
    n.inputs[7].default_value = (*[float(v) for v in s], 1.0)


def _mirada(c, nx, dg, mall):
    """qué superficie hay en cada casilla de la foto c: (material, distancia, de frente)"""
    ny = max(2, int(round(nx * c["h"] / c["w"]))); M = (Matrix([list(r) for r in c["R"]]) * c["escala"]).transposed() @ Matrix(((1, 0, 0), (0, -1, 0), (0, 0, -1))); M = M.normalized(); O = Vector(c["C"]); H = np.empty((ny, nx), object); D, N = np.zeros((ny, nx)), np.zeros((ny, nx))
    for j in range(ny):
        for i in range(nx):
            d = M @ Vector((((i + 0.5) / nx * c["w"] - c["cx"]) / c["fx"], -((j + 0.5) / ny * c["h"] - c["cy"]) / c["fy"], -1.0)); d.normalize(); ok, p, n, k, ob, _ = sc.ray_cast(dg, O + d * 0.02, d)
            if not ok: continue
            if ob.name not in mall: mall[ob.name] = (ob.evaluated_get(dg).data, [s.material.name if s.material else None for s in ob.material_slots])
            me, S = mall[ob.name]
            try: H[j, i] = S[me.polygons[k].material_index]
            except Exception: continue
            D[j, i] = (p - O).length; N[j, i] = abs(n.dot(d))
    return H, D, N, M


def _dibujar_desde(c, M, ancho, ruta):
    d = bpy.data.cameras.new("calibrar"); d.sensor_fit = "HORIZONTAL"; d.sensor_width = 36; d.lens = c["fx"] * 36 / c["w"]; d.shift_x = -(c["cx"] - c["w"] / 2) / c["w"]; d.shift_y = (c["cy"] - c["h"] / 2) / c["w"]; d.clip_start = 0.02; o = bpy.data.objects.new("calibrar", d); sc.collection.objects.link(o); o.matrix_world = Matrix.Translation(Vector(c["C"])) @ M.to_4x4()
    sc.camera = o; sc.render.resolution_x, sc.render.resolution_y = ancho, int(round(ancho * c["h"] / c["w"])); sc.render.filepath = ruta; bpy.ops.render.render(write_still=True); bpy.data.objects.remove(o); bpy.data.cameras.remove(d); v = _pixeles(ruta); os.remove(ruta); return v


MATIZ = tuple(float(v) for v in os.environ["CAL_MATIZ"].split(",")) if os.environ.get("CAL_MATIZ") else tuple(E["render"].get("matiz", (0.9, 0.5, 0.35, 0.7)))      # cuánto se corrige de naranja a azul y de verde a rosa, y los topes de lo neutro y de lo que tiene color


def _matiz(x, c, k=(0.35, 0.25, 0.10, 0.25)):
    """cuánto cambiar el tono: lo que va de naranja a azul es casi siempre la luz (bombilla o ventana), no la pintura; lo que va de verde a rosa, a medias. Lo que ya era neutro no se tiñe"""
    u, v = np.array([1, 0, -1]) / math.sqrt(2), np.array([1, -2, 1]) / math.sqrt(6); kn, kv, q0, q1 = k; d = kn * float(x @ u) * u + kv * float(x @ v) * v; t = np.log(np.maximum(c, 1e-3)); t = t - t.mean(); q = q0 if np.abs(t).max() < 0.12 else q1
    if t[2] - t[0] < 0.05: d = d - max(0.0, float((t + d)[2] - (t + d)[0])) * np.array([-0.5, 0, 0.5])   # nada gris o cálido acaba azulado
    if t[1] - t[0] < 0.05: d = d - max(0.0, float((t + d)[1] - (t + d)[0]) - max(0.7 * float(t[1] - t[0]), float(t[1] - t[0]))) * np.array([-0.5, 0.5, 0])      # (24 dic) ni verdoso: una pared crema acababa de color menta
    return np.clip(d, -q, q)


def _lo_suyo(d, ancho=0.14, lejos=0.55):
    """(25 dic) d: cuánto más clara u oscura es la foto que el dibujo en cada punto de un acabado. Con una manta oscura echada encima, casi todo lo que se ve de un sofá claro es la manta, y el sofá se dibujaba oscuro. Si los puntos
    dicen dos cosas distintas, vale el montón que menos cambia el color, que ya venía medido (aunque sea el pequeño, si es más de un cuarto) → qué puntos cuentan"""
    d = np.asarray(d, float); todos = np.ones(len(d), bool)
    if len(d) < 24: return todos
    g = np.linspace(-2.2, 2.2, 177); h = np.exp(-0.5 * ((g[:, None] - np.clip(d, -2.1, 2.1)[None]) / ancho) ** 2).sum(1); p = [i for i in range(1, len(g) - 1) if h[i] >= h[i - 1] and h[i] > h[i + 1] and h[i] > 0.12 * h.max()]; C = []
    for i in p:                                                               # dos picos con apenas un bache entre medias son uno
        if C:
            v = C[-1][2] + int(np.argmin(h[C[-1][2]:i + 1]))
            if h[v] > 0.72 * min(h[C[-1][2]], h[i]): C[-1][2] = i if h[i] > h[C[-1][2]] else C[-1][2]; continue
            C[-1][1] = g[v]; C.append([g[v], 9.0, i])
        else: C.append([-9.0, 9.0, i])
    if len(C) < 2: return todos
    M = [(d >= a) & (d < b) for a, b, _ in C]; k = max((j for j in range(len(C)) if M[j].mean() > 0.25), key=lambda j: M[j].sum() * math.exp(-(g[C[j][2]] / lejos) ** 2), default=None)
    return todos if k is None or M[k].mean() < 0.62 and max(M[j].mean() for j in range(len(M)) if j != k) > 0.36 else M[k]      # (26 dic) mitad y mitad no es algo echado encima, es el sol o la sombra: vale lo de en medio de todo


SUYO_TONO = os.environ.get("CAL_SUYO_TONO", "1" if E["render"].get("suyo_tono", True) else "0") == "1"      # (31 dic) lo de encima, también por el tono


SIN_BLANQUEAR = os.environ.get("CAL_SIN_BLANQUEAR", "1" if E["render"].get("sin_blanquear", False) else "0") == "1"      # (1 ene) un mueble que ya sale en el dibujo tan claro como en la foto no se aclara más: en un cuarto en sombra, el sofá gris de la ventana salía blanco (47334963)
CLARO_LIBRE = os.environ.get("CAL_CLARO_LIBRE", "1" if E["render"].get("claro_libre", False) else "0") == "1"      # (1 ene) lo claro no pasa por «era gris y la bombilla lo ponía marrón»: esa regla quita toda la luz y el ajuste, un 15 %; un sofá topo salía gris frío (44358222)
RED_COLOR = os.environ.get("CAL_RED", "1" if E["render"].get("red_color", False) else "0") == "1"
if RED_COLOR: sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "color_ia"))
NO_APAGA = os.environ.get("CAL_NO_APAGA", "1" if E["render"].get("no_apaga", True) else "0") == "1"      # (31 dic) a un color vivo no se le quita viveza


def _sin_apagar(c, b, deja=0.15, gira=0.08):
    """(31 dic) c: lo que se le va a cambiar el tono a un acabado; b: su color. Un color vivo (pared naranja, sofá rojo) se midió en su sitio; si los puntos lo quieren gris, es que ahí la foto enseña otra cosa: la butaca roja salía granate y la pared naranja, marrón.
    Puede avivarse, pero no apagarse ni girar de tono más de un poco. En lo que tiene poco color no cambia nada"""
    t = np.log(np.maximum(np.asarray(b, float), 0.004)); t = t - t.mean(); n2 = float(t @ t); viva = float(np.clip((np.ptp(t) - 0.45) / 0.6, 0, 1))
    if viva <= 0: return c
    p = float(c @ t) / n2; o = c - p * t; g = float(np.abs(o).max())
    if g > gira: c = p * t + o * (1 - viva * (1 - gira / g))                  # (31 dic) girar, poco: la pared naranja se iba a roja y el cojín salmón, a rosa chicle (44358222)
    m = -deja / math.sqrt(n2); return c if p >= m else c + (m - p) * viva * t


def _pared_de_la_otra(pide, b, otras):
    """(1 ene) pide: cuánto más clara se ve en las fotos (log); b: el color que lleva; otras: [(puntos, color)] de las demás pinturas. Una pared que se daba por marrón oscura y que en las fotos es más del doble de clara no es de una pintura oscura: se midió en sombra.
    Aclarada a base de multiplicar salía marrón (47430402) → el color de la pintura clara que más se ve, o None"""
    b = np.asarray(b, float)
    if pide < 0.85 or b.mean() > 0.22 or b[0] < 1.5 * b[2]: return None      # solo la tostada: en sombra y con bombilla, una blanca sale marrón; una azul oscura o gris lo es de verdad (47334963, que la regla volvió clara)
    O = [(n, np.asarray(c, float)) for n, c in otras if n >= 60 and np.mean(c) > 2.5 * b.mean() and min(c) > 0.55 * max(c)]
    return max(O, key=lambda q: q[0])[1] if O else None


def _tono_total(s, b, l_=None, pintura=False):
    """(31 dic) s: por cuánto se multiplica ya un acabado, contando todas las vueltas; b: su color. El tope era por vuelta y en tres se juntaban: un suelo de roble acababa rosa (47204322), una mesa de pino, rosa chicle (47430402), y un rodapié blanco, amarillo.
    Lo que se cambia el tono EN TOTAL: un color vivo, ni se apaga ni gira más de un poco; uno casi neutro, casi nada → s, con la misma claridad"""
    s = np.asarray(s, float); D = np.log(np.maximum(s, 1e-4)); m = D.mean(); D = D - m; t = np.log(np.maximum(np.asarray(b, float), 0.004)); t = t - t.mean(); n = math.sqrt(float(t @ t)) + 1e-9; u = t / n
    # (1 ene) lo que piden las fotos, entero o una parte, siempre en la misma dirección: recortando cada componente por su lado salía una mezcla que nadie había pedido (una pared crema que pedía menos azul acababa con más: rosa, 45662816)
    viva = float(np.clip((np.ptp(t) - 0.20) / 0.40, 0, 1)); p = float(D @ u); o = D - p * u; fia = pintura and np.ptp(t) < 1.3; x = float(np.abs(D).max()); T_ = [(-p, (0.60 if fia else 0.18) * n), (float(np.abs(o).max()), 0.30 if fia else 0.10), (x, 0.50)]
    T0 = [(x, 0.09)]
    if t[0] >= t[1] >= t[2]: R_ = [(-float(D[1] - (D[0] + D[2]) / 2), 0.03), (float(D[1] - D[0]), 0.06 if np.ptp(t) > 3.0 else 0.18)]; T_ += R_; T0 += R_      # lo tostado, ni a rosa ni a verde
    q, q0 = (min([1.0] + [b_ / a_ for a_, b_ in Z if a_ > b_]) for Z in (T_, T0)); N = D * (viva * q + (1 - viva) * q0)
    z = np.exp(m + N); l = np.array([0.2126, 0.7152, 0.0722]) * np.maximum(np.asarray(b, float), 1e-4); k = float((s @ l) / (z @ l))
    if l_ is not None and viva > 0: k = math.exp((1 - viva) * math.log(max(k, 1e-4)) + viva * math.log(max(k, math.exp(l_) / float((z @ l) / l.sum()), 1e-4)))      # (31 dic) l_: la claridad que se le quería dar. Quitarle rojo a un sofá rojo es también quitarle luz: uno de tres iguales salía granate (42445670)
    return z * k


def _lo_suyo_tono(C, ancho=0.07, lejos=0.35):
    """(31 dic) C: cuánto se aparta de color la foto del dibujo en cada punto de un acabado (sin la claridad). Una toalla blanca echada en una silla de madera no se distingue por lo clara, pero sí por el color: con la media, la silla salía gris.
    Se mira en la dirección en la que más se separan los puntos y vale la misma regla que con la claridad → (qué puntos cuentan, cuánto bailan los que cuentan)"""
    C = np.asarray(C, float); q = np.ones(len(C), bool)
    if len(C) >= 24:
        m = np.median(C, 0); X = np.clip(C - m, -0.8, 0.8); _, _, V = np.linalg.svd(X - X.mean(0), full_matrices=False); q = _lo_suyo(C @ V[0], ancho, lejos)
    return q, float(np.median(np.abs(C[q] - np.median(C[q], 0)).max(1)))


def _sin_reflejo(r, d, p=35):
    """(26 dic) de un suelo duro, lo que se ve es su color más lo que refleja (la ventana, la pared clara), y eso solo suma: vale lo del tercio más oscuro de los puntos, no lo de en medio"""
    t = np.percentile(d, p); q = np.abs(d - t) <= np.percentile(np.abs(d - t), 40); return np.median(r[q], 0)


def _sin_bombilla(b, luz):
    """(24 dic) b: el color de un acabado (lineal); luz: el tono entero de la luz de las fotos. Un negro o un gris con luz de bombilla sale marrón (sillas negras (31, 24, 18), una cocina antracita (92, 81, 68)). Si quitándole
    esa luz, entera o en parte (algunos colores ya llegan medio corregidos), se queda sin color, es que no lo tenía → por cuánto multiplicarlo; None si tiene color de verdad (la madera, un granate, un beis)"""
    if luz[0] / luz[2] < 1.15: return None
    lum = np.array([0.2126, 0.7152, 0.0722]); b = np.maximum(np.asarray(b, float), 1e-4); W = b / luz ** np.linspace(0, 1.05, 22)[:, None]; W = W * (b @ lum) / (W @ lum)[:, None]; v = 255 * np.where(W > 0.0031308, 1.055 * np.clip(W, 0, 1) ** (1 / 2.4) - 0.055, 12.92 * W); d, m = v.max(1) - v.min(1), v.max(1); c = d / np.maximum(m, 1); i = int(np.argmin(c))
    q = float(np.clip((d[i] - 9) / 8, 0, 1)) if m[i] < 75 else float(np.clip((c[i] - 0.065) / 0.06, 0, 1))      # 0: era gris o negro; 1: tiene su color
    if c[0] > 0.10: q = max(q, float(np.clip((c[i] / c[0] - 0.35) / 0.20, 0, 1)))      # (26 dic) si al quitar la luz aún le queda la mitad del tono, el tono es suyo: un sofá ciruela (rojo, con el verde y el azul iguales) no lo hace ninguna bombilla, que tira a naranja
    return None if q >= 1 or i == 0 else ((b @ lum) * (0.8 * (1 - q)) + b * (1 - 0.8 * (1 - q))) / b          # se le deja una quinta parte del calor: del todo gris se ve frío


def _es_claro(b):
    """b: un color lineal. ¿Es claro (110 o más de 255)? Negros, antracitas y marrones oscuros, no"""
    return float(np.max(b)) ** (1 / 2.2) * 255 >= 110


def _puede_ser_gris(m, k):
    """la madera clara con luz de bombilla cae en la misma raya que un gris: a lo que lleva veta no se le toca el color"""
    t = (m + " " + " ".join(str(q) for q in k if isinstance(q, str))).lower()
    if "asiento_" in t and ".png" in t or "tras_cristal" in t: return False      # (25 dic) una tela a rayas rosa y crema, o lo que se ve por el cristal de una vitrina: tienen su color, no es la bombilla
    if m.startswith("obj") and m[3:].split("_")[0] in {str(o["id"]) for o in E["objetos"] if o.get("crema")}: return False      # (30 dic) cocina.de_color_crema: el tono es suyo
    if m.startswith(("cosa", "marco_", "chimenea")): return not any(q in t for q in ("mad", "roble", "nogal", "haya", "pino", "chapa", "veta", "wood", "mimbre", "yute", "hoja", "tronco", "tierra", "fruta", "cara", "libro", "barro", "cesta"))      # (24 dic) el marco negro, la maceta gris y la losa de pizarra salían verdosos
    return m.startswith(("obj", "encimera", "frente_liso")) and not any(q in t for q in ("mad", "roble", "nogal", "haya", "pino", "chapa", "veta", "wood", "mimbre", "yute"))


SUELO_MIN = -0.25                                                             # el color del suelo ya se midió en trozos despejados: por ropa o trastos sin dibujar no se oscurece más que esto
PARED_MIN = -0.14                                                             # lo mismo con la pintura de las paredes: el azulejo, un panel o un mueble sin dibujar delante la volvían parda
MUEBLE_MIN, MUEBLE_MAX = -0.70, 0.60                                          # un mueble, con su color ya medido, tampoco se va lejos
BRILLO = 0.02                                                                 # lo que refleja cualquier superficie aunque sea negra: en la piel oscura es media claridad, y bajar solo el color no bastaba
BLANCOS = ("carpinteria", "rodapie", "loza", "perfil_blanco", "plastico_blanco", "blanco_campana")
BLANCO_MIN = -0.12                                                            # (26 dic) la carpintería blanca, el rodapié y el radiador son blancos: que en la foto estén a contraluz o a la sombra del zócalo no los hace grises (salían a la mitad en casi todas las casas)
BLANCO = ("carpinteria", "rodapie", "m_techo")                                # lo que en una casa casi siempre es blanco: dice de qué color es la luz de las fotos


def _es_vista(m):
    """la foto de lo que se ve por una ventana, o por un paso → "ventana", "paso" o None"""
    return None if not m else "ventana" if m.endswith("_vista") else "paso" if m.startswith("paso_") and m.endswith(("_fondo", "_suelo", "_izq", "_der", "_techo")) else None


def _luz_de_la_vista(V, ex, contraste=0.8):
    """V: [(material, foto, luz dibujada, luz de la foto)] en logaritmos; ex: la exposición de cada foto → {material: por cuánto hay que multiplicar lo que se ve}. (26 dic) por la ventana se veía la calle como otra foto pegada, con la misma luz que la habitación: naranja y oscura. De día, la calle tiene muchísima más luz que dentro, y en las fotos sale casi blanca"""
    G = {}
    for m, i, r, p in V: G.setdefault((m if _es_vista(m) == "ventana" else m.rsplit("_", 1)[0]), {}).setdefault(i, []).append((min(p, 0.34) - ex[i]) / contraste - r)      # (28 dic) lo quemado del todo cuenta como «casi blanco» (1,4): contándolo como 4,9, la calle desaparecía
    out = {}
    for m, D in G.items():
        d = [float(np.median(x)) for x in D.values() if len(x) >= 3]
        if not d or sum(len(x) for x in D.values()) < 8: continue
        v = _es_vista(m) == "ventana"; out[m] = float(np.exp(np.clip(np.median(d), *((-0.25, 1.95) if v else (-0.7, 0.8)))))
    return out


def _poner_vista(L):
    for m in bpy.data.materials:
        k = m.name if m.name in L else m.name.rsplit("_", 1)[0]
        if k not in L or not _es_vista(m.name) or not m.node_tree: continue
        n = m.node_tree.nodes.get("VISTA"); e = next((n_ for n_ in m.node_tree.nodes if n_.type == "EMISSION"), None)
        if n is not None: n.inputs["Scale"].default_value = L[k]
        elif e is not None and _es_vista(m.name) == "paso": e.inputs["Strength"].default_value = e.inputs["Strength"].default_value * L[k]


def calibrar_con_fotos(nfotos=10, vueltas=2, ancho=176, muestras=32, contraste=0.8, prueba=0):
    import time, hashlib
    fi = hashlib.md5(open(os.path.join(T, "escena.json"), "rb").read()).hexdigest(); gu = os.path.join(T, "calibrado.json")
    if os.path.exists(gu) and not prueba:                                     # la misma escena ya se comparó: se ponen los mismos colores
        try: d = json.load(open(gu))
        except Exception: d = {}
        if d.get("escena") == fi:
            for m, s in d["factores"].items():
                if m in bpy.data.materials and _calibrable(bpy.data.materials[m]): _factor(bpy.data.materials[m], s)
            _poner_vista(d.get("vistas") or {})
            print(f"colores ya comparados con las fotos: {len(d['factores'])} materiales"); return d
    ca = os.path.join(T, "camaras.json"); fo = os.path.join(T, "fotos_luz"); fo = fo if os.path.isdir(fo) else os.path.join(T, "fotos")      # (25 dic) contra las fotos ya sin el naranja de las bombillas, si hizo falta quitarlo
    if not (os.path.exists(ca) and os.path.isdir(fo)): print("sin fotos: no se calibran los colores"); return None
    t0 = time.time(); C = json.load(open(ca, encoding="utf8")); dg = bpy.context.evaluated_depsgraph_get(); mall = {}; NX = 44; cand = [c for c in C[::max(1, len(C) // 90)] if os.path.exists(os.path.join(fo, c["nombre"]))]; vis = []
    for c in cand:                                                            # las fotos que enseñan más superficies distintas
        H, D, _, _ = _mirada(c, 14, dg, mall); q = {}
        for h, d in zip(H.ravel(), D.ravel()):
            if h and d > 0.35: q[h] = q.get(h, 0) + 1
        vis.append(q if D[D > 0].size > 0.6 * D.size and np.median(D[D > 0]) > 0.6 else {})
    acu, sel = {}, []
    while len(sel) < min(nfotos + prueba, len(cand)):
        g = [-1 if k in sel or not vis[k] else sum(math.log1p((acu.get(m, 0) + n) / 6) - math.log1p(acu.get(m, 0) / 6) for m, n in vis[k].items()) for k in range(len(cand))]; k = int(np.argmax(g))
        if g[k] <= 0: break
        sel.append(k)
        for m, n in vis[k].items(): acu[m] = acu.get(m, 0) + n
    if len(sel) < 3: print("pocas fotos buenas: no se calibran los colores"); return None
    guarda = (sc.camera, sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage, sc.cycles.samples, sc.cycles.use_denoising, sc.render.filepath, sc.render.image_settings.file_format, sc.render.engine, sc.cycles.max_bounces)
    sc.render.engine = "CYCLES"; sc.render.resolution_percentage = 100; sc.cycles.samples = muestras; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5; sc.render.image_settings.file_format = "OPEN_EXR"
    try: sc.render.image_settings.color_mode = "RGB"
    except Exception: pass
    F = []; VI = []; MOV = tuple(f"obj{o['id']}_" for o in E["objetos"] if o.get("movido"))      # (25 dic) las sillas se ordenan alrededor de su mesa: donde está dibujada una, en la foto se ve el suelo o el mantel, y con eso el asiento salía gris y la caoba, granate
    if prueba: print("  fotos de prueba:", [cand[k]["nombre"] for k in sel[-prueba:]])
    for k in sel:                                                             # una vez: qué hay en cada casilla y de qué color sale en la foto
        c = cand[k]; H, D, N, M = _mirada(c, NX, dg, mall); ny = H.shape[0]; fo_ = _lineal(_pixeles(os.path.join(fo, c["nombre"]))); P = _casillas(fo_, ny, NX); ok = np.zeros((ny, NX), bool)
        for j in range(1, ny - 1):
            for i in range(1, NX - 1): h = H[j, i]; ok[j, i] = bool(h) and not (MOV and h.startswith(MOV)) and N[j, i] > 0.15 and all(q == h for q in (H[j, i + 1], H[j + 1, i], H[j, i - 1], H[j - 1, i])) and 0.0015 < P[j, i].min() and P[j, i].max() < 0.93
        F.append((c, M, H, np.maximum(_casillas(_sin_revelar(fo_), ny, NX), 3e-4), ok))
        VI.append([(j, i) for j in range(1, ny - 1) for i in range(1, NX - 1) if _es_vista(H[j, i]) and all(q == H[j, i] for q in (H[j, i + 1], H[j + 1, i], H[j, i - 1], H[j - 1, i]))])
    base, gru = {}, {}
    for m in bpy.data.materials:
        if m.users and _calibrable(m): c, k = _color_base(m); base[m.name] = c; gru[m.name] = k
    gru = _juntar_claves(gru)
    for m in list(gru):                                                       # (26 dic) el ribete de un sofá es de su misma tela: visto en cuatro puntos sueltos se corregía aparte y quedaba una raya clara por todo el sofá
        q = next((m[:-5] + s_ for s_ in ("", "_tela", "_piel") if m.endswith("_vivo") and m[:-5] + s_ in gru), None)
        if q: gru[m] = gru[q]
    BL_ = {o["id"]: o["tipo"] for o in E["objetos"] if o.get("sin_tono")}      # (25 dic) lo que se ha visto que es blanco (la ropa de la cama, una mesa) no vuelve a coger el amarillo de la lámpara
    def _es_blanco(m):
        q = m[3:].split("_")[0] if m.startswith("obj") else ""; tp = BL_.get(int(q)) if q.isdigit() else None
        return m == "radiador" or tp == "cama" and any(k in m for k in ("_colcha", "_sabana", "_almohada")) or tp is not None and tp != "cama"
    lum = np.array([0.2126, 0.7152, 0.0722]); S = {}; YA = {}; NEUTRO = set(); OTRA = set(); PINTURA = {}; EE = []; tinte = np.ones(3); vistas = {}
    for v in range(vueltas + (1 if prueba or os.environ.get("CAL_PUNTOS") else 0)):
        M_, R_, P_, I_ = [], [], [], []; VV = []
        for i, (c, M, H, P, ok) in enumerate(F):
            R = _casillas(_dibujar_desde(c, M, ancho, os.path.join(T, f"calibrar{i}.exr")), *H.shape); q = ok & (R.min(-1) > 1e-4); M_ += list(H[q]); R_.append(R[q]); P_.append(P[q]); I_ += [i] * int(q.sum())
            VV += [(H[j, k], i, math.log(max(1e-4, float(R[j, k] @ lum))), math.log(max(3e-4, float(P[j, k] @ lum)))) for j, k in VI[i]]
        M_, R_, P_, I_ = np.array(M_), np.concatenate(R_), np.concatenate(P_), np.array(I_); usa = np.array([m in base for m in M_]); lr, lp = np.log(R_), np.log(P_)
        if v == 0:                                                            # el tono de la luz de las fotos: lo que tienen de color las cosas blancas (a medias: si se quita entero, la madera sale gris y no se parece a la foto)
            bl = np.array([any(m.startswith(b) for b in BLANCO) for m in M_])
            if bl.sum() > 40: x = P_[bl] / (P_[bl] @ lum)[:, None]; tinte = np.clip(np.median(x, 0), 0.6, 1.6) ** float(os.environ.get("CAL_QUITA", E.get("quita_tono", 0.15)))
            if bl.sum() > 40:                                                 # lo que es gris o negro de verdad y salía marrón
                G_ = {}; lz_ = np.clip(np.median(x, 0), 0.6, 1.45); lz_ = lz_ / float(lz_ @ lum)
                for m, k in gru.items(): G_.setdefault(k, []).append(m)
                for k, L in G_.items():
                    b_ = np.mean([base[m] for m in L], 0); s_ = _sin_bombilla(b_, lz_) if all(_puede_ser_gris(m, k) for m in L) else None
                    if s_ is None or CLARO_LIBRE and _es_claro(b_): continue
                    S[k] = s_; NEUTRO.add(k); [_factor(bpy.data.materials[m], s_) for m in L]
                if NEUTRO: print(f"  {len(NEUTRO)} acabados grises o negros que la bombilla ponía marrones")
            if RED_COLOR:                                                     # (1 ene) el tono de cada cosa lo dice la red (color_ia), con este vídeo y nada más; la claridad se ajusta como siempre
                try:
                    import red as red_; G_ = {}; df_ = {f"obj{o['id']}_tela" for o in E["objetos"] if (o.get("tela") or {}).get("img")}; [G_.setdefault(k, []).append(m) for m, k in gru.items() if m in base]
                    Q_ = red_.factores(P_[usa], M_[usa], I_[usa], G_, base, no=lambda m: _es_blanco(m) or m in df_ or m.startswith(BLANCOS) or any(q in m for q in ("vista", "vidrio", "cristal", "espejo", "pantalla")))
                    for k, s_ in Q_.items():
                        s_ = s_ * min(1.0, 0.86 / max(1e-3, float((np.mean([base[m] for m in G_[k]], 0) * s_).max()))); S[k] = s_; NEUTRO.add(k); [_factor(bpy.data.materials[m], s_) for m in G_[k]]
                    print(f"  la red da el tono de {len(Q_)} acabados")
                except Exception as e_: print(f"  la red del color: {type(e_).__name__} {e_}")
            print(f"calibrar: {len(sel)} fotos, {len(M_)} puntos, tono de la luz {np.round(tinte, 2).tolist()} ({int(bl.sum())} puntos blancos), {time.time() - t0:.0f} s")
        lp = lp - np.log(tinte); ex = np.zeros(len(F)); a = lp @ lum - contraste * (lr @ lum)
        for i in range(len(F)):
            q = (I_ == i) & usa; ex[i] = np.median(a[q]) if q.sum() > 15 else np.median(a[usa])
        if E["render"].get("vista_con_su_luz", True) and (v < vueltas or prueba): vistas = _luz_de_la_vista(VV, ex, contraste)      # (la de la última vuelta, con los colores ya corregidos)
        r = lp - ex[I_][:, None] - contraste * lr - (1 - contraste) * (lr - (lr @ lum)[:, None]); nf = np.arange(len(F)) < (len(F) - prueba); ap = usa & nf[I_]; med = lambda q: (float(np.median(np.abs(r[q] @ lum))), float(np.median(np.abs(r[q] - (r[q] @ lum)[:, None]).mean(1))))
        EE.append((med(ap), med(usa & ~nf[I_]) if prueba and (usa & ~nf[I_]).any() else None)); print(f"  vuelta {v}: se aparta de las fotos {EE[-1][0][0]:.2f} en claridad y {EE[-1][0][1]:.2f} en color" + (f"; en {prueba} fotos no usadas {EE[-1][1][0]:.2f} y {EE[-1][1][1]:.2f}" if EE[-1][1] else "") + f" ({time.time() - t0:.0f} s)")
        if prueba:
            for k in sorted(set(gru.values()), key=lambda k: -np.isin(M_, [m for m in gru if gru[m] == k]).sum())[:40]:
                L_ = [m for m in gru if gru[m] == k]; q = usa & np.isin(M_, L_)
                if q.sum() > 25: print(f"    {L_[0]:28s} {int(q.sum()):5d} puntos: {np.median(r[q] @ lum):+.2f} (±{np.median(np.abs(r[q] @ lum - np.median(r[q] @ lum))):.2f}); ya × {float(np.mean(S.get(k, np.ones(3)))):.2f}")
        if os.environ.get("CAL_PUNTOS"):                                  # (31 dic) para estudiar el color fuera de aquí (banco/color): cada punto, con lo dibujado, lo de la foto y su material
            u_, k_ = np.unique(M_, return_inverse=True); np.savez_compressed(os.environ["CAL_PUNTOS"] + f"_{v}.npz", materiales=u_, m=k_, foto=I_, dibujo=R_.astype(np.float32), real=P_.astype(np.float32), usa=usa, tinte=tinte, base=np.array([base.get(m, np.full(3, np.nan)) for m in u_]), factor=np.array([S.get(gru.get(m), np.ones(3)) for m in u_]), grupo=np.array([str(gru.get(m)) for m in u_]))
        if v == vueltas: break
        G = {}
        for m, k in gru.items(): G.setdefault(k, []).append(m)
        DE_FOTO = {f"obj{o['id']}_tela" for o in E["objetos"] if (o.get("tela") or {}).get("img")}
        for k, L in G.items():
            q = ap & np.isin(M_, L)
            if q.sum() < 12: continue
            d_ = r[q] @ lum
            if E["render"].get("sin_lo_de_encima", True):                     # lo que tiene echado encima no es su color
                su_ = _lo_suyo(d_)
                if not su_.all():
                    print(f"  {L[0]}: {100 * (1 - su_.mean()):.0f} % de sus puntos son de otra cosa ({np.median(d_[~su_]):+.2f}); los suyos, {np.median(d_[su_]):+.2f}"); q = np.flatnonzero(q)[su_]; q = np.isin(np.arange(len(M_)), q); d_ = d_[su_]
            SU_ = any(m.startswith("m_suelo") for m in L) and E["suelo"].get("tipo") not in ("moqueta", None) and E["render"].get("suelo_sin_reflejo", True)
            ma_ = float(np.median(np.abs(d_ - np.median(d_)))); x = (np.median(r[q], 0) if not SU_ else _sin_reflejo(r[q], d_)) * q.sum() / (q.sum() + 25.0) * min(1.0, (0.32 / max(0.32, ma_)) ** 1.5)      # si cada punto dice una cosa, hay algo delante que no está dibujado: se corrige menos
            if SUYO_TONO:                                                 # el tono, solo de los puntos que son suyos; y si aun así cada uno dice un color, se corrige menos
                C_ = r[q] - d_[:, None]; qt_, bt_ = _lo_suyo_tono(C_); t_ = np.median(C_[qt_], 0) * qt_.sum() / (qt_.sum() + 12.0) * min(1.0, (0.16 / max(0.16, bt_)) ** 1.5); x = x - (x - float(x @ lum)) + t_ - float(t_ @ lum)
                if not qt_.all(): print(f"  {L[0]}: por el tono, {100 * (1 - qt_.mean()):.0f} % de sus puntos son de otra cosa")
            PINTURA[k] = all(m.startswith("m_pared") for m in L) and int(q.sum()) >= 300      # (1 ene) de una pared con muchos puntos se fía uno más que de un mueble: una crema medida asalmonada no podía volver a crema (45662816)
            if v == 0 and E["render"].get("pared_de_la_otra", True) and q.sum() >= 60 and all(m.startswith("m_pared") for m in L) and not any(w.get("oscura_de_verdad") and "m_" + w["nombre"] in L for w in E.get("paredes") or []):
                b_ = np.mean([base[m] for m in L], 0); o_ = _pared_de_la_otra(float(np.median(d_)), b_, [(int((ap & np.isin(M_, L2)).sum()), np.mean([base[m] for m in L2], 0)) for k2, L2 in G.items() if k2 != k and all(m.startswith("m_pared") for m in L2)])
                if o_ is not None:
                    S[k] = o_ / np.maximum(b_, 1e-4); NEUTRO.add(k); OTRA.add(k); [_factor(bpy.data.materials[m], S[k]) for m in L]; print(f"  {L[0]}: en las fotos es {math.exp(float(np.median(d_))):.1f} veces más clara que su color: es de la pintura clara, medida en sombra"); continue
            l_ = float(x @ lum); mi_ = SUELO_MIN if any(m.startswith("m_suelo") for m in L) else PARED_MIN if any(m.startswith("m_pared") for m in L) else None; ya_ = YA.get(k, 0.0); l_ = l_ if mi_ is None else max(l_, mi_ - ya_); l_ = float(np.clip(l_, -0.5 - ya_, 0.05 - ya_)) if any("_piel" in m for m in L) or any(m.startswith("encimera") for m in L) and float(np.mean([base[m] for m in L])) < 0.16 else float(np.clip(l_ if not SIN_BLANQUEAR else min(l_, max(0.0, float(np.median((lp - lr)[q] @ lum)) + 0.10)), MUEBLE_MIN - ya_, MUEBLE_MAX - ya_)) if any(m.startswith("obj") for m in L) else l_      # la piel y la encimera oscura ya se midieron sin brillos (en la foto reflejan la ventana: aclararlas las dejaba grises); los muebles, con su color medido, tampoco se van lejos
            if E["render"].get("blanco_es_blanco", True) and any(m.startswith(BLANCOS) or m.endswith(("_esmalte", "_loza")) for m in L) and float(np.mean([base[m] for m in L])) > 0.45: l_ = max(l_, BLANCO_MIN - ya_)
            YA[k] = ya_ + l_                                                  # lo que ya se le ha corregido en total: es a lo que se le pone el tope
            x = x - float(x @ lum) + l_; cr = _matiz(x - l_, np.mean([base[m] for m in L], 0) * S.get(k, np.ones(3)), MATIZ) * (0.0 if k in NEUTRO else 1.0)
            if E["render"].get("tela_de_foto_fija", True) and any(m in DE_FOTO for m in L): cr = cr * 0.25; l_ = float(np.clip(l_, -0.45 - ya_, 0.45 - ya_)); YA[k] = ya_ + l_      # (29 dic) una tela sacada de las fotos ya trae su color: a una butaca de cuadros celestes, con un cojín encima que no está dibujado, la ponía naranja
            if any(m.endswith("_ladrillo") for m in L): cr = cr * 0.15; l_ = float(np.clip(l_, -0.3 - ya_, 0.3 - ya_)); YA[k] = ya_ + l_      # (29 dic) su color ya es el de las fotos; con los cacharros de delante salía rosa pálido
            if any(m.startswith("chimenea") and "_viga" in m or m.endswith("_jamba") for m in L): cr = cr * 0.25; l_ = float(np.clip(l_, -0.45 - ya_, 0.45 - ya_)); YA[k] = ya_ + l_      # (30 dic) la viga y la piedra de la chimenea ya traen su color: con cuatro puntos a oscuras, la viga marrón salía granate
            if any(_es_blanco(m) for m in L): cr = cr * 0.12; l_ = float(np.clip(l_, -0.22 - ya_, 0.35 - ya_)); YA[k] = ya_ + l_
            s0 = S.get(k, np.ones(3)); b = np.mean([base[m] for m in L], 0); f_ = np.exp(np.clip(l_, -0.9, 0.9)); alb = b * s0; k_ = np.maximum((f_ * (alb + BRILLO) - BRILLO) / np.maximum(alb, 1e-4), 0.35 * f_) if f_ < 1 else f_; s = s0 * k_ * np.exp(cr); s = _tono_total(s, b, YA[k], PINTURA.get(k, False)) if NO_APAGA and k not in NEUTRO else s; s = s * min(1.0, (9.0 if k in OTRA else 3.2) / float(s.max())); lo_ = 0.3 if b.mean() > 0.06 else 0.2; s = s * max(1.0, lo_ / float(s.mean())); s = s * min(1.0, 0.86 / max(1e-3, float((b * s).max()))); S[k] = s
            if prueba and q.sum() > 60: print(f"      {L[0]:26s} pide {float(np.median(r[q], 0) @ lum):+.2f}, se le da {l_:+.2f} (baila {ma_:.2f}, {int(q.sum())} puntos); matiz {np.round(cr, 2).tolist()}; k {np.round(np.asarray(k_), 2).tolist()} → {np.round(s, 2).tolist()}")
            for m in L: _factor(bpy.data.materials[m], s)
    sc.camera, sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage, sc.cycles.samples, sc.cycles.use_denoising, sc.render.filepath, sc.render.image_settings.file_format, sc.render.engine, sc.cycles.max_bounces = guarda
    if vistas: _poner_vista(vistas); print("  lo que se ve por las ventanas y los pasos: " + ", ".join(f"{m} × {x:.2f}" for m, x in vistas.items()))
    fa = {m: [round(float(v), 4) for v in S[k]] for m, k in gru.items() if k in S}; json.dump(dict(escena=fi, factores=fa, vistas=vistas), open(gu, "w")); print(f"calibrado: {len(S)} acabados corregidos en {time.time() - t0:.0f} s"); return dict(error=EE, acabados=len(S))
