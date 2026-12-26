"""(25 dic) Las máquinas de GitHub llevan Python 3.11 y aquí se trabaja con el 3.12: una línea que solo entendía el nuevo tiró una ronda entera de dibujos a los cuarenta minutos. Todo tiene que compilar con el de allí"""
import glob, os, shutil, subprocess
import pytest

AQUI = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); PY = next((p for p in ("/usr/bin/python3.11", shutil.which("python3.11"), "/usr/bin/python3.10", shutil.which("python3.10")) if p and os.path.exists(p)), None)


@pytest.mark.skipif(PY is None, reason="no hay un Python 3.11 en esta máquina")
def test_todo_compila_con_el_python_de_github():
    F = sorted(sum((glob.glob(os.path.join(AQUI, d, "*.py")) for d in ("", "banco", "banco/entreno", "pruebas")), [])); assert len(F) > 100
    c = "import sys\nfor f in sys.stdin.read().split('\\n'):\n    if not f: continue\n    try: compile(open(f, encoding='utf8').read(), f, 'exec')\n    except SyntaxError as e: print(f, e.lineno, e.msg)"
    r = subprocess.run([PY, "-c", c], input="\n".join(F), capture_output=True, text=True); assert r.returncode == 0 and not r.stdout.strip(), r.stdout + r.stderr
