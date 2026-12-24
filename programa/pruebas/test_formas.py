# Pruebas sintéticas de las reglas por la forma (sin datos de Apple: nubes de puntos inventadas con numpy).
# Se lanzan desde la carpeta programa:  python -m pytest -q pruebas
import os, sys, math
import numpy as np
import pytest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))

import etapa_objetos as eo   # noqa: E402
import etapa_escena as ee    # noqa: E402

RNG = np.random.default_rng(7)


class T:
    """trabajo falso: guarda el registro y deja leer archivos de una carpeta temporal"""
    def __init__(self, carpeta=None):
        self.dir = str(carpeta) if carpeta else None; self.registro = []

    def log(self, m): self.registro.append(m)

    def ruta(self, *p): return os.path.join(self.dir, *p)

    def escribir(self, *a, **k): pass


def plano(n, centro, u, v, su, sv, normal):
    """n puntos al azar en un rectángulo (centro, ejes u y v, medidas su × sv) con su normal"""
    a = RNG.uniform(-0.5, 0.5, (n, 1)) * su; b = RNG.uniform(-0.5, 0.5, (n, 1)) * sv
    P = np.asarray(centro, float) + a * np.asarray(u, float) + b * np.asarray(v, float)
    return P, np.tile(np.asarray(normal, float), (n, 1))


def juntar(*partes):
    return np.vstack([p[0] for p in partes]), np.vstack([p[1] for p in partes])


def obj(tipo, cx, cy, sx, sy, z0, z1, id_=1, idx=None, **extra):
    o = dict(id=id_, tipo=tipo, caja=dict(cx=cx, cy=cy, sx=sx, sy=sy, yaw=0.0, z0=z0, z1=z1), idx=idx or [])
    o.update(extra); return o


X_, Y_, Z_ = (1, 0, 0), (0, 1, 0), (0, 0, 1)


# ---------------------------------------------------------------- escalera_por_peldanos
def nube_escalera(sentido=1):
    """escalera recta que sube hacia +y (sentido 1) o hacia -y (sentido -1): huella 0,25, tabica 0,18, ancho 0,9"""
    partes = []
    for i in range(1, 14):
        y0 = 1.0 + (i - 1) * 0.25
        yc = y0 + 0.125 if sentido > 0 else 5.0 - (y0 + 0.125)
        partes.append(plano(500, (2.0, yc, i * 0.18), X_, Y_, 0.9, 0.25, Z_))
    return juntar(*partes)


@pytest.mark.parametrize("sentido", [1, -1])
def test_escalera_direccion_huella_sentido(sentido):
    X, N = nube_escalera(sentido)
    yc = 2.0 if sentido > 0 else 3.0
    objetos = [obj("escalera", 2.0, yc, 1.4, 1.18, 0.0, 1.5)]   # el detector la ve corta y girada 90°
    med = dict(alto=2.5, caja=dict(x0=0, x1=5, y0=0, y1=5))
    t = T(); eo.escalera_por_peldanos(t, objetos, X, N, med)
    o = objetos[0]; b = o["caja"]
    assert o.get("peldanos_medidos"), t.registro
    u = np.array([math.cos(b["yaw"]), math.sin(b["yaw"])])
    assert u[1] * sentido > 0.99                       # sube a lo largo de y y en el sentido bueno
    huella = [m for m in t.registro if "huella" in m][0]
    h = float(huella.split("huella ")[1].split(" m")[0]); tb = float(huella.split("tabica ")[1].split(" m")[0])
    assert abs(h - 0.25) < 0.03 and abs(tb - 0.18) < 0.015
    assert 0.75 < b["sy"] < 1.0                        # ancho
    assert abs(b["cx"] - 2.0) < 0.05
    assert b["sx"] > 3.0 and b["z1"] > 2.5            # sigue hasta el piso de arriba


