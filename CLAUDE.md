# Prestação de contas 2026 – Condomínio Residencial Parque Paraíso das Águas

Projeto da NBN Gestão e Negócios (Nascimento). Sempre responder em **português do Brasil**.
Cliente: Condomínio Residencial Parque Paraíso das Águas, CNPJ 24.353.432/0001-44, Maceió/AL.

## Objetivo
Conferir, mês a mês, cada saída bancária de 2026 contra:
1. o **extrato** do SICOOB,
2. o **comprovante bancário** (PIX, boleto, tributo, transferência),
3. o **documento de suporte** (nota fiscal, recibo, fatura, holerite).

E produzir:
- um **caderno mensal em PDF**: capa com logo, sumário, resumo, situação documental (pendentes no início), lançamentos regulares, relatório sequencial, extrato, ficha de cada lançamento seguida do comprovante e do suporte, saques e documentos sem lançamento;
- o **sistema interno** (página web), onde a gestão aceita, recusa ou justifica cada lançamento, anexa documentos, cadastra gestões e atas, e gera o relatório de pendências.

Ordem sempre **cronológica crescente**, numeração sequencial por mês (001, 002…).

## Contas (SICOOB Leste, cooperativa 3360-0)
| Conta | Número | Papel |
|---|---|---|
| Principal | 55.249-6 | Base da conferência |
| Salário | 526.710.139-7 | Recebe transferências da principal para folha/benefícios |
| Taxa Extra (12 parcelas) | 526.710.625-9 | Recebe a taxa extra; nenhum extrato na pasta até agora |
| Conta capital | — | Cota-capital debitada mensalmente na principal |

Transferências "MESMA TITULARIDADE" da principal são classificadas como **INTERNA** (transferência entre contas do condomínio), não como despesa. Quando há extrato da Conta Salário no mês, ele é anexado com ressalva; sem ele, a transferência fica pendente.

## Estrutura
```
scripts/            pipeline em Python
trabalho/jan/       janeiro (pipeline próprio, mais manual): src/, sup/ (documentos), *.json, decisoes.json
trabalho/mMM/       fev–nov: src/ (extrato.xlsx, sicoob.pdf, comp.pdf), data.json, items.json, items_st.json, pm.json, support_map.py
sistema/            página do sistema (head.html + body.html + script.js → index.html) e data/*.json
saida/              cadernos PDF gerados (criada pelo fix_paths.py)
build_site.sh       monta sistema/index.html
```
**Primeiro passo numa máquina nova:** `python scripts/fix_paths.py "<pasta PRESTAÇÃO DE CONTAS  2026 no Drive local>"`. Os scripts nasceram com caminhos absolutos do ambiente de nuvem (`/home/claude/...`). Esse script troca os caminhos pelos desta máquina.

Dependências: Python 3 com `openpyxl reportlab pypdf pillow`; `poppler-utils` (pdftotext, pdfinfo, pdftoppm); `qpdf`; `tesseract` (OCR, só para documentos escaneados).

## Pipeline por mês (jun em diante, versão v2)
```
python scripts/parse_v2.py MM     # extrato.xlsx (4 ou 5 colunas) + comp.pdf → data.json (dedup de comprovantes)
python scripts/items_v2.py MM     # casa débito × comprovante → items.json (+ comp_left.json = comprovantes sem débito)
python scripts/automap.py MM      # liga documentos da pasta do Drive aos lançamentos → support_map.py (MAP + UNMATCHED)
python scripts/make_v2.py MM      # caderno PDF → saida/MM- COND. PARAISO DAS AGUAS - <MÊS> 2026.pdf (+ items_st.json, pm.json)
python scripts/sysdata_v2.py      # dados e imagens (pacotes) do sistema para 06–11
./build_site.sh
```
- Fev–mai usam `parse_month.py`, `items_month.py`, `make_month.py` e `sysdata.py`; depois rode `pack_imgs.py 01 02 03 04 05`.
- Janeiro usa `parse.py`, `build_list.py`, `parse_comp.py`, `support_map.py` e `make2.py`, rodando de dentro de `trabalho/jan`.
- **Junho:** não há PDF do extrato. `trabalho/m06/src/sicoob.pdf` é uma transcrição gerada do xlsx.
- **Setembro e novembro:** sem extrato. Os itens vêm só dos comprovantes, a seção de extrato é uma página de aviso e não há conciliação de saldo.
- **Dezembro:** ainda não montado (só 5 notas na pasta).
- `make_v2.py` confere saldo anterior + entradas − saídas = saldo final do extrato (assert). Se falhar, há erro de parsing.

