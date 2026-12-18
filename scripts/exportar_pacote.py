"""Gera o pacote de dados consolidados do cliente para a plataforma no Lovable.
Uso:  python scripts/exportar_pacote.py "<pasta PRESTAÇÃO DE CONTAS  2026 no Drive>"
Saída: saida/pacote-lovable/ (dados/*.json + arquivos/) e saida/NBN-Paraiso-2026-pacote.zip
O formato segue lovable/08-importar-pacote.md (chaves naturais: mes + seq)."""
import sys, os, re, json, shutil, hashlib, zipfile, datetime as dt, ast
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DRIVE = sys.argv[1] if len(sys.argv) > 1 else r'G:\Meu Drive\EDF Parque das Aguas\PARAÍSO DAS AGUAS\Financeiro\PRESTAÇÃO DE CONTAS  2026'
OUT = os.path.join(ROOT, 'saida', 'pacote-lovable'); DADOS = os.path.join(OUT, 'dados'); ARQ = os.path.join(OUT, 'arquivos')
ANO = 2026
FOLD = {1: '01 JAN', 2: '02 FEV', 3: '03 MAR', 4: '04 ABR', 5: '05 MAIO', 6: '06 JUN', 7: '07 JUL', 8: '08 AGO', 9: '09 SET', 10: '10 OUT', 11: '11 NOV', 12: '12 DEZ'}
MESES = range(1, 12)
CONTA_PRI = '55.249-6'

def jload(p): return json.load(open(p, encoding='utf-8'))
def iso(d):
    if not d or d in ('—', '-'): return None
    try: return dt.datetime.strptime(d.strip()[:10], '%d/%m/%Y').date().isoformat()
    except ValueError: return None
def money(s):
    if s in (None, ''): return None
    if isinstance(s, (int, float)): return round(float(s), 2)
    s = re.sub(r'[^\d,.-]', '', str(s))
    return round(float(s.replace('.', '').replace(',', '.')), 2) if s else None
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
def wdir(p): os.makedirs(p, exist_ok=True); return p
def mdir(m): return os.path.join(ROOT, 'trabalho', 'jan' if m == 1 else 'm%02d' % m)

if os.path.exists(OUT): shutil.rmtree(OUT)
wdir(DADOS); wdir(ARQ)

# ---------------- arquivos (origem + pasta do Drive) ----------------
arquivos = []          # registros
by_path = {}           # caminho absoluto (normalizado) -> caminho no pacote
def norm_path(p): return os.path.normcase(os.path.normpath(p.replace('/', os.sep)))
def add_file(src, mes, sub, tipo, conta=None, obs=None):
    dst_rel = '/'.join(['arquivos', '%02d' % mes if mes else 'ano', sub, os.path.basename(src)])
    dst = os.path.join(OUT, *dst_rel.split('/'))
    wdir(os.path.dirname(dst)); shutil.copy2(src, dst)
    rec = dict(mes=mes, caminho=dst_rel, nome_original=os.path.basename(src), tipo=tipo, conta=conta, sha256=sha(dst), bytes=os.path.getsize(dst), observacao=obs)
    arquivos.append(rec); by_path[norm_path(src)] = dst_rel; return dst_rel

def tipo_drive(fn):
    f = fn.lower()
    if f.endswith('.xlsx') or f.endswith('.xls'): return 'extrato_xlsx'
    if f.endswith('.ofx'): return 'outro'
    if 'comprovante' in f: return 'comprovantes_pdf'
    if re.search(r'^sicoob \d{6}|internet banking|extrato', f): return 'extrato_pdf'
    if f == 'desktop.ini': return None
    return 'suporte'
def conta_drive(fn):
    f = fn.upper()
    if f.startswith('CTA SALARIO') or 'CONTA SAL' in f: return '526.710.139-7'
    if 'CAPITAL' in f: return 'capital'
    if 'TAXA EXTRA' in f: return '526.710.625-9'
    return CONTA_PRI if tipo_drive(fn) != 'suporte' else None

