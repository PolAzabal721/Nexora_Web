"""(25 dic) Las «ventanas» que llegan al suelo. De quince mirando catorce casas, ocho no lo eran: el paso abierto a la cocina, la cortina recogida al lado de la ventana de verdad, la puerta del pasillo entornada, la mampara de la ducha. Y una ventana de más
no es un detalle: mete luz y cielo donde hay una pared. Con las que no llegan al suelo ya se preguntaba en las fotos; aquí, lo mismo con las que sí, y con las respuestas que tocan."""
CLASES = {"cristalera": ["a glass door to the outside", "a floor to ceiling window with a view outside", "french doors", "a window with a view outside", "a balcony door"], "mampara": ["a glass shower enclosure", "a shower screen in a bathroom", "a glass shower door"],
          "puerta": ["a closed white door", "a wooden interior door"], "paso": ["an open doorway to another room", "a hallway seen through a doorway"], "azulejo": ["a tiled bathroom wall", "a tiled wall"], "espejo": ["a mirror reflecting a room", "a mirrored wardrobe door"],
          "cortina": ["a closed curtain", "a curtain covering a window"], "otro": ["a plain wall", "a wardrobe", "a kitchen cabinet", "a bookcase", "a refrigerator"]}


def preguntar(cams, w, q):
    """→ ({clase: probabilidad}, probabilidad de ventana con la pregunta de siempre) o None si no se ve en ninguna foto"""
    import comprobar, plantas, verificador
    F = comprobar.fotos(cams, comprobar.en_pared(w, q), 0.10, 4) or comprobar.fotos(cams, comprobar.en_pared(w, q), 0.05, 5, estricto="trozos")      # (en un baño pequeño, algo de dos metros y medio de alto no sale entero en ninguna)
    return (plantas._notas(verificador._siglip(), F, CLASES), plantas._notas(verificador._siglip(), F, comprobar.VENTANA)["ventana"]) if F else None


def decidir(n, vieja, an):
    """n: lo que parece; vieja: lo que decía la pregunta de siempre; an: ancho en metros → "ventana" | "paso" | "puerta" | "fuera" """
    k = max(n, key=n.get)
    if k == "cortina" and n[k] > 0.6 and an < 0.8: return "fuera"             # la cortina recogida a un lado (si tapa una ventana ancha, detrás está la ventana)
    if n["cristalera"] >= 0.35 or k == "cortina": return "ventana"
    if k == "paso" and n[k] > 0.4 and vieja < 0.45: return "paso"
    if k == "puerta" and n[k] > 0.45: return "puerta"
    if k in ("mampara", "azulejo") and n[k] > 0.4: return "fuera"
    if k in ("espejo", "otro") and n[k] > 0.45 and vieja < 0.45: return "fuera"
    return "ventana"


def aclarar(w, ven, pue, pregunta, log, suelo=0.25):
    """ven, pue: ventanas y puertas de la pared w → (ventanas, puertas); los pasos se apuntan en w["vanos"]"""
    bien = []; pisa = lambda a, b: min(a["u1"], b["u1"]) - max(a["u0"], b["u0"]); pue = list(pue)
    for q in ven:
        r = pregunta(q) if q["z0"] < suelo else None
        if not r: bien.append(q); continue
        n, vieja = r; an = q["u1"] - q["u0"]; d = decidir(n, vieja, an); k = max(n, key=n.get)
        if d == "ventana": bien.append(q); continue
        log(f"{w['nombre']}: la ventana de {an:.2f} × {q['z1']:.2f} m que llega al suelo es {dict(paso='un paso abierto', puerta='una puerta', fuera=k)[d]} ({k} {n[k]:.2f}; cristalera {n['cristalera']:.2f}, ventana {vieja:.2f})")
        if d == "paso" and an > 0.45 and not any(pisa(q, z) > 0.5 * min(an, z["u1"] - z["u0"]) for z in w.get("vanos") or []): w.setdefault("vanos", []).append(dict(u0=q["u0"], u1=q["u1"], z1=q["z1"]))
        elif d == "fuera" and k == "cortina" and n[k] > 0.85: w["_cortina"] = dict(q)      # (30 dic) lo que se ve ahí es la tela, y de frente: que no se pierda
        elif d == "puerta" and 0.5 < an < 1.9 and not any(pisa(q, z) > 0.4 * min(an, z["u1"] - z["u0"]) for z in pue): pue.append(dict(q, z0=0.0, _k="puerta"))
    return bien, pue


