"""(2 ene 2027) Dos trozos del recorrido que enseñan lo mismo: se buscan puntos que estén en los dos, y como cada trozo ya sabe dónde está cada punto, tres bastan para saber cómo encajan. Vale si muchos puntos, de varias parejas de fotos, dicen lo mismo."""
import os
import numpy as np


def semejanza(B, A):
    """de B a A → (escala, giro, sitio)"""
    mb, ma = B.mean(0), A.mean(0); U, S, V = np.linalg.svd((A - ma).T @ (B - mb)); D = np.diag([1, 1, np.sign(np.linalg.det(U @ V))]); s = float(np.trace(np.diag(S) @ D) / max(((B - mb) ** 2).sum(), 1e-12)); Q = U @ D @ V; return s, Q, ma - s * Q @ mb


def consenso(A, B, par, tol, vueltas=3000, semilla=0):
    """A y B: el mismo punto en cada trozo; par: de qué pareja de fotos salió; tol: cuánto se puede apartar cada uno → (encaje, cuáles cuadran) o None. Se piden 30 puntos de 3 parejas, y que no haya otro encaje casi igual de bueno (un papel que se repite)"""
    n = len(A)
    if n < 30: return None
    az = np.random.default_rng(semilla)
    def buscar(ok):
        I = np.flatnonzero(ok); mejor, m = None, np.zeros(n, bool)
        if len(I) < 12: return mejor, m
        G = {}
        for i in I: G.setdefault(par[i], []).append(i)
        G = [g for g in G.values() if len(g) >= 4]
        if not G: return mejor, m
        pe = np.array([len(g) for g in G], float); pe /= pe.sum()
        for _ in range(vueltas):
            k = az.choice(G[az.choice(len(G), p=pe)], 3, replace=False)      # de una misma pareja de fotos: o están bien las tres o ninguna
            if np.linalg.norm(np.cross(A[k[1]] - A[k[0]], A[k[2]] - A[k[0]])) < 1e-4 * float(np.mean(tol)) or np.linalg.norm(B[k] - B[k].mean(0)) < 1e-9: continue
            s, Q, t = semejanza(B[k], A[k]); q = ok & (np.linalg.norm(s * B @ Q.T + t - A, axis=1) < tol)
            if q.sum() > m.sum(): mejor, m = (s, Q, t), q
        for _ in range(4):
            if m.sum() < 6: break
            T = semejanza(B[m], A[m]); q = ok & (np.linalg.norm(T[0] * B @ T[1].T + T[2] - A, axis=1) < tol)
            if q.sum() < m.sum(): break
            mejor, m = T, q
        return mejor, m
    T, m = buscar(np.ones(n, bool))
    if T is None or m.sum() < 30 or len(set(par[m].tolist())) < 3: return None
    _, m2 = buscar(~m)
    return None if m2.sum() > 0.5 * m.sum() else (T, m)


def claves(I, cuantas):
    return I if len(I) <= cuantas else [I[int(k)] for k in np.linspace(0, len(I) - 1, cuantas).round()]


def comunes(d, ids, N, M, a, b, parejas):
    """puntos que están en los dos trozos (o en dos momentos del mismo) → A, B, de qué pareja, tolerancia"""
    A, B, par, tol = [], [], [], []
    for n, (x, y) in enumerate(parejas):
        try: m = np.asarray(d.read_two_view_geometry(ids[x], ids[y]).inlier_matches)
        except Exception: continue
        if len(m) < 15: continue
        ia, ib = N[a][x], N[b][y]
        for u, v in m:
            pa, pb = ia.points2D[int(u)], ib.points2D[int(v)]
            if pa.has_point3D() and pb.has_point3D(): X = M[a].points3D[pa.point3D_id].xyz; A.append(X); B.append(M[b].points3D[pb.point3D_id].xyz); par.append(n); tol.append(0.02 * float(np.linalg.norm(X - ia.projection_center())))
    return np.array(A).reshape(-1, 3), np.array(B).reshape(-1, 3), np.array(par, int), np.array(tol)


