import json, io, re, subprocess, sys, os
M = sys.argv[1]; B = f'C:/Projetos/pc2026/trabalho/m{M}'
MN = {'06':'Junho','07':'Julho','08':'Agosto','09':'Setembro','10':'Outubro','11':'Novembro'}[M]; MU = MN.upper(); MA = MU[:3]
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.utils import ImageReader
from pypdf import PdfReader, PdfWriter, PageObject, Transformation

FOLD = {'06': '06 JUN', '07': '07 JUL', '08': '08 AGO', '09': '09 SET', '10': '10 OUT', '11': '11 NOV'}[M]
MAP = {}; CASH_DOCS = []; CASH_LIST = []; UNMATCHED = []; DUPS = []
if os.path.exists(f'{B}/support_map.py'): exec(open(f'{B}/support_map.py').read())
W, H = A4
AZ = colors.HexColor('#1B6FA8'); AZC = colors.HexColor('#E8F1F8'); VD = colors.HexColor('#7FAE2E')
VM = colors.HexColor('#B3261E'); VMC = colors.HexColor('#FBE9E7'); CZ = colors.HexColor('#5F6B73')
OKC = colors.HexColor('#2E7D32'); OKB = colors.HexColor('#E8F5E9'); AM = colors.HexColor('#B26A00'); AMB = colors.HexColor('#FFF4E0')
LOGO = 'C:/Projetos/pc2026/trabalho/jan/logo.jpg'
COND = 'CONDOMÍNIO RESIDENCIAL PARQUE PARAÍSO DAS ÁGUAS'

def brl(v): return 'R$ ' + f'{v:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;')

items = json.load(open(f'{B}/items.json')); D = json.load(open(f'{B}/data.json')); ext = D['ext']
NOEXT = not ext
NEXT = len(PdfReader(f'{B}/src/sicoob.pdf').pages)
_EXT = [subprocess.run(['pdftotext', '-layout', '-f', str(p), '-l', str(p), f'{B}/src/sicoob.pdf', '-'], capture_output=True, text=True).stdout for p in range(1, NEXT + 1)]
def _b0(v): return f'{v:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
for it in items:
    pat = re.compile(r'^\s*' + it['data_ext'][:5] + r'\s+' + re.escape(str(it['idt'])) + r'\b.*R\$ ' + re.escape(_b0(it['valor'])) + 'D', re.M)
    it['extpg'] = 0 if NOEXT else next((k for k, t in enumerate(_EXT) if pat.search(t)), 0)
    # status
    m = MAP.get(it['seq'])
    it['note'] = ''
    if it['tipo'] in ('TARIFA', 'COTA'): it['st'] = 'banco'
    elif it['tipo'] == 'SAQUE': it['st'] = 'especie'
    elif m:
        st, files, desc, note = m
        it['files'] = files; it['sdesc'] = desc; it['note'] = note
        if st == 'ref15':
            it['st'] = 'ressalva'; it['ref'] = 15; it['note'] = 'Suporte: folha de pagamento 12/2025, anexada após o lançamento 015. Folha sem assinatura do empregado.'
        else: it['st'] = st
    else: it['st'] = 'pendente'
DECS = {int(k): v for k, v in json.load(open(f'{B}/decisoes.json')).items()} if os.path.exists(f'{B}/decisoes.json') else {}
for it in items:
    d = DECS.get(it['seq'])
    if not d: continue
    it['val'] = d; it['orig'] = it['note']
    if d['dec'] in ('aceito', 'justificado'):
        if it['st'] in ('ressalva', 'pendente'): it['st'] = 'ok'
    elif d['dec'] == 'recusado': it['st'] = 'pendente'
    vt = 'Validação %s: %s%s.' % (d['em'][:10], d['dec'].upper(), (' – ' + d['txt']) if d.get('txt') else '')
    it['note'] = vt + ((' Ressalva original: ' + it['orig']) if it['orig'] else '')
IT = {i['seq']: i for i in items}

# ---------- styles
ss = dict(
    h1=ParagraphStyle('h1', fontName='Helvetica-Bold', fontSize=15, textColor=AZ, spaceAfter=4, leading=19),
    h2=ParagraphStyle('h2', fontName='Helvetica-Bold', fontSize=11, textColor=AZ, spaceBefore=8, spaceAfter=4),
    b=ParagraphStyle('b', fontName='Helvetica', fontSize=9.5, leading=13, alignment=4),
    t=ParagraphStyle('t', fontName='Helvetica', fontSize=7, leading=8.4),
    tb=ParagraphStyle('tb', fontName='Helvetica-Bold', fontSize=7, leading=8.4, textColor=colors.white),
    tr=ParagraphStyle('tr', fontName='Helvetica', fontSize=7, leading=8.4, alignment=TA_RIGHT),
    s=ParagraphStyle('s', fontName='Helvetica', fontSize=8, leading=10, textColor=CZ),
)
P = Paragraph
STL = {'ok': ('<font color="#2E7D32"><b>OK</b></font>'), 'banco': '<font color="#2E7D32"><b>OK</b></font>',
       'ressalva': '<font color="#B26A00"><b>RESSALVA</b></font>', 'pendente': '<font color="#B3261E"><b>PENDENTE</b></font>',
       'especie': '<font color="#B26A00"><b>ESPÉCIE</b></font>'}

def tbl(data, widths, zebra=True, extra=()):
    t = Table(data, colWidths=widths, repeatRows=1)
    st = [('FONT', (0, 0), (-1, -1), 'Helvetica', 7), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('LINEBELOW', (0, 0), (-1, -1), 0.25, colors.HexColor('#D0D7DE')),
          ('TOPPADDING', (0, 0), (-1, -1), 2), ('BOTTOMPADDING', (0, 0), (-1, -1), 2), ('LEFTPADDING', (0, 0), (-1, -1), 3), ('RIGHTPADDING', (0, 0), (-1, -1), 3),
          ('BACKGROUND', (0, 0), (-1, 0), AZ)]
    if zebra:
        for r in range(2, len(data), 2): st.append(('BACKGROUND', (0, r), (-1, r), colors.HexColor('#F5F8FA')))
    t.setStyle(TableStyle(st + list(extra))); return t
