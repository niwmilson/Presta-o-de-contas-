import json, io, datetime as dt
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image, KeepTogether
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT
from pypdf import PdfReader, PdfWriter
W,H=A4
AZ=colors.HexColor('#1B6FA8'); AZC=colors.HexColor('#E8F1F8'); VD=colors.HexColor('#7FAE2E'); VM=colors.HexColor('#B3261E'); VMC=colors.HexColor('#FBE9E7'); CZ=colors.HexColor('#5F6B73'); OKC=colors.HexColor('#2E7D32')
items=json.load(open('work/items.json')); D=json.load(open('work/data.json')); ext=D['ext']
CP=json.load(open('work/comp.json')); byid={c['id']:c for c in CP if c['id']}; byag={c['ag']:c for c in CP if c['ag']}
byag['4012408']=[c for c in CP if c['pag']==38][0]
SUPB={'EQUATORIAL':('Energia elétrica','Fatura de energia (conta de luz) da unidade consumidora'),'GAS DE ALAGOAS':('Gás canalizado','Fatura de gás (Algás) do período'),'HDI':('Seguro predial','Apólice/endosso e boleto do seguro (HDI)')}
for it in items:
    if it['tipo']=='PIX': it['cpag']=byid[it['idt']]['pag']; it['top']=560
    elif it['tipo']=='BOLETO':
        c=byag[it['idt']]; it['cpag']=c['pag']; it['top']=400; it['comp']=True
        it['fav']=c['benef']; it['docfav']=c['benef_doc']
        for k,(cat,sup) in SUPB.items():
            if k in c['benef']: it['cat']=cat; it['sup']=sup
    elif it['tipo']=='TRIBUTO':
        it['cpag']=38; it['top']=560; it['comp']=True; it['fav']='Receita Federal do Brasil – DARF'; it['sup']='DARF + declaração DCTFWeb/apuração que originou o débito'
assert all(it.get('cpag') for it in items if it['tipo'] in ('PIX','BOLETO','TRIBUTO'))
import subprocess, re as _re
_EXT=[subprocess.run(['pdftotext','-layout','-f',str(p),'-l',str(p),'src/sicoob.pdf','-'],capture_output=True,text=True).stdout for p in range(1,6)]
def _brl0(v): return f'{v:,.2f}'.replace(',','X').replace('.',',').replace('X','.')
for it in items:
    pat=_re.compile(r'^\s*'+it['data_ext'][:5]+r'\s+'+_re.escape(str(it['idt']))+r'\b.*R\$ '+_re.escape(_brl0(it['valor']))+'D',_re.M)
    it['extpg']=next((k for k,t in enumerate(_EXT) if pat.search(t)),None)
assert all(it['extpg'] is not None for it in items if it['tipo'] in ('TARIFA','COTA')), [it for it in items if it['extpg'] is None and it['tipo']=='TARIFA']
EXT_START=[0]
LOGO='work/logo.jpg'
def brl(v): return 'R$ '+f'{v:,.2f}'.replace(',','X').replace('.',',').replace('X','.')
def esc(s): return s.replace('&','&amp;').replace('<','&lt;')
COND='CONDOMÍNIO RESIDENCIAL PARQUE PARAÍSO DAS ÁGUAS'
ss=dict(
 h1=ParagraphStyle('h1',fontName='Helvetica-Bold',fontSize=15,textColor=AZ,spaceAfter=4,leading=19),
 h2=ParagraphStyle('h2',fontName='Helvetica-Bold',fontSize=11,textColor=AZ,spaceBefore=8,spaceAfter=4),
 b=ParagraphStyle('b',fontName='Helvetica',fontSize=9.5,leading=13,alignment=4),
 t=ParagraphStyle('t',fontName='Helvetica',fontSize=7,leading=8.4),
 tb=ParagraphStyle('tb',fontName='Helvetica-Bold',fontSize=7,leading=8.4,textColor=colors.white),
 tr=ParagraphStyle('tr',fontName='Helvetica',fontSize=7,leading=8.4,alignment=TA_RIGHT),
 s=ParagraphStyle('s',fontName='Helvetica',fontSize=8,leading=10,textColor=CZ),
)
P=Paragraph
# ---------- financial summary numbers
sal_ant=-8.46
cred=[e for e in ext if e['valor']>0]
def sumh(pred): return round(sum(e['valor'] for e in cred if pred(e)),2)
ent=[('Repasses da garantidora – LLZ Solução Cobrança S.A. (TED)',sumh(lambda e:'TED' in e['hist'])),
     ('Liquidação de boletos de cobrança',sumh(lambda e:'LIQUIDAÇÃO' in e['hist'])),
     ('PIX recebido de condômino (Apto 305 Bl. 03)',sumh(lambda e:'PIX RECEBIDO' in e['hist'])),
     ('Outros créditos (estorno de IOF)',sumh(lambda e:'OUTROS' in e['hist']))]
