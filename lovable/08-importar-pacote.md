# Fase 8 — Importar o pacote consolidado de um cliente (.zip)

> Use depois das Fases 1 a 6, quando todas as tabelas já existirem. Cole o texto abaixo da linha no chat do Lovable. O arquivo `NBN-Paraiso-2026-pacote.zip` **não** vai para o chat. Ele é enviado na tela que esta fase cria, dentro do próprio sistema.

---

Crie a tela **"Importar pacote do cliente"** (só para `admin_nbn`). Ela recebe um `.zip` com os dados já conferidos de um cliente e carrega tudo no banco e no Storage, sem passar pela leitura de PDF da Fase 2. Use `jszip` no navegador.

## Conteúdo do .zip (formato `nbn-prestacao-contas/1`)
```
dados/manifest.json                  formato, cliente, cnpj, ano, contagens, totais, avisos, problemas
dados/cliente.json                   {nome, nome_curto, cnpj, cidade, uf, logo, contas:[{banco, cooperativa_agencia, numero, tipo, descricao, base_conferencia}]}
dados/competencias.json              [{conta, ano, mes, status, sem_extrato, data_ini, data_fim, saldo_anterior, total_entradas, total_saidas, saldo_final, conciliado, observacao, conferencia_saldo}]
dados/movimentos_extrato.json        [{mes, idx, data, documento, historico, valor, detalhes[]}]
dados/comprovantes.json              [{mes, arquivo, pagina, tipo, identificador, data, hora, valor, nome, doc, descricao, vencimento, juros, valor_documento, conta_credito, conta_debito, natureza, observacao}]
dados/lancamentos.json               [{mes, seq, ordem, data_pagamento, hora, data_extrato, valor, tipo, favorecido, doc_favorecido, categoria, suporte_exigido, identificador, memo, vencimento, juros, valor_documento, conta_destino, tem_comprovante, comprovante:{arquivo,pagina}|null, movimento_idx, status_auto, nota_auto, descricao_suporte}]
dados/documentos_lancamento.json     [{mes, seq, arquivo|null, descricao, origem, confianca, motivo, pendente_religar?, referencia?}]
dados/documentos_sem_lancamento.json [{mes, arquivo, descricao, motivo}]
dados/aplicacao_saques.json          [{mes, tipo:'relacao'|'documento', descricao, valor, tem_documento?, observacao?}]
dados/decisoes.json                  [{mes, seq, decisao, texto, em:'dd/mm/aaaa, hh:mm:ss', registrado_por_nome, fonte}]
dados/checklist.json                 [{mes|null, codigo, titulo, descricao, status, justificativa, arquivos_na_pasta[]}]
dados/gestoes.json                   [] (mesmo formato das tabelas gestoes/membros_gestao)
dados/arquivos.json                  [{mes|null, caminho, nome_original, tipo, conta, sha256, bytes, observacao}]
arquivos/{MM}/origem/...             extrato .xlsx, extrato .pdf, comprovantes .pdf, como foram usados na conferência
arquivos/{MM}/pasta/...              todos os arquivos da pasta do mês no Drive (notas, recibos, extratos de outras contas)
arquivos/ano/cliente/logo.jpg
```
- Todos os campos `arquivo` / `caminho` apontam para um arquivo dentro do zip.
- As ligações usam **chaves naturais**: `conta` = número da conta; `(mes, seq)` = lançamento; `(mes, idx)` = movimento; `(arquivo, pagina)` = comprovante.

