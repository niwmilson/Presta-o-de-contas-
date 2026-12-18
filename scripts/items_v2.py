import sys, re, json, datetime as dt
M = sys.argv[1]; B = f'C:/Projetos/pc2026/trabalho/m{M}'
D = json.load(open(f'{B}/data.json')); ext = D['ext']; comp = D['comp']
def d(s): return dt.datetime.strptime(s, '%d/%m/%Y')
def dig(s): return ''.join(c for c in (s or '') if c.isdigit())
CONTAS = {'5267101397': 'Conta Salário (526.710.139-7)', '5267106259': 'Conta Taxa Extra – 12 parcelas (526.710.625-9)', '552496': 'Conta Principal (55.249-6)'}
for c in comp: c['top'] = 560 if c['tipo'] == 'PIX' else (430 if c['tipo'] == 'TRANSF' else 395)
def sup_for(nome, doc):
    n = (nome or '').upper()
    if 'RECEITA FEDERAL' in n: return ('Tributo federal', 'Guia DARF/DCTFWeb')
    if 'CAIXA ECONOMICA' in n or 'CEF MATRIZ' in n: return ('Encargo trabalhista', 'Guia do FGTS Digital (GFD)')
    if 'EQUATORIAL' in n: return ('Energia elétrica', 'Fatura de energia (conta de luz)')
    if 'GAS DE ALAGOAS' in n or 'ALGAS' in n: return ('Gás canalizado', 'Fatura de gás (Algás)')
    if 'ADVOCACIA' in n or 'ADVOGADOS' in n: return ('Serviços jurídicos', 'NFS-e ou recibo de honorários + contrato')
    dd = dig(doc)
    if '/' in (doc or '') or (len(dd) >= 12 and '***' not in (doc or '')) or re.search(r'\d\d\.\d{3}\.\d{3} \d{4}', doc or ''): return ('Fornecedor PJ', 'Nota fiscal (NFS-e/NF-e)')
    return ('Pessoa física', 'Recibo assinado (ou holerite, se empregado)')
