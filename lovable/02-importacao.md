# Fase 2 — Importar o mês: extrato, comprovantes e lançamentos

> Cole no chat do Lovable depois que a Fase 1 estiver funcionando. É a fase mais importante: as regras abaixo vêm do processo que já funcionou em 11 meses reais. **Siga-as literalmente.**

---

Implemente a **importação de uma competência** (mês de uma conta). O usuário envia a planilha do extrato e o PDF de comprovantes do SICOOB. O sistema lê os dois no navegador, casa cada débito com seu comprovante, gera os lançamentos numerados, confere o saldo e mostra uma **prévia** antes de gravar.

## Tabelas novas (com RLS por `cliente_id`, mesma regra da Fase 1)

```sql
create type status_comp as enum ('rascunho','em_conferencia','fechada');
create type tipo_arquivo as enum ('extrato_xlsx','extrato_pdf','comprovantes_pdf','suporte','ata','checklist','outro');
create type tipo_lanc as enum ('PIX','BOLETO','TRIBUTO','INTERNA','TARIFA','COTA','SAQUE','CARTAO');
create type status_auto as enum ('ok','banco','ressalva','pendente','especie');

create table competencias (
  id uuid primary key default gen_random_uuid(),
  cliente_id uuid not null references clientes on delete cascade,
  conta_id uuid not null references contas on delete cascade,
  ano int not null, mes int not null check (mes between 1 and 12),
  status status_comp default 'rascunho',
  sem_extrato boolean default false,
  data_ini date, data_fim date,
  saldo_anterior numeric(14,2), total_entradas numeric(14,2),
  total_saidas numeric(14,2), saldo_final numeric(14,2),
  conciliado boolean default false, observacao text,
  importado_por uuid, importado_em timestamptz,
  unique (conta_id, ano, mes)
);
create table arquivos (
  id uuid primary key default gen_random_uuid(),
  cliente_id uuid not null references clientes on delete cascade,
  competencia_id uuid references competencias on delete cascade,
  tipo tipo_arquivo not null, storage_path text not null,
  nome_original text not null, mime text, paginas int,
  sha256 text, texto text,               -- texto extraído (para busca e automap)
  enviado_por uuid, enviado_em timestamptz default now()
);
create table movimentos_extrato (
  id uuid primary key default gen_random_uuid(),
  competencia_id uuid not null references competencias on delete cascade,
  idx int not null, data date not null, documento text,
  historico text not null, valor numeric(14,2) not null,   -- negativo = débito
  detalhes text[] default '{}'
);
create table comprovantes (
  id uuid primary key default gen_random_uuid(),
  competencia_id uuid not null references competencias on delete cascade,
  arquivo_id uuid references arquivos, pagina int not null,
  tipo text not null,        -- PIX | TRANSF | BOLETO | DARF | CONV
  identificador text, data date, hora text, valor numeric(14,2),
  nome text, doc text, descricao text, vencimento text,
  juros numeric(14,2) default 0, valor_documento text,
  conta_credito text, conta_debito text, natureza text, observacao text
);
create table lancamentos (
  id uuid primary key default gen_random_uuid(),
  competencia_id uuid not null references competencias on delete cascade,
  cliente_id uuid not null references clientes on delete cascade,
  seq int not null, ordem text not null,
  data_pagamento date not null, hora text, data_extrato date,
  valor numeric(14,2) not null, tipo tipo_lanc not null,
  favorecido text not null, doc_favorecido text,
  categoria text not null, suporte_exigido text not null,
  identificador text, memo text, vencimento text, juros numeric(14,2) default 0,
  valor_documento text, conta_destino text,
  tem_comprovante boolean,     -- true / false / null (débito do banco)
  comprovante_id uuid references comprovantes, movimento_id uuid references movimentos_extrato,
  status_auto status_auto not null, nota_auto text,
  unique (competencia_id, seq)
);
```

## Leitura do extrato (`.xlsx` do SICOOB)
- Use SheetJS e leia a primeira planilha como matriz (`header: 1`, `raw: true`).
- A linha 0 é o título. A linha 1 é o cabeçalho, em um de dois formatos:
  - 4 colunas: `DATA | DOCUMENTO | HISTÓRICO | VALOR`;
  - 5 colunas: `DATA | DOCUMENTO | HISTÓRICO | INFORMAÇÕES COMPLEMENTARES | VALOR`. Detecte este formato se a coluna 3 do cabeçalho contém "INFORMA".
