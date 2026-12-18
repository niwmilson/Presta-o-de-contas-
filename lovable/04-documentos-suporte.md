# Fase 4 — Documentos de suporte: associação automática (automap)

---

Implemente o envio dos **documentos de suporte do mês** (notas fiscais, recibos, faturas, holerites) e a **associação automática** de cada documento ao lançamento certo, com o mesmo critério conservador do processo atual.

## Envio
- Na competência, crie o botão **"Enviar documentos do mês"**:
  - aceita vários PDF, JPG e PNG de uma vez (arrastar e soltar);
  - Storage em `{cliente}/{ano}-{mes}/suporte/`;
  - tipo `suporte` em `arquivos`.
- **Ignore pelo nome** os arquivos que não são suporte: `/comprovantes|extrato|\.ofx$|\.xlsx?$|desktop\.ini|internet banking|conciliacao/i`. Liste-os na prévia como "ignorados" e permita incluir algum manualmente.
- **Duplicados:** calcule o sha256 de cada arquivo. Um arquivo já enviado para o cliente aparece como "duplicado" e não entra de novo.

## Texto do documento
- **PDF:** junte o texto das 4 primeiras páginas com pdf.js, reconstruindo as linhas como na Fase 2.
- **Imagem, ou PDF com menos de 80 caracteres de texto (escaneado):**
  - marque "sem texto (escaneado)";
  - o documento só pode ser associado manualmente ou pelo nome do arquivo, e sempre como `ressalva`;
  - deixe preparado um ponto de extensão `ocr(arquivo)` em Edge Function para depois; não implemente o OCR agora.
- Guarde o texto em `arquivos.texto`.

## Pontuação documento × lançamento
- `norm(s)`: remove acentos e passa para MAIÚSCULAS.
- `tokens(s)`: palavras de 4 letras ou mais, tiradas do `norm`, excluindo a lista de palavras-vazias:
  `LTDA EIRELI COMERCIO SERVICOS CONDOMINIO RESIDENCIAL PARQUE PARAISO AGUAS DAS DOS PAGAMENTO NOTA FISCAL RECIBO BOLETO PARC SOLICITACAO COMPRA EMPRESA SILVA SANTOS SOUZA OLIVEIRA MATERIAL`.
  Inclua também na lista, automaticamente, as palavras do **nome do próprio cliente**.
- **Valores do documento:**
  - todos os `\d{1,3}(?:\.\d{3})*,\d{2}` do texto **e** do nome do arquivo;
  - mais o número no início do nome do arquivo (ex.: `"1500 - fulano.pdf"` → 1500).
- **Candidatos:** lançamentos dos tipos PIX, BOLETO, TRIBUTO e CARTAO da competência.
- **`vscore`** = 3 se algum valor do documento é igual a um destes:
  - o valor do lançamento;
  - o valor do documento do boleto;
  - o valor − juros.
- **`idscore`:**
  - 2 se os 8 primeiros dígitos do CPF/CNPJ do favorecido aparecem nos dígitos do texto;
  - 2 se o doc está mascarado com `*`, tem 6 dígitos ou mais e esses dígitos aparecem no texto;
  - 2 se os tokens de (favorecido + memo) têm 2 ou mais palavras em comum com os tokens do texto, ou 1 palavra em comum com 6 letras ou mais;
  - 1 se há só 1 palavra em comum com o texto ou com o **nome do arquivo**;
  - senão 0.
- **Decisão por documento:**
  - Pontuação = `vscore + idscore`, e o melhor lançamento vence.
  - Se o melhor tem **menos de 3**, o documento fica **sem par**.
  - Se há **empate** no melhor e a pontuação é menor que 5, o documento fica **sem par**, com o motivo "vários lançamentos possíveis" e a lista dos candidatos.
  - Senão, o documento vai para o melhor lançamento.
- **Status do lançamento** com os documentos recebidos:
  - todos os documentos com valor **e** `idscore` ≥ 2 → `ok`;
  - pelo menos um forte e outros fracos → `ressalva`: "Documento principal confere; anexo sem confirmação de valor/favorecido: … Validar.";
  - nenhum forte, mas algum com valor → `ressalva`: "Valor confere, mas o nome/CNPJ do favorecido não aparece no documento (associado pelo nome do arquivo ou só pelo valor). Validar.";
  - senão → `ressalva`: "Favorecido confere, mas o valor do documento difere do valor pago. Validar."
- **Transferências INTERNA:** quando há extrato da conta de destino na competência (checklist da Fase 6 ou um arquivo marcado como "extrato da conta X"):
  - ligue esse extrato à **maior** transferência do mês, como `ressalva`: "Recurso transferido para a conta …; extrato anexado. Os pagamentos feitos a partir dela precisam de holerites/recibos.";
  - as demais transferências ficam `ressalva` e apontam para esse lançamento.
- O automap **nunca** sobrescreve decisões humanas nem documentos anexados manualmente. Ao rodar de novo, ele só recalcula as associações de origem `automap`.

## Telas
- **Prévia da associação**, antes de gravar:
  - tabela documento → lançamento proposto, com a pontuação e o motivo;
  - um seletor para trocar o lançamento ou marcar "não é deste mês";
  - gravar confirma tudo.
- **"Documentos sem lançamento"** na competência:
  - lista os sem par, com prévia;
  - ações: associar a um lançamento (seletor ordenado pela pontuação) ou marcar "não é deste mês / outra conta", com justificativa.
  - Esses documentos vão para a seção 8 do caderno.
- No painel do lançamento (Fase 3), mostre a origem de cada documento (automático, NBN ou gestão) e a nota de ressalva.

## Pronto quando
- Um documento só com o valor igual, sem nome ou CNPJ no texto, nunca fica `ok`.
- Dois lançamentos de mesmo valor, sem nome que desempate, deixam o documento sem par, com os candidatos listados.
- Rodar o automap de novo não apaga as decisões.
- Há testes (Vitest) para `vscore`, `idscore` e cada um dos 4 desfechos de status.
