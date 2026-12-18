import sys, re, json, os, subprocess, unicodedata, glob
M = sys.argv[1]; B = f'C:/Projetos/pc2026/trabalho/m{M}'
FOLD = {'06': '06 JUN', '07': '07 JUL', '08': '08 AGO', '09': '09 SET', '10': '10 OUT', '11': '11 NOV', '12': '12 DEZ'}[M]
SRC = f'G:/Meu Drive/EDF Parque das Aguas/PARAÍSO DAS AGUAS/Financeiro/PRESTAÇÃO DE CONTAS  2026/{FOLD}'
SKIP = re.compile(r'(?i)comprovantes|extrato|\.ofx$|\.xlsx?$|desktop\.ini|internet banking|^cta salario|conciliacao')
items = json.load(open(f'{B}/items.json')) if os.path.exists(f'{B}/items.json') else []
def norm(s): return unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().upper()
def dig(s): return ''.join(c for c in (s or '') if c.isdigit())
def money(s): return round(float(s.replace('.', '').replace(',', '.')), 2)
os.makedirs(f'{B}/txt', exist_ok=True)
def text(f):
    cache = f'{B}/txt/' + os.path.basename(f) + '.txt'
    if os.path.exists(cache): return open(cache).read()
    t = ''
    if f.lower().endswith('.pdf'):
        t = subprocess.run(['pdftotext', '-layout', '-l', '4', f, '-'], capture_output=True, text=True).stdout
    if len(t.strip()) < 80:
        imgs = []
        if f.lower().endswith('.pdf'):
            subprocess.run(['pdftoppm', '-l', '2', '-r', '200', '-gray', '-png', f, f'{B}/txt/ocr'], capture_output=True); imgs = sorted(glob.glob(f'{B}/txt/ocr*.png'))
        else: imgs = [f]
        for im in imgs:
            t += subprocess.run(['tesseract', im, '-', '--psm', '6'], capture_output=True, text=True).stdout
            if im.startswith(f'{B}/txt/ocr'): os.remove(im)
    open(cache, 'w').write(t); return t
STOP = set('LTDA EIRELI COMERCIO SERVICOS CONDOMINIO RESIDENCIAL PARQUE PARAISO AGUAS DAS DOS PAGAMENTO NOTA FISCAL RECIBO BOLETO PARC SOLICITACAO PAGAMENTO COMPRA EMPRESA SILVA SANTOS SOUZA OLIVEIRA MATERIAL'.split())
def toks(s): return {w for w in re.findall(r'[A-Z]{4,}', norm(s)) if w not in STOP}
docs = []
for fn in sorted(os.listdir(SRC)):
    if SKIP.search(fn): continue
    f = f'{SRC}/{fn}'; t = text(f); nt = norm(t)
    am = {money(x) for x in re.findall(r'\d{1,3}(?:\.\d{3})*,\d{2}', t + ' ' + fn)}
    mfn = re.match(r'^\s*([\d.]+(?:,\d\d)?)\s*-?\s', fn)
    if mfn:
        try: am.add(money(mfn.group(1)) if ',' in mfn.group(1) else float(mfn.group(1).replace('.', '')))
        except: pass
    docs.append(dict(fn=fn, f=f, am=am, dg=dig(t), tk=toks(t), ftk=toks(fn), n=len(t)))
def idscore(it, d):
    s = 0; cd = dig(it.get('docfav', ''))
    if len(cd) >= 8 and cd[:8] in d['dg']: s = 2
    elif len(cd) >= 6 and '*' in it.get('docfav', '') and cd in d['dg']: s = 2
    ft = toks(it['fav']) | toks(it.get('memo', ''))
    common = ft & d['tk']
    if len(common) >= 2 or any(len(w) >= 6 for w in common): s = max(s, 2)
    elif common or (ft & d['ftk']): s = max(s, 1)
    return s
def vscore(it, d):
    vs = {round(it['valor'], 2)}
    if it.get('docv'):
        try: vs.add(money(it['docv']))
        except: pass
    if it.get('juros'): vs.add(round(it['valor'] - it['juros'], 2))
    return 3 if vs & d['am'] else 0