- **Valor:**
  - pode vir como número (`-24`, `178.65`) ou como texto `"-\u00a01.000,00 D"` / `"330,00 C"`;
  - no texto: tire o `\u00a0` e os espaços; o sufixo `D` (ou o sinal `-`) indica débito, que fica negativo; o sufixo `C` indica crédito;
  - o número usa ponto de milhar e vírgula decimal.
- **Linhas:**
  - `HISTÓRICO == "SALDO ANTERIOR"` → saldo anterior (não é movimento);
  - linha com data e histórico que não contém "SALDO" → movimento;
  - linha sem data, no formato de 4 colunas, depois de um movimento → o histórico dela é um **detalhe** do movimento anterior (nome do favorecido, CPF/CNPJ, descrição);
  - no formato de 5 colunas, os detalhes são as linhas da coluna INFORMAÇÕES (separe por `\n` e descarte as vazias);
  - ignore "SALDO DO DIA" e outras linhas com "SALDO".
- A planilha vem da data **mais recente para a mais antiga**: inverta a ordem e numere `idx` 0..n.
- **Conferência:** `saldo_final = saldo_anterior + soma(valores)`. Mostre o saldo anterior, as entradas, as saídas e o saldo final calculado na prévia.

## Leitura dos comprovantes (PDF do SICOOB, um comprovante por página)
- Use `pdfjs-dist` página por página.
- **Reconstrua as linhas como no `pdftotext -layout`:**
  - agrupe os itens de texto pelo Y, com tolerância de 2pt, e ordene por X;
  - junte com um espaço, ou com 3 espaços quando o vão for maior que 10pt;
  - termine cada linha com `\n`.
- As regras abaixo usam regex sobre esse texto e devem ser aplicadas nesta ordem:

| Se a página contém | tipo | Campos (regex) |
|---|---|---|
| `PAGAMENTO PIX` | PIX | nome e doc: `/Destinat.rio\s*\n\s*Nome\s+(.+)\n\s*CPF\/CNPJ\s+(\S+)/`; data e hora: `/Data do Pagamento\s+(\d\d\/\d\d\/\d{4}) (\d\d:\d\d)/`; valor: `/\n\s*Valor\s+R\$\s*([\d.,]+)/`; id: `/ID Transa..o\s+(\S+)/`; descrição: `/Descri..o\s+(.+)/` |
| `PAGAMENTO REJEITADO` | — | **ignorar a página** |
| `TRANSFER` e `ENTRE CONTAS` | TRANSF | id: `/agendamento:\s+(\d+)/`; data: `/lan.amento:\s+(\S+)/`; valor: `/Valor:\s+R\$\s*([\d.,]+)/`; natureza: `/Natureza:\s+(.+)/`; crédito: `/Cr.dito:\s*\n\s*Cooperativa:\s+(.+)\n\s*Conta:\s+(\S+)\s*\/\s*(.+)/` (conta = grupo 2, nome = grupo 3); débito: `/D.bito:\s*\n\s*Cooperativa:\s+(.+)\n\s*Conta:\s+(\S+)/` |
| `BOLETO`, `CONV`, `DARF` ou `TRIBUTO` | BOLETO se contém BOLETO; senão DARF se contém DARF; senão CONV | id: `/agendamento:\s+(\d+)/i`; data: `/\n\s*Pagamento:\s+(\d\d\/\d\d\/\d{4})/` ou `/data (?:de\|do) pagamento:\s+(\d\d\/\d\d\/\d{4})/i`; valor: `/\n\s*Pago:\s+R\$\s*([\d.,]+)/`, senão `/valor total:\s+R\$\s*([\d.,]+)/i`, senão `/valor(?: pago)?:\s+R\$\s*([\d.,]+)/i`; nome: `/Nome\/Raz.o Social:\s+(.+)/`, senão `/Conv.nio:\s+(.+)/`, senão "Receita Federal – DARF" quando DARF; doc: `/Benefici.rio:[\s\S]*?CPF\/CNPJ:\s+(\S+)/`; vencimento: `/Vencimento:\s+(\S+)/`; juros: `/Juros\/Multa:\s+R\$\s*([\d.,]+)/`; observação: `/Observa..o:\s+(.+)/`; valor do documento: `/\n\s*Documento:\s+R\$\s*([\d.,]+)/` |
| nenhum dos anteriores | — | listar na prévia como "página não reconhecida" (não travar) |

