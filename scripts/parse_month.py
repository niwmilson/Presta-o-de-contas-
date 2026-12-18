import sys, re, json, subprocess, openpyxl, datetime as dt
M = sys.argv[1]; B = f'C:/Projetos/pc2026/trabalho/m{M}'
def val(s):
    s = s.replace('\xa0', '').replace(' ', ''); neg = s.startswith('-'); s = s.strip('-'); sign = s[-1]
    num = float(s[:-1].replace('.', '').replace(',', '.')); return -num if neg or sign == 'D' else num
def money(s): return float(s.replace('.', '').replace(',', '.'))
ws = openpyxl.load_workbook(f'{B}/src/extrato.xlsx').active
rows = [r for r in ws.iter_rows(values_only=True)][2:]
ext = []; sal_ant = None
for r in rows:
    d, doc, h, v = r[:4]
    if h and 'SALDO ANTERIOR' == str(h).strip(): sal_ant = val(v)
    if d and d != '' and h and 'SALDO' not in h: ext.append(dict(data=d, doc=str(doc or ''), hist=h.strip(), valor=val(v), det=[]))
    elif d == '' and ext and h: ext[-1]['det'].append(h.strip())
ext.reverse()
for i, e in enumerate(ext): e['i'] = i
n = int(subprocess.run(['pdfinfo', f'{B}/src/comp.pdf'], capture_output=True, text=True).stdout.split('Pages:')[1].split()[0])
comp = []
for p in range(1, n + 1):
    t = subprocess.run(['pdftotext', '-layout', '-f', str(p), '-l', str(p), f'{B}/src/comp.pdf', '-'], capture_output=True, text=True).stdout
    c = {'pag': p, 'raw': t}
    if 'PAGAMENTO PIX' in t:
        c['tipo'] = 'PIX'
        m = re.search(r'Destinat.rio\s*\n\s*Nome\s+(.+)\n\s*CPF/CNPJ\s+(\S+)', t); c['nome'], c['doc'] = (m.group(1).strip(), m.group(2)) if m else ('', '')
        m = re.search(r'Institui..o/Banco\s+(.+)', t); c['inst'] = m.group(1).strip() if m else ''
        m = re.search(r'Data do Pagamento\s+(\d\d/\d\d/\d{4}) (\d\d:\d\d)', t); c['data'], c['hora'] = m.group(1), m.group(2)
        c['valor'] = money(re.search(r'\n\s*Valor\s+R\$\s*([\d.,]+)', t).group(1))
        c['id'] = re.search(r'ID Transa..o\s+(\S+)', t).group(1)
    else:
        c['tipo'] = 'OUTRO'
        m = re.search(r'agendamento:\s+(\d+)', t); c['id'] = m.group(1) if m else ''
        vals = re.findall(r'(?:Valor Pago|Valor pago|Valor Total|Valor do Pagamento|Valor Documento|Valor)\s*:?\s*R?\$?\s*([\d.]+,\d\d)', t); c['valor'] = money(vals[-1]) if vals else None
        m = re.search(r'Nome/Raz.o Social:\s+(.+)', t); c['nome'] = m.group(1).strip() if m else ''
        m = re.search(r'Benefici.rio:[\s\S]*?CPF/CNPJ:\s+(\S+)', t); c['doc'] = m.group(1) if m else ''
        m = re.search(r'(?:Data (?:do )?[Pp]agamento|Pago em|Data da transa..o)\s*:?\s*(\d\d/\d\d/\d{4})', t); c['data'] = m.group(1) if m else ''
        c['hora'] = ''
        c['titulo'] = ' '.join(l.strip() for l in t.splitlines() if 'COMPROVANTE' in l)
    comp.append(c)
json.dump({'ext': ext, 'sal_ant': sal_ant, 'comp': comp}, open(f'{B}/data.json', 'w'), ensure_ascii=False, indent=1)
deb = [e for e in ext if e['valor'] < 0]; cr = sum(e['valor'] for e in ext if e['valor'] > 0)
from collections import Counter
print(M, 'sal_ant', sal_ant, 'cred', round(cr, 2), 'deb', round(sum(e['valor'] for e in deb), 2), 'fim', round(sal_ant + sum(e['valor'] for e in ext), 2))
print(Counter(e['hist'] for e in deb))
print('comp', Counter(c['tipo'] for c in comp), 'pix sum', round(sum(c['valor'] for c in comp if c['tipo'] == 'PIX'), 2), 'pix ext', round(-sum(e['valor'] for e in deb if 'PIX' in e['hist']), 2))
for c in comp:
    if c['tipo'] == 'OUTRO': print('  OUTRO p%d id=%s v=%s d=%s nome=%s | %s' % (c['pag'], c['id'], c['valor'], c['data'], c['nome'][:40], c['titulo'][:80]))