used = set(); items = []; ucomp = set()
def take(c): ucomp.add(id(c))
def ts(e, h=''): return d(e['data']).isoformat()[:10] + 'T' + (h or '23:59') + '%03d' % e['i']
pixc = [c for c in comp if c['tipo'] == 'PIX']
for e in ext:
    if e['valor'] >= 0: continue
    h = e['hist']; v = -e['valor']; det = e['det']
    base = dict(ts=ts(e), data=e['data'], hora='', data_ext=e['data'], valor=v, docfav='', idt=e['doc'], extidx=e['i'], memo='')
    if h in ('PIX EMITIDO OUTRA IF', 'TRANSF.REALIZADA PIX SICOOB'):
        edoc = next((x for x in det if re.search(r'\d{3}', x) and ('*' in x or re.search(r'\d\d\.\d{3}', x))), '')
        memo = det[-1] if det and det[-1] not in ('Pagamento Pix', 'Transferência Pix', edoc) and not det[-1].startswith('FAV') else ''
        if h.startswith('TRANSF'): memo = det[-1] if len(det) > 4 else ''
        ed = dig(edoc)
        c = next((c for c in comp if c['tipo'] == 'TRANSF' and c['id'] == e['doc'] and id(c) not in ucomp), None)
        if not c:
            cands = [c for c in pixc if id(c) not in ucomp and abs(c['valor'] - v) < 0.005 and d(c['data']) <= d(e['data'])]
            def sc(c):
                cd = dig(c['doc']); s = 0
                if cd and ed and cd in ed: s += 4
                if memo and c.get('desc') and c['desc'].strip().upper() == memo.strip().upper(): s += 3
                s -= (d(e['data']) - d(c['data'])).days * 0.1
                return s
            cands.sort(key=sc, reverse=True); c = cands[0] if cands and sc(cands[0]) > -1 else None
        if c:
            take(c); cat, sup = sup_for(c['nome'], edoc or c['doc'])
            base.update(ts=d(c['data']).isoformat()[:10] + 'T' + (c['hora'] or '23:59') + '%03d' % e['i'], data=c['data'], hora=c['hora'], tipo='PIX', fav=c['nome'], docfav=edoc or c['doc'],
                        cat=cat, sup=sup, comp=True, idt=c['id'], cpag=c['pag'], top=c['top'], memo=memo or c.get('desc', ''))
        else:
            fav = next((x[5:].strip() for x in det if x.startswith('FAV')), '') or 'Favorecido não identificado (sem comprovante)'
            cat, sup = sup_for(fav, edoc)
            base.update(tipo='PIX', fav=fav, docfav=edoc, cat=cat, sup=sup, comp=False, memo=memo)
    elif h in ('DÉB.TIT.COMPE EFETIVADO', 'DÉB.TÍTULO COBRANÇA'):
        c = next((c for c in comp if c['tipo'] != 'PIX' and c['id'] == e['doc'] and id(c) not in ucomp), None)
        memo = ' '.join(det)
        if c:
            take(c); cat, sup = sup_for(c['nome'], c['doc'])
            if cat in ('Fornecedor PJ', 'Pessoa física'): cat, sup = 'Pagamento de boleto', 'Boleto + nota fiscal correspondente'
            base.update(tipo='BOLETO', fav=c['nome'], docfav=c['doc'], cat=cat, sup=sup, comp=True, cpag=c['pag'], top=c['top'], venc=c.get('venc', ''), juros=c.get('juros', 0), memo=c.get('obs') or memo, docv=c.get('doc_v', ''))
        else:
            base.update(tipo='BOLETO', fav='Beneficiário não identificado (sem comprovante)', cat='Pagamento de boleto', sup='Boleto + nota fiscal + comprovante de pagamento', comp=False, memo=memo)
    elif h.startswith('DÉB.TRANSF.CONTAS'):
        c = next((c for c in comp if c['tipo'] == 'TRANSF' and c['id'] == e['doc'] and id(c) not in ucomp), None)
        memo = ' '.join(x for x in det if not x.startswith('FAV'))
        favx = next((x[5:].strip() for x in det if x.startswith('FAV')), '')
        if 'MESMA TITULARIDADE' in h:
            conta = CONTAS.get(dig(c['cconta']), 'Outra conta do condomínio (' + c['cconta'] + ')') if c else 'Outra conta do condomínio (conta de destino não identificada)'
            if c: take(c)
            base.update(tipo='INTERNA', fav='Transferência para ' + conta, docfav='CNPJ próprio', cat='Transferência entre contas do condomínio', comp=bool(c),
                        sup='Extrato da conta de destino + comprovantes dos pagamentos feitos a partir dela', conta=conta, memo=memo, **({'cpag': c['pag'], 'top': c['top']} if c else {}))
        else:
            if c: take(c)
            fav = (c['nome'] if c else favx) or 'Favorecido não identificado'
            cat, sup = sup_for(fav, '00/')
            base.update(tipo='PIX', fav=fav, docfav=(c['cconta'] if c else ''), cat=cat, sup=sup, comp=bool(c), memo=memo, **({'cpag': c['pag'], 'top': c['top']} if c else {}))
    elif h in ('TARIFA ENVIO PIX', 'TARIFA COBRANÇA', 'SAQUE TERMINAL', 'DÉBITO PACOTE SERVIÇOS', 'DÉB.IOF', 'JUROS ADIANT.DEPOSITANTE', 'EXTRATO MOVIMENTO (E)'):
        nm = {'SAQUE TERMINAL': 'Tarifa de saque em terminal', 'DÉBITO PACOTE SERVIÇOS': 'Pacote de serviços bancários', 'DÉB.IOF': 'IOF', 'JUROS ADIANT.DEPOSITANTE': 'Juros s/ adiantamento a depositante (saldo negativo)', 'EXTRATO MOVIMENTO (E)': 'Tarifa de extrato'}.get(h, h.title())
        base.update(tipo='TARIFA', fav='SICOOB – ' + nm, cat='Tarifas e encargos bancários', sup='Próprio extrato bancário', comp=None)
    elif h.startswith('DEB.PARCELAS'):
        base.update(tipo='COTA', fav='SICOOB – Integralização de cota-capital', cat='Cota-capital cooperativa', sup='Próprio extrato bancário', comp=None)
    elif 'SAQUE' in h:
        base.update(tipo='SAQUE', fav='Saque em espécie – Banco24Horas', cat='Saque em espécie', sup='Recibos/notas que comprovem a aplicação do numerário', comp=False)
    elif 'VISA' in h:
        loja = re.sub(r'\s{2,}.*', '', det[0]).strip().title() if det else 'estabelecimento'
        base.update(tipo='CARTAO', fav=loja + ' (compra no débito)', cat='Compra com cartão de débito', sup='Cupom fiscal / nota fiscal', comp=False)
    elif 'RECARGA' in h:
        base.update(tipo='CARTAO', fav='Recarga de celular pré-paga', cat='Recarga de celular', sup='Identificação da linha e justificativa da despesa', comp=False)
    elif 'TRIBUTOS' in h or 'GOV' in h or 'DARF' in h:
        c = next((c for c in comp if c['tipo'] != 'PIX' and c['id'] == e['doc'] and id(c) not in ucomp), None)
        if c: take(c)
        base.update(tipo='TRIBUTO', fav=(c['nome'] if c else 'Tributo (sem comprovante)'), cat='Tributo', sup='Guia DARF/DAR', comp=bool(c), **({'cpag': c['pag'], 'top': c['top']} if c else {}))
    else: raise Exception(h)
    items.append(base)
