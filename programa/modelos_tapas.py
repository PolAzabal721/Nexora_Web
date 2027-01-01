# (25 dic) La tapa de una mesa con su forma: esquinas redondeadas u ovalada, y con su foto encima cuando tiene dibujo de verdad (tablones, ganchillo, mármol). La medida sale de las fotos (tapas.py).
def contorno_tapa(o, a, b, dentro=0.0):
    """el borde de la tapa de medias medidas a × b, en sentido antihorario; dentro: metido hacia dentro esos metros"""
    if o.get("tapa_forma") == "ovalada": return [((a - dentro) * math.cos(2 * math.pi * k / 96), (b - dentro) * math.sin(2 * math.pi * k / 96)) for k in range(96)]
    r = min(float(o.get("esquina_r") or 0.0), 0.995 * min(a, b)); n = max(4, min(28, int(r / 0.008))); r = max(r - dentro, 0.0015); a, b = a - dentro, b - dentro; P = []      # (1 ene) los puntos, antes de meterlo: con uno menos en el borde de dentro, las caras apuntaban a vértices que no existen y Blender se cerraba de golpe
    for sx, sy, a0 in ((1, 1, 0.0), (-1, 1, 0.5), (-1, -1, 1.0), (1, -1, 1.5)):
        for k in range(n): t = math.pi * (a0 + 0.5 * k / (n - 1)); P.append((sx * (a - r) + r * math.cos(t), sy * (b - r) + r * math.sin(t)))
    return P


def tablero(o, nm, a, b, z0, z1, m, bev=0.006):
    """la tabla de la mesa. De esquinas vivas, la caja de siempre; si no, con su forma y el canto matado igual"""
    if not o.get("tapa_forma"): return caja(nm, -a, a, -b, b, z0, z1, m, bev=bev)
    e = min(bev, 0.45 * (z1 - z0)); A = [(e, z0), (0.3 * e, z0 + 0.3 * e), (0.0, z0 + e), (0.0, z1 - e), (0.3 * e, z1 - 0.3 * e), (e, z1)]; vs, fs = [], []; n = len(contorno_tapa(o, a, b))
    for d, z in A: vs += [(x, y, z) for x, y in contorno_tapa(o, a, b, d)]
    for j in range(len(A) - 1): fs += [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for i in range(n)]
    k = (len(A) - 1) * n; fs += [tuple(range(n))[::-1], tuple(k + i for i in range(n))]; q = malla(nm, vs, fs, [m])
    for p in list(q.data.polygons)[:-2]: p.use_smooth = True
    return q


def meter_patas(o, a, b, m):
    """cuánto hay que meter las patas para que no asomen por una esquina redonda (m: lo que se meten en una mesa de esquinas vivas) → (por el lado a, por el lado b)"""
    if o.get("tapa_forma") == "ovalada": return max(m, 0.31 * a), max(m, 0.31 * b)
    r = float(o.get("esquina_r") or 0.0) if o.get("tapa_forma") else 0.0; k = max(m, 0.30 * r + 0.75 * m); return min(k, 0.6 * a), min(k, 0.6 * b)


def foto_de_tapa(o, ex, ey, z1, tela=False):
    """una hoja finísima con la foto de la tapa, encima de la tabla y con su misma forma"""
    q = o["tapa_foto"]; nm = f"obj{o['id']}_foto"; d = 0.004; z = z1 + (0.0034 if tela else 0.0005); C = contorno_tapa(o, ex, ey, d); m = mat(nm, img=q["img"], uv=True, rough=0.9, sheen=0.25, pbr="lino", pbr_tile=0.35, pbr_normal=0.3) if tela else mat(nm, img=q["img"], uv=True, rough=0.42, coat=0.12, pbr="roble", pbr_tile=0.9, pbr_normal=0.3)
    W, H = q["ancho"], q["alto"]; return malla(nm, [(x, y, z) for x, y in C], [tuple(range(len(C)))], [m], uvs=[(min(0.999, max(0.001, x / W + 0.5)), min(0.999, max(0.001, y / H + 0.5))) for x, y in C])
