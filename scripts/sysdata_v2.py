import json, subprocess, os, base64, glob, tempfile
OUT = 'C:/Projetos/pc2026/sistema'
def brl(v): return 'R$ ' + f'{v:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
NOMES = {'06': 'Junho', '07': 'Julho', '08': 'Agosto', '09': 'Setembro', '10': 'Outubro', '11': 'Novembro'}
PACK = 24
meta = [m for m in json.load(open(f'{OUT}/data/meses.json')) if m['m'] <= '05']
for M, nome in NOMES.items():
    W = f'C:/Projetos/pc2026/trabalho/m{M}'; pdf = 'C:/Projetos/pc2026/saida/%s- COND. PARAISO DAS AGUAS - %s 2026.pdf' % (M, nome.upper())
    it = json.load(open(f'{W}/items_st.json')); pm = json.load(open(f'{W}/pm.json')); D = json.load(open(f'{W}/data.json')); ext = D['ext']
    need = set()
    for k, (fp, sp) in pm.items(): need.add(fp); need.update(sp)
    need = sorted(need); idx = {p: n for n, p in enumerate(need)}
    td = tempfile.mkdtemp(); packs = {}
    for p in need:
        subprocess.run(['pdftoppm', '-f', str(p), '-l', str(p), '-r', '80', '-jpeg', '-jpegopt', 'quality=52', '-singlefile', pdf, f'{td}/p{p:03d}'], stderr=subprocess.DEVNULL)
        packs.setdefault(idx[p] // PACK, {})['p%03d' % p] = 'data:image/jpeg;base64,' + base64.b64encode(open(f'{td}/p{p:03d}.jpg', 'rb').read()).decode()
    os.makedirs(f'{OUT}/img/{M}', exist_ok=True)
    for f in glob.glob(f'{OUT}/img/{M}/*'): os.remove(f)
    for k, v in packs.items(): json.dump(v, open(f'{OUT}/img/{M}/k{k:02d}.json', 'w'))
    img = lambda p: 'pk:%s:%02d:p%03d' % (M, idx[p] // PACK, p)
    items = []
    for i in it:
        fp, sp = pm[str(i['seq'])]
        docs = [{'l': (i.get('sdesc') or 'Documento') + (' (pág. %d de %d)' % (k + 1, len(sp)) if len(sp) > 1 else ''), 'i': img(p)} for k, p in enumerate(sp)]
        if i['st'] == 'pendente': mot = ((i['note'] + ' ') if i.get('note') else '') + 'Sem documento de suporte. Documento exigido: ' + i['sup'] + '.'
        elif i['st'] == 'banco': mot = 'Débito do próprio SICOOB; o suporte é o extrato bancário.'
        else: mot = i.get('note') or ''
        if not ext and i['comp'] is not True: mot = 'Extrato do mês não apresentado. ' + mot
        items.append({'n': i['seq'], 'd': i['data'], 'h': i['hora'] or '', 'f': i['fav'], 'c': i['docfav'] or '', 'v': i['valor'], 'k': i['cat'], 's': i['st'], 'm': mot, 'sd': i.get('sdesc') or '', 'x': i['sup'], 'p': fp, 'ci': img(fp), 'docs': docs})
    json.dump({'m': M, 'items': items}, open(f'{OUT}/data/{M}.json', 'w'), ensure_ascii=False)
    sai = round(sum(i['valor'] for i in it), 2)
    if ext:
        cr = round(sum(e['valor'] for e in ext if e['valor'] > 0), 2); sa = D['sal_ant']; sf = round(sa + cr - sai, 2); ini, fim = ext[0]['data'], ext[-1]['data']; obs = ''
    else:
        cr = sa = sf = None; ini, fim = it[0]['data'], it[-1]['data']; obs = 'Extrato não apresentado – montado pelos comprovantes'
    inter = [i for i in it if i['tipo'] == 'INTERNA']
    if inter: obs = (obs + ' · ' if obs else '') + 'Transf. p/ Conta Salário: ' + brl(sum(i['valor'] for i in inter)) + ('' if any((i.get('sdesc') or '').startswith('Extrato da Conta Salário 526') for i in inter) else ' (extrato da conta salário ausente)')
    meta.append({'m': M, 'nome': nome, 'ini': ini, 'fim': fim, 'sa': sa, 'ent': cr, 'sai': sai, 'sf': sf, 'n': len(items), 'obs': obs,
                 'pag': int(subprocess.run(['pdfinfo', pdf], capture_output=True, text=True).stdout.split('Pages:')[1].split()[0])})
    print(M, len(items), len(need), 'packs', len(packs), sum(os.path.getsize(f) for f in glob.glob(f'{OUT}/img/{M}/*')) // 1024, 'KB', obs)
json.dump(meta, open(f'{OUT}/data/meses.json', 'w'), ensure_ascii=False)