if not ext:
    for k, c in enumerate(comp):
        take(c); b = dict(ts=d(c['data']).isoformat()[:10] + 'T' + (c['hora'] or '23:59') + '%03d' % k, data=c['data'], hora=c['hora'], data_ext='—', valor=c['valor'], idt=c['id'], extidx=None, comp=True, cpag=c['pag'], top=c['top'], memo=c.get('desc') or c.get('obs', ''))
        if c['tipo'] == 'TRANSF' and dig(c['cconta']) in CONTAS:
            conta = CONTAS[dig(c['cconta'])]; b.update(tipo='INTERNA', fav='Transferência para ' + conta, docfav='CNPJ próprio', cat='Transferência entre contas do condomínio', sup='Extrato da conta de destino + comprovantes dos pagamentos feitos a partir dela', conta=conta)
        else:
            cat, sup = sup_for(c['nome'], c['doc'] or ('00/' if c['tipo'] == 'TRANSF' else ''))
            if c['tipo'] == 'BOLETO' and cat in ('Fornecedor PJ', 'Pessoa física'): cat, sup = 'Pagamento de boleto', 'Boleto + nota fiscal correspondente'
            b.update(tipo='BOLETO' if c['tipo'] == 'BOLETO' else 'PIX', fav=c['nome'] or 'Favorecido não identificado', docfav=c['doc'] or c.get('cconta', ''), cat=cat, sup=sup, venc=c.get('venc', ''), juros=c.get('juros', 0), docv=c.get('doc_v', ''))
        items.append(b)
items.sort(key=lambda x: x['ts'])
for n, it in enumerate(items, 1): it['seq'] = n
left = [c for c in comp if id(c) not in ucomp]
json.dump(items, open(f'{B}/items.json', 'w'), ensure_ascii=False, indent=1)
json.dump(left, open(f'{B}/comp_left.json', 'w'), ensure_ascii=False, indent=1)
from collections import Counter
print(M, len(items), round(sum(i['valor'] for i in items), 2), Counter(i['tipo'] for i in items), 'semcomp', sum(1 for i in items if i['comp'] is False), 'comp sobrando', len(left))
for c in left: print('   left p%d %s %s %s %s %s' % (c['pag'], c['tipo'], c['data'], c['valor'], c['nome'][:35], c.get('cconta', '')))
