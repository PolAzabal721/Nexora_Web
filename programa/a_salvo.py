"""(29 dic) Que un paso roto no se lleve por delante a los que van detrás. En 47332769 una caja de mueble con el alto al revés paró el detalle a la mitad, y la casa se quedó sin suelo, sin paredes lisas y sin ventanas: parecido 35.
Cada paso suelto de la función (los «if», «for» y llamadas de su primer nivel) va dentro de su propio intento: si falla, se apunta en el diario y se sigue con el siguiente."""
import ast
import inspect
import textwrap
import traceback


def _fallo(t, linea, e):
    q = traceback.extract_tb(e.__traceback__)[-1]; t.log(f"PASO ROTO (línea {linea}): {type(e).__name__}: {e} · en {q.name}, {q.filename.replace(chr(92), '/').split('/')[-1]}:{q.lineno}")


def pasos(f):
    """la misma función, con cada paso de su primer nivel protegido. Su primer argumento es el trabajo (con .log)"""
    li, ini = inspect.getsourcelines(f); T = ast.parse(textwrap.dedent("".join(li))); fn = T.body[0]; fn.decorator_list = []; t = fn.args.args[0].arg; C = []
    for n in fn.body:
        doc = isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)
        if isinstance(n, (ast.If, ast.For, ast.Expr, ast.With)) and not doc and n is not fn.body[-1]:
            h = ast.parse(f"try: pass\nexcept Exception as e_paso_: _fallo_de_paso({t}, {n.lineno + ini - 1}, e_paso_)").body[0]
            for m in ast.walk(h):
                if hasattr(m, "lineno"): m.lineno = m.end_lineno = n.lineno; m.col_offset = m.end_col_offset = n.col_offset
            h.body = [n]; C.append(h)
        else: C.append(n)
    fn.body = C; ast.increment_lineno(T, ini - 1); G = f.__globals__; G["_fallo_de_paso"] = _fallo; L = {}; exec(compile(T, inspect.getsourcefile(f), "exec"), G, L); return L[f.__name__]
