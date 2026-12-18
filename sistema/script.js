{
const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const brl = v => 'R$ ' + (+v).toLocaleString('pt-BR', {minimumFractionDigits: 2, maximumFractionDigits: 2});
const na = n => String(n).padStart(3, '0');
const LBL = {ressalva: 'RESSALVA', pendente: 'PENDENTE', especie: 'ESPÉCIE', ok: 'OK', banco: 'OK · BANCO'};
const DLBL = {aceito: 'Aceito', recusado: 'Recusado', justificado: 'Justificado'};
const SLUG = {'01': 'jan', '02': 'fev', '03': 'mar', '04': 'abr', '05': 'mai', '06': 'jun', '07': 'jul', '08': 'ago', '09': 'set', '10': 'out', '11': 'nov', '12': 'dez'};
const PKS = {};
const IS = x => x && x.startsWith('pk:') ? `data-pk="${x}"` : `src="${x}"`;
function hydrate(el) {
  el.querySelectorAll('img[data-pk]').forEach(im => {
    const [, m, k, p] = im.dataset.pk.split(':'); const u = 'img/' + m + '/k' + k + '.json';
    (PKS[u] = PKS[u] || fetch(u).then(r => r.json())).then(j => { im.src = j[p]; }).catch(() => { im.alt = 'Imagem indisponível'; });
  });
}
const BYSLUG = Object.fromEntries(Object.entries(SLUG).map(([k, v]) => [v, k]));
const DEC = {}, ANX = {}, NAMES = {}, DATA = {};   // DEC[m][n], ANX[m][n]
let META = [], M = null, ITEMS = [], tab = 'duvida', cur = null, view = 'doc';
let db = null, col = null, acol = null, gcol = null, assets = null, usr = null, MYID = null; let GEST = []; let editG = null; const RELS = {}; let rcol = null, downloads = null, RM = null;
const decOf = (m, n) => (DEC[m] || {})[n];
const anxOf = (m, n) => (ANX[m] || {})[n] || [];
// effective situation after decisions
function eff(m, i) {
  const d = decOf(m, i.n);
  if (d) return d.dec === 'recusado' ? 'pendente' : 'regular';
  return (i.s === 'ok' || i.s === 'banco') ? 'regular' : (i.s === 'pendente' ? 'pendente' : 'duvida');
}
const TABS = [['duvida', 'Em dúvida', i => eff(M, i) === 'duvida'], ['pendente', 'Sem documento', i => eff(M, i) === 'pendente'],
  ['anexos', 'Com anexo novo', i => anxOf(M, i.n).length > 0], ['decididos', 'Decididos', i => !!decOf(M, i.n)],
  ['ok', 'Regulares', i => eff(M, i) === 'regular'], ['todos', 'Todos', () => true]];
const docKey = (m, n) => m === '01' ? 'l' + n : 'm' + m + '_l' + n;   // Jan keeps its original ids

async function loadMonth(m) {
  if (!DATA[m]) {
    $('#list').innerHTML = '<p class="empty">Carregando ' + esc(META.find(x => x.m === m)?.nome || '') + '…</p>';
    const r = await fetch('data/' + m + '.json'); DATA[m] = (await r.json()).items;
  }
  return DATA[m];
}
function stats(m, items) {
  const s = {regular: [0, 0], duvida: [0, 0], pendente: [0, 0]}; let anx = 0, dec = 0;
  for (const i of items) { const e = eff(m, i); s[e][0]++; s[e][1] += i.v; anx += anxOf(m, i.n).length; if (decOf(m, i.n)) dec++; }
  return {s, anx, dec};
}
function nav() {
  const g = location.hash === '#gestoes';
  $('#months').innerHTML = [`<a href="#geral" ${M || g || RM || location.hash === '#documentos' ? '' : 'aria-current="page"'}>Visão geral</a>`].concat(META.map(x => `<a href="#${SLUG[x.m]}" ${(M === x.m || RM === x.m) ? 'aria-current="page"' : ''}>${esc(x.nome)}</a>`)).concat([`<a href="#documentos" ${location.hash === '#documentos' ? 'aria-current="page"' : ''}>Documentos do período</a>`, `<a href="#gestoes" ${g ? 'aria-current="page"' : ''}>Gestões e responsáveis</a>`]).join('');
}
function meterBox(cells) { $('#meter').innerHTML = cells.map(([b, s]) => `<div><b>${esc(b)}</b><span>${esc(s)}</span></div>`).join(''); }
function barBox(parts) { $('#bar').innerHTML = parts.map(([w, c]) => `<i style="width:${w}%;background:${c}"></i>`).join(''); }

async function renderGeral() {
  $('#mhead').innerHTML = '<h2>Visão geral de 2026</h2><p>Situação de cada mês depois das decisões registradas. Clique no mês para conferir os lançamentos.</p>';
  $('#tools').hidden = true; $('#list').hidden = true; $('#geral').hidden = false;
  for (const x of META) await loadMonth(x.m);
  let T = {ent: 0, sai: 0, n: 0, reg: 0, duv: 0, pen: 0, penv: 0, anx: 0};
  const rows = META.map(x => {
    const st = stats(x.m, DATA[x.m]); const tot = x.n;
    T.ent += x.ent || 0; T.sai += x.sai; T.n += tot; T.reg += st.s.regular[0]; T.duv += st.s.duvida[0]; T.pen += st.s.pendente[0]; T.penv += st.s.pendente[1]; T.anx += st.anx;
    const w = k => (100 * st.s[k][0] / tot).toFixed(1);
    return `<tr><td><a href="#${SLUG[x.m]}">${esc(x.nome)}</a><div class="hint">${esc(x.ini)} a ${esc(x.fim)}</div>${x.obs ? `<div class="hint" style="color:var(--am)">${esc(x.obs)}</div>` : ''}</td><td class="r">${x.ent == null ? '—' : brl(x.ent)}</td><td class="r">${brl(x.sai)}</td><td class="r">${x.sf == null ? '<span class="hint">sem extrato</span>' : brl(x.sf)}</td>
      <td class="r">${tot}</td><td class="r" style="color:var(--ok)">${st.s.regular[0]}</td><td class="r" style="color:var(--am)">${st.s.duvida[0]}</td><td class="r" style="color:var(--vm)">${st.s.pendente[0]}<div class="hint">${brl(st.s.pendente[1])}</div></td>
      <td class="r">${st.anx}</td><td><div class="prog"><i style="width:${w('regular')}%;background:var(--ok)"></i><i style="width:${w('duvida')}%;background:var(--am)"></i><i style="width:${w('pendente')}%;background:var(--vm)"></i></div></td></tr>`;
  }).join('');
  $('#geral').innerHTML = `<div class="scroll"><table class="gt stack"><thead><tr><th>Mês</th><th class="r">Entradas</th><th class="r">Saídas</th><th class="r">Saldo final</th><th class="r">Lanç.</th><th class="r">Regulares</th><th class="r">Em dúvida</th><th class="r">Pendentes</th><th class="r">Anexos novos</th><th>Situação</th></tr></thead>
    <tbody>${rows}</tbody><tfoot><tr><td>Total</td><td class="r">${brl(T.ent)}</td><td class="r">${brl(T.sai)}</td><td></td><td class="r">${T.n}</td><td class="r">${T.reg}</td><td class="r">${T.duv}</td><td class="r">${T.pen}</td><td class="r">${T.anx}</td><td></td></tr></tfoot></table></div>
    <p class="note"><b>Contas do condomínio no SICOOB Leste (3360-0):</b> Principal 55.249-6 (base desta conferência) · Salário 526.710.139-7 (recebe transferências da principal para folha e benefícios; extratos só em junho e outubro) · Taxa Extra de 12 parcelas 526.710.625-9 (nenhum extrato na pasta). <b>Dezembro/2026</b> ainda não entrou: a pasta tem só 5 notas (piscina e notas de Lucas e Nathalia de novembro), sem extrato nem comprovantes.</p><p class="note">Regulares incluem os débitos do próprio banco e os documentos aceitos ou justificados. “Anexos novos” são documentos enviados por aqui que ainda serão inseridos nos cadernos em PDF: peça ao Claude para atualizar o relatório.</p>`;
  meterBox([[META.length + ' meses', 'janeiro a ' + META[META.length - 1].nome.toLowerCase() + ' de 2026'], [T.reg + ' de ' + T.n, 'lançamentos regulares'], [T.pen, 'pendentes · ' + brl(T.penv)], [T.anx, 'anexos aguardando inclusão']]);
  barBox([[100 * T.reg / T.n, 'var(--ok)'], [100 * T.duv / T.n, 'var(--am)'], [100 * T.pen / T.n, 'var(--vm)']]);
}
const CARGOS = ['Síndico', 'Subsíndico', 'Conselheiro fiscal', 'Conselheiro consultivo', 'Suplente do conselho', 'Administradora', 'Contador', 'Outro'];
const monthRange = m => { const x = META.find(y => y.m === m); return ['2026-' + m + '-01', '2026-' + m + '-31']; };
const fmtD = d => d ? d.split('-').reverse().join('/') : '';
const gestOf = m => { const [a, b] = monthRange(m); return GEST.filter(g => g.inicio && g.inicio <= b && (!g.fim || g.fim >= a)).sort((x, y) => x.inicio < y.inicio ? -1 : 1); };
const sind = g => (g.membros || []).find(p => p.cargo === 'Síndico');
function pendText(ms, titulo, dest) {
  const L = [];
  let tot = 0, n = 0;
  for (const m of ms) {
    const x = META.find(y => y.m === m), it = (DATA[m] || []).filter(i => eff(m, i) !== 'regular');
    if (!it.length) continue;
    const sub = it.reduce((a, i) => a + i.v, 0); tot += sub; n += it.length;
    L.push('', `*${x.nome}/2026* – ${it.length} pendências – ${brl(sub)}`);
    for (const i of it) L.push(`• ${na(i.n)} – ${i.d} – ${i.f} – ${brl(i.v)} – falta: ${i.s === 'especie' ? 'comprovar a aplicação do dinheiro sacado' : (i.x || 'documento de suporte').toLowerCase()}`);
    const dp = typeof docsPend === 'function' ? docsPend(m) : []; if (dp.length) L.push('', `Documentos do período (${x.nome}):`, ...dp);
  }
  const head = [`*${titulo}*`, `Condomínio Residencial Parque Paraíso das Águas`, '', dest ? `Prezado(a) ${dest},` : 'Prezados,', '',
    `Na conferência da prestação de contas, ${n} lançamentos (${brl(tot)}) estão sem documento de suporte. Pedimos a apresentação dos documentos abaixo, em nome do Condomínio (CNPJ 24.353.432/0001-44), indicando o número de cada lançamento.`];
  return head.concat(L, ['', 'Atenciosamente,', 'Administração do Condomínio']).join('\n');
}
function openDlg(t, sub, text) { $('#dt').textContent = t; $('#ds').textContent = sub; $('#dtext').textContent = text; $('#dhint').textContent = ''; $('#dlg').classList.add('open'); $('#shade2').classList.add('open'); $('#dcopy').focus(); }
function closeDlg() { $('#dlg').classList.remove('open'); $('#shade2').classList.remove('open'); }
function renderResp() {
  if (!M) return;
  const gs = gestOf(M);
  $('#resp').innerHTML = `<b>Responsáveis do período</b>` + (gs.length ? gs.map(g => `<div><span class="hint">${esc(g.nome || 'Gestão')} · ${esc(fmtD(g.inicio))} a ${esc(g.fim ? fmtD(g.fim) : 'atual')}${(g.atas || []).length ? ' · ' : ''}</span>${(g.atas || []).map(a => `<a href="/_blob/${encodeURIComponent(a.id)}" target="_blank" rel="noopener">${esc(a.tipo || 'Ata')}${a.data ? ' de ' + esc(fmtD(a.data)) : ''}</a>`).join(' · ')}
    <div class="ppl">${(g.membros || []).map(p => `<span>${esc(p.nome)} <em>${esc(p.cargo)}</em></span>`).join('') || '<span class="hint">Sem membros cadastrados.</span>'}</div></div>`).join('') : '<span class="hint">Nenhuma gestão cadastrada para este mês. Cadastre em <a href="#gestoes">Gestões e responsáveis</a>.</span>')
    + `<div class="acts2"><a class="btn pri" href="#rel-${SLUG[M]}" style="text-decoration:none;display:inline-flex;align-items:center">Relatório de pendências do mês</a><button class="btn" id="bpend">Texto para WhatsApp</button><button class="btn" id="bpasta">Atualizar pela pasta</button><a class="lnk" href="#gestoes">Editar gestões</a></div>`;
  $('#resp').insertAdjacentHTML('beforeend', '<div id="pasta"></div>'); $('#bpasta').onclick = () => checkPasta(M);
  if (PASTA_RES[M]) drawPasta(M);
  $('#bpend').onclick = () => { const g = gestOf(M)[0], s1 = g && sind(g); openDlg('Pendências de ' + META.find(y => y.m === M).nome, 'Texto pronto para WhatsApp ou e-mail', pendText([M], 'Pendências da prestação de contas', s1 ? s1.nome : '')); };
}
function relStatus(m, i) {
  const d = decOf(m, i.n), ax = anxOf(m, i.n).length;
  if (d && d.dec !== 'recusado') return 'r';
  if (d && d.dec === 'recusado') return ax ? 'a' : 'x';
  if (i.s === 'ok' || i.s === 'banco') return null;
  return ax ? 'a' : 'p';
}
const RLBL = {p: 'Pendente', a: 'Apresentado – em análise', r: 'Resolvido', x: 'Recusado – reapresentar'};
function relData(m) {
  const it = DATA[m] || [], L = {p: [], a: [], r: [], x: []};
  for (const i of it) { const s = relStatus(m, i); if (s) L[s].push(i); }
  return L;
}
const sumv = l => l.reduce((a, i) => a + i.v, 0);
const addDays = (d, n) => { const x = new Date(d + 'T12:00:00'); x.setDate(x.getDate() + n); return x; };
function falta(i) { return i.s === 'especie' ? 'Notas e recibos das despesas pagas com o valor sacado' : (i.x || 'Documento de suporte'); }
function renderRel() {
  const keep = ['rdest', 'renvio', 'rprazo'].map(id => document.getElementById(id)).filter(Boolean).map(e => [e.id, e.value]), fid = document.activeElement?.id;
  renderRel0();
  if (RM && keep.length && ['rdest', 'renvio', 'rprazo'].includes(fid)) { for (const [id, v] of keep) document.getElementById(id).value = v; document.getElementById(fid)?.focus(); }
}
function renderRel0() {
  const m = RM, x = META.find(y => y.m === m), L = relData(m), g = gestOf(m), s1 = g.length ? sind(g[0]) : null;
  const tot = L.p.length + L.a.length + L.r.length + L.x.length, pct = tot ? Math.round(100 * L.r.length / tot) : 100;
  const R0 = RELS[m] || {}, prazo = +(R0.prazo || 15);
  let pz = '';
  if (R0.envio) { const fim = addDays(R0.envio, prazo), hoje = new Date(); const dd = Math.ceil((fim - hoje) / 864e5); pz = `Enviado em ${fmtD(R0.envio)} · prazo até ${fim.toLocaleDateString('pt-BR')} · ` + (dd >= 0 ? `faltam ${dd} dia${dd === 1 ? '' : 's'}` : `<b style="color:var(--vm)">vencido há ${-dd} dia${dd === -1 ? '' : 's'}</b>`); }
  const row = i => { const st = relStatus(m, i), d = decOf(m, i.n); return `<tr><td>${na(i.n)}</td><td>${esc(i.d)}</td><td>${esc(i.f)}<div class="hint">${esc(i.c)}</div></td><td class="r">${brl(i.v)}</td><td>${esc(st === 'r' ? (d?.txt || DLBL[d?.dec] || '') : falta(i))}${st === 'x' && d?.txt ? '<div class="hint">Motivo da recusa: ' + esc(d.txt) + '</div>' : ''}</td><td><span class="st st-${st}">${RLBL[st]}</span>${st === 'a' ? '<div class="hint">' + anxOf(m, i.n).length + ' anexo(s)</div>' : ''}</td></tr>`; };
  const pend = L.x.concat(L.p).sort((a, b) => a.n - b.n), an = L.a.sort((a, b) => a.n - b.n), ok = L.r.sort((a, b) => a.n - b.n);
  $('#mhead').innerHTML = `<h2>Relatório de pendências – ${esc(x.nome)}/2026</h2><p>Atualizado automaticamente com as decisões e os documentos registrados no sistema.</p>`;
  meterBox([[pend.length, 'pendentes · ' + brl(sumv(pend))], [an.length, 'apresentados em análise · ' + brl(sumv(an))], [ok.length, 'resolvidos · ' + brl(sumv(ok))], [pct + '%', 'concluído']]);
  barBox([[100 * ok.length / (tot || 1), 'var(--ok)'], [100 * an.length / (tot || 1), 'var(--am)'], [100 * pend.length / (tot || 1), 'var(--vm)']]);
  $('#rel').innerHTML = `<div class="ctl"><label>Destinatário<input id="rdest" value="${esc(R0.dest || (s1 ? s1.nome : ''))}" placeholder="Nome do responsável"></label><label>Data de envio<input type="date" id="renvio" value="${esc(R0.envio || '')}"></label><label>Prazo (dias)<input type="number" id="rprazo" min="1" max="90" value="${prazo}" style="width:90px"></label><button class="btn" id="rsave">Salvar envio</button>
      <button class="btn pri" id="rpdf">Baixar PDF</button><button class="btn" id="rwa">Copiar para WhatsApp</button><a class="lnk" href="#${SLUG[m]}">Abrir conferência do mês</a><span class="hint" id="rmsg"></span></div>
    ${pz ? `<div class="dl">${pz}</div>` : ''}
    <div class="doc"><h3>Ainda pendentes (${pend.length} · ${brl(sumv(pend))})</h3>${pend.length ? `<div class="scroll"><table class="rt stack"><thead><tr><th>Nº</th><th>Data</th><th>Favorecido</th><th>Valor</th><th>Documento a apresentar</th><th>Situação</th></tr></thead><tbody>${pend.map(row).join('')}</tbody></table></div>` : '<p class="hint">Nenhuma pendência neste mês.</p>'}</div>
    <div class="doc"><h3>Apresentados, aguardando análise (${an.length} · ${brl(sumv(an))})</h3>${an.length ? `<div class="scroll"><table class="rt stack"><thead><tr><th>Nº</th><th>Data</th><th>Favorecido</th><th>Valor</th><th>Documento solicitado</th><th>Situação</th></tr></thead><tbody>${an.map(row).join('')}</tbody></table></div>` : '<p class="hint">Nenhum documento novo aguardando análise. Documentos anexados na conferência aparecem aqui até serem aceitos ou recusados.</p>'}</div>
    <div class="doc"><h3>Resolvidos (${ok.length} · ${brl(sumv(ok))})</h3>${ok.length ? `<div class="scroll"><table class="rt stack"><thead><tr><th>Nº</th><th>Data</th><th>Favorecido</th><th>Valor</th><th>Justificativa</th><th>Situação</th></tr></thead><tbody>${ok.map(row).join('')}</tbody></table></div>` : '<p class="hint">Nenhum item resolvido ainda.</p>'}</div>`;
  $('#rsave').onclick = async () => {
    const rec = {m, dest: $('#rdest').value.trim(), envio: $('#renvio').value, prazo: +$('#rprazo').value || 15, em: new Date().toLocaleString('pt-BR'), por: MYID || ''};
    RELS[m] = rec; renderRel();
    try { if (rcol) await rcol.doc('m' + m).set(rec); $('#rmsg').textContent = 'Envio registrado.'; } catch (e) { $('#rmsg').textContent = 'Não foi possível salvar: ' + (e.message || e); }
  };
  $('#rwa').onclick = async () => {
    const t = relText(m, $('#rdest').value.trim());
    try { await navigator.clipboard.writeText(t); $('#rmsg').textContent = 'Texto copiado.'; } catch (e) { openDlg('Relatório de ' + x.nome, 'Selecione e copie', t); }
  };
  $('#rpdf').onclick = () => relPdf(m, $('#rdest').value.trim());
}
function relText(m, dest) {
  const x = META.find(y => y.m === m), L = relData(m), pend = L.x.concat(L.p).sort((a, b) => a.n - b.n), R0 = RELS[m] || {};
  const out = [`*Pendências da prestação de contas – ${x.nome}/2026*`, 'Condomínio Residencial Parque Paraíso das Águas', `Situação em ${new Date().toLocaleDateString('pt-BR')}`, '', dest ? `Prezado(a) ${dest},` : 'Prezados,', '',
    `Resolvidos: *${L.r.length}* · Em análise: *${L.a.length}* · Pendentes: *${pend.length}* (${brl(sumv(pend))})`];
  if (R0.envio) out.push(`Prazo: até ${addDays(R0.envio, +(R0.prazo || 15)).toLocaleDateString('pt-BR')}`);
  if (pend.length) { out.push('', '*Documentos ainda pendentes:*'); for (const i of pend) out.push(`• ${na(i.n)} – ${i.d} – ${i.f} – ${brl(i.v)} – ${relStatus(m, i) === 'x' ? 'documento recusado, reapresentar: ' : ''}${falta(i).toLowerCase()}`); }
  else out.push('', '*Não há pendências neste mês.*');
  out.push('', 'Os documentos devem estar em nome do Condomínio (CNPJ 24.353.432/0001-44), indicando o número do lançamento.', '', 'Atenciosamente,', 'Administração do Condomínio');
  return out.join('\n');
}
function loadScript(src) { return new Promise((ok, no) => { if (document.querySelector('script[src="' + src + '"]')) return ok(); const s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = no; document.head.appendChild(s); }); }
async function relPdf(m, dest) {
  $('#rmsg').textContent = 'Gerando PDF…';
  try {
    await loadScript('https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js');
    await loadScript('https://cdnjs.cloudflare.com/ajax/libs/jspdf-autotable/3.8.2/jspdf.plugin.autotable.min.js');
    const {jsPDF} = window.jspdf, doc = new jsPDF({unit: 'mm', format: 'a4'});
    const x = META.find(y => y.m === m), L = relData(m), pend = L.x.concat(L.p).sort((a, b) => a.n - b.n), R0 = RELS[m] || {};
    const AZ = [27, 111, 168];
    doc.setFont('helvetica', 'bold'); doc.setFontSize(11); doc.setTextColor(...AZ); doc.text('CONDOMÍNIO RESIDENCIAL PARQUE PARAÍSO DAS ÁGUAS', 15, 15);
    doc.setFont('helvetica', 'normal'); doc.setFontSize(8); doc.setTextColor(95); doc.text('CNPJ 24.353.432/0001-44 · Conta SICOOB 55.249-6', 15, 19.5);
    doc.setDrawColor(127, 174, 46); doc.setLineWidth(0.6); doc.line(15, 22, 195, 22);
    doc.setTextColor(20); doc.setFont('helvetica', 'bold'); doc.setFontSize(15); doc.text(`Relatório de pendências – ${x.nome}/2026`, 15, 32);
    doc.setFont('helvetica', 'normal'); doc.setFontSize(9.5);
    let y = 38; const line = t => { const ls = doc.splitTextToSize(t, 180); doc.text(ls, 15, y); y += ls.length * 4.6; };
    line(`Situação em ${new Date().toLocaleString('pt-BR')} · período do extrato ${x.ini} a ${x.fim}`);
    if (dest) line('Destinatário: ' + dest);
    if (R0.envio) line(`Enviado em ${fmtD(R0.envio)} · prazo de ${R0.prazo || 15} dias, até ${addDays(R0.envio, +(R0.prazo || 15)).toLocaleDateString('pt-BR')}`);
    y += 2;
    doc.autoTable({startY: y, theme: 'grid', styles: {fontSize: 9}, headStyles: {fillColor: AZ}, head: [['Situação', 'Lançamentos', 'Valor']],
      body: [['Pendentes', pend.length, brl(sumv(pend))], ['Apresentados, em análise', L.a.length, brl(sumv(L.a))], ['Resolvidos', L.r.length, brl(sumv(L.r))]], columnStyles: {1: {halign: 'right'}, 2: {halign: 'right'}}, margin: {left: 15, right: 15}});
    y = doc.lastAutoTable.finalY + 6;
    const tab = (title, list, col5) => {
      doc.setFont('helvetica', 'bold'); doc.setFontSize(11); doc.setTextColor(...AZ); doc.text(`${title} (${list.length} · ${brl(sumv(list))})`, 15, y); doc.setTextColor(20);
      if (!list.length) { doc.setFont('helvetica', 'normal'); doc.setFontSize(9); doc.text('Nenhum item.', 15, y + 5); y += 12; return; }
      doc.autoTable({startY: y + 2, theme: 'striped', styles: {fontSize: 7.5, cellPadding: 1.4}, headStyles: {fillColor: AZ}, margin: {left: 15, right: 15},
        head: [['Nº', 'Data', 'Favorecido', 'CPF/CNPJ', 'Valor', col5, 'Situação']],
        body: list.map(i => { const st = relStatus(m, i), d = decOf(m, i.n); return [na(i.n), i.d, i.f, i.c, brl(i.v), st === 'r' ? (d?.txt || DLBL[d?.dec] || '') : falta(i) + (st === 'x' && d?.txt ? ' (recusado: ' + d.txt + ')' : ''), RLBL[st]]; }),
        columnStyles: {0: {cellWidth: 9}, 1: {cellWidth: 17}, 2: {cellWidth: 42}, 3: {cellWidth: 24}, 4: {cellWidth: 20, halign: 'right'}, 6: {cellWidth: 22}}});
      y = doc.lastAutoTable.finalY + 7;
    };
    tab('Ainda pendentes', pend, 'Documento a apresentar'); tab('Apresentados, aguardando análise', L.a.sort((a, b) => a.n - b.n), 'Documento solicitado'); tab('Resolvidos', L.r.sort((a, b) => a.n - b.n), 'Justificativa');
    const n = doc.getNumberOfPages();
    for (let k = 1; k <= n; k++) { doc.setPage(k); doc.setFontSize(7.5); doc.setTextColor(120); doc.text(`Paraíso das Águas · Pendências ${m}/2026 · página ${k} de ${n}`, 105, 290, {align: 'center'}); }
    const blob = doc.output('blob'), fn = `Pendencias ${m}-2026 Paraiso das Aguas ${new Date().toLocaleDateString('pt-BR').replace(/\//g, '-')}.pdf`;
    if (!downloads) { $('#rmsg').textContent = 'Download indisponível para o seu acesso.'; return; }
    await downloads.save({filename: fn, data: blob}); $('#rmsg').textContent = 'PDF gerado: ' + fn;
  } catch (e) { $('#rmsg').textContent = 'Não foi possível gerar o PDF: ' + (e?.message || e); }
}
function blankG() { return {nome: '', inicio: '', fim: '', membros: [{cargo: 'Síndico', nome: '', cpf: '', contato: ''}], atas: [], obs: ''}; }
function renderGest() {
  const cards = GEST.slice().sort((a, b) => (a.inicio || '') < (b.inicio || '') ? 1 : -1).map(g => {
    const ms = META.filter(x => gestOf(x.m).some(y => y.key === g.key)).map(x => x.nome);
    return `<article class="gcard"><h3>${esc(g.nome || 'Gestão')}</h3><div class="per">Mandato: ${esc(fmtD(g.inicio) || '—')} a ${esc(g.fim ? fmtD(g.fim) : 'atual')} · meses do sistema: ${esc(ms.join(', ') || 'nenhum')}</div>
      <table>${(g.membros || []).map(p => `<tr><td><b>${esc(p.cargo)}</b></td><td>${esc(p.nome)}</td><td>${esc(p.cpf || '')}</td><td>${esc(p.contato || '')}</td></tr>`).join('')}</table>
      <div>${(g.atas || []).map(a => `<a class="lnk" href="/_blob/${encodeURIComponent(a.id)}" target="_blank" rel="noopener">${esc(a.tipo || 'Ata')}${a.data ? ' de ' + esc(fmtD(a.data)) : ''} (${esc(a.nome)})</a>`).join(' · ') || '<span class="hint">Nenhuma ata anexada.</span>'}</div>
      ${g.obs ? `<div class="hint">${esc(g.obs)}</div>` : ''}
      <div class="acts2" style="display:flex;gap:8px;flex-wrap:wrap"><button class="btn" data-ge="${esc(g.key)}">Editar</button><button class="btn" data-gp="${esc(g.key)}">Pendências desta gestão para enviar</button></div></article>`;
  }).join('');
  $('#gest').innerHTML = (editG ? formG() : `<div><button class="btn pri" id="gnew">Cadastrar gestão</button></div>`) + (cards || '<p class="hint">Nenhuma gestão cadastrada ainda.</p>');
  if (editG) bindForm(); else $('#gnew').onclick = () => { editG = blankG(); renderGest(); };
}
function formG() {
  const g = editG;
  return `<form class="form" id="gform"><b>${g.key ? 'Editar gestão' : 'Nova gestão'}</b>
    <div class="grid2"><label>Nome da gestão<input id="gnome" value="${esc(g.nome)}" placeholder="Ex.: Gestão 2026–2028"></label><label>Início do mandato<input type="date" id="gini" value="${esc(g.inicio)}" required></label><label>Fim do mandato (vazio = atual)<input type="date" id="gfim" value="${esc(g.fim)}"></label></div>
    <b style="font-size:14px">Síndico e corpo diretivo</b>
    <div id="gmem">${g.membros.map((p, k) => `<div class="mrow" data-k="${k}"><label>Cargo<select data-f="cargo">${CARGOS.map(c => `<option ${c === p.cargo ? 'selected' : ''}>${c}</option>`).join('')}</select></label><label>Nome completo<input data-f="nome" value="${esc(p.nome)}"></label><label>CPF<input data-f="cpf" value="${esc(p.cpf)}" inputmode="numeric"></label><label>Telefone / e-mail<input data-f="contato" value="${esc(p.contato)}"></label><button type="button" class="x2" data-rm="${k}" aria-label="Remover">×</button></div>`).join('')}</div>
    <div><button type="button" class="btn" id="gadd">Adicionar membro</button></div>
    <b style="font-size:14px">Atas (eleição, posse, assembleias)</b>
    <div class="grid2"><label>Tipo<select id="atipo"><option>Ata de eleição</option><option>Ata de posse</option><option>Ata de assembleia</option><option>Procuração / outro</option></select></label><label>Data da ata<input type="date" id="adata"></label><label>Arquivo PDF ou foto<input type="file" id="afile" accept="application/pdf,image/jpeg,image/png"></label></div>
    <div id="alist">${g.atas.map((a, k) => `<div>${esc(a.tipo)}${a.data ? ' de ' + esc(fmtD(a.data)) : ''}: <a class="lnk" href="/_blob/${encodeURIComponent(a.id)}" target="_blank" rel="noopener">${esc(a.nome)}</a> <button type="button" class="x2" style="min-height:30px" data-ra="${k}" aria-label="Remover ata">×</button></div>`).join('') || '<span class="hint">Nenhuma ata anexada.</span>'}</div>
    <label>Observações<textarea id="gobs">${esc(g.obs)}</textarea></label>
    <div style="display:flex;gap:8px;flex-wrap:wrap"><button class="btn pri" type="submit">Salvar gestão</button><button class="btn" type="button" id="gcancel">Cancelar</button>${g.key ? '<button class="btn" type="button" id="gdel" style="border-color:var(--vm);color:var(--vm)">Excluir gestão</button>' : ''}<span class="hint" id="gmsg"></span></div></form>`;
}
function readForm() {
  const g = editG; g.nome = $('#gnome').value.trim(); g.inicio = $('#gini').value; g.fim = $('#gfim').value; g.obs = $('#gobs').value.trim();
  document.querySelectorAll('#gmem .mrow').forEach(r => { const p = g.membros[+r.dataset.k]; r.querySelectorAll('[data-f]').forEach(i => p[i.dataset.f] = i.value.trim()); });
}
function bindForm() {
  $('#gadd').onclick = () => { readForm(); editG.membros.push({cargo: 'Conselheiro fiscal', nome: '', cpf: '', contato: ''}); renderGest(); };
  $('#gmem').onclick = e => { const k = e.target.closest('[data-rm]')?.dataset.rm; if (k == null) return; readForm(); editG.membros.splice(+k, 1); renderGest(); };
  $('#alist').onclick = e => { const k = e.target.closest('[data-ra]')?.dataset.ra; if (k == null) return; readForm(); editG.atas.splice(+k, 1); renderGest(); };
  $('#gcancel').onclick = () => { editG = null; renderGest(); };
  $('#afile').onchange = async e => {
    const f = e.target.files[0]; e.target.value = ''; if (!f) return;
    if (!assets) { $('#gmsg').textContent = 'Envio de arquivos indisponível para o seu acesso.'; return; }
    readForm(); $('#gmsg').textContent = 'Enviando ' + f.name + '…';
    try { const r = await assets.upload(f); editG.atas.push({id: r.id, nome: f.name, tipo: $('#atipo').value, data: $('#adata').value, em: new Date().toLocaleString('pt-BR'), por: MYID || ''}); renderGest(); $('#gmsg').textContent = 'Ata anexada. Clique em Salvar gestão.'; }
    catch (err) { $('#gmsg').textContent = 'Não foi possível enviar: ' + (err?.message || err); }
  };
  if ($('#gdel')) $('#gdel').onclick = async () => {
    if ($('#gdel').dataset.ok !== '1') { $('#gdel').dataset.ok = '1'; $('#gdel').textContent = 'Clique de novo para confirmar'; return; }
    try { await gcol.doc(editG.key).delete(); editG = null; } catch (err) { $('#gmsg').textContent = 'Não foi possível excluir: ' + (err?.message || err); }
  };
  $('#gform').onsubmit = async e => {
    e.preventDefault(); readForm(); const g = editG;
    if (!g.inicio) { $('#gmsg').textContent = 'Informe o início do mandato.'; return; }
    if (!g.membros.some(p => p.nome)) { $('#gmsg').textContent = 'Informe ao menos um responsável.'; return; }
    if (!gcol) { $('#gmsg').textContent = 'Armazenamento indisponível: não foi possível salvar.'; return; }
    const key = g.key || 'g' + Date.now().toString(36);
    const rec = {nome: g.nome, inicio: g.inicio, fim: g.fim, membros: g.membros.filter(p => p.nome), atas: g.atas, obs: g.obs, em: new Date().toLocaleString('pt-BR'), por: MYID || ''};
    try { await gcol.doc(key).set(rec); editG = null; $('#save').textContent = 'Gestão salva.'; } catch (err) { $('#gmsg').textContent = 'Não foi possível salvar: ' + (err?.message || err); }
  };
}
$('#gest').addEventListener('click', async e => {
  const ge = e.target.closest('[data-ge]')?.dataset.ge, gp = e.target.closest('[data-gp]')?.dataset.gp;
  if (ge) { const g = GEST.find(x => x.key === ge); editG = JSON.parse(JSON.stringify(g)); editG.membros = editG.membros || []; editG.atas = editG.atas || []; renderGest(); scrollTo(0, 0); }
  if (gp) { const g = GEST.find(x => x.key === gp); const ms = META.filter(x => gestOf(x.m).some(y => y.key === gp)).map(x => x.m); for (const m of ms) await loadMonth(m); const s1 = sind(g); openDlg('Pendências – ' + (g.nome || 'gestão'), 'Meses: ' + ms.map(m => META.find(y => y.m === m).nome).join(', '), pendText(ms, 'Pendências da prestação de contas', s1 ? s1.nome : '')); }
});
$('#dx').onclick = closeDlg; $('#shade2').onclick = closeDlg;
$('#dcopy').onclick = async () => { try { await navigator.clipboard.writeText($('#dtext').textContent); $('#dhint').textContent = 'Copiado. Cole no WhatsApp ou no e-mail.'; } catch (e) { $('#dhint').textContent = 'Não foi possível copiar; selecione o texto e copie.'; } };
function counts() {
  const st = stats(M, ITEMS), x = META.find(y => y.m === M);
  meterBox([[st.dec + ' de ' + ITEMS.filter(i => i.s !== 'ok' && i.s !== 'banco').length, 'itens a conferir já decididos'], [st.s.regular[0], 'regulares · ' + brl(st.s.regular[1])], [st.s.duvida[0], 'em dúvida · ' + brl(st.s.duvida[1])], [st.s.pendente[0], 'pendentes · ' + brl(st.s.pendente[1])]]);
  const w = k => 100 * st.s[k][0] / ITEMS.length;
  barBox([[w('regular'), 'var(--ok)'], [w('duvida'), 'var(--am)'], [w('pendente'), 'var(--vm)']]);
  $('#mhead').innerHTML = `<h2>${esc(x.nome)} de 2026</h2><p>${esc(x.ini)} a ${esc(x.fim)} · ${x.ent == null ? 'entradas e saldo sem extrato' : 'entradas ' + brl(x.ent)} · saídas ${brl(x.sai)}${x.sf == null ? '' : ' · saldo final ' + brl(x.sf)} · caderno com ${x.pag} páginas</p>${x.obs ? `<p style="color:var(--am)">${esc(x.obs)}</p>` : ''}`;
  $('#tabs').innerHTML = TABS.map(([k, l, f]) => `<button class="tab" data-t="${k}" aria-pressed="${k === tab}">${l}<em>${ITEMS.filter(f).length}</em></button>`).join('');
}
function render() {
  if (!M) return;
  counts();
  const f = TABS.find(t => t[0] === tab)[2], q = $('#q').value.trim().toLowerCase();
  const l = ITEMS.filter(f).filter(i => !q || (na(i.n) + ' ' + i.f + ' ' + brl(i.v) + ' ' + i.m).toLowerCase().includes(q));
  $('#list').innerHTML = l.length ? l.map(i => {
    const d = decOf(M, i.n), ax = anxOf(M, i.n).length, mo = i.s === 'ok' ? (i.sd || '') : i.m;
    return `<div class="row" id="r${i.n}"><span class="n">${na(i.n)}</span><span class="dt">${esc(i.d)} ${esc(i.h)}</span>
      <span class="fv"><span class="chip c-${i.s}">${LBL[i.s]}</span>${esc(i.f)}<span class="mo">${esc(mo)}</span></span>
      <span class="vl">${brl(i.v)}${ax ? `<span class="clip">· ${ax} anexo${ax > 1 ? 's' : ''}</span>` : ''}</span>
      <span class="acts"><button class="a" data-a="aceito" data-n="${i.n}" aria-pressed="${d?.dec === 'aceito'}">Aceitar</button><button class="r" data-a="recusar" data-n="${i.n}" aria-pressed="${d?.dec === 'recusado'}">Recusar</button><button class="j" data-a="ver" data-n="${i.n}" aria-pressed="${d?.dec === 'justificado'}">${i.docs.length ? 'Ver e justificar' : 'Justificar / anexar'}</button></span>
      ${d ? `<div class="dec"><b>${DLBL[d.dec]}</b>${d.txt ? ' — ' + esc(d.txt) : ''} <span class="hint">(${d.por ? esc(NAMES[d.por] || 'Alguém') + ' · ' : ''}${esc(d.em || '')})</span></div>` : ''}</div>`;
  }).join('') : '<p class="empty">Nenhum lançamento neste filtro.</p>';
}
async function route() {
  const h = location.hash.slice(1); const m = BYSLUG[h] || null;
  if (cur) close();
  RM = h.startsWith('rel-') ? BYSLUG[h.slice(4)] || null : null;
  M = m; nav(); $('#gest').hidden = true; $('#resp').hidden = true; $('#rel').hidden = true;
  $('#docs').hidden = true;
  if (h === 'documentos') { $('#geral').hidden = true; $('#tools').hidden = true; $('#list').hidden = true; $('#meter').innerHTML = ''; $('#bar').innerHTML = ''; $('#docs').hidden = false; await renderDocs(); return; }
  if (RM) { $('#geral').hidden = true; $('#tools').hidden = true; $('#list').hidden = true; await loadMonth(RM); $('#rel').hidden = false; renderRel(); return; }
  if (h === 'gestoes') { $('#geral').hidden = true; $('#tools').hidden = true; $('#list').hidden = true; $('#meter').innerHTML = ''; $('#bar').innerHTML = ''; $('#mhead').innerHTML = '<h2>Gestões e responsáveis legais</h2><p>Cadastre cada gestão eleita: síndico, subsíndico, conselho, período do mandato e as atas. Cada mês mostra automaticamente os responsáveis do período.</p>'; $('#gest').hidden = false; renderGest(); return; }
  if (!M) { await renderGeral(); return; }
  $('#geral').hidden = true; $('#tools').hidden = false; $('#list').hidden = false; $('#resp').hidden = false; renderResp();
  ITEMS = await loadMonth(M); $('#q').value = ''; render();
}
async function save(n, dec, txt) {
  const m = M, rec = dec ? {m, n, dec, txt: txt || '', em: new Date().toLocaleString('pt-BR'), por: MYID || ''} : null;
  DEC[m] = DEC[m] || {}; if (rec) DEC[m][n] = rec; else delete DEC[m][n];
  render();
  if (col) {
    try { if (rec) await col.doc(docKey(m, n)).set(rec); else await col.doc(docKey(m, n)).delete(); $('#save').textContent = 'Decisão salva.'; }
    catch (e) { $('#save').textContent = 'Não foi possível salvar: ' + (e.message || e); }
  } else $('#save').textContent = 'Sem armazenamento compartilhado: a decisão não foi salva. Use “Copiar resumo”.';
}
function showView() {
  const i = cur; $('#t1').setAttribute('aria-pressed', view === 'doc'); $('#t2').setAttribute('aria-pressed', view === 'comp');
  let h = '';
  if (view === 'comp') h = `<figure><figcaption>Comprovante SICOOB e ficha de conferência – pág. ${i.p} do caderno</figcaption><img ${IS(i.ci)} alt="Comprovante bancário do lançamento ${i.n}" loading="lazy"></figure>`;
  else {
    h = anxOf(M, i.n).map(a => a.tipo === 'application/pdf' ? `<div class="reason warn" style="border-color:var(--az);background:var(--card);color:var(--ink)"><b>Documento anexado pela conferência</b><a href="/_blob/${encodeURIComponent(a.id)}" target="_blank" rel="noopener">Abrir PDF: ${esc(a.nome)}</a></div><br>` : `<figure><figcaption>Anexado pela conferência: ${esc(a.nome)}</figcaption><img src="/_blob/${encodeURIComponent(a.id)}" alt="${esc(a.nome)}"></figure>`).join('');
    if (i.docs.length) {
      if (i.m && i.s !== 'ok') h += `<div class="reason warn"><b>Ponto de dúvida</b>${esc(i.m)}</div><br>`;
      h += i.docs.map(d => `<figure><figcaption>${esc(d.l)}</figcaption><img ${IS(d.i)} alt="${esc(d.l)}" loading="lazy"></figure>`).join('');
    } else if (i.s === 'banco') h += `<div class="reason warn" style="border-color:var(--ok);background:var(--okb);color:var(--ok)"><b>Lançamento regular</b>${esc(i.m)}</div>`;
    else h += `<div class="reason"><b>O que está faltando</b>${esc(i.m)}<br><br>Favorecido: ${esc(i.f)} ${i.c ? '(' + esc(i.c) + ')' : ''}<br>Valor: ${brl(i.v)} · pago em ${esc(i.d)} ${esc(i.h)}<br>Natureza: ${esc(i.k)}<br><br>Anexe abaixo o documento em PDF ou foto, ou registre a justificativa.</div>`;
  }
  $('#vw').innerHTML = h; $('#vw').scrollTop = 0; hydrate($('#vw'));
}
function renderAnx() {
  if (!cur) return;
  const l = anxOf(M, cur.n);
  $('#al').innerHTML = l.length ? l.map(a => `<div>${a.tipo === 'application/pdf' ? 'PDF' : 'Imagem'}: <a href="/_blob/${encodeURIComponent(a.id)}" target="_blank" rel="noopener">${esc(a.nome)}</a> <span class="hint">${esc((a.por ? (NAMES[a.por] || 'Alguém') + ' · ' : '') + (a.em || ''))}</span><button data-del="${esc(a.key)}">Remover</button></div>`).join('') : '<span class="hint">Nenhum arquivo anexado.</span>';
  $('#up').style.display = assets ? '' : 'none';
}
function open(n, mode) {
  cur = ITEMS.find(i => i.n === n); view = 'doc';
  $('#pt').textContent = 'Lançamento ' + na(n) + ' · ' + brl(cur.v);
  $('#ps').textContent = cur.f + ' · ' + cur.d + ' ' + cur.h;
  const d = decOf(M, n); $('#ju').value = d?.txt || '';
  $('#jl').textContent = mode === 'recusar' ? 'Motivo da recusa' : 'Justificativa ou motivo';
  $('#ph').textContent = d ? 'Decisão atual: ' + DLBL[d.dec] + (d.por ? ' por ' + (NAMES[d.por] || 'alguém') : '') + ' em ' + (d.em || '') : 'Sem decisão.';
  showView(); renderAnx(); $('#pane').classList.add('open'); $('#shade').classList.add('open');
  setTimeout(() => $('#ju').focus(), 230);
}
function close() { $('#pane').classList.remove('open'); $('#shade').classList.remove('open'); if (cur) { const r = $('#r' + cur.n); r && r.querySelector('.j')?.focus(); } cur = null; }

$('#tabs').addEventListener('click', e => { const b = e.target.closest('[data-t]'); if (!b) return; tab = b.dataset.t; try { localStorage.setItem('pc2026tab', tab); } catch (x) {} render(); });
$('#q').addEventListener('input', render);
$('#list').addEventListener('click', e => {
  const b = e.target.closest('[data-a]'); if (!b) return; const n = +b.dataset.n;
  if (b.dataset.a === 'aceito') save(n, decOf(M, n)?.dec === 'aceito' ? null : 'aceito', decOf(M, n)?.txt); else open(n, b.dataset.a);
});
$('#fi').addEventListener('change', async e => {
  const fs = [...e.target.files]; e.target.value = ''; if (!fs.length || !cur || !assets) return;
  const n = cur.n, m = M;
  for (const f of fs) {
    if (!/^(application\/pdf|image\/(jpeg|png))$/.test(f.type)) { $('#ph').textContent = 'Envie PDF, JPG ou PNG.'; continue; }
    $('#ph').textContent = 'Enviando ' + f.name + '…';
    try {
      const r = await assets.upload(f);
      const key = docKey(m, n) + '_' + r.id.replace(/[^A-Za-z0-9_-]/g, '');
      const rec = {m, n, id: r.id, nome: f.name, tipo: r.contentType || f.type, em: new Date().toLocaleString('pt-BR'), por: MYID || ''};
      ANX[m] = ANX[m] || {}; (ANX[m][n] = ANX[m][n] || []).push({...rec, key}); renderAnx(); render(); showView();
      if (acol) await acol.doc(key).set(rec);
      $('#ph').textContent = 'Arquivo anexado: ' + f.name + '. Salvando cópia na pasta do Drive…';
      const it = (DATA[m] || []).find(x => x.n === n);
      const dr = await saveToDrive(m, f, stdName(m, 'L' + na(n) + ' ' + (it ? it.f + ' ' + brl(it.v).replace('R$ ', '') : ''), f));
      if (dr.id) { rec.drive = dr.id; rec.driveNome = dr.title; if (acol) await acol.doc(key).set(rec); }
      $('#ph').textContent = 'Arquivo anexado: ' + f.name + '. ' + dr.msg + ' Ele entra no caderno na próxima atualização.';
    } catch (err) { $('#ph').textContent = 'Não foi possível enviar ' + f.name + ': ' + (err?.message || err); }
  }
});
$('#al').addEventListener('click', async e => {
  const k = e.target.closest('[data-del]')?.dataset.del; if (!k || !cur) return;
  ANX[M][cur.n] = anxOf(M, cur.n).filter(a => a.key !== k); renderAnx(); render(); showView();
  try { if (acol) await acol.doc(k).delete(); $('#ph').textContent = 'Anexo removido.'; } catch (err) { $('#ph').textContent = 'Não foi possível remover: ' + (err?.message || err); }
});
$('#t1').onclick = () => { view = 'doc'; showView(); }; $('#t2').onclick = () => { view = 'comp'; showView(); };
$('#px').onclick = close; $('#shade').onclick = close;
document.addEventListener('keydown', e => { if (e.key === 'Escape') { if ($('#dlg').classList.contains('open')) closeDlg(); else if (cur) close(); } });
$('#bA').onclick = () => { save(cur.n, 'aceito', $('#ju').value.trim()); close(); };
$('#bJ').onclick = () => { const t = $('#ju').value.trim(); if (!t) { $('#ph').textContent = 'Escreva a justificativa antes de salvar.'; $('#ju').focus(); return; } save(cur.n, 'justificado', t); close(); };
$('#bR').onclick = () => { save(cur.n, 'recusado', $('#ju').value.trim()); close(); };
$('#bC').onclick = () => { save(cur.n, null); close(); };
$('#copy').onclick = async () => {
  const ms = M ? [M] : META.map(x => x.m); const l = [];
  for (const m of ms) for (const i of (DATA[m] || [])) { const d = decOf(m, i.n); if (d) l.push(`${m}/2026 ${na(i.n)} ${brl(i.v)} ${i.f}: ${DLBL[d.dec].toUpperCase()}${d.txt ? ' – ' + d.txt : ''}`); }
  try { await navigator.clipboard.writeText('Prestação de contas 2026 – decisões\n' + (l.join('\n') || 'Nenhuma decisão ainda.')); $('#copy').textContent = 'Copiado'; } catch (e) { $('#copy').textContent = 'Não foi possível copiar'; }
  setTimeout(() => $('#copy').textContent = 'Copiar resumo', 1800);
};
window.addEventListener('hashchange', route);
try { const t = localStorage.getItem('pc2026tab'); if (t && TABS.some(x => x[0] === t)) tab = t; } catch (e) {}

(async () => {
  try { META = await (await fetch('data/meses.json')).json(); } catch (e) { $('#geral').hidden = false; $('#geral').textContent = 'Não foi possível carregar os meses.'; return; }
  await route();
  const timer = setTimeout(() => { if (!col) $('#save').textContent = 'Armazenamento compartilhado indisponível: decisões e anexos não serão salvos.'; }, 10000);
  try { db = window.claude && await window.claude.use('db'); } catch (e) { db = null; }
  if (!db) { clearTimeout(timer); $('#save').textContent = 'Armazenamento compartilhado indisponível: decisões e anexos não serão salvos. Use “Copiar resumo”.'; return; }
  try { usr = await window.claude.use('user'); if (usr) MYID = await usr.id(); } catch (e) { usr = null; }
  try { assets = await window.claude.use('assets'); } catch (e) { assets = null; }
  const resolveNames = () => {
    const ids = new Set(); for (const m in DEC) for (const n in DEC[m]) DEC[m][n].por && ids.add(DEC[m][n].por);
    for (const m in ANX) for (const n in ANX[m]) ANX[m][n].forEach(a => a.por && ids.add(a.por));
    const l = [...ids].filter(id => !(id in NAMES)); if (!usr || !l.length) return;
    usr.profiles(l).then(ps => { for (const id of l) NAMES[id] = ps?.[id]?.name || ''; M ? render() : null; renderAnx(); }).catch(() => {});
  };
  const refresh = () => { if (RM) renderRel(); else if (M) render(); else if (location.hash === '#gestoes') {} else if (META.length) renderGeral(); renderAnx(); resolveNames(); };
  try { downloads = await window.claude.use('downloads'); } catch (e) { downloads = null; }
  rcol = db.collection('relatorios');
  rcol.onSnapshot(snap => { if (snap.metadata?.fromCache && !snap.docs.length) return; snap.docs.forEach(d => { const v = d.data(); if (v && v.m) RELS[v.m] = {...v}; }); if (RM) renderRel(); }, () => {});
  gcol = db.collection('gestoes');
  gcol.onSnapshot(snap => {
    if (snap.metadata?.fromCache && !snap.docs.length) return;
    GEST = snap.docs.map(d => ({...d.data(), key: d.id}));
    if (location.hash === '#gestoes' && !editG) renderGest(); if (M) renderResp(); if (RM) renderRel();
  }, () => {});
  acol = db.collection('anexos');
  acol.onSnapshot(snap => {
    if (snap.metadata?.fromCache && !snap.docs.length) return;
    for (const k of Object.keys(ANX)) delete ANX[k];
    snap.docs.forEach(d => { const v = d.data(); if (v && v.n) { const m = v.m || '01'; ANX[m] = ANX[m] || {}; (ANX[m][v.n] = ANX[m][v.n] || []).push({...v, key: d.id}); } });
    refresh();
  }, () => {});
  col = db.collection('decisoes');
  col.onSnapshot(snap => {
    clearTimeout(timer);
    if (snap.metadata?.fromCache && !snap.docs.length) return;
    for (const k of Object.keys(DEC)) delete DEC[k];
    snap.docs.forEach(d => { const v = d.data(); if (v && v.n) { const m = v.m || '01'; DEC[m] = DEC[m] || {}; DEC[m][v.n] = {...v}; } });
    $('#save').textContent = 'Decisões e anexos compartilhados com quem tem acesso de colaborador, com o nome de quem registrou.';
    refresh();
  }, err => { clearTimeout(timer); $('#save').textContent = 'Erro ao ler as decisões: ' + (err.message || err); });
})();

// ---------- Atualizar pela pasta (Google Drive)
const ERRM = e => ({needs_reauth: 'reconecte o Google Drive em claude.ai → Configurações → Conectores', server_not_connected: 'o Google Drive não está conectado na sua conta (claude.ai → Configurações → Conectores)', selection_required: 'escolha qual conexão do Google Drive usar quando o Claude perguntar', not_in_manifest: 'o acesso ao Google Drive não foi permitido para esta página', approval_required: 'é preciso aprovar o acesso ao Google Drive', blocked_by_policy: 'o Google Drive não está disponível para você nesta página', response_too_large: 'arquivo grande demais para baixar por aqui; use “Anexar documento” manualmente', server_unavailable: 'o Google Drive não respondeu; tente de novo em instantes'})[e?.code] || (e?.message || String(e));
let PASTA = null, mcp = null, pcol = null; const PSEEN = {}, PASTA_RES = {};
const SKIPF = /comprovantes|extrato|\.ofx$|\.xlsx?$|desktop\.ini|internet banking|conciliacao/i;
const normT = s => (s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toUpperCase();
const STOPW = new Set('LTDA COMERCIO SERVICOS CONDOMINIO RESIDENCIAL PARQUE PARAISO AGUAS PAGAMENTO NOTA FISCAL RECIBO BOLETO PARC ASSINADO'.split(' '));
function sugg(m, title) {
  const t = normT(title.replace(/\.[a-z]+$/i, '')); const am = new Set();
  (title.match(/\d{1,3}(?:\.\d{3})*,\d{2}/g) || []).forEach(x => am.add(+x.replace(/\./g, '').replace(',', '.')));
  const lead = title.match(/^\s*(\d{2,5})\s*-?\s/); if (lead) am.add(+lead[1]);
  const tk = new Set((t.match(/[A-Z]{4,}/g) || []).filter(w => !STOPW.has(w)));
  return (DATA[m] || []).map(i => {
    let s = 0; if (am.has(Math.round(i.v * 100) / 100)) s += 3;
    const ft = (normT(i.f + ' ' + i.k).match(/[A-Z]{4,}/g) || []); if (ft.some(w => tk.has(w))) s += 2;
    if (eff(m, i) === 'regular') s -= 1;
    return {i, s};
  }).filter(x => x.s > 0).sort((a, b) => b.s - a.s || a.i.n - b.i.n);
}
async function checkPasta(m) {
  const box = $('#pasta'); box.innerHTML = '<p class="hint">Consultando a pasta do mês no Google Drive…</p>';
  try {
    if (!PASTA) PASTA = await (await fetch('data/pasta.json')).json();
    if (!mcp && window.claude) mcp = await window.claude.use('mcp');
    if (!mcp) throw new Error('o acesso ao Google Drive não está disponível para você nesta página');
    const P = PASTA[m]; let files = [], tok = '';
    for (let k = 0; k < 5; k++) {
      const r = await mcp.callTool('Google Drive', 'search_files', Object.assign({query: "parentId = '" + P.folder + "'", excludeContentSnippets: true, pageSize: 100}, tok ? {pageToken: tok} : {}));
      const pl = r.payload || r; const fs = pl.files || []; files = files.concat(fs); tok = pl.nextPageToken; if (!tok || !fs.length) break;
    }
    const known = new Set(P.known);
    PASTA_RES[m] = {at: new Date(), total: files.length, novos: files.filter(f => !known.has(f.title) && !SKIPF.test(f.title))};
    drawPasta(m);
  } catch (e) { box.innerHTML = '<p class="hint" style="color:var(--vm)">Não foi possível consultar a pasta: ' + esc(e?.message || String(e)) + '</p>'; }
}
function drawPasta(m) {
  const R = PASTA_RES[m], box = $('#pasta'); if (!R || !box) return;
  const L = R.novos.map(f => ({f, st: PSEEN[m + '_' + f.id]})).filter(x => !x.st || x.st.st !== 'ignorado');
  const head = `<div class="hint" style="margin-top:12px"><b>Pasta do mês</b> · consultada às ${R.at.toLocaleTimeString('pt-BR')} · ${R.total} arquivos, ${L.length} ainda não incluídos no caderno</div>`;
  if (!L.length) { box.innerHTML = head + '<p class="hint">Nenhum documento novo na pasta.</p>'; return; }
  box.innerHTML = head + L.map(({f, st}) => {
    const sg = sugg(m, f.title).slice(0, 25);
    const opts = sg.map(x => `<option value="${x.i.n}">${String(x.i.n).padStart(3, '0')} · ${esc(x.i.f.slice(0, 38))} · ${brl(x.i.v)}</option>`).join('')
      + (DATA[m] || []).filter(i => !sg.some(x => x.i.n === i.n)).map(i => `<option value="${i.n}">${String(i.n).padStart(3, '0')} · ${esc(i.f.slice(0, 38))} · ${brl(i.v)}</option>`).join('');
    const link = /^https:\/\//.test(f.viewUrl || '') ? `<a class="lnk" href="${esc(f.viewUrl)}" target="_blank" rel="noopener">abrir no Drive</a>` : '';
    return `<div class="pfile" data-id="${esc(f.id)}" style="border-top:1px solid var(--ln,#ddd);padding:8px 0;display:flex;flex-wrap:wrap;gap:8px;align-items:center">
      <div style="flex:1 1 260px"><b>${esc(f.title)}</b> ${link}<div class="hint">${st ? 'Anexado ao lançamento ' + String(st.n).padStart(3, '0') + esc(st.ren || '') : (sg.length ? 'Sugestão: lançamento ' + String(sg[0].i.n).padStart(3, '0') : 'Sem sugestão automática')}</div></div>
      ${st ? '' : `<select class="psel" aria-label="Lançamento para ${esc(f.title)}" style="max-width:360px">${opts}</select><button class="btn pri" data-pa="anexar">Anexar</button><button class="btn" data-pa="ignorar">Não é deste mês</button>`}
      <span class="hint pmsg"></span></div>`;
  }).join('');
}
document.addEventListener('click', async e => {
  const b = e.target.closest('[data-pa]'); if (!b) return;
  const row = b.closest('.pfile'), m = M, id = row.dataset.id, f = PASTA_RES[m].novos.find(x => x.id === id), msg = row.querySelector('.pmsg');
  if (b.dataset.pa === 'ignorar') {
    PSEEN[m + '_' + id] = {st: 'ignorado'}; drawPasta(m);
    try { if (pcol) await pcol.doc(m + '_' + id.replace(/[^A-Za-z0-9_-]/g, '')).set({m, id, nome: f.title, st: 'ignorado', por: MYID || '', em: new Date().toLocaleString('pt-BR')}); } catch (err) {}
    return;
  }
  const n = +row.querySelector('.psel').value; if (!assets) { msg.textContent = 'Envio de arquivos indisponível para o seu acesso.'; return; }
  b.disabled = true; msg.textContent = 'Baixando do Drive…';
  try {
    const r = await mcp.callTool('Google Drive', 'download_file_content', {fileId: id});
    const blob = toBlob(r, f); if (!blob) throw new Error('o Drive não devolveu o conteúdo do arquivo');
    msg.textContent = 'Anexando…';
    const file = new File([blob], f.title, {type: blob.type || f.mimeType || 'application/pdf'});
    const up = await assets.upload(file);
    const key = docKey(m, n) + '_' + up.id.replace(/[^A-Za-z0-9_-]/g, '');
    const rec = {m, n, id: up.id, nome: f.title, tipo: up.contentType || file.type, em: new Date().toLocaleString('pt-BR'), por: MYID || '', drive: id};
    ANX[m] = ANX[m] || {}; (ANX[m][n] = ANX[m][n] || []).push({...rec, key});
    if (acol) await acol.doc(key).set(rec);
    const it2 = (DATA[m] || []).find(x => x.n === n), nn = stdName(m, 'L' + na(n) + ' ' + (it2 ? it2.f + ' ' + brl(it2.v).replace('R$ ', '') : ''), file);
    let ren = '';
    try { await mcp.callTool('Google Drive', 'update_file', {fileId: id, title: nn}); ren = ' Renomeado no Drive para “' + nn + '”.'; }
    catch (er) { ren = ' O Drive não deixou renomear (só aceita renomear arquivos criados pelo sistema). Nome sugerido: ' + nn; }
    PSEEN[m + '_' + id] = {st: 'anexado', n, ren};
    if (pcol) await pcol.doc(m + '_' + id.replace(/[^A-Za-z0-9_-]/g, '')).set({m, id, nome: f.title, st: 'anexado', n, por: MYID || '', em: rec.em});
    render(); drawPasta(m);
  } catch (err) { b.disabled = false; msg.textContent = 'Falhou: ' + ERRM(err); }
});
function toBlob(r, f) {
  const cand = [];
  const walk = x => { if (!x || typeof x !== 'object') return; if (Array.isArray(x)) return x.forEach(walk);
    if (typeof x.blob === 'string') cand.push({b64: x.blob, mt: x.mimeType}); if (typeof x.data === 'string' && x.data.length > 100) cand.push({b64: x.data, mt: x.mimeType});
    if (typeof x.content === 'string' && x.content.length > 100 && /^[A-Za-z0-9+/=\s]+$/.test(x.content.slice(0, 200))) cand.push({b64: x.content, mt: x.mimeType});
    if (x instanceof Blob) cand.push({blob: x}); for (const k in x) if (k !== 'blob' && k !== 'data') walk(x[k]); };
  walk(r);
  const c = cand.sort((a, b) => (b.b64 || '').length - (a.b64 || '').length)[0]; if (!c) return null; if (c.blob) return c.blob;
  const bin = atob(c.b64.replace(/\s/g, '')); const u = new Uint8Array(bin.length); for (let k = 0; k < bin.length; k++) u[k] = bin.charCodeAt(k);
  return new Blob([u], {type: c.mt || f.mimeType || 'application/pdf'});
}
(async () => {
  try { const d = window.claude && await window.claude.use('db'); if (!d) return; pcol = d.collection('pasta');
    pcol.onSnapshot(snap => { snap.docs.forEach(x => { const v = x.data(); if (v && v.m && v.id) PSEEN[v.m + '_' + v.id] = {st: v.st, n: v.n}; }); if (M && PASTA_RES[M]) drawPasta(M); });
  } catch (e) { pcol = null; }
})();

// ---------- Documentos do período (set–dez) e gravação no Drive
let CK = null, ccol = null, FILEARGS = null; const CKS = {};
const MNOME = {'01': 'Janeiro', '02': 'Fevereiro', '03': 'Março', '04': 'Abril', '05': 'Maio', '06': 'Junho', '07': 'Julho', '08': 'Agosto', '09': 'Setembro', '10': 'Outubro', '11': 'Novembro', '12': 'Dezembro'};
function stdName(m, base, file) {
  const ext = ((file && file.name || '').match(/\.[A-Za-z0-9]{2,5}$/) || ['.pdf'])[0].toLowerCase();
  const b = (m === 'ano' ? '2026' : '2026-' + m) + ' ' + base;
  return b.normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^A-Za-z0-9 ,._-]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 110) + ext;
}
async function getMcp() { if (!mcp && window.claude) mcp = await window.claude.use('mcp'); return mcp; }
async function folderOf(m) {
  if (m === 'ano') return '1wDVYzZ9_Tozg-vUHeAnqOVEi5fXG74TO';
  if (!PASTA) PASTA = await (await fetch('data/pasta.json')).json(); return PASTA[m] && PASTA[m].folder;
}
async function saveToDrive(m, file, title) {
  try {
    const mc = await getMcp(); if (!mc) return {msg: 'Cópia no Drive não feita: acesso ao Google Drive indisponível para você nesta página.'};
    const parentId = await folderOf(m); if (!parentId) return {msg: 'Cópia no Drive não feita: pasta do mês não cadastrada.'};
    if (FILEARGS === null) { try { FILEARGS = !!(await mc.listTools()).fileArgs; } catch (e) { FILEARGS = false; } }
    const type = file.type || 'application/pdf'; let content;
    if (FILEARGS && file.size <= 16 * 1048576) content = {$file: {data: file, name: title, type}};
    else if (file.size <= 700 * 1024) { const buf = new Uint8Array(await file.arrayBuffer()); let bin = ''; for (let k = 0; k < buf.length; k += 0x8000) bin += String.fromCharCode.apply(null, buf.subarray(k, k + 0x8000)); content = btoa(bin); }
    else return {msg: 'Cópia no Drive não feita: arquivo grande demais para enviar por aqui (coloque-o direto na pasta).'};
    const r = await mc.callTool('Google Drive', 'create_file', {title, parentId, base64Content: content, contentMimeType: type, disableConversionToGoogleType: true});
    const p = r.payload || {}; return {id: p.id || (p.file && p.file.id) || '', title, msg: 'Cópia salva na pasta do Drive como “' + title + '”.'};
  } catch (e) { return {msg: 'Cópia no Drive não feita: ' + ERRM(e) + '.'}; }
}
const CKL = {ok: ['Na pasta', 'var(--ok)'], anexado: ['Anexado', 'var(--ok)'], parcial: ['Parcial', 'var(--am)'], dispensado: ['Dispensado', 'var(--ink2,#555)'], pendente: ['Pendente', 'var(--vm)']};
const ckSt = (m, it) => (CKS[m + '_' + it.id] || {}).st || it.st;
function docsPend(m) {
  if (!CK) return [];
  const L = (m === 'ano' ? CK.ano : (CK.meses[m] || {}).itens || []).filter(it => ['pendente', 'parcial'].includes(ckSt(m, it)));
  return L.map(it => `• ${it.t}${ckSt(m, it) === 'parcial' ? ' (completar)' : ''}`);
}
async function renderDocs() {
  if (!CK) { try { CK = await (await fetch('data/checklist.json')).json(); } catch (e) { $('#docs').textContent = 'Não foi possível carregar a lista de documentos.'; return; } }
  $('#mhead').innerHTML = '<h2>Documentos do período – setembro a dezembro de 2026</h2><p>O que a prestação de contas exige além dos comprovantes de cada pagamento: extratos de todas as contas, arrecadação, folha e os documentos do ano. Anexe o arquivo aqui (ele é salvo também na pasta do mês no Drive, com nome padronizado) ou coloque-o na pasta e clique em “Verificar pasta”.</p>';
  const row = (m, it) => {
    const st = ckSt(m, it), x = CKS[m + '_' + it.id] || {}, [lb, cl] = CKL[st] || CKL.pendente;
    const arq = (it.arq || []).map(a => esc(a)).join(' · ');
    return `<div class="ckrow" data-m="${m}" data-id="${it.id}" style="border-top:1px solid #e3e7ea;padding:10px 0;display:flex;gap:12px;flex-wrap:wrap;align-items:flex-start">
      <span style="min-width:92px;font-weight:600;color:${cl}">${lb}</span>
      <div style="flex:1 1 320px"><b>${esc(it.t)}</b><div class="hint">${esc(it.d)}</div>
        ${arq ? `<div class="hint">Na pasta: ${arq}</div>` : ''}${it.obs ? `<div class="hint" style="color:var(--am)">${esc(it.obs)}</div>` : ''}
        ${x.nome ? `<div class="hint">Anexado: ${x.asset ? `<a href="/_blob/${encodeURIComponent(x.asset)}" target="_blank" rel="noopener">${esc(x.nome)}</a>` : esc(x.nome)}${x.drive ? ' · salvo no Drive' : ''} ${x.em ? '(' + esc(x.em) + ')' : ''}</div>` : ''}
        ${x.txt ? `<div class="hint">Justificativa: ${esc(x.txt)}</div>` : ''}<div class="hint ckmsg"></div></div>
      <div style="display:flex;gap:6px;flex-wrap:wrap"><label class="btn pri" style="cursor:pointer">Anexar<input type="file" accept="application/pdf,image/jpeg,image/png,.xlsx,.xls,.ofx" class="ckfile" hidden></label>
        <button class="btn" data-ck="disp">${st === 'dispensado' ? 'Reabrir' : 'Dispensar'}</button></div></div>`;
  };
  const card = (m, titulo, itens, extra) => {
    const pend = itens.filter(it => ['pendente', 'parcial'].includes(ckSt(m, it))).length;
    return `<article class="gcard" style="margin:14px 0"><h3>${esc(titulo)} <span class="hint">· ${pend} pendente${pend === 1 ? '' : 's'}</span></h3>
      <div class="acts2" style="margin:6px 0">${m !== 'ano' ? `<button class="btn" data-ckv="${m}">Verificar pasta</button>` : ''}<button class="btn" data-ckw="${m}">Texto para WhatsApp</button>${extra || ''}</div>
      ${itens.map(it => row(m, it)).join('')}</article>`;
  };
  let h = Object.entries(CK.meses).sort((a, b) => a[0] < b[0] ? -1 : 1).map(([m, v]) => card(m, v.nome + '/2026', v.itens)).join('');
  h += card('ano', 'Documentos do ano (uma vez)', CK.ano);
  h += `<article class="gcard" style="margin:14px 0"><h3>Elaboração técnica (NBN)</h3><p class="hint">Peças que dependem dos documentos acima. Ficam aguardando enquanto houver extrato ou relatório pendente.</p>${CK.elab.map(e => `<div style="border-top:1px solid #e3e7ea;padding:8px 0"><span style="color:var(--am);font-weight:600">Aguardando documentos</span> · <b>${esc(e.t)}</b><div class="hint">${esc(e.d)}</div></div>`).join('')}</article>`;
  $('#docs').innerHTML = h;
  const tot = Object.entries(CK.meses).reduce((a, [m, v]) => a + v.itens.filter(it => ['pendente', 'parcial'].includes(ckSt(m, it))).length, 0) + CK.ano.filter(it => ckSt('ano', it) === 'pendente').length;
  meterBox([[String(tot), 'documentos pendentes'], ['4 meses', 'setembro a dezembro'], ['3 contas', 'Principal, Salário e Taxa Extra']]);
}
document.addEventListener('change', async e => {
  const inp = e.target.closest('.ckfile'); if (!inp) return;
  const f = inp.files[0]; inp.value = ''; if (!f) return;
  const rw = inp.closest('.ckrow'), m = rw.dataset.m, id = rw.dataset.id, msg = rw.querySelector('.ckmsg');
  const it = (m === 'ano' ? CK.ano : CK.meses[m].itens).find(x => x.id === id);
  const rec = {m, id, st: 'anexado', nome: f.name, em: new Date().toLocaleString('pt-BR'), por: MYID || ''};
  msg.textContent = 'Enviando…';
  try { if (assets) { const r = await assets.upload(f); rec.asset = r.id; } } catch (er) { msg.textContent = 'Não foi possível guardar no sistema: ' + (er?.message || er); }
  msg.textContent = 'Salvando na pasta do Drive…';
  const dr = await saveToDrive(m, f, stdName(m, it.nome, f)); if (dr.id) { rec.drive = dr.id; rec.nome = dr.title; }
  if (!rec.asset && !rec.drive) { msg.textContent = dr.msg; return; }
  CKS[m + '_' + id] = rec; try { if (ccol) await ccol.doc(m + '_' + id).set(rec); } catch (er) {}
  await renderDocs(); const nm = document.querySelector(`.ckrow[data-m="${m}"][data-id="${id}"] .ckmsg`); if (nm) nm.textContent = dr.msg;
});
document.addEventListener('click', async e => {
  const d = e.target.closest('[data-ck="disp"]'), v = e.target.closest('[data-ckv]'), w = e.target.closest('[data-ckw]');
  if (d) {
    const rw = d.closest('.ckrow'), m = rw.dataset.m, id = rw.dataset.id, k = m + '_' + id;
    if ((CKS[k] || {}).st === 'dispensado') { delete CKS[k]; try { if (ccol) await ccol.doc(k).delete(); } catch (er) {} renderDocs(); return; }
    rw.querySelector('.ckmsg').innerHTML = '<input class="cktxt" placeholder="Por que este documento não se aplica?" style="width:70%"> <button class="btn" data-ck="okdisp">Confirmar</button>';
    rw.querySelector('.cktxt').focus(); return;
  }
  const od = e.target.closest('[data-ck="okdisp"]');
  if (od) {
    const rw = od.closest('.ckrow'), m = rw.dataset.m, id = rw.dataset.id, t = rw.querySelector('.cktxt').value.trim();
    if (!t) { rw.querySelector('.cktxt').placeholder = 'Escreva a justificativa'; return; }
    const rec = {m, id, st: 'dispensado', txt: t, em: new Date().toLocaleString('pt-BR'), por: MYID || ''}; CKS[m + '_' + id] = rec;
    try { if (ccol) await ccol.doc(m + '_' + id).set(rec); } catch (er) {} renderDocs(); return;
  }
  if (v) {
    const m = v.dataset.ckv; v.disabled = true; v.textContent = 'Consultando…';
    try {
      const mc = await getMcp(); if (!mc) throw new Error('acesso ao Google Drive indisponível para você nesta página');
      const r = await mc.callTool('Google Drive', 'search_files', {query: "parentId = '" + await folderOf(m) + "'", excludeContentSnippets: true, pageSize: 100});
      const fs = ((r.payload || {}).files || []).map(x => x.title);
      for (const it of CK.meses[m].itens) {
        const hit = fs.filter(t => new RegExp(it.rx || '(?!)', 'i').test(t) && !(it.id === 'ext_pri' && /^CTA SALARIO/i.test(t)));
        if (hit.length) { it.arq = hit.slice(0, 3); if (it.st === 'pendente') it.st = it.id === 'folha' ? 'parcial' : 'ok'; }
      }
      await renderDocs();
    } catch (er) { v.disabled = false; v.textContent = 'Verificar pasta'; alertMsg(v, 'Não foi possível consultar: ' + ERRM(er)); }
    return;
  }
  if (w) {
    const m = w.dataset.ckw, L = docsPend(m), nome = m === 'ano' ? 'documentos do ano de 2026' : 'competência ' + MNOME[m] + '/2026';
    openDlg('Documentos pendentes – ' + (m === 'ano' ? '2026' : MNOME[m]), 'Texto pronto para WhatsApp ou e-mail', ['*Documentos pendentes da prestação de contas*', 'Condomínio Residencial Parque Paraíso das Águas', '', 'Prezados,', '', `Para concluir a prestação de contas (${nome}), pedimos os documentos abaixo, em nome do Condomínio (CNPJ 24.353.432/0001-44):`].concat(L.length ? L : ['• Nenhum documento pendente.'], ['', 'Os arquivos podem ser enviados em PDF ou planilha.', '', 'Atenciosamente,', 'Administração do Condomínio']).join('\n'));
  }
});
function alertMsg(el, t) { const s = document.createElement('div'); s.className = 'hint'; s.style.color = 'var(--vm)'; s.textContent = t; el.parentNode.appendChild(s); }
(async () => {
  try { const d = window.claude && await window.claude.use('db'); if (!d) return; ccol = d.collection('checklist');
    ccol.onSnapshot(snap => { snap.docs.forEach(x => { const v = x.data(); if (v && v.m && v.id) CKS[v.m + '_' + v.id] = v; }); if (location.hash === '#documentos' && CK) renderDocs(); }, () => {});
  } catch (e) { ccol = null; }
})();
}
