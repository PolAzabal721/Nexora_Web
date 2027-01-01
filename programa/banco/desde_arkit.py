# Banco de casas en la nube (GitHub, sin GPU): prepara un trabajo a partir de una habitación de ARKitScenes
# usando las fotos, la posición del móvil y la profundidad que trae Apple, en lugar del COLMAP denso (que necesita GPU).
# Así se prueban las MEDIDAS y el RECONOCIMIENTO de muebles del programa (etapa_medidas y etapa_objetos tal cual).
# La escala la sigue poniendo el programa con su suposición de techo de 2,50 m: el comprobador dice si acertó (escala_real).
#   python banco/desde_arkit.py <carpeta_habitación> <id_trabajo> [max_fotos]
# Carpeta de la habitación: <vid>_3dod_annotation.json, lowres_wide.traj y las carpetas descomprimidas
# vga_wide/, vga_wide_intrinsics/, lowres_depth/, lowres_wide_intrinsics/
import sys, os, json, glob, math
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from comun import Trabajo


def rodrigues(a):
    th = np.linalg.norm(a)
    if th < 1e-9: return np.eye(3)
    k = a / th; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K


def r2q(R):
    w = math.sqrt(max(1e-12, 1 + R[0, 0] + R[1, 1] + R[2, 2])) / 2
    return (w, (R[2, 1] - R[1, 2]) / (4 * w), (R[0, 2] - R[2, 0]) / (4 * w), (R[1, 0] - R[0, 1]) / (4 * w))


def ts_de(ruta):
    return float(os.path.splitext(os.path.basename(ruta))[0].split("_")[-1])


def pincam(ruta):
    w, h, fx, fy, cx, cy = map(float, open(ruta).read().split())
    return int(w), int(h), fx, fy, cx, cy


def escribir_bin(ruta, D):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "wb") as f:
        f.write(f"{D.shape[1]}&{D.shape[0]}&1&".encode()); D.astype(np.float32).tofile(f)


def tramo_bueno(traj, rapido=5.0, salto=0.35):
    """(31 dic) cuando el iPad pierde el hilo y lo recupera, su posición salta: 1,6 m en una décima, en un baño (47430773), y el pasillo quedaba montado sobre el baño. Pasa en 7 de 123 casas, casi siempre en los primeros segundos.
    Nadie se mueve a más de 5 m/s: se parte por ahí y se queda el tramo más largo → (desde, hasta, cuántos saltos), en segundos del vídeo"""
    T = np.array([q[0] for q in traj]); C = np.array([-q[1].T @ q[2] for q in traj]); d = np.linalg.norm(np.diff(C, axis=0), axis=1); j = np.flatnonzero((d / np.maximum(np.diff(T), 0.05) > rapido) & (d > salto))
    if not len(j): return float(T[0]), float(T[-1]), 0
    i = np.r_[0, j + 1]; f = np.r_[j, len(T) - 1]; k = int(np.argmax(T[f] - T[i])); return float(T[i[k]]), float(T[f[k]]), len(j)


def entero(v):
    """los puntos que tienen distancia a los cuatro lados"""
    o = v.copy(); o[1:] &= v[:-1]; o[:-1] &= v[1:]; o[:, 1:] &= v[:, :-1]; o[:, :-1] &= v[:, 1:]; return o