### Regras de associação
- **PIX:** valor igual, data do comprovante ≤ data do extrato, fragmento do CPF/CNPJ e descrição (memo).
- **Boletos, tributos e transferências:** número do documento no extrato = número do agendamento no comprovante.
- **Tarifas, IOF, juros e cota-capital:** status `banco` (o suporte é o próprio extrato).
- **Saques:** status `especie` (exigem prova da aplicação do dinheiro).
- **Documento de suporte (automap):** é `ok` só quando o valor **e** o nome/CNPJ aparecem no texto do documento.
  - Se só o valor confere, ou se o nome vem só do nome do arquivo, fica `ressalva`, para validação humana.
  - Arquivos sem par vão para a seção 8 do caderno.
- Quando houver dúvida, **não decidir sozinho**: deixar `ressalva` para o usuário aceitar, recusar ou justificar no sistema.
- O piscineiro de janeiro foi retirado da pasta pelo usuário.
- A NF da Monte Elétrica (janeiro, lanç. 038) foi **recusada**: está em nome de pessoa física, não do condomínio.

### Status
`ok` (regular), `banco`, `ressalva` (em dúvida), `pendente`, `especie`. Decisões no sistema: aceito/justificado → regular; recusado → pendente.

## Sistema (artifact no claude.ai)
- **Slug:** `4088f6d4-cbdc-409a-862b-ec2380431de3` · **URL:** https://claude.ai/artifact/8yCv2gk9HBGHwoXrTi26ga · título "Prestação de contas 2026".
- **Coleções do banco (db):**
  - `decisoes`: chave `l{n}` em janeiro, `m{MM}_l{n}` nos outros meses;
  - `anexos`: docKey + `_` + assetId;
  - `gestoes`;
  - `relatorios` (`m{MM}`);
  - `pasta`: arquivos do Drive anexados ou ignorados;
  - `checklist`: `{MM}_{id}` ou `ano_{id}`.
- **Capacidades:** db, assets (upload), downloads, user (profile), mcp → Google Drive (`search_files`, `download_file_content`, `create_file`, `update_file`).
- **Imagens:** pacotes `img/MM/kNN.json` com 24 páginas cada (data URIs). As referências no JSON são `pk:MM:NN:pNNN`. O artifact tem limite de 512 arquivos, por isso não volte a usar um JPG por página.
- **Funções:**
  - visão geral;
  - abas por mês com Aceitar, Recusar e Justificar;
  - painel com comprovante e documento;
  - anexar PDF ou imagem (salva também no Drive, com nome padronizado);
  - "Atualizar pela pasta" (lista arquivos novos da pasta do mês, sugere o lançamento, anexa e tenta renomear no padrão);
  - relatório de pendências por mês (PDF via jsPDF, texto para WhatsApp);
  - Gestões e responsáveis;
  - "Documentos do período" (checklist de setembro a dezembro + documentos do ano).
- **Nome padrão no Drive:** `2026-MM L### FAVORECIDO VALOR.pdf` (lançamento) ou `2026-MM EXTRATO CONTA ....pdf` (checklist). O Drive só deixa renomear arquivos criados pelo próprio sistema.
- **Publicação:** o Claude Code local pode não ter as ferramentas de artifact. Para ver o sistema localmente: `cd sistema && python -m http.server`. Fora do claude.ai não há banco, Drive nem upload, e as imagens só aparecem se os pacotes estiverem em `sistema/img/`; eles ficaram no artifact e não vieram neste pacote. Para republicar, use uma sessão do Claude com as ferramentas de artifact.

