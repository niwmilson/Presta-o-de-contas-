import sys, re, json, datetime as dt
M = sys.argv[1]; B = f'C:/Projetos/pc2026/trabalho/m{M}'
D = json.load(open(f'{B}/data.json')); ext = D['ext']; comp = D['comp']
def d(s): return dt.datetime.strptime(s, '%d/%m/%Y')
def dig(s): return ''.join(c for c in s if c.isdigit())
def money(s): return float(s.replace('.', '').replace(',', '.'))
# refine OUTRO receipts
for c in comp:
    if c['tipo'] != 'OUTRO': continue
    t = c['raw']
    c['id'] = (re.search(r'(?i)agendamento:\s+(\d+)', t) or [None, ''])[1]
    v = re.search(r'\n\s*Pago:\s+R\$\s*([\d.,]+)', t) or re.search(r'(?i)valor total:\s+R\$\s*([\d.,]+)', t)
    c['valor'] = money(v.group(1)) if v else None
    m = re.search(r'\n\s*Pagamento:\s+(\d\d/\d\d/\d{4})', t) or re.search(r'(?i)data (?:de|do) pagamento:\s+(\d\d/\d\d/\d{4})', t)
    c['data'] = m.group(1) if m else ''
    if 'PAGAMENTO DARF' in t: c['sub'] = 'DARF'; c['nome'] = 'Receita Federal do Brasil – DARF'; c['doc'] = ''
    elif 'CONVÊNIO' in t or 'CONV' in c.get('titulo', ''):
        c['sub'] = 'CONV'; m = re.search(r'Convênio:\s+(.+)', t); c['nome'] = (m.group(1).strip() if m else 'Convênio') ; c['doc'] = ''
    else:
        c['sub'] = 'BOLETO'
        m = re.search(r'Realizado:\s+(\d\d/\d\d/\d{4}) às (\d\d:\d\d)', t); c['real'] = m.group(1) + ' ' + m.group(2) if m else ''
        m = re.search(r'Vencimento:\s+(\d\d/\d\d/\d{4})', t); c['venc'] = m.group(1) if m else ''
        jm = re.search(r'Juros/Multa:\s+R\$\s*([\d.,]+)', t); c['juros'] = money(jm.group(1)) if jm else 0
    lines = [l for l in t.splitlines() if l.strip()]
    c['top'] = 560 if c['tipo'] == 'PIX' or c.get('sub') == 'DARF' else 395
for c in comp:
    if c['tipo'] == 'PIX': c['top'] = 560
used = set(); items = []
pix_ext = [e for e in ext if e['hist'] == 'PIX EMITIDO OUTRA IF']
def sup_pix(nome, doc):
    n = nome.upper()
    if 'RECEITA FEDERAL' in n: return ('Tributo federal', 'Guia DARF/DCTFWeb com código de barras')
    if 'CEF MATRIZ' in n or 'CAIXA ECONOMICA FEDERAL' == n.strip(): return ('Encargo trabalhista', 'Guia do FGTS Digital (GFD)')
    if 'ADVOCACIA' in n or 'ADVOGADOS' in n: return ('Serviços jurídicos', 'NFS-e ou recibo de honorários + contrato')
    if re.search(r'\d{4}-\d\d$', doc) and ('/' in doc or ' 0' in doc) and '***' not in doc: return ('Fornecedor PJ', 'Nota fiscal (NFS-e/NF-e)')
    return ('Pessoa física', 'Recibo assinado (ou holerite, se empregado)')
for c in sorted([c for c in comp if c['tipo'] == 'PIX'], key=lambda c: (d(c['data']), c['hora'])):
    cd = dig(c['doc'])
    cands = [e for e in pix_ext if e['i'] not in used and abs(-e['valor'] - c['valor']) < 0.005 and d(e['data']) >= d(c['data'])]
    best = None
    for e in sorted(cands, key=lambda e: d(e['data'])):
        ed = dig(e['det'][1]) if len(e['det']) > 1 else ''
        if cd and ed and cd in ed: best = e; break
    if not best: best = min(cands, key=lambda e: d(e['data']))
    used.add(best['i'])
    doc = best['det'][1] if len(best['det']) > 1 else c['doc']
    cat, sup = sup_pix(c['nome'], doc)
    items.append(dict(ts=d(c['data']).isoformat()[:10] + 'T' + c['hora'], data=c['data'], hora=c['hora'], data_ext=best['data'], tipo='PIX', fav=c['nome'], docfav=doc, valor=c['valor'],
                      cat=cat, sup=sup, comp=True, idt=c['id'], cpag=c['pag'], top=560, extidx=best['i']))
