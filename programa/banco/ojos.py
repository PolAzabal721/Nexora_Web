# (25 dic) Lo que ve el segundo detector (menudo.py: D-FINE, 365 clases) en las casas de enseñar y de medir, para que el revisor lo tenga en cuenta al elegir muebles. Solo mira las fotos: ni nube, ni medidas, ni distancias, así que son
# un par de minutos por casa. Las fotos son las mismas 180 de desde_arkit.py, con el mismo nombre. Sale de las fotos de Apple: se guarda cifrado, como todo lo demás.
#   python banco/ojos.py <video:fold,video:fold…> <carpeta_salida> [cada cuántas fotos]
import sys, os, glob, json, time, traceback, zipfile, shutil, types
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); PROG = os.path.dirname(AQUI); sys.path[:0] = [PROG, AQUI]
from PIL import Image


def elegir(H, max_fotos=180):
    """las fotos y su giro, como desde_arkit.py → [(nº, archivo, R de la cámara ya girada)], giro"""
    from desde_arkit import rodrigues, ts_de
    T = []
    for l in open(os.path.join(H, "lowres_wide.traj")):
        v = [float(x) for x in l.split()]
        if len(v) == 7: T.append((v[0], rodrigues(np.array(v[1:4]))))
    TT = np.array([x[0] for x in T]); F = [f for f in sorted(glob.glob(os.path.join(H, "vga_wide", "*.png")), key=ts_de) if TT[0] <= ts_de(f) <= TT[-1]]
    if len(F) > max_fotos: F = [F[i] for i in np.linspace(0, len(F) - 1, max_fotos).round().astype(int)]
    G = {0: np.eye(3), 90: np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1.]]), 180: np.diag([-1, -1, 1.]), 270: np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.]])}; de = lambda f: T[int(np.argmin(np.abs(TT - ts_de(f))))][1]; vo = {g: 0 for g in G}
    for f in F[::10]: uc = de(f) @ np.array([0, 0, 1.0]); vo[min(G, key=lambda g: (G[g] @ uc)[1])] += 1
    g = max(vo, key=vo.get); return [(k, f, G[g] @ de(f)) for k, f in enumerate(F)], g


def casa(vid, fold, salida, cada=3):
    from nube import bajar, URL
    import menudo, verificador as ve, datos
    H = os.path.join(os.environ.get("RUNNER_TEMP", "/tmp"), "arkit", vid); t0 = time.time(); bajar(f"{URL}/{fold}/{vid}/lowres_wide.traj", os.path.join(H, "lowres_wide.traj"))
    if not os.path.isdir(os.path.join(H, "vga_wide")): z = os.path.join(H, "vga_wide.zip"); bajar(f"{URL}/{fold}/{vid}/vga_wide.zip", z); zipfile.ZipFile(z).extractall(H); os.remove(z)
    L, g = elegir(H); GI = {0: None, 90: Image.ROTATE_90, 180: Image.ROTATE_180, 270: Image.ROTATE_270}[g]; L = L[::cada]; Z = {}; t1 = time.time()
    for i in range(0, len(L), 6):
        S = []
        for k, f, R in L[i:i + 6]: im = Image.open(f).convert("RGB"); im = im if GI is None else im.transpose(GI); q = int(ve.giro(types.SimpleNamespace(R=R))); S.append((k, q, Image.fromarray(np.ascontiguousarray(np.rot90(np.asarray(im), q)))))
        for (k, q, _), v in zip(S, menudo.detectar([x[2] for x in S], 0.20, lote=6)): Z[str(k)] = dict(giro=q, ve=v)
    f = os.path.join(H, vid + ".json"); json.dump(Z, open(f, "w")); datos.cifrar(f, salida, vid); shutil.rmtree(H, ignore_errors=True); print(vid, len(Z), "fotos;", round(t1 - t0), "s de bajada,", round(time.time() - t1), "s de mirar", flush=True)


def main(casas, salida, cada=3):
    os.makedirs(salida, exist_ok=True); mal = []
    for q in casas.split(","):
        v, fo = q.split(":")
        try: casa(v, fo, salida, int(cada))
        except Exception: traceback.print_exc(); mal.append(v)
    json.dump(dict(mal=mal), open(os.path.join(salida, "mal_" + casas[:8] + ".json"), "w")); print("sin poder:", mal)


if __name__ == "__main__": main(*sys.argv[1:4])
