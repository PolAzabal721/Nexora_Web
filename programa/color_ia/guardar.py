"""red entrenada (pickle) → npz que lee red.py"""
import pickle, sys, numpy as np
z, red = pickle.load(open(sys.argv[1], "rb"))
np.savez_compressed(sys.argv[2], media=z.mean_.astype("f4"), escala=z.scale_.astype("f4"), n=len(red.coefs_), **{f"w{i}": w.astype("f4") for i, w in enumerate(red.coefs_)}, **{f"b{i}": w.astype("f4") for i, w in enumerate(red.intercepts_)})