byid = {c['id']: c for c in comp if c['tipo'] == 'OUTRO' and c['id']}
TAR = {'TARIFA ENVIO PIX', 'TARIFA COBRANÇA', 'SAQUE TERMINAL', 'DÉBITO PACOTE SERVIÇOS', 'DÉB.IOF', 'JUROS ADIANT.DEPOSITANTE'}
SUPB = {'EQUATORIAL': ('Energia elétrica', 'Fatura de energia (conta de luz)'), 'GAS DE ALAGOAS': ('Gás canalizado', 'Fatura de gás (Algás)'), 'HDI': ('Seguro predial', 'Apólice/boleto do seguro'), 'WEBE': ('Sistema/software', 'Nota fiscal de serviço (NFS-e)')}
for e in ext:
    if e['valor'] >= 0 or e['hist'] == 'PIX EMITIDO OUTRA IF': continue
    h = e['hist']
    base = dict(ts=d(e['data']).isoformat()[:10] + 'T23:59%03d' % e['i'], data=e['data'], hora='', data_ext=e['data'], valor=-e['valor'], docfav='', idt=e['doc'], extidx=e['i'])
    if h in TAR:
        nm = {'SAQUE TERMINAL': 'Tarifa de saque em terminal', 'DÉBITO PACOTE SERVIÇOS': 'Pacote de serviços bancários', 'DÉB.IOF': 'IOF', 'JUROS ADIANT.DEPOSITANTE': 'Juros s/ adiantamento a depositante (saldo negativo)'}.get(h, h.title())
        base.update(tipo='TARIFA', fav='SICOOB – ' + nm, cat='Tarifas e encargos bancários', sup='Próprio extrato bancário', comp=None)
    elif h.startswith('DEB.PARCELAS'):
        base.update(tipo='COTA', fav='SICOOB – Integralização de cota-capital', cat='Cota-capital cooperativa', sup='Próprio extrato bancário', comp=None)
    elif e['doc'] in byid:
        c = byid[e['doc']]; assert abs(c['valor'] - base['valor']) < 0.005, (c['pag'], c['valor'], base['valor'])
        if c['sub'] == 'BOLETO':
            cat, sup = ('Pagamento de boleto', 'Boleto + nota fiscal correspondente')
            for k, (ca, su) in SUPB.items():
                if k in c['nome']: cat, sup = ca, su
            base.update(tipo='BOLETO', fav=c['nome'], docfav=c['doc'], cat=cat, sup=sup, comp=True, cpag=c['pag'], top=c['top'], venc=c.get('venc', ''), juros=c.get('juros', 0))
        elif c['sub'] == 'DARF': base.update(tipo='TRIBUTO', fav=c['nome'], cat='Tributo federal', sup='DARF + apuração (DCTFWeb)', comp=True, cpag=c['pag'], top=c['top'])
        else: base.update(tipo='TRIBUTO', fav=c['nome'], cat='Tributo estadual (DAR/SEFAZ-AL)', sup='Guia DAR + documento que originou o débito', comp=True, cpag=c['pag'], top=c['top'])
    elif h.startswith('DÉB.TIT.COMPE'):
        base.update(tipo='BOLETO', fav='Beneficiário não identificado (sem comprovante)', cat='Pagamento de boleto', sup='Boleto + nota fiscal correspondente', comp=False)
    elif 'TRIBUTOS' in h or 'ORGÃOS GOV' in h:
        base.update(tipo='TRIBUTO', fav='Tributo (sem comprovante)', cat='Tributo', sup='Guia DARF/DAR', comp=False)
    elif 'SAQUE' in h:
        base.update(tipo='SAQUE', fav='Saque em espécie – Banco24Horas', cat='Saque em espécie', sup='Recibos/notas que comprovem a aplicação do numerário', comp=False)
    elif 'VISA' in h:
        loja = re.sub(r'\s{2,}.*', '', e['det'][0]).strip().title() if e['det'] else 'estabelecimento'
        base.update(tipo='CARTAO', fav=loja + ' (compra no débito)', cat='Compra com cartão de débito', sup='Cupom fiscal / nota fiscal', comp=False)
    elif 'RECARGA' in h:
        base.update(tipo='CARTAO', fav='Recarga de celular pré-paga', cat='Recarga de celular', sup='Identificação da linha e justificativa da despesa', comp=False)
    else: raise Exception(h)
    items.append(base)
assert not [c for c in comp if c['tipo'] == 'OUTRO' and c['id'] not in {i['idt'] for i in items}], 'unmatched receipts'
items.sort(key=lambda x: x['ts'])
for n, it in enumerate(items, 1): it['seq'] = n
json.dump(items, open(f'{B}/items.json', 'w'), ensure_ascii=False, indent=1)
from collections import Counter
print(M, len(items), round(sum(i['valor'] for i in items), 2), Counter(i['tipo'] for i in items), 'semcomp', sum(1 for i in items if i['comp'] is False))