tot_ent=round(sum(v for _,v in ent),2)
from collections import OrderedDict
cats=OrderedDict()
for it in items: cats.setdefault(it['cat'],[0,0.0]); cats[it['cat']][0]+=1; cats[it['cat']][1]+=it['valor']
tot_sai=round(sum(it['valor'] for it in items),2)
sal_fin=round(sal_ant+tot_ent-tot_sai,2)
assert abs(sal_fin-(-8.38))<0.005
pend=[i for i in items if not i['ok_sup']]
semcomp=[i for i in items if i['comp'] is False]

def tbl(data,widths,head=True,zebra=True,extra=()):
    t=Table(data,colWidths=widths,repeatRows=1 if head else 0)
    st=[('FONT',(0,0),(-1,-1),'Helvetica',7),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('LINEBELOW',(0,0),(-1,-1),0.25,colors.HexColor('#D0D7DE')),
        ('TOPPADDING',(0,0),(-1,-1),2),('BOTTOMPADDING',(0,0),(-1,-1),2),('LEFTPADDING',(0,0),(-1,-1),3),('RIGHTPADDING',(0,0),(-1,-1),3)]
    if head: st+=[('BACKGROUND',(0,0),(-1,0),AZ)]
    if zebra:
        for r in range(1 if head else 0,len(data)):
            if r%2==0: st.append(('BACKGROUND',(0,r),(-1,r),colors.HexColor('#F5F8FA')))
    t.setStyle(TableStyle(st+list(extra))); return t