# ---------------------------------------------------------------- columnas_por_geometria
def test_columna_pegada_a_pared_y_no_suelta():
    H = 2.5
    partes = [
        plano(30000, (0.21, 2.475, 1.25), Y_, Z_, 0.95, 1.9, X_),          # frente del pilar (sale 21 cm de la pared x0)
        plano(6000, (0.13, 2.0, 1.25), X_, Z_, 0.16, 1.9, (0, -1, 0)),     # costados
        plano(6000, (0.13, 2.95, 1.25), X_, Z_, 0.16, 1.9, Y_),
        # pilar suelto en medio (lejos de las paredes): no es una columna de pared
        plano(8000, (2.5, 1.85, 1.25), Y_, Z_, 0.3, 1.9, (-1, 0, 0)), plano(8000, (2.8, 1.85, 1.25), Y_, Z_, 0.3, 1.9, X_),
        plano(8000, (2.65, 1.7, 1.25), X_, Z_, 0.3, 1.9, (0, -1, 0)), plano(8000, (2.65, 2.0, 1.25), X_, Z_, 0.3, 1.9, Y_),
        # paredes (dentro de los 6 cm de la pared: no cuentan)
        plano(5000, (0.02, 2.0, 1.25), Y_, Z_, 4.0, 2.5, X_),
    ]
    X, N = juntar(*partes)
    med = dict(alto=H, caja=dict(x0=0, x1=5, y0=0, y1=4))
    t = T(); nuevos = eo.columnas_por_geometria(t, [], X, N, med)
    assert len(nuevos) == 1, t.registro
    b = nuevos[0]["caja"]
    assert nuevos[0]["nombre"] == "columna" and nuevos[0]["columna"]
    assert abs(b["cx"] - b["sx"] / 2) < 0.01           # llega hasta la pared x0
    assert 0.15 < b["sx"] < 0.35 and 0.85 < b["sy"] < 1.1 and abs(b["cy"] - 2.475) < 0.08
    assert b["z1"] == H


def bloque(cx, cy, sx, sy, z0, z1, n=6000):
    """las 4 caras verticales de un bloque de planta sx × sy (de z0 a z1)"""
    zc, hz = (z0 + z1) / 2, z1 - z0
    return [plano(n, (cx - sx / 2, cy, zc), Y_, Z_, sy, hz, (-1, 0, 0)), plano(n, (cx + sx / 2, cy, zc), Y_, Z_, sy, hz, X_),
            plano(n, (cx, cy - sy / 2, zc), X_, Z_, sx, hz, (0, -1, 0)), plano(n, (cx, cy + sy / 2, zc), X_, Z_, sx, hz, Y_)]


def test_columna_gruesa_o_encima_de_puerta_no():
    """(punto 4, banco) un bloque de 0,6 × 0,7 de suelo a techo pegado a la pared es un mueble alto sin detectar, no un pilar;
    un pilar fino encima de una puerta (el marco) tampoco. El pilar fino pegado a la escalera sí sigue saliendo."""
    H = 2.5
    partes = bloque(0.35, 1.0, 0.60, 0.70, 0.05, 2.45, 12000)          # bloque grueso pegado a la pared x0
    partes += bloque(4.88, 2.0, 0.20, 0.50, 0.05, 2.45, 8000)          # pilar fino en la pared x1 ... encima de una puerta
    partes += bloque(2.5, 3.85, 0.90, 0.25, 0.05, 2.45, 8000)          # pilar fino en la pared y1, junto a la escalera
    X, N = juntar(*partes)
    med = dict(alto=H, caja=dict(x0=0, x1=5, y0=0, y1=4))
    # la puerta y la escalera, con una caja baja (sus puntos de arriba no se quitan: así se mira el solape)
    objetos = [obj("puerta", 4.85, 2.0, 0.25, 0.9, 0.0, 0.0, id_=1), obj("escalera", 2.5, 3.3, 1.0, 1.4, 0.0, 0.0, id_=2)]
    t = T(); nuevos = eo.columnas_por_geometria(t, objetos, X, N, med)
    assert len(nuevos) == 1, t.registro
    b = nuevos[0]["caja"]
    assert abs(b["cx"] - 2.5) < 0.1 and b["cy"] > 3.6, b
    assert any("demasiado gruesa" in m for m in t.registro) and any("encima de otro objeto" in m for m in t.registro), t.registro
    # sin la regla nueva (lado máx. 0,8 y sin mirar el solape) salían las 3
    eo.CFG.update(columna_lado_max=0.8, columna_solape_max=9.0)
    try:
        assert len(eo.columnas_por_geometria(T(), objetos, X, N, med)) == 3
    finally:
        eo.CFG.pop("columna_lado_max"); eo.CFG.pop("columna_solape_max")


