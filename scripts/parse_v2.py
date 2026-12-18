import sys, re, json, subprocess, os, openpyxl, hashlib
M = sys.argv[1]; B = f'C:/Projetos/pc2026/trabalho/m{M}'
def money(s): return float(s.replace('.', '').replace(',', '.'))
def val(v):
    if isinstance(v, (int, float)): return float(v)
    s = str(v).replace('\xa0', '').replace(' ', ''); neg = s.startswith('-'); s = s.strip('-')
    sign = s[-1]; num = money(s[:-1]) if sign in 'CD*' else money(s)
    return -num if neg or sign == 'D' else num
ext = []; sal_ant = None
if os.path.exists(f'{B}/src/extrato.xlsx'):
    ws = openpyxl.load_workbook(f'{B}/src/extrato.xlsx').active
    rows = list(ws.iter_rows(values_only=True)); five = rows[1] and len(rows[1]) >= 5 and rows[1][3] and 'INFORMA' in str(rows[1][3])
    for r in rows[2:]:
        if five: d, doc, h, info, v = r[:5]
        else: d, doc, h, v = r[:4]; info = None
        h = (h or '').strip()
        if h == 'SALDO ANTERIOR': sal_ant = val(v); continue
        if d and h and 'SALDO' not in h:
            det = [x.strip() for x in str(info).split('\n') if x.strip()] if info else []
            ext.append(dict(data=d, doc=str(doc or ''), hist=h, valor=val(v), det=det))
        elif (not d) and ext and h and not five: ext[-1]['det'].append(h)
    ext.reverse()
    for i, e in enumerate(ext): e['i'] = i
# ---- comprovantes (dedupe)
comp = []; seen = set()
def pages(pdf):
    n = int(subprocess.run(['pdfinfo', pdf], capture_output=True, text=True).stdout.split('Pages:')[1].split()[0])
    return [subprocess.run(['pdftotext', '-layout', '-f', str(p), '-l', str(p), pdf, '-'], capture_output=True, text=True).stdout for p in range(1, n + 1)]
def g(rx, t, k=1, d=''):
    m = re.search(rx, t); return m.group(k).strip() if m else d
for p, t in enumerate(pages(f'{B}/src/comp.pdf'), 1):
    c = {'pag': p}
    if 'PAGAMENTO PIX' in t:
        c['tipo'] = 'PIX'
        m = re.search(r'Destinat.rio\s*\n\s*Nome\s+(.+)\n\s*CPF/CNPJ\s+(\S+)', t); c['nome'], c['doc'] = (m.group(1).strip(), m.group(2)) if m else ('', '')
        m = re.search(r'Data do Pagamento\s+(\d\d/\d\d/\d{4}) (\d\d:\d\d)', t); c['data'], c['hora'] = m.group(1), m.group(2)
        c['valor'] = money(re.search(r'\n\s*Valor\s+R\$\s*([\d.,]+)', t).group(1))
        c['id'] = g(r'ID Transa..o\s+(\S+)', t); c['desc'] = g(r'Descri..o\s+(.+)', t)
    elif 'PAGAMENTO REJEITADO' in t: continue
    elif 'TRANSFER' in t and 'ENTRE CONTAS' in t:
        c['tipo'] = 'TRANSF'; c['id'] = g(r'agendamento:\s+(\d+)', t); c['data'] = g(r'lan.amento:\s+(\S+)', t); c['hora'] = ''
        c['valor'] = money(g(r'Valor:\s+R\$\s*([\d.,]+)', t)); c['nat'] = g(r'Natureza:\s+(.+)', t)
        m = re.search(r'Cr.dito:\s*\n\s*Cooperativa:\s+(.+)\n\s*Conta:\s+(\S+)\s*/\s*(.+)', t)
        c['cconta'], c['nome'] = (m.group(2), m.group(3).strip()) if m else ('', ''); c['doc'] = ''
        m = re.search(r'D.bito:\s*\n\s*Cooperativa:\s+(.+)\n\s*Conta:\s+(\S+)', t); c['dconta'] = m.group(2) if m else ''
    elif 'BOLETO' in t or 'CONV' in t or 'DARF' in t or 'TRIBUTO' in t:
        c['tipo'] = 'BOLETO' if 'BOLETO' in t else ('DARF' if 'DARF' in t else 'CONV')
        c['id'] = g(r'(?i)agendamento:\s+(\d+)', t); c['data'] = g(r'\n\s*Pagamento:\s+(\d\d/\d\d/\d{4})', t) or g(r'(?i)data (?:de|do) pagamento:\s+(\d\d/\d\d/\d{4})', t); c['hora'] = ''
        v = g(r'\n\s*Pago:\s+R\$\s*([\d.,]+)', t) or g(r'(?i)valor total:\s+R\$\s*([\d.,]+)', t) or g(r'(?i)valor(?: pago)?:\s+R\$\s*([\d.,]+)', t)
        c['valor'] = money(v) if v else None
        c['nome'] = g(r'Nome/Raz.o Social:\s+(.+)', t) or g(r'Conv.nio:\s+(.+)', t) or ('Receita Federal – DARF' if c['tipo'] == 'DARF' else '')
        c['doc'] = g(r'Benefici.rio:[\s\S]*?CPF/CNPJ:\s+(\S+)', t); c['venc'] = g(r'Vencimento:\s+(\S+)', t)
        jm = g(r'Juros/Multa:\s+R\$\s*([\d.,]+)', t); c['juros'] = money(jm) if jm else 0; c['obs'] = g(r'Observa..o:\s+(.+)', t)
        c['doc_v'] = g(r'\n\s*Documento:\s+R\$\s*([\d.,]+)', t)
    else:
        print('?? page', p, t[:300]); continue
    key = (c['tipo'], c['id'], c['valor']) if c['id'] else (c['tipo'], c['pag'])
    if key in seen: continue
    seen.add(key); comp.append(c)
json.dump({'ext': ext, 'sal_ant': sal_ant, 'comp': comp}, open(f'{B}/data.json', 'w'), ensure_ascii=False, indent=1)
from collections import Counter
if ext:
    cr = sum(e['valor'] for e in ext if e['valor'] > 0)
    print(M, ext[0]['data'], ext[-1]['data'], 'sal_ant', sal_ant, 'cred', round(cr, 2), 'deb', round(sum(e['valor'] for e in ext if e['valor'] < 0), 2), 'fim', round(sal_ant + sum(e['valor'] for e in ext), 2))
    print(Counter(e['hist'] for e in ext if e['valor'] < 0))
print('comp', len(comp), Counter(c['tipo'] for c in comp))