def hdr(cols): return [P('<b>%s</b>' % h, ss['tb']) for h in cols]
def box(txt, fg, bg):
    b = Table([[P(txt, ParagraphStyle('bx', fontName='Helvetica', fontSize=9.5, leading=13, textColor=fg))]], colWidths=[180 * mm])
    b.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), bg), ('BOX', (0, 0), (-1, -1), 0.8, fg), ('LEFTPADDING', (0, 0), (-1, -1), 8), ('TOPPADDING', (0, 0), (-1, -1), 7), ('BOTTOMPADDING', (0, 0), (-1, -1), 7)]))
    return b

# ---------- numbers
sal_ant = D['sal_ant'] if D['sal_ant'] is not None else 0.0
cred = [e for e in ext if e['valor'] > 0]
def sumh(pred): return round(sum(e['valor'] for e in cred if pred(e)), 2)
_TEDS = sorted({e['det'][0].strip() for e in cred if 'TED' in e['hist'] and e['det']})
_LAB = [('TED', 'Repasses por TED – ' + ' / '.join(_TEDS)), ('LIQUIDAÇÃO', 'Liquidação de boletos de cobrança'), ('PIX RECEBIDO', 'PIX recebidos'), ('SOBRAS', 'Distribuição de sobras SICOOB'), ('OUTROS', 'Outros créditos (estorno de IOF)')]
ent = [(lab, sumh(lambda e, k=k: k in e['hist'])) for k, lab in _LAB if sumh(lambda e, k=k: k in e['hist'])]
_rest = round(sum(e['valor'] for e in cred) - sum(v for _, v in ent), 2)
if abs(_rest) > 0.004: ent.append(('Demais créditos', _rest))
tot_ent = round(sum(v for _, v in ent), 2)
cats = {}
for it in items: cats.setdefault(it['cat'], [0, 0.0]); cats[it['cat']][0] += 1; cats[it['cat']][1] += it['valor']
tot_sai = round(sum(it['valor'] for it in items), 2); sal_fin = round(sal_ant + tot_ent - tot_sai, 2)
assert NOEXT or abs(sal_fin - round(sal_ant + sum(e['valor'] for e in ext), 2)) < 0.005
def grp(st): return [i for i in items if i['st'] == st]
G = {k: grp(k) for k in ('ok', 'banco', 'ressalva', 'pendente', 'especie')}
def tot(l): return sum(i['valor'] for i in l)
cash_docs_total = sum(v for _, _, v, _ in CASH_DOCS if v)
cash_list_total = sum(v for _, v, _ in CASH_LIST)

# ---------- page plan (after front + extrato)
def norm_pages(path):
    """return list of A4 PageObjects for a support file"""
    if path.lower().endswith(('.jpg', '.jpeg', '.png')):
        b = io.BytesIO(); c = canvas.Canvas(b, pagesize=A4); ir = ImageReader(path); iw, ih = ir.getSize()
        s = min((W - 40) / iw, (H - 90) / ih); w, h = iw * s, ih * s
        c.drawImage(ir, (W - w) / 2, (H - 40 - h) / 2 + 10, w, h); c.save(); return [PdfReader(b).pages[0]]
    out = []
    try:
        _pp = list(PdfReader(path).pages); [p.mediabox for p in _pp]; _t = PdfWriter(); [_t.add_page(p) for p in _pp]; _t.write(io.BytesIO())
    except Exception:
        import glob, tempfile
        td = tempfile.mkdtemp(); subprocess.run(['pdftoppm', '-r', '110', '-jpeg', path, td + '/p'], capture_output=True)
        return [q for f in sorted(glob.glob(td + '/p*.jpg')) for q in norm_pages(f)]
    for pg in _pp:
        pw, ph = float(pg.mediabox.width), float(pg.mediabox.height)
        s = min((W - 30) / pw, (H - 80) / ph)
        np_ = PageObject.create_blank_page(width=W, height=H)
        tx = (W - pw * s) / 2 - float(pg.mediabox.left) * s; ty = 40 + (H - 80 - ph * s) / 2 - float(pg.mediabox.bottom) * s
        np_.merge_transformed_page(pg, Transformation().scale(s).translate(tx, ty)); out.append(np_)
    return out
SUPP = {}  # seq -> list of pages
for it in items:
    if it.get('files'):
        SUPP[it['seq']] = [(f, p) for f in it['files'] for p in norm_pages(f)]
CASHP = [(f, d, v, n, norm_pages(f)) for f, d, v, n in CASH_DOCS]
UNMP = [p for u in UNMATCHED if len(u) > 3 for p in norm_pages(u[3])]
DATA_INI = ext[0]['data'] if ext else items[0]['data']; DATA_FIM = ext[-1]['data'] if ext else items[-1]['data']

def plan(start_comp):
    """returns dict seq->(ficha_page, [support pages]) , start of sec7, sec8"""
    p = start_comp; pm = {}
    for it in items:
        fp = p; p += 1; sp = list(range(p, p + len(SUPP.get(it['seq'], [])))); p += len(sp)
        pm[it['seq']] = (fp, sp)
    s7 = p; p += 1  # summary page for cash
    cp = []
    for c in CASHP: cp.append(p); p += len(c[4])
    s8 = p
    if UNMATCHED: p += 1 + len(UNMP)
    return pm, s7, cp, s8, p - 1