ORIGEM = {}  # mes -> {'extrato_xlsx','extrato_pdf','comprovantes_pdf','pix_pdf'}
for m in list(MESES):
    src = os.path.join(mdir(m), 'src'); o = {}
    for fn, tp in [('extrato.xlsx', 'extrato_xlsx'), ('sicoob.pdf', 'extrato_pdf'), ('comp.pdf', 'comprovantes_pdf'), ('pix.pdf', 'comprovantes_pdf')]:
        p = os.path.join(src, fn)
        if not os.path.exists(p): continue
        obs = None
        if fn == 'sicoob.pdf' and m in (6,): obs = 'Transcrição do extrato gerada a partir do .xlsx (não há PDF do banco).'
        if fn == 'sicoob.pdf' and m in (9, 11): obs = 'Página de aviso: extrato não apresentado.'
        if fn == 'pix.pdf': obs = 'Comprovantes PIX de janeiro (arquivo separado).'
        o[fn] = add_file(p, m, 'origem', tp, CONTA_PRI, obs)
    ORIGEM[m] = o
for m in range(1, 13):
    d = os.path.join(DRIVE, FOLD[m])
    if not os.path.isdir(d): continue
    for r, _, fs in os.walk(d):
        for fn in sorted(fs):
            tp = tipo_drive(fn)
            if tp is None: continue
            add_file(os.path.join(r, fn), m, 'pasta', tp, conta_drive(fn))

# ---------------- competências, movimentos, comprovantes, lançamentos ----------------
META = {int(x['m']): x for x in jload(os.path.join(ROOT, 'sistema', 'data', 'meses.json'))}
competencias, movimentos, comprovantes, lancamentos, docs_lanc, sem_par, saques = [], [], [], [], [], [], []
problemas = []

def load_support(m):
    p = os.path.join(ROOT, 'scripts', 'support_map.py') if m == 1 else os.path.join(mdir(m), 'support_map.py')
    if not os.path.exists(p): return {}, [], [], []
    ns = {}; exec(open(p, encoding='utf-8').read(), ns)
    return ns.get('MAP', {}), ns.get('UNMATCHED', []), ns.get('CASH_DOCS', []), ns.get('CASH_LIST', [])