def front(pmap, start_extrato, toc):
    buf=io.BytesIO()
    def deco(c,doc):
        if doc.page==1: return
        c.saveState(); c.drawImage(LOGO,15*mm,H-22*mm,13*mm,13*mm,mask='auto')
        c.setFont('Helvetica-Bold',8.5); c.setFillColor(AZ); c.drawString(31*mm,H-15*mm,COND)
        c.setFont('Helvetica',7.5); c.setFillColor(CZ); c.drawString(31*mm,H-19*mm,'Prestação de Contas · Competência Janeiro/2026 · CNPJ 24.353.432/0001-44')
        c.setStrokeColor(VD); c.setLineWidth(1.2); c.line(15*mm,H-24*mm,W-15*mm,H-24*mm); c.restoreState()
    doc=SimpleDocTemplate(buf,pagesize=A4,leftMargin=15*mm,rightMargin=15*mm,topMargin=30*mm,bottomMargin=18*mm)
    st=[]
    # cover drawn by deco page1 via flowables
    st.append(Spacer(1,25*mm)); st.append(Image(LOGO,70*mm,70*mm)); st.append(Spacer(1,14*mm))
    st.append(P('PRESTAÇÃO DE CONTAS',ParagraphStyle('c1',fontName='Helvetica-Bold',fontSize=26,alignment=TA_CENTER,textColor=AZ,leading=30)))
    st.append(P('Competência: JANEIRO / 2026',ParagraphStyle('c2',fontName='Helvetica-Bold',fontSize=15,alignment=TA_CENTER,textColor=VD,leading=22,spaceBefore=6)))
    st.append(Spacer(1,14*mm))
    cs=ParagraphStyle('c3',fontName='Helvetica',fontSize=10.5,alignment=TA_CENTER,leading=15,textColor=colors.HexColor('#33414A'))
    st.append(P('<b>'+COND+'</b><br/>CNPJ 24.353.432/0001-44 · Maceió/AL',cs))
    st.append(Spacer(1,6*mm))
    st.append(P('Conta corrente SICOOB Leste · Cooperativa 3360-0 · Conta 55.249-6<br/>Período: 01/01/2026 a 31/01/2026',cs))
    st.append(Spacer(1,30*mm))
    st.append(P('Elaborado por NBN Gestão e Negócios LTDA · Emitido em 11/12/2026',ParagraphStyle('c4',fontName='Helvetica',fontSize=8.5,alignment=TA_CENTER,textColor=CZ)))
    st.append(PageBreak())
    # sumario
    st.append(P('SUMÁRIO',ss['h1'])); st.append(Spacer(1,4*mm))
    rows=[]
    for lvl,txt,pg in toc:
        rows.append([P(('&nbsp;'*6 if lvl else '')+('<b>%s</b>'%txt if not lvl else txt),ParagraphStyle('x',fontName='Helvetica',fontSize=10 if not lvl else 9,leading=13)),P(str(pg),ParagraphStyle('y',fontName='Helvetica-Bold' if not lvl else 'Helvetica',fontSize=10 if not lvl else 9,alignment=TA_RIGHT))])
    t=Table(rows,colWidths=[160*mm,20*mm]); t.setStyle(TableStyle([('LINEBELOW',(0,0),(-1,-1),0.3,colors.HexColor('#D0D7DE')),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
    st.append(t); st.append(Spacer(1,8*mm))
    st.append(P('<b>Organização do caderno.</b> Os lançamentos de saída estão numerados de 001 a %03d, em ordem cronológica crescente da data de pagamento. Na seção de comprovantes, cada lançamento traz o comprovante bancário seguido de sua ficha de conferência; o documento de suporte (recibo ou nota fiscal) deve ser inserido imediatamente após o comprovante do respectivo número. Tarifas e encargos bancários, cujo suporte é o próprio extrato, também têm ficha própria, marcada como OK.'%len(items),ss['b']))
    st.append(PageBreak())
    # 1 resumo
    st.append(P('1. RESUMO FINANCEIRO DO MÊS',ss['h1']))
    r=[['Descrição','Valor']]
    r.append([P('<b>Saldo anterior (29/12/2025)</b>',ss['t']),P('<b>%s</b>'%brl(sal_ant),ss['tr'])])
    for k,v in ent: r.append([P('(+) '+k,ss['t']),P(brl(v),ss['tr'])])
    r.append([P('<b>Total de entradas</b>',ss['t']),P('<b>%s</b>'%brl(tot_ent),ss['tr'])])
    for k,(n,v) in sorted(cats.items(),key=lambda x:-x[1][1]): r.append([P('(–) %s (%d lanç.)'%(k,n),ss['t']),P(brl(v),ss['tr'])])
    r.append([P('<b>Total de saídas</b>',ss['t']),P('<b>%s</b>'%brl(tot_sai),ss['tr'])])
    r.append([P('<b>Saldo final (31/01/2026)</b>',ss['t']),P('<b>%s</b>'%brl(sal_fin),ss['tr'])])
    r[0]=[P('<b>Descrição</b>',ss['tb']),P('<b>Valor</b>',ParagraphStyle('q',parent=ss['tb'],alignment=TA_RIGHT))]
    n=len(r)
    st.append(tbl(r,[140*mm,40*mm],zebra=False,extra=[('BACKGROUND',(0,1),(-1,1),AZC),('BACKGROUND',(0,6),(-1,6),AZC),('BACKGROUND',(0,n-2),(-1,n-2),AZC),('BACKGROUND',(0,n-1),(-1,n-1),colors.HexColor('#DCEBC4'))]))
    st.append(Spacer(1,3*mm))
    st.append(P('Conferência: saldo anterior + entradas – saídas = saldo final informado pelo SICOOB (%s). O extrato fecha sem diferença. Os 63 PIX emitidos (%s) conferem um a um com o relatório de PIX do banco.'%(brl(sal_fin),brl(sum(i['valor'] for i in items if i['tipo']=='PIX'))),ss['s']))
    st.append(P('Pontos de atenção',ss['h2']))
    sq=[i for i in items if i['tipo']=='SAQUE']
    pts=['<b>Saques em espécie:</b> %d saques no Banco24Horas, totalizando %s, sem qualquer comprovação de aplicação do numerário.'%(len(sq),brl(sum(i['valor'] for i in sq))),
         '<b>Boletos:</b> os %d títulos (%s) foram identificados pelos comprovantes SICOOB: Equatorial (energia, 8), Algás (gás, 1) e HDI Seguros (1). Faltam as faturas/apólice correspondentes.'%(len([i for i in items if i['tipo']=='BOLETO']),brl(sum(i['valor'] for i in items if i['tipo']=='BOLETO'))),
         '<b>Pagamentos a pessoas físicas:</b> %s em PIX a pessoas físicas sem recibo ou holerite. Caso se trate de folha de pagamento, devem ser apresentados holerites, recibos de férias/13º e respectivas guias.'%brl(cats['Pessoa física'][1]),
         '<b>Saldo negativo:</b> a conta encerrou o mês negativa (%s) e houve cobrança de juros por adiantamento a depositante.'%brl(sal_fin)]
    for p_ in pts: st.append(P('•&nbsp; '+p_,ss['b'])); st.append(Spacer(1,1.5*mm))
    st.append(PageBreak())
    # 2 pendencias
    st.append(P('2. DOCUMENTOS PENDENTES',ss['h1']))
    box=Table([[P('<b>%d de %d lançamentos de saída estão sem documento de suporte</b> (recibo ou nota fiscal), somando <b>%s</b> de %s pagos no mês. Destes, <b>%d</b> não têm comprovante bancário individual (saques em espécie e compra com cartão de débito), constando apenas no extrato.'%(len(pend),len(items),brl(sum(i['valor'] for i in pend)),brl(tot_sai),len(semcomp)),ParagraphStyle('bx',fontName='Helvetica',fontSize=9.5,leading=13,textColor=VM))]],colWidths=[180*mm])
    box.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),VMC),('BOX',(0,0),(-1,-1),0.8,VM),('LEFTPADDING',(0,0),(-1,-1),8),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7)]))
    st.append(box); st.append(Spacer(1,2*mm))
    st.append(P('Os documentos listados abaixo devem ser apresentados pela gestão responsável pelo período, para inserção no caderno logo após o comprovante do respectivo lançamento.',ss['s'])); st.append(Spacer(1,3*mm))
    r=[[P('<b>%s</b>'%h,ss['tb']) for h in ['Nº','Data pgto.','Favorecido','CPF/CNPJ','Valor','Documento exigido','Falta','Pág.']]]
    for i in pend:
        falta='Suporte' if i['comp'] else 'Comprovante + suporte'
        r.append([P('%03d'%i['seq'],ss['t']),P(i['data'],ss['t']),P(esc(i['fav']),ss['t']),P(i['docfav'],ss['t']),P(brl(i['valor']),ss['tr']),P(i['sup'],ss['t']),P('<font color="#B3261E">%s</font>'%falta,ss['t']),P(str(pmap.get(i['seq'],'')),ss['tr'])])
    r.append(['','',P('<b>TOTAL PENDENTE</b>',ss['t']),'',P('<b>%s</b>'%brl(sum(i['valor'] for i in pend)),ss['tr']),'','',''])
    st.append(tbl(r,[9*mm,15*mm,45*mm,24*mm,20*mm,38*mm,20*mm,9*mm]))
    st.append(PageBreak())
    # 3 OK
    okl=[i for i in items if i['ok_sup']]
    st.append(P('3. LANÇAMENTOS REGULARES (OK)',ss['h1']))
    box=Table([[P('<b>%d lançamentos estão regulares</b>, somando <b>%s</b>: são débitos do próprio SICOOB (tarifas, IOF, juros e integralização de cota-capital), cujo comprovante e suporte é o extrato bancário. Cada um tem sua ficha na seção de comprovantes, na ordem cronológica.'%(len(okl),brl(sum(i['valor'] for i in okl))),ParagraphStyle('bo',fontName='Helvetica',fontSize=9.5,leading=13,textColor=OKC))]],colWidths=[180*mm])
    box.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),colors.HexColor('#E8F5E9')),('BOX',(0,0),(-1,-1),0.8,OKC),('LEFTPADDING',(0,0),(-1,-1),8),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7)]))
    st.append(box); st.append(Spacer(1,4*mm))
    r=[[P('<b>%s</b>'%h,ss['tb']) for h in ['Nº','Data','Descrição','Doc. banco','Valor','Comprovante / suporte','Situação','Pág.']]]
    for i in okl:
        r.append([P('%03d'%i['seq'],ss['t']),P(i['data'],ss['t']),P(esc(i['fav']),ss['t']),P(str(i['idt']),ss['t']),P(brl(i['valor']),ss['tr']),P('Extrato SICOOB, pág. %s'%(start_extrato+i['extpg'] if start_extrato else ''),ss['t']),P('<font color="#2E7D32"><b>OK</b></font>',ss['t']),P(str(pmap.get(i['seq'],'')),ss['tr'])])
    r.append(['','',P('<b>TOTAL REGULAR</b>',ss['t']),'',P('<b>%s</b>'%brl(sum(i['valor'] for i in okl)),ss['tr']),'','',''])
    st.append(tbl(r,[9*mm,16*mm,58*mm,18*mm,18*mm,34*mm,15*mm,12*mm]))
    st.append(PageBreak())
    # 4 sequencial
    st.append(P('4. RELATÓRIO SEQUENCIAL DE PAGAMENTOS',ss['h1']))
    st.append(P('Todos os débitos do mês, em ordem cronológica crescente de pagamento. “Data pgto.” é a data/hora da transação; “Extrato” é a data em que o SICOOB lançou o débito (PIX feitos em fim de semana são lançados no dia útil seguinte).',ss['s'])); st.append(Spacer(1,3*mm))
    r=[[P('<b>%s</b>'%h,ss['tb']) for h in ['Nº','Data pgto.','Extrato','Favorecido','CPF/CNPJ','Valor','Compr.','Suporte','Pág.']]]
    ok='<font color="#2E7D32">OK</font>'; no='<font color="#B3261E">PENDENTE</font>'
    for i in items:
        comp={True:ok,False:'<font color="#B3261E">FALTA</font>',None:'<font color="#2E7D32">Extrato</font>'}[i['comp']]
        sup='<font color="#2E7D32">OK</font>' if i['ok_sup'] else no
        r.append([P('%03d'%i['seq'],ss['t']),P(i['data']+(' '+i['hora'] if i['hora'] else ''),ss['t']),P(i['data_ext'][:5],ss['t']),P(esc(i['fav']),ss['t']),P(i['docfav'],ss['t']),P(brl(i['valor']),ss['tr']),P(comp,ss['t']),P(sup,ss['t']),P(str(pmap.get(i['seq'],'')),ss['tr'])])
    r.append(['','','',P('<b>TOTAL DE SAÍDAS</b>',ss['t']),'',P('<b>%s</b>'%brl(tot_sai),ss['tr']),'','',''])
    st.append(tbl(r,[9*mm,21*mm,11*mm,50*mm,25*mm,20*mm,12*mm,17*mm,9*mm]))
    secs={}
    class Mark(Spacer):
        def __init__(s,k): super().__init__(0,0); s.k=k
        def draw(s): secs[s.k]=s.canv.getPageNumber()
    # insert marks
    out=[]
    for f in st:
        out.append(f)
    # find headers to mark
    final=[]
    for f in out:
        if isinstance(f,Paragraph) and f.style.name=='h1':
            final.append(Mark(f.text))
        final.append(f)
    doc.build(final,onFirstPage=deco,onLaterPages=deco)
    return buf.getvalue(), secs

