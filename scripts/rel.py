import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from nomes import NOMES
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.enums import TA_RIGHT, TA_CENTER
W, H = A4
AZ = colors.HexColor('#1B6FA8'); VD = colors.HexColor('#7FAE2E'); VM = colors.HexColor('#B3261E'); VMC = colors.HexColor('#FBE9E7'); CZ = colors.HexColor('#5F6B73'); AM = colors.HexColor('#B26A00')
LOGO = 'C:/Projetos/pc2026/trabalho/jan/logo.jpg'
def brl(v): return 'R$ ' + f'{v:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
def esc(s): return str(s).replace('&', '&amp;').replace('<', '&lt;')
meta = json.load(open('C:/Projetos/pc2026/sistema/data/meses.json'))
SRC = {'01': 'C:/Projetos/pc2026/trabalho/jan/items_st.json', '02': 'C:/Projetos/pc2026/trabalho/m02/items_st.json', '03': 'C:/Projetos/pc2026/trabalho/m03/items_st.json', '04': 'C:/Projetos/pc2026/trabalho/m04/items_st.json', '05': 'C:/Projetos/pc2026/trabalho/m05/items_st.json'}
PM = {'01': 'C:/Projetos/pc2026/trabalho/jan/pm.json', '02': 'C:/Projetos/pc2026/trabalho/m02/pm.json', '03': 'C:/Projetos/pc2026/trabalho/m03/pm.json', '04': 'C:/Projetos/pc2026/trabalho/m04/pm.json', '05': 'C:/Projetos/pc2026/trabalho/m05/pm.json'}
S = dict(b=ParagraphStyle('b', fontName='Helvetica', fontSize=10, leading=14.5, alignment=4),
         h1=ParagraphStyle('h1', fontName='Helvetica-Bold', fontSize=14, leading=18, textColor=AZ, spaceAfter=4),
         h2=ParagraphStyle('h2', fontName='Helvetica-Bold', fontSize=11, leading=14, textColor=AZ, spaceBefore=8, spaceAfter=4),
         t=ParagraphStyle('t', fontName='Helvetica', fontSize=7.2, leading=8.6), tr=ParagraphStyle('tr', fontName='Helvetica', fontSize=7.2, leading=8.6, alignment=TA_RIGHT),
         tb=ParagraphStyle('tb', fontName='Helvetica-Bold', fontSize=7.2, leading=8.6, textColor=colors.white), s=ParagraphStyle('s', fontName='Helvetica', fontSize=8.5, leading=11, textColor=CZ))
