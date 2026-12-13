# «Detector perfecto»: en vez de buscar los muebles en las fotos, se usan las cajas medidas a mano por Apple. Lo que aún falle
# así no es culpa del modelo, sino de las reglas y las medidas: dice si merece la pena seguir entrenando.
import os, sys, json
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI); sys.path.insert(0, os.path.dirname(AQUI))
import geometria as g
import evaluar

NUESTRO = {"sofa": "sofa", "chair": "silla", "stool": "silla", "table": "mesa", "bed": "cama", "cabinet": "mueble_bajo",
           "build_in_cabinet": "armario", "shelf": "estanteria", "tv_monitor": "tele", "refrigerator": "electrodomestico",
           "stove": "electrodomestico", "oven": "electrodomestico", "washer": "electrodomestico", "dishwasher": "electrodomestico"}


def en_caja(P, c, margen=0.03):
    co, si = np.cos(c["yaw"]), np.sin(c["yaw"]); dx, dy = P[:, 0] - c["cx"], P[:, 1] - c["cy"]
    return ((np.abs(dx * co + dy * si) <= c["sx"] / 2 + margen) & (np.abs(-dx * si + dy * co) <= c["sy"] / 2 + margen)
            & (P[:, 2] >= c["z0"] - margen) & (P[:, 2] <= c["z1"] + margen))


def grupos_de(gt, elegidas, P, minimo=150):
    """por cada foto y mueble de Apple, los puntos visibles que caen dentro de su caja (como las máscaras de un detector)"""
    dentro = []
    for m in gt:
        tipo = NUESTRO.get(m["tipo"]); c = m["caja"]
        if not tipo: continue
        if m["tipo"] == "cabinet" and c["z1"] - c["z0"] > 1.3: tipo = "armario"
        dentro.append((tipo, en_caja(P, c)))
    out = []
    for cam in elegidas:
        ok = g.visibles(cam, P)[0]
        for tipo, d in dentro:
            idx = np.where(ok & d)[0]
            if len(idx) >= minimo: out.append(dict(tipo=tipo, idx=set(idx.tolist()), nota=0.9, fuente="propio"))
        cam.libre()
    return out


def para(dir_banco):
    """la función que etapa_objetos llama con CFG["grupos_extra"]"""
    vid = os.path.basename(os.path.normpath(dir_banco))

    def grupos(t, elegidas, P):
        ann = json.load(open(os.path.join(dir_banco, f"{vid}_3dod_annotation.json")))["data"]
        _, _, s, R, tr = evaluar.alinear(t, os.path.join(dir_banco, "lowres_wide.traj"))
        return grupos_de(evaluar.cajas_apple(ann, s, R, tr), elegidas, P)
    return grupos
