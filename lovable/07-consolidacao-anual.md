# Fase 7 — Consolidação anual: livro-caixa, orçamento, notas e parecer

---

Implemente o **fechamento do ano** de um cliente, a partir das competências já conferidas de todas as contas.

## Livro-caixa consolidado
- Uma linha por mês e por conta: saldo anterior, entradas, saídas e saldo final.
- O **saldo anterior** de cada mês é o saldo final do mês anterior da mesma conta (saldo transportado). Se o saldo anterior do extrato diferir do transportado, marque **divergência** em vermelho.
- Contas sem extrato no mês aparecem como "não apresentado".
- **Transferências INTERNA:**
  - saem de uma conta e entram na outra, e no consolidado se anulam;
  - mostre o quadro "transferências entre contas" para conferir se o valor enviado bate com o recebido no extrato da conta de destino.
- Exportar para PDF e XLSX.

## Receitas
- Tabela `arrecadacao` (por competência): cotas emitidas, recebidas e em aberto, com upload do relatório da administradora.
- Confronto: créditos do extrato (liquidação de boletos + PIX recebidos) × cotas recebidas, com a diferença.

## Despesa × orçamento
- Tabela `orcamento` (cliente, ano, categoria, valor anual previsto).
- Os lançamentos já têm `categoria`. Permita a NBN mapear categoria → rubrica do orçamento (tabela `mapa_rubricas`).
- Quadro: previsto, realizado no ano, % executado e desvio, com destaque acima de 10%.

## Notas explicativas e parecer técnico
- Editor de texto rico com **modelo** preenchido automaticamente com os números do sistema:
  - **Notas explicativas:** critérios adotados; contas existentes; meses sem extrato; transferências entre contas; despesas de gestão anterior; saques em espécie; limitações.
  - **Parecer técnico:** objeto; metodologia (conferência extrato × comprovante × documento; critério ok/ressalva; base em CPC arts. 550–553 e NBC TP 01 / NBC PP 01); achados (pendentes por mês e por gestão em R$, saques sem comprovação, divergências de saldo); conclusão; anexos (os cadernos mensais).
- **Não** gere o texto final por IA sem revisão: o modelo traz os números e a NBN escreve e aprova.
  - Status: rascunho → revisado → emitido.
  - Depois de emitido, o documento fica bloqueado e tem um PDF com assinatura do responsável técnico.

## Pronto quando
- O livro-caixa de um ano com 4 contas fecha, com o saldo transportado mês a mês.
- Uma divergência de saldo aparece destacada.
- O parecer emitido gera um PDF com os cadernos listados como anexos.
