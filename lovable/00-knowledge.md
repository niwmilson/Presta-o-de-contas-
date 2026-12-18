# Knowledge do projeto — NBN Prestação de Contas

> Cole este texto em **Project settings → Knowledge** do Lovable. Ele vale para todas as mensagens do projeto.

## Produto
Plataforma da **NBN Gestão e Negócios** para conferir a prestação de contas de condomínios (vários clientes). Para cada mês e cada conta bancária, cada **saída** do extrato é conferida contra:
1. o **extrato** bancário;
2. o **comprovante bancário** (PIX, boleto, tributo, transferência);
3. o **documento de suporte** (nota fiscal, recibo, fatura, holerite).

O sistema produz:
- a conferência on-line, em que a gestão do condomínio aceita, recusa ou justifica cada lançamento e anexa documentos;
- o **caderno mensal em PDF**;
- o **relatório de pendências** (PDF e texto para WhatsApp);
- ao fim do ano: o livro-caixa consolidado, as notas explicativas e o parecer técnico.

## Idioma e estilo
- Toda a interface, mensagens e PDFs em **português do Brasil**.
- Valores em `R$ 1.234,56` e datas em `dd/mm/aaaa`.
- Visual sóbrio de auditoria:
  - azul `#1B6FA8` (marca);
  - verde `#2E7D32` (regular);
  - laranja `#B26A00` (em dúvida);
  - vermelho `#B3261E` (pendente).
- Fonte Archivo, ou Inter como alternativa.
- Funciona no celular: o síndico confere pelo telefone.
- Texto para WhatsApp usa `*negrito*` com asteriscos visíveis.

## Stack
- React, TypeScript, Tailwind e shadcn/ui.
- **Supabase**:
  - Auth por e-mail e senha;
  - Postgres com **RLS em todas as tabelas**;
  - Storage em bucket privado `documentos`;
  - Edge Functions só quando o navegador não der conta.
- Bibliotecas no navegador:
  - `xlsx` (SheetJS), para a planilha do extrato;
  - `pdfjs-dist`, para o texto e a imagem das páginas;
  - `pdf-lib`, para montar o caderno e juntar páginas originais;
  - `jspdf` e `jspdf-autotable`, para as páginas de tabela.

## Multicliente (regra de ouro)
- Hierarquia: **organização** (a NBN) → **clientes** (condomínios) → **contas** → **competências** (mês/ano de uma conta) → **lançamentos**.
- Toda tabela de dados tem `cliente_id`. Um usuário só vê os clientes a que tem acesso.
- Papéis:
  - `admin_nbn` vê e faz tudo na organização;
  - `analista_nbn` importa, confere e gera cadernos;
  - `gestor_cliente` (síndico, administradora) decide, justifica e anexa;
  - `leitura_cliente` (conselho) só vê.
- Nada de nome, CNPJ, conta ou logo de cliente fixo no código: tudo vem do cadastro do cliente.

## Status de cada lançamento
- **Status automático** (da importação e da associação de documentos):
  - `ok` (documento confere);
  - `banco` (tarifa, IOF, juros, cota-capital: o suporte é o próprio extrato);
  - `ressalva` (há dúvida);
  - `pendente` (sem documento);
  - `especie` (saque: exige prova de como o dinheiro foi gasto).
- **Decisão humana:** `aceito`, `justificado` (texto obrigatório) ou `recusado`.
- **Situação efetiva:**
  - com decisão: `recusado` → **pendente**; `aceito` ou `justificado` → **regular**;
  - sem decisão: `ok`/`banco` → **regular**; `pendente` → **pendente**; `ressalva`/`especie` → **em dúvida**.
- Na dúvida, **o sistema nunca decide sozinho**: marca `ressalva` e deixa a pessoa decidir.
- Toda decisão grava quem e quando, num histórico que só recebe inclusões (append-only).

## Regras fixas
- A ordem dos lançamentos é sempre **cronológica crescente** pela data do pagamento, com numeração sequencial por competência (001, 002…).
- Transferência para conta do **mesmo titular** (outra conta do cliente) é `INTERNA`: movimento entre contas, não despesa.
- A conferência de saldo é obrigatória quando há extrato: saldo anterior + entradas − saídas = saldo final do extrato. Se não fechar, a importação mostra o erro e não grava.
- Um mês sem extrato pode ser montado só pelos comprovantes, marcado como **"sem extrato"**: sem conciliação de saldo e com aviso no caderno.
- Documentos e comprovantes sempre em nome do cliente (CNPJ do condomínio). Um documento em nome de terceiro é ressalva.

## Base de método (para textos do sistema)
- CPC arts. 550–553 (ação de exigir contas; a "forma adequada" do art. 551) e NBC TP 01 / NBC PP 01.
- A prestação completa tem:
  - receitas e despesas;
  - livro-caixa com saldo corrente;
  - extratos de **todas** as contas (inclusive a conta capital);
  - ata de aprovação das contas anteriores;
  - orçamento aprovado;
  - notas explicativas;
  - parecer técnico.