def test_aire_que_sigue_por_debajo_es_armario():
    """(punto 4, banco) un armario alto de cocina de 1,5 a 2,15 m: su trozo de arriba parece un split (largo, poco alto,
    sobresale de la pared) pero sigue por debajo. El split de verdad, al lado, sí sale."""
    H = 2.6
    partes = [
        plano(8000, (1.2, 3.68, 1.825), X_, Z_, 0.8, 0.65, (0, -1, 0)),     # frente del armario (sale 32 cm de la pared y1)
        plano(8000, (3.6, 3.75, 2.29), X_, Z_, 0.85, 0.28, (0, -1, 0)),     # frente del split
        plano(2000, (3.6, 3.875, 2.15), X_, Y_, 0.85, 0.25, (0, 0, -1)),
    ]
    X, N = juntar(*partes)
    med = dict(alto=H, caja=dict(x0=0, x1=5, y0=0, y1=4))
    t = T(); nuevos = eo.aires_por_geometria(t, [], X, N, med)
    assert len(nuevos) == 1, t.registro
    assert abs(nuevos[0]["caja"]["cx"] - 3.6) < 0.06
    assert any("armario alto" in m for m in t.registro), t.registro
    eo.CFG.update(aire_debajo_max=9.0)   # sin la regla nueva salían los dos
    try:
        assert len(eo.aires_por_geometria(T(), [], X, N, med)) == 2
    finally:
        eo.CFG.pop("aire_debajo_max")


# ---------------------------------------------------------------- aires_por_geometria
def test_aire_en_la_pared_y_cuadro_no():
    H = 2.6
    partes = [
        plano(8000, (2.425, 3.75, 2.29), X_, Z_, 0.85, 0.28, (0, -1, 0)),    # frente del split (sale 25 cm de la pared y1)
        plano(2000, (2.425, 3.875, 2.15), X_, Y_, 0.85, 0.25, (0, 0, -1)),   # tapa de abajo
        plano(4000, (1.0, 3.98, 2.3), X_, Z_, 0.8, 0.4, (0, -1, 0)),         # cuadro plano (no sobresale)
        plano(8000, (4.1, 3.85, 2.2), X_, Z_, 1.6, 0.3, (0, -1, 0)),         # algo de 1,6 m de largo: demasiado para un aire
    ]
    X, N = juntar(*partes)
    med = dict(alto=H, caja=dict(x0=0, x1=5, y0=0, y1=4))
    t = T(); nuevos = eo.aires_por_geometria(t, [], X, N, med)
    assert len(nuevos) == 1, t.registro
    b = nuevos[0]["caja"]
    assert nuevos[0].get("aire") and nuevos[0].get("colgado")
    assert abs(b["cx"] - 2.425) < 0.06 and abs(b["sx"] - 0.85) < 0.08
    assert 0.18 <= b["sy"] <= 0.3 and b["cy"] > 3.8          # pegado a la pared y1
    assert 2.1 < b["z0"] < 2.2 and 2.38 < b["z1"] < 2.46


# ---------------------------------------------------------------- baldas_por_geometria
def nube_balda(u0, u1, z, n=600):
    return plano(n, ((u0 + u1) / 2, 0.14, z), X_, Y_, u1 - u0, 0.24, Z_)