cand = [i for i in items if i['tipo'] in ('PIX', 'BOLETO', 'TRIBUTO', 'CARTAO')]
assign = {}; unm = []; amb = []
for d in docs:
    sc = sorted(((vscore(i, d) + idscore(i, d), i['seq']) for i in cand), reverse=True)
    best = [s for s in sc if s[0] == sc[0][0]] if sc else []
    if not sc or sc[0][0] < 3: unm.append(d); continue
    if len(best) > 1 and sc[0][0] < 5:
        unm.append(d); amb.append((d['fn'], [s[1] for s in best][:6])); continue
    s, seq = sc[0]; it = next(i for i in items if i['seq'] == seq)
    assign.setdefault(seq, []).append((d, vscore(it, d) > 0, idscore(it, d)))
MAP = {}
for seq, lst in assign.items():
    it = next(i for i in items if i['seq'] == seq)
    files = [d['f'] for d, _, _ in lst]; desc = ' + '.join(re.sub(r'\.(pdf|PDF|jpg|jpeg|png)$', '', d['fn'])[:60] for d, _, _ in lst)
    weak = [d['fn'] for d, v, idc in lst if not (v and idc >= 2)]
    strong = len(weak) < len(lst)
    if strong and not weak: MAP[seq] = ('ok', files, desc, '')
    elif strong: MAP[seq] = ('ressalva', files, desc, 'Documento principal confere; anexo sem confirmação de valor/favorecido: ' + '; '.join(w[:40] for w in weak) + '. Validar.')
    elif any(v for _, v, _ in lst): MAP[seq] = ('ressalva', files, desc, 'Valor confere, mas o nome/CNPJ do favorecido não aparece no documento (associado pelo nome do arquivo ou só pelo valor). Validar.')
    else: MAP[seq] = ('ressalva', files, desc, 'Favorecido confere, mas o valor do documento difere do valor pago. Validar.')
UNMATCHED = [(d['fn'][:45], re.sub(r'\.(pdf|PDF|jpg)$', '', d['fn'])[:70], 'Sem lançamento correspondente identificado (%s)' % ('vários lançamentos possíveis' if any(a[0] == d['fn'] for a in amb) else 'valor/favorecido não localizados'), d['f']) for d in unm]
with open(f'{B}/support_map.py', 'w') as o:
    o.write('MAP = %r\nUNMATCHED = %r\n' % (MAP, UNMATCHED))
print(M, 'docs', len(docs), 'assigned items', len(MAP), 'ok', sum(1 for v in MAP.values() if v[0] == 'ok'), 'ressalva', sum(1 for v in MAP.values() if v[0] == 'ressalva'), 'unmatched', len(unm))
for seq, v in sorted(MAP.items()):
    it = next(i for i in items if i['seq'] == seq); print('  %03d %-8s %10.2f %-35s <- %s' % (seq, v[0], it['valor'], it['fav'][:35], v[2][:70]))
for d in unm: print('  UNM', d['fn'][:60], sorted(d['am'])[:6], d['n'])
# ---- transferências para a Conta Salário
SALX = {'06': ['EXTRATO SICOOB - CONTA SALÁRIOS.pdf'], '10': ['CTA SALARIO - Sicoob _ Internet banking.pdf', 'CTA SALARIO - Sicoob _ COMPROVANTES.pdf']}.get(M)
inter = [i for i in items if i['tipo'] == 'INTERNA']
if inter:
    big = max(inter, key=lambda i: i['valor'])
    for i in inter:
        if SALX:
            if i is big: MAP[i['seq']] = ('ressalva', [f'{SRC}/{x}' for x in SALX], 'Extrato da Conta Salário 526.710.139-7' + (' + comprovantes da conta' if len(SALX) > 1 else ''), 'Recurso transferido para a Conta Salário; extrato da conta anexado. Os pagamentos feitos a partir dela (folha, benefícios) precisam de holerites/recibos.')
            else: MAP[i['seq']] = ('ressalva', [], 'Extrato da Conta Salário (anexado no lanç. %03d)' % big['seq'], 'Recurso transferido para a Conta Salário; extrato anexado no lançamento %03d. Pagamentos feitos a partir dela precisam de holerites/recibos.' % big['seq'])
    with open(f'{B}/support_map.py', 'w') as o: o.write('MAP = %r\nUNMATCHED = %r\n' % (MAP, UNMATCHED))
    print('INTERNA', len(inter), 'extrato salario' if SALX else 'SEM extrato salario')