# ---------- ficha drawing
def ficha(c, i, y0, pm, s7):
    x = 20 * mm; w = W - 40 * mm
    rows = [('Data do pagamento', i['data'] + (' às ' + i['hora'] if i['hora'] else '')), ('Lançado no extrato em', i['data_ext']), ('Favorecido', i['fav']),
            ('CPF/CNPJ', i['docfav'] or '—'), ('Valor', brl(i['valor'])), ('Natureza', i['cat']), ('ID / documento bancário', i['idt'] or '—')]
    if i.get('sdesc'): rows.append(('Documento de suporte', i['sdesc']))
    else: rows.append(('Documento de suporte exigido', i['sup']))
    note = i['note']
    h = 12 * mm + len(rows) * 6.2 * mm + 24 * mm + (7 * mm if note else 0)
    c.setFillColor(colors.white); c.setStrokeColor(AZ); c.setLineWidth(1); c.roundRect(x, y0 - h, w, h, 3 * mm, fill=1, stroke=1)
    c.setFillColor(AZ); c.roundRect(x, y0 - 10 * mm, w, 10 * mm, 3 * mm, fill=1, stroke=0); c.rect(x, y0 - 10 * mm, w, 4 * mm, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont('Helvetica-Bold', 11); c.drawString(x + 5 * mm, y0 - 6.8 * mm, 'FICHA DE CONFERÊNCIA')
    c.setFont('Helvetica-Bold', 13); c.drawRightString(x + w - 5 * mm, y0 - 7 * mm, 'LANÇAMENTO Nº %03d' % i['seq'])
    y = y0 - 17 * mm
    for k, v in rows:
        c.setFont('Helvetica', 8.5); c.setFillColor(CZ); c.drawString(x + 5 * mm, y, k)
        c.setFont('Helvetica-Bold', 8.6); c.setFillColor(colors.black); v = str(v)
        while c.stringWidth(v, 'Helvetica-Bold', 8.6) > w - 60 * mm: v = v[:-2]
        c.drawString(x + 55 * mm, y, v); y -= 6.2 * mm
    y -= 2 * mm
    def status(lbl, txt, kind):
        nonlocal y
        col, bg = {'ok': (OKC, OKB), 'warn': (AM, AMB), 'bad': (VM, VMC)}[kind]
        c.setFillColor(bg); c.setStrokeColor(col); c.roundRect(x + 5 * mm, y - 6 * mm, w - 10 * mm, 8.5 * mm, 1.5 * mm, fill=1, stroke=1)
        c.setFillColor(col); c.setFont('Helvetica-Bold', 9); c.drawString(x + 8 * mm, y - 2.6 * mm, lbl); c.setFont('Helvetica', 8.3)
        t = txt
        while c.stringWidth(t, 'Helvetica', 8.3) > w - 62 * mm: t = t[:-2]
        c.drawString(x + 55 * mm, y - 2.6 * mm, t); y -= 11 * mm
    if NOEXT and i['comp'] is not True: status('COMPROVANTE BANCÁRIO', 'Extrato do mês não apresentado', 'bad')
    elif i['comp'] is None: status('COMPROVANTE BANCÁRIO', 'Débito comprovado pelo extrato SICOOB (pág. %d)' % (EXT0 + i['extpg']), 'ok')
    elif i['comp']: status('COMPROVANTE BANCÁRIO', 'Presente — comprovante SICOOB nesta página', 'ok')
    else: status('COMPROVANTE BANCÁRIO', 'Sem comprovante individual (saque/cartão) — consta no extrato, pág. %d' % (EXT0 + i['extpg']), 'warn')
    sp = pm[i['seq']][1]
    rng = lambda l: ('pág. %d' % l[0]) if len(l) == 1 else ('págs. %d a %d' % (l[0], l[-1]))
    st = i['st']
    if st == 'banco': status('DOCUMENTO DE SUPORTE', 'OK — próprio extrato bancário (débito do banco)', 'ok')
    elif st == 'ok':
        src = rng(sp) if sp else ('documento do lançamento de referência')
        status('DOCUMENTO DE SUPORTE', ('ACEITO NA VALIDAÇÃO — ' if i.get('val') else 'ANEXADO — ') + src, 'ok')
    elif st == 'ressalva':
        if i.get('ref'): status('DOCUMENTO DE SUPORTE', 'COM RESSALVA — folha 12/2025 nas ' + rng(pm[15][1]), 'warn')
        else: status('DOCUMENTO DE SUPORTE', ('ANEXADO COM RESSALVA — ' + rng(sp)) if sp else ('RESSALVA — ' + (i.get('sdesc') or '')), 'warn')
    elif st == 'especie': status('DOCUMENTO DE SUPORTE', 'Ver seção 7 — aplicação do dinheiro sacado (pág. %d)' % s7, 'warn')
    elif i.get('val'): status('DOCUMENTO DE SUPORTE', 'RECUSADO NA VALIDAÇÃO — documento juntado não aceito' + (' (' + rng(sp) + ')' if sp else ''), 'bad')
    else: status('DOCUMENTO DE SUPORTE', 'PENDENTE — inserir após esta página: ' + i['sup'][:40], 'bad')
    if note:
        c.setFont('Helvetica-Oblique', 8); c.setFillColor(VM if st == 'pendente' else (OKC if st == 'ok' and i.get('val') else (AM if st != 'ok' else CZ)))
        t = 'Obs.: ' + note
        while c.stringWidth(t, 'Helvetica-Oblique', 8) > w - 10 * mm: t = t[:-2]
        c.drawString(x + 5 * mm, y + 1 * mm, t)

def page_header(c, sub=None):
    sub = sub or 'Prestação de Contas · Competência %s/2026' % MN
    c.drawImage(LOGO, 15 * mm, H - 22 * mm, 13 * mm, 13 * mm, mask='auto'); c.setFont('Helvetica-Bold', 8.5); c.setFillColor(AZ); c.drawString(31 * mm, H - 15 * mm, COND)
    c.setFont('Helvetica', 7.5); c.setFillColor(CZ); c.drawString(31 * mm, H - 19 * mm, sub); c.setStrokeColor(VD); c.setLineWidth(1.2); c.line(15 * mm, H - 24 * mm, W - 15 * mm, H - 24 * mm)

def stamp(pg, txt, col=AZ):
    b = io.BytesIO(); c = canvas.Canvas(b, pagesize=A4)
    c.setFillColor(col); c.rect(0, H - 26, W, 26, fill=1, stroke=0); c.setFillColor(colors.white); c.setFont('Helvetica-Bold', 9)
    t = txt
    while c.stringWidth(t, 'Helvetica-Bold', 9) > W - 30: t = t[:-2]
    c.drawString(15, H - 17, t); c.save(); pg.merge_page(PdfReader(b).pages[0]); return pg

def build_comp(pm, s7, cp, s8):
    src = PdfReader(f'{B}/src/comp.pdf'); out = []
    for i in items:
        if i.get('cpag'):
            b = io.BytesIO(); c = canvas.Canvas(b, pagesize=(594.96, 841.92)); ficha(c, i, i['top'], pm, s7); c.save()
            pg = src.pages[i['cpag'] - 1]; pg.merge_page(PdfReader(b).pages[0]); out.append(pg)
        else:
            b = io.BytesIO(); c = canvas.Canvas(b, pagesize=A4); page_header(c); ficha(c, i, H - 35 * mm, pm, s7)
            c.setFont('Helvetica-Oblique', 8.5); c.setFillColor(CZ)
            msg = {'TARIFA': 'Lançamento regular: débito automático do SICOOB; o suporte é o próprio extrato bancário.', 'COTA': 'Lançamento regular: débito automático do SICOOB; o suporte é o próprio extrato bancário.',
                   'SAQUE': 'Saque em espécie: a aplicação do dinheiro deve ser comprovada. Ver seção 7 deste caderno.',
                   'INTERNA': 'Transferência entre contas do próprio condomínio: a aplicação do recurso é comprovada pelo extrato da conta de destino.',
                   'CARTAO': ('Compra no cartão de débito: o comprovante é o cupom fiscal anexado na página seguinte.' if i.get('files') else 'Débito sem comprovante individual: anexar após esta página o documento exigido acima.')}.get(i['tipo'], 'Lançamento sem comprovante bancário individual na pasta: anexar o comprovante e o documento exigido acima.')
            c.drawString(20 * mm, H - 150 * mm, msg); c.save(); out.append(PdfReader(b).pages[0])
        for f, pg in SUPP.get(i['seq'], []):
            col = OKC if i['st'] == 'ok' else (VM if i['st'] == 'pendente' else AM)
            out.append(stamp(pg, ('DOCUMENTO RECUSADO · ' if i['st'] == 'pendente' else 'DOCUMENTO DE SUPORTE · ') + 'LANÇAMENTO Nº %03d · %s' % (i['seq'], i['sdesc']), col))
    # section 7
    b = io.BytesIO(); doc = SimpleDocTemplate(b, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=30 * mm, bottomMargin=18 * mm)
    st = [P('7. SAQUES EM ESPÉCIE — APLICAÇÃO DO DINHEIRO', ss['h1'])]
    sq = G['especie']
    r = [hdr(['Nº', 'Data', 'Saque', 'Valor', 'Ficha'])] + [[P('%03d' % i['seq'], ss['t']), P(i['data'], ss['t']), P('Banco24Horas – doc. %s' % i['idt'], ss['t']), P(brl(i['valor']), ss['tr']), P(str(pm[i['seq']][0]), ss['tr'])] for i in sq]
    r.append(['', '', P('<b>TOTAL SACADO</b>', ss['t']), P('<b>%s</b>' % brl(tot(sq)), ss['tr']), ''])
    st += [tbl(r, [12 * mm, 22 * mm, 90 * mm, 30 * mm, 16 * mm]), Spacer(1, 4 * mm)]
    if CASH_LIST: st.append(P('Relação de aplicação apresentada e documentos encontrados na pasta', ss['h2']))
    r = [hdr(['Item da relação manuscrita', 'Valor', 'Documento na pasta'])]
    for d, v, has in CASH_LIST:
        r.append([P(d, ss['t']), P(brl(v), ss['tr']), P('<font color="#B26A00">Sim (ver abaixo)</font>' if has else '<font color="#B3261E">Não</font>', ss['t'])])
    r.append([P('<b>Total da relação</b>', ss['t']), P('<b>%s</b>' % brl(cash_list_total), ss['tr']), ''])
    r.append([P('<b>Diferença não explicada (sacado – relação)</b>', ss['t']), P('<b>%s</b>' % brl(tot(sq) - cash_list_total), ss['tr']), ''])
    if CASH_LIST: st += [tbl(r, [90 * mm, 30 * mm, 60 * mm]), Spacer(1, 4 * mm)]
    r = [hdr(['Documento', 'Valor', 'Observação', 'Pág.'])]
    for (f, d, v, n, pgs), pp in zip(CASHP, cp):
        r.append([P(d, ss['t']), P(brl(v) if v else '—', ss['tr']), P('<font color="#B26A00">%s</font>' % n, ss['t']), P(str(pp), ss['tr'])])
    if CASHP: st += [tbl(r, [70 * mm, 22 * mm, 76 * mm, 12 * mm]), Spacer(1, 3 * mm)]
    st.append(P('Não houve saques em espécie na conta principal neste mês.', ss['b']) if not sq else P(('Documentos com valor somam %s, frente a %s sacados.' % (brl(cash_docs_total), brl(tot(sq)))) if CASHP else ('Nenhuma relação de aplicação nem documento de despesa paga em espécie foi encontrado na pasta. Os %s sacados estão integralmente sem comprovação.' % brl(tot(sq))), ss['s']))
    st.append(P('Pagamentos de salário e de fornecedores em espécie impedem a rastreabilidade e devem ser evitados.', ss['s']))
    def deco(c, d): page_header(c)
    doc.build(st, onFirstPage=deco, onLaterPages=deco); s7pages = PdfReader(b).pages
    assert len(s7pages) == 1, len(s7pages)
    out += list(s7pages)
    for f, d, v, n, pgs in CASHP:
        for pg in pgs: out.append(stamp(pg, 'APLICAÇÃO DE SAQUES (SEÇÃO 7) · ' + d, AM))
    if not UNMATCHED: return out
    # section 8
    b = io.BytesIO(); doc = SimpleDocTemplate(b, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=30 * mm, bottomMargin=18 * mm)
    st = [P('8. DOCUMENTOS DA PASTA SEM PAGAMENTO CORRESPONDENTE EM %s/2026' % M, ss['h1'])]
    r = [hdr(['Arquivo', 'Documento', 'Situação', 'Pág.'])] + [[P(a, ss['t']), P(d, ss['t']), P(n, ss['t']), P(str(s8 + 1), ss['tr'])] for a, d, n, *_ in UNMATCHED]
    st += [tbl(r, [35 * mm, 80 * mm, 55 * mm, 10 * mm]), Spacer(1, 5 * mm), P('Arquivos duplicados na pasta (não repetidos no caderno)', ss['h2'])]
    for dname in DUPS: st.append(P('• ' + esc(dname), ss['s']))
    if not DUPS: st[-1] = P('Os documentos acima estão reproduzidos nas páginas seguintes, para que a gestão indique a que pagamento se referem (ou se pertencem a outro mês/conta).', ss['s'])
    doc.build(st, onFirstPage=deco, onLaterPages=deco); s8p = PdfReader(b).pages; assert len(s8p) == 1
    out += list(s8p)
    for pg in UNMP: out.append(stamp(pg, 'DOCUMENTO SEM PAGAMENTO CORRESPONDENTE EM %s/2026 (SEÇÃO 8)' % M, CZ))
    return out

# ---------- front matter
def front(pm, EXT, s6, s7, s8, toc):
    buf = io.BytesIO(); secs = {}
    def deco(c, d):
        if d.page > 1: page_header(c, 'Prestação de Contas · Competência %s/2026 · CNPJ 24.353.432/0001-44' % MN)
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=30 * mm, bottomMargin=18 * mm)
    st = [Spacer(1, 25 * mm), Image(LOGO, 70 * mm, 70 * mm), Spacer(1, 14 * mm),
          P('PRESTAÇÃO DE CONTAS', ParagraphStyle('c1', fontName='Helvetica-Bold', fontSize=26, alignment=TA_CENTER, textColor=AZ, leading=30)),
          P('Competência: %s / 2026' % MU, ParagraphStyle('c2', fontName='Helvetica-Bold', fontSize=15, alignment=TA_CENTER, textColor=VD, leading=22, spaceBefore=6)), Spacer(1, 14 * mm)]
    cs = ParagraphStyle('c3', fontName='Helvetica', fontSize=10.5, alignment=TA_CENTER, leading=15, textColor=colors.HexColor('#33414A'))
    st += [P('<b>' + COND + '</b><br/>CNPJ 24.353.432/0001-44 · Maceió/AL', cs), Spacer(1, 6 * mm),
           P('SICOOB Leste · Cooperativa 3360-0 · Conta Principal 55.249-6<br/>Contas vinculadas: Salário 526.710.139-7 · Taxa Extra (12 parcelas) 526.710.625-9<br/>Período: %s a %s%s' % (DATA_INI, DATA_FIM, ' (pelos comprovantes – extrato não apresentado)' if NOEXT else ''), cs), Spacer(1, 30 * mm),
           P('Elaborado por NBN Gestão e Negócios LTDA · Emitido em 14/12/2026', ParagraphStyle('c4', fontName='Helvetica', fontSize=8.5, alignment=TA_CENTER, textColor=CZ)), PageBreak()]
    st.append(P('SUMÁRIO', ss['h1'])); st.append(Spacer(1, 4 * mm))
    rows = []
    for lvl, txt, pg in toc:
        rows.append([P(('&nbsp;' * 6 + txt) if lvl else '<b>%s</b>' % txt, ParagraphStyle('x', fontName='Helvetica', fontSize=9 if lvl else 10, leading=13)),
                     P(str(pg), ParagraphStyle('y', fontName='Helvetica' if lvl else 'Helvetica-Bold', fontSize=9 if lvl else 10, alignment=TA_RIGHT))])
    t = Table(rows, colWidths=[160 * mm, 20 * mm]); t.setStyle(TableStyle([('LINEBELOW', (0, 0), (-1, -1), 0.3, colors.HexColor('#D0D7DE')), ('TOPPADDING', (0, 0), (-1, -1), 4), ('BOTTOMPADDING', (0, 0), (-1, -1), 4)]))
    st += [t, Spacer(1, 6 * mm), P('<b>Organização do caderno.</b> Os %d lançamentos de saída estão numerados em ordem cronológica crescente da data de pagamento. Na seção 6, cada lançamento traz o comprovante bancário com sua ficha de conferência, seguido do documento de suporte (recibo ou nota fiscal), identificado por uma faixa no topo da página: verde = documento regular; laranja = documento com ressalva. Os saques em espécie são tratados em conjunto na seção 7.' % len(items), ss['b']), PageBreak()]
    # 1 resumo
    st.append(P('1. RESUMO FINANCEIRO DO MÊS', ss['h1']))
    r = [[P('<b>Descrição</b>', ss['tb']), P('<b>Valor</b>', ParagraphStyle('q', parent=ss['tb'], alignment=TA_RIGHT))], [P('<b>Saldo anterior</b>', ss['t']), P('<b>%s</b>' % brl(sal_ant), ss['tr'])]]
    for k, v in ent: r.append([P('(+) ' + k, ss['t']), P(brl(v), ss['tr'])])
    r.append([P('<b>Total de entradas</b>', ss['t']), P('<b>%s</b>' % brl(tot_ent), ss['tr'])]); ie = len(r) - 1
    for k, (n, v) in sorted(cats.items(), key=lambda x: -x[1][1]): r.append([P('(–) %s (%d lanç.)' % (k, n), ss['t']), P(brl(v), ss['tr'])])
    r.append([P('<b>Total de saídas</b>', ss['t']), P('<b>%s</b>' % brl(tot_sai), ss['tr'])]); r.append([P('<b>Saldo final (%s)</b>' % DATA_FIM, ss['t']), P('<b>%s</b>' % brl(sal_fin), ss['tr'])]); n = len(r)
    st.append(tbl(r, [140 * mm, 40 * mm], zebra=False, extra=[('BACKGROUND', (0, 1), (-1, 1), AZC), ('BACKGROUND', (0, ie), (-1, ie), AZC), ('BACKGROUND', (0, n - 2), (-1, n - 2), AZC), ('BACKGROUND', (0, n - 1), (-1, n - 1), colors.HexColor('#DCEBC4'))]))
    st += [Spacer(1, 3 * mm), P(('<font color="#B3261E"><b>Sem extrato da conta principal: saldo anterior, entradas e saldo final não puderam ser apurados. As saídas listadas são as dos %d comprovantes SICOOB encontrados na pasta.</b></font>' % len(items)) if NOEXT else ('Conferência: saldo anterior + entradas – saídas = saldo final informado pelo SICOOB (%s), sem diferença. Dos %d débitos com comprovante esperado, %d conferem um a um com comprovantes SICOOB.' % (brl(sal_fin), sum(1 for i in items if i['comp'] is not None), sum(1 for i in items if i['comp']))), ss['s'])]
    st.append(P('Pontos de atenção', ss['h2']))
    pts = []
    if G['especie']: pts.append('<b>Saques em espécie:</b> %d saques, %s, sem comprovação da aplicação do dinheiro na pasta.' % (len(G['especie']), brl(tot(G['especie']))))
    pts.append('<b>Documentos de suporte:</b> %d lançamentos receberam documento da pasta %s (%d regulares e %d com ressalva para validação); %d lançamentos (%s) seguem sem documento e podem ser anexados pelo sistema.' % (len(G['ok']) + len(G['ressalva']), FOLD, len(G['ok']), len(G['ressalva']), len(G['pendente']), brl(tot(G['pendente']))))
    _in = [i for i in items if i['tipo'] == 'INTERNA']
    if _in: pts.append('<b>Transferências para a Conta Salário (526.710.139-7):</b> %d transferências, %s. %s' % (len(_in), brl(tot(_in)), 'O extrato da conta salário está anexado; os pagamentos feitos a partir dela precisam de holerites/recibos.' if any(i.get('files') for i in _in) else 'O extrato da conta salário deste mês NÃO está na pasta; sem ele não é possível comprovar a aplicação desses recursos.'))
    pts.append('<b>Conta Taxa Extra (526.710.625-9):</b> conta que recebe a taxa extra de 12 parcelas. Nenhum extrato dessa conta foi encontrado na pasta do mês; deve ser apresentado para fechar a prestação de contas.')
    if UNMATCHED: pts.append('<b>Documentos sem lançamento identificado:</b> %d arquivos da pasta não foram associados a nenhum pagamento (seção 8).' % len(UNMATCHED))
    if NOEXT: pts.insert(0, '<b>Extrato bancário não apresentado:</b> a pasta do mês não tem o extrato da conta principal. Os lançamentos foram montados a partir dos comprovantes do SICOOB e não podem ser conciliados (saldo, tarifas, débitos sem comprovante) até o extrato ser juntado.')
    _bj = [i for i in items if i['tipo'] == 'BOLETO' and i.get('juros')]
    if _bj: pts.append('<b>Boletos pagos com juros/multa:</b> %d, somando %s de acréscimos (lanç. %s).' % (len(_bj), brl(sum(i['juros'] for i in _bj)), ', '.join('%03d' % i['seq'] for i in _bj)))
    _bv = [i for i in items if i['tipo'] == 'BOLETO' and i.get('venc') and i['venc'][3:] != i['data'][3:]]
    if _bv: pts.append('<b>Boletos de outros meses:</b> %d títulos com vencimento em mês diferente do pagamento (lanç. %s).' % (len(_bv), ', '.join('%03d %s' % (i['seq'], i['venc']) for i in _bv)))
    _neg = [e for e in ext if 'JUROS ADIANT' in e['hist']]
    if _neg or sal_fin < 0: pts.append('<b>Saldo negativo:</b> houve %s.' % ('cobrança de juros por adiantamento a depositante' if _neg else 'saldo negativo no fechamento') + (' A conta encerrou o mês negativa (%s).' % brl(sal_fin) if sal_fin < 0 else ''))
    for p_ in pts: st += [P('•&nbsp; ' + p_, ss['b']), Spacer(1, 1.5 * mm)]
    st.append(PageBreak())
    # 2 situação documental
    st.append(P('2. SITUAÇÃO DOCUMENTAL', ss['h1']))
    r = [hdr(['Situação', 'Lançamentos', 'Valor'])]
    for lab, key in [('OK – documento anexado (inclui aceitos na validação)', 'ok'), ('OK – débito do banco (suporte: extrato)', 'banco'), ('Com ressalva – documento anexado com inconsistência', 'ressalva'), ('Saques em espécie – ver seção 7', 'especie'), ('PENDENTE – sem documento de suporte', 'pendente')]:
        r.append([P(STL[key].replace('OK', lab) if key in ('ok', 'banco') else lab, ss['t']), P(str(len(G[key])), ss['tr']), P(brl(tot(G[key])), ss['tr'])])
    r.append([P('<b>Total</b>', ss['t']), P('<b>%d</b>' % len(items), ss['tr']), P('<b>%s</b>' % brl(tot_sai), ss['tr'])])
    st += [tbl(r, [120 * mm, 25 * mm, 35 * mm], zebra=False), Spacer(1, 4 * mm)]
    st.append(P('2.1 Lançamentos PENDENTES (sem documento de suporte)', ss['h2']))
    st.append(box('<b>%d lançamentos (%s) continuam sem documento de suporte.</b> Os documentos devem ser apresentados pela gestão responsável pelo período, para inserção logo após o comprovante do respectivo lançamento.' % (len(G['pendente']), brl(tot(G['pendente']))), VM, VMC)); st.append(Spacer(1, 3 * mm))
    r = [hdr(['Nº', 'Data pgto.', 'Favorecido', 'CPF/CNPJ', 'Valor', 'Documento exigido', 'Pág.'])]
    for i in G['pendente']:
        r.append([P('%03d' % i['seq'], ss['t']), P(i['data'], ss['t']), P(esc(i['fav']), ss['t']), P(i['docfav'], ss['t']), P(brl(i['valor']), ss['tr']), P(i['sup'] + ('<br/><font color="#B3261E"><b>Documento juntado RECUSADO na validação</b></font>' if i.get('val') else ''), ss['t']), P(str(pm[i['seq']][0]), ss['tr'])])
    r.append(['', '', P('<b>TOTAL PENDENTE</b>', ss['t']), '', P('<b>%s</b>' % brl(tot(G['pendente'])), ss['tr']), '', ''])
    st.append(tbl(r, [9 * mm, 15 * mm, 50 * mm, 26 * mm, 20 * mm, 50 * mm, 10 * mm]))
    st.append(P('2.2 Documentos com ressalva — situação após a validação', ss['h2']))
    r = [hdr(['Nº', 'Data', 'Favorecido', 'Valor', 'Ressalva / decisão', 'Pág.'])]
    for i in sorted(G['ressalva'] + [x for x in items if x.get('val')], key=lambda x: x['seq']):
        r.append([P('%03d' % i['seq'], ss['t']), P(i['data'], ss['t']), P(esc(i['fav']), ss['t']), P(brl(i['valor']), ss['tr']), P('<font color="%s">%s</font>' % ({'ok': '#2E7D32', 'pendente': '#B3261E'}.get(i['st'], '#B26A00'), esc(i['note'])), ss['t']), P(str(pm[i['seq']][0]), ss['tr'])])
    st.append(tbl(r, [9 * mm, 15 * mm, 40 * mm, 18 * mm, 88 * mm, 10 * mm]))
    st.append(PageBreak())
    # 2.3 validação
    st.append(P('2.3 QUADRO DE VALIDAÇÃO — DOCUMENTOS EM DÚVIDA', ss['h1']))
    st.append(P('Os documentos abaixo foram juntados ao lançamento, mas apresentam dúvida. Documentos juntados com dúvida e saques em espécie. Marque se é ACEITO ou RECUSADO e registre a justificativa; as decisões tomadas na página de validação são transcritas aqui.', ss['b'])); st.append(Spacer(1, 3 * mm))
    r = [hdr(['Nº', 'Valor', 'Documento juntado / dúvida', 'Decisão', 'Justificativa'])]
    chk = '[&nbsp;&nbsp;] Aceito<br/>[&nbsp;&nbsp;] Recusado'
    vl = [i for i in G['ressalva'] + [x for x in items if x.get('val')] if not i.get('ref')] + ([IT[15]] if any(i.get('ref') for i in items) else [])
    for i in sorted({x['seq']: x for x in vl}.values(), key=lambda x: x['seq']):
        dsc = i['sdesc'] if not i.get('ref') else 'Folha 12/2025 (lanç. 015 a 020)'
        r.append([P('%03d<br/>pág. %d' % (i['seq'], pm[i['seq']][0]), ss['t']), P(brl(i['valor']), ss['tr']), P('<b>%s</b><br/><font color="#B26A00">%s</font>' % (esc(dsc), esc(i.get('orig', i['note']) or '')), ss['t']),
                  P(('<font color="%s"><b>%s</b></font><br/>%s' % ('#B3261E' if i['val']['dec'] == 'recusado' else '#2E7D32', i['val']['dec'].upper(), i['val']['em'][:10])) if i.get('val') else chk, ss['t']), P(esc(i['val'].get('txt', '')) if i.get('val') else '<br/><br/>', ss['t'])])
    r.append([P('Saques<br/>pág. %d' % s7, ss['t']), P(brl(tot(G['especie'])), ss['tr']), P('<b>Saques em espécie (%d)</b><br/><font color="#B26A00">%s</font>' % (len(G['especie']), ('Relação soma %s; documentos somam %s.' % (brl(cash_list_total), brl(cash_docs_total))) if CASHP else 'Nenhuma comprovação de aplicação apresentada.'), ss['t']), P(chk, ss['t']), P('', ss['t'])])
    st.append(tbl(r, [16 * mm, 18 * mm, 86 * mm, 20 * mm, 40 * mm], zebra=False, extra=[('BOX', (4, 1), (4, -1), 0.3, CZ), ('VALIGN', (0, 0), (-1, -1), 'TOP')]))
    st.append(Spacer(1, 8 * mm)); st.append(P('Validado por: ____________________________________________ &nbsp;&nbsp; Data: ____/____/______', ss['b']))
    st.append(PageBreak())
    # 3 OK
    st.append(P('3. LANÇAMENTOS REGULARES (OK)', ss['h1']))
    okl = sorted(G['ok'] + G['banco'], key=lambda i: i['seq'])
    st.append(box('<b>%d lançamentos estão regulares</b>, somando <b>%s</b>: %d com documento de suporte anexado e %d débitos do próprio SICOOB (tarifas, IOF, juros e cota-capital), cujo suporte é o extrato.' % (len(okl), brl(tot(okl)), len(G['ok']), len(G['banco'])), OKC, OKB)); st.append(Spacer(1, 3 * mm))
    r = [hdr(['Nº', 'Data', 'Favorecido', 'Valor', 'Documento de suporte', 'Pág.'])]
    for i in okl:
        d = i.get('sdesc') or 'Extrato SICOOB, pág. %d' % (EXT + i['extpg'])
        r.append([P('%03d' % i['seq'], ss['t']), P(i['data'], ss['t']), P(esc(i['fav']), ss['t']), P(brl(i['valor']), ss['tr']), P(esc(d), ss['t']), P(str(pm[i['seq']][0]), ss['tr'])])
    r.append(['', '', P('<b>TOTAL REGULAR</b>', ss['t']), P('<b>%s</b>' % brl(tot(okl)), ss['tr']), '', ''])
    st.append(tbl(r, [9 * mm, 15 * mm, 50 * mm, 20 * mm, 76 * mm, 10 * mm]))
    st.append(PageBreak())
    # 4 sequencial
    st.append(P('4. RELATÓRIO SEQUENCIAL DE PAGAMENTOS', ss['h1']))
    st.append(P('Todos os débitos do mês em ordem cronológica crescente. “Extrato” é a data de lançamento no SICOOB (PIX de fim de semana são lançados no dia útil seguinte).', ss['s'])); st.append(Spacer(1, 3 * mm))
    r = [hdr(['Nº', 'Data pgto.', 'Extrato', 'Favorecido', 'CPF/CNPJ', 'Valor', 'Compr.', 'Suporte', 'Pág.'])]
    for i in items:
        comp = {True: '<font color="#2E7D32">OK</font>', False: '<font color="#B26A00">Extrato</font>', None: '<font color="#2E7D32">Extrato</font>'}[i['comp']]
        r.append([P('%03d' % i['seq'], ss['t']), P(i['data'] + (' ' + i['hora'] if i['hora'] else ''), ss['t']), P(i['data_ext'][:5], ss['t']), P(esc(i['fav']), ss['t']), P(i['docfav'], ss['t']), P(brl(i['valor']), ss['tr']), P(comp, ss['t']), P(STL[i['st']], ss['t']), P(str(pm[i['seq']][0]), ss['tr'])])
    r.append(['', '', '', P('<b>TOTAL DE SAÍDAS</b>', ss['t']), '', P('<b>%s</b>' % brl(tot_sai), ss['tr']), '', '', ''])
    st.append(tbl(r, [9 * mm, 21 * mm, 11 * mm, 50 * mm, 25 * mm, 20 * mm, 12 * mm, 17 * mm, 9 * mm]))
    final = []
    class Mark(Spacer):
        def __init__(s, k): super().__init__(0, 0); s.k = k
        def draw(s): secs[s.k] = s.canv.getPageNumber()
    for f in st:
        if isinstance(f, Paragraph) and f.style.name == 'h1': final.append(Mark('2.3' if f.text.startswith('2.3') else f.text[:2]))
        final.append(f)
    doc.build(final, onFirstPage=deco, onLaterPages=deco)
    return buf.getvalue(), secs