HOJAS = {"cristalera": ["a wall of glass folding doors", "large glass patio doors with several panels", "sliding glass doors", "floor to ceiling windows", "glass doors at night reflecting the room"], "paso": ["a wide opening to another room", "an open doorway to another room", "a hallway"],
         "puerta": ["an interior door", "two interior doors in a wall"], "pared": ["a plain wall", "a wall with a window above a radiator", "a fireplace"], "mueble": ["a wardrobe", "a mirrored wardrobe", "a kitchen", "a bookcase"], "ducha": ["a glass shower enclosure"]}


def preguntar_hojas(cams, w, q):
    import comprobar, plantas, verificador
    F = comprobar.fotos(cams, comprobar.en_pared(w, q), 0.08, 5) or comprobar.fotos(cams, comprobar.en_pared(w, q), 0.04, 6, estricto="trozos"); L = [plantas._notas(verificador._siglip(), [f], HOJAS) for f in F or []]; L = [n for n in L if max(n, key=n.get) in ("cristalera", "paso", "puerta")]      # la foto en que lo tapa la nevera no cuenta
    if not L: return None
    m = {k: sum(n[k] for n in L) / len(L) for k in HOJAS}
    if m["cristalera"] >= 0.35 and m["paso"] < 0.15 and max(n["cristalera"] for n in L) > 0.85: return max(L, key=lambda n: n["cristalera"])      # en una se ve entera y clarísima; en la otra, un canto o lo que tiene delante
    return m


def grupos(ven, pue, vanos, hueco=0.20):
    """los que se tocan en la misma pared, de pie y a la misma altura → [[(clase, q)]] de dos o más"""
    L = sorted([("v", q) for q in ven if q["z0"] < 0.62] + [("p", q) for q in pue] + [("o", q) for q in vanos if not q.get("camara")], key=lambda x: x[1]["u0"]); G = []
    for x in L:
        if G and x[1]["u0"] - max(y["u1"] for _, y in G[-1]) < hueco: G[-1].append(x)
        else: G.append([x])
    return [g for g in G if len(g) > 1]


def unir(w, ven, pue, pregunta, log, ancho=1.5):
    """(29 dic) una cristalera de tres hojas salía a trozos: una puerta de cuarterones, un paso a otra habitación (lo que refleja el cristal de noche) y una ventana. Si juntos miden más de metro y medio y en las fotos son hojas de cristal, es una sola → (ventanas, puertas); quita sus pasos de w["vanos"]"""
    for g in grupos(ven, pue, w.get("vanos") or []):
        a, b = min(q["u0"] for _, q in g), max(q["u1"] for _, q in g); z = sorted(q["z1"] for _, q in g)
        if not ancho <= b - a <= 5.0 or z[0] < 1.75 or z[-1] - z[0] > 0.45 or max(q["u1"] - q["u0"] for _, q in g) > 0.93 * (b - a): continue
        u = dict(u0=float(a), u1=float(b), z0=0.0, z1=float(z[len(z) // 2]), lleno=1.0, voto=0.5, de_fotos=True); n = pregunta(u)
        if not n: continue
        k = max(n, key=n.get); si = k == "cristalera" and n[k] > 0.50; log(f"{w['nombre']}: {', '.join({'v': 'ventana', 'p': 'puerta', 'o': 'paso'}[c] for c, _ in g)} de {a:.2f} a {b:.2f} m: " + (f"es una sola cristalera ({n[k]:.2f})" if si else f"no son una cristalera ({k} {n[k]:.2f}; cristalera {n['cristalera']:.2f})"))
        if not si: continue
        fu = {id(q) for _, q in g}; ven = [q for q in ven if id(q) not in fu and not (q["u0"] > a - 0.1 and q["u1"] < b + 0.1)] + [u]; pue = [q for q in pue if id(q) not in fu]; w["vanos"] = [q for q in w.get("vanos") or [] if id(q) not in fu]
    return ven, pue