def por_puntos(pc, db, M, sal, opciones, cuantas=70, buscar=True, vuelta=45):
    """M: los trozos tal como los da COLMAP → {(a, b): (duda, (escala, giro, sitio) de b a a)}, las parejas de fotos lejanas que son de fiar, las que no"""
    N = [{i.name: i for i in m.images.values() if i.has_pose} for m in M]; de = [claves(sorted(n), cuantas if k == 0 else max(25, cuantas // 2)) for k, n in enumerate(N)]; num = lambda x: int(x[1:6]); paso = {k: max(1, len(sorted(n)) and int(np.median(np.diff([num(x) for x in sorted(n)])) if len(n) > 1 else 1)) for k, n in enumerate(N)}
    L = {(a, b): [(x, y) for x in de[a] for y in de[b] if a != b or num(y) - num(x) > vuelta * paso[a]] for a in range(len(M)) for b in range(a, len(M))}; todas = [q for v in L.values() for q in v]
    if not todas: return {}, [], []
    if buscar: f = os.path.join(sal, "parejas.txt"); open(f, "w").write("\n".join(f"{x} {y}" for x, y in todas) + "\n"); p = pc.ImportedPairingOptions(); p.match_list_path = f; pc.match_image_pairs(db, matching_options=opciones, pairing_options=p, device=pc.Device.cpu)
    R, si, no = {}, [], []; d = pc.Database.open(db); ids = {i.name: i.image_id for i in d.read_all_images()}
    for (a, b), pa in L.items():
        A, B, par, tol = comunes(d, ids, N, M, a, b, pa); hay = len(A)
        if a == b:                                                            # dos pasadas por el mismo sitio: los puntos ya caen casi juntos (si no, es un dibujo que se repite en otra pared)
            for n in set(par.tolist()): q = par == n; (si if q.sum() >= 12 and np.median(np.linalg.norm(A[q] - B[q], axis=1) / tol[q]) < 12 else no).append(pa[n])
            continue
        k = np.random.default_rng(0).choice(hay, 6000, replace=False) if hay > 6000 else np.arange(hay); r = consenso(A[k], B[k], par[k], tol[k]) if hay >= 30 else None
        print(f"SOLO VIDEO trozos {a} y {b}: " + (f"{hay} puntos en común" + (f", cuadra el {100 * r[1].mean():.0f} %: se unen" if r else ", no se unen") if hay else "nada en común"), flush=True)
        if r: R[a, b] = (0.02 + 1.0 / float(r[1].sum()), r[0]); s, Q, t = r[0]; e = np.linalg.norm(s * B @ Q.T + t - A, axis=1) / tol
        for n in set(par.tolist()): q = par == n; (si if r and q.sum() >= 12 and np.median(e[q]) < 1.5 else no).append(pa[n])
    d.close(); con = {*si, *no}; return R, si, no + [q for q in todas if q not in con]


def de_una_vez(pc, db, D, sal, M, si, no, opciones):
    """con las parejas lejanas que son de fiar dentro (y las otras, fuera), el recorrido entero otra vez: las pasadas por el mismo sitio se atan y la casa no se tuerce → los trozos nuevos, o los de antes si no mejora"""
    if len(si) < 3: return M
    d = pc.Database.open(db); ids = {i.name: i.image_id for i in d.read_all_images()}
    for x, y in no:
        try: d.delete_inlier_matches(ids[x], ids[y])
        except AttributeError: d.delete_two_view_geometry(ids[x], ids[y])
        except Exception: pass
    d.close(); s = os.path.join(sal, "modelo2"); os.makedirs(s, exist_ok=True); R = sorted(pc.incremental_mapping(db, D, s, options=opciones).values(), key=lambda r: -r.num_reg_images()); a, b = (sum(r.num_reg_images() for r in q if r.num_reg_images() >= 12) for q in (M, R)); print(f"SOLO VIDEO de una vez, con {len(si)} parejas lejanas: trozos {[r.num_reg_images() for r in R]} (antes {[r.num_reg_images() for r in M]})", flush=True)
    q2 = lambda q: sum(r.num_reg_images() ** 2 for r in q); return R if R and R[0].num_reg_images() >= M[0].num_reg_images() * 0.98 and b >= 0.8 * a and q2(R) > q2(M) else M      # vale más una casa casi entera que otra con más fotos en más trozos
