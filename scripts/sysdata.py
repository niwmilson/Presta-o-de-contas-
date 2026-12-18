import json, subprocess, os, re
OUT = 'C:/Projetos/pc2026/sistema'
def brl(v): return 'R$ ' + f'{v:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
MONTHS = [('01', 'Janeiro', 'C:/Projetos/pc2026/trabalho/jan', 'C:/Projetos/pc2026/saida/01- COND. PARAISO DAS AGUAS - JANEIRO 2026.pdf', 'C:/Projetos/pc2026/trabalho/jan/data.json'),
          ('02', 'Fevereiro', 'C:/Projetos/pc2026/trabalho/m02', 'C:/Projetos/pc2026/saida/02- COND. PARAISO DAS AGUAS - FEVEREIRO 2026.pdf', 'C:/Projetos/pc2026/trabalho/m02/data.json'),
          ('03', 'Março', 'C:/Projetos/pc2026/trabalho/m03', 'C:/Projetos/pc2026/saida/03- COND. PARAISO DAS AGUAS - MARCO 2026.pdf', 'C:/Projetos/pc2026/trabalho/m03/data.json'),
          ('04', 'Abril', 'C:/Projetos/pc2026/trabalho/m04', 'C:/Projetos/pc2026/saida/04- COND. PARAISO DAS AGUAS - ABRIL 2026.pdf', 'C:/Projetos/pc2026/trabalho/m04/data.json'),
          ('05', 'Maio', 'C:/Projetos/pc2026/trabalho/m05', 'C:/Projetos/pc2026/saida/05- COND. PARAISO DAS AGUAS - MAIO 2026.pdf', 'C:/Projetos/pc2026/trabalho/m05/data.json')]
meta = []
for M, nome, W, pdf, dj in MONTHS:
    it = json.load(open(f'{W}/items_st.json')); pm = json.load(open(f'{W}/pm.json')); cash = json.load(open(f'{W}/cash.json'))
    D = json.load(open(dj)); ext = D['ext']
    sal_ant = D.get('sal_ant', -8.46 if M == '01' else None)
    os.makedirs(f'{OUT}/img/{M}', exist_ok=True)
    need = set()
    for k, (fp, sp) in pm.items(): need.add(fp); need.update(sp)
    need.add(cash['s7']); need.update(cash['cp'])
    # support pages for ref items (folha) already in pm of seq 15
    for p in sorted(need):
        dst = f'{OUT}/img/{M}/p{p:03d}.jpg'
        if not os.path.exists(dst):
            subprocess.run(['pdftoppm', '-f', str(p), '-l', str(p), '-r', '96', '-jpeg', '-jpegopt', 'quality=60', '-singlefile', pdf, dst[:-4]], stderr=subprocess.DEVNULL)
    img = lambda p: f'img/{M}/p{p:03d}.jpg'
    items = []
    for i in it:
        fp, sp = pm[str(i['seq'])]; docs = []
        if i['st'] in ('ok', 'ressalva') or (i['st'] == 'pendente' and sp):
            if i.get('ref'): docs = [{'l': 'Folha de pagamento 12/2025 (pág. %d de 2)' % (k + 1), 'i': img(p)} for k, p in enumerate(pm[str(i['ref'])][1])]
            else: docs = [{'l': (i.get('sdesc') or 'Documento') + (' (pág. %d de %d)' % (k + 1, len(sp)) if len(sp) > 1 else ''), 'i': img(p)} for k, p in enumerate(sp)]
        elif i['st'] == 'especie':
            docs = [{'l': 'Seção 7 – saques em espécie e aplicação do dinheiro', 'i': img(cash['s7'])}] + [{'l': d + ((' – ' + brl(v)) if v else ''), 'i': img(p)} for (d, v, n), p in zip(cash['cash_docs'], cash['cp'])]
        if i['st'] == 'pendente': mot = 'Sem documento de suporte. Documento exigido: ' + i['sup'] + '.'
        elif i['st'] == 'especie': mot = 'Saque em espécie de %s sem comprovação da aplicação do dinheiro.' % brl(i['valor']) if not cash['cash_docs'] else 'Saque em espécie de %s. Relação de aplicação apresentada é parcial (ver seção 7).' % brl(i['valor'])
        elif i['st'] == 'banco': mot = 'Débito do próprio SICOOB; o suporte é o extrato bancário.'
        else: mot = i.get('note') or ''
        if i['st'] == 'pendente' and i.get('note'): mot = i['note'] + ' ' + mot
        items.append({'n': i['seq'], 'd': i['data'], 'h': i['hora'] or '', 'f': i['fav'], 'c': i['docfav'] or '', 'v': i['valor'], 'k': i['cat'], 's': i['st'], 'm': mot, 'sd': i.get('sdesc') or '', 'x': i['sup'], 'p': fp, 'ci': img(fp), 'docs': docs})
    cr = round(sum(e['valor'] for e in ext if e['valor'] > 0), 2); sai = round(sum(i['valor'] for i in it), 2)
    json.dump({'m': M, 'items': items}, open(f'{OUT}/data/{M}.json', 'w'), ensure_ascii=False)
    meta.append({'m': M, 'nome': nome, 'ini': ext[0]['data'], 'fim': ext[-1]['data'], 'sa': sal_ant, 'ent': cr, 'sai': sai, 'sf': round(sal_ant + cr - sai, 2), 'n': len(items),
                 'pag': len(PdfReaderPages := []) or int(subprocess.run(['pdfinfo', pdf], capture_output=True, text=True).stdout.split('Pages:')[1].split()[0])})
    print(M, len(items), len(need), meta[-1]['sf'])
json.dump(meta, open(f'{OUT}/data/meses.json', 'w'), ensure_ascii=False)