for m in MESES:
    B = mdir(m); meta = META[m]
    D = jload(os.path.join(B, 'data.json')); ext = D.get('ext') or []
    if m == 1:
        ext = [dict(e, i=k) for k, e in enumerate(ext)]
    items = jload(os.path.join(B, 'items.json'))
    sysd = {x['n']: x for x in jload(os.path.join(ROOT, 'sistema', 'data', '%02d.json' % m))['items']}
    MAP, UNM, CASH_DOCS, CASH_LIST = load_support(m)
    sem_extrato = m in (9, 11)
    # movimentos
    for e in ext:
        movimentos.append(dict(mes=m, idx=e['i'], data=iso(e['data']), documento=str(e.get('doc') or ''), historico=e['hist'], valor=round(e['valor'], 2), detalhes=e.get('det') or []))
    # conferência de saldo
    ctl = None
    if ext and meta.get('sa') is not None:
        calc = round(meta['sa'] + sum(e['valor'] for e in ext), 2)
        ctl = dict(saldo_anterior=meta['sa'], soma_movimentos=round(sum(e['valor'] for e in ext), 2), saldo_final_calculado=calc, saldo_final_banco=meta['sf'], fecha=abs(calc - meta['sf']) < 0.005)
        if not ctl['fecha']: problemas.append('Mês %02d: saldo calculado %.2f ≠ %.2f' % (m, calc, meta['sf']))
    competencias.append(dict(conta=CONTA_PRI, ano=ANO, mes=m, status='em_conferencia', sem_extrato=sem_extrato,
                             data_ini=iso(meta['ini']), data_fim=iso(meta['fim']), saldo_anterior=meta.get('sa'), total_entradas=meta.get('ent'),
                             total_saidas=meta['sai'], saldo_final=meta.get('sf'), conciliado=bool(ctl and ctl['fecha']), observacao=meta.get('obs'),
                             paginas_caderno_anterior=meta.get('pag'), conferencia_saldo=ctl))
    # comprovantes
    comp_file = ORIGEM[m].get('comp.pdf'); idmap = {}; pagmap = {}
    if m == 1:
        for c in D.get('pix', []):
            dh = c.get('dh', '')
            rec = dict(mes=m, arquivo=ORIGEM[m].get('pix.pdf'), pagina=c['pag'], tipo='PIX', identificador=c.get('id'), data=iso(dh), hora=dh[11:16] or None,
                       valor=money(c.get('valor')), nome=c.get('nome'), doc=None, descricao=(c.get('desc') if c.get('desc') not in ('-', '') else None))
            comprovantes.append(rec); idmap[c.get('id')] = rec; pagmap[('pix', c['pag'])] = rec
        for c in jload(os.path.join(B, 'comp.json')):
            t = (c.get('title') or '').upper()
            tp = 'PIX' if 'PIX' in t else ('TRANSF' if 'TRANSF' in t else ('DARF' if 'DARF' in t else ('BOLETO' if 'BOLETO' in t or 'TÍTULO' in t or 'TITULO' in t else 'CONV')))
            rec = dict(mes=m, arquivo=comp_file, pagina=c['pag'], tipo=tp, identificador=c.get('id') or c.get('ag'), valor=money(c.get('val')), nome=c.get('benef'), doc=c.get('benef_doc'))
            comprovantes.append(rec); idmap.setdefault(rec['identificador'], rec); pagmap[('comp', c['pag'])] = rec
    else:
        for c in D.get('comp', []):
            rec = dict(mes=m, arquivo=comp_file, pagina=c['pag'], tipo=c.get('tipo'), identificador=c.get('id'), data=iso(c.get('data')), hora=c.get('hora') or None,
                       valor=money(c.get('valor')), nome=c.get('nome'), doc=c.get('doc'), descricao=c.get('desc'), vencimento=c.get('venc'), juros=money(c.get('juros')) or 0,
                       valor_documento=c.get('doc_v'), conta_credito=c.get('cconta'), conta_debito=c.get('dconta'), natureza=c.get('nat'), observacao=c.get('obs'))
            comprovantes.append(rec); idmap.setdefault(rec['identificador'], rec); pagmap[('comp', c['pag'])] = rec
    # lançamentos
    for it in items:
        n = it['seq']; s = sysd.get(n, {})
        cp = None
        if it.get('pix_pag'): cp = pagmap.get(('pix', it['pix_pag']))
        elif it.get('cpag'): cp = pagmap.get(('comp', it['cpag']))
        if not cp and it.get('idt') and it['idt'] in idmap: cp = idmap[it['idt']]
        if it.get('comp') is True and not cp: problemas.append('Mês %02d lanç. %03d: comprovante marcado mas não localizado' % (m, n))
        st = s.get('s') or 'pendente'
        lancamentos.append(dict(mes=m, seq=n, ordem=it.get('ts'), data_pagamento=iso(it['data']), hora=it.get('hora') or None, data_extrato=iso(it.get('data_ext')),
                                valor=round(it['valor'], 2), tipo=it['tipo'], favorecido=it['fav'], doc_favorecido=it.get('docfav') or None,
                                categoria=it['cat'], suporte_exigido=it['sup'], identificador=it.get('idt') or None, memo=it.get('memo') or it.get('obs') or None,
                                vencimento=it.get('venc') or None, juros=it.get('juros') or 0, valor_documento=it.get('docv') or None, conta_destino=it.get('conta'),
                                tem_comprovante=it.get('comp'), comprovante=(dict(arquivo=cp['arquivo'], pagina=cp['pagina']) if cp else None),
                                movimento_idx=it.get('extidx'), status_auto=st, nota_auto=(s.get('m') or None) if st != 'ok' else None,
                                descricao_suporte=s.get('sd') or None))
        # documentos de suporte
        mp = MAP.get(n)
        if mp:
            stt, files, desc, note = mp
            if stt == 'ref15': stt = 'ressalva'
            if files and m == 1:
                docs_lanc.append(dict(mes=m, seq=n, arquivo=None, nome_no_caderno=os.path.basename(files[0]), descricao=desc, origem='automap', confianca=stt, motivo=note or None,
                                      pendente_religar=True))
            for f in files if m != 1 else []:
                rel = by_path.get(norm_path(f))
                if not rel: problemas.append('Mês %02d lanç. %03d: arquivo não encontrado %s' % (m, n, f)); continue
                docs_lanc.append(dict(mes=m, seq=n, arquivo=rel, descricao=desc, origem='automap', confianca=stt, motivo=note or None))
            if not files:
                docs_lanc.append(dict(mes=m, seq=n, arquivo=None, descricao=desc, origem='automap', confianca=stt, motivo=note or None, referencia=True))
    for u in UNM:
        rel = by_path.get(norm_path(u[3])) if len(u) > 3 else None
        sem_par.append(dict(mes=m, arquivo=rel, descricao=u[1], motivo=u[2]))
    for f, d, v, note in CASH_DOCS:
        saques.append(dict(mes=m, tipo='documento', descricao=d, valor=v, observacao=note, arquivo=None, nome_no_caderno=os.path.basename(f)))
    for d, v, has in CASH_LIST:
        saques.append(dict(mes=m, tipo='relacao', descricao=d, valor=v, tem_documento=has))