def ficha_fields(c,i,y0,full):
    # draws ficha box starting at top y0
    x=20*mm; w=W-40*mm
    rows=[('Data do pagamento',i['data']+(' às '+i['hora'] if i['hora'] else '')),('Lançado no extrato em',i['data_ext']),('Favorecido',i['fav']),('CPF/CNPJ',i['docfav'] or '—'),
          ('Valor',brl(i['valor'])),('Natureza',i['cat']),('ID / documento bancário',i['idt'] or '—'),('Documento de suporte exigido',i['sup'])]
    h=12*mm+len(rows)*6.2*mm+30*mm
    c.setFillColor(colors.white); c.setStrokeColor(AZ); c.setLineWidth(1); c.roundRect(x,y0-h,w,h,3*mm,fill=1,stroke=1)
    c.setFillColor(AZ); c.roundRect(x,y0-10*mm,w,10*mm,3*mm,fill=1,stroke=0); c.rect(x,y0-10*mm,w,4*mm,fill=1,stroke=0)
    c.setFillColor(colors.white); c.setFont('Helvetica-Bold',11); c.drawString(x+5*mm,y0-6.8*mm,'FICHA DE CONFERÊNCIA')
    c.setFont('Helvetica-Bold',13); c.drawRightString(x+w-5*mm,y0-7*mm,'LANÇAMENTO Nº %03d'%i['seq'])
    y=y0-17*mm
    for k,v in rows:
        c.setFont('Helvetica',8.5); c.setFillColor(CZ); c.drawString(x+5*mm,y,k)
        c.setFont('Helvetica-Bold',9); c.setFillColor(colors.black)
        v=str(v); 
        while c.stringWidth(v,'Helvetica-Bold',9)>w-62*mm: v=v[:-2]
        c.drawString(x+55*mm,y,v); y-=6.2*mm
    # status
    y-=2*mm
    def status(lbl,txt,ok_):
        nonlocal y
        col=OKC if ok_ else VM
        c.setFillColor(colors.HexColor('#E8F5E9') if ok_ else VMC); c.setStrokeColor(col); c.roundRect(x+5*mm,y-6*mm,w-10*mm,8.5*mm,1.5*mm,fill=1,stroke=1)
        c.setFillColor(col); c.setFont('Helvetica-Bold',9); c.drawString(x+8*mm,y-2.6*mm,lbl); c.setFont('Helvetica',8.5); c.drawString(x+55*mm,y-2.6*mm,txt); y-=11*mm
    if i['comp'] is None: status('COMPROVANTE BANCÁRIO','Débito comprovado pelo extrato SICOOB (pág. %d deste caderno)'%(EXT_START[0]+i['extpg']),True)
    elif i['comp']: status('COMPROVANTE BANCÁRIO','Presente — comprovante SICOOB nesta página',True)
    else: status('COMPROVANTE BANCÁRIO','NÃO LOCALIZADO — lançamento identificado apenas no extrato',False)
    status('DOCUMENTO DE SUPORTE','PENDENTE — inserir após esta página: '+('recibo' if 'Recibo' in i['sup'] else 'nota fiscal' if 'fiscal' in i['sup'].lower() else 'fatura' if 'Fatura' in i['sup'] else 'apólice' if 'Apólice' in i['sup'] else 'guia DARF'),False) if not i['ok_sup'] else status('DOCUMENTO DE SUPORTE','OK — próprio extrato bancário (tarifa/encargo/cota do banco)',True)

