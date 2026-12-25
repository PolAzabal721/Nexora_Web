"""(25 dic) El segundo detector (menudo.py: D-FINE, 365 clases) también opina al elegir los muebles (revisor.py). De cada caja candidata se mira, en las fotos donde se ve sin nada delante, si él ve ahí un mueble de esa clase, y con qué voto y cuánto encaja su recuadro.
Medido por turnos en 122 casas, siempre en las que no se usan para aprender: 76,7 → 77,5. Con otro detector sus fallos son otros: por eso suma. Antes se había probado contando solo recuadros sueltos, y no ayudaba."""
import json, os
import numpy as np
from PIL import Image

FAM = dict(chair={"Chair", "Stool", "Bench"}, table={"Desk", "Dining Table", "Coffee Table", "Nightstand"}, sofa={"Couch"}, cabinet={"Cabinet/shelf", "Nightstand"}, bed={"Bed"},
           electro={"Refrigerator", "Washing Machine/Drying Machine", "Oven", "Gas stove", "Induction Cooker", "Dishwasher", "Microwave", "Extractor"}, tv={"tv", "Monitor/TV"}, bano={"Toilet", "Bathtub", "Sink"},
           otro={"Radiator", "Carpet", "Mirror", "potted plant", "box", "Lamp", "lamp", "Piano", "luggage", "suitcase"})
FN = list(FAM); RASGOS = ["d_suya", "d_otra", "d_diferencia", "d_encaje", "d_encaje75", "d_parte"] + ["d_" + f for f in FN] + ["d_fotos"]


def mirar(t, cams, fotos=90, minimo=0.20):
    """→ {foto: dict(giro, ve=[(etiqueta, voto, u0, u1, v0, v1)])} en unas 90 fotos repartidas por todo el vídeo. Se guarda"""
    import menudo, verificador as ve
    paso = max(1, round(len(cams) / fotos)); I = list(range(0, len(cams), paso)); no = [cams[i].nombre for i in I]; r = t.ruta("ojos.json")
    if os.path.exists(r):
        try:
            z = json.load(open(r))
            if z["fotos"] == no: return dict(zip(I, z["ve"]))
        except Exception: pass
    out = {}
    for j in range(0, len(I), 6):
        G = [int(ve.giro(cams[i])) for i in I[j:j + 6]]; F = [Image.fromarray(np.ascontiguousarray(np.rot90(np.asarray(Image.open(os.path.join(getattr(cams[i], "dir_crudas", None) or cams[i].dir_fotos, cams[i].nombre)).convert("RGB")), k))) for i, k in zip(I[j:j + 6], G)]
        for i, k, L in zip(I[j:j + 6], G, menudo.detectar(F, minimo, lote=6)): out[i] = dict(giro=k, ve=L)
    json.dump(dict(fotos=no, ve=[out[i] for i in I]), open(r, "w")); return out


def rasgos(V, K, gr, Z, prof=None):
    """V: las cámaras (revisor.Vistas); K, gr: las candidatas y su grupo; Z: lo de mirar(); prof: foto → su mapa de distancias en metros (o None) → (candidatas × RASGOS)"""
    import revisor as rv, verificador as ve
    n = len(K); I = sorted(int(i) for i in Z); W = V.sub(np.array(I)); X = np.concatenate([rv.esquinas(rv.bx(o)) for o in K]); uv, z = W.proy(X); uv, z = uv.reshape(len(I), n, 8, 2), z.reshape(len(I), n, 8); _, zc = W.proy(np.array([[o["cx"], o["cy"], (o["z0"] + o["z1"]) / 2] for o in K])); R, M, U = np.zeros((len(I), n, len(FN))), np.zeros((len(I), n, len(FN))), np.zeros((len(I), n), bool)
    for a, i in enumerate(I):
        q = Z[i] if i in Z else Z[str(i)]; w, h = W.wh[a]; k = q["giro"]; b = np.concatenate([uv[a].min(1), uv[a].max(1)], 1); c = np.c_[np.clip(b[:, 0], 0, w), np.clip(b[:, 1], 0, h), np.clip(b[:, 2], 0, w), np.clip(b[:, 3], 0, h)]; ar, cl = (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1]), (c[:, 2] - c[:, 0]) * (c[:, 3] - c[:, 1])
        ok = (z[a].min(1) > 0.25) & (c[:, 2] - c[:, 0] > 0.03 * w) & (c[:, 3] - c[:, 1] > 0.03 * h) & (cl > 0.35 * ar); D = prof(i) if prof is not None and ok.any() else None      # las que caen dentro de la foto en más de un tercio
        if D is not None:                                                     # y las que no tienen nada delante
            sx, sy = D.shape[1] / w, D.shape[0] / h
            for j in np.where(ok)[0]:
                x0, y0, x1, y1 = c[j]; mx, my = (x0 + x1) / 2, (y0 + y1) / 2; d = D[max(0, int((my - 0.2 * (y1 - y0)) * sy)):int((my + 0.2 * (y1 - y0)) * sy) + 1, max(0, int((mx - 0.2 * (x1 - x0)) * sx)):int((mx + 0.2 * (x1 - x0)) * sx) + 1]; d = d[d > 0]
                if len(d) > 4 and np.median(d) < zc[a, j] - 0.6 * max(K[j]["sx"], K[j]["sy"]) - 0.2: ok[j] = False
        U[a] = ok; L = q["ve"]
        if not L or not ok.any(): continue
        S = np.array([w, h, w, h] if k % 2 == 0 else [h, w, h, w], float); J = np.where(ok)[0]; B = np.array([ve.girar_caja(tuple(c[j]), w, h, k) for j in J]) / S; E = np.array([[e[2], 1 - e[5], e[3], 1 - e[4]] for e in L]); x = np.maximum(0, np.minimum(B[:, None, 2], E[None, :, 2]) - np.maximum(B[:, None, 0], E[None, :, 0])) * np.maximum(0, np.minimum(B[:, None, 3], E[None, :, 3]) - np.maximum(B[:, None, 1], E[None, :, 1]))
        iou = x / (((B[:, 2] - B[:, 0]) * (B[:, 3] - B[:, 1]))[:, None] + ((E[:, 2] - E[:, 0]) * (E[:, 3] - E[:, 1]))[None] - x).clip(1e-9); s = np.array([e[1] for e in L])
        for f, nm in enumerate(FN):
            e = [i_ for i_, d in enumerate(L) if d[0] in FAM[nm]]
            if e: R[a, J, f] = (s[e] * np.clip((iou[:, e] - 0.2) / 0.4, 0, 1)).max(1); M[a, J, f] = (iou[:, e] * (s[e] > 0.3)).max(1)
    N = U.sum(0); T = []
    for j in range(n):
        m = U[:, j]; g = FN.index(gr[j]) if gr[j] in FN else 0
        if N[j] == 0: T.append([-1.0] * (6 + len(FN)) + [0.0]); continue      # no se ve en ninguna: no opina (con un número y no con un hueco: lo aprendido se guarda en árboles que no saben de huecos)
        r, q = R[m, j], M[m, j]; me = r.mean(0); ot = [f for f in range(7) if f != g]; T.append([me[g], me[ot].max(), me[g] - me[ot].max(), q[:, g].mean(), np.percentile(q[:, g], 75), float((r[:, g] > 0.25).mean())] + list(me) + [np.log1p(N[j])])
    return np.array(T, float)