# ---------------- decisões ----------------
online = jload(os.path.join(ROOT, 'lovable', 'pacote', 'fonte_sistema_online.json'))
decisoes = []
seen = set()
for d in online['decisoes']:
    decisoes.append(dict(mes=d['mes'], seq=d['seq'], decisao=d['decisao'], texto=d['texto'] or None, em=d['em'], registrado_por_nome='Sistema anterior (claude.ai)', fonte='sistema_online'))
    seen.add((d['mes'], d['seq']))
jd = jload(os.path.join(ROOT, 'trabalho', 'jan', 'decisoes.json'))
for k, v in jd.items():
    if (1, int(k)) in seen: continue
    decisoes.append(dict(mes=1, seq=int(k), decisao=v['dec'], texto=v.get('txt') or None, em=v.get('em'), registrado_por_nome='Sistema anterior (claude.ai)', fonte='arquivo_local'))

# ---------------- checklist ----------------
ck = jload(os.path.join(ROOT, 'sistema', 'data', 'checklist.json'))
checklist = []
over = {(c['mes'], c['codigo']): c for c in online['checklist']}
for mm, v in ck['meses'].items():
    for it in v['itens']:
        o = over.get((int(mm), it['id']))
        checklist.append(dict(mes=int(mm), codigo=it['id'], titulo=it['t'], descricao=it['d'], status=(o['status'] if o else it.get('st', 'pendente')),
                              justificativa=(o['justificativa'] if o else it.get('obs')), arquivos_na_pasta=it.get('arq') or [], padrao_nome_arquivo=it.get('rx')))
for it in ck['ano']:
    checklist.append(dict(mes=None, codigo=it['id'], titulo=it['t'], descricao=it['d'], status=it.get('st', 'pendente'), justificativa=it.get('obs'), arquivos_na_pasta=it.get('arq') or []))
modelos_elaboracao = [dict(titulo=e['t'], descricao=e['d']) for e in ck['elab']]

# ---------------- cliente ----------------
logo = os.path.join(ROOT, 'trabalho', 'jan', 'logo.jpg')
logo_rel = add_file(logo, None, 'cliente', 'outro', None, 'Logo do condomínio') if os.path.exists(logo) else None
cliente = dict(nome='Condomínio Residencial Parque Paraíso das Águas', nome_curto='Paraíso das Águas', cnpj='24.353.432/0001-44', cidade='Maceió', uf='AL', logo=logo_rel,
               contas=[dict(banco='SICOOB', cooperativa_agencia='3360-0', numero='55.249-6', tipo='principal', descricao='Conta Principal – base da conferência', base_conferencia=True),
                       dict(banco='SICOOB', cooperativa_agencia='3360-0', numero='526.710.139-7', tipo='salario', descricao='Conta Salário – recebe transferências para folha e benefícios'),
                       dict(banco='SICOOB', cooperativa_agencia='3360-0', numero='526.710.625-9', tipo='taxa_extra', descricao='Conta Taxa Extra – 12 parcelas'),
                       dict(banco='SICOOB', cooperativa_agencia='3360-0', numero='capital', tipo='capital', descricao='Conta capital (cota-capital SICOOB)')])

