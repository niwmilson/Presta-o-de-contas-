import subprocess,re,json
n=74; out=[]
for i in range(1,n+1):
    t=subprocess.run(['pdftotext','-layout','-f',str(i),'-l',str(i),'src/comp.pdf','-'],capture_output=True,text=True).stdout
    title=[l.strip() for l in t.splitlines() if 'COMPROVANTE' in l]
    d={'pag':i,'title':' '.join(title)}
    m=re.search(r'ID Transa..o\s+(\S+)',t); d['id']=m.group(1) if m else None
    m=re.search(r'agendamento:\s+(\d+)',t); d['ag']=m.group(1) if m else None
    vals=re.findall(r'(?:Valor|Pago:|Valor Total|Valor pago)[^\n]*?R\$\s*([\d\.,]+)',t); d['val']=vals[-1] if vals else None
    m=re.search(r'Nome/Raz.o Social:\s+(.+)',t); d['benef']=m.group(1).strip() if m else None
    m=re.search(r'Benefici.rio:[\s\S]*?CPF/CNPJ:\s+(\S+)',t); d['benef_doc']=m.group(1) if m else None
    if not d['id'] and not d['ag']: d['raw']=t[:2500]
    out.append(d)
json.dump(out,open('work/comp.json','w'),ensure_ascii=False,indent=1)
for d in out:
    if not d['id']: print(json.dumps({k:v for k,v in d.items()},ensure_ascii=False)[:2700])
print(sum(1 for d in out if d['id']))
