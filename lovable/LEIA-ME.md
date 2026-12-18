# Pacote para o Lovable: NBN Prestação de Contas

Especificação da plataforma multicliente, tirada do processo que já funcionou em 2026 no Paraíso das Águas (scripts em `scripts/` e o sistema no claude.ai).

## Como usar
1. Crie o projeto no Lovable e conecte o **Supabase** (botão Supabase no editor).
2. Copie o conteúdo de [00-knowledge.md](00-knowledge.md) para **Project settings → Knowledge**.
3. Cole as fases **uma por vez**, no chat do projeto. Só passe para a próxima quando a anterior cumprir o "Pronto quando":

| Fase | Arquivo | Entrega |
|---|---|---|
| 1 | [01-fundacao.md](01-fundacao.md) | Login, clientes, contas, permissões (RLS) |
| 2 | [02-importacao.md](02-importacao.md) | Leitura do extrato e dos comprovantes do SICOOB, lançamentos, conciliação |
| 3 | [03-conferencia.md](03-conferencia.md) | Aceitar, recusar, justificar, anexar, histórico, tempo real |
| 4 | [04-documentos-suporte.md](04-documentos-suporte.md) | Envio de notas e recibos e associação automática (ok/ressalva) |
| 5 | [05-caderno-pdf.md](05-caderno-pdf.md) | Caderno mensal em PDF |
| 6 | [06-pendencias-gestoes-checklist.md](06-pendencias-gestoes-checklist.md) | Relatório de pendências, WhatsApp, gestões, documentos do período |
| 7 | [07-consolidacao-anual.md](07-consolidacao-anual.md) | Livro-caixa, orçamento, notas explicativas, parecer |
| 8 | [08-importar-pacote.md](08-importar-pacote.md) | Tela que carrega o pacote .zip de um cliente com os dados já conferidos |

**Dados do Paraíso:** `saida/NBN-Paraiso-2026-pacote.zip` tem janeiro a novembro já conferidos (1.001 lançamentos, comprovantes, decisões, checklist e os arquivos originais), mais esta especificação na pasta `especificacao/`. O zip é enviado **na tela da Fase 8**, dentro do sistema, e não no chat do Lovable. Para gerar de novo: `python scripts/exportar_pacote.py`.

4. Depois de cada fase, peça ao Lovable para rodar os testes e confira as telas com um mês real.

## Para testar com dados reais
Use os arquivos de **outubro/2026** do Paraíso, que têm extrato e comprovantes completos:
- `trabalho/m10/src/extrato.xlsx`
- `trabalho/m10/src/comp.pdf`

A Fase 2 está certa se der:
- saldo inicial **R$ 1.552,42** e saldo final **R$ 278,17**;
- **113** lançamentos.

Outros números de referência: julho tem **111** lançamentos e termina com **R$ 356,45**; agosto tem **91** e termina com **R$ 0,00**.

## Cuidados
- **Dados pessoais:** extratos e comprovantes têm CPF e nomes de terceiros. Mantenha o bucket privado e a RLS ligada, e não use dados reais em ambientes públicos de demonstração.
- **Leitura do PDF:** a reconstrução das linhas (Fase 2) é o ponto mais sensível. Se algum comprovante não for reconhecido, envie ao Lovable o texto da página como exemplo para ele ajustar a regex.
- **Escaneados:** sem OCR, documentos escaneados ficam como `ressalva` para associação manual. O OCR pode ser uma fase extra (Edge Function).
- **Outros bancos:** a leitura está escrita para o SICOOB. Um cliente de outro banco precisa de um leitor próprio (mesmo formato de saída: movimentos e comprovantes).
- **Migração do Paraíso:**
  - as decisões, anexos, gestões e o checklist registrados no sistema do claude.ai ainda estão lá;
  - quando a plataforma estiver pronta, eles podem ser exportados e importados: decisões pela chave mês + número do lançamento.