def main(H, tid, max_fotos=180):
    t = Trabajo(tid)
    traj = []
    for l in open(os.path.join(H, "lowres_wide.traj")):
        v = [float(x) for x in l.split()]
        if len(v) == 7: traj.append((v[0], rodrigues(np.array(v[1:4])), np.array(v[4:7])))   # mundo -> cámara (convención de visión)
    TT = np.array([x[0] for x in traj])
    fotos = sorted(glob.glob(os.path.join(H, "vga_wide", "*.png")), key=ts_de)
    fotos = [f for f in fotos if TT[0] <= ts_de(f) <= TT[-1]]
    if len(fotos) > max_fotos: fotos = [fotos[i] for i in np.linspace(0, len(fotos) - 1, max_fotos).round().astype(int)]
    d0, d1, ns = tramo_bueno(traj); buenas = [d0 - 0.02 <= ts_de(f) <= d1 + 0.02 for f in fotos]
    if ns: print(f"la posición salta {ns} veces: valen {sum(buenas)} de {len(fotos)} fotos, de {d0 - TT[0]:.1f} a {d1 - TT[0]:.1f} s", flush=True)
    if sum(buenas) < 40: buenas = [True] * len(fotos)
    profs = sorted(glob.glob(os.path.join(H, "lowres_depth", "*.png")), key=ts_de); TP = np.array([ts_de(p) for p in profs])
    dintr = {os.path.basename(p).rsplit(".", 1)[0]: p for p in glob.glob(os.path.join(H, "lowres_wide_intrinsics", "*.pincam"))}
    vintr = {os.path.basename(p).rsplit(".", 1)[0]: p for p in glob.glob(os.path.join(H, "vga_wide_intrinsics", "*.pincam"))}
    # Apple guarda las fotos tal como sale el sensor: si el iPad iba en vertical salen tumbadas. Se enderezan (como hace
    # el móvil de un cliente con los metadatos de giro), girando también la cámara para que todo siga cuadrando.
    GIROS = {0: np.eye(3), 90: np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1.]]), 180: np.diag([-1, -1, 1.]), 270: np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.]])}
    votos = {g_: 0 for g_ in GIROS}
    for f in fotos[::10]:
        R0 = traj[int(np.argmin(np.abs(TT - ts_de(f))))][1]; uc = R0 @ np.array([0, 0, 1.0])   # «arriba» del mundo de Apple (z) visto desde la cámara
        votos[min(GIROS, key=lambda g_: (GIROS[g_] @ uc)[1])] += 1
    giro = max(votos, key=votos.get); M = GIROS[giro]
    PIL_GIRO = {0: None, 90: Image.ROTATE_90, 180: Image.ROTATE_180, 270: Image.ROTATE_270}[giro]
    print("giro de las fotos", giro, votos, flush=True)

    def girar_k(w, h, fx, fy, cx, cy):
        if giro == 0: return w, h, fx, fy, cx, cy
        if giro == 180: return w, h, fx, fy, w - cx, h - cy
        if giro == 90: return h, w, fy, fx, cy, w - cx
        return h, w, fy, fx, h - cy, cx

    def girar_img(im):
        return im if PIL_GIRO is None else im.transpose(PIL_GIRO)
    dfotos = t.ruta("fotos", "v00"); os.makedirs(dfotos, exist_ok=True)
    txt = t.ruta("colmap", "txt"); dense = t.ruta("colmap", "dense"); os.makedirs(txt, exist_ok=True)
    lin_cam, lin_img, tiempos, P_, C_, N_ = [], [], {}, [], [], []
    for k, f in enumerate(fotos):
        if not buenas[k]: continue                                            # (la numeración de las demás no cambia: las fotos fijas siguen siendo las mismas)
        ts = ts_de(f); i = int(np.argmin(np.abs(TT - ts))); _, R, tv = traj[i]
        base = os.path.basename(f).rsplit(".", 1)[0]
        if base not in vintr: continue
        w0, h0, fx0, fy0, cx0, cy0 = pincam(vintr[base])
        w, h, fx, fy, cx, cy = girar_k(w0, h0, fx0, fy0, cx0, cy0)
        Rg, tg = M @ R, M @ tv   # cámara girada igual que la foto
        nombre = "v%02d_%04d.jpg" % (0, k); rel = f"v00/{nombre}"
        girar_img(Image.open(f).convert("RGB")).save(os.path.join(dfotos, nombre), quality=92)
        cid = len(lin_cam) + 1; lin_cam.append(f"{cid} PINHOLE {w} {h} {fx} {fy} {cx} {cy}")
        q = r2q(Rg); lin_img.append(f"{len(lin_img) // 2 + 1} {q[0]} {q[1]} {q[2]} {q[3]} {tg[0]} {tg[1]} {tg[2]} {cid} {rel}"); lin_img.append("")
        tiempos[rel] = ts - TT[0]
        # profundidad de Apple (misma cámara gran angular, otra resolución) -> mapa como los de COLMAP + puntos para la nube
        j = int(np.argmin(np.abs(TP - ts)))
        if abs(TP[j] - ts) > 0.06: continue
        D = np.asarray(Image.open(profs[j])).astype(np.float32) / 1000.0
        db = os.path.basename(profs[j]).rsplit(".", 1)[0]
        dw, dh, dfx, dfy, dcx, dcy = pincam(dintr[db]) if db in dintr else (D.shape[1], D.shape[0], fx0 * D.shape[1] / w0, fy0 * D.shape[0] / h0, cx0 * D.shape[1] / w0, cy0 * D.shape[0] / h0)
        escribir_bin(os.path.join(dense, "stereo", "depth_maps", rel + ".geometric.bin"), np.asarray(girar_img(Image.fromarray(D)).resize((w, h), Image.NEAREST)))
        if k % 3: continue
        vv, uu = np.mgrid[0:D.shape[0]:2, 0:D.shape[1]:2]; z = D[vv, uu]; ok = (z > 0.2) & (z < 8)
        Xc = np.stack([(uu - dcx) / dfx * z, (vv - dcy) / dfy * z, z], -1)
        # normales por diferencias finitas en la propia rejilla
        gx = np.gradient(Xc, axis=1); gy = np.gradient(Xc, axis=0); n = np.cross(gx, gy)
        n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9; n[n[..., 2] > 0] *= -1   # que miren hacia la cámara
        ok = ok & entero(z > 0) & (np.linalg.norm(n, axis=-1) > 0.5)           # (2 ene) al lado de un hueco la superficie no mira a ningún sitio, y esa «normal» vacía se tomaba por la vertical de la casa
        im = np.asarray(Image.open(f).convert("RGB").resize((D.shape[1], D.shape[0])))[vv, uu]
        Xw = (Xc[ok] - tv) @ R; Nw = n[ok] @ R
        P_.append(Xw); N_.append(Nw); C_.append(im[ok])
    open(os.path.join(txt, "cameras.txt"), "w").write("\n".join(lin_cam) + "\n")
    open(os.path.join(txt, "images.txt"), "w").write("\n".join(lin_img) + "\n")
    P = np.concatenate(P_); N = np.concatenate(N_); C = np.concatenate(C_)
    # aligerar la nube a una rejilla de 1 cm
    _, u = np.unique(np.floor(P / 0.01).astype(np.int64), axis=0, return_index=True); P, N, C = P[u], N[u], C[u]
    os.makedirs(os.path.join(dense), exist_ok=True); ply = os.path.join(dense, "fused.ply")
    dt = np.dtype([("x", "<f4"), ("y", "<f4"), ("z", "<f4"), ("nx", "<f4"), ("ny", "<f4"), ("nz", "<f4"), ("red", "u1"), ("green", "u1"), ("blue", "u1")])
    a = np.empty(len(P), dt)
    for k_, v_ in zip(("x", "y", "z"), P.T): a[k_] = v_
    for k_, v_ in zip(("nx", "ny", "nz"), N.T): a[k_] = v_
    for k_, v_ in zip(("red", "green", "blue"), C.T): a[k_] = v_
    with open(ply, "wb") as f:
        f.write(("ply\nformat binary_little_endian 1.0\nelement vertex %d\n" % len(P) +
                 "".join(f"property float {k_}\n" for k_ in ("x", "y", "z", "nx", "ny", "nz")) +
                 "".join(f"property uchar {k_}\n" for k_ in ("red", "green", "blue")) + "end_header\n").encode())
        f.write(a.tobytes())
    json.dump(tiempos, open(t.ruta("tiempos_v00.json"), "w"))
    t.escribir("colmap.json", {"txt": txt, "fused": ply, "dense": dense, "imagenes": sum(buenas), "total": len(fotos), "origen": "arkit"})
    t.guardar_estado(nombre=f"Banco ARKit {tid}", altura_techo=2.5)
    print("PREPARADO", tid, len(fotos), "fotos", len(P), "puntos", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 180)