## Ajustes de banco para dados importados
```sql
alter table decisoes add column registrado_por_nome text;
alter table decisoes alter column por drop not null;
alter table historico_decisoes add column registrado_por_nome text;
alter table historico_decisoes alter column por drop not null;
alter table documentos_lancamento add column pendente_religar boolean default false;
alter table documentos_lancamento add column descricao text;
alter table documentos_lancamento alter column arquivo_id drop not null;
alter table documentos_lancamento drop constraint if exists documentos_lancamento_origem_check;
alter table documentos_lancamento add constraint documentos_lancamento_origem_check check (origem in ('automap','manual','gestao','importado'));
alter table arquivos add column observacao text;
alter table arquivos add column conta_id uuid references contas;
create table importacoes (
  id uuid primary key default gen_random_uuid(), cliente_id uuid references clientes on delete cascade,
  formato text, manifest jsonb, resultado jsonb, por uuid default auth.uid(), em timestamptz default now()
);
```
Nas telas, mostre `registrado_por_nome` quando `por` for nulo.

## Fluxo da tela
1. **Escolher o arquivo** `.zip`. Leia `dados/manifest.json` e mostre:
   - cliente, CNPJ e ano;
   - contagens e lançamentos por mês;
   - `avisos` (amarelo) e `problemas` (vermelho).

   Se `formato` não for `nbn-prestacao-contas/1`, recuse o arquivo.
2. **Destino:**
   - se já existe um cliente com o mesmo CNPJ, use-o; senão, crie o cliente e as contas a partir de `cliente.json`;
   - ofereça "substituir os meses que já existem" (padrão desmarcado); sem isso, meses já existentes são pulados e listados.
3. **Arquivos:**
   - envie cada arquivo de `arquivos.json` ao Storage em `{cliente_id}/{ano}-{MM}/importado/{sub}/{nome}`;
   - registre em `arquivos`, com tipo, `sha256` (pule se o mesmo sha256 já existe para o cliente) e `conta_id` pelo número;
   - mostre o progresso (X de N, MB);
   - em caso de falha de rede, tente de novo até 3 vezes e continue.
4. **Dados**, nesta ordem, por mês:
   - competências (por `conta` + ano + mês);
   - movimentos;
   - comprovantes (ligue `arquivo_id` pelo caminho);
   - lançamentos (ligue `comprovante_id` por `(arquivo, pagina)` e `movimento_id` por `(mes, movimento_idx)`);
   - documentos de suporte, com `origem='importado'` e a confiança do pacote:
     - com `arquivo = null` e `pendente_religar = true`, grave sem arquivo e mostre na conferência o aviso "documento a religar";
     - com `referencia = true`, a nota diz em qual lançamento está o documento;
   - documentos sem lançamento;
   - aplicação de saques;
   - decisões, convertendo `em` de `dd/mm/aaaa, hh:mm:ss` (horário de Brasília) para timestamptz, com `por = null` e `registrado_por_nome`, e uma linha no histórico;
   - checklist (por código do modelo; crie o modelo se faltar).

   Faça cada mês numa **função RPC transacional**: se algo falhar no mês, nada dele fica gravado e os outros meses continuam.
5. **Relatório final:**
   - por mês: lançamentos gravados × manifesto, soma dos valores × `total_saidas` da competência, decisões e arquivos;
   - tudo que divergir em vermelho;
   - grave em `importacoes`.

## Pronto quando
- Importando `NBN-Paraiso-2026-pacote.zip`:
  - o cliente "Condomínio Residencial Parque Paraíso das Águas" aparece com 4 contas e 11 competências (janeiro a novembro);
  - lançamentos por mês: jan 102 · fev 96 · mar 79 · abr 94 · mai 74 · jun 86 · jul 111 · ago 91 · set 92 · out 113 · nov 63;
  - saldos finais: jan −8,38 · fev 1.786,89 · mar −8,14 · abr 350,75 · mai 1,81 · jun 178,65 · jul 356,45 · ago 0,00 · out 278,17; setembro e novembro "sem extrato";
  - janeiro mostra as 15 decisões do sistema anterior, entre elas o lançamento 038 **recusado**;
  - a conferência (Fase 3) abre o comprovante de cada lançamento na página certa do PDF.
- Importar o mesmo zip de novo sem "substituir" não duplica nada.