- **Duplicados:** o mesmo comprovante pode aparecer duas vezes no PDF.
  - A chave é `(tipo, identificador, valor)` quando há identificador; sem identificador, use `(tipo, página)`.
  - Mantenha só a primeira ocorrência.

## Classificação de categoria e suporte exigido (`suporteDe(nome, doc)`)
Aplique na ordem; o nome é comparado em MAIÚSCULAS:

1. "RECEITA FEDERAL" → Tributo federal · *Guia DARF/DCTFWeb*
2. "CAIXA ECONOMICA" ou "CEF MATRIZ" → Encargo trabalhista · *Guia do FGTS Digital (GFD)*
3. "EQUATORIAL" → Energia elétrica · *Fatura de energia*
4. "GAS DE ALAGOAS" ou "ALGAS" → Gás canalizado · *Fatura de gás*
5. "ADVOCACIA" ou "ADVOGADOS" → Serviços jurídicos · *NFS-e ou recibo de honorários + contrato*
6. Documento de PJ → Fornecedor PJ · *Nota fiscal (NFS-e/NF-e)*. Conta como PJ quando:
   - o doc tem `/`;
   - ou tem 12 dígitos ou mais e não está mascarado com `***`;
   - ou casa com `\d\d\.\d{3}\.\d{3} \d{4}` (formato do extrato).
7. senão → Pessoa física · *Recibo assinado (ou holerite, se empregado)*

> Mantenha esta lista numa tabela `regras_suporte (cliente_id null = global, padrao, categoria, suporte, ordem)`, para a NBN acrescentar regras sem programar. Os itens 1–5 são as regras globais iniciais.

## Casamento débito × comprovante (gera os lançamentos)
Percorra os movimentos do extrato com `valor < 0`, em ordem. `v = -valor`, `det = detalhes`, `h = histórico`.

- **`PIX EMITIDO OUTRA IF` ou `TRANSF.REALIZADA PIX SICOOB`** → tipo PIX.
  - `edoc` = primeiro detalhe que tem 3 dígitos seguidos e (`*` ou `\d\d\.\d{3}`), ou seja, o CPF/CNPJ do extrato.
  - `memo` = último detalhe, se não for "Pagamento Pix", "Transferência Pix" nem o `edoc`, e se não começar com "FAV". Para `TRANSF...`, `memo` = último detalhe só se houver mais de 4 detalhes.
  - Primeiro, procure um comprovante TRANSF ainda não usado com identificador = documento do movimento.
  - Senão, entre os comprovantes PIX não usados com `|valor − v| < 0,005` e data do comprovante ≤ data do extrato, escolha o de maior pontuação:
    - +4 se os dígitos do doc do comprovante estão contidos nos dígitos do `edoc`;
    - +3 se a descrição do comprovante é igual ao `memo` (sem diferenciar maiúsculas);
    - −0,1 por dia entre o comprovante e o extrato.

    Aceite o melhor só se a pontuação for maior que −1.
  - **Com comprovante:**
    - data e hora do pagamento = as do comprovante;
    - favorecido = nome do comprovante;
    - doc = `edoc`, ou o doc do comprovante;
    - `tem_comprovante = true`.
  - **Sem comprovante:**
    - favorecido = detalhe que começa com "FAV" (sem os 5 primeiros caracteres), ou "Favorecido não identificado (sem comprovante)";
    - `tem_comprovante = false`.
- **`DÉB.TIT.COMPE EFETIVADO` ou `DÉB.TÍTULO COBRANÇA`** → BOLETO.
  - Comprovante não-PIX com identificador = documento do movimento.
  - Se a categoria der Fornecedor PJ ou Pessoa física, troque por "Pagamento de boleto" · *Boleto + nota fiscal correspondente*.
  - Guarde vencimento, juros e valor do documento.
  - Sem comprovante: favorecido "Beneficiário não identificado (sem comprovante)" · *Boleto + nota fiscal + comprovante de pagamento*.
