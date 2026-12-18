import json, datetime as dt
D=json.load(open('work/data.json'))
ext=D['ext']; pix=D['pix']
def d(s): return dt.datetime.strptime(s,'%d/%m/%Y')
for i,e in enumerate(ext): e['i']=i; e['used']=False
def digits(s): return ''.join(c for c in s if c.isdigit())
for p in sorted(pix,key=lambda p:dt.datetime.strptime(p['dh'],'%d/%m/%Y %H:%M:%S')):
    pd_=dt.datetime.strptime(p['dh'][:10],'%d/%m/%Y'); pk=digits(p['chave']) if ('CPF' in p['chave'] or 'CNPJ' in p['chave']) else None
    cands=[e for e in ext if e['hist']=='PIX EMITIDO OUTRA IF' and not e['used'] and abs(-e['valor']-p['valor'])<0.005 and d(e['data'])>=pd_]
    best=None
    for e in cands:
        ed=digits(e['det'][1]) if len(e['det'])>1 else ''
        if pk and ed and ed==pk: best=e;break
    if not best: best=min(cands,key=lambda e:d(e['data']))
    best['used']=True; p['ext']=best['i']; p['docfav']=best['det'][1] if len(best['det'])>1 else ''
print([ (p['nome'],p['docfav']) for p in pix if not p['docfav']])
# Classification
def sup_pix(p):
    n=p['nome'].upper(); doc=p['docfav']
    if 'RECEITA FEDERAL' in n: return ('Tributo federal','Guia DARF/DCTFWeb com código de barras')
    if 'CEF MATRIZ' in n: return ('Encargo trabalhista','Guia do FGTS Digital (GFD)')
    if 'ADVOCACIA' in n: return ('Serviços jurídicos','NFS-e ou recibo de honorários + contrato')
    if '0001' in doc or '0058' in doc: return ('Fornecedor PJ','Nota fiscal (NFS-e/NF-e)')
    return ('Pessoa física','Recibo assinado (ou holerite, se empregado)')
items=[]
for p in pix:
    e=ext[p['ext']]; cat,sup=sup_pix(p)
    items.append(dict(ts=dt.datetime.strptime(p['dh'],'%d/%m/%Y %H:%M:%S').isoformat(),data=p['dh'][:10],hora=p['dh'][11:16],data_ext=e['data'],tipo='PIX',
      fav=p['nome'],docfav=p['docfav'],valor=p['valor'],cat=cat,sup=sup,comp=True,pix_pag=p['pag'],idt=p['id'],inst=p['inst'],obs=(p['desc'] if p['desc']!='-' else '')))
TAR={'TARIFA ENVIO PIX','TARIFA COBRANÇA','SAQUE TERMINAL','DÉBITO PACOTE SERVIÇOS','DÉB.IOF','JUROS ADIANT.DEPOSITANTE'}
for e in ext:
    if e['valor']>=0 or e['hist']=='PIX EMITIDO OUTRA IF': continue
    h=e['hist']; base=dict(ts=d(e['data']).replace(hour=23,minute=59).isoformat()+f"{e['i']:03d}",data=e['data'],hora='',data_ext=e['data'],valor=-e['valor'],docfav='',idt=e['doc'],pix_pag=None,inst='',obs='')
    if h in TAR:
        nm={'SAQUE TERMINAL':'Tarifa de saque em terminal','DÉBITO PACOTE SERVIÇOS':'Pacote de serviços bancários','DÉB.IOF':'IOF','JUROS ADIANT.DEPOSITANTE':'Juros s/ adiantamento a depositante (saldo negativo)'}.get(h,h.title())
        base.update(tipo='TARIFA',fav='SICOOB – '+nm,cat='Tarifas e encargos bancários',sup='Próprio extrato bancário',comp=None)
    elif h.startswith('DEB.PARCELAS'):
        base.update(tipo='COTA',fav='SICOOB – Integralização de cota-capital',cat='Cota-capital cooperativa',sup='Próprio extrato bancário',comp=None)
    elif h.startswith('DÉB.TIT.COMPE'):
        base.update(tipo='BOLETO',fav='Beneficiário não identificado no extrato (título compensação)',cat='Pagamento de boleto',sup='Boleto + nota fiscal correspondente',comp=False)
    elif 'TRIBUTOS' in h:
        base.update(tipo='TRIBUTO',fav='Receita Federal do Brasil (débito convênio)',cat='Tributo federal',sup='Guia DARF/DCTFWeb',comp=False)
    elif 'SAQUE' in h:
        base.update(tipo='SAQUE',fav='Saque em espécie – Banco24Horas',cat='Saque em espécie',sup='Recibos/notas que comprovem a aplicação do numerário',comp=False)
    elif 'VISA' in h:
        base.update(tipo='CARTAO',fav='Casa Vieira Pátio (compra no débito)',cat='Compra com cartão de débito',sup='Cupom fiscal / nota fiscal',comp=False)
    else: raise Exception(h)
    items.append(base)
items.sort(key=lambda x:x['ts'])
for n,it in enumerate(items,1):
    it['seq']=n
    it['ok_sup']= it['sup'].startswith('Próprio extrato')
json.dump(items,open('work/items.json','w'),ensure_ascii=False,indent=1)
print(len(items), round(sum(i['valor'] for i in items),2), 'pend', sum(not i['ok_sup'] for i in items), round(sum(i['valor'] for i in items if not i['ok_sup']),2))
from collections import defaultdict
c=defaultdict(float)
for i in items: c[i['cat']]+=i['valor']
for k,v in sorted(c.items(),key=lambda x:-x[1]): print(k,round(v,2))