P = Paragraph
def tbl(data, widths, extra=()):
    t = Table(data, colWidths=widths, repeatRows=1)
    st = [('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('LINEBELOW', (0, 0), (-1, -1), 0.25, colors.HexColor('#D0D7DE')), ('BACKGROUND', (0, 0), (-1, 0), AZ),
          ('TOPPADDING', (0, 0), (-1, -1), 2.2), ('BOTTOMPADDING', (0, 0), (-1, -1), 2.2), ('LEFTPADDING', (0, 0), (-1, -1), 3), ('RIGHTPADDING', (0, 0), (-1, -1), 3)]
    for r in range(2, len(data), 2): st.append(('BACKGROUND', (0, r), (-1, r), colors.HexColor('#F5F8FA')))
    t.setStyle(TableStyle(st + list(extra))); return t
def hdr(c): return [P('<b>%s</b>' % x, S['tb']) for x in c]
months = []
for x in meta:
    it = json.load(open(SRC[x['m']])); pm = json.load(open(PM[x['m']]))
    pend = [i for i in it if i['st'] == 'pendente']; esp = [i for i in it if i['st'] == 'especie']
    months.append((x, pend, esp, pm))
tp = sum(len(p) for _, p, _, _ in months); tv = sum(i['valor'] for _, p, _, _ in months for i in p)
ts = sum(len(e) for _, _, e, _ in months); tsv = sum(i['valor'] for _, _, e, _ in months for i in e)
def deco(c, d):
    c.saveState(); c.drawImage(LOGO, 15 * mm, H - 22 * mm, 13 * mm, 13 * mm, mask='auto')
    c.setFont('Helvetica-Bold', 8.5); c.setFillColor(AZ); c.drawString(31 * mm, H - 15 * mm, 'CONDOMÍNIO RESIDENCIAL PARQUE PARAÍSO DAS ÁGUAS')
    c.setFont('Helvetica', 7.5); c.setFillColor(CZ); c.drawString(31 * mm, H - 19 * mm, 'CNPJ 24.353.432/0001-44 · Relatório de pendências da prestação de contas · janeiro a maio de 2026')
    c.setStrokeColor(VD); c.setLineWidth(1.2); c.line(15 * mm, H - 24 * mm, W - 15 * mm, H - 24 * mm)
    c.setFont('Helvetica', 7); c.drawCentredString(W / 2, 10 * mm, 'Página %d' % d.page); c.restoreState()
doc = SimpleDocTemplate('C:/Projetos/pc2026/saida/RELATORIO DE PENDENCIAS - PRESTACAO DE CONTAS JAN A MAI 2026.pdf', pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=30 * mm, bottomMargin=18 * mm,
                        title='Relatório de pendências - prestação de contas jan a mai 2026', author='NBN Gestão e Negócios')
st = []
st.append(P('Maceió/AL, 14 de dezembro de 2026.', ParagraphStyle('d', parent=S['b'], alignment=TA_RIGHT)))
st += [Spacer(1, 6 * mm), P('Ao Sr. %s<br/>Síndico' % NOMES['sindico_jan_mai'] + ' do Condomínio Residencial Parque Paraíso das Águas no período de janeiro a maio de 2026', S['b']), Spacer(1, 6 * mm)]
st.append(P('<b>Assunto: Solicitação de documentos para a prestação de contas de janeiro a maio de 2026</b>', S['b'])); st.append(Spacer(1, 4 * mm))
for t in ['Prezado Senhor,',
          'Na conferência da movimentação da conta corrente do Condomínio no SICOOB (cooperativa 3360-0, conta 55.249-6), cada pagamento do período foi confrontado com o extrato bancário, com o comprovante de pagamento e com o documento que o justifica (nota fiscal, recibo, holerite, fatura ou guia). Os saldos e os comprovantes bancários conferem integralmente com o extrato.',
          'Permanecem, contudo, <b>%d pagamentos sem documento de suporte, no valor de %s</b>, e <b>%d saques em espécie, no valor de %s, sem comprovação da aplicação do dinheiro</b>, totalizando <b>%s</b>. Os lançamentos estão relacionados, mês a mês, nas páginas seguintes.' % (tp, brl(tv), ts, brl(tsv), brl(tv + tsv)),
          'Nos termos do art. 1.348, inciso VIII, do Código Civil, compete ao síndico prestar contas à assembleia, anualmente e quando exigidas. Assim, solicitamos a apresentação dos documentos indicados <b>no prazo de 15 (quinze) dias corridos</b> a contar do recebimento deste relatório, para que a prestação de contas do período possa ser concluída e submetida à assembleia.',
          'Os documentos podem ser entregues à administração do Condomínio ou ao contador, identificando em cada um o número do lançamento indicado neste relatório. A documentação apresentada será juntada ao caderno de prestação de contas do respectivo mês.']:
    st += [P(t, S['b']), Spacer(1, 3 * mm)]
st.append(P('Orientações para os documentos', S['h2']))
for t in ['<b>Notas fiscais e recibos</b> devem estar em nome do Condomínio (CNPJ 24.353.432/0001-44), com data, descrição do serviço ou produto, valor e assinatura ou identificação de quem recebeu.',
          '<b>Pagamentos a empregados</b> devem ser comprovados com holerite ou recibo assinado (salário, férias, 13º, vale-alimentação) e com as guias de encargos (FGTS, INSS/DCTFWeb) correspondentes.',
          '<b>Saques em espécie</b> devem ser comprovados com as notas e recibos das despesas pagas com o dinheiro sacado.',
          '<b>Faturas de energia, gás e seguro</b> pagas por boleto devem ser acompanhadas da fatura ou apólice correspondente.']:
    st += [P('•&nbsp; ' + t, S['b']), Spacer(1, 1.5 * mm)]
st += [Spacer(1, 10 * mm), P('Atenciosamente,', S['b']), Spacer(1, 14 * mm),
       P('_______________________________________<br/>' + NOMES['sindico_atual'] + '<br/>Síndico do Condomínio Residencial Parque Paraíso das Águas', S['b']), Spacer(1, 6 * mm),
       P('Conferência elaborada por NBN Gestão e Negócios LTDA.', S['s']), PageBreak()]
st.append(P('Resumo das pendências por mês', S['h1']))
r = [hdr(['Mês', 'Período', 'Pagamentos sem documento', 'Valor', 'Saques em espécie', 'Valor', 'Total pendente'])]
for x, p, e, _ in months:
    r.append([P('<b>%s/2026</b>' % x['nome'], S['t']), P('%s a %s' % (x['ini'][:5], x['fim'][:5]), S['t']), P(str(len(p)), S['tr']), P(brl(sum(i['valor'] for i in p)), S['tr']), P(str(len(e)), S['tr']), P(brl(sum(i['valor'] for i in e)), S['tr']), P('<b>%s</b>' % brl(sum(i['valor'] for i in p + e)), S['tr'])])
r.append([P('<b>Total</b>', S['t']), '', P('<b>%d</b>' % tp, S['tr']), P('<b>%s</b>' % brl(tv), S['tr']), P('<b>%d</b>' % ts, S['tr']), P('<b>%s</b>' % brl(tsv), S['tr']), P('<b>%s</b>' % brl(tv + tsv), S['tr'])])
st += [tbl(r, [24 * mm, 22 * mm, 26 * mm, 26 * mm, 22 * mm, 22 * mm, 30 * mm], [('BACKGROUND', (0, len(r) - 1), (-1, len(r) - 1), colors.HexColor('#DCEBC4'))]), Spacer(1, 4 * mm)]
# by category
from collections import defaultdict
cat = defaultdict(lambda: [0, 0.0])
for _, p, e, _ in months:
    for i in p + e: cat[i['cat']][0] += 1; cat[i['cat']][1] += i['valor']
st.append(P('Pendências por natureza da despesa', S['h2']))
r = [hdr(['Natureza', 'Lançamentos', 'Valor'])] + [[P(k, S['t']), P(str(n), S['tr']), P(brl(v), S['tr'])] for k, (n, v) in sorted(cat.items(), key=lambda x: -x[1][1])]
st += [tbl(r, [110 * mm, 30 * mm, 34 * mm]), Spacer(1, 3 * mm)]
st.append(P('O número de cada lançamento corresponde ao do caderno de prestação de contas do mês, onde estão o comprovante bancário e a ficha de conferência (coluna “Pág.”).', S['s']))
for x, p, e, pm in months:
    st.append(PageBreak()); st.append(P('%s de 2026 — %d pendências · %s' % (x['nome'], len(p) + len(e), brl(sum(i['valor'] for i in p + e))), S['h1']))
    st.append(P('Período do extrato: %s a %s.' % (x['ini'], x['fim']), S['s']))
    st.append(P('Pagamentos sem documento de suporte', S['h2']))
    r = [hdr(['Nº', 'Data', 'Favorecido', 'CPF/CNPJ', 'Valor', 'Documento a apresentar', 'Pág.'])]
    for i in p:
        extra = ' <font color="#B3261E">(documento apresentado foi recusado)</font>' if (i.get('note') or '').startswith('Validação') else ''
        r.append([P('%03d' % i['seq'], S['t']), P(i['data'], S['t']), P(esc(i['fav']), S['t']), P(esc(i['docfav'] or ''), S['t']), P(brl(i['valor']), S['tr']), P(esc(i['sup']) + extra, S['t']), P(str(pm[str(i['seq'])][0]), S['tr'])])
    r.append(['', '', P('<b>Subtotal</b>', S['t']), '', P('<b>%s</b>' % brl(sum(i['valor'] for i in p)), S['tr']), '', ''])
    st.append(tbl(r, [9 * mm, 15 * mm, 50 * mm, 25 * mm, 19 * mm, 47 * mm, 9 * mm]))
    if e:
        st.append(P('Saques em espécie sem comprovação da aplicação', S['h2']))
        r = [hdr(['Nº', 'Data', 'Operação', 'Valor', 'Documento a apresentar', 'Pág.'])] + [[P('%03d' % i['seq'], S['t']), P(i['data'], S['t']), P('Saque Banco24Horas', S['t']), P(brl(i['valor']), S['tr']), P('Notas e recibos das despesas pagas com o valor sacado', S['t']), P(str(pm[str(i['seq'])][0]), S['tr'])] for i in e]
        r.append(['', '', P('<b>Subtotal</b>', S['t']), P('<b>%s</b>' % brl(sum(i['valor'] for i in e)), S['tr']), '', ''])
        st.append(tbl(r, [9 * mm, 15 * mm, 40 * mm, 20 * mm, 81 * mm, 9 * mm]))
    if x['m'] == '01':
        st.append(Spacer(1, 3 * mm)); st.append(P('Em janeiro, a relação manuscrita de aplicação dos saques apresentada soma R$ 7.719,97, para R$ 8.640,00 sacados, e há documentos apenas para R$ 2.785,97.', S['s']))
doc.build(st, onFirstPage=deco, onLaterPages=deco)
print(tp, round(tv, 2), ts, round(tsv, 2))