def test_baldas_cortas_junto_a_buenas_sin_cadena():
    H = 2.6
    partes = [
        plano(30000, (2.5, 0.01, 1.65), X_, Z_, 5.0, 1.3, Y_),   # pared maciza y0 detrás de las baldas
        nube_balda(1.0, 2.0, 1.5),     # buena: encima del sofá
        nube_balda(2.2, 2.5, 1.5),     # corta, a 20 cm de la buena: vale
        nube_balda(2.7, 3.0, 1.5),     # corta, a 20 cm de la corta pero a 70 cm de la buena: no vale (sin cadena)
        nube_balda(4.0, 4.3, 1.5),     # corta y sola: no vale
    ]
    X, N = juntar(*partes)
    objetos = [obj("sofa", 1.5, 0.45, 2.0, 0.9, 0.0, 0.85)]
    med = dict(alto=H, caja=dict(x0=0, x1=5, y0=0, y1=4))
    t = T(); nuevas = eo.baldas_por_geometria(t, objetos, X, N, med)
    tramos = sorted((n_["caja"]["cx"] - n_["caja"]["sx"] / 2, n_["caja"]["cx"] + n_["caja"]["sx"] / 2) for n_ in nuevas)
    assert len(tramos) == 2, (tramos, t.registro)
    assert abs(tramos[0][0] - 1.0) < 0.06 and abs(tramos[0][1] - 2.0) < 0.06
    assert abs(tramos[1][0] - 2.2) < 0.06 and abs(tramos[1][1] - 2.5) < 0.06
    assert all(n_["tipo"] == "estanteria" and n_["balda"] for n_ in nuevas)


def test_baldas_apiladas_son_una_estanteria():
    H = 2.6
    X, N = juntar(plano(30000, (2.5, 0.01, 1.6), X_, Z_, 5.0, 1.4, Y_), nube_balda(1.0, 2.0, 1.3), nube_balda(1.0, 2.0, 1.7))
    objetos = [obj("sofa", 1.5, 0.45, 2.0, 0.9, 0.0, 0.85)]
    t = T(); nuevas = eo.baldas_por_geometria(t, objetos, X, N, dict(alto=H, caja=dict(x0=0, x1=5, y0=0, y1=4)))
    assert len(nuevas) == 1, t.registro
    assert nuevas[0]["caja"]["z0"] < 1.3 and nuevas[0]["caja"]["z1"] > 1.7


# ---------------------------------------------------------------- ajustar_mesas
def nube_mesa(tiras=(), extra=()):
    """tablero a 0,75 m de 1,0 m (x 2-3) de ancho: bloque denso en y 1,45-2,55 (lo que se ve bien) y tiras (y0, y1) sueltas
    del final del tablero, separadas del bloque (no se unen al cerrar huecos)"""
    partes = [plano(6000, (2.5, 2.0, 0.75), X_, Y_, 1.0, 1.1, Z_)]
    for y0, y1 in tiras:
        partes.append(plano(int(4000 * (y1 - y0)), (2.5, (y0 + y1) / 2, 0.75), X_, Y_, 1.0, y1 - y0, Z_))
    partes += list(extra)
    return juntar(*partes)


def ajustar_una_mesa(X, N, sillas=(), **cfg):
    idx = np.where((np.abs(X[:, 1] - 2.0) < 0.5) & (np.abs(X[:, 0] - 2.5) < 0.45))[0].tolist()
    objetos = [obj("mesa", 2.5, 2.0, 0.9, 1.0, 0.0, 0.75, idx=idx)] + [obj("silla", x, y, 0.45, 0.45, 0.0, 0.9, id_=2 + i) for i, (x, y) in enumerate(sillas)]
    viejo = {k: eo.CFG.get(k) for k in cfg}
    try:
        eo.CFG.update(cfg); t = T(); eo.ajustar_mesas(t, objetos, X, N)
    finally:
        for k, v in viejo.items():
            if v is None: eo.CFG.pop(k, None)
            else: eo.CFG[k] = v
    return objetos[0]["caja"], t.registro


ARREGLOS_MESA = dict(mesa_alargar_margen=0.03, mesa_hueco_avanza=True)


def test_mesa_ancho_por_defecto_crece_de_mas():
    # DEFECTO CONOCIDO (opciones apagadas): la tira del borde recoge la cola del propio tablero y crece 10 cm por lado
    b, reg = ajustar_una_mesa(*nube_mesa())
    assert b["sx"] > 1.1, (b, reg)


