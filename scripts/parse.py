import openpyxl, json, re, subprocess
def val(s):
    s=s.replace('\xa0','').replace(' ','')
    neg = s.startswith('-'); s=s.strip('-')
    sign = s[-1]; num=float(s[:-1].replace('.','').replace(',','.'))
    return -num if neg or sign=='D' else num
ws=openpyxl.load_workbook('src/extrato.xlsx').active
rows=[r for r in ws.iter_rows(values_only=True)][2:]
ext=[]
for r in rows:
    d,doc,h,v=r
    if d and d!='' and h and 'SALDO' not in h:
        ext.append(dict(data=d,doc=doc or '',hist=h.strip(),valor=val(v),det=[]))
    elif d=='' and ext and h:
        ext[-1]['det'].append(h.strip())
ext.reverse()
ws=openpyxl.load_workbook('src/pix.xlsx').active
pix=[]
for r in ws.iter_rows(min_row=10,values_only=True):
    if r[0] and re.match(r'\d\d/\d\d/\d{4}',str(r[0])):
        pix.append(dict(dh=r[0],id=r[1],tipo=r[2].replace('\n',' '),nome=r[3],chave=r[4].replace('\n',' '),inst=r[5],desc=r[6],txid=r[7],valor=float(r[8].replace('R$','').replace('\xa0','').replace('.','').replace(',','.'))))
# pdf pages
pages={}
for i in range(1,64):
    t=subprocess.run(['pdftotext','-layout','-f',str(i),'-l',str(i),'src/pix.pdf','-'],capture_output=True,text=True).stdout
    m=re.search(r'ID Transa..o:\s+(\S+)',t); pages[m.group(1)]=i
for p in pix: p['pag']=pages.get(p['id'])
json.dump(dict(ext=ext,pix=pix),open('work/data.json','w'),ensure_ascii=False,indent=1)
cr=sum(e['valor'] for e in ext if e['valor']>0); db=sum(e['valor'] for e in ext if e['valor']<0)
print(len(ext),'cred',round(cr,2),'deb',round(db,2),'net',round(cr+db,2))
pe=[e for e in ext if e['hist']=='PIX EMITIDO OUTRA IF']
print('pix extrato',len(pe),round(sum(e['valor'] for e in pe),2),'pix list',len(pix),round(sum(p['valor'] for p in pix),2))
print('missing pages',[p['id'] for p in pix if not p['pag']])
from collections import Counter
print(Counter(e['hist'] for e in ext))
