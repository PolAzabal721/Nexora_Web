"""(26 dic) tres veces se ha quedado un import por poner (Image, CFG) y solo se notaba al llegar ahí, con la casa a medio hacer. pyflakes lo ve en un segundo."""
import glob, os, shutil, subprocess
import pytest

AQUI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
JUNTOS = ("modelos_", "calibrar", "constructor", "revelado")                              # los de Blender se cargan todos juntos con exec: comparten nombres


def test_no_falta_ningun_nombre():
    py = next((p for p in ("/usr/bin/python3", shutil.which("python3")) if p and subprocess.run([p, "-m", "pyflakes", "--version"], capture_output=True).returncode == 0), None)
    if py is None: pytest.skip("sin pyflakes")
    F = [f for f in glob.glob(os.path.join(AQUI, "*.py")) + glob.glob(os.path.join(AQUI, "banco", "*.py")) if not os.path.basename(f).startswith(JUNTOS) and "blender" not in os.path.basename(f)]
    r = subprocess.run([py, "-m", "pyflakes", *F], capture_output=True, text=True); L = [x for x in r.stdout.splitlines() if "undefined name" in x]; assert not L, "\n".join(L)