def overlays_and_fichas():
    pix=PdfReader('src/comp.pdf'); pages=[]
    for i in items:
        if i.get('cpag'):
            b=io.BytesIO(); c=canvas.Canvas(b,pagesize=(594.96,841.92)); ficha_fields(c,i,i['top'],False); c.save()
            pg=pix.pages[i['cpag']-1]; pg.merge_page(PdfReader(b).pages[0]); pages.append((i['seq'],pg))
        else:
            b=io.BytesIO(); c=canvas.Canvas(b,pagesize=A4)
            c.drawImage(LOGO,15*mm,H-22*mm,13*mm,13*mm,mask='auto'); c.setFont('Helvetica-Bold',8.5); c.setFillColor(AZ); c.drawString(31*mm,H-15*mm,COND)
            c.setFont('Helvetica',7.5); c.setFillColor(CZ); c.drawString(31*mm,H-19*mm,'Prestação de Contas · Competência Janeiro/2026'); c.setStrokeColor(VD); c.setLineWidth(1.2); c.line(15*mm,H-24*mm,W-15*mm,H-24*mm)
            ficha_fields(c,i,H-35*mm,True)
            c.setFont('Helvetica-Oblique',8.5); c.setFillColor(CZ)
            if i['comp'] is None:
                c.drawString(20*mm,H-150*mm,'Lançamento regular: débito automático do SICOOB, sem documento externo. Suporte é o próprio extrato bancário.')
                c.save(); pages.append((i['seq'],PdfReader(b).pages[0])); continue
            c.drawString(20*mm,H-150*mm,'Operação sem comprovante individual emitido pelo internet banking (saque/cartão): consta apenas no extrato.')
            c.drawString(20*mm,H-155*mm,'Solicitar à gestão do período os documentos que comprovem a aplicação do valor.')
            c.save(); pages.append((i['seq'],PdfReader(b).pages[0]))
    return pages

