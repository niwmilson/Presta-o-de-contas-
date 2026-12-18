# Fase 6 — Relatório de pendências, gestões e documentos do período

---

Implemente três módulos que completam o fluxo mensal com o cliente.

## 1. Gestões e responsáveis

```sql
create table gestoes (
  id uuid primary key default gen_random_uuid(),
  cliente_id uuid not null references clientes on delete cascade,
  nome text, inicio date not null, fim date,       -- fim null = atual
  observacao text, created_at timestamptz default now()
);
create table membros_gestao (
  id uuid primary key default gen_random_uuid(),
  gestao_id uuid not null references gestoes on delete cascade,
  cargo text not null,   -- Síndico, Subsíndico, Conselheiro fiscal, Conselheiro consultivo, Suplente do conselho, Administradora, Contador, Outro
  nome text not null, cpf text, contato text
);
create table atas (
  id uuid primary key default gen_random_uuid(),
  gestao_id uuid not null references gestoes on delete cascade,
  arquivo_id uuid not null references arquivos,
  tipo text not null,    -- Ata de eleição, Ata de posse, Ata de assembleia, Procuração / outro
  data date
);
```

- O CPF dos membros só é visível para a NBN e para `gestor_cliente` (use uma view com coluna mascarada para `leitura_cliente`).
- **Tela "Gestões":** cartões com o mandato, os meses do sistema cobertos, os membros e as atas (abrir o PDF).
  - Formulário com membros dinâmicos e upload de atas.
  - Exigir o início do mandato e ao menos um responsável.
  - Excluir com confirmação.
- **Em cada competência:** quadro "Responsáveis do período", com as gestões cujo mandato cruza o mês.

## 2. Relatório de pendências da competência

```sql
create table envios_relatorio (
  id uuid primary key default gen_random_uuid(),
  competencia_id uuid not null references competencias on delete cascade,
  cliente_id uuid not null, destinatario text, data_envio date,
  prazo_dias int default 15, por uuid default auth.uid(), em timestamptz default now()
);
```

- **Situação de cada lançamento no relatório:**
  - decidido aceito/justificado → **Resolvido**;
  - recusado com anexo novo → **Apresentado – em análise**;
  - recusado sem anexo → **Recusado – reapresentar**;
  - `ok`/`banco` sem decisão → fora do relatório;
  - os demais: com anexo → **Apresentado – em análise**; sem anexo → **Pendente**.
- **O que falta:** saque → "Notas e recibos das despesas pagas com o valor sacado"; os demais → o suporte exigido.
- **Tela:**
  - indicadores: pendentes (R$), em análise, resolvidos e % concluído;
  - campos: destinatário (o síndico da gestão vigente sugerido), data de envio e prazo em dias;
  - contagem "faltam N dias" ou "vencido há N dias";
  - três tabelas: ainda pendentes, apresentados, resolvidos.
- **Botões:**
  - **Baixar PDF**: cabeçalho com o cliente, CNPJ e conta; quadro-resumo; as três tabelas; "página X de Y".
  - **Copiar para WhatsApp**:
    ```
    *Pendências da prestação de contas – {Mês}/{Ano}*
    {Nome do cliente}
    Situação em {data}

    Prezado(a) {destinatário},

    Resolvidos: *N* · Em análise: *N* · Pendentes: *N* (R$ …)
    Prazo: até {data}

    *Documentos ainda pendentes:*
    • 001 – dd/mm/aaaa – Favorecido – R$ … – documento a apresentar
    …
    Os documentos devem estar em nome do {cliente} (CNPJ …), indicando o número do lançamento.

    Atenciosamente,
    Administração do Condomínio
    ```
  - **Pendências da gestão**: junta todos os meses do mandato num só texto (por mês: título com quantidade e R$, seguido dos itens).

## 3. Documentos do período (checklist)

```sql
create table modelos_checklist (            -- definidos pela NBN, por organização
  id uuid primary key default gen_random_uuid(), org_id uuid not null,
  escopo text not null check (escopo in ('mensal','anual','elaboracao')),
  codigo text not null, titulo text not null, descricao text,
  tipo_conta tipo_conta,                     -- item mensal repetido para cada conta desse tipo
  padrao_nome_arquivo text,                  -- regex para reconhecer o arquivo pelo nome
  ordem int
);
create table checklist (
  id uuid primary key default gen_random_uuid(),
  cliente_id uuid not null, ano int not null, mes int,   -- mes null = anual
  modelo_id uuid not null references modelos_checklist, conta_id uuid,
  status text not null default 'pendente' check (status in ('pendente','ok','parcial','anexado','dispensado')),
  justificativa text, arquivo_id uuid references arquivos, por uuid, em timestamptz
);
```

- **Modelos iniciais:**
  - mensais: extrato de cada conta (principal, salário, taxa extra, capital) · comprovantes da principal · comprovantes da conta salário · relatório de arrecadação das cotas (emitidas, recebidas, inadimplência por unidade) · folha de pagamento, holerites e guias FGTS/INSS;
  - anuais: previsão orçamentária aprovada · ata que aprovou as contas do ano anterior · ata de eleição do síndico e do conselho vigentes;
  - elaboração NBN (só exibidos): livro-caixa consolidado · notas explicativas · parecer técnico.
- **Tela:** cartões por mês e um cartão "Documentos do ano". Em cada item:
  - situação, descrição, arquivo e quem anexou;
  - ações **Anexar** (PDF, imagem, XLSX, OFX) e **Dispensar**, com justificativa obrigatória;
  - um botão **Texto para WhatsApp** com os itens pendentes.
- Os documentos pendentes do checklist entram também no texto de pendências da competência.

## Pronto quando
- O relatório de um mês reflete as decisões da Fase 3 em tempo real.
- O texto do WhatsApp sai com os asteriscos visíveis.
- O PDF baixa com o nome `Pendencias {MM}-{AAAA} {nome curto} {dd-mm-aaaa}.pdf`.
