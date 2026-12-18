# Fase 5 — Caderno mensal em PDF

---

Implemente o **caderno da competência em PDF**, gerado no navegador com `pdf-lib`. As páginas de texto e tabela saem do `jspdf` + `jspdf-autotable` e depois são importadas no pdf-lib. O caderno tem que juntar as **páginas originais** do extrato, dos comprovantes e dos documentos, sem perder qualidade. O resultado é salvo no Storage (`{cliente}/{ano}-{mes}/cadernos/`), com histórico de versões, e pode ser baixado.

Nome do arquivo: `{MM}- {NOME CURTO DO CLIENTE EM MAIÚSCULAS SEM ACENTO} - {MÊS} {ANO}.pdf`.

## Saques: dados extras para a seção 7
- **Tabela `aplicacao_saques`:** `competencia_id`, `descricao`, `valor`, `tem_documento`. É a relação de gastos em espécie que a gestão apresentar.
- Documentos ligados a lançamentos SAQUE entram como "aplicação do dinheiro".
- Crie a tela simples **"Saques do mês"**, com o total sacado, a relação (inclusão e edição de itens) e os documentos.

## Estrutura (nesta ordem)
**Capa:**
- logo grande;
- "PRESTAÇÃO DE CONTAS";
- "Competência: {MÊS} / {ANO}";
- nome e CNPJ do cliente, cidade/UF;
- banco, cooperativa/agência e a conta da competência;
- as demais contas do cliente, como "contas vinculadas";
- o período (com "(pelos comprovantes – extrato não apresentado)" quando não há extrato);
- rodapé: "Elaborado por NBN Gestão e Negócios LTDA · Emitido em {data}".

**Sumário:** com os números de página reais. Calcule em duas passadas, porque o sumário depende do tamanho das seções.

**Texto de organização:**
- lançamentos numerados em ordem cronológica;
- ficha + comprovante + documento em cada lançamento;
- faixas coloridas (verde = regular, laranja = ressalva);
- saques tratados na seção 7.

**1. Resumo financeiro do mês:**
- Saldo anterior.
- Entradas agrupadas pelo histórico: "TED" (repasses por TED, citando os remetentes), "LIQUIDAÇÃO" (boletos de cobrança), "PIX RECEBIDO", "SOBRAS", "OUTROS". O que não se encaixa vira "Demais créditos".
- Total de entradas.
- Saídas por categoria (com a quantidade de lançamentos), da maior para a menor.
- Total de saídas e saldo final.
- Frase de conferência: "saldo anterior + entradas – saídas = saldo final informado pelo banco, sem diferença", com quantos débitos com comprovante esperado conferem um a um. Sem extrato, mostre o aviso em vermelho.
- **Pontos de atenção:** gere só os que se aplicam.
  - saques (quantidade e R$);
  - documentos de suporte (regulares, com ressalva, pendentes em R$);
  - transferências entre contas (com ou sem o extrato da conta de destino);
  - contas do cliente sem extrato no mês;
  - documentos sem lançamento;
  - extrato não apresentado;
  - boletos pagos com juros/multa (soma e números);
  - boletos com vencimento em outro mês;
  - saldo negativo ou juros de adiantamento a depositante.

**2. Situação documental:**
- quadro por status: OK com documento · OK débito do banco · com ressalva · saques · PENDENTE, cada um com quantidade e valor;
- **2.1 Pendentes:** caixa vermelha com o total e uma tabela com nº, data, favorecido, CPF/CNPJ, valor, documento exigido (mais "Documento juntado RECUSADO na validação", quando houver) e a página da ficha;
- **2.2 Com ressalva:** situação depois da validação;
- **2.3 Quadro de validação:**
  - os itens em dúvida, mais uma linha para os saques;
  - nos já decididos: a decisão, a data e o texto;
  - nos não decididos: `[  ] Aceito  [  ] Recusado` e espaço para a justificativa;
  - fecha com a linha "Validado por: ____ Data: __/__/____".