def test_mesa_alarga_saltando_un_hueco_y_mide_bien():
    # tablero de verdad: y 1,45-2,90; entre 2,55 y 2,70 no hay puntos (hueco de una tira)
    b, reg = ajustar_una_mesa(*nube_mesa(tiras=[(2.70, 2.90)]), **ARREGLOS_MESA)
    assert 0.95 < b["sx"] < 1.06, (b, reg)
    assert 2.8 < b["cy"] + b["sy"] / 2 < 3.0 and abs(b["cy"] - b["sy"] / 2 - 1.45) < 0.06, (b, reg)


def test_mesa_para_en_la_silla_de_la_cabecera():
    # después del tablero (hasta 2,90) viene el respaldo de la silla de la cabecera a la misma altura (2,95-3,15)
    tiras = [(2.70, 2.90), (2.95, 3.15)]
    b, reg = ajustar_una_mesa(*nube_mesa(tiras=tiras), **ARREGLOS_MESA)
    assert b["cy"] + b["sy"] / 2 > 3.1, (b, reg)          # sin silla, el respaldo parece tablero
    b, reg = ajustar_una_mesa(*nube_mesa(tiras=tiras), sillas=[(2.5, 3.1)], **ARREGLOS_MESA)
    assert b["cy"] + b["sy"] / 2 < 3.05, (b, reg)          # con la silla en la cabecera, para antes


# ---------------------------------------------------------------- ordenar_sillas
def silla(id_, cx, cy):
    return obj("silla", cx, cy, 0.45, 0.45, 0.0, 0.9, id_=id_)


def test_sillas_se_reparten_en_su_lado():
    mesa = obj("mesa", 2.5, 2.0, 1.0, 1.7, 0.0, 0.75)   # larga en y: lados largos -x y +x
    objs = [mesa, silla(2, 1.7, 1.5), silla(3, 1.65, 1.7), silla(4, 3.3, 2.6), silla(5, 6.0, 6.0)]   # la 5, lejos
    B = dict(x0=0, x1=6.5, y0=0, y1=6.5)
    t = T(); ee.CFG["sillas_completar"] = False
    objs = ee.ordenar_sillas(t, objs, [mesa], B)
    s = {o["id"]: o["caja"] for o in objs if o["tipo"] == "silla"}
    assert len(s) == 4
    assert s[2]["cx"] < 2.0 and s[3]["cx"] < 2.0 and s[4]["cx"] > 3.0          # cada una en su lado
    assert abs(s[2]["cx"] - s[3]["cx"]) < 1e-6                                  # alineadas
    assert abs(abs(s[2]["cy"] - s[3]["cy"]) - 0.85) < 0.02                       # repartidas por igual en 1,7 m
    assert abs(s[4]["cy"] - 2.0) < 1e-6                                          # una sola: en medio
    assert s[5]["cx"] == 6.0                                                     # la lejana no se toca
    # sale 12 cm por debajo del tablero: centro a medio ancho + media silla − 0,12 del centro de la mesa
    assert abs((2.5 - s[2]["cx"]) - (0.5 + 0.225 - 0.12)) < 0.01


def test_sillas_completar_solo_si_caben():
    mesa = obj("mesa", 2.5, 2.0, 1.0, 1.7, 0.0, 0.75)
    try:
        ee.CFG["sillas_completar"] = True
        objs = ee.ordenar_sillas(T(), [mesa, silla(2, 1.7, 2.0)], [mesa], dict(x0=0, x1=5, y0=0, y1=4))
        assert sum(o["tipo"] == "silla" for o in objs) == 4
        # pared pegada al lado +x: las clonadas de ese lado no caben
        objs = ee.ordenar_sillas(T(), [mesa, silla(2, 1.7, 2.0)], [mesa], dict(x0=0, x1=3.2, y0=0, y1=4))
        sillas = [o for o in objs if o["tipo"] == "silla"]
        assert len(sillas) == 2 and all(o["caja"]["cx"] < 2.5 for o in sillas)
    finally:
        ee.CFG["sillas_completar"] = False


