"""Converte as imagens img/MM/pNNN.jpg geradas por sysdata.py (jan–mai) em pacotes img/MM/kNN.json
e troca as referências em data/MM.json para 'pk:MM:NN:pNNN' (o formato usado pelo script.js).
Uso: python scripts/pack_imgs.py 01 02 03 04 05"""
import json, glob, os, base64, re, sys
S = 'C:/Projetos/pc2026/sistema'; PACK = 24
for M in sys.argv[1:]:
    d = json.load(open(f'{S}/data/{M}.json'))
    files = sorted(glob.glob(f'{S}/img/{M}/p*.jpg')); idx = {os.path.basename(f)[:-4]: n for n, f in enumerate(files)}
    packs = {}
    for f in files:
        k = os.path.basename(f)[:-4]
        packs.setdefault(idx[k] // PACK, {})[k] = 'data:image/jpeg;base64,' + base64.b64encode(open(f, 'rb').read()).decode()
    for k, v in packs.items(): json.dump(v, open(f'{S}/img/{M}/k{k:02d}.json', 'w'))
    conv = lambda p: p if p.startswith('pk:') else (lambda k: 'pk:%s:%02d:%s' % (M, idx[k] // PACK, k))(re.search(r'(p\d+)\.jpg', p).group(1))
    for i in d['items']:
        i['ci'] = conv(i['ci'])
        for x in i['docs']: x['i'] = conv(x['i'])
    json.dump(d, open(f'{S}/data/{M}.json', 'w'), ensure_ascii=False)
    for f in files: os.remove(f)
    print(M, len(files), 'páginas em', len(packs), 'pacotes')