# ---------------- conferências e manifesto ----------------
cnt = Counter(l['mes'] for l in lancamentos)
REF = {6: 86, 7: 111, 8: 91, 9: 92, 10: 113, 11: 63}
for m, n in REF.items():
    if cnt[m] != n: problemas.append('Mês %02d: %d lançamentos (referência %d)' % (m, cnt[m], n))
for c in competencias:
    s = round(sum(l['valor'] for l in lancamentos if l['mes'] == c['mes']), 2)
    if abs(s - c['total_saidas']) > 0.005: problemas.append('Mês %02d: soma dos lançamentos %.2f ≠ saídas %.2f' % (c['mes'], s, c['total_saidas']))

def dump(name, obj): json.dump(obj, open(os.path.join(DADOS, name), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
dump('cliente.json', cliente); dump('competencias.json', competencias); dump('movimentos_extrato.json', movimentos)
dump('comprovantes.json', comprovantes); dump('lancamentos.json', lancamentos); dump('documentos_lancamento.json', docs_lanc)
dump('documentos_sem_lancamento.json', sem_par); dump('aplicacao_saques.json', saques); dump('decisoes.json', decisoes)
dump('checklist.json', checklist); dump('modelos_elaboracao.json', modelos_elaboracao); dump('gestoes.json', []); dump('arquivos.json', arquivos)
st = Counter(l['status_auto'] for l in lancamentos)
manifest = dict(formato='nbn-prestacao-contas/1', gerado_em=dt.datetime.now().isoformat(timespec='seconds'), cliente=cliente['nome'], cnpj=cliente['cnpj'], ano=ANO,
                meses=sorted(cnt), contagens=dict(competencias=len(competencias), movimentos_extrato=len(movimentos), comprovantes=len(comprovantes), lancamentos=len(lancamentos),
                documentos_lancamento=len(docs_lanc), documentos_sem_lancamento=len(sem_par), decisoes=len(decisoes), checklist=len(checklist), arquivos=len(arquivos)),
                lancamentos_por_mes={'%02d' % k: v for k, v in sorted(cnt.items())}, status_auto=dict(st),
                total_saidas=round(sum(l['valor'] for l in lancamentos), 2),
                avisos=['Janeiro: os documentos de suporte foram associados na pasta de trabalho da nuvem (sup/), que não veio no pacote. As associações de janeiro vêm com descrição e status, sem arquivo (pendente_religar=true); os arquivos originais estão em arquivos/01/pasta/.',
                        'Setembro e novembro: sem extrato da conta principal (sem_extrato=true); lançamentos montados pelos comprovantes.',
                        'Dezembro: só documentos da pasta (arquivos/12/pasta/); competência ainda não montada.',
                        'Fevereiro a maio: não havia documentos de suporte na pasta do Drive; os lançamentos estão como pendentes.'],
                problemas=problemas)
dump('manifest.json', manifest)
shutil.copy2(os.path.join(ROOT, 'lovable', '08-importar-pacote.md'), os.path.join(OUT, 'LEIA-ME-importacao.md'))

zp = os.path.join(ROOT, 'saida', 'NBN-Paraiso-2026-pacote.zip')
if os.path.exists(zp): os.remove(zp)
with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED) as z:
    for r, _, fs in os.walk(OUT):
        for fn in fs:
            p = os.path.join(r, fn); z.write(p, os.path.relpath(p, OUT).replace(os.sep, '/'))
    for fn in sorted(os.listdir(os.path.join(ROOT, 'lovable'))):
        p = os.path.join(ROOT, 'lovable', fn)
        if os.path.isfile(p): z.write(p, 'especificacao/' + fn)
print(json.dumps({k: manifest[k] for k in ('contagens', 'lancamentos_por_mes', 'status_auto', 'total_saidas', 'problemas')}, ensure_ascii=False, indent=1))
print('ZIP', zp, round(os.path.getsize(zp) / 1048576, 1), 'MB')
