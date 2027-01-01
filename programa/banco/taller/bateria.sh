cd /home/claude/polazabal721/sv/programa; : > /home/claude/w/bateria.log
for f in ${PR:-pruebas/test_*.py}; do o=$(PYTHONWARNINGS=ignore nice /home/claude/w/ve/bin/python -m pytest -q -x --no-header -p no:cacheprovider $f 2>&1 | tail -4 | tr '\n' ' ' | cut -c1-400); echo "$f $o" >> /home/claude/w/bateria.log; done; echo FIN >> /home/claude/w/bateria.log