# ---------------------------------------------------------------- partir_escalonados
def test_partir_mueble_de_dos_alturas(tmp_path):
    # mueble pegado a la pared de 2 m: x 1-2 a 0,85 m de alto y x 2-3 a 1,2 m
    Xa, Na = juntar(plano(3000, (1.5, 0.2, 0.85), X_, Y_, 1.0, 0.4, Z_), plano(3000, (2.5, 0.2, 1.2), X_, Y_, 1.0, 0.4, Z_),
                    plano(3000, (2.0, 0.4, 0.5), X_, Z_, 2.0, 0.8, Y_))
    Xb, Nb = juntar(plano(3000, (1.5, 2.2, 0.85), X_, Y_, 2.0, 0.4, Z_), plano(3000, (1.5, 2.4, 0.5), X_, Z_, 2.0, 0.8, Y_))  # de una altura
    X = np.vstack([Xa, Xb]); N = np.vstack([Na, Nb])
    np.savez(tmp_path / "nube.npz", xyz=X, n=N)
    np.savez(tmp_path / "objetos_idx.npz", **{"1": np.arange(len(Xa)), "2": np.arange(len(Xa), len(X))})
    objs = [obj("armario", 2.0, 0.2, 2.0, 0.4, 0.0, 1.2, id_=1), obj("mueble_bajo", 1.5, 2.2, 2.0, 0.4, 0.0, 0.85, id_=2)]
    t = T(tmp_path); out = ee.partir_escalonados(t, objs)
    assert len(out) == 3, t.registro
    partes = sorted([o for o in out if o["caja"]["cy"] < 1], key=lambda o: o["caja"]["cx"])
    assert abs(partes[0]["caja"]["z1"] - 0.87) < 0.03 and abs(partes[1]["caja"]["z1"] - 1.22) < 0.03
    assert partes[0]["tipo"] == "mueble_bajo" and partes[1]["tipo"] == "armario"
    assert abs(partes[0]["caja"]["sx"] + partes[1]["caja"]["sx"] - 2.0) < 1e-6
    assert abs(partes[0]["caja"]["cx"] + partes[0]["caja"]["sx"] / 2 - 2.0) < 0.11   # corte en medio


# ---------------------------------------------------------------- limpiar_detras
PX = 100   # píxeles por metro


def pared_con(fila_cuadro=None):
    """pared de 2,6 m × 3 m con veta vertical (columnas de distinto color); opcionalmente un cuadro oscuro encima del mueble"""
    h, w = int(2.6 * PX), int(3.0 * PX)
    img = np.zeros((h, w, 3), np.float32)
    img[:] = (150 + 30 * np.sin(np.arange(w) / 4.0))[None, :, None]   # veta vertical (cambia a lo ancho)
    img[int((2.6 - 0.8) * PX):, 100:200] = (20, 200, 20)          # el mueble pintado en la pared (hasta 0,8 m de alto)
    if fila_cuadro is not None:
        img[fila_cuadro[0]:fila_cuadro[1], 120:160] = (10, 10, 10)
    return np.clip(img, 0, 255).astype(np.uint8)


def test_limpiar_detras_copia_en_espejo_si_la_pared_es_lisa():
    img = pared_con()
    out = limpiar_un_sofa(img)
    zona = out[int(1.9 * PX):, 100:200].astype(int)
    assert np.abs(zona[..., 1] - zona[..., 0]).max() < 5                # el verde del mueble ya no está
    assert zona[..., 0].std(1).mean() > 5                               # sigue la veta (no es un color liso)


def test_limpiar_detras_sin_espejo_si_hay_cuadro():
    # cuadro encima del sofá (z 0,9-1,2 m): no se copia en espejo (salía el cuadro repetido); color suavizado
    img = pared_con(fila_cuadro=(int((2.6 - 1.2) * PX), int((2.6 - 0.9) * PX)))
    out = limpiar_un_sofa(img)
    zona = out[int(1.9 * PX):, 100:200].astype(int)
    assert zona.min() > 60                                              # el cuadro negro no se ha copiado abajo
    assert np.abs(zona[..., 1] - zona[..., 0]).max() < 5


def limpiar_un_sofa(img):
    return ee.limpiar_detras(img, [(1.0, 2.0, 0.8, "sofa")], 2.6, PX)


