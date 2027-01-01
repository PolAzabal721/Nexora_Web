import sys, time, pickle, numpy as np
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
from habitaciones import habitacion
from mirada import rasgos, _t


def juego(n, semilla):
    r = np.random.default_rng(semilla); E, Y, C, K = [], [], [], []
    for i in range(n):
        A, X, te = habitacion(r); v = np.isfinite(X[..., 0]).any(1); te = te and bool(v[0]); A, X = A[v], X[v]; o = np.ones(len(A), bool); x, c = rasgos(X, 0 if te else None); o[0] &= not te; E.append(x[o]); Y.append(_t(A)[o]); C.append(c[o]); K += [i] * int(o.sum())
    return map(np.concatenate, (E, Y, C)), np.array(K)


if __name__ == "__main__":
    n = int(sys.argv[1]); t0 = time.time(); (E, Y, C), _ = juego(n, 1); (Ev, Yv, Cv), _ = juego(600, 999); print(len(E), "superficies en", n, "habitaciones", round(time.time() - t0), "s", flush=True)
    z = StandardScaler().fit(E); red = MLPRegressor(hidden_layer_sizes=(160, 160, 80), batch_size=512, learning_rate_init=1e-3, early_stopping=True, validation_fraction=.05, n_iter_no_change=6, max_iter=60, random_state=0).fit(z.transform(E), np.clip(Y, -3.5, 3.5) - np.clip(C, -4, 4)); Z = np.clip(Cv, -4, 4) + red.predict(z.transform(Ev)); pickle.dump((z, red), open(sys.argv[2], "wb"))
    Te = Cv.copy(); h = Ev[:, 15] > 0; Te[h, :2] = Ev[h, 12:14]                  # la regla de siempre: dividir por el techo, como si fuera blanco
    for k, P in (("tal cual en las fotos", Cv), ("dividir por el techo", Te), ("red", Z)): print(f"{k:24s} error de tono {np.median(np.abs(P - Yv)[:, :2].mean(1)):.3f}   de claridad {np.median(np.abs((P - Yv)[:, 2] - np.median((P - Yv)[:, 2]))):.3f}")
    print(round(time.time() - t0), "s")
