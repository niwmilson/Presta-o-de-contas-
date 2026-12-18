"""Ajusta os caminhos absolutos dos scripts para esta máquina.
Uso:  python scripts/fix_paths.py "G:/Meu Drive/EDF Parque das Aguas/PARAÍSO DAS AGUAS/Financeiro/PRESTAÇÃO DE CONTAS  2026"
(o argumento é a pasta do Drive com as subpastas 01 JAN ... 12 DEZ). Rode uma vez, a partir da raiz do projeto."""
import sys, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
pasta = sys.argv[1].replace('\\', '/') if len(sys.argv) > 1 else str(root / 'pasta_drive')
T = str(root / 'trabalho').replace('\\', '/'); R = str(root).replace('\\', '/')
REP = [('/home/claude/jan/work', T + '/jan'), ('/home/claude/jan/out', R + '/saida'), ('/home/claude/m', T + '/m'),
       ('/home/claude/out', R + '/saida'), ('/home/claude/sys', R + '/sistema'), ('/mnt/user-data/uploads/PRESTAÇÃO DE CONTAS  2026', pasta)]
(root / 'saida').mkdir(exist_ok=True)
for f in (root / 'scripts').glob('*.py'):
    if f.name == 'fix_paths.py': continue
    s = f.read_text(encoding='utf-8'); o = s
    for a, b in REP: s = s.replace(a, b)
    if s != o: f.write_text(s, encoding='utf-8'); print('ajustado:', f.name)
print('Pronto. Pasta do Drive:', pasta)