# ---------------------------------------------------------------- patas_por_geometria (muebles con patas)
def nube_mueble(patas=True, suelo_visto=True, cx=2.0, cy=0.3, sx=1.2, sy=0.4, z1=0.6, hueco=0.12):
    """mueble bajo de sx × sy pegado a la pared y0; con patas (hueco de 'hueco' m y 4 patas de 4 cm en las esquinas) o con
    zócalo cerrado hasta el suelo"""
    zc = hueco if patas else 0.0
    partes = [plano(4000, (cx, cy, z1), X_, Y_, sx, sy, Z_),                                     # tapa
              plano(4000, (cx, cy - sy / 2, (zc + z1) / 2), X_, Z_, sx, z1 - zc, (0, -1, 0)),    # frente
              plano(1500, (cx, cy, zc), X_, Y_, sx, sy, (0, 0, -1))]                             # fondo del cuerpo
    if patas:
        for px in (-1, 1):
            for py in (-1, 1):
                partes.append(plano(150, (cx + px * (sx / 2 - 0.04), cy + py * (sy / 2 - 0.04), hueco / 2), X_, Z_, 0.04, hueco, (0, -1, 0)))
    if suelo_visto or not patas:
        lejos = plano(6000, (cx, cy + 1.0, 0.0), X_, Y_, 3.0, 3.0, Z_)
        P, Nn = lejos
        if not suelo_visto: keep = ~((np.abs(P[:, 0] - cx) < sx / 2) & (np.abs(P[:, 1] - cy) < sy / 2)); lejos = (P[keep], Nn[keep])
        partes.append(lejos)
    return juntar(*partes)


def test_mueble_con_patas():
    X, N = nube_mueble()
    o = obj("mueble_bajo", 2.0, 0.3, 1.2, 0.4, 0.0, 0.6)
    t = T(); eo.patas_por_geometria(t, [o], X)
    pt = o.get("patas")
    assert pt, t.registro
    assert 0.10 <= pt["alto"] <= 0.14
    assert 0.02 <= pt["dentro"][0] <= 0.07 and 0.02 <= pt["dentro"][1] <= 0.07
    assert 0.025 <= pt["lado"] <= 0.06
    assert o["caja"]["z0"] == 0.0     # la caja (y el banco) no cambia


def test_mueble_con_zocalo_sin_patas():
    X, N = nube_mueble(patas=False)
    o = obj("mueble_bajo", 2.0, 0.3, 1.2, 0.4, 0.0, 0.6)
    t = T(); eo.patas_por_geometria(t, [o], X)
    assert "patas" not in o, t.registro


def test_patas_no_si_no_se_ve_el_suelo_debajo():
    # hueco sin puntos pero tampoco suelo debajo: puede ser un zócalo cerrado que no se ha visto → no se ponen patas
    X, N = nube_mueble(suelo_visto=False)
    o = obj("mueble_bajo", 2.0, 0.3, 1.2, 0.4, 0.0, 0.6)
    eo.patas_por_geometria(T(), [o], X)
    assert "patas" not in o


def test_patas_solo_muebles_bajos_y_armarios():
    X, N = nube_mueble()
    o = obj("sofa", 2.0, 0.3, 1.2, 0.4, 0.0, 0.6)
    eo.patas_por_geometria(T(), [o], X)
    assert "patas" not in o


def _cajas_patas():
    """saca cajas_patas de constructor_blender.py sin Blender"""
    import ast
    src = open(os.path.join(os.path.dirname(AQUI), "constructor_blender.py"), encoding="utf8").read()
    fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "cajas_patas")
    ns = {}; exec(compile(ast.Module(body=[fn], type_ignores=[]), "cajas_patas", "exec"), ns)
    return ns["cajas_patas"]