## Google Drive – pasta "PRESTAÇÃO DE CONTAS  2026" (`1wDVYzZ9_Tozg-vUHeAnqOVEi5fXG74TO`)
01 JAN `1YDKLE_yXxJ4W3LkzL9jrpqPdUagsd9oZ` · 02 FEV `1lW91uW4dk0sczXWavqJfw44M5JsHvRmQ` · 03 MAR `1uTxP3lWSy82iDVtxeGU7-PLzw7MYhQwB` · 04 ABR `14EBRjW21prj8WJ40Iyhl0CH_687GiZRc` · 05 MAIO `1wQEsn8pJW-aBMUzd0U1jRoJVE6tMY9oO` · 06 JUN `1ibdck3Z2DL2ASsJ0v5pkw34I59KHGsK-` · 07 JUL `1HVCH3dOGRYWtTJpvxSGzwnLdKuMhQnat` · 08 AGO `11AYsxJw9ub24ic-MC956c3r6w52rr36H` · 09 SET `1JbKOr0AA4gNvB0bzlWd1svDQdER3is82` · 10 OUT `1ZQbCgMdTQJ0JNm83ESsHbtXF_oI1JQId` · 11 NOV `16x1KHC-5gruf9T5YduAWDfUojmlf7xUb` · 12 DEZ `1qgpJD82mZBqZ5IAca_JHPMbzBNkoZ3_v` · logo `1ahpN-S32ysfa_1zOOOMLF5Jn_JXGeRyf`.

No computador do usuário a pasta é `G:\Meu Drive\EDF Parque das Aguas\PARAÍSO DAS AGUAS\Financeiro\PRESTAÇÃO DE CONTAS  2026` (atenção aos **dois espaços** antes de 2026).

## Números de referência (para checar regressões)
- **Saldos finais da principal:** jan −8,38 · fev 1.786,89 · mar −8,14 · abr 350,75 · mai 1,81 · jun 178,65 · jul 356,45 · ago 0,00 · out 278,17 (saldo inicial de outubro: 1.552,42).
- **Lançamentos:** jun 86 · jul 111 · ago 91 · set 92 · out 113 · nov 63.
- **Relatório de pendências jan–mai:** 332 pagamentos (R$ 476.742,97) + 35 saques (R$ 27.600,00). Carta ao síndico do período, prazo de 15 dias, CC art. 1.348, VIII, assinada pelo síndico atual (nomes em `CLAUDE.local.md` e `config_local.json`, fora do Git).

## Dados pessoais e Git
O repositório no GitHub (`niwmilson/Presta-o-de-contas-`) é **público**. Nunca versionar extratos, comprovantes, CPFs, salários ou nomes de pessoas: `trabalho/`, `saida/`, `sistema/data/`, `lovable/pacote/` e `scripts/support_map.py` estão no `.gitignore`. Nomes de pessoas usados pelos scripts ficam em `config_local.json` (lido por `scripts/nomes.py`).

## Método (curso de perícia / prestação de contas)
- **Base legal e normativa:** CPC arts. 550–553 (ação de exigir contas; art. 551 trata da "forma adequada") e NBC TP 01 / NBC PP 01.
- **O que a prestação precisa ter:**
  - receitas e despesas;
  - livro-caixa com saldo corrente (saldo anterior transportado mês a mês);
  - extratos de **todas** as contas, inclusive a capital;
  - ata de aprovação das contas do período anterior;
  - orçamento aprovado;
  - notas explicativas;
  - parecer técnico (objeto, metodologia, achados, conclusão, anexos).
- Usar os conceitos do curso; não copiar trechos do material do curso para documentos do condomínio.

## Pendências em aberto
1. Extratos da principal de setembro e novembro. Depois de recebidos, rodar o pipeline completo e refazer os cadernos.
2. Extratos da Conta Salário (jul, ago, set, nov, dez) e da Taxa Extra (o ano todo).
3. Recibo "POSTES 2 DE 2 - Recibo - 27.10.2026 (R$ 2.764,00).pdf" (outubro): não foi lido por um problema no nome do arquivo.
4. Montar dezembro.
5. Livro-caixa consolidado (todas as contas), notas explicativas e parecer técnico.
6. Conferência das receitas (relatório de arrecadação) e comparação despesa × orçamento.
7. Cadernos de fev–mai: refazer a partir das decisões e anexos registrados no sistema (`db` → decisoes/anexos).

## Preferências do usuário
- Mensagens para WhatsApp com `*negrito*` visível.
- Tarefas de conferência e relatório dimensionadas para cerca de 3 horas.
- Prompts de sistema e especificações da plataforma NBN no formato pronto para o Lovable.