comp_pages=overlays_and_fichas()
ext_pages=PdfReader('src/sicoob.pdf').pages
def run(nfront_guess):
    start_ext=nfront_guess+1; start_comp=start_ext+len(ext_pages)
    pmap={seq:start_comp+k for k,(seq,_) in enumerate(comp_pages)}
    return start_ext,start_comp,pmap
# pass 1
fb,secs=front({},0,[(0,'x',0)]*8)
nf=len(PdfReader(io.BytesIO(fb)).pages)
for _ in range(3):
    se,sc,pmap=run(nf)
    toc=[(0,'1. Resumo financeiro do mês',secs.get('1. RESUMO FINANCEIRO DO MÊS')),(0,'2. Documentos pendentes',secs.get('2. DOCUMENTOS PENDENTES')),(0,'3. Lançamentos regulares (OK)',secs.get('3. LANÇAMENTOS REGULARES (OK)')),(0,'4. Relatório sequencial de pagamentos',secs.get('4. RELATÓRIO SEQUENCIAL DE PAGAMENTOS')),
         (0,'5. Extrato bancário SICOOB – conta 55.249-6',se),(0,'6. Comprovantes bancários e documentos de suporte',sc),
         (1,'Lançamentos 001 a 050 (02/01 a 14/01)',sc),(1,'Lançamentos 051 a %03d (14/01 a 28/01)'%len(items),pmap[min(k for k in pmap if k>=51)])]
    fb,secs=front(pmap,se,toc)
    n2=len(PdfReader(io.BytesIO(fb)).pages)
    if n2==nf: break
    nf=n2
EXT_START[0]=se; comp_pages=overlays_and_fichas()
w=PdfWriter()
for p in PdfReader(io.BytesIO(fb)).pages: w.add_page(p)
for p in ext_pages: w.add_page(p)
for _,p in comp_pages: w.add_page(p)
total=len(w.pages)
for k,p in enumerate(w.pages):
    if k==0: continue
    b=io.BytesIO(); pw,ph=float(p.mediabox.width),float(p.mediabox.height); c=canvas.Canvas(b,pagesize=(pw,ph))
    c.setFont('Helvetica',7); c.setFillColor(CZ); c.drawCentredString(pw/2,30,'Paraíso das Águas · Prestação de Contas 01/2026 · Página %d de %d'%(k+1,total)); c.save()
    p.merge_page(PdfReader(b).pages[0])
w.add_metadata({'/Title':'Prestação de Contas Janeiro 2026 - Cond. Paraíso das Águas','/Author':'NBN Gestão e Negócios'})
import os; os.makedirs('out',exist_ok=True)
fn='out/01- COND. PARAISO DAS AGUAS - JANEIRO 2026.pdf'
w.write(fn); print(fn,total,'front',nf,secs)
