"""(31 dic, Pol) el programa no se aprende casas: ningún número de casa en el código que decide (sí en las explicaciones) y nada de banco/ abierto al dibujar"""
import ast, glob, os, re

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_ningun_numero_de_casa_en_lo_que_decide():
    malos = []
    for f in sorted(glob.glob(os.path.join(AQUI, "*.py"))):
        a = ast.parse(open(f, encoding="utf8").read()); doc = {id(n.value) for n in ast.walk(a) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)}      # un texto suelto es una explicación
        for n in ast.walk(a):
            if isinstance(n, ast.Constant) and id(n) not in doc and re.search(r"(?<!\d)4[0-9]{7}(?!\d)", str(n.value) if isinstance(n.value, (int, str)) else ""): malos.append((os.path.basename(f), n.lineno, str(n.value)[:60]))
    assert not malos, malos


def test_al_dibujar_no_se_lee_lo_que_se_sabe_de_cada_casa():
    malos = []
    for f in sorted(glob.glob(os.path.join(AQUI, "*.py"))):
        a = ast.parse(open(f, encoding="utf8").read()); doc = {id(n.value) for n in ast.walk(a) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)}
        malos += [(os.path.basename(f), n.lineno) for n in ast.walk(a) if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in doc and re.search(r"fotos_fijas|notas_rondas|reparto\.json|lista_val|lista_dibujo", n.value)]
    assert not malos, malos