- **Histórico começa com `DÉB.TRANSF.CONTAS`:**
  - Se contém **`MESMA TITULARIDADE`** → **INTERNA**:
    - procure o comprovante TRANSF pelo identificador;
    - identifique a conta de destino comparando só os dígitos de `conta_credito` com os números das **contas cadastradas do cliente**;
    - favorecido = "Transferência para {descrição da conta}";
    - doc = "CNPJ próprio";
    - categoria = "Transferência entre contas do cliente";
    - suporte = *Extrato da conta de destino + comprovantes dos pagamentos feitos a partir dela*.
  - Senão → PIX, com o comprovante TRANSF pelo identificador e favorecido = nome do comprovante ou o detalhe "FAV".
- **`TARIFA ENVIO PIX`, `TARIFA COBRANÇA`, `SAQUE TERMINAL`, `DÉBITO PACOTE SERVIÇOS`, `DÉB.IOF`, `JUROS ADIANT.DEPOSITANTE`, `EXTRATO MOVIMENTO (E)`** → TARIFA.
  - favorecido = "{banco} – {nome amigável}" (ex.: "Tarifa de saque em terminal", "Pacote de serviços bancários", "IOF", "Juros s/ adiantamento a depositante (saldo negativo)", "Tarifa de extrato");
  - `tem_comprovante = null`; status `banco`.
- **Começa com `DEB.PARCELAS`** → COTA: "Integralização de cota-capital", status `banco`.
- **Contém `SAQUE`** → SAQUE: "Saque em espécie", suporte *Recibos/notas que comprovem a aplicação do numerário*, status `especie`.
- **Contém `VISA`** → CARTAO: favorecido = primeiro detalhe (até o primeiro duplo espaço) + " (compra no débito)", suporte *Cupom fiscal / nota fiscal*.
- **Contém `RECARGA`** → CARTAO: "Recarga de celular pré-paga".
- **Contém `TRIBUTOS`, `GOV` ou `DARF`** → TRIBUTO, com o comprovante não-PIX pelo identificador e suporte *Guia DARF/DAR*.
- **Qualquer outro histórico:** não descarte. Mostre na prévia como "histórico não classificado", com um seletor para o analista escolher o tipo. A escolha vira regra salva em `regras_historico (cliente_id null = global, historico, tipo)`.

**Mês sem extrato** (só o PDF de comprovantes): cada comprovante vira um lançamento.
- TRANSF para conta do próprio cliente vira INTERNA.
- BOLETO segue a regra de boleto.
- O restante vira PIX.
- Marque `sem_extrato = true`.

**Ordem e numeração:**
- `ordem` = data do pagamento (ISO) + "T" + hora (ou "23:59") + o idx do extrato com 3 dígitos.
- Ordene por `ordem` e numere `seq` = 1..n.

**Status automático inicial:** TARIFA/COTA → `banco`; SAQUE → `especie`; os demais → `pendente`. O `ok`/`ressalva` vem da Fase 4, com os documentos de suporte.

## Tela "Importar competência"
1. Escolha a conta, o mês e o ano. Se a competência já existe, avise e ofereça **reimportar**, o que substitui os lançamentos mas preserva decisões e anexos de lançamentos com mesmo valor, data e favorecido.
2. Envie o extrato `.xlsx` (opcional, mas com o alerta forte "sem extrato não há conciliação") e o PDF de comprovantes. Mostre uma barra de progresso por página.
3. **Prévia:**
   - totais: saldo anterior, entradas, saídas, saldo final, se **fecha** e a diferença;
   - contagem por tipo;
   - débitos sem comprovante;
   - **comprovantes sem débito** (sobraram);
   - páginas não reconhecidas e históricos não classificados;
   - tabela dos lançamentos numerados.
4. **Gravar:**
   - envie os arquivos originais ao Storage (`{cliente_id}/{ano}-{mes}/origem/...`) e guarde o texto extraído de cada página em `arquivos.texto`;
   - grave tudo numa transação (função RPC);
   - a competência passa a `em_conferencia`.
5. Se o saldo não fecha, bloqueie o botão Gravar e mostre os movimentos para revisão.

## Pronto quando
- Num extrato de 4 colunas e noutro de 5, o saldo final calculado bate com o do banco.
- Os comprovantes duplicados no PDF entram uma vez só.
- Cada PIX é casado com o comprovante certo mesmo com valores repetidos no mês (desempate por CPF/CNPJ e descrição).
- Escreva testes unitários (Vitest) para:
  - `parseValor`;
  - a leitura das 4 e das 5 colunas;
  - cada tipo de comprovante;
  - o casamento PIX com dois candidatos de mesmo valor.