ext_pages = list(PdfReader(f'{B}/src/sicoob.pdf').pages)
nf = 12; secs = {}
for _ in range(6):
    EXT0 = nf + 1; s6 = EXT0 + len(ext_pages)
    pm, s7, cp, s8, last = plan(s6)
    toc = [(0, '1. Resumo financeiro do mês', secs.get('1.', 3)), (0, '2. Situação documental (pendentes e ressalvas)', secs.get('2.', 4)), (1, '2.3 Quadro de validação — documentos em dúvida', secs.get('2.3', 5)), (0, '3. Lançamentos regulares (OK)', secs.get('3.', 5)),
           (0, '4. Relatório sequencial de pagamentos', secs.get('4.', 6)), (0, '5. Extrato bancário SICOOB – conta 55.249-6', EXT0), (0, '6. Comprovantes bancários e documentos de suporte', s6),
           (1, 'Lançamentos 001 a %03d (%s a %s)' % (len(items) // 2, items[0]['data'][:5], items[len(items) // 2 - 1]['data'][:5]), pm[1][0]), (1, 'Lançamentos %03d a %03d (%s a %s)' % (len(items) // 2 + 1, len(items), items[len(items) // 2]['data'][:5], items[-1]['data'][:5]), pm[len(items) // 2 + 1][0]),
           (0, '7. Saques em espécie — aplicação do dinheiro', s7)] + ([(0, '8. Documentos sem pagamento correspondente', s8)] if UNMATCHED else [])
    fb, secs = front(pm, EXT0, s6, s7, s8, toc)
    n2 = len(PdfReader(io.BytesIO(fb)).pages)
    if n2 == nf and _ > 0: break
    nf = n2
comp_pages = build_comp(pm, s7, cp, s8)
w = PdfWriter()
for p in PdfReader(io.BytesIO(fb)).pages: w.add_page(p)
for p in ext_pages: w.add_page(p)
for p in comp_pages: w.add_page(p)
total = len(w.pages); assert total == last, (total, last)
for k, p in enumerate(w.pages):
    if k == 0: continue
    b = io.BytesIO(); pw, ph = float(p.mediabox.width), float(p.mediabox.height); c = canvas.Canvas(b, pagesize=(pw, ph))
    c.setFont('Helvetica', 7); c.setFillColor(CZ); c.drawCentredString(pw / 2, 30, 'Paraíso das Águas · Prestação de Contas %s/2026 · Página %d de %d' % (M, k + 1, total)); c.save()
    p.merge_page(PdfReader(b).pages[0])
w.add_metadata({'/Title': 'Prestação de Contas %s 2026 - Cond. Paraíso das Águas' % MN, '/Author': 'NBN Gestão e Negócios'})
os.makedirs('C:/Projetos/pc2026/saida', exist_ok=True); fn = 'C:/Projetos/pc2026/saida/%s- COND. PARAISO DAS AGUAS - %s 2026.pdf' % (M, MU.replace('Ç', 'C'))
w.compress_identical_objects(); w.write(fn)
print(fn, total, 'front', nf, secs, {k: (len(v), round(tot(v), 2)) for k, v in G.items()})
json.dump({str(k): v for k, v in pm.items()}, open(f'{B}/pm.json', 'w'))
json.dump([{k: i.get(k) for k in ('seq','data','hora','data_ext','tipo','fav','docfav','valor','cat','sup','sdesc','note','st','comp','ref')} for i in items], open(f'{B}/items_st.json','w'), ensure_ascii=False)
json.dump({'s7': s7, 'cp': cp, 'cash_list': CASH_LIST, 'cash_docs': [(d, v, n) for f, d, v, n in CASH_DOCS]}, open(f'{B}/cash.json','w'), ensure_ascii=False)
