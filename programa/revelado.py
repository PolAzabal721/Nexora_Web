# (26 dic) Cómo sale cada foto del dibujo: el revelado (los colores, tal como se han medido) y la exposición, ajustada en cada toma como hace el móvil. Se carga con exec dentro de Blender (constructor_blender.py, banco/dibujar_blender.py), donde ya están bpy, math, os y sc.
def revelar(e):
    """(25 dic) que cada color salga tal como se ha medido. El revelado neutro (Khronos) quita a todo hasta 0,04 de luz: lo oscuro salía más oscuro y mucho más vivo (el roble naranja, la caoba granate). Aquí, tal cual hasta 0,7 y por encima se va cerrando poco a poco, como en la foto de un móvil"""
    vs = sc.view_settings
    try:
        vs.view_transform = "Standard"; vs.look = "None"; vs.exposure = e; vs.use_curve_mapping = True; cm = vs.curve_mapping; cm.use_clip = False; cm.extend = "EXTRAPOLATED"; k = 2.0 ** e; f = lambda x: x if x <= 0.7 else 1 - 0.09 / (x - 0.4); X = (0.0, 0.7, 0.76, 0.83, 0.92, 1.02, 1.15, 1.35, 1.6, 2.0, 2.6, 3.5, 5.0, 8.0, 16.0)
        for c in cm.curves[:3]:                                               # (en las tres de color: la común solo cuenta hasta 1)
            while len(c.points) > 2: c.points.remove(c.points[1])
            c.points[0].location, c.points[1].location = (0.0, 0.0), (X[-1] / k, f(X[-1]) / k)
            for x in X[1:-1]: c.points.new(x / k, f(x) / k)
            for q in c.points: q.handle_type = "VECTOR"
        cm.update()
    except Exception as e_: print("revelado:", e_); vs.use_curve_mapping = False; vs.view_transform = "Khronos PBR Neutral"; vs.exposure = e


LUZ_MOVIL, AJUSTE_MOVIL = 0.28, 0.85                                          # medido en 130 fotos de 22 casas: la luz media de la foto solo cambia una sexta parte de lo que cambia la de la escena


def _sale(x): return x if x <= 0.7 else 1 - 0.09 / (x - 0.4)                  # lo que hace el revelado con la luz


def _paso_del_movil(L, e, casa=None):
    """L: la luz (lineal) de unos cuantos puntos de la toma; e: la exposición de toda la casa → la de esta toma. Toda la casa con la misma, un rincón a la sombra salía negro y una pared blanca al sol, quemada; el móvil lo compensa casi del todo"""
    if not L: return e
    me = lambda q: sum(min(1.0, _sale(x * 2.0 ** q)) for x in L) / len(L); m = me(e); ob = LUZ_MOVIL ** AJUSTE_MOVIL * max(1e-4, m) ** (1 - AJUSTE_MOVIL); a, b = e - 2.5, e + 2.5
    for _ in range(22): c = (a + b) / 2; a, b = (c, b) if me(c) < ob else (a, c)
    return max(e - 2.0, min(e + 2.0, (a + b) / 2))


def como_el_movil(e, ancho=80, muestras=12):
    """mira en pequeño lo que ve la cámara que está puesta y revela con la exposición que pondría el móvil → cuál"""
    r, v = sc.render, sc.cycles; antes = (r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath, r.image_settings.file_format, v.samples, v.use_denoising); f = os.path.join(bpy.app.tempdir, "medir_luz.exr"); e2 = e
    try:
        k = ancho / max(r.resolution_x, r.resolution_y); r.resolution_x, r.resolution_y, r.resolution_percentage = max(8, round(r.resolution_x * k)), max(8, round(r.resolution_y * k)), 100; r.filepath = f; r.image_settings.file_format = "OPEN_EXR"; v.samples, v.use_denoising = muestras, False; bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(f, check_existing=False); p = list(im.pixels); c = im.channels; bpy.data.images.remove(im); e2 = _paso_del_movil([0.2126 * p[i] + 0.7152 * p[i + 1] + 0.0722 * p[i + 2] for i in range(0, len(p), c)], e)
    except Exception as x: print("exposición de la toma:", x)
    r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath, r.image_settings.file_format, v.samples, v.use_denoising = antes; revelar(e2); print(f"  exposición de esta toma: {e:+.2f} → {e2:+.2f}"); return e2
