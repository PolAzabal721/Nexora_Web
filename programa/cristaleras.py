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
        elif d == "puerta" and 0.5 < an < 1.9 and not any(pisa(q, z) > 0.4 * min(an, z["u1"] - z["u0"]) for z in pue): pue.append(dict(q, z0=0.0, _k="puerta"))
    return bien, pue
