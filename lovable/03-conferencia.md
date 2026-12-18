# Fase 3 — Conferência: aceitar, recusar, justificar e anexar

---

Implemente a **tela de conferência de uma competência**, onde a NBN e a gestão do cliente decidem cada lançamento.

## Tabelas novas (RLS: leitura `can_see_cliente`, escrita `can_edit_cliente`)

```sql
create type decisao as enum ('aceito','recusado','justificado');
create table decisoes (
  lancamento_id uuid primary key references lancamentos on delete cascade,
  cliente_id uuid not null references clientes on delete cascade,
  decisao decisao not null, texto text,
  por uuid not null default auth.uid(), em timestamptz not null default now(),
  check (decisao <> 'justificado' or coalesce(trim(texto),'') <> '')
);
create table historico_decisoes (           -- append-only: sem update/delete para ninguém
  id bigint generated always as identity primary key,
  lancamento_id uuid not null, cliente_id uuid not null,
  decisao decisao, texto text,               -- decisao null = decisão limpa
  por uuid not null default auth.uid(), em timestamptz not null default now()
);
create table documentos_lancamento (
  id uuid primary key default gen_random_uuid(),
  lancamento_id uuid not null references lancamentos on delete cascade,
  cliente_id uuid not null references clientes on delete cascade,
  arquivo_id uuid not null references arquivos on delete cascade,
  origem text not null check (origem in ('automap','manual','gestao')),
  confianca text check (confianca in ('ok','ressalva')),
  motivo text, por uuid default auth.uid(), em timestamptz default now()
);
```

- Crie um trigger em `decisoes` que copia cada insert, update e delete para `historico_decisoes`.
- Crie a view `v_lancamentos` com a **situação efetiva** (`regular` | `duvida` | `pendente`), calculada pela regra do Knowledge, mais a quantidade de anexos e a decisão atual.

## Tela da competência
- **Cabeçalho:**
  - cliente, conta, mês/ano, período e status;
  - saldo anterior → entradas → saídas → saldo final, ou o selo "sem extrato";
  - 4 indicadores: decididos de N a conferir · regulares (qtd e R$) · em dúvida (qtd e R$) · pendentes (qtd e R$);
  - barra de progresso em verde, laranja e vermelho.
- **Abas com contadores:** Em dúvida · Sem documento · Com anexo novo · Decididos · Regulares · Todos. Lembre a última aba usada.
- **Busca** por número, favorecido, valor ou memo.
- **Cada linha:**
  - número (001), data e hora, chip de status automático, favorecido, memo, valor e anexos;
  - botões **Aceitar** (alterna), **Recusar** e **Ver e justificar** (ou "Justificar / anexar", quando não há documento);
  - a decisão atual aparece abaixo, com o texto, quem decidiu e quando.
- **Painel lateral** (tela cheia no celular), com duas abas:
  - **Documento de suporte:** documentos ligados ao lançamento, renderizados com pdf.js (PDF) ou `<img>`; se não houver, uma caixa "O que está faltando" com o favorecido, o CPF/CNPJ, o valor, a data, a natureza e o suporte exigido;
  - **Comprovante bancário:** a página do PDF de comprovantes (`comprovante.pagina`) renderizada com pdf.js.
  - Embaixo:
    - área de **anexar** PDF, JPG ou PNG, aceitando vários arquivos (Storage em `{cliente}/{ano}-{mes}/anexos/`, registro em `arquivos` e em `documentos_lancamento` com origem `gestao` ou `manual`);
    - campo de texto;
    - botões **Aceitar**, **Salvar justificativa** (exige texto), **Recusar** (pede motivo) e **Limpar decisão**.
  - Esc fecha o painel. O foco volta para a linha.
- **Tempo real:** use Supabase Realtime em `decisoes` e `documentos_lancamento` da competência, para que duas pessoas vejam as decisões uma da outra sem recarregar.
- **Histórico:** um link "ver histórico" no painel lista `historico_decisoes` do lançamento, com o nome de cada pessoa (de `perfis`).
- **Permissões:** `leitura_cliente` vê tudo, mas os botões ficam desativados, com o aviso "Acesso somente leitura".

## Painel do cliente (atualizar)
- Cada cartão de mês mostra entradas, saídas, saldo final ou "sem extrato", lançamentos, regulares, em dúvida, pendentes (R$), anexos novos e uma barra de situação.
- Uma linha de **total do ano** fecha o painel.

## Pronto quando
- Um gestor decide 10 lançamentos pelo celular e o analista vê as mudanças em tempo real.
- Uma justificativa sem texto é recusada pelo banco, não só pela tela.
- O histórico mostra todas as trocas de decisão.