**3. Lançamentos regulares:** caixa verde com o total e uma tabela com o documento de suporte de cada um (ou "Extrato, pág. N").

**4. Relatório sequencial:** todos os débitos, com nº, data e hora, data no extrato, favorecido, CPF/CNPJ, valor, comprovante (OK / Extrato), status e página.

**5. Extrato bancário:**
- o PDF do extrato, se foi enviado; ou uma transcrição gerada do `.xlsx`; ou uma página de aviso "extrato não apresentado";
- localize em que página do extrato está cada débito (data + documento + valor), para citar "Extrato, pág. N" nas fichas.

**6. Comprovantes e documentos de suporte**, um lançamento por vez:
- **Com comprovante:**
  - a página original do PDF de comprovantes, com a **ficha de conferência** sobreposta na parte de baixo da página;
  - a altura de início da ficha depende do tipo: PIX 560pt, TRANSF 430pt, demais 395pt, medidos a partir de baixo numa página de 595×842.
- **Sem comprovante:** página nova com cabeçalho, a ficha e uma frase por tipo (tarifa, saque, interna, cartão ou "anexar o comprovante").
- **A ficha** é um quadro com a faixa azul "FICHA DE CONFERÊNCIA · LANÇAMENTO Nº 001". Contém:
  - data do pagamento, data no extrato, favorecido, CPF/CNPJ, valor, natureza, ID bancário e o documento de suporte (ou o exigido);
  - duas tarjas de status, **comprovante bancário** e **documento de suporte**, em verde, laranja ou vermelho, com o texto da situação e as páginas onde estão os documentos;
  - "Obs.:" com a nota de ressalva ou a decisão de validação.
- **Os documentos de suporte** vêm em seguida, cada página escalada para caber em A4, com uma faixa no topo:
  - "DOCUMENTO DE SUPORTE · LANÇAMENTO Nº 001 · {descrição}", em verde se ok e laranja se ressalva;
  - "DOCUMENTO RECUSADO · …" em vermelho;
  - imagens JPG/PNG centralizadas na página A4.
- Os anexos da gestão aprovados entram aqui também.

**7. Saques em espécie:**
- tabela dos saques (nº, data, documento, valor, página da ficha) e o total sacado;
- a relação apresentada, com o total e a **diferença não explicada**;
- os documentos de aplicação;
- a frase: pagamentos em espécie impedem a rastreabilidade;
- depois, as páginas dos documentos, com a faixa laranja "APLICAÇÃO DE SAQUES (SEÇÃO 7)".

**8. Documentos sem pagamento correspondente** (só se houver):
- tabela com arquivo, descrição, motivo e página;
- as páginas, com a faixa cinza.

**Rodapé** de todas as páginas, exceto a capa: "{nome curto} · Prestação de Contas {MM}/{AAAA} · Página X de Y".

**Cabeçalho** das páginas geradas: logo pequeno, nome do cliente, "Prestação de Contas · Competência {Mês}/{Ano}" e uma linha verde `#7FAE2E`.

**Metadados do PDF:** título "Prestação de Contas {Mês} {Ano} - {nome curto}" e autor "NBN Gestão e Negócios".

## Regras
- Antes de gerar, valide:
  - competência com extrato e saldo que não fecha → **não gera**;
  - todo lançamento com `tem_comprovante = true` precisa ter a página do comprovante.
- PDF corrompido ou que o pdf-lib não abre: renderize as páginas com pdf.js como imagem (150 dpi) e insira como imagem.
- Mostre o progresso (página X de Y). Para cadernos grandes (mais de 300 páginas), gere num Web Worker para não travar a tela.
- Cada geração fica registrada (quem, quando, quantas páginas) e o último caderno fica em destaque na competência.

## Pronto quando
- Um mês com cerca de 110 lançamentos gera um caderno coerente: os números de página do sumário e das fichas batem com as páginas reais.
- O PDF abre sem erro no Acrobat e no navegador.