def test_dibujo_de_las_patas():
    cp = _cajas_patas()
    zc, cajas = cp(0.6, 0.2, 0.0, 0.6, dict(alto=0.12, lado=0.04, dentro=[0.04, 0.04]))
    assert abs(zc - 0.12) < 1e-9 and len(cajas) == 4
    for x0, x1, y0, y1, z0, z1 in cajas:
        assert -0.6 <= x0 < x1 <= 0.6 and -0.2 <= y0 < y1 <= 0.2 and abs(x1 - x0 - 0.04) < 1e-9
        assert z0 == 0.0 and abs(z1 - 0.12) < 1e-9
    assert {round(abs((c[0] + c[1]) / 2), 3) for c in cajas} == {0.56}
    assert cp(0.6, 0.2, 0.0, 0.6, None) == (0.0, [])
    assert cp(0.6, 0.2, 0.0, 0.15, dict(alto=0.12, lado=0.04, dentro=[0.04, 0.04]))[1] == []   # mueble demasiado bajo


def _mueble(tipo, cx, cy, sx, sy, z1=0.8):
    return dict(tipo=tipo, caja=dict(cx=cx, cy=cy, sx=sx, sy=sy, yaw=0.0, z0=0.0, z1=z1))


def test_filtrar_sobrantes_apagado_no_quita_nada(monkeypatch):
    monkeypatch.setitem(eo.CFG, "sillas_repetidas", 0); monkeypatch.delitem(eo.CFG, "armario_area_min", raising=False)
    L = [_mueble("silla", 0, 0, 0.5, 0.5), _mueble("silla", 0.05, 0, 0.5, 0.5), _mueble("armario", 2, 2, 0.3, 0.3)]
    assert eo.filtrar_sobrantes(L) == L


def test_silla_encima_de_otra_mas_grande_se_quita(monkeypatch):
    monkeypatch.setitem(eo.CFG, "sillas_repetidas", 0.5)
    grande = _mueble("silla", 0, 0, 0.6, 0.6); repetida = _mueble("silla", 0.15, 0, 0.45, 0.45); aparte = _mueble("silla", 0.8, 0, 0.5, 0.5)
    mesa = _mueble("mesa", 0.8, 0, 1.2, 0.8)   # una silla bajo la mesa NO es una silla repetida
    assert eo.filtrar_sobrantes([repetida, mesa, grande, aparte]) == [mesa, grande, aparte]


def test_armario_diminuto_se_quita(monkeypatch):
    monkeypatch.setitem(eo.CFG, "armario_area_min", 0.15)
    pequeño = _mueble("armario", 0, 0, 0.35, 0.35); normal = _mueble("armario", 2, 0, 0.8, 0.35); silla = _mueble("silla", 1, 1, 0.3, 0.3)
    assert eo.filtrar_sobrantes([pequeño, normal, silla]) == [normal, silla]


def test_sillas_repetidas_viene_encendido(monkeypatch):
    monkeypatch.delitem(eo.CFG, "sillas_repetidas", raising=False); monkeypatch.delitem(eo.CFG, "armario_area_min", raising=False)
    grande = _mueble("silla", 0, 0, 0.6, 0.6); repetida = _mueble("silla", 0.1, 0, 0.45, 0.45)
    assert eo.filtrar_sobrantes([grande, repetida]) == [grande]


def test_armario_colgado_muy_alto(monkeypatch):
    alto = _mueble("armario", 0, 0, 0.8, 0.35, z1=2.3); alto["caja"]["z0"] = 1.5
    suelo = _mueble("armario", 2, 0, 0.8, 0.35, z1=2.0)
    monkeypatch.delitem(eo.CFG, "armario_z0_max", raising=False)
    assert eo.filtrar_sobrantes([alto, suelo]) == [alto, suelo]   # apagado por defecto
    monkeypatch.setitem(eo.CFG, "armario_z0_max", 1.4)
    assert eo.filtrar_sobrantes([alto, suelo]) == [suelo]


def test_arrimar_sin_mover_el_frente():
    import habitacion as hb
    M = [(2.0, 2.0, 2.0, -2.0)]; b = dict(cx=1.60, cy=0.0, sx=.50, sy=1.0, yaw=0.0, z0=0, z1=.9)      # pared en x = 2; el frente mira a −x en 1,35 y detrás quedan 15 cm
    hb.meter(b, M, pegar=.22, frente_fijo=True); assert abs(b["cx"] - b["sx"] / 2 - 1.35) < 1e-6 and abs(b["cx"] + b["sx"] / 2 - 1.996) < 1e-6
